"""Prospective predictions, attributable listing opens and cohort evaluation."""
from __future__ import annotations

import csv
import json
import math
from datetime import date, datetime
from statistics import mean, median

from . import calendar
from .calendar import IST
from .checkpoints import CHECKPOINTS, documented_times, instant as parse_instant, session_window
from .collection_evidence import add_record, applicable_decision, checkpoint_inputs, freeze_decision, records, schedule_at
from .ml import load_models, predict_one
from .ml.features import SUB_COLS
from .operations import issue_aliases, log, save_subscription, stamp, tracked_issue, tracked_issues
from .outcomes import benchmark, opening_gain, price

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


def record_outcome(db, row, instant, correct=False):
    item = tracked_issue(db, row["issue_id"])
    if not item:
        raise ValueError(f"Unknown or unresolved issue {row['issue_id']}")
    key = item["issue_id"]
    source = row.get("outcome_source", "").strip()
    listing = date.fromisoformat(row["listing_date"])
    if not source or listing > instant.astimezone(IST).date():
        raise ValueError("Require a sourced outcome on or after actual listing")
    if item.get("closing_date") and listing.isoformat() <= item["closing_date"]:
        raise ValueError("Listing must follow the subscription period")
    known, supplied = benchmark(item.get("exchanges")), benchmark(row.get("exchanges"))
    if known and supplied and known != supplied:
        raise ValueError("Exchange conflict requires review")
    venue = known or supplied
    if not venue:
        raise ValueError("Exchange eligibility unconfirmed")
    field = venue.lower() + "_open"
    if row.get(field) in ("", None):
        return f"Pending {venue} opening price"
    issue = price(row["final_issue_price"])
    opening = price(row[field])
    gain, pct = opening_gain(issue, opening)
    previous = db.execute("""SELECT listing_date,listing_open_exchange,final_issue_price,
        listing_open_price,evidence FROM listing_outcomes WHERE issue_id=? ORDER BY revision DESC LIMIT 1""",
        (key,)).fetchone()
    evidence = json.dumps(row, sort_keys=True)
    if previous:
        if previous[4] == evidence:
            return "Unchanged"
        if not correct:
            raise ValueError("Conflicting outcome. Review before using --correct")
    with db:
        db.execute("""INSERT INTO listing_outcomes
            (issue_id,verified_at,listing_date,source,evidence,listing_open_exchange,final_issue_price,
             listing_open_price,listing_open_gain_rupees,listing_open_gain_pct)
            VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (key, stamp(instant), listing.isoformat(), source, evidence, venue, issue, opening, gain, pct))
        db.execute("""INSERT OR IGNORE INTO calendar_observations
            SELECT id,observed_at,'Stored calendar',data FROM ipos WHERE id=?
            AND NOT EXISTS (SELECT 1 FROM calendar_observations WHERE issue_id=?)""", (key, key))
        item.update(source_status="listed", listing_date=listing.isoformat())
        db.execute("UPDATE ipos SET data=? WHERE id=?", (json.dumps(item), key))
    return {"exchange": venue, "listing_open_gain_rupees": gain, "listing_open_gain_pct": pct}


def import_outcomes(db, path, correct=False, instant=None):
    results = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len({r.get("issue_id") for r in rows}) != len(rows):
        raise ValueError("Duplicate issue_id in outcomes file")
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


def confirm_subscription(db, row, instant):
    """A sourced bid-day close is required. Never infer a final reading from the clock."""
    checkpoint = row["checkpoint"]
    source = row.get("source", "").strip()
    item = tracked_issue(db, row["issue_id"])
    if not item or not source or checkpoint not in CHECKPOINTS[1:]:
        raise ValueError("Require a known issue, checkpoint and confirmation source")
    schedule = schedule_at(db, item["issue_id"], instant)
    if not schedule or not in_window(item, checkpoint, instant, schedule):
        raise ValueError("Outside checkpoint window or missing session evidence")
    _, close = session_window(dict(schedule, checkpoint=checkpoint), instant, item["listing_date"])
    values = {k: float(row[k]) for k in SUB_COLS if row.get(k) not in ("", None)}
    if not values or any(not math.isfinite(value) or value < 0 for value in values.values()):
        raise ValueError("Missing or invalid subscription figures")
    evidence = {key: row.get(key) for key in ("published_at", "revision")}
    evidence.update(issue_id=item["issue_id"], source=source, observed_at=stamp(instant),
                    basis="confirmed_subscription", checkpoint=checkpoint, session_close=stamp(close))
    times = documented_times(evidence)
    if not times or times[0] < close:
        raise ValueError("Require the confirmed source publication time and revision after session close")
    prior = [entry for entry in records(db, row["issue_id"], "observation")
             if entry.get("checkpoint") == checkpoint and parse_instant(entry.get("session_close")) == close]
    existing = ((json.dumps({r["feature"]: r["value"] for r in prior}), prior[-1]["source"])
                if prior else None)
    if existing and (json.loads(existing[0]) != values or existing[1] != source):
        with db:
            add_record(db, "confirmation_review", dict(evidence, values=values), instant)
        raise ValueError("Conflicting checkpoint evidence requires review")
    with db:
        count = save_subscription(db, item, values, instant, source, checkpoint)
        for field, value in values.items():
            added = add_record(db, "observation", dict(evidence, feature=field, value=value), instant)
            count = max(count, added)
    return count


def in_window(item, checkpoint, instant, schedule=None):
    if (not schedule or not item.get("listing_date")
            or item.get("source_status") in ("listed", "withdrawn", "postponed", "suspended")):
        return False
    return session_window(dict(schedule, checkpoint=checkpoint), instant, item["listing_date"])[0]


def record_predictions(db, checkpoint, instant=None):
    models = load_models()
    results = {}
    for item in tracked_issues(db):
        at = instant or calendar.now()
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
        elif db.execute("SELECT 1 FROM listing_outcomes WHERE issue_id=?", (key,)).fetchone():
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
            elif db.execute("SELECT 1 FROM predictions WHERE forecast_id=?",
                            (f"{key}/{checkpoint}/{models['artifact_id']}",)).fetchone():
                results[key] = "Already recorded"
            elif not available or not cutoff or not available <= cutoff <= at:
                results[key] = "Model availability at cutoff unproven"
            elif any(json.loads(payload).get("decision_digest") != decision["decision_digest"]
                     for payload, in db.execute("""SELECT payload FROM predictions WHERE issue_id=?
                       AND checkpoint=? AND origin='scheduled'""", (key, checkpoint))):
                results[key] = "Earlier forecast requires schedule review"
            else:
                results[key] = _forecast(db, item, checkpoint, at, models, decision)
        with db:
            log(db, "forecast", at, checkpoint, results[key], results[key] in ("Recorded", "Already recorded"), key)
    return results


def _forecast(db, item, checkpoint, at, models, decision):
    features = decision["features"]
    key = item["issue_id"]
    values = {field: evidence["value"] for field, evidence in features.items()}
    sources = features
    estimate = predict_one(models, values)
    if not estimate:
        return "Missing inputs or tier unavailable"
    artifact = models["artifact_id"]
    payload = dict(estimate, inputs=values, provenance=sources, name=item["name"],
                   feature_contract=models["feature_contract"], listing_date=item["listing_date"],
                   price_assumption="upper band", decision_id=decision["decision_id"],
                   decision_digest=decision["decision_digest"])
    with db:
        inserted = db.execute("""INSERT OR IGNORE INTO predictions VALUES(?,?,?,?,?,?,?,?,?)""",
            (f"{key}/{checkpoint}/{artifact}", key, "scheduled", stamp(at), checkpoint,
             models["feature_contract"], artifact, estimate["tier"], json.dumps(payload))).rowcount
    return "Recorded" if inserted else "Already recorded"


def evaluate(db, checkpoint="final_subscription", artifact=None, tier=None, start=None, end=None):
    """Read current outcomes, retaining one immutable forecast per model/checkpoint/IPO."""
    records = []
    counts = {}
    query = """
        SELECT p.issue_id,p.forecasted_at,p.artifact_id,p.tier,p.payload,o.listing_date,
               o.listing_open_gain_pct,p.model_version
        FROM predictions p LEFT JOIN listing_outcomes o ON o.revision=(
          SELECT MAX(revision) FROM listing_outcomes WHERE issue_id=p.issue_id)
        WHERE p.origin='scheduled' AND p.checkpoint=? ORDER BY p.forecasted_at DESC
    """
    for key, timestamp, digest, size, payload, listing, actual, version in db.execute(query, (checkpoint,)):
        if (artifact and digest != artifact) or (tier and tier != size):
            continue
        data = json.loads(payload)
        day = listing or data["listing_date"]
        if (start and day < start) or (end and day > end):
            continue
        forecast_day = datetime.fromisoformat(timestamp).astimezone(IST).date().isoformat()
        if forecast_day >= day:
            continue
        if data.get("decision_digest"):
            at = calendar.now()
            schedule = schedule_at(db, key, at)
            applicable = applicable_decision(db, key, checkpoint, schedule, day, at)
            if not applicable or applicable["decision_digest"] != data["decision_digest"]:
                continue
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
    opportunities = {}
    for digest, size, day in db.execute("""SELECT artifact_id,tier,listing_date
        FROM forecast_opportunities WHERE checkpoint=?""", (checkpoint,)):
        if (artifact and artifact != digest) or (tier and tier != size):
            continue
        if (start and day < start) or (end and day > end):
            continue
        group = (digest, size)
        opportunities[group] = opportunities.get(group, 0) + 1
        counts.setdefault(group, [])
    summaries = []
    for (digest, size), cohort in counts.items():
        scored = [r for r in cohort if r["status"] == "verified"]
        errors = [r["absolute_error"] for r in scored]
        metrics = dict(artifact=digest, tier=size, checkpoint=checkpoint, forecasts=len(cohort), n=len(scored))
        eligible = opportunities.get((digest, size), len(cohort))
        metrics.update(eligible=eligible, forecast_coverage=len(cohort) / eligible if eligible else None)
        if scored:
            metrics.update(mae=mean(errors), median_absolute_error=median(errors),
                           bias=mean(r["error"] for r in scored),
                           direction_accuracy=mean(r["direction"] for r in scored),
                           interval_coverage=mean(r["covered"] for r in scored))
        summaries.append(metrics)
    return {"summary": summaries, "records": records}
