"""Append-only, operator-reviewed evidence for live and research checkpoints."""
from collections import defaultdict
from contextlib import contextmanager
import json
import math

from .checkpoints import (CHECKPOINTS, available_times, bidding_sessions, checkpoint_event,
                          decision_digest, documented_times, instant, milestone_roles, session_window)
from .feature_availability import BASES, CORE, SUBSCRIPTIONS, select_features, valid_frozen_decision
from .operations import canonical_issue, issue_aliases, present_fields, review_job, save_subscription, stamp, supplied_number, tracked_issue, tracked_issues


def add_record(db, kind, record, at):
    return db.execute("""INSERT OR IGNORE INTO collection_evidence
        (issue_id, kind, ingested_at, payload) VALUES (?,?,?,?)""",
        (record["issue_id"], kind, stamp(at), json.dumps(record, sort_keys=True, allow_nan=False))).rowcount


def records(db, issue_id, kind, as_of=None, *, capture=False):
    keys = issue_aliases(db, issue_id, as_of)
    rows = [row for key in keys for row in db.execute(
        "SELECT id,payload,ingested_at FROM collection_evidence WHERE issue_id=? AND kind=?", (key, kind)
    ) if as_of is None or (instant(row[2]) and instant(row[2]) <= as_of)]
    return [dict(json.loads(payload), ingested_at=at, **({"_capture": seq} if capture else {}))
            for seq, payload, at in sorted(rows)]


def validate_correction(correct, reason):
    if (correct and not (reason and reason.strip())) or (not correct and reason is not None):
        raise ValueError("Use --correct with a nonempty --reason")


class EvidenceBatchError(ValueError):
    def __init__(self, rows):
        self.rows = sorted(rows, key=lambda row: (row.get("section", ""), row["row"]))
        super().__init__(next(row["reason"] for row in rows if "reason" in row))

    def report(self):
        counts = {state: sum(row["status"] == state for row in self.rows)
                  for state in ("accepted", "unchanged", "conflict", "invalid", "rolled_back")}
        return {**counts, "rows": self.rows}


class EvidenceBatch:
    def __init__(self, db):
        self.db = db
        self.rows = []
        self.recheck = []

    def apply(self, position, operation):
        self.db.execute("SAVEPOINT evidence_row")
        try:
            count = operation()
        except ValueError as exc:
            self.db.execute("ROLLBACK TO evidence_row")
            self.rows.append(dict(position, status="invalid", reason=str(exc)))
            return 0
        else:
            row = dict(position, status="accepted" if count else "unchanged")
            self.rows.append(row)
            if not count:
                self.recheck.append((row, operation))
            return count
        finally:
            self.db.execute("RELEASE evidence_row")


def confirmation_key(db, key, row, at):
    return (canonical_issue(db, key, at), row.get("checkpoint"), instant(row.get("session_close")),
            row.get("prior_source"), row.get("prior_revision"))


def confirmation_reviews(db, at=None):
    """Return first-seen conflicts and the matching reviewed resolution at a cutoff."""
    corrections = defaultdict(list)
    reviews = {}
    rows = db.execute("""SELECT id,issue_id,kind,ingested_at,payload FROM collection_evidence
                         WHERE kind IN ('confirmation_review','confirmation_correction') ORDER BY id""")
    for event_id, key, kind, raw_time, payload in rows:
        when = instant(raw_time)
        if when is None or (at is not None and when > at):
            continue
        row = json.loads(payload)
        scope = confirmation_key(db, key, row, at)
        if kind == "confirmation_correction":
            corrections[scope].append((when, event_id, row))
        else:
            proposal = (scope, row.get("source"), row.get("revision"), instant(row.get("published_at")),
                        json.dumps(row.get("values", {}), sort_keys=True))
            existing = reviews.get(proposal)
            if existing is None or (when, event_id) < existing[:2]:
                reviews[proposal] = (when, event_id, row)
    result = []
    for (scope, *_), (when, event_id, row) in sorted(reviews.items(), key=lambda pair: pair[1][:2]):
        values = row.get("values", {})
        match = min(((t, i, correction) for t, i, correction in corrections[scope]
                     if (t, i) > (when, event_id) and values and
                     all(correction.get("values", {}).get(f) == v for f, v in values.items())),
                    default=None)
        result.append(dict(issue_id=scope[0], review_id=event_id, checkpoint=scope[1],
                           ingested_at=stamp(when), status="resolved" if match else "pending",
                           resolved_at=stamp(match[0]) if match else None,
                           replacement_revision=match[2]["revision"] if match else None,
                           resolution_reason=match[2].get("reason") if match else None))
    return result


@contextmanager
def evidence_batch(db, at, *, reconcile=None):
    batch = EvidenceBatch(db)
    db.execute("SAVEPOINT reviewed_evidence")
    try:
        yield batch
        if any("reason" in row for row in batch.rows):
            for row in batch.rows:
                if row["status"] == "accepted":
                    row["status"] = "rolled_back"
            raise EvidenceBatchError(batch.rows)
        if reconcile:
            reconcile(db, at)
    except Exception as exc:
        db.execute("ROLLBACK TO reviewed_evidence")
        if isinstance(exc, EvidenceBatchError):
            try:
                for row, operation in batch.recheck:
                    db.execute("SAVEPOINT classify_original")
                    try:
                        unchanged = operation() == 0
                    except ValueError:
                        unchanged = False
                    finally:
                        db.execute("ROLLBACK TO classify_original")
                        db.execute("RELEASE classify_original")
                    if not unchanged:
                        row["status"] = "rolled_back"
            except Exception:
                db.execute("ROLLBACK TO reviewed_evidence")
                raise
        raise
    finally:
        db.execute("RELEASE reviewed_evidence")


def accept_confirmation(db, record, values, at, *, correct=False, reason=None):
    """Append an accepted confirmation inside the caller's evidence transaction."""
    validate_correction(correct, reason)
    if not isinstance(record.get("issue_id"), str) or not isinstance(record.get("checkpoint"), str):
        raise ValueError("Confirmation requires an issue ID and checkpoint")
    item = tracked_issue(db, record["issue_id"], at)
    times = documented_times(record)
    checkpoint = record.get("checkpoint")
    if not item or review_job(item) or not times or times[1] > at or not item.get("listing_date"):
        raise ValueError("Confirmation requires a known issue and sourced publication and observation times")
    schedule = schedule_at(db, item["issue_id"], at)
    if not schedule or item.get("source_status") in ("listed", "withdrawn", "postponed", "suspended"):
        raise ValueError("Outside checkpoint window or missing session evidence")
    valid, close = session_window(dict(schedule, checkpoint=checkpoint), times[1], item["listing_date"])
    if not valid or not close or (record.get("session_close") and instant(record["session_close"]) != close):
        raise ValueError("Outside checkpoint window or confirmation does not match a documented close")
    if times[0] < close:
        raise ValueError("Require the confirmed source publication time and revision after session close")

    normalized = {}
    for field, value in present_fields(values).items():
        normalized[field] = supplied_number(value)
        if field not in SUBSCRIPTIONS or normalized[field] is None:
            raise ValueError("Missing or invalid subscription figures")
    if not normalized:
        raise ValueError("Missing or invalid subscription figures")
    record = dict(record, issue_id=item["issue_id"], session_close=stamp(close), basis="confirmed_subscription",
                  published_at=stamp(times[0]), observed_at=stamp(times[1]),
                  source=record["source"].strip(), revision=record["revision"].strip())
    written = {field for field, value in normalized.items()
               if add_record(db, "observation", dict(record, feature=field, value=value), at)}
    if written:
        save_subscription(db, item, {field: normalized[field] for field in written},
                          times[1], record["source"], checkpoint, ingested=at, event=("confirmation", record))
    return len(written)


def accept_subscription_milestone(db, record, at):
    """Store a documented opening or close without adding a prediction checkpoint."""
    times = documented_times(record)
    key = record.get("issue_id")
    event = instant(record.get("event_at"))
    milestone = record.get("milestone")
    if not isinstance(key, str) or not times or not event or not event <= times[0] <= times[1] <= at:
        raise ValueError("Milestone requires an issue and dated source evidence")
    schedule = schedule_at(db, key, at)
    sessions = bidding_sessions(schedule) if schedule else None
    if not sessions:
        raise ValueError("Milestone requires a documented schedule")
    if not isinstance(milestone, str) or milestone not in milestone_roles(event, *sessions):
        raise ValueError("Milestone does not match the documented schedule")
    raw = record.get("values")
    if not isinstance(raw, dict) or not raw.keys() <= SUBSCRIPTIONS:
        raise ValueError("Milestone requires subscription fields")
    values = {field: supplied_number(value) for field, value in present_fields(raw).items()}
    if not values or None in values.values():
        raise ValueError("Milestone requires readable subscription fields")
    item = tracked_issue(db, key, at)
    if not item:
        raise ValueError("Unknown milestone issue")
    normalized = dict(issue_id=item["issue_id"], milestone=milestone, event_at=stamp(event),
                      source=record["source"].strip(), revision=record["revision"].strip(),
                      published_at=stamp(times[0]), observed_at=stamp(times[1]), values=values)
    inserted = add_record(db, "subscription_milestone", normalized, at)
    if inserted:
        save_subscription(db, item, values, times[1], normalized["source"], ingested=at,
                          event=("milestone", normalized))
    return inserted


def import_evidence(db, bundle, at, *, correct=False, reason=None, reconcile=None, report=False):
    validate_correction(correct, reason)
    if (not isinstance(bundle, dict) or type(bundle.get("schema_version")) is not int
            or bundle["schema_version"] != 1):
        raise ValueError("Expected collection evidence schema version 1")
    written = 0
    with evidence_batch(db, at, reconcile=reconcile) as batch:
        def ingest(record, kind, position):
            if not isinstance(record, dict):
                raise ValueError(f"Invalid {kind} record")
            times = documented_times(record)
            if not times or times[1] > at:
                raise ValueError("Require source, revision and valid publication and observation times")
            if not isinstance(record.get("issue_id"), str) or not db.execute(
                "SELECT 1 FROM ipos WHERE id=?", (record.get("issue_id"),)
            ).fetchone():
                raise ValueError("Evidence must refer to an existing issue ID")
            if kind == "observation":
                feature = record.get("feature")
                if (not isinstance(feature, str) or feature not in BASES or record.get("basis") != BASES[feature]
                        or supplied_number(record.get("value")) is None):
                    raise ValueError("Unsupported feature, basis or value")
                if feature in SUBSCRIPTIONS:
                    metadata = {k: record[k] for k in ("issue_id", "source", "revision",
                                "published_at", "observed_at", "checkpoint", "session_close") if k in record}
                    close = instant(metadata.get("session_close"))
                    if not close:
                        raise ValueError("Confirmation requires a documented session close")
                    metadata.update(session_close=stamp(close), published_at=stamp(times[0]),
                                    observed_at=stamp(times[1]), source=record["source"].strip(),
                                    revision=record["revision"].strip())
                    return accept_confirmation(db, metadata, {feature: record["value"]}, at,
                                               correct=correct, reason=reason)
            elif not bidding_sessions(record):
                raise ValueError("Require an ordered issue-specific bidding schedule")
            if kind == "schedule" and ("corrects_revision" in record or "effective_at" in record):
                effective = instant(record.get("effective_at"))
                previous = record.get("corrects_revision")
                candidates = records(db, canonical_issue(db, record["issue_id"], at), "schedule", at)
                if (not effective or not previous or effective > times[0] or previous == record["revision"]
                        or not any(row["revision"] == previous and available_times(row, at) for row in candidates)):
                    raise ValueError("Retrospective schedule correction requires a known prior revision and effective time")
            excluded = {"ingested_at"}
            if kind == "observation":
                excluded.update(("checkpoint", "session_close"))
            return add_record(db, kind, {k: v for k, v in record.items() if k not in excluded}, at)

        for field, kind in (("schedules", "schedule"), ("observations", "observation"),
                            ("subscription_milestones", "subscription_milestone")):
            entries = bundle.get(field, [])
            if not isinstance(entries, list):
                raise ValueError(f"{field} must be an array")
            for index, record in enumerate(entries, 1):
                position = dict(section=field, row=index)
                if kind == "subscription_milestone":
                    written += batch.apply(position, lambda record=record: accept_subscription_milestone(
                        db, record if isinstance(record, dict) else {}, at))
                else:
                    written += batch.apply(position, lambda record=record, kind=kind, position=position:
                                           ingest(record, kind, position))
    return dict(inserted=written, rows=sorted(
        batch.rows, key=lambda row: (row["section"] != "schedules", row["row"])
    )) if report else written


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
    return max(enumerate(available), key=lambda entry: (instant(entry[1][1]["observed_at"]), entry[0]))[1][1]


def decode_payload(raw):
    """Unreadable historical rows remain archived, never eligible."""
    try:
        value = json.loads(raw)
        if isinstance(value, dict):
            json.dumps(value, allow_nan=False)
            return value
    except (TypeError, ValueError):
        pass
    return {"archive_reason": "invalid_payload", "raw_payload": raw}


def selected_at(db, key, checkpoint, at, close):
    grouped = defaultdict(list)
    for record in records(db, key, "observation", at):
        field = record.get("feature")
        if field not in BASES or not available_times(record, at):
            continue
        if field in SUBSCRIPTIONS and (record.get("checkpoint") != checkpoint or
                                      instant(record.get("session_close")) != close):
            continue
        grouped[field].append(record)
    chosen = {}
    for field, revisions in grouped.items():
        latest = max(enumerate(revisions), key=lambda entry: (
            instant(entry[1].get("observed_at")) or instant(entry[1]["ingested_at"]), entry[0]
        ))[1]
        chosen.update(select_features({field: [latest]}, checkpoint, at, close)[0])
    return chosen


def checkpoint_inputs(db, item, checkpoint, at):
    if review_job(item) or item.get("source_status") in ("withdrawn", "postponed", "suspended", "listed"):
        return None, {}, "Issue unavailable"
    schedule = schedule_at(db, item["issue_id"], at)
    if not schedule or not item.get("listing_date"):
        return None, {}, "Unresolved session evidence"
    from .observation_jobs import listing_date_supported, decision_for_opportunity, issue_expectations

    if not listing_date_supported(item, schedule, item["listing_date"]):
        return None, {}, "Listing date evidence requires corroboration"
    decision = dict(schedule, issue_id=item["issue_id"], checkpoint=checkpoint, cutoff_at=stamp(at))
    eligible, close = session_window(decision, at, item["listing_date"])
    if not eligible:
        return None, {}, "Outside checkpoint window"
    event = checkpoint_event(schedule, checkpoint)
    opportunities = [row for row in issue_expectations(db, item, at)
                     if row[0] == checkpoint and row[1] == event and row[4] == "verified"]
    if not any(left <= at < right and trust == "verified"
               for row in opportunities for left, right, trust, _ in row[6]):
        return None, {}, "Outside checkpoint window"
    stored = decision_for_opportunity(db, item, checkpoint, at, opportunities=opportunities)
    if stored:
        return stored, stored["features"], "ready"
    for owner in issue_aliases(db, item["issue_id"], at):
        if db.execute("""SELECT 1 FROM checkpoint_decision_revisions
                         WHERE issue_id=? AND checkpoint=? AND event_at=?""",
                      (owner, checkpoint, stamp(event))).fetchone():
            return None, {}, "Frozen checkpoint requires review"
        original = frozen_decision(db, owner, checkpoint)
        if original and checkpoint_event(original, checkpoint) in (event, None):
            return None, {}, "Frozen checkpoint requires review"
    features = selected_at(db, item["issue_id"], checkpoint, at, close)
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
    return decode_payload(row[0]) if row else None


def decision_applies(db, decision, owner, checkpoint, schedule, listing_date, at):
    cutoff = instant(decision.get("cutoff_at"))
    if not cutoff or cutoff > at or not listing_date or not schedule or decision.get("checkpoint") != checkpoint:
        return False
    if checkpoint_event(decision, checkpoint) != checkpoint_event(schedule, checkpoint):
        return False
    valid, close = session_window(decision, cutoff, listing_date)
    original = schedule_at(db, owner, cutoff)
    if not valid or not original or any(decision.get(k) != v for k, v in original.items() if k != "issue_id"):
        return False
    features = selected_at(db, owner, checkpoint, cutoff, close)
    return valid_frozen_decision(decision, owner, checkpoint, cutoff, features)


def applicable_decision(db, issue_id, checkpoint, schedule, listing_date, at):
    if not schedule or not (event := checkpoint_event(schedule, checkpoint)):
        return None
    candidates = []
    for key in issue_aliases(db, issue_id, at):
        row = db.execute("""SELECT payload FROM checkpoint_decision_revisions
                            WHERE issue_id=? AND checkpoint=? AND event_at=?""",
                         (key, checkpoint, stamp(event))).fetchone()
        stored = decode_payload(row[0]) if row else frozen_decision(db, key, checkpoint)
        if stored and decision_applies(db, stored, key, checkpoint, schedule, listing_date, at):
            candidates.append(stored)
    return candidates[0] if len(candidates) == 1 else None


def artifact_inventory(db, at):
    """Most recent dated assertion for each artifact and tier, including invalid withdrawals."""
    inventory = {}
    for digest, tier, contract, threshold, available, until, recorded, source in db.execute("""
        SELECT artifact_id,tier,feature_contract,tier_cutoff_cr,available_at,unavailable_at,
               recorded_at,source FROM artifact_availability_evidence ORDER BY rowid"""):
        known = instant(recorded)
        if not known or known > at:
            continue
        key = (digest, tier)
        if key in inventory and inventory[key]["recorded"] > known:
            continue
        start, end = instant(available), instant(until)
        valid = bool(digest.strip() and contract.strip() and source.strip() and start
                     and type(threshold) in (int, float) and math.isfinite(threshold) and threshold > 0
                     and (until is None or (end and end > start)))
        inventory[key] = dict(recorded=known, available=start, end=end, contract=contract,
                              threshold=threshold, valid=valid, source=source)
    return inventory


def supports_decision(entry, tier, decision, forecast_at=None):
    if not entry["valid"]:
        return False
    cutoff = instant(decision["cutoff_at"])
    size = decision["features"]["issue_size_cr"]["value"]
    return (tier == ("large" if size >= entry["threshold"] else "small")
            and entry["available"] <= cutoff
            and (not entry["end"] or (forecast_at or cutoff) < entry["end"]))


def forecast_exclusion(payload, decision, checkpoint, listing_date, forecast_at, as_of,
                       *, artifact, tier, contract, inventory, portions):
    """Classify immutable forecast provenance consistently for recording and reports."""
    if not payload.get("decision_digest"):
        return "missing_decision_digest"
    if not decision or payload.get("decision_id") != decision.get("decision_id"):
        return "inapplicable_decision"
    if payload["decision_digest"] != decision["decision_digest"]:
        return "decision_digest_mismatch"
    if (not payload.get("name") or payload.get("provenance") != decision["features"]
            or payload.get("inputs") != {field: value["value"] for field, value in decision["features"].items()}):
        return "forecast_input_mismatch"
    available = instant(payload.get("artifact_available_at"))
    cutoff = instant(decision.get("cutoff_at"))
    if not available or not cutoff or available > cutoff:
        return "unproven_artifact_availability"
    if not forecast_at or not cutoff <= forecast_at <= as_of or not session_window(
        dict(decision, checkpoint=checkpoint), forecast_at, listing_date
    )[0]:
        return "outside_forecast_window"
    if not any(left <= forecast_at < right and trust == "verified" for left, right, trust, _ in portions):
        return "inapplicable_opportunity"
    if (not artifact or tier not in ("small", "large") or not contract
            or payload.get("feature_contract") != contract or payload.get("tier") != tier
            or payload.get("artifact_id", artifact) != artifact
            or payload.get("model_version", contract) != contract):
        return "artifact_contract_mismatch"
    entry = inventory.get((artifact, tier))
    if entry and (entry["contract"] != contract or entry["available"] != available
                  or not supports_decision(entry, tier, decision, forecast_at)):
        return "ineligible_artifact"
    values = [payload.get(field) for field in ("q10", "q50", "q90")]
    if not all(type(value) in (int, float) and math.isfinite(value) for value in values):
        return "invalid_forecast_values"
    if values != sorted(values):
        return "invalid_forecast_values"
    return None


def freeze_decision(db, decision, *, clock=None):
    from .observation_jobs import issue_expectations

    cutoff = instant(decision.get("cutoff_at"))
    owner, cp = decision.get("issue_id"), decision.get("checkpoint")
    item = tracked_issue(db, owner, cutoff) if cutoff and owner else None
    if (not item or item["issue_id"] != owner or cp not in CHECKPOINTS
            or not decision_applies(db, decision, owner, cp, schedule_at(db, owner, cutoff),
                                    item.get("listing_date"), cutoff)):
        raise ValueError("Cannot freeze an unverified checkpoint")
    event_at = checkpoint_event(decision, cp)
    intervals = [
        (left, right)
        for job, when, _, _, basis, _, parts in issue_expectations(db, item, cutoff)
        if job == cp and when == event_at and basis == "verified"
        for left, right, trust, _ in parts
        if trust == "verified" and left <= cutoff < right
    ]
    if not intervals:
        raise ValueError("Cannot freeze an unverified checkpoint")
    event = stamp(event_at)
    payload = json.dumps(decision, sort_keys=True, allow_nan=False)
    key = (decision["issue_id"], decision["checkpoint"])
    if clock is not None:
        now = clock()
        if not any(left <= now < right for left, right in intervals):
            return None
    db.execute("INSERT OR IGNORE INTO checkpoint_decision_revisions VALUES (?,?,?,?)", (*key, event, payload))
    db.execute("INSERT OR IGNORE INTO collection_decisions VALUES (?,?,?)", (*key, payload))
    return decode_payload(db.execute("""SELECT payload FROM checkpoint_decision_revisions
                       WHERE issue_id=? AND checkpoint=? AND event_at=?""", (*key, event)).fetchone()[0])


def export_evidence(db, at=None):
    from .calendar import now
    from .observation_jobs import decision_for_opportunity

    at = at or now()
    active, historical = [], []
    items = {item["issue_id"]: item for item in tracked_issues(db, at)}
    payloads = db.execute("""SELECT issue_id, checkpoint, payload FROM collection_decisions
                            UNION SELECT issue_id, checkpoint, payload FROM checkpoint_decision_revisions
                            ORDER BY issue_id, checkpoint, payload""")
    for key, cp, payload in payloads:
        decision = decode_payload(payload)
        cutoff = instant(decision.get("cutoff_at"))
        if cutoff and cutoff > at:
            continue
        canonical = canonical_issue(db, key, at)
        item = items.get(canonical)
        applicable = decision_for_opportunity(db, item, cp, at) if item else None
        destination = active if applicable == decision else historical
        destination.append(decision)
    milestones = [dict(json.loads(payload), ingested_at=ingested) for payload, ingested in db.execute(
        "SELECT payload,ingested_at FROM collection_evidence WHERE kind='subscription_milestone' ORDER BY id"
    ) if instant(ingested) <= at]
    return dict(schema_version=2, as_of=stamp(at), decisions=active, historical_decisions=historical,
                subscription_milestones=milestones, observations=[dict(json.loads(payload), ingested_at=ingested) for payload, ingested in db.execute(
                    "SELECT payload,ingested_at FROM collection_evidence WHERE kind='observation' ORDER BY id")
                    if instant(ingested) <= at])
