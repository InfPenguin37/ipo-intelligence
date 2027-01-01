"""Local operational storage and refresh jobs. All recorded instants are UTC."""
from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlsplit

from . import calendar, config
from .calendar import IST
from .collection_control import ClaimLost, Reservation, SCHEMA as CONTROL_SCHEMA, diagnostic_code, diagnostic_source, reservation_status, write_transaction
from .checkpoints import instant as parse_time
from .fetchers import ChittorgarhFetcher, FetchError
from .fetchers.chittorgarh import permanent_html_failure
from .fetchers.http import ObservationFetchError, ObservationSession, PoliteSession
from .ml.features import SUB_COLS
from .outcomes import benchmark
from .observation_time import opening_eligible
from .schema import FUNDAMENTAL_CONTEXT_KEYS, FUNDAMENTAL_KEYS

SCHEMA = CONTROL_SCHEMA + """
CREATE TABLE IF NOT EXISTS ipos (
    id TEXT PRIMARY KEY, data TEXT NOT NULL, observed_at TEXT NOT NULL, active INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS refresh_log (
    id INTEGER PRIMARY KEY, job TEXT, issue_id TEXT, attempted_at TEXT, source TEXT,
    success INTEGER, message TEXT
);
CREATE INDEX IF NOT EXISTS refresh_by_job ON refresh_log(job, issue_id, id);
CREATE TABLE IF NOT EXISTS refresh_attempt_context (
    log_id INTEGER PRIMARY KEY REFERENCES refresh_log(id),
    window_start TEXT NOT NULL, context TEXT, ingested_at TEXT NOT NULL,
    started_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS refresh_attempt_reports (
    log_id INTEGER PRIMARY KEY REFERENCES refresh_log(id),
    result TEXT NOT NULL, requests INTEGER, received_fields TEXT, components TEXT
);
CREATE TABLE IF NOT EXISTS detail_receipts (
    id INTEGER PRIMARY KEY,
    issue_id TEXT NOT NULL, job TEXT NOT NULL, source TEXT NOT NULL,
    observed_at TEXT NOT NULL, ingested_at TEXT NOT NULL, fields TEXT NOT NULL,
    content_digest TEXT NOT NULL, UNIQUE(issue_id,job,source,observed_at,content_digest)
);
CREATE INDEX IF NOT EXISTS detail_receipts_by_issue ON detail_receipts(issue_id,job,observed_at);
CREATE TABLE IF NOT EXISTS live_subscriptions (
    issue_id TEXT NOT NULL, field TEXT NOT NULL, value REAL NOT NULL,
    observed_at TEXT NOT NULL, ingested_at TEXT NOT NULL, source TEXT NOT NULL,
    receipt_id INTEGER NOT NULL REFERENCES detail_receipts(id),
    PRIMARY KEY(issue_id,field)
);
CREATE TABLE IF NOT EXISTS financial_snapshots (
    issue_id TEXT REFERENCES ipos(id), observed_at TEXT, source TEXT, data TEXT,
    PRIMARY KEY(issue_id, observed_at)
);
-- Legacy financial_snapshots has a single slot per IPO and instant.
CREATE TABLE IF NOT EXISTS financial_snapshot_variants (
    receipt_id INTEGER PRIMARY KEY REFERENCES detail_receipts(id), data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS subscription_snapshots (
    issue_id TEXT REFERENCES ipos(id), window TEXT, observed_at TEXT, source TEXT,
    data TEXT, confirmation TEXT, PRIMARY KEY(issue_id, window)
);
CREATE TABLE IF NOT EXISTS subscription_observation_revisions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    window TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    source TEXT NOT NULL,
    data TEXT NOT NULL,
    invalid_fields TEXT NOT NULL,
    PRIMARY KEY(issue_id, window, observed_at, source)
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
CREATE TABLE IF NOT EXISTS artifact_availability_evidence (
    artifact_id TEXT NOT NULL,
    feature_contract TEXT NOT NULL,
    tier TEXT NOT NULL CHECK(tier IN ('small','large')),
    tier_cutoff_cr REAL NOT NULL CHECK(tier_cutoff_cr>0),
    available_at TEXT NOT NULL,
    unavailable_at TEXT,
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY(artifact_id,tier,recorded_at)
);
CREATE TABLE IF NOT EXISTS listing_outcomes (
    revision INTEGER PRIMARY KEY, issue_id TEXT REFERENCES ipos(id), verified_at TEXT,
    listing_date TEXT, source TEXT, evidence TEXT, listing_open_exchange TEXT,
    final_issue_price REAL, listing_open_price REAL, listing_open_gain_rupees REAL,
    listing_open_gain_pct REAL
);
CREATE TABLE IF NOT EXISTS outcome_supersessions (
    replacement INTEGER NOT NULL REFERENCES listing_outcomes(revision),
    prior INTEGER NOT NULL REFERENCES listing_outcomes(revision),
    PRIMARY KEY(replacement,prior)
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
CREATE TABLE IF NOT EXISTS outcome_calendar_order (
    evidence_id INTEGER PRIMARY KEY REFERENCES collection_evidence(id),
    calendar_through INTEGER NOT NULL
);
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
CREATE TABLE IF NOT EXISTS opportunity_transition_evidence (
    issue_id TEXT NOT NULL REFERENCES ipos(id), known_at TEXT NOT NULL,
    job TEXT NOT NULL, event_at TEXT NOT NULL, prior_revision TEXT NOT NULL,
    replacement_event_at TEXT, replacement_revision TEXT, reason TEXT NOT NULL,
    source_evidence TEXT NOT NULL, recorded_at TEXT NOT NULL,
    PRIMARY KEY(issue_id,known_at,job,event_at,prior_revision,reason)
);
CREATE TABLE IF NOT EXISTS opportunity_transitions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    effective_at TEXT NOT NULL,
    job TEXT NOT NULL,
    event_at TEXT NOT NULL,
    prior_revision TEXT NOT NULL,
    replacement_revision TEXT,
    reason TEXT NOT NULL,
    recorded_at TEXT NOT NULL,
    PRIMARY KEY(issue_id, effective_at, job, event_at, prior_revision, reason)
);
CREATE TABLE IF NOT EXISTS issue_identity_review (
    issue_id TEXT PRIMARY KEY REFERENCES ipos(id),
    candidates TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identity_resolutions (
    alias TEXT PRIMARY KEY,
    canonical_id TEXT NOT NULL REFERENCES ipos(id),
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS identity_resolution_overrides (
    alias TEXT PRIMARY KEY REFERENCES ipos(id),
    canonical_id TEXT NOT NULL REFERENCES ipos(id),
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviewed_source_aliases (
    alias TEXT PRIMARY KEY,
    canonical_id TEXT NOT NULL REFERENCES ipos(id),
    recorded_at TEXT NOT NULL,
    source TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS identity_resolutions_target ON identity_resolutions(canonical_id);
CREATE INDEX IF NOT EXISTS identity_overrides_target ON identity_resolution_overrides(canonical_id);
CREATE INDEX IF NOT EXISTS source_aliases_target ON reviewed_source_aliases(canonical_id);
CREATE TABLE IF NOT EXISTS alias_calendar_holds (
    alias TEXT PRIMARY KEY REFERENCES ipos(id),
    canonical_id TEXT NOT NULL REFERENCES ipos(id),
    recorded_at TEXT NOT NULL,
    through_observation TEXT NOT NULL,
    reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_sources (
    refreshed_at TEXT NOT NULL,
    scope TEXT NOT NULL,
    received_at TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY(refreshed_at, scope)
);
CREATE TABLE IF NOT EXISTS calendar_baselines (
    issue_id TEXT PRIMARY KEY REFERENCES ipos(id),
    observed_at TEXT NOT NULL,
    data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_conflicts (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    observed_at TEXT NOT NULL,
    reason TEXT NOT NULL,
    evidence TEXT NOT NULL,
    PRIMARY KEY(issue_id,observed_at,reason,evidence)
);
CREATE TABLE IF NOT EXISTS calendar_visibility (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    changed_at TEXT NOT NULL,
    visible INTEGER NOT NULL,
    PRIMARY KEY(issue_id,changed_at)
);
CREATE TABLE IF NOT EXISTS calendar_visibility_events (
    id INTEGER PRIMARY KEY,
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    changed_at TEXT NOT NULL,
    visible INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_conflict_resolutions (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    resolved_at TEXT NOT NULL,
    latest_conflict_at TEXT NOT NULL,
    source TEXT NOT NULL,
    reason TEXT NOT NULL,
    evidence TEXT NOT NULL,
    PRIMARY KEY(issue_id,resolved_at)
);
CREATE TABLE IF NOT EXISTS identity_review_timestamps (
    candidate TEXT PRIMARY KEY REFERENCES ipos(id),
    recorded_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS calendar_observations (
    issue_id TEXT NOT NULL REFERENCES ipos(id),
    observed_at TEXT NOT NULL,
    source TEXT NOT NULL,
    data TEXT NOT NULL,
    PRIMARY KEY(issue_id, observed_at, data)
);
CREATE TABLE IF NOT EXISTS calendar_receipt_order (
    id INTEGER PRIMARY KEY, issue_id TEXT NOT NULL, observed_at TEXT NOT NULL,
    source TEXT NOT NULL, data TEXT NOT NULL,
    UNIQUE(issue_id,observed_at,source,data)
);
CREATE TABLE IF NOT EXISTS calendar_receipt_ingestion (
    receipt_id INTEGER PRIMARY KEY REFERENCES calendar_receipt_order(id),
    ingested_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS calendar_receipt_by_issue ON calendar_receipt_order(issue_id,observed_at,id);
CREATE TABLE IF NOT EXISTS calendar_observation_authority (
    issue_id TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    data TEXT NOT NULL,
    classification TEXT NOT NULL CHECK(classification IN ('accepted','partial','settled')),
    PRIMARY KEY(issue_id, observed_at, data),
    FOREIGN KEY(issue_id, observed_at, data) REFERENCES calendar_observations(issue_id, observed_at, data)
);
"""


def stamp(instant):
    if instant.utcoffset() is None:
        raise ValueError("An offset-aware instant is required")
    return instant.astimezone(timezone.utc).isoformat(timespec="microseconds")


def log(db, job, instant, source, message="", success=True, issue_id="", *, claim=None, finished=None):
    if claim is not None:
        message = diagnostic_code(message) or ""
    receipt = db.execute("INSERT INTO refresh_log(job,issue_id,attempted_at,source,success,message) VALUES(?,?,?,?,?,?)",
                         (job, issue_id, stamp(instant), source, success, message))
    if claim is not None:
        db.execute("INSERT INTO refresh_attempt_context VALUES (?,?,?,?,?)",
                   (receipt.lastrowid, claim.window, claim.context, stamp(finished or instant),
                    claim.event["started_at"]))
        event = claim.event
        db.execute("INSERT INTO refresh_attempt_reports VALUES (?,?,?,?,?)",
                   (receipt.lastrowid, event["result"], event["requests"],
                    json.dumps(event["fields_received"]), json.dumps(event.get("components"))))


def dated_attempts(db, job, key, at, *, scope=None):
    """Return visible attempts ordered by retrieval time and persistent capture order."""
    rows = db.execute("""SELECT attempted_at,success,message,source,window_start,context,ingested_at
                         FROM refresh_log LEFT JOIN refresh_attempt_context ON log_id=id
                         WHERE job=? AND issue_id=? ORDER BY id""", (job, key))
    result = []
    for raw, success, message, source, window, context, ingested in rows:
        when = parse_time(raw)
        if when is None or when > at or (ingested and parse_time(ingested) > at):
            continue
        if scope:
            start, expected_context, intervals, route = scope
            if window:
                if window != start or context != expected_context:
                    continue
            elif ((job != "calendar" and source != route)
                  or not any(left <= when < right for left, right in intervals)):
                continue
        result.append((stamp(when), success, message, source))
    return sorted(result, key=lambda row: row[0])


def conflicting_automatic_mapping(alias, canonical, reason):
    return (alias != canonical and alias.startswith("chittorgarh:")
            and canonical.startswith("chittorgarh:") and reason == "Exact validated detail URL")


def identity_mapping(db, alias, at=None):
    for table in ("reviewed_source_aliases", "identity_resolution_overrides", "identity_resolutions"):
        row = db.execute(f"SELECT canonical_id,recorded_at,source,reason FROM {table} WHERE alias=?",
                         (alias,)).fetchone()
        if row and (at is None or datetime.fromisoformat(row[1]) <= at):
            if table == "identity_resolutions" and conflicting_automatic_mapping(alias, row[0], row[3]):
                return None
            return row
    return None


def follow_identity(db, issue_id, at=None):
    seen = set()
    while issue_id not in seen:
        seen.add(issue_id)
        row = identity_mapping(db, issue_id, at)
        if not row or row[0] == issue_id:
            return issue_id
        issue_id = row[0]
    return None


def canonical_issue(db, issue_id, at=None):
    # The unresolved original key stays available for diagnostics.
    return follow_identity(db, issue_id, at) or issue_id


def issue_aliases(db, issue_id, at=None):
    # Find only possible descendants. The dated resolver verifies any superseded edges.
    candidates = db.execute("""
        WITH RECURSIVE descendants(key) AS (
            SELECT ?
            UNION SELECT r.alias FROM descendants d JOIN identity_resolutions r ON r.canonical_id=d.key
            UNION SELECT r.alias FROM descendants d JOIN identity_resolution_overrides r ON r.canonical_id=d.key
            UNION SELECT r.alias FROM descendants d JOIN reviewed_source_aliases r ON r.canonical_id=d.key
        )
        SELECT ipos.id FROM descendants JOIN ipos ON ipos.id=descendants.key ORDER BY ipos.id
        """, (issue_id,))
    return [key for (key,) in candidates if canonical_issue(db, key, at) == issue_id]


def identity_review(db, at=None):
    reviews = {}
    for key, candidates, when in db.execute("""
        SELECT r.issue_id,r.candidates,t.recorded_at FROM issue_identity_review r
        LEFT JOIN identity_review_timestamps t ON t.candidate=r.issue_id
    """):
        reviews[key] = (json.loads(candidates), when)
    history = {}
    for table in ("identity_resolutions", "identity_resolution_overrides", "reviewed_source_aliases"):
        for alias, canonical, when, source, reason in db.execute(
            f"SELECT alias,canonical_id,recorded_at,source,reason FROM {table}"
        ):
            if at and datetime.fromisoformat(when) > at:
                continue
            reviews.setdefault(alias, ([canonical], when))
            history.setdefault(alias, []).append(dict(
                canonical_id=canonical, recorded_at=when, source=source, reason=reason, storage=table))
    aliases = history.keys()
    cyclic = {alias for alias in aliases if follow_identity(db, alias, at) is None}
    for alias in cyclic:
        mapping = identity_mapping(db, alias, at)
        reviews.setdefault(alias, ([mapping[0]], mapping[1]))
    result = []
    for key, (candidates, when) in sorted(reviews.items()):
        if at and when and datetime.fromisoformat(when) > at:
            continue
        mapping = identity_mapping(db, key, at) if key not in cyclic else None
        canonical, resolved, source, reason = mapping or (None, None, None, None)
        result.append(dict(issue_id=key, candidate_issue_ids=candidates, recorded_at=when,
                           canonical_id=canonical, resolved_at=resolved, source=source, reason=reason,
                           mapping_history=history.get(key, []),
                           status="resolved" if resolved else "pending"))
    return result


def resolve_identity(db, candidate, canonical, source, reason, at):
    if not source.strip() or not reason.strip():
        raise ValueError("Identity resolution requires source and reason")
    # Identity approval and any separate calendar review must roll back together.
    # Leave the outer transaction to the caller, including CLI reconciliation.
    outer = db.in_transaction
    if not outer:
        db.execute("BEGIN")
    db.execute("SAVEPOINT approve_identity")
    try:
        result = _approve_identity(db, candidate, canonical, source.strip(), reason.strip(), at)
    except Exception:
        db.execute("ROLLBACK TO approve_identity")
        db.execute("RELEASE approve_identity")
        if not outer:
            db.rollback()
        raise
    else:
        db.execute("RELEASE approve_identity")
        return result


def _approve_identity(db, candidate, canonical, source, reason, at):
    cyclic = follow_identity(db, candidate, at) is None
    existing = identity_mapping(db, candidate, at)
    if existing and not cyclic:
        if (existing[0], *existing[2:]) == (canonical, source.strip(), reason.strip()):
            return canonical
        raise ValueError("Identity already resolved differently")
    if not any(row["issue_id"] == candidate for row in identity_review(db, at)):
        raise ValueError("Unknown identity review candidate")
    if not db.execute("SELECT 1 FROM ipos WHERE id=?", (canonical,)).fetchone():
        raise ValueError("Unknown canonical identity")
    if canonical != candidate and (canonical_issue(db, canonical, at) != canonical or any(
        review["issue_id"] == canonical and review["status"] == "pending" for review in identity_review(db, at)
    )):
        raise ValueError("Resolve directly to an independent canonical identity")
    table = ("identity_resolution_overrides" if db.execute(
        "SELECT 1 FROM identity_resolutions WHERE alias=?", (candidate,)).fetchone()
        else "identity_resolutions")
    if cyclic or (table == "identity_resolution_overrides" and not db.execute(
        "SELECT 1 FROM ipos WHERE id=?", (candidate,)
    ).fetchone()):
        table = "reviewed_source_aliases"
    if candidate != canonical:
        trusted = canonical_calendar_history(db, canonical, at)
        incoming = merged_calendar_history(calendar_history(db, candidate, at, include_authority=True))
        if incoming and trusted:
            when, row = incoming[-1]
            prior_date = trusted[-1][1].get("listing_date")
            if row.get("source_status") == "historical_unresolved":
                raise ValueError("Resolve ambiguous source calendar evidence before merging identities")
            reason_code = None
            if invalid_detail_identity(row):
                reason_code = "provider_url_conflict"
            elif prior_date and row.get("listing_date") and row["listing_date"] != prior_date:
                reason_code = "listing_date_conflict"
            if reason_code:
                # Retain the source observations for audit. Only a dated calendar
                # resolution may introduce these disputed facts on the target.
                db.execute("INSERT INTO alias_calendar_holds VALUES (?,?,?,?,?)",
                           (candidate, canonical, stamp(at), stamp(when), reason_code))
                evidence = {k: v for k, v in row.items() if k != "calendar_authority"}
                record_calendar_conflict(db, canonical, at, source,
                                         {json.dumps(evidence, sort_keys=True): evidence}, reason_code)
    db.execute(f"INSERT INTO {table} VALUES (?,?,?,?,?)",
               (candidate, canonical, stamp(at), source, reason))
    return canonical


def settlement_candidates(db, key, at):
    """Latest evidence per original issue, minus explicitly reviewed supersessions."""
    aliases = issue_aliases(db, key, at)
    rows = []
    for alias in aliases:
        revisions = db.execute("""SELECT verified_at,listing_date,revision,listing_open_exchange,
                                  final_issue_price,listing_open_price,evidence,source,issue_id
                                  FROM listing_outcomes WHERE issue_id=?""", (alias,))
        latest = max(((when, row[2], row) for row in revisions
                      if (when := parse_time(row[0])) and when <= at), default=None)
        if latest:
            rows.append(latest[2])
    suppressed = set()
    remaining = [row[2] for row in rows]
    while remaining:
        replacement = remaining.pop()
        for (prior,) in db.execute("SELECT prior FROM outcome_supersessions WHERE replacement=?", (replacement,)):
            if prior not in suppressed:
                suppressed.add(prior)
                remaining.append(prior)
    return [row for row in rows if row[2] not in suppressed]


def valid_settlement(db, candidate):
    """Use verified primary prices, never a cached return or a closing price."""
    verified, listing, _, venue, issue, opening, raw, source, original = candidate
    when = parse_time(verified)
    try:
        day = date.fromisoformat(listing)
        evidence = json.loads(raw or "{}")
    except (ValueError, TypeError):
        return False
    if (not when or day > when.astimezone(IST).date() or not isinstance(evidence, dict)
            or not isinstance(source, str) or not source.strip() or supplied_number(issue) is None or supplied_number(opening) is None):
        return False
    history = canonical_calendar_history(db, original, when)
    if history:
        item = history[-1][1]
    else:
        # An older label can have documented venue but no timestamped calendar.
        row = db.execute("SELECT data,observed_at FROM ipos WHERE id=?", (original,)).fetchone()
        item = json.loads(row[0]) if row and not parse_time(row[1]) else {}
    known, supplied = benchmark(item.get("exchanges")), benchmark(evidence.get("exchanges"))
    if not venue or venue != (supplied or known):
        return False
    return all(field not in evidence or supplied_number(evidence[field]) == value
               for field, value in (("final_issue_price", issue), (venue.lower() + "_open", opening)))


def outcome_fields(db, key, cutoff, prior, *, capture=False):
    """Combine independently dated exchange fields, including pre-upgrade settlements."""
    rows = []
    for entry in prior:
        try:
            raw = json.loads(entry[6] or "{}")
        except (TypeError, ValueError):
            continue
        if not isinstance(raw, dict):
            continue
        if "field_receipts" in raw:
            # Retain fields inherited from a pre-upgrade settlement across later updates.
            receipts = raw["field_receipts"]
            if not isinstance(receipts, dict):
                raise ValueError("Invalid outcome field receipts")
            for field, fact in receipts.items():
                if field in ("final_issue_price", "nse_open", "bse_open", "exchanges"):
                    if (not isinstance(fact, dict) or not parse_time(fact.get("observed_at"))
                            or not isinstance(fact.get("source"), str) or "value" not in fact):
                        raise ValueError("Invalid outcome field receipt")
                    rows.append((parse_time(fact["observed_at"]), 0, entry[2], fact["source"],
                                 None if field == "exchanges" else entry[1], None,
                                 {field: fact["value"]}, fact.get("ingested_at")))
            continue
        if entry[3] not in ("NSE", "BSE"):
            continue
        when = parse_time(raw.get("observed_at")) or parse_time(entry[0])
        rows.append((when, 0, entry[2], entry[7], entry[1], raw.get("exchanges"),
                     {"final_issue_price": entry[4], entry[3].lower() + "_open": entry[5]}, None))
    for alias in issue_aliases(db, key, cutoff):
        for seq, known, payload in db.execute("""SELECT id,ingested_at,payload FROM collection_evidence
                WHERE issue_id=? AND kind='outcome_receipt'""", (alias,)):
            if (ingested := parse_time(known)) and ingested <= cutoff:
                receipt = json.loads(payload)
                rows.append((parse_time(receipt["observed_at"]), 1, seq, receipt["source"],
                             receipt["listing_date"], receipt["exchanges"], receipt["prices"], stamp(ingested)))
    facts = {}
    for when, origin, sequence, source, day, exchanges, prices, ingested in sorted(
        (row for row in rows if row[0]), key=lambda row: row[:3]
    ):
        if when > cutoff or (ingested and (not parse_time(ingested) or parse_time(ingested) > cutoff)):
            continue
        if day and "listing_date" in facts and facts["listing_date"]["value"] != day:
            facts = {field: fact for field, fact in facts.items() if field == "exchanges"}
        for field, value in present_fields(dict(listing_date=day, exchanges=exchanges) | prices).items():
            if field in {"nse_open", "bse_open"} and not opening_eligible(when, day):
                continue
            facts[field] = dict(value=value, observed_at=stamp(when), source=source)
            if capture:
                facts[field]["_capture"] = (when, origin, sequence)
            if ingested:
                facts[field]["ingested_at"] = ingested
    return facts


def settlement_state(db, key, at, *, prior=None, capture=False):
    """Resolve available manual outcome facts and the dated benchmark context."""
    if prior is None:
        prior = settlement_candidates(db, key, at)
    facts = outcome_fields(db, key, at, prior, capture=True)
    venue = facts.get("exchanges", {})
    provenance = {}
    history = canonical_calendar_history(db, key, at, merge=False, provenance=provenance)
    for when, supplied in history:
        source_venue = present_fields(supplied).get("exchanges")
        if source_venue is None or (venue and when < parse_time(venue["observed_at"])):
            continue
        if "_capture" in venue and when == parse_time(venue["observed_at"]):
            # A settlement's frozen calendar copy is not a new observation.
            # For explicit operator venues compare the calendar sequence seen
            # at ingestion. The two tables' independent IDs are not comparable.
            _, origin, seq = venue["_capture"]
            if origin:
                receipt = provenance.get("exchanges")
                if not receipt or receipt[0] != when or not db.execute(
                        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='outcome_calendar_order'").fetchone():
                    continue
                order = db.execute("SELECT calendar_through FROM outcome_calendar_order WHERE evidence_id=?",
                                   (seq,)).fetchone()
                if not order or receipt[1] <= order[0]:
                    continue
            elif venue["source"] != "Calendar":
                continue
        venue = dict(value=source_venue, source="Calendar", observed_at=stamp(when))
    if not capture:
        for fact in facts.values():
            fact.pop("_capture", None)
    if not venue and prior:
        # Some pre-upgrade outcomes have an undated issuer row. Preserve
        # that legacy path only when no dated venue supersedes it.
        latest = max(prior, key=lambda row: (parse_time(row[0]), row[2]))
        if valid_settlement(db, latest):
            return facts, latest[3]
    # Persist the same venue evidence that selected the benchmark. A calendar
    # revision is not a new observation of the actual listing date or prices.
    if venue:
        facts["exchanges"] = venue
    return facts, benchmark(venue.get("value"))


def settlement_at(db, key, at):
    candidates = settlement_candidates(db, key, at)
    if not candidates:
        return None, "outcome_pending"
    latest = max(candidates, key=lambda row: (parse_time(row[0]), row[2]))
    if not valid_settlement(db, latest):
        return None, "invalid_latest_outcome"
    facts, venue = settlement_state(db, key, at, prior=candidates)
    if (facts.get("listing_date", {}).get("value") != latest[1]
            or venue != latest[3]
            or facts.get("final_issue_price", {}).get("value") != latest[4]
            or facts.get(venue.lower() + "_open", {}).get("value") != latest[5]):
        return None, "outcome_pending"
    return latest, "verified"


def _stored_issues(db):
    for key, payload, observed, active in db.execute("SELECT id,data,observed_at,active FROM ipos ORDER BY id"):
        yield dict(json.loads(payload), issue_id=key, observed_at=observed, visible=bool(active))


def issues(db, at=None):
    return [item for item in tracked_issues(db, at) if item["visible"]]


def legacy_projection(db, key):
    """A stored projection predating every source observation is a dated legacy fact."""
    row = db.execute("""SELECT observed_at,data FROM ipos WHERE id=?
                        AND NOT EXISTS (SELECT 1 FROM calendar_baselines WHERE issue_id=ipos.id)""",
                     (key,)).fetchone()
    if not row or not (when := parse_time(row[0])):
        return None
    # SQLite julianday rounds to milliseconds. Compare exact instants here.
    for (observed,) in db.execute("SELECT observed_at FROM calendar_observations WHERE issue_id=?", (key,)):
        prior = parse_time(observed)
        if not prior or prior <= when:
            return None
    return row


def preserve_calendar_baseline(db, key):
    if row := legacy_projection(db, key):
        db.execute("INSERT OR IGNORE INTO calendar_baselines VALUES (?,?,?)", (key, *row))


def calendar_conflicts_at(db, at):
    conflicts = {}
    for row in calendar_review(db, at):
        key = canonical_issue(db, row["issue_id"], at)
        conflicts.setdefault(key, set()).add(row["reason"])
    return conflicts


def calendar_review(db, at):
    out = []
    for key, when, reason, evidence in db.execute("""
        SELECT c.issue_id,c.observed_at,c.reason,c.evidence FROM calendar_conflicts c
        WHERE c.observed_at<=? AND NOT EXISTS (
            SELECT 1 FROM calendar_conflict_resolutions r WHERE r.issue_id=c.issue_id
            AND r.resolved_at<=? AND c.observed_at<=r.latest_conflict_at
        ) ORDER BY 1,2,3,4
    """, (stamp(at), stamp(at))):
        revision = hashlib.sha256(evidence.encode()).hexdigest()
        out.append(dict(issue_id=key, observed_at=when, reason=reason,
                        revision=revision, evidence=json.loads(evidence)))
    return out


def invalid_detail_identity(row):
    raw = row.get("detail_url")
    if not raw:
        return False
    url = calendar.detail_url(raw)
    return not url


def resolve_calendar(db, key, revision, source, reason, at):
    if not source.strip() or not reason.strip():
        raise ValueError("Calendar resolution requires source and reason")
    pending = [row for row in calendar_review(db, at) if row["issue_id"] == key]
    if not pending:
        raise ValueError("No pending calendar conflict")
    if revision == "retain":
        history = canonical_calendar_history(db, key, at)
        if not history:
            raise ValueError("No trusted calendar revision to retain")
        evidence = dict(history[-1][1])
        evidence.pop("calendar_authority", None)
    else:
        evidence = next((row["evidence"] for row in pending if row["revision"] == revision), None)
        if not evidence:
            raise ValueError("Unknown calendar evidence revision")
    if invalid_detail_identity(evidence):
        raise ValueError("Resolve contradictory source identifiers before accepting this calendar revision")
    payload = json.dumps(evidence, sort_keys=True)
    db.execute("INSERT INTO calendar_conflict_resolutions VALUES (?,?,?,?,?,?)",
               (key, stamp(at), max(row["observed_at"] for row in pending), source, reason, payload))
    save_calendar_observation(db, key, at, source, payload, "accepted")
    db.execute("UPDATE ipos SET data=?, observed_at=?, active=1 WHERE id=?", (payload, stamp(at), key))
    db.execute("INSERT OR REPLACE INTO calendar_visibility VALUES (?,?,1)", (key, stamp(at)))
    return key


def calendar_history(db, issue_id, at, *, include_authority=False, receipts_out=None):
    """Return dated accepted revisions. Legacy refresh logs establish prior authority."""
    hold = None
    # Read-only evaluation can be run directly on the previous schema.
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='alias_calendar_holds'").fetchone():
        hold = db.execute("SELECT through_observation FROM alias_calendar_holds WHERE alias=? AND recorded_at<=?",
                          (issue_id, stamp(at))).fetchone()
    through = datetime.fromisoformat(hold[0]) if hold else None
    by_time = {}
    entries = list(db.execute("""
        SELECT o.observed_at,o.data,CASE WHEN o.source='Stored calendar' THEN 0 ELSE 1 END FROM calendar_observations o
        LEFT JOIN calendar_observation_authority a USING (issue_id,observed_at,data)
        WHERE o.issue_id=? AND (
            a.classification='accepted' OR (a.classification IS NULL AND (
                o.source='Stored calendar' OR EXISTS (
                    SELECT 1 FROM refresh_log r WHERE r.job='calendar'
                    AND r.success=1 AND r.message='' AND r.attempted_at=o.observed_at
                    AND r.source=o.source
                )
            ))
        )
        UNION ALL SELECT observed_at,data,0 FROM calendar_baselines WHERE issue_id=?
        UNION ALL SELECT resolved_at,evidence,1 FROM calendar_conflict_resolutions WHERE issue_id=?
        """, (issue_id, issue_id, issue_id)))
    if row := legacy_projection(db, issue_id):
        entries.append((*row, 0))
    received = {}
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='calendar_receipt_order'").fetchone():
        has_ingestion = db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='calendar_receipt_ingestion'").fetchone()
        receipts = """SELECT r.observed_at,r.data,r.id,r.source,NULL FROM calendar_receipt_order r
                      WHERE r.issue_id=? AND r.observed_at<=? ORDER BY r.id"""
        args = (issue_id, stamp(at))
        if has_ingestion:
            receipts = """SELECT r.observed_at,r.data,r.id,r.source,i.ingested_at FROM calendar_receipt_order r
                          LEFT JOIN calendar_receipt_ingestion i ON i.receipt_id=r.id
                          WHERE r.issue_id=? AND r.observed_at<=?
                          AND (i.ingested_at IS NULL OR i.ingested_at<=?) ORDER BY r.id"""
            args += (stamp(at),)
        for raw, payload, seq, source, known in db.execute(receipts, args):
            when = parse_time(raw)
            if not when or when > at or (known and (not parse_time(known) or parse_time(known) > at)):
                continue
            values = present_fields(json.loads(payload))
            received.setdefault(when, {}).update(values)
            if receipts_out is not None:
                receipts_out.append((when, seq, source, parse_time(known) if known else None, values))
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='calendar_receipt_ingestion'").fetchone():
        delayed = set(db.execute("""SELECT r.observed_at,r.data FROM calendar_receipt_order r
                                   JOIN calendar_receipt_ingestion i ON i.receipt_id=r.id
                                   WHERE r.issue_id=? AND i.ingested_at>?""", (issue_id, stamp(at))))
        entries = [entry for entry in entries if entry[:2] not in delayed or not entry[2]]
    for observed, payload, trusted in entries:
        when = parse_time(observed)
        if when and when <= at and (through is None or when > through):
            decoded = json.loads(payload)
            normalized = json.dumps(decoded, sort_keys=True)
            at_time = by_time.setdefault(when, {})
            prior = at_time.get(normalized)
            if include_authority:
                decoded["calendar_authority"] = "accepted" if trusted or (
                    prior and prior.get("calendar_authority") == "accepted"
                ) else "dated_legacy"
            at_time[normalized] = decoded
    for when, values in received.items():
        if include_authority:
            values["calendar_authority"] = "accepted"
        by_time[when] = {"received": values}
    return [(when, next(iter(rows.values())) if len(rows) == 1 else
             {"source_status": "historical_unresolved"})
            for when, rows in sorted(by_time.items())]


def save_calendar_observation(db, key, at, source, payload, classification):
    args = (key, stamp(at), payload)
    db.execute("INSERT OR IGNORE INTO calendar_observations VALUES (?,?,?,?)",
               (key, stamp(at), source, payload))
    db.execute("INSERT OR IGNORE INTO calendar_observation_authority VALUES (?,?,?,?)",
               (*args, classification))


def present_fields(values):
    return {key: value for key, value in values.items()
            if value is not None and (not isinstance(value, str)
                                      or value.strip().casefold() not in ("", "-", "n/a", "na", "—"))}


def merged_calendar_history(entries):
    """Project the latest supplied field values at each receipt."""
    current = {}
    history = []
    for when, payload in sorted(entries, key=lambda entry: entry[0]):
        if payload.get("source_status") == "historical_unresolved":
            if not current:
                history.append((when, payload))
            continue
        values = present_fields(payload)
        if "listing_date" in values:
            values["listing_date_authority"] = values.get("calendar_authority")
        current.update(values)
        history.append((when, current.copy()))
    return history


def canonical_calendar_history(db, key, at, *, provenance=None, merge=True):
    # Equal instants across aliases use the original global receipt order.
    receipts = []
    entries = [entry for alias in issue_aliases(db, canonical_issue(db, key, at), at)
               for entry in calendar_history(db, alias, at, include_authority=True, receipts_out=receipts)]
    if not receipts:
        return merged_calendar_history(entries) if merge else sorted(entries, key=lambda row: row[0])
    grouped = {}
    for when, seq, source, known, values in sorted(receipts):
        grouped.setdefault(when, {"calendar_authority": "accepted"}).update(values)
    events = [(t, v) for t, v in entries if t not in grouped] + list(grouped.items())
    if provenance is not None:
        for when, seq, source, known, values in sorted(receipts):
            for field, value in values.items():
                provenance[field] = (when, seq, source, known, value)
        for when, values in entries:
            if when not in grouped:
                for field in present_fields(values):
                    if field in provenance and provenance[field][0] < when:
                        provenance.pop(field)
    return merged_calendar_history(events) if merge else sorted(events, key=lambda row: row[0])


def tracked_issues(db, at=None):
    cutoff = at or calendar.now()
    stored = {item["issue_id"]: item for item in _stored_issues(db)}
    visibility = {}
    stored_visibility = list(db.execute("SELECT issue_id,changed_at,visible FROM calendar_visibility"))
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='calendar_visibility_events'").fetchone():
        stored_visibility.extend(db.execute(
            "SELECT issue_id,changed_at,visible FROM calendar_visibility_events ORDER BY id"))
    for key, when, visible in sorted(stored_visibility, key=lambda row: parse_time(row[1])):
        visibility.setdefault(key, False)
        if parse_time(when) <= cutoff:
            visibility[key] = bool(visible)
    grouped = {}
    visible_keys = set()
    for key, item in stored.items():
        canonical = canonical_issue(db, key, cutoff)
        history = calendar_history(db, key, cutoff, include_authority=True)
        if not history:
            continue
        if visibility.get(key, item["visible"]):
            visible_keys.add(canonical)
        grouped.setdefault(canonical, []).extend(history)

    settled_keys = {canonical_issue(db, key, cutoff) for key, verified in db.execute(
        "SELECT issue_id,verified_at FROM listing_outcomes"
    ) if (when := parse_time(verified)) and when <= cutoff}
    receipt_keys = {canonical_issue(db, key, cutoff) for key, ingested in db.execute(
        "SELECT issue_id,ingested_at FROM collection_evidence WHERE kind='outcome_receipt'"
    ) if (when := parse_time(ingested)) and when <= cutoff}
    tracked = {}
    for canonical, entries in grouped.items():
        when, payload = canonical_calendar_history(db, canonical, cutoff)[-1]
        original = stored[canonical]
        if payload.get("source_status") == "historical_unresolved":
            payload = dict(payload, name=original["name"])
        item = dict(payload, issue_id=canonical, observed_at=stamp(when),
                    visible=canonical in visible_keys)
        outcome = settlement_at(db, canonical, cutoff)[0] if canonical in settled_keys else None
        if outcome:
            item.update(source_status="listed", listing_date=outcome[1])
        elif canonical in receipt_keys:
            facts, _ = settlement_state(db, canonical, cutoff,
                                        prior=None if canonical in settled_keys else [])
            if facts.get("listing_date"):
                item["listing_date"] = facts["listing_date"]["value"]
                if canonical in settled_keys:
                    item["source_status"] = "listed"
        item.setdefault("calendar_authority", "dated_legacy")
        tracked[canonical] = item
    return list(tracked.values())


def tracked_issue(db, issue_id, at=None):
    resolved = canonical_issue(db, issue_id, at)
    return next((item for item in tracked_issues(db, at) if item["issue_id"] == resolved), None)


def record_calendar_conflict(db, key, at, source, variants, reason):
    key = canonical_issue(db, key, at)
    preserve_calendar_baseline(db, key)
    if not db.execute("SELECT 1 FROM ipos WHERE id=?", (key,)).fetchone():
        first = variants[min(variants)]
        db.execute("INSERT INTO ipos VALUES (?,?,?,0)",
                   (key, json.dumps({"name": first["name"]}), stamp(at)))
    else:
        db.execute("UPDATE ipos SET active=1 WHERE id=?", (key,))
    for payload in variants:
        save_calendar_observation(db, key, at, source, payload, "partial")
        db.execute("INSERT OR IGNORE INTO calendar_conflicts VALUES (?,?,?,?)",
                   (key, stamp(at), reason, payload))


def calendar_component_report(parts):
    return [
        dict(scope=scope, received_at=stamp(when) if state != "failed" else None,
             result=state, reason=diagnostic_code(message), rows=len(rows))
        for scope, when, state, message, rows in parts
    ]


def _record_calendar_sources(db, fetcher, at, fallback):
    parts = getattr(fetcher, "calendar_sources", None) or [fallback]
    db.executemany("INSERT OR IGNORE INTO calendar_sources VALUES (?,?,?,?,?,?)", (
        (stamp(at), scope, stamp(received), status,
         diagnostic_code(message) or "", json.dumps(rows, sort_keys=True))
        for scope, received, status, message, rows in parts
    ))


def provisional_issues(db, at):
    """Return only new candidates from the last successful, incomplete retrieval."""
    latest = next(((when, message) for when, success, message, _ in
                   reversed(dated_attempts(db, "calendar", "", at)) if success), None)
    if not latest or not latest[1]:
        return []
    known = {item["issue_id"] for item in tracked_issues(db, at)}
    candidates = {}
    for (data,) in db.execute("""SELECT data FROM calendar_sources
            WHERE refreshed_at=? AND status!='failed' ORDER BY scope""", (latest[0],)):
        for row in json.loads(data):
            key = canonical_issue(db, calendar.identity(row), at)
            if key not in known and calendar.status(row, at) in ("upcoming", "open", "closing today", "awaiting dates"):
                candidates[key] = dict(name=row["name"], source_identity=key, observed_at=latest[0])
    return [candidates[key] for key in sorted(candidates)]


def calendar_refresh_deadline(at):
    local = at.astimezone(IST)
    deadline = local.replace(hour=7, minute=0, second=0, microsecond=0)
    return deadline if local >= deadline else deadline - timedelta(days=1)


def prepare_transport(fetcher, db, claim, clock, deadline):
    http = getattr(fetcher, "http", None)
    if type(http) is PoliteSession:
        http = fetcher.http = ObservationSession(db)
    if isinstance(http, ObservationSession):
        http.start(claim, clock, deadline)
        claim.transport = http
        return http
    return None


def collection_context(job, source, intervals):
    bounds = [(stamp(left), stamp(right)) for left, right in intervals] if job == "subscriptions" else []
    return hashlib.sha256(json.dumps([source, bounds]).encode()).hexdigest()


def collection_state(db, job, key, at, window, intervals, source, *, force=False, historical=False):
    """Determine due work using the same receipt and reservation rules for every caller."""
    if not config.scrapers_enabled():
        return "disabled", "Live collection disabled", None
    context = collection_context(job, source, intervals)
    applicable = dated_attempts(db, job, key, at, scope=(stamp(window), context, intervals, source))
    if not force and any(row[1] and (job != "calendar" or not row[2]) for row in applicable):
        return "done", "Already refreshed in this window", None
    reason, retry_at = reservation_status(db, job, key, window, at, force=force, source=source,
                                          context=context, historical=historical)
    if applicable:
        latest = applicable[-1]
        if latest[2] != "attempt_timed_out" and (not latest[1] or latest[2] or (force and job == "calendar")):
            retry = stamp(parse_time(latest[0]) + timedelta(minutes=5))
            if retry > stamp(at):
                if reason:
                    retry_at = max(retry, retry_at) if retry_at else None
                else:
                    return "skipped", "Waiting for retry cooldown", retry
    if reason:
        return "skipped", f"Collection reservation: {reason}", retry_at
    return "due", "Refresh window open", None


def overlapping_completion(db, decision, requested_at, last_log_id):
    """A refresh begun during another attempt does not force a second retrieval."""
    return db.execute("""SELECT 1 FROM refresh_attempt_context AS attempt
                         JOIN refresh_log AS log ON log.id=attempt.log_id
                         WHERE log.job=? AND log.issue_id=? AND log.success=1
                           AND window_start=? AND context=? AND (ingested_at>? OR log.id>?) LIMIT 1""",
                      (decision.job, decision.key, stamp(decision.window), decision.context,
                       stamp(requested_at), last_log_id)).fetchone() is not None


def refresh_calendar(db, force=False, fetcher=None, instant=None, *, events=None):
    fixed_time = instant is not None
    instant = instant or calendar.now()
    due = calendar_refresh_deadline(instant)
    requested = instant
    last_log_id = db.execute("SELECT COALESCE(MAX(id),0) FROM refresh_log").fetchone()[0] if force else None
    claim = None
    deferred = None
    enabled = config.scrapers_enabled()
    def status():
        attempts = dated_attempts(db, "calendar", "", instant)
        last = next(((when, source) for when, success, message, source in reversed(attempts)
                     if success and not message), None)
        attempt = attempts[-1] if attempts else None
        error = diagnostic_code(attempt[2]) if attempt else ""
        state = "cached" if last else "unavailable"
        if error:
            state = "partial" if attempt[1] else "stale" if last else "unavailable"
        return last, state, error

    if enabled:
        with write_transaction(db):
            if not fixed_time:
                instant = calendar.now()
                due = calendar_refresh_deadline(instant)
            last, state, error = status()
            decision = collection_decision(db, instant, force=force)
            if force and overlapping_completion(db, decision, requested, last_log_id):
                deferred = "already_completed"
            elif decision.state == "due" or decision.reason.startswith("Collection reservation:"):
                claim = Reservation(db, "calendar", "", due, instant, force=force, events=events,
                                    source=decision.source, context=decision.context)
    else:
        last, _, error = status()
        state = "disabled"
    if claim and claim.reason:
        deferred = claim.reason
    if claim and not claim.reason:
        fetcher = fetcher or ChittorgarhFetcher()
        transport = None
        try:
            transport = prepare_transport(fetcher, db, claim, calendar.now, due + timedelta(days=1))
            if isinstance(fetcher, ChittorgarhFetcher):
                previous_html = db.execute("""
                    SELECT status,message FROM calendar_sources WHERE scope='html'
                    AND refreshed_at BETWEEN ? AND ? ORDER BY refreshed_at DESC LIMIT 1
                    """, (stamp(due), stamp(instant))).fetchone()
                fetcher.skip_calendar_html = bool(not force and previous_html
                    and previous_html[0] == "failed" and permanent_html_failure(previous_html[1]))
            visible = fetcher.fetch_active_ipo_schedule()
            parts = getattr(fetcher, "calendar_sources", ())
            successful_parts = [part for part in parts if part[2] != "failed"]
            if transport:
                transport.remaining()
            if not fixed_time:
                instant = max((part[1] for part in successful_parts),
                              default=(transport.received_at if transport else None) or calendar.now())
            rows = getattr(fetcher, "calendar_rows", visible)
            source = getattr(fetcher, "calendar_source", "Chittorgarh JSON")
            observations = [
                (row, part[1] if not fixed_time else instant,
                 "Chittorgarh HTML" if part[0] == "html" else source)
                for part in successful_parts for row in part[4]
            ] if successful_parts else [(row, instant, source) for row in rows]
            warning = getattr(fetcher, "calendar_warning", None)
            if warning and transport:
                warning = "calendar_component_incomplete"
            with write_transaction(db):
                finished = instant if fixed_time else calendar.now()
                if transport:
                    transport.remaining()
                state = ("terminal" if warning and not getattr(fetcher, "calendar_retryable", True)
                         else "partial" if warning else "complete")
                claim.finish(finished, state, due + timedelta(days=1))
                if warning:
                    claim.event["result"] = "partial"
                if calendar_refresh_deadline(instant) != due:
                    raise ClaimLost
                claim.event["components"] = calendar_component_report(parts)
                if warning and any(entry[2] == "failed" for entry in parts):
                    claim.event["reason"] = "source_component_failed"
                _record_calendar_sources(db, fetcher, instant, (
                    source, instant, "partial" if warning else "complete", warning or "", rows))
                before_visibility = {key: (observed, active) for key, observed, active in db.execute(
                    "SELECT id,observed_at,active FROM ipos"
                )}
                before = {key: (data, active) for key, data, active in db.execute("SELECT id,data,active FROM ipos")}
                seen = set()
                for row, received_at, provider in sorted(observations, key=lambda entry: entry[1]):
                    key = canonical_issue(db, calendar.identity(row), finished)
                    seen.add(key)
                    preserve_calendar_baseline(db, key)
                    supplied = present_fields(row)
                    previous = db.execute("SELECT data,observed_at FROM ipos WHERE id=?", (key,)).fetchone()
                    projection = json.loads(previous[0]) if previous else {}
                    if not previous or not parse_time(previous[1]) or parse_time(previous[1]) <= received_at:
                        projection.update(supplied)
                        db.execute("""INSERT INTO ipos VALUES (?,?,?,1)
                            ON CONFLICT(id) DO UPDATE SET data=excluded.data,
                            observed_at=excluded.observed_at,active=1""",
                            (key, json.dumps(projection), stamp(received_at)))
                    evidence = json.dumps(supplied, sort_keys=True)
                    save_calendar_observation(db, key, received_at, provider, evidence, "partial" if warning else "accepted")
                    receipt = db.execute("""INSERT OR IGNORE INTO calendar_receipt_order
                        (issue_id,observed_at,source,data) VALUES (?,?,?,?)""",
                        (key, stamp(received_at), provider, evidence))
                    if receipt.rowcount:
                        db.execute("INSERT INTO calendar_receipt_ingestion VALUES (?,?)",
                                   (receipt.lastrowid, stamp(finished)))
                if not warning:
                    db.executemany("UPDATE ipos SET active=0 WHERE id=? AND active=1",
                                   ((key,) for key in before.keys() - seen))
                after = {key: (data, active) for key, data, active in db.execute("SELECT id,data,active FROM ipos")}
                for key, (_, active) in after.items():
                    prior = before_visibility.get(key)
                    if prior and datetime.fromisoformat(prior[0]) < instant:
                        db.execute("""INSERT OR IGNORE INTO calendar_visibility
                            SELECT ?,?,? WHERE NOT EXISTS (
                            SELECT 1 FROM calendar_visibility WHERE issue_id=?
                            UNION ALL SELECT 1 FROM calendar_visibility_events WHERE issue_id=?)""",
                            (key, *prior, key, key))
                    if not prior or prior[1] != active:
                        db.execute("INSERT INTO calendar_visibility_events(issue_id,changed_at,visible) VALUES (?,?,?)",
                                   (key, stamp(finished), active))
                claim.event.update(rows_changed=sum(before.get(key) != value for key, value in after.items()),
                                   result="empty" if not warning and not rows else claim.event["result"])
                log(db, "calendar", instant, source, warning or "", claim=claim, finished=finished)
                if transport:
                    transport.remaining()
            if not warning:
                last = (stamp(instant), source)
            state, error = ("partial" if warning else "live"), warning or ""
        except ClaimLost:
            claim.conclude_lost(instant if fixed_time else calendar.now(), "calendar", due + timedelta(days=1))
            last, state, error = status()
        except FetchError as exc:
            if not fixed_time:
                instant = calendar.now()
            try:
                message = (str(exc) if isinstance(exc, ObservationFetchError) or not transport
                           else "invalid_calendar_response")
                with write_transaction(db):
                    claim.finish(instant, "retry" if getattr(exc, "retryable", True) else "terminal",
                                 due + timedelta(days=1), reason=diagnostic_code(message))
                    claim.event["components"] = calendar_component_report(
                        getattr(fetcher, "calendar_sources", ()))
                    _record_calendar_sources(db, fetcher, instant, ("Chittorgarh", instant, "failed", message, []))
                    log(db, "calendar", instant, "Chittorgarh", message, False, claim=claim)
                state, error = ("stale" if last else "unavailable"), message
            except ClaimLost:
                claim.conclude_lost(instant, "calendar", due + timedelta(days=1))
                last, state, error = status()
    if not fixed_time:
        instant = calendar.now()
    successful = next(((when, source) for when, success, _, source in
                       reversed(dated_attempts(db, "calendar", "", instant)) if success), None)
    return {"state": state, "deferred": deferred, "error": diagnostic_code(error), "source": diagnostic_source(last[1]) if last else None,
            "last_fetched_at": successful[0] if successful else None,
            "last_fetched_source": diagnostic_source(successful[1]) if successful else None,
            "provisional": provisional_issues(db, instant),
            "as_of": last[0] if last else None, "items": calendar.active(issues(db, instant), instant)}


def _content_digest(values):
    return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()


def detail_digest(values, *, metadata=None, event=None):
    digest = _content_digest(values if metadata is None else {"statement": {**values, **metadata}})
    if event is not None:
        # Distinguish a new sourced revision from an exact retry of that event.
        digest = _content_digest({"event": event, "content": digest})
    return digest


def record_detail_receipt(db, key, job, source, observed, ingested, values, *, metadata=None, event=None):
    digest = detail_digest(values, metadata=metadata, event=event)
    inserted = db.execute("""INSERT OR IGNORE INTO detail_receipts
        (issue_id,job,source,observed_at,ingested_at,fields,content_digest) VALUES (?,?,?,?,?,?,?)""",
        (key, job, source, stamp(observed), stamp(ingested), json.dumps(sorted(values)), digest))
    return inserted.lastrowid if inserted.rowcount else None


def supplied_number(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (ValueError, TypeError, OverflowError):
        return None


def live_subscription_fields(db, key, at, *, receipt=None):
    observed_limit, sequence_limit = receipt if receipt is not None else (at, None)
    aliases = issue_aliases(db, key, at)
    result = {}
    readings = []
    for alias in aliases:
        for observed, source, raw in db.execute("""SELECT observed_at,source,data FROM subscription_snapshots
            WHERE issue_id=? UNION ALL SELECT observed_at,source,data FROM subscription_observation_revisions
            WHERE issue_id=?""", (alias, alias)):
            when = parse_time(observed)
            if when and when <= observed_limit and (receipt is None or when < observed_limit):
                readings.extend((when, -1, field, value, source)
                                for field, value in json.loads(raw).items() if field in SUB_COLS)
        hidden = set()
        for sequence, field, value, observed, ingested, source in db.execute(
                "SELECT receipt_id,field,value,observed_at,ingested_at,source FROM live_subscriptions WHERE issue_id=?",
                (alias,)):
            if (parse_time(observed) <= observed_limit and parse_time(ingested) <= at
                    and (sequence_limit is None or sequence <= sequence_limit)):
                readings.append((parse_time(observed), sequence, field, value, source))
            else:
                hidden.add(field)
        if hidden:
            # A newer live value may have displaced the applicable reading.
            # Its receipt can rule out older values but cannot supply a number.
            for seq, observed, fields in db.execute("""
                    SELECT id,observed_at,fields FROM detail_receipts
                    WHERE issue_id=? AND job='subscriptions' AND observed_at<=?
                    AND ingested_at<=? AND (? IS NULL OR id<=?)""",
                    (alias, stamp(observed_limit), stamp(at), sequence_limit, sequence_limit)):
                for field in hidden.intersection(json.loads(fields)):
                    readings.append((parse_time(observed), seq, field, None, None))
    for observed, _, field, value, source in sorted(readings, key=lambda entry: entry[:2]):
        if source is None and value is None:
            result.pop(field, None)
            continue
        result[field] = dict(value=value, observed_at=stamp(observed), source=source)
    return result


def save_subscription(db, item, data, instant, source, confirmation=None, *, ingested=None, event=None):
    key = item["issue_id"]
    ingested = ingested or instant
    values = {}
    for field, raw in present_fields(data).items():
        if field in SUB_COLS:
            number = supplied_number(raw)
            if number is None:
                raise ValueError(f"Unreadable subscription field {field}")
            values[field] = number
    receipt_id = record_detail_receipt(db, key, "subscriptions", source, instant, ingested, values, event=event)
    if receipt_id is None:
        return 0
    for field, value in values.items():
        db.execute("""INSERT INTO live_subscriptions VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(issue_id,field) DO UPDATE SET value=excluded.value,
            observed_at=excluded.observed_at,ingested_at=excluded.ingested_at,source=excluded.source,
            receipt_id=excluded.receipt_id
            WHERE excluded.observed_at >= live_subscriptions.observed_at""",
            (key, field, value, stamp(instant), stamp(ingested), source, receipt_id))
    return len(values)


def subscription_readings(db):
    """Read append-only observations and earlier snapshot-only history once each."""
    return db.execute("""SELECT issue_id,window,observed_at,source,data,invalid_fields
        FROM subscription_observation_revisions
        UNION ALL
        SELECT s.issue_id,s.window,s.observed_at,s.source,s.data,'[]' FROM subscription_snapshots s
        WHERE s.confirmation IS NULL AND NOT EXISTS (
            SELECT 1 FROM subscription_observation_revisions r WHERE r.issue_id=s.issue_id
            AND r.window=s.window AND r.observed_at=s.observed_at AND r.source=s.source)
        ORDER BY issue_id,observed_at,window,source""")


CORE_FINANCIALS = {"latest_total_income_cr", "latest_annual_pat_cr", "latest_net_worth_cr"}


def financial_revision_at(db, issue_id, at):
    """Return the latest substantive set of issuer terms observed in the feed."""
    previous = {}
    revision = None
    relevant = ("detail_url", "issue_size_cr", "price_band_low", "price_band_high", "ofs_share")
    for observed, row in canonical_calendar_history(db, issue_id, at):
        if row.get("source_status") == "historical_unresolved":
            continue
        if row.get("calendar_authority") != "accepted":
            continue
        terms = {field: row[field] for field in relevant if row.get(field) is not None}
        if any(previous.get(field) != value for field, value in terms.items()):
            revision = observed
            previous.update(terms)
    return revision


def save_financials(db, key, data, observed, source, *, ingested=None):
    values = {field: value for field, value in present_fields(data).items()
              if field in FUNDAMENTAL_KEYS + FUNDAMENTAL_CONTEXT_KEYS}
    metadata = {field: data[field] for field in (
        "financial_period", "financial_basis", "financial_units", "financial_periods"
    ) if data.get(field) is not None}
    receipt_id = record_detail_receipt(db, key, "financials", source, observed, ingested or observed,
                                       values, metadata=metadata)
    if not receipt_id or not values:
        return
    encoded = json.dumps({**values, **metadata}, sort_keys=True)
    if ingested and ingested > observed:
        # Legacy snapshot rows have no ingestion timestamp. Use the receipt-keyed
        # payload to keep the statement invisible until it was actually stored.
        db.execute("INSERT INTO financial_snapshot_variants VALUES (?,?)", (receipt_id, encoded))
        return
    previous = db.execute("""SELECT 1 FROM financial_snapshots
        WHERE issue_id=? AND source=? AND observed_at<=? AND data=? LIMIT 1""",
        (key, source, stamp(observed), encoded)).fetchone()
    if previous:
        return
    inserted = db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?) ON CONFLICT DO NOTHING",
                          (key, stamp(observed), source, encoded))
    if not inserted.rowcount:
        db.execute("INSERT INTO financial_snapshot_variants VALUES (?,?)", (receipt_id, encoded))


def _financial_history(db, key, at, *, receipt=None):
    """Resolve receipts to their payload before ordering across sources and aliases."""
    observed_limit, sequence_limit = receipt if receipt is not None else (at, None)
    events = []
    for alias in issue_aliases(db, key, at):
        applicable_receipts = []
        for seq, raw, ingested, source, digest, payload in db.execute("""
                SELECT r.id,r.observed_at,r.ingested_at,r.source,r.content_digest,v.data
                FROM detail_receipts r LEFT JOIN financial_snapshot_variants v ON v.receipt_id=r.id
                WHERE r.issue_id=? AND r.job='financials'""", (alias,)):
            when = parse_time(raw)
            if (when and when <= observed_limit and parse_time(ingested) <= at
                    and (sequence_limit is None or seq <= sequence_limit)):
                applicable_receipts.append((when, source, digest))
                events.append((when, seq, alias, source, json.loads(payload) if payload else None, digest))
        applicable = set(applicable_receipts)
        for raw, source, payload in db.execute(
                "SELECT observed_at,source,data FROM financial_snapshots WHERE issue_id=?", (alias,)):
            when = parse_time(raw)
            if not when or when > observed_limit:
                continue
            values = json.loads(payload)
            if receipt is not None and when == observed_limit:
                # A legacy row alone cannot establish capture order at a tie.
                figures = {k: v for k, v in values.items() if k in FUNDAMENTAL_KEYS + FUNDAMENTAL_CONTEXT_KEYS}
                if not any((when, source, digest) in applicable for digest in
                           (_content_digest({"statement": values}), _content_digest(figures))):
                    continue
            events.append((when, 0, alias, source, values, None))

    payloads = {}
    history = []
    for when, seq, alias, source, values, digest in sorted(events, key=lambda event: event[:2]):
        if values is not None:
            payloads[alias, source, _content_digest({"statement": values})] = values
            # Older receipts hashed only the supplied figures, excluding statement metadata.
            figures = {k: v for k, v in values.items() if k in FUNDAMENTAL_KEYS + FUNDAMENTAL_CONTEXT_KEYS}
            payloads[alias, source, _content_digest(figures)] = values
        else:
            values = payloads.get((alias, source, digest))
        if values:
            history.append((when, source, values))
    return history


def financial_fields(db, key, at, *, receipt=None):
    """Latest reported figures with their original statement and receipt details."""
    result = {}
    for when, source, values in _financial_history(db, key, at, receipt=receipt):
        for field in values.keys() & CORE_FINANCIALS:
            if supplied_number(values[field]) is not None:
                result[field] = dict(value=values[field], source=source, observed_at=stamp(when),
                                     period=values.get("financial_periods", {}).get(field)
                                     or values.get("financial_period"),
                                     basis=values.get("financial_basis"), units=values.get("financial_units"))
    return result


def financial_statement_complete(db, key, at):
    return _statement_complete(_financial_history(db, key, at))


def _statement_complete(history):
    if not history:
        return False
    latest = history[-1][2]

    def statement(payload, field):
        return (payload.get("financial_periods", {}).get(field) or payload.get("financial_period"),
                payload.get("financial_basis"), payload.get("financial_units"))

    latest_statements = [statement(latest, field) for field in CORE_FINANCIALS if field in latest]
    known = [scope for scope in latest_statements if all(scope)]
    if not known:
        return (len({scope[0] for scope in latest_statements if scope[0]}) <= 1
                and all(supplied_number(latest.get(field)) is not None for field in CORE_FINANCIALS))
    if len(set(known)) != 1:
        return False
    scope = known[0]
    return all(any(statement(values, field) == scope and supplied_number(values.get(field)) is not None
                   for _, _, values in history) for field in CORE_FINANCIALS)


def financial_refresh_window(db, item, at):
    history = _financial_history(db, item["issue_id"], at)
    revision = financial_revision_at(db, item["issue_id"], at)
    local = at.astimezone(IST)
    day_start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if not _statement_complete(history):
        return max(day_start, revision) if revision else day_start
    return revision if revision and revision > history[-1][0] else None


def review_job(item):
    """Single gate for actions that need trusted IPO identity and calendar facts."""
    if invalid_detail_identity(item):
        return "identity_review"
    return None


def detail_window(db, item, at, subscriptions, force):
    """Use the same eligibility rules immediately before dispatch and at receipt."""
    from .collection_evidence import schedule_at
    from .observation_jobs import applicable_subscription_intervals, slot_floor

    if not item or review_job(item) or not item.get("detail_url") or settlement_at(db, item["issue_id"], at)[0]:
        return None
    local = at.astimezone(IST)
    state = calendar.status(item, at)
    listing = item.get("listing_date")
    if (state in ("withdrawn", "postponed", "suspended", "listed", "awaiting dates")
            or (listing and local.date().isoformat() >= listing) or (not listing and state == "closed")):
        return None
    key = item["issue_id"]
    schedule = schedule_at(db, key, at)
    if not item["visible"] and not schedule:
        return None
    if not subscriptions:
        since = financial_refresh_window(db, item, at)
        if since is None and not force:
            return None
        midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
        revision = financial_revision_at(db, key, at)
        since = since or max(midnight, revision or midnight)
        return since, [(since, at + timedelta(microseconds=1))]
    since = slot_floor(local)
    if schedule:
        portions = applicable_subscription_intervals(db, item, at)
        return (since, portions) if portions else None
    if (local.weekday() >= 5 or state not in ("open", "closing today")
            or not config.MONITOR_FROM <= local.strftime("%H:%M") < config.MONITOR_UNTIL):
        return None
    return since, [(since, since + timedelta(minutes=30))]


@dataclass(frozen=True)
class CollectionDecision:
    job: str
    key: str
    source: str
    window: datetime
    intervals: tuple
    state: str
    reason: str
    retry: str | None

    @property
    def context(self):
        return collection_context(self.job, self.source, self.intervals)

    @property
    def deadline(self):
        return max(right for _, right in self.intervals)


def collection_decision(db, at, *, item=None, job="calendar", force=False, historical=False):
    """Resolve the current route and window for both planning and collection."""
    if job == "calendar":
        key, source = "", config.URLS["ipo_schedule"]
        window = calendar_refresh_deadline(at)
        intervals = ((window, window + timedelta(days=1)),)
    else:
        timing = detail_window(db, item, at, job == "subscriptions", force)
        if timing is None:
            return None
        key, source = item["issue_id"], item["detail_url"]
        window, intervals = timing
    state, reason, retry = collection_state(db, job, key, at, window, intervals, source, force=force, historical=historical)
    return CollectionDecision(job, key, source, window, tuple(intervals), state, reason, retry)


class TrialScopeError(ValueError):
    """The selected issuer or its collection route is no longer usable."""


TRIAL_SCOPE_LOST = frozenset({
    "trial_identity_changed", "trial_issue_inactive", "trial_route_changed",
})
TRIAL_ACCESS_STOP = frozenset({
    "http_401", "http_403", "robots_denied", "access_challenge", "unsupported_destination",
    "trial_destination_out_of_scope", "redirect_limit", "cross_host_redirect",
    "rate_limited", "source_cooldown",
})


@dataclass(frozen=True)
class TrialScope:
    issue_id: str
    detail_url: str

    @classmethod
    def select(cls, db, issue_id, at):
        cls.check_identity(db, issue_id, at)
        issue = tracked_issue(db, issue_id, at)
        if issue is None:
            raise TrialScopeError("trial_issue_not_found")
        url = issue.get("detail_url")
        if not url or calendar.detail_url(url) != url or url.rstrip("/").rsplit("/", 1)[-1] != issue_id.split(":")[-1]:
            raise TrialScopeError("trial_route_unavailable")
        scope = cls(issue_id, url)
        scope.verify(db, at, issue)
        return scope

    @staticmethod
    def check_identity(db, issue_id, at):
        # A committed mapping can veto dispatch even if a worker's clock is behind.
        if follow_identity(db, issue_id) != issue_id or follow_identity(db, issue_id, at) != issue_id:
            raise TrialScopeError("trial_identity_changed")

    def verify(self, db, at, issue):
        self.check_identity(db, self.issue_id, at)
        if not issue or issue["issue_id"] != self.issue_id:
            raise TrialScopeError("trial_identity_changed")

        # The calendar writer installs current membership and field values in ipos
        # in the same transaction as dated evidence. Use that projection only as
        # a veto. The dated view still supplies all facts used by the planner.
        row = db.execute("SELECT data,active FROM ipos WHERE id=?", (self.issue_id,)).fetchone()
        if not issue["visible"] or not row:
            raise TrialScopeError("trial_issue_inactive")
        if not row[1] and not any(
            db.execute("SELECT 1 FROM ipos WHERE id=? AND active=1", (alias,)).fetchone()
            for alias in issue_aliases(db, self.issue_id) if alias != self.issue_id
        ):
            raise TrialScopeError("trial_issue_inactive")
        installed_route = json.loads(row[0]).get("detail_url")
        if issue.get("detail_url") != self.detail_url or (installed_route and installed_route != self.detail_url):
            raise TrialScopeError("trial_route_changed")

    def check_destination(self, url, subscriptions, *, for_robots=False, initial_url=None):
        parts = urlsplit(url)
        if parts.query or parts.fragment or parts.netloc != "www.chittorgarh.com" or parts.scheme != "https":
            raise TrialScopeError("trial_destination_out_of_scope")
        if for_robots:
            if parts.path != "/robots.txt":
                raise TrialScopeError("trial_destination_out_of_scope")
            return
        if initial_url and url.rstrip("/") != initial_url.rstrip("/"):
            raise TrialScopeError("trial_destination_out_of_scope")
        if url.rstrip("/") == self.detail_url.rstrip("/"):
            return
        provider_id = self.issue_id.split(":")[-1]
        if subscriptions and re.fullmatch(rf"/ipo_subscription/[\w-]+/{provider_id}/?", parts.path):
            return
        raise TrialScopeError("trial_destination_out_of_scope")


def refresh_details(db, subscriptions=False, fetcher=None, instant=None, issue_ids=None, force=False, *,
                    events=None, trial_scope=None):
    """Collect once per eligible window without holding a database lock during I/O."""
    if not config.scrapers_enabled():
        raise ValueError("Live collection disabled")
    fetcher = fetcher or ChittorgarhFetcher()
    job = "subscriptions" if subscriptions else "financials"
    results = {}
    initial = instant or calendar.now()
    keys = ({trial_scope.issue_id} if trial_scope else issue_ids if issue_ids is not None
            else {row["issue_id"] for row in issues(db, initial)})
    visited = set()
    for candidate in sorted(keys):
        requested = instant or calendar.now()
        last_log_id = db.execute("SELECT COALESCE(MAX(id),0) FROM refresh_log").fetchone()[0] if force else None
        with write_transaction(db):
            at = instant or calendar.now()
            if trial_scope:
                trial_scope.check_identity(db, candidate, at)
            key = canonical_issue(db, candidate, at)
            if key in visited:
                continue
            visited.add(key)
            item = tracked_issue(db, key, at)
            if trial_scope:
                trial_scope.verify(db, at, item)
            if not item or item["issue_id"] != key:
                continue
            decision = collection_decision(db, at, item=item, job=job, force=force)
            if decision is None or (force and overlapping_completion(db, decision, requested, last_log_id)):
                continue
            since, allowed, url = decision.window, decision.intervals, decision.source
            if decision.state != "due" and not decision.reason.startswith("Collection reservation:"):
                continue
            claim = Reservation(db, job, key, since, at, force=force, events=events, source=url,
                                context=decision.context)
            if claim.reason:
                continue
        def check_scope(when):
            if trial_scope:
                trial_scope.check_identity(db, key, when)
            current = tracked_issue(db, key, when)
            if trial_scope:
                trial_scope.verify(db, when, current)
            receipt = detail_window(db, current, when, subscriptions, force)
            if (not receipt or canonical_issue(db, key, when) != key
                    or current["issue_id"] != key or current.get("detail_url") != url
                    or receipt[0] != since):
                raise ValueError("Issue, source or eligibility changed during collection")
            return current, receipt[1]

        claim.check_scope = check_scope
        if trial_scope:
            claim.check_destination = lambda url, **purpose: trial_scope.check_destination(
                url, subscriptions, **purpose)
        deadline = decision.deadline if subscriptions else None
        observed = None
        transport = None
        try:
            method = "fetch_subscriptions" if subscriptions else "fetch_financials"
            fetch = getattr(fetcher, method, None) or fetcher.fetch
            transport = prepare_transport(fetcher, db, claim, calendar.now, deadline)
            if transport:
                fetcher.subscription_intervals = allowed if subscriptions else None
            data = fetch(item["name"], url)
            if transport:
                transport.remaining()
            observed = instant or (transport.received_at if transport else None) or calendar.now()
            with write_transaction(db):
                finished = instant or calendar.now()
                if transport:
                    transport.remaining()
                claim.verify(finished)
                current, current_intervals = check_scope(finished)
                if observed < at and not (subscriptions and transport):
                    raise ValueError("Reading preceded claim")
                business_changes = db.total_changes
                if subscriptions:
                    if not all(any(left <= min(at, observed) <= max(at, observed) < right for left, right in portions)
                               for portions in (allowed, current_intervals)):
                        raise ValueError("Reading arrived outside the requested interval")
                    try:
                        save_subscription(db, current, data, observed, url, ingested=finished)
                    except ValueError as exc:
                        # Retain the eligible raw invalid-field evidence for quality reporting.
                        claim.finish(finished, "terminal", deadline, reason="invalid_fields")
                        log(db, job, observed, url, str(exc), False, key, claim=claim, finished=finished)
                        results[key] = str(exc)
                        continue
                else:
                    save_financials(db, key, data, observed, url, ingested=finished)
                required = set(SUB_COLS) if subscriptions else CORE_FINANCIALS
                supplied = sorted(required.intersection(present_fields(data)))
                previous = live_subscription_fields(db, key, finished) if subscriptions else financial_fields(db, key, finished)
                missing = sorted(required.difference(supplied))
                rows_changed = db.total_changes - business_changes
                claim.finish(finished, "complete", deadline)
                claim.event.update(rows_changed=rows_changed, fields_received=supplied, fields_missing=missing,
                                   fields_carried=sorted(set(missing).intersection(previous)))
                if missing:
                    claim.event["result"] = "partial"
                log(db, job, observed, url, issue_id=key, claim=claim, finished=finished)
                if transport:
                    transport.remaining()
            results[key] = "ok"
        except ClaimLost:
            claim.conclude_lost(instant or calendar.now(), url, deadline)
            continue
        except (FetchError, ValueError) as exc:
            finished = instant or calendar.now()
            if isinstance(exc, TrialScopeError):
                message = str(exc)
            elif isinstance(exc, FetchError):
                message = diagnostic_code(str(exc))
            else:
                message = "invalid_detail_or_obsolete_receipt"
            if trial_scope and (message in TRIAL_SCOPE_LOST or message in TRIAL_ACCESS_STOP
                                or (transport and transport.robots_failed)):
                # Keep the stop reason even if a replacement owner now holds this claim.
                claim.event["stop_reason"] = message
            try:
                with write_transaction(db):
                    retryable = isinstance(exc, FetchError) and getattr(exc, "retryable", True)
                    claim.finish(finished, "retry" if retryable else "terminal", deadline, reason=message)
                    log(db, job, finished, url, message, False, key, claim=claim)
                results[key] = message
            except ClaimLost:
                claim.conclude_lost(instant or calendar.now(), url, deadline)
                continue
    return results
