"""Versioned synthetic website projection and local atomic publication."""
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

from .checkpoints import milestone_roles
from .observation_time import IST, calendar_status, instant, opening_eligible
from .venues import benchmark

CALENDAR_FIELDS = {"name", "opening_date", "closing_date", "listing_date", "source_status",
                   "exchanges", "price_band_low", "price_band_high", "issue_size_cr"}
SUBSCRIPTIONS = ("sub_overall", "sub_qib", "sub_nii", "sub_retail")
FINANCIALS = ("latest_total_income_cr", "latest_annual_pat_cr", "latest_net_worth_cr")
CATEGORIES = {"calendar", "schedule", "subscription", "financial", "milestone", "outcome", "gain"}
LABELS = {"Fictional calendar", "Fictional issuer", "Fictional exchange"}
WITHHELD = dict(availability="withheld", reason="ml_deferred", values=None)
ID = re.compile(r"(?:fictional|chittorgarh):[0-9]+")
DIGEST = re.compile(r"[a-f0-9]{64}")
STATUS = {"withdrawn", "postponed", "suspended", "listed", "upcoming", "closed", "awaiting dates", "closing today", "open"}
REASONS = {"undefined_percentage", "missing_listing_date", "not_due", "unconfirmed_venue",
           "missing_nse_open", "missing_bse_open", "missing_final_issue_price", "outcome_pending",
           "invalid_latest_outcome", "rights_withheld"}


class PublicationError(ValueError):
    pass


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(value).hexdigest()


def stamp(at):
    from datetime import timezone
    return at.astimezone(timezone.utc).isoformat(timespec="microseconds")


def cutoff(value):
    try:
        if at := instant(value):
            from zoneinfo import ZoneInfo
            at.astimezone(ZoneInfo("Asia/Kolkata"))
            return at
    except (ValueError, OverflowError):
        pass
    raise PublicationError("invalid_cutoff")


def require(test):
    if not test:
        raise PublicationError("publication_invalid")


def keys(obj, required, optional=()):
    return (isinstance(obj, dict) and set(required) <= obj.keys()
            and obj.keys() <= set(required) | set(optional))


def text_item(value):
    return (isinstance(value, str) and 0 < len(value) <= 160
            and not any(ord(c) < 32 or c in "<>/\\?" for c in value))


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def day(value):
    return isinstance(value, str) and date.fromisoformat(value).isoformat() == value


def nullable(test, value):
    return value is None or bool(test(value))


def field_value(value, kind, documented=False):
    names = {"value", "unit", "observed_at", "source", "availability", "carried"}
    if kind == "financial":
        names |= {"period", "basis"}
    if documented:
        names |= {"published_at", "ingested_at"}
    require(keys(value, names))
    require(type(value["carried"]) is bool)
    unit = {"financial": {"INR crore", None}, "subscription": {"multiple"}, "price": {"INR/share"}}[kind]
    require(value["unit"] in unit)
    if value["availability"] == "available":
        require(number(value["value"]) and instant(value["observed_at"]) and value["source"] in LABELS)
    else:
        require(value["availability"] in {"missing", "rights_withheld"}
                and all(value[k] is None for k in ("value", "observed_at", "source")) and not value["carried"])
    if kind == "financial":
        if value["availability"] != "available":
            require(all(value[k] is None for k in ("unit", "period", "basis")))
        require(nullable(lambda x: isinstance(x, str) and re.fullmatch(r"(?:FY)?\s*\d{2,4}(?:[- /]\d{2,4})?", x), value["period"]))
        require(value["basis"] in {"standalone", "consolidated", None})
    if documented:
        require(instant(value["published_at"]) <= instant(value["observed_at"]) <= instant(value["ingested_at"]))


def summarize(issues, at):
    from zoneinfo import ZoneInfo
    local_day = at.astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat()
    verified = [i["outcome"] for i in issues if i["outcome"]["status"] == "verified"]
    pending = sum(i["outcome"]["status"] != "verified" and bool(i["listing_date"])
                  and i["listing_date"] <= local_day
                  and i["status"] not in {"suspended", "withdrawn", "postponed"} for i in issues)
    pct = [r["listing_open_gain_pct"] for r in verified if r["listing_open_gain_pct"] is not None]
    gains = [r["listing_open_gain_rupees"] for r in verified]
    dates = [r["listing_date"] for r in verified]
    return dict(verified=len(verified), pending=pending, positive=sum(g > 0 for g in gains),
                negative=sum(g < 0 for g in gains), flat=sum(g == 0 for g in gains),
                percentage_count=len(pct), mean_pct=statistics.mean(pct) if pct else None,
                median_pct=statistics.median(pct) if pct else None,
                start_date=min(dates, default=None), end_date=max(dates, default=None))


def semantic(doc):
    return {k: v for k, v in doc.items() if k not in {"revision_id", "as_of", "published_at", "activated_at"}}


def validate(doc):
    if not isinstance(doc, dict) or type(doc.get("schema_version")) is not int or doc["schema_version"] not in (1, 2):
        raise PublicationError("unsupported_schema")
    try:
        _validate(doc)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        raise PublicationError("publication_invalid") from None
    return doc


def _validate(doc):
    v2 = doc["schema_version"] == 2
    require(keys(doc, {"schema_version", "revision_id", "as_of", "published_at", "timezone", "currency",
                       "kind", "freshness", "issues", "results", "forecasts", "accuracy", "attribution"} | ({"activated_at"} if v2 else set()),
                 {"next_refresh_at"}))
    at = cutoff(doc["as_of"])
    require(at <= cutoff(doc["published_at"]))
    if v2:
        require(cutoff(doc["published_at"]) <= cutoff(doc["activated_at"]))
    require(nullable(instant, doc.get("next_refresh_at")))
    require(doc["timezone"] == "Asia/Kolkata" and doc["currency"] == "INR" and doc["kind"] == "synthetic")
    require(doc["forecasts"] == doc["accuracy"] == WITHHELD)
    labels = doc["attribution"]
    require(isinstance(labels, list) and labels == sorted(set(labels)) and set(labels) <= LABELS)
    f = doc["freshness"]
    require(keys(f, {"calendar_full_at", "calendar_attempt_at", "calendar_attempt_result"}))
    require(all(nullable(lambda x: instant(x) and instant(x) <= at, f[k])
                for k in ("calendar_full_at", "calendar_attempt_at")))
    result = f["calendar_attempt_result"]
    full, attempt = instant(f["calendar_full_at"]), instant(f["calendar_attempt_at"])
    require(result in {None, "failed", "partial", "complete"})
    require((result is None) == (attempt is None))
    require(full is None or (attempt and full <= attempt))
    if result == "complete":
        require(full == attempt)
    require(isinstance(doc["issues"], list))
    for issue in doc["issues"]:
        _validate_issue(issue, at, labels, v2)
    ids = [i["issue_id"] for i in doc["issues"]]
    require(ids == sorted(set(ids)))
    require(encode(doc["results"]) == encode(summarize(doc["issues"], at)))
    require(doc["revision_id"] == digest(encode(semantic(doc))))


def _validate_issue(i, at, labels, v2):
    require(keys(i, {"issue_id", "name", "status", "visible", "opening_date", "closing_date", "listing_date",
                     "exchanges", "price_band_low", "price_band_high", "issue_size_cr", "financials",
                     "subscriptions", "milestones", "outcome", "schedule", "data_quality", "calendar_source"}
                 | ({"calendar_receipts"} if v2 else set())))
    if v2:
        receipts = i["calendar_receipts"]
        require(keys(receipts, {"name"}, CALENDAR_FIELDS))
        require(receipts["name"]["source"] == i["calendar_source"])
        for name in CALENDAR_FIELDS - {"source_status", "exchanges"}:
            require((i[name] is not None) == (name in receipts))
        require(not i["exchanges"] or "exchanges" in receipts)
        for receipt in receipts.values():
            require(keys(receipt, {"source", "observed_at", "ingested_at", "carried"})
                    and receipt["source"] in labels and type(receipt["carried"]) is bool
                    and cutoff(receipt["observed_at"]) <= at
                    and nullable(lambda t: cutoff(receipt["observed_at"]) <= cutoff(t) <= at, receipt["ingested_at"]))
    require(ID.fullmatch(i["issue_id"]) and text_item(i["name"]) and i["status"] in STATUS
            and type(i["visible"]) is bool and i["calendar_source"] in labels)
    require(all(nullable(day, i[k]) for k in ("opening_date", "closing_date", "listing_date")))
    require(isinstance(i["exchanges"], list) and i["exchanges"] == sorted(set(i["exchanges"]))
            and set(i["exchanges"]) <= {"BSE", "NSE"})
    require(all(nullable(number, i[k]) for k in ("price_band_low", "price_band_high", "issue_size_cr")))
    require(i["data_quality"] in ([], ["financial_statement_incomplete"]))
    for name, fields, kind in (("subscriptions", SUBSCRIPTIONS, "subscription"),
                               ("financials", FINANCIALS, "financial")):
        require(keys(i[name], fields))
        for v in i[name].values():
            field_value(v, kind)
            require(v["source"] is None or (v["source"] in labels and instant(v["observed_at"]) <= at))
    _validate_milestones(i["schedule"], i["milestones"], at, labels)
    outcome = i["outcome"]
    _validate_outcome(outcome, at, labels)
    require(outcome["listing_date"] == i["listing_date"])
    # Explicit NSE always settles the benchmark, even before prices arrive.
    # A public BSE-only array can also come from BSE plus an unknown venue.
    expected = benchmark(" ".join(i["exchanges"]))
    if expected == "NSE" or outcome["listing_open_exchange"] is not None:
        require(outcome["listing_open_exchange"] == expected)
    if outcome["listing_open_price"] is not None:
        require(outcome["listing_open_exchange"])
        if i["listing_date"]:
            receipt = outcome["field_receipts"]["listing_open_price"]
            require(opening_eligible(instant(receipt["observed_at"]), i["listing_date"]))
    if outcome["status"] == "verified":
        require(i["status"] == "listed")
        require(i["listing_date"] and i["listing_date"] <= instant(outcome["verified_at"]).astimezone(IST).date().isoformat())
        require(all(instant(v["observed_at"]) <= instant(outcome["verified_at"])
                    for v in outcome["field_receipts"].values()))
    elif i["status"] in {"withdrawn", "postponed", "suspended", "listed"}:
        require(not v2 or "source_status" in i["calendar_receipts"])
    else:
        require(i["status"] == calendar_status(i, at))


def _validate_milestones(schedule, milestones, at, labels):
    opening, closes = None, []
    if schedule is not None:
        require(keys(schedule, {"source", "observed_at", "sessions"}) and schedule["source"] in labels
                and instant(schedule["observed_at"]) <= at and isinstance(schedule["sessions"], list)
                and schedule["sessions"])
        for session in schedule["sessions"]:
            require(keys(session, {"opens_at", "closes_at"}))
            end = cutoff(session["closes_at"])
            day = end.astimezone(IST).date()
            require(not closes or closes[-1].astimezone(IST).date() < day)
            if session["opens_at"] is not None:
                start = cutoff(session["opens_at"])
                require(start < end and start.astimezone(IST).date() == day)
                if not closes:
                    opening = start
            closes.append(end)
    require(isinstance(milestones, list))
    previous = None
    for milestone in milestones:
        require(keys(milestone, {"event_at", "roles", "fields"}))
        event = cutoff(milestone["event_at"])
        require((previous is None or previous < event) and event <= at
                and isinstance(milestone["roles"], list) and milestone["roles"] == sorted(set(milestone["roles"]))
                and bool(milestone["roles"]) and set(milestone["roles"]) <= milestone_roles(event, opening, closes)
                and keys(milestone["fields"], (), SUBSCRIPTIONS) and bool(milestone["fields"]))
        for v in milestone["fields"].values():
            field_value(v, "subscription", documented=True)
            require(v["source"] in labels and event <= instant(v["published_at"]) and instant(v["ingested_at"]) <= at)
        previous = event


def pending_reason(at, listing, venue, opening, issue, state):
    if not listing:
        return "missing_listing_date"
    if listing > at.astimezone(IST).date().isoformat():
        return "not_due"
    if not venue:
        return "unconfirmed_venue"
    if opening is None:
        return f"missing_{venue.lower()}_open"
    if issue is None:
        return "missing_final_issue_price"
    return state


def _validate_outcome(o, at, labels):
    prices = ("final_issue_price", "listing_open_price")
    gains = ("listing_open_gain_rupees", "listing_open_gain_pct")
    require(keys(o, {"status", "reason", "listing_date", "listing_open_exchange", "verified_at", "revision",
                     "field_receipts", *prices, *gains}))
    require(o["status"] in {"verified", "outcome_pending", "invalid_latest_outcome"}
            and nullable(lambda s: s in REASONS, o["reason"]) and nullable(day, o["listing_date"])
            and o["listing_open_exchange"] in {None, "NSE", "BSE"})
    require(all(nullable(number, o[k]) for k in (*prices, *gains)))
    require(keys(o["field_receipts"], (), prices))
    for key, v in o["field_receipts"].items():
        field_value(v, "price")
        require(v["value"] == o[key] and v["source"] in labels and instant(v["observed_at"]) <= at)
    require(all(o[k] is None or k in o["field_receipts"] for k in prices))
    if o["status"] == "verified":
        issue, opening = (o[k] for k in prices)
        require(issue is not None and opening is not None and o["listing_open_exchange"] is not None
                and instant(o["verified_at"]) <= at and DIGEST.fullmatch(o["revision"]))
        gain = opening - issue
        require(o[gains[0]] == gain and o[gains[1]] == (gain / issue * 100 if issue else None)
                and o["reason"] == (None if issue else "undefined_percentage"))
    else:
        require(all(o[k] is None for k in (*gains, "verified_at", "revision")) and o["reason"] in REASONS)
        # Only the publisher knows the private permission decision.
        if o["reason"] != "rights_withheld":
            expected = pending_reason(at, o["listing_date"], o["listing_open_exchange"],
                                      o["listing_open_price"], o["final_issue_price"], o["status"])
            require(o["reason"] == expected)


def policy(value):
    if (not keys(value, {"kind", "issues", "sources"}, {"epoch"}) or value["kind"] != "synthetic"
            or type(value.get("epoch", 1)) is not int or value.get("epoch", 1) < 1
            or not isinstance(value["issues"], list) or any(not isinstance(k, str) or not ID.fullmatch(k) for k in value["issues"])
            or not isinstance(value["sources"], dict)):
        raise PublicationError("permission_denied")
    for source, rule in value["sources"].items():
        if (not isinstance(source, str) or not source or not keys(rule, {"label", "categories"})
                or not isinstance(rule["label"], str) or rule["label"] not in LABELS or not isinstance(rule["categories"], list)
                or any(not isinstance(c, str) for c in rule["categories"])
                or not set(rule["categories"]) <= CATEGORIES):
            raise PublicationError("permission_denied")
    return dict(value, epoch=value.get("epoch", 1), issues=sorted(set(value["issues"])),
                sources={k: dict(v, categories=sorted(set(v["categories"]))) for k, v in value["sources"].items()})


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs))
        return obj

    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        encode(obj)  # Reject lone surrogates, infinities and NaN at any depth.
        return obj
    except (ValueError, OverflowError, RecursionError):
        raise PublicationError("invalid_json") from None


def load(path):
    return decode(Path(path).read_bytes())


def label_for(rules, source, category):
    if rule := rules["sources"].get(source):
        if category in rule["categories"]:
            return rule["label"]
    return None


def project_fields(rows, names, kind, rules, clock):
    latest, supplied = clock
    result = {}
    for name in names:
        row = rows.get(name)
        label = label_for(rules, row["source"], kind) if row else None
        unit = "multiple" if kind == "subscription" else None
        value = dict(value=None, unit=unit, observed_at=None, source=None, carried=False,
                     availability="rights_withheld" if row else "missing")
        if label:
            value.update(value=row["value"], observed_at=row["observed_at"], source=label,
                         availability="available", carried=bool(latest and
                             (instant(row["observed_at"]) < latest or
                              (instant(row["observed_at"]) == latest and name not in supplied))))
        if kind == "financial":
            scope = row if label else {}
            period = scope.get("period")
            units = scope.get("units")
            value.update(period=period if isinstance(period, str) and
                         re.fullmatch(r"(?:FY)?\s*\d{2,4}(?:[- /]\d{2,4})?", period) else None,
                         basis=scope.get("basis") if scope.get("basis") in ("standalone", "consolidated") else None,
                         unit="INR crore" if units in ("crore", "INR crore") else None)
        result[name] = value
    return result
