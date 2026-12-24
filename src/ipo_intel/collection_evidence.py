"""Append-only, operator-reviewed evidence for live and research checkpoints."""
from collections import defaultdict
import json

from .checkpoints import available_times, bidding_sessions, decision_digest, documented_times, instant, session_window
from .feature_availability import BASES, CORE, SUBSCRIPTIONS, feature_value, select_features
from .operations import stamp


def add_record(db, kind, record, at):
    return db.execute("""INSERT OR IGNORE INTO collection_evidence
        (issue_id, kind, ingested_at, payload) VALUES (?,?,?,?)""",
        (record["issue_id"], kind, stamp(at), json.dumps(record, sort_keys=True, allow_nan=False))).rowcount


def records(db, issue_id, kind):
    return [dict(json.loads(payload), ingested_at=at) for payload, at in db.execute(
        "SELECT payload,ingested_at FROM collection_evidence WHERE issue_id=? AND kind=? ORDER BY id", (issue_id, kind)
    )]


def import_evidence(db, bundle, at):
    if not isinstance(bundle, dict) or bundle.get("schema_version") != 1:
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
    return select_schedule(records(db, issue_id, "schedule"), at)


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
    decision = dict(schedule, checkpoint=checkpoint, cutoff_at=stamp(at))
    eligible, close = session_window(decision, at, item["listing_date"])
    if not eligible:
        return None, {}, "Outside checkpoint window"
    stored = frozen_decision(db, item["issue_id"], checkpoint)
    if stored:
        if instant(stored.get("cutoff_at")) is None or instant(stored["cutoff_at"]) > at:
            return None, {}, "Frozen checkpoint is later than current time"
        if (bidding_sessions(stored) != bidding_sessions(schedule)
                or stored.get("session_opens") != schedule.get("session_opens")):
            return None, {}, "Frozen checkpoint requires schedule review"
        if not stored.get("decision_digest"):
            return None, {}, "Legacy checkpoint requires review"
        if stored["decision_digest"] != decision_digest(stored):
            return None, {}, "Invalid frozen decision digest"
        return stored, stored["features"], "ready"
    grouped = defaultdict(list)
    for record in records(db, item["issue_id"], "observation"):
        grouped[record["feature"]].append(record)
    features, _ = select_features(grouped, checkpoint, at, close)
    if not CORE <= features.keys():
        return decision, features, "Awaiting independently sourced offer terms"
    if close and not (SUBSCRIPTIONS & features.keys()):
        return decision, features, "Awaiting confirmed subscription"
    decision.update(decision_schema_version=2, decision_id=f"{item['issue_id']}/{checkpoint}",
                    features=features)
    decision["decision_digest"] = decision_digest(decision)
    return decision, features, "ready"


def frozen_decision(db, issue_id, checkpoint):
    row = db.execute("SELECT payload FROM collection_decisions WHERE issue_id=? AND checkpoint=?",
                     (issue_id, checkpoint)).fetchone()
    return json.loads(row[0]) if row else None


def freeze_decision(db, decision):
    db.execute("INSERT OR IGNORE INTO collection_decisions VALUES (?,?,?)",
                      (decision["issue_id"], decision["checkpoint"], json.dumps(decision, sort_keys=True, allow_nan=False)))
    return frozen_decision(db, decision["issue_id"], decision["checkpoint"])


def export_evidence(db):
    return dict(schema_version=2,
                decisions=[json.loads(row[0]) for row in db.execute(
                    "SELECT payload FROM collection_decisions ORDER BY issue_id,checkpoint")],
                observations=[dict(json.loads(payload), ingested_at=at) for payload, at in db.execute(
                    "SELECT payload,ingested_at FROM collection_evidence WHERE kind='observation' ORDER BY id")])
