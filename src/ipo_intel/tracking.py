"""Prospective predictions, attributable listing opens and cohort evaluation."""
from __future__ import annotations

import csv
import hashlib
from collections import Counter
import json
from datetime import date, datetime
from statistics import mean, median

from . import calendar
from .calendar import IST
from .checkpoints import CHECKPOINTS, checkpoint_event, instant as parse_instant, session_window
from .collection_evidence import (artifact_inventory, supports_decision, accept_confirmation, checkpoint_inputs, decode_payload,
                                  evidence_batch, forecast_exclusion, freeze_decision)
from .ml import load_models, predict_one
from .ml.features import SUB_COLS
from .operations import present_fields, canonical_issue, issue_aliases, log, preserve_calendar_baseline, review_job, settlement_at, settlement_candidates, stamp, supplied_number, tracked_issue, tracked_issues
from .outcomes import benchmark, price

def migrate_ledger(db, path, origin="legacy"):
    """Preserve original CSV evidence. Imports cannot become official forecasts."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return archive(db, csv.DictReader(stream), origin)


def archive(db, records, origin="manual"):
    if origin not in ("manual", "legacy", "experimental"):
        raise ValueError("Invalid import origin")
    count = 0
    with db:
        for row in records:
            key = str(row.get("forecast_id") or "").strip()
            if not key or not row.get("ipo_name"):
                raise ValueError("Missing forecast ID or IPO name")
            count += db.execute("""INSERT OR IGNORE INTO predictions
                (forecast_id,origin,forecasted_at,tier,payload) VALUES(?,?,?,?,?)""",
                (key, origin, row.get("forecasted_at_utc"), row.get("ml_tier"), json.dumps(row))).rowcount
    return count


def _outcome_fields(db, key, cutoff, prior):
    """Combine independently dated exchange fields, including pre-upgrade settlements."""
    rows = []
    for entry in prior:
        raw = decode_payload(entry[6])
        if "field_receipts" in raw:
            # Retain fields inherited from a pre-upgrade settlement across later updates.
            for field, fact in raw["field_receipts"].items():
                if field in ("final_issue_price", "nse_open", "bse_open", "exchanges"):
                    rows.append((parse_instant(fact["observed_at"]), 0, entry[2], fact["source"],
                                 entry[1], None, {field: fact["value"]}))
            continue
        if entry[3] not in ("NSE", "BSE"):
            continue
        when = parse_instant(raw.get("observed_at")) or parse_instant(entry[0])
        rows.append((when, 0, entry[2], entry[7], entry[1], raw.get("exchanges"),
                     {"final_issue_price": entry[4], entry[3].lower() + "_open": entry[5]}))
    for alias in issue_aliases(db, key, cutoff):
        for seq, known, payload in db.execute("""SELECT id,ingested_at,payload FROM collection_evidence
                WHERE issue_id=? AND kind='outcome_receipt'""", (alias,)):
            if parse_instant(known) <= cutoff:
                receipt = json.loads(payload)
                rows.append((parse_instant(receipt["observed_at"]), 1, seq, receipt["source"],
                             receipt["listing_date"], receipt["exchanges"], receipt["prices"]))
    facts = {}
    for when, _, _, source, day, exchanges, prices in sorted(rows, key=lambda row: row[:3]):
        if when > cutoff:
            continue
        if facts and facts["listing_date"]["value"] != day:
            facts.clear()
        for field, value in present_fields(dict(prices, listing_date=day, exchanges=exchanges)).items():
            facts[field] = dict(value=value, observed_at=stamp(when), source=source)
    return facts


def record_outcome(db, row, instant, correct=False):
    item = tracked_issue(db, row["issue_id"], instant)
    if not item:
        raise ValueError(f"Unknown or unresolved issue {row['issue_id']}")
    if review_job(item):
        raise ValueError("IPO identity or calendar conflict requires review before settlement")
    key = item["issue_id"]
    source = row.get("outcome_source", "").strip()
    listing = date.fromisoformat(row["listing_date"])
    if not source or listing > instant.astimezone(IST).date():
        raise ValueError("Require a sourced outcome on or after actual listing")
    observed = parse_instant(row["observed_at"]) if row.get("observed_at") else instant
    if observed is None or observed > instant:
        raise ValueError("Outcome observation requires an offset-aware time at or before import")
    supplied = present_fields(row)
    prices = {}
    for name in ("final_issue_price", "nse_open", "bse_open"):
        if name in supplied:
            prices[name] = supplied_number(supplied[name])
            if prices[name] is None:
                raise ValueError(f"Unreadable {name}")
    receipt = dict(listing_date=listing.isoformat(), source=source, observed_at=stamp(observed),
                   exchanges=supplied.get("exchanges"), prices=prices)
    with db:
        saved = db.execute("""INSERT OR IGNORE INTO collection_evidence
            (issue_id,kind,ingested_at,payload) VALUES (?,'outcome_receipt',?,?)""",
            (key, stamp(instant), json.dumps(receipt, sort_keys=True)))
        if not saved.rowcount:
            return "Unchanged"
        prior = settlement_candidates(db, key, instant)
        latest = max(prior, key=lambda entry: (parse_instant(entry[0]), entry[2]), default=None)
        facts = _outcome_fields(db, key, instant, prior)
        venue = benchmark(facts.get("exchanges", {}).get("value")) or benchmark(item.get("exchanges"))
        if not venue:
            return "Exchange eligibility unconfirmed"
        field = venue.lower() + "_open"
        if field not in facts:
            return f"Pending {venue} opening price"
        if "final_issue_price" not in facts:
            return "Pending final issue price"
        listing = date.fromisoformat(facts["listing_date"]["value"])
        issue = facts["final_issue_price"]["value"]
        opening = facts[field]["value"]
        gain = opening - issue
        pct = gain / issue * 100 if issue else None
        evidence = json.dumps({**{name: fact["value"] for name, fact in facts.items()},
                               "field_receipts": facts}, sort_keys=True)
        if latest and latest[6] == evidence:
            return "Unchanged"
        source = facts[field]["source"]
        inserted = db.execute("""INSERT INTO listing_outcomes
            (issue_id,verified_at,listing_date,source,evidence,listing_open_exchange,final_issue_price,
             listing_open_price,listing_open_gain_rupees,listing_open_gain_pct)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (key, stamp(instant), listing.isoformat(), source, evidence, venue, issue, opening, gain, pct))
        db.executemany("INSERT INTO outcome_supersessions VALUES (?,?)",
                       ((inserted.lastrowid, earlier[2]) for earlier in prior))
        preserve_calendar_baseline(db, key)
        db.execute("""INSERT OR IGNORE INTO calendar_observations
            SELECT id,observed_at,'Stored calendar',data FROM ipos WHERE id=?
            AND NOT EXISTS (SELECT 1 FROM calendar_observations WHERE issue_id=?)""", (key, key))
        item = {field: value for field, value in item.items()
                if field not in {"issue_id", "observed_at", "visible", "identity_review_required", "calendar_authority"}}
        item.update(source_status="listed", listing_date=listing.isoformat())
        db.execute("UPDATE ipos SET data=? WHERE id=?", (json.dumps(item), key))
    return {"exchange": venue, "listing_open_gain_rupees": gain, "listing_open_gain_pct": pct}


def import_outcomes(db, path, correct=False, instant=None):
    results = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        key = row["issue_id"]
        at = instant or calendar.now()
        try:
            results[key] = record_outcome(db, row, at, correct)
        except (ValueError, KeyError) as exc:
            results[key] = f"Review required: {exc}"
        with db:
            log(db, "outcomes", at, str(path), str(results[key]), isinstance(results[key], dict)
                or results[key] == "Unchanged", key)
    return results


def confirm_subscriptions(db, rows, at, *, correct=False, reason=None, reconcile=None):
    with evidence_batch(db, at, reconcile=reconcile) as batch:
        for index, row in enumerate(rows, 1):
            position = dict(row=index, issue_id=row.get("issue_id") if isinstance(row, dict) else None)

            def apply(row=row):
                if not isinstance(row, dict):
                    raise ValueError("Invalid confirmation row")
                record = {key: row.get(key) for key in ("issue_id", "checkpoint", "published_at", "revision", "source")}
                if row.get("session_close"):
                    record["session_close"] = row["session_close"]
                record["observed_at"] = row.get("observed_at") or stamp(at)
                values = {key: row[key] for key in SUB_COLS if row.get(key) not in ("", None)}
                return accept_confirmation(db, record, values, at, correct=correct, reason=reason)

            batch.apply(position, apply)
    return [dict(row, accepted=row["status"] == "accepted") for row in batch.rows]


def confirm_subscription(db, row, instant, *, correct=False, reason=None):
    """Record one sourced confirmation using the same transaction as a CSV batch."""
    return int(confirm_subscriptions(db, [row], instant, correct=correct, reason=reason)[0]["accepted"])


def in_window(item, checkpoint, instant, schedule=None):
    if (not schedule or not item.get("listing_date")
            or item.get("source_status") in ("listed", "withdrawn", "postponed", "suspended")):
        return False
    return session_window(dict(schedule, checkpoint=checkpoint), instant, item["listing_date"])[0]


def decision_portions(opportunities, decision, checkpoint):
    if not decision:
        return []
    event = checkpoint_event(decision, checkpoint)
    return next((parts for job, when, _, _, basis, _, parts in opportunities
                 if job == checkpoint and basis == "verified" and when == event), [])


def record_predictions(db, checkpoint, instant=None):
    from .observation_jobs import issue_expectations

    models = load_models()
    results = {}
    at = instant or calendar.now()
    inventory = artifact_inventory(db, at)
    for item in tracked_issues(db, at):
        key = item["issue_id"]
        if item.get("source_status") in ("listed", "withdrawn", "postponed"):
            continue
        if item.get("listing_date") and item["listing_date"] < at.astimezone(IST).date().isoformat():
            continue
        decision, features, state = checkpoint_inputs(db, item, checkpoint, at)
        if state == "ready":
            with db:
                decision = freeze_decision(db, decision)
            features = decision.get("features", {})
            if not features:
                state = "Legacy checkpoint requires review"
        if not decision:
            results[key] = state
        elif not models:
            results[key] = "Compatible model unavailable"
        elif settlement_candidates(db, key, at):
            results[key] = "Already listed"
        else:
            size = price(features.get("issue_size_cr", {}).get("value"))
            if size:
                tier = "large" if size >= models["cutoff"] else "small"
                db.execute("INSERT OR IGNORE INTO forecast_opportunities VALUES (?,?,?,?,?)",
                           (key, checkpoint, models["artifact_id"], tier, item["listing_date"]))
            available = parse_instant(models.get("available_at"))
            cutoff = parse_instant(decision["cutoff_at"])
            if state != "ready":
                results[key] = state
            elif not available or not cutoff or not available <= cutoff <= at:
                results[key] = "Model availability at cutoff unproven"
            elif (entry := inventory.get((models["artifact_id"], tier))) and (
                    entry["contract"] != models["feature_contract"] or entry["available"] != available
                    or not supports_decision(entry, tier, decision, at)):
                results[key] = "Artifact inventory does not support this forecast"
            else:
                portions = decision_portions(issue_expectations(db, item, at), decision, checkpoint)
                prior = [row for alias in issue_aliases(db, key, at) for row in db.execute("""
                    SELECT artifact_id,forecasted_at,payload,tier,model_version FROM predictions
                    WHERE issue_id=? AND checkpoint=? AND origin='scheduled'""", (alias, checkpoint))]
                if any(forecast_exclusion(decode_payload(payload), decision, checkpoint, item["listing_date"],
                                          parse_instant(timestamp), at, artifact=digest, tier=size_tier,
                                          contract=version, inventory=inventory, portions=portions)
                       for digest, timestamp, payload, size_tier, version in prior):
                    results[key] = "Earlier forecast requires schedule review"
                elif any(row[0] == models["artifact_id"] for row in prior):
                    results[key] = "Already recorded"
                else:
                    results[key] = _forecast(db, item, checkpoint, at, models, decision, portions, inventory)
        with db:
            log(db, "forecast", at, checkpoint, results[key], results[key] in ("Recorded", "Already recorded"), key)
    return results


def _forecast(db, item, checkpoint, at, models, decision, portions, inventory):
    features = decision["features"]
    key = item["issue_id"]
    values = {field: evidence["value"] for field, evidence in features.items()}
    sources = features
    estimate = predict_one(models, values)
    if not estimate:
        return "Missing inputs or tier unavailable"
    artifact = models["artifact_id"]
    payload = dict(estimate, artifact_id=artifact, inputs=values, provenance=sources, name=item["name"],
                   feature_contract=models["feature_contract"], listing_date=item["listing_date"],
                   price_assumption="upper band", artifact_available_at=stamp(parse_instant(models["available_at"])),
                   decision_id=decision["decision_id"],
                   decision_digest=decision["decision_digest"])
    tier = "large" if values["issue_size_cr"] >= models["cutoff"] else "small"
    rejection = forecast_exclusion(payload, decision, checkpoint, item["listing_date"], at, at,
                                   artifact=artifact, tier=tier, contract=models["feature_contract"],
                                   inventory=inventory, portions=portions)
    if rejection:
        return rejection
    with db:
        inserted = db.execute("""INSERT OR IGNORE INTO predictions VALUES(?,?,?,?,?,?,?,?,?)""",
            (f"{key}/{checkpoint}/{artifact}", key, "scheduled", stamp(at), checkpoint,
             models["feature_contract"], artifact, estimate["tier"], json.dumps(payload))).rowcount
    return "Recorded" if inserted else "Already recorded"


def artifact_eligible_issues(inventory, decisions, artifact=None, tier=None):
    """Count proven opportunities independently of forecast attempts."""
    eligible = {}
    for (digest, size), entry in inventory.items():
        if not entry["valid"] or (artifact and artifact != digest) or (tier and tier != size):
            continue
        eligible[digest, size] = {(key, entry["contract"]) for key, decision in decisions.items()
                                  if supports_decision(entry, size, decision)}
    return eligible


def evaluation_inputs(db, checkpoint, artifact, tier, start, end, at):
    """Resolve only dated inputs used by the historical evaluation view."""
    from .observation_jobs import decision_for_opportunity, issue_expectations

    items = {item["issue_id"]: item for item in tracked_issues(db, at)}
    query = """SELECT issue_id,forecasted_at,artifact_id,tier,payload,model_version
               FROM predictions WHERE origin='scheduled' AND checkpoint=? ORDER BY forecasted_at DESC"""
    contexts = {}
    applicable = {}
    inventory = artifact_inventory(db, at)
    for key, item in items.items():
        outcome, _ = settlement_at(db, key, at)
        day = outcome[1] if outcome else item.get("listing_date")
        if not day or (start and day < start) or (end and day > end):
            continue
        opportunities = list(issue_expectations(db, item, at))
        for job, event, first, _, basis, revision, _ in opportunities:
            if job == checkpoint and first <= at and basis == "verified":
                applicable[key] = dict(issue_id=key, checkpoint=job, event_at=stamp(event),
                                       opportunity_revision_id=revision)
        decision = decision_for_opportunity(db, item, checkpoint, at, listing_date=day,
                                            opportunities=opportunities)
        actual = (outcome[5] - outcome[4]) / outcome[4] * 100 if outcome and outcome[4] else None
        contexts[key] = (actual, day, decision_portions(opportunities, decision, checkpoint), decision)
    forecasts = []
    for original, timestamp, digest, size, payload, version in db.execute(query, (checkpoint,)):
        if (artifact and digest != artifact) or (tier and tier != size):
            continue
        when = parse_instant(timestamp)
        if when and when > at:
            continue
        key = canonical_issue(db, original, at)
        data = decode_payload(payload)
        actual, day, portions, decision = contexts.get(key, (None, data.get("listing_date"), (), None))
        if day and (not start or day >= start) and (not end or day <= end):
            forecasts.append((key, timestamp, digest, size, data, version, when, actual, day, portions, decision))
    decisions = {key: contexts[key][3] for key in applicable if contexts[key][3]}
    return forecasts, applicable, decisions, inventory


def evaluate(db, checkpoint="final_subscription", artifact=None, tier=None, start=None, end=None, *, as_of=None):
    """Read current outcomes, retaining one immutable forecast per model/checkpoint/IPO."""
    at = as_of or calendar.now()
    inputs = evaluation_inputs(db, checkpoint, artifact, tier, start, end, at)
    return evaluate_inputs(inputs, checkpoint, artifact, tier, at)


def cached_evaluation(db, cache, checkpoint="final_subscription", artifact=None, tier=None,
                      start=None, end=None, *, as_of=None):
    """Cache one evaluation per session from a consistent database snapshot."""
    at = as_of or calendar.now()
    db.execute("BEGIN")
    try:
        inputs = evaluation_inputs(db, checkpoint, artifact, tier, start, end, at)
    finally:
        db.rollback()
    revision = hashlib.sha256(repr(inputs).encode()).hexdigest()
    identity = db.execute("PRAGMA database_list").fetchone()[2] or id(db)
    key = (identity, checkpoint, artifact, tier, start, end, as_of, revision)
    if cache.get("performance_revision") != key:
        cache["performance"] = evaluate_inputs(inputs, checkpoint, artifact, tier, at)
        cache["performance_revision"] = key
    return cache["performance"]


def evaluate_inputs(inputs, checkpoint, artifact, tier, at):
    forecasts, applicable, decisions, inventory = inputs
    eligible = artifact_eligible_issues(inventory, decisions, artifact, tier)
    records = []
    counts = {}
    exclusions = Counter()
    seen = set()
    for key, timestamp, digest, size, data, version, when, actual, day, portions, decision in forecasts:
        rejection = forecast_exclusion(data, decision, checkpoint, day, when, at,
                                       artifact=digest, tier=size, contract=version, inventory=inventory,
                                       portions=portions)
        if rejection:
            exclusions[rejection] += 1
            continue
        identity = (key, digest, size)
        if identity in seen:
            exclusions["duplicate_canonical_forecast"] += 1
            continue
        seen.add(identity)
        predicted = data["q50"]
        record = dict(issue_id=key, company=data["name"], predicted_at=timestamp,
                      model=version, artifact=digest, tier=size, predicted=predicted,
                      actual=actual, status="pending" if actual is None else "verified")
        if actual is not None:
            error = predicted - actual
            record.update(error=error, absolute_error=abs(error),
                          direction=(predicted > 0) - (predicted < 0) == (actual > 0) - (actual < 0),
                          covered=data["q10"] <= actual <= data["q90"])
        records.append(record)
        counts.setdefault((digest, size), []).append(record)
    summaries = []
    for (digest, size) in sorted(counts.keys() | eligible.keys()):
        cohort = counts.get((digest, size), [])
        scored = [r for r in cohort if r["status"] == "verified"]
        errors = [r["absolute_error"] for r in scored]
        metrics = dict(artifact=digest, tier=size, checkpoint=checkpoint, forecasts=len(cohort), n=len(scored))
        proven = eligible.get((digest, size), set())
        exact = (digest, size) in eligible and all((row["issue_id"], row["model"]) in proven for row in cohort)
        metrics["eligible_opportunities"] = [dict(applicable[key], decision_id=decisions[key]["decision_id"],
                                                    feature_contract=contract)
                                             for key, contract in sorted(proven)]
        metrics.update(eligible=len(proven) if exact else None, proven_eligible=len(proven),
                       forecast_coverage=len(cohort) / len(proven) if exact and proven else None,
                       settlement_coverage=len(scored) / len(cohort) if cohort else None)
        if scored:
            metrics.update(mae=mean(errors), median_absolute_error=median(errors),
                           bias=mean(r["error"] for r in scored),
                           direction_accuracy=mean(r["direction"] for r in scored),
                           interval_coverage=mean(r["covered"] for r in scored))
        summaries.append(metrics)
    forecasted = {row["issue_id"] for row in records}
    settled = {row["issue_id"] for row in records if row["status"] == "verified"}
    total = len(applicable)
    opportunities = dict(eligible=total, decisions=len(decisions), forecasts=len(forecasted), settled=len(settled),
                         decision_coverage=len(decisions) / total if total else None,
                         forecast_coverage=len(forecasted) / total if total else None,
                         settlement_coverage=len(settled) / len(forecasted) if forecasted else None)
    return dict(summary=summaries, records=records, exclusions=dict(exclusions), opportunities=opportunities)
