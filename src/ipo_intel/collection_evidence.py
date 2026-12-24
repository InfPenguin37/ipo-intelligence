"""Append-only, operator-reviewed evidence for live and research checkpoints."""
from collections import defaultdict
import json

from .checkpoints import available_times, bidding_sessions, checkpoint_event, decision_digest, documented_times, instant, session_window
from .feature_availability import BASES, CORE, SUBSCRIPTIONS, feature_value, select_features
from .operations import canonical_issue, issue_aliases, stamp


def add_record(db, kind, record, at):
    return db.execute("""INSERT OR IGNORE INTO collection_evidence
        (issue_id, kind, ingested_at, payload) VALUES (?,?,?,?)""",
        (record["issue_id"], kind, stamp(at), json.dumps(record, sort_keys=True, allow_nan=False))).rowcount


def records(db, issue_id, kind, as_of=None):
    keys = issue_aliases(db, issue_id, as_of)
    return [dict(json.loads(payload), ingested_at=at) for key in keys for payload, at in db.execute(
        "SELECT payload,ingested_at FROM collection_evidence WHERE issue_id=? AND kind=? ORDER BY id", (key, kind)
    )]


def import_evidence(db, bundle, at):
    if (not isinstance(bundle, dict) or type(bundle.get("schema_version")) is not int
            or bundle["schema_version"] != 1):
        raise ValueError("Expected collection evidence schema version 1")
    written = 0
    with db:
        for field, kind in (("schedules", "schedule"), ("observations", "observation")):
            entries = bundle.get(field, [])
            if not isinstance(entries, list):
                raise ValueError(f"{field} must be an array")
            for record in entries:
                if not isinstance(record, dict):
                    raise ValueError(f"Invalid {kind} record")
                times = documented_times(record)
                if not times or times[1] > at:
                    raise ValueError("Require source, revision and valid publication and observation times")
                if not db.execute("SELECT 1 FROM ipos WHERE id=?", (record.get("issue_id"),)).fetchone():
                    raise ValueError("Evidence must refer to an existing issue ID")
                if kind == "observation":
                    feature = record.get("feature")
                    if feature not in BASES or record.get("basis") != BASES[feature] or feature_value(feature, record.get("value")) is None:
                        raise ValueError("Unsupported feature, basis or value")
                    if feature in SUBSCRIPTIONS:
                        schedule = schedule_at(db, record["issue_id"], at)
                        item = json.loads(db.execute("SELECT data FROM ipos WHERE id=?",
                                                     (record["issue_id"],)).fetchone()[0])
                        if not schedule or not item.get("listing_date"):
                            raise ValueError("Confirmation requires documented sessions and listing date")
                        _, close = session_window(dict(schedule, checkpoint=record.get("checkpoint")),
                                                  times[1], item["listing_date"])
                        if not close or instant(record.get("session_close")) != close or times[0] < close:
                            raise ValueError("Confirmation does not match a documented close")
                elif not bidding_sessions(record):
                    raise ValueError("Require an ordered issue-specific bidding schedule")
                written += add_record(db, kind, {k: v for k, v in record.items() if k != "ingested_at"}, at)
    return written


def schedule_at(db, issue_id, at):
    return select_schedule(records(db, canonical_issue(db, issue_id, at), "schedule", at), at)


def select_schedule(schedules, at):
    available = []
    for row in schedules:
        times = available_times(row, at)
        if times:
            available.append((times[0], row))
    if not available:
        return None
    last_published = max(time for time, _ in available)
    latest = [row for time, row in available if time == last_published]
    schedules = {(instant(row["bid_open"]), tuple(map(instant, row["session_closes"])),
                  tuple(map(instant, row.get("session_opens", [])))) for row in latest}
    return min(latest, key=lambda row: (row["source"], row["revision"], row["ingested_at"])) if len(schedules) == 1 else None


def checkpoint_inputs(db, item, checkpoint, at):
    if item.get("source_status") in ("withdrawn", "postponed", "suspended", "listed"):
        return None, {}, "Issue unavailable"
    schedule = schedule_at(db, item["issue_id"], at)
    if not schedule or not item.get("listing_date"):
        return None, {}, "Unresolved session evidence"
    decision = dict(schedule, issue_id=item["issue_id"], checkpoint=checkpoint, cutoff_at=stamp(at))
    eligible, close = session_window(decision, at, item["listing_date"])
    if not eligible:
        return None, {}, "Outside checkpoint window"
    event = checkpoint_event(schedule, checkpoint)
    stored = applicable_decision(db, item["issue_id"], checkpoint, schedule, item["listing_date"], at)
    if stored:
        return stored, stored["features"], "ready"
    grouped = defaultdict(list)
    for record in records(db, item["issue_id"], "observation"):
        grouped[record["feature"]].append(record)
    features, _ = select_features(grouped, checkpoint, at, close)
    if not CORE <= features.keys():
        return decision, features, "Awaiting independently sourced offer terms"
    if close and not (SUBSCRIPTIONS & features.keys()):
        return decision, features, "Awaiting confirmed subscription"
    decision.update(decision_schema_version=2,
                    decision_id=f"{item['issue_id']}/{checkpoint}/{stamp(event)}",
                    opportunity_event_at=stamp(event), features=features)
    decision["decision_digest"] = decision_digest(decision)
    return decision, features, "ready"


def frozen_decision(db, issue_id, checkpoint):
    row = db.execute("SELECT payload FROM collection_decisions WHERE issue_id=? AND checkpoint=?",
                     (issue_id, checkpoint)).fetchone()
    return json.loads(row[0]) if row else None


def decision_applies(decision, schedule, listing_date, at):
    """Match the applicable event and validate the original decision time and payload."""
    cp = decision.get("checkpoint")
    cutoff = instant(decision.get("cutoff_at"))
    if not cutoff or cutoff > at or not listing_date or not schedule:
        return False
    return (checkpoint_event(decision, cp) == checkpoint_event(schedule, cp)
            and session_window(decision, cutoff, listing_date)[0]
            and type(decision.get("decision_schema_version")) is int
            and decision["decision_schema_version"] == 2
            and bool(decision.get("features"))
            and decision.get("decision_digest") == decision_digest(decision))


def applicable_decision(db, issue_id, checkpoint, schedule, listing_date, at):
    if not schedule or not (event := checkpoint_event(schedule, checkpoint)):
        return None
    row = db.execute("""SELECT payload FROM checkpoint_decision_revisions
                        WHERE issue_id=? AND checkpoint=? AND event_at=?""",
                     (issue_id, checkpoint, stamp(event))).fetchone()
    stored = json.loads(row[0]) if row else frozen_decision(db, issue_id, checkpoint)
    return stored if stored and decision_applies(stored, schedule, listing_date, at) else None


def freeze_decision(db, decision):
    event = stamp(checkpoint_event(decision, decision["checkpoint"]))
    payload = json.dumps(decision, sort_keys=True, allow_nan=False)
    key = (decision["issue_id"], decision["checkpoint"])
    db.execute("INSERT OR IGNORE INTO checkpoint_decision_revisions VALUES (?,?,?,?)", (*key, event, payload))
    db.execute("INSERT OR IGNORE INTO collection_decisions VALUES (?,?,?)", (*key, payload))
    return json.loads(db.execute("""SELECT payload FROM checkpoint_decision_revisions
                       WHERE issue_id=? AND checkpoint=? AND event_at=?""", (*key, event)).fetchone()[0])


def export_evidence(db, at=None):
    from .calendar import now

    at = at or now()
    active, historical = [], []
    payloads = db.execute("""SELECT issue_id, checkpoint, payload FROM collection_decisions
                            UNION SELECT issue_id, checkpoint, payload FROM checkpoint_decision_revisions
                            ORDER BY issue_id, checkpoint, payload""")
    for key, cp, payload in payloads:
        decision = json.loads(payload)
        cutoff = instant(decision.get("cutoff_at"))
        if cutoff and cutoff > at:
            continue
        item = db.execute("SELECT data FROM ipos WHERE id=?", (key,)).fetchone()
        schedule = schedule_at(db, key, at)
        listing = json.loads(item[0]).get("listing_date") if item else None
        destination = active if decision_applies(decision, schedule, listing, at) else historical
        destination.append(decision)
    return dict(schema_version=2, decisions=active, historical_decisions=historical,
                observations=[dict(json.loads(payload), ingested_at=ingested) for payload, ingested in db.execute(
                    "SELECT payload,ingested_at FROM collection_evidence WHERE kind='observation' ORDER BY id")
                    if instant(ingested) <= at])
