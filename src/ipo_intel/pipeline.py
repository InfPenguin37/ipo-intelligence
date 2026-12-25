"""Collect everything known about an IPO, then analyse it. Used by the CLI and the web app."""
from __future__ import annotations

import json
import re

from . import calendar, config
from .fetchers import ChittorgarhFetcher, FetchError, IPOWatchFetcher, PoliteSession, ScreenerFetcher
from .fetchers.tables import name_matches, norm
from .ml import load_models, predict_one
from .ml.features import SUB_COLS
from .operations import live_subscription_fields, present_fields, save_financials, save_subscription
from .schema import ALL_KEYS, FUNDAMENTAL_CONTEXT_KEYS, FUNDAMENTAL_KEYS, Snapshot, coerce
from .scoring import long_term, short_verdict
from .store import Store


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_overrides(items: list[str]) -> dict:
    """['sub_retail=2.4', 'issue_size_cr=250'] -> {'sub_retail': 2.4, 'issue_size_cr': 250.0}. Blank lines are ignored."""
    out = {}
    for item in items:
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"expected key=value, got '{item}'")
        key, raw = (s.strip() for s in item.split("=", 1))
        if key not in ALL_KEYS:
            raise ValueError(f"unknown field '{key}'. Valid fields: {', '.join(ALL_KEYS)}")
        try:
            out[key] = coerce(key, raw)
        except ValueError as e:
            raise ValueError(f"bad value for {key}: '{raw}'") from e
    return out


# ------------------------------------------------------------------ seed + manual data
_SUB_MAP = {"overall": "sub_overall", "qib": "sub_qib", "nii": "sub_nii", "retail": "sub_retail"}


def flatten_case(case: dict) -> dict:
    out: dict = {
        "issue_size_cr": case.get("issue_size_cr"),
        "price_band_high": case.get("price_band_high"),
        "listing_date": case.get("listing_date"),
    }
    s = (case.get("structure") or "").lower()
    if s:
        out["structure"] = "OFS" if s.startswith("ofs") else "Fresh" if s.startswith("fresh") else "Mixed"
        out["ofs_share"] = {"OFS": 1.0, "Fresh": 0.0}.get(out["structure"])
    for k, v in (case.get("subscription") or {}).items():
        if k in _SUB_MAP:
            out[_SUB_MAP[k]] = v
    for k, v in (case.get("fundamentals") or {}).items():
        out["pat_cagr_pct" if k == "pat_cagr_fy24_26_pct" else k] = v
    return {k: v for k, v in out.items() if v is not None and k in ALL_KEYS}


def find_seed(name: str) -> tuple[str, dict] | None:
    if not config.SEED_PATH.exists():
        return None
    data = json.loads(config.SEED_PATH.read_text())
    for group in ("target", "backtest"):
        for key, case in data.get(group, {}).items():
            if name_matches(name, key):
                return key, flatten_case(case)
    return None


def _manual_path(name: str):
    return config.MANUAL_DIR / f"{slug(name)}.json"


def load_manual(name: str) -> dict:
    p = _manual_path(name)
    return json.loads(p.read_text()) if p.exists() else {}


def save_manual(name: str, values: dict) -> None:
    config.ensure_dirs()
    merged = {**load_manual(name), **{key: value for key, value in values.items() if key in ALL_KEYS}}
    _manual_path(name).write_text(json.dumps(merged, indent=2))


# ------------------------------------------------------------------ collect
def _live_selection(db, name, issue):
    """Resolve the current selection before allowing any provider to search by name."""
    from . import calendar, operations

    at = calendar.now()
    target = norm(name)
    matches = {row["issue_id"]: row for row in operations.tracked_issues(db, at)
               if norm(row.get("name", "")) == target}
    candidates = matches.keys()
    selected = (issue or {}).get("issue_id")
    if selected:
        key = operations.canonical_issue(db, selected, at)
        if key not in matches:
            return None, False, "Live collection paused. Review the current IPO selection."
        issue = matches[key]
    elif len(candidates) > 1:
        return None, False, "Ambiguous IPO name. Select an individual issue before live collection."
    elif matches:
        issue = next(iter(matches.values()))

    current = issue or {}
    if operations.invalid_detail_identity(current):
        return issue, False, "The supplied detail URL cannot be fetched safely."
    if len(candidates) > 1:
        if not calendar.detail_url(current.get("detail_url") or ""):
            return issue, False, "Ambiguous IPO name. A confirmed detail URL is required."
        return issue, True, None
    return issue, False, None


def collect(
    name: str,
    *,
    scrape: bool = False,
    screener_url: str | None = None,
    overrides: dict | None = None,
    store: Store | None = None,
    issue: dict | None = None,
) -> Snapshot:
    """Merge sources in priority order: live scrapers, seed data, manual file, overrides."""
    snap = Snapshot(name)

    def selection():
        if store is not None:
            if store.con.in_transaction:
                return issue, False, "Finish pending database writes before live retrieval."
            return _live_selection(store.con, name, issue)
        snapshot = Store.read_snapshot(config.DB_PATH)
        try:
            return _live_selection(snapshot.con, name, issue)
        finally:
            snapshot.con.close()

    if scrape and not config.scrapers_enabled():
        snap.warnings.append("Live fetch requested but disabled by IPO_ENABLE_SCRAPERS=0; skipped.")
    elif scrape:
        issue, direct_only, warning = selection()
        if warning:
            snap.warnings.append(warning)
        else:
            http = PoliteSession()
            url = (issue or {}).get("detail_url")
            providers = [(ChittorgarhFetcher(http), url)]
            if direct_only:
                snap.warnings.append("Duplicate IPO name. Only the selected issue’s detail URL will be fetched.")
            else:
                providers.append((IPOWatchFetcher(http), None))
                if screener_url:
                    providers.append((ScreenerFetcher(http), screener_url))
            collected = []
            for fetcher, address in providers:
                try:
                    data = fetcher.fetch(name, address) if address else fetcher.fetch(name)
                except FetchError as exc:
                    snap.warnings.append(f"{fetcher.name}: {exc}")
                else:
                    collected.append((fetcher.name, data, calendar.now()))
                # Validate again before accepting results or starting another provider.
                current, restricted, warning = selection()
                identity = ("issue_id", "name", "detail_url")
                if (warning or restricted != direct_only or
                        any((current or {}).get(field) != (issue or {}).get(field) for field in identity)):
                    collected.clear()
                    snap.warnings.append(warning or "IPO selection changed during retrieval. Refresh and retry.")
                    issue = current
                    break
                issue = current
            for source, data, fetched in collected:
                fields = present_fields(data)
                for key, value in fields.items():
                    snap.set(key, value, source, overwrite=True, fetched_at=fetched.isoformat())
                if store is not None and issue:
                    with store.con:
                        if fields.keys() & set(SUB_COLS):
                            save_subscription(store.con, issue, fields, fetched, source)
                        if fields.keys() & set(FUNDAMENTAL_KEYS + FUNDAMENTAL_CONTEXT_KEYS):
                            save_financials(store.con, issue["issue_id"], fields, fetched, source)

    if store is not None and issue:
        for key, info in live_subscription_fields(store.con, issue["issue_id"], calendar.now()).items():
            snap.set(key, info["value"], info["source"], overwrite=True, fetched_at=info["observed_at"])

    for key, value in (issue or {}).items():
        if key in ALL_KEYS:
            snap.set(key, value, "Chittorgarh schedule")

    seed = find_seed(name)
    if seed:
        key, vals = seed
        for k, v in vals.items():
            snap.set(k, v, f"seed data '{key}' (web research, 2026-10-18)")

    for k, v in load_manual(name).items():
        snap.set(k, v, "manual file", overwrite=True)
    for k, v in (overrides or {}).items():
        snap.set(k, v, "user override", overwrite=True)

    return snap


# ------------------------------------------------------------------ analyse
def analyse(snap: Snapshot, models="auto") -> dict:
    v = snap.values()
    if models == "auto":
        models = load_models()
    rep: dict = {"name": snap.name, "warnings": list(snap.warnings), "provenance": snap.provenance(), "notes": []}

    missing = snap.missing_short_term()
    rep["missing_short_term"] = missing
    rep["ml"] = predict_one(models, v) if not missing else None
    rep["headline_gain"] = None
    rep["ml_status"] = None
    if not missing:
        ml = rep["ml"]
        if ml:
            rep["headline_gain"] = ml["q50"]
            rep["basis"] = (
                f"Median estimate from the {ml['tier']}-issue model, "
                f"trained on {ml['n_train']} historical IPOs"
            )
            rep["short_verdict"] = short_verdict(rep["headline_gain"])
        else:
            rep["ml_status"] = (
                "No compatible listing model is available for this issue-size tier. "
                "Run ipo train with eligible history."
            )

    fundamentals = {
        k: v.get(k)
        for k in FUNDAMENTAL_KEYS + FUNDAMENTAL_CONTEXT_KEYS
    }
    rep["long_term"] = long_term(fundamentals)
    return rep


def run(
    name: str,
    *,
    scrape: bool = False,
    screener_url: str | None = None,
    overrides: dict | None = None,
    save: bool = False,
    issue: dict | None = None,
) -> dict:
    store = Store()
    if save and overrides:
        save_manual(name, overrides)
    snap = collect(name, scrape=scrape, screener_url=screener_url, overrides=overrides, store=store, issue=issue)
    rep = analyse(snap)
    stored_report = dict(rep, provenance=[row for row in rep["provenance"] if row["field"] not in SUB_COLS])
    store.save_snapshot(name, stored_report)
    return rep
