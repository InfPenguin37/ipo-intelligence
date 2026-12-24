"""Local operational storage and refresh jobs. All recorded instants are UTC."""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone

from . import calendar, config
from .calendar import IST
from .fetchers import ChittorgarhFetcher, FetchError
from .ml.features import SUB_COLS
from .schema import FUNDAMENTAL_CONTEXT_KEYS, FUNDAMENTAL_KEYS

SCHEMA = """
CREATE TABLE IF NOT EXISTS ipos (
    id TEXT PRIMARY KEY, data TEXT NOT NULL, observed_at TEXT NOT NULL, active INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS refresh_log (
    id INTEGER PRIMARY KEY, job TEXT, issue_id TEXT, attempted_at TEXT, source TEXT,
    success INTEGER, message TEXT
);
CREATE INDEX IF NOT EXISTS refresh_by_job ON refresh_log(job, issue_id, id);
CREATE TABLE IF NOT EXISTS financial_snapshots (
    issue_id TEXT REFERENCES ipos(id), observed_at TEXT, source TEXT, data TEXT,
    PRIMARY KEY(issue_id, observed_at)
);
CREATE TABLE IF NOT EXISTS subscription_snapshots (
    issue_id TEXT REFERENCES ipos(id), window TEXT, observed_at TEXT, source TEXT,
    data TEXT, confirmation TEXT, PRIMARY KEY(issue_id, window)
);
CREATE TABLE IF NOT EXISTS predictions (
    forecast_id TEXT PRIMARY KEY, issue_id TEXT REFERENCES ipos(id), origin TEXT NOT NULL,
    forecasted_at TEXT, checkpoint TEXT, model_version TEXT, artifact_id TEXT,
    tier TEXT, payload TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS official_checkpoint
    ON predictions(issue_id, checkpoint, artifact_id) WHERE origin='scheduled';
CREATE TRIGGER IF NOT EXISTS protect_predictions BEFORE UPDATE ON predictions
BEGIN SELECT RAISE(ABORT, 'Forecast evidence is immutable'); END;
CREATE TABLE IF NOT EXISTS forecast_opportunities (
    issue_id TEXT, checkpoint TEXT, artifact_id TEXT, tier TEXT, listing_date TEXT,
    PRIMARY KEY(issue_id, checkpoint, artifact_id)
);
CREATE TABLE IF NOT EXISTS listing_outcomes (
    revision INTEGER PRIMARY KEY, issue_id TEXT REFERENCES ipos(id), verified_at TEXT,
    listing_date TEXT, source TEXT, evidence TEXT, listing_open_exchange TEXT,
    final_issue_price REAL, listing_open_price REAL, listing_open_gain_rupees REAL,
    listing_open_gain_pct REAL
);
CREATE INDEX IF NOT EXISTS latest_outcome ON listing_outcomes(issue_id, revision);
CREATE TABLE IF NOT EXISTS collection_evidence (
    id INTEGER PRIMARY KEY,
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    kind TEXT NOT NULL,
    ingested_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    UNIQUE(issue_id, kind, payload)
);
CREATE INDEX IF NOT EXISTS collection_evidence_by_issue ON collection_evidence(issue_id, kind, id);
CREATE TABLE IF NOT EXISTS collection_decisions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    checkpoint TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(issue_id, checkpoint)
);
CREATE TABLE IF NOT EXISTS checkpoint_decision_revisions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    checkpoint TEXT NOT NULL,
    event_at TEXT NOT NULL,
    payload TEXT NOT NULL,
    PRIMARY KEY(issue_id, checkpoint, event_at)
);
CREATE TABLE IF NOT EXISTS observation_expectations (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    job TEXT NOT NULL,
    window_key TEXT NOT NULL,
    schedule_key TEXT NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    first_known_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    basis TEXT NOT NULL,
    PRIMARY KEY(issue_id, job, window_key, schedule_key)
);
CREATE TABLE IF NOT EXISTS expectation_supersessions (
    issue_id TEXT NOT NULL,
    job TEXT NOT NULL,
    window_key TEXT NOT NULL,
    schedule_key TEXT NOT NULL,
    ended_at TEXT NOT NULL,
    PRIMARY KEY(issue_id, job, window_key, schedule_key)
);
CREATE TABLE IF NOT EXISTS issue_identity_review (
    issue_id TEXT PRIMARY KEY REFERENCES ipos(id),
    candidates TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_observations (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    observed_at TEXT NOT NULL,
    source TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY(issue_id, observed_at, data)
);
"""


def stamp(instant):
    return instant.astimezone(timezone.utc).isoformat(timespec="microseconds")


def log(db, job, instant, source, message="", success=True, issue_id=""):
    db.execute("INSERT INTO refresh_log(job,issue_id,attempted_at,source,success,message) VALUES(?,?,?,?,?,?)",
               (job, issue_id, stamp(instant), source, success, message))


def issues(db):
    return [dict(json.loads(data), issue_id=key, observed_at=observed)
            for key, data, observed in db.execute("SELECT id,data,observed_at FROM ipos WHERE active=1")]


def tracked_issues(db):
    return [dict(json.loads(data), issue_id=key, observed_at=observed, visible=bool(active))
            for key, data, observed, active in db.execute(
                """SELECT id,data,observed_at,active FROM ipos
                   WHERE NOT EXISTS (SELECT 1 FROM issue_identity_review r WHERE r.issue_id=ipos.id)
                   ORDER BY id""")]


def tracked_issue(db, issue_id):
    return next((item for item in tracked_issues(db) if item["issue_id"] == issue_id), None)


def refresh_calendar(db, force=False, fetcher=None, instant=None):
    instant = instant or calendar.now()
    local = instant.astimezone(IST)
    due = local.replace(hour=7, minute=0, second=0, microsecond=0)
    if local < due:
        due -= timedelta(days=1)
    last = db.execute("""SELECT attempted_at,source FROM refresh_log WHERE job='calendar'
                         AND success=1 AND message='' ORDER BY id DESC LIMIT 1""").fetchone()
    attempt = db.execute("""SELECT attempted_at,success,message FROM refresh_log
                            WHERE job='calendar' ORDER BY id DESC LIMIT 1""").fetchone()
    failed = attempt and not attempt[1]
    partial = attempt and attempt[1] and attempt[2]
    retry = not attempt or instant - datetime.fromisoformat(attempt[0]) >= timedelta(minutes=5)
    state = "cached" if last else "unavailable"
    error = attempt[2] if attempt else ""
    if error and not failed:
        state = "partial"
    if failed and last:
        state = "stale"
    if not config.scrapers_enabled():
        state = "disabled"
    elif retry and (force or failed or partial or not last or datetime.fromisoformat(last[0]) < due):
        fetcher = fetcher or ChittorgarhFetcher()
        try:
            visible = fetcher.fetch_active_ipo_schedule()
            rows = getattr(fetcher, "calendar_rows", visible)
            source = getattr(fetcher, "calendar_source", "Chittorgarh JSON")
            warning = getattr(fetcher, "calendar_warning", None)
            if warning and last and source == "Chittorgarh HTML":
                raise FetchError(warning)
            with db:
                if not warning:
                    db.execute("UPDATE ipos SET active=0")
                for item in rows:
                    key = calendar.identity(item)
                    existing = db.execute("SELECT id,data FROM ipos WHERE id<>?", (key,)).fetchall()
                    candidates = []
                    url = item.get("detail_url")
                    for other, raw in existing:
                        previous = json.loads(raw)
                        if url and calendar.detail_url(url) == calendar.detail_url(previous.get("detail_url") or ""):
                            candidates.append(other)
                        elif (not item.get("source_id") or not previous.get("source_id")) and (
                                item["name"].casefold().strip() == previous["name"].casefold().strip()):
                            candidates.append(other)
                    if url and len(candidates) == 1:
                        other = candidates[0]
                        prior = json.loads(db.execute("SELECT data FROM ipos WHERE id=?", (other,)).fetchone()[0])
                        if calendar.detail_url(url) == calendar.detail_url(prior.get("detail_url") or ""):
                            key, candidates = other, []
                    observation = json.dumps(item, sort_keys=True)
                    settled = db.execute("SELECT 1 FROM listing_outcomes WHERE issue_id=?", (key,)).fetchone()
                    if settled:
                        db.execute("INSERT OR IGNORE INTO calendar_observations VALUES (?,?,?,?)",
                                   (key, stamp(instant), source, observation))
                        continue
                    if warning and db.execute("SELECT 1 FROM ipos WHERE id=?", (key,)).fetchone():
                        db.execute("INSERT OR IGNORE INTO calendar_observations VALUES (?,?,?,?)",
                                   (key, stamp(instant), source, json.dumps(item, sort_keys=True)))
                        continue
                    db.execute("""INSERT INTO ipos VALUES (?,?,?,1)
                        ON CONFLICT(id) DO UPDATE SET data=excluded.data,
                        observed_at=excluded.observed_at,active=1""",
                        (key, json.dumps(item), stamp(instant)))
                    db.execute("INSERT OR IGNORE INTO calendar_observations VALUES (?,?,?,?)",
                               (key, stamp(instant), source, json.dumps(item, sort_keys=True)))
                    if candidates and not item.get("source_id"):
                        db.execute("INSERT OR IGNORE INTO issue_identity_review VALUES (?,?)",
                                   (key, json.dumps(sorted(candidates))))
                log(db, "calendar", instant, source, warning or "")
            if not warning:
                last = (stamp(instant), source)
            state, error = ("partial" if warning else "live"), warning or ""
        except FetchError as exc:
            with db:
                log(db, "calendar", instant, "Chittorgarh", str(exc), False)
            state, error = ("stale" if last else "unavailable"), str(exc)
    return {"state": state, "error": error, "source": last[1] if last else None,
            "as_of": last[0] if last else None, "items": calendar.active(issues(db), instant)}


def save_subscription(db, item, data, instant, source, confirmation=None):
    values = {k: data[k] for k in SUB_COLS if data.get(k) is not None}
    if not values or any(not math.isfinite(v) or v < 0 for v in values.values()):
        raise ValueError("Missing or invalid subscription figures")
    local = instant.astimezone(IST)
    window = confirmation or stamp(local.replace(minute=local.minute // 30 * 30, second=0, microsecond=0))
    return db.execute("INSERT OR IGNORE INTO subscription_snapshots VALUES(?,?,?,?,?,?)",
                      (item["issue_id"], window, stamp(instant), source,
                       json.dumps(values), confirmation)).rowcount


CORE_FINANCIALS = {"latest_total_income_cr", "latest_annual_pat_cr", "latest_net_worth_cr"}


def financial_revision_at(db, issue_id):
    """Return the latest substantive set of issuer terms observed in the feed."""
    previous = None
    revision = None
    relevant = ("detail_url", "issue_size_cr", "price_band_low", "price_band_high", "ofs_share")
    for observed, payload in db.execute("""SELECT observed_at,data FROM calendar_observations
        WHERE issue_id=? ORDER BY julianday(observed_at),observed_at,data""", (issue_id,)):
        row = json.loads(payload)
        fingerprint = tuple(row.get(field) for field in relevant)
        if fingerprint != previous:
            revision = datetime.fromisoformat(observed)
            previous = fingerprint
    return revision


def financial_refresh_window(db, item, at):
    latest = db.execute("""SELECT data, observed_at FROM financial_snapshots WHERE issue_id=?
                           ORDER BY julianday(observed_at) DESC LIMIT 1""",
                        (item["issue_id"],)).fetchone()
    revision = financial_revision_at(db, item["issue_id"])
    local = at.astimezone(IST)
    day_start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if not latest or not all(json.loads(latest[0]).get(field) is not None for field in CORE_FINANCIALS):
        return max(day_start, revision) if revision else day_start
    return revision if revision and revision > datetime.fromisoformat(latest[1]) else None


def refresh_details(db, subscriptions=False, fetcher=None, instant=None, issue_ids=None, force=False):
    """The caller schedules market-hour jobs. Final snapshots require explicit confirmation."""
    if not config.scrapers_enabled():
        raise ValueError("Live collection disabled")
    fetcher = fetcher or ChittorgarhFetcher()
    job = "subscriptions" if subscriptions else "financials"
    results = {}
    for item in tracked_issues(db) if issue_ids is not None else issues(db):
        at = instant or calendar.now()
        local = at.astimezone(IST)
        day = local.date().isoformat()
        key, url = item["issue_id"], item.get("detail_url")
        if issue_ids is not None and key not in issue_ids:
            continue
        if not url or calendar.status(item, at) in ("withdrawn", "postponed", "suspended", "listed", "awaiting dates"):
            continue
        if (item.get("listing_date") and day >= item["listing_date"]) or (
            not item.get("listing_date") and calendar.status(item, at) == "closed"
        ):
            continue
        if subscriptions:
            from .collection_evidence import schedule_at
            from .observation_jobs import slot_floor, subscription_windows

            schedule = schedule_at(db, key, at) if issue_ids is not None else None
            since = slot_floor(local)
            if schedule:
                matching = next((window for window in subscription_windows(schedule)
                                 if window[1] <= at < window[2]), None)
                if matching is None:
                    continue
                _, _, window_end, _ = matching
            else:
                if (not item.get("visible", True) or local.weekday() >= 5
                        or calendar.status(item, at) not in ("open", "closing today")
                        or not config.MONITOR_FROM <= local.strftime("%H:%M") < config.MONITOR_UNTIL):
                    continue
                window_end = since + timedelta(minutes=30)
        else:
            since = financial_refresh_window(db, item, at)
            if not force and since is None:
                continue
        attempt = db.execute("""SELECT attempted_at,success FROM refresh_log WHERE job=? AND issue_id=?
                                ORDER BY id DESC LIMIT 1""", (job, key)).fetchone()
        if attempt and not attempt[1] and at - datetime.fromisoformat(attempt[0]) < timedelta(minutes=5):
            continue
        if not force and db.execute("""SELECT 1 FROM refresh_log WHERE job=? AND issue_id=?
                         AND success=1 AND julianday(attempted_at)>=julianday(?)""",
                                    (job, key, stamp(since))).fetchone():
            continue
        try:
            method = "fetch_subscriptions" if subscriptions else "fetch_financials"
            fetch = getattr(fetcher, method, None) or fetcher.fetch
            data = fetch(item["name"], url)
            observed = instant or calendar.now()
            if subscriptions:
                if not since <= observed < window_end:
                    raise ValueError("Reading arrived after its requested window")
                save_subscription(db, item, data, observed, url)
            else:
                values = {k: data[k] for k in FUNDAMENTAL_KEYS + FUNDAMENTAL_CONTEXT_KEYS if k in data}
                if not values:
                    raise ValueError("No financial fields")
                encoded = json.dumps(values, sort_keys=True)
                latest = db.execute("""SELECT data FROM financial_snapshots WHERE issue_id=?
                    ORDER BY observed_at DESC LIMIT 1""", (key,)).fetchone()
                if not latest or latest[0] != encoded or CORE_FINANCIALS <= values.keys():
                    db.execute("INSERT OR IGNORE INTO financial_snapshots VALUES(?,?,?,?)",
                               (key, stamp(observed), url, encoded))
            log(db, job, observed, url, issue_id=key)
            results[key] = "ok"
        except (FetchError, ValueError) as exc:
            log(db, job, at, url, str(exc), False, key)
            results[key] = str(exc)
        db.commit()
    return results
