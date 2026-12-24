"""Build a read-only, point-in-time candidate dataset for Phase 2B."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import sqlite3

from . import config
from .calendar import IST
from .history_audit import FEATURES, history_frame, listing_day, table_columns
from .history_view import build_view
from .ml.features import SUB_COLS
from .tracking import CHECKPOINTS

CORE = {"issue_size_cr", "price_band_high"}
SUBSCRIPTIONS = set(SUB_COLS)
BASES = {**dict.fromkeys(SUB_COLS, "confirmed_subscription"),
         "issue_size_cr": "offer_terms", "price_band_high": "published_upper_band",
         "ofs_share": "offer_terms"}


def instant(value):
    try:
        stamp = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return stamp.astimezone(timezone.utc) if stamp.utcoffset() is not None else None


def feature_value(field, value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    valid = number > 0 if field in CORE else 0 <= number <= 1 if field == "ofs_share" else number >= 0
    return number if math.isfinite(number) and valid else None


def documented_times(record):
    """An evidence reference identifies the document or captured source revision."""
    if not all(isinstance(record.get(key), str) and record[key].strip() for key in ("source", "revision")):
        return None
    published, observed = (instant(record.get(key)) for key in ("published_at", "observed_at"))
    return (published, observed) if published and observed and published <= observed else None


def session_window(record, cutoff, actual_day):
    """Use an evidenced issue session list, including holidays and revisions."""
    times = documented_times(record)
    bid_open = instant(record.get("bid_open"))
    raw_closes = record.get("session_closes")
    closes = [instant(value) for value in raw_closes] if isinstance(raw_closes, list) else []
    if (not times or times[1] > cutoff or not bid_open or not closes or None in closes
            or not bid_open < closes[0] or closes != sorted(set(closes))
            or bid_open.astimezone(IST).date() != closes[0].astimezone(IST).date()
            or len({close.astimezone(IST).date() for close in closes}) != len(closes)):
        return False, None
    if closes[-1].astimezone(IST).date().isoformat() >= actual_day:
        return False, None
    if cutoff.astimezone(IST).date().isoformat() >= actual_day:
        return False, None
    checkpoint = record["checkpoint"]
    if checkpoint == "pre_open":
        return cutoff < bid_open, None
    if checkpoint == "final_subscription":
        return cutoff >= closes[-1], closes[-1]
    index = {"day_1_close": 0, "day_2_close": 1}[checkpoint]
    if index >= len(closes) - 1:
        return False, None
    close = closes[index]
    return cutoff >= close and cutoff.astimezone(IST).date() == close.astimezone(IST).date(), close


def select_features(records, checkpoint, cutoff, close):
    candidates = defaultdict(list)
    exclusions = Counter()
    for field, items in records.items():
        for record in items:
            times = documented_times(record)
            value = feature_value(field, record.get("value"))
            if not times or value is None or record.get("basis") != BASES[field]:
                exclusions["invalid_or_unsupported_feature_evidence"] += 1
                continue
            published, observed = times
            if observed > cutoff:
                exclusions["feature_arrived_after_cutoff"] += 1
                continue
            if field in SUBSCRIPTIONS and (
                not close or record.get("checkpoint") != checkpoint
                or instant(record.get("session_close")) != close or published < close
            ):
                exclusions["subscription_checkpoint_mismatch"] += 1
                continue
            candidates[field].append((published, observed, value, record))
    features = {}
    for field, choices in candidates.items():
        latest = max(choice[0] for choice in choices)
        current = [choice for choice in choices if choice[0] == latest]
        if len({choice[2] for choice in current}) > 1:
            exclusions["conflicting_feature_revision"] += 1
            continue
        published, observed, value, record = min(current, key=lambda c: (c[1], c[3]["source"], c[3]["revision"]))
        features[field] = dict(value=value, published_at=published.isoformat(),
                               observed_at=observed.isoformat(), source=record["source"],
                               revision=record["revision"], basis=record["basis"])
    return features, exclusions


def tier_for(size):
    return "unknown" if size is None else "large" if size >= config.LARGE_CUTOFF_CR else "small"


def historical_candidates(labels, evidence):
    label_by_id = {row["issue_id"]: row for row in labels}
    observations = defaultdict(lambda: defaultdict(list))
    reasons = Counter()
    for record in evidence.get("observations", []):
        field = record.get("feature")
        if field not in BASES or record.get("issue_id") not in label_by_id:
            reasons["unmapped_observation"] += 1
            continue
        observations[record["issue_id"]][field].append(record)
    decisions = defaultdict(list)
    for record in evidence.get("decisions", []):
        key = (record.get("issue_id"), record.get("checkpoint"))
        if key[0] not in label_by_id or key[1] not in CHECKPOINTS:
            reasons["unmapped_decision"] += 1
            continue
        decisions[key].append(record)
    rows, exclusions, coverage = [], [], defaultdict(Counter)
    for issue_id, label in sorted(label_by_id.items()):
        for checkpoint in CHECKPOINTS:
            group = decisions[(issue_id, checkpoint)]
            decision = group[0] if len(group) == 1 else None
            cutoff = instant(decision.get("cutoff_at")) if decision else None
            valid, close = session_window(decision, cutoff, label["listing_date"]) if cutoff else (False, None)
            features = {}
            if valid:
                features, rejected = select_features(observations[issue_id], checkpoint, cutoff, close)
                reasons.update(rejected)
            size = features.get("issue_size_cr", {}).get("value")
            tier = tier_for(size)
            bucket = coverage[(checkpoint, label["listing_date"], tier)]
            bucket["label_rows"] += 1
            for field in FEATURES:
                bucket["available_" + field] += int(field in features)
            required = CORE <= features.keys() and (
                checkpoint == "pre_open" or bool(SUBSCRIPTIONS & features.keys())
            )
            if not valid or not required:
                reason = ("duplicate_decision" if len(group) > 1 else "missing_or_invalid_cutoff_evidence"
                          if not valid else "missing_required_features")
                exclusions.append(dict(issue_id=issue_id, checkpoint=checkpoint, reason=reason))
                continue
            bucket["ready_rows"] += 1
            rows.append(dict(issue_id=issue_id, listing_date=label["listing_date"], checkpoint=checkpoint,
                             tier=tier, cutoff_at=cutoff.isoformat(), features=features,
                             schedule={field: decision[field] for field in (
                                 "source", "revision", "published_at", "observed_at",
                                 "bid_open", "session_closes",
                             )},
                             outcome_revision=label["outcome_revision"],
                             outcome_source=label["outcome_source"],
                             outcome_verified_at=label["outcome_verified_at"],
                             listing_open_gain_pct=label["listing_open_gain_pct"]))
    return rows, exclusions, [dict(checkpoint=key[0], listing_date=key[1], tier=key[2], **counts)
                              for key, counts in sorted(coverage.items())], dict(reasons)


def retrospective_inventory(db):
    groups = defaultdict(Counter)
    for row in history_frame(db).to_dict("records"):
        day = listing_day(row["listing_date"]) or "unknown"
        tier = tier_for(feature_value("issue_size_cr", row["issue_size_cr"]))
        bucket = groups[(day[:4], tier)]
        bucket["rows"] += 1
        for field in FEATURES:
            bucket["reported_" + field] += int(feature_value(field, row[field]) is not None)
    return [dict(year=key[0], reported_tier=key[1], **counts) for key, counts in sorted(groups.items())]


def prospective_inventory(db, labels):
    actual_days = {row["issue_id"]: row["listing_date"] for row in labels}
    fields = {"issue_id", "origin", "checkpoint", "forecasted_at", "payload"}
    counts = {checkpoint: Counter() for checkpoint in CHECKPOINTS}
    if fields <= table_columns(db, "predictions"):
        for issue_id, checkpoint, raw_stamp, payload in db.execute(
            "SELECT issue_id, checkpoint, forecasted_at, payload FROM predictions WHERE origin='scheduled'"
        ):
            if checkpoint not in counts:
                continue
            at = instant(raw_stamp)
            reported_day = listing_day(json.loads(payload).get("listing_date"))
            actual_day = actual_days.get(issue_id)
            day = actual_day or reported_day
            if not at or not day or at.astimezone(IST).date().isoformat() >= day:
                counts[checkpoint]["excluded_invalid_or_late"] += 1
            else:
                counts[checkpoint]["prelisting_with_verified_label" if actual_day else "pending_label"] += 1
    return {key: dict(count) for key, count in counts.items()}


def build_dataset(db, evidence, evidence_digest):
    if not isinstance(evidence, dict) or evidence.get("schema_version") != 1:
        raise ValueError("Expected evidence schema version 1")
    for key in ("decisions", "observations"):
        records = evidence.get(key, [])
        if not isinstance(records, list) or any(not isinstance(record, dict) for record in records):
            raise ValueError(f"Evidence {key} must be an array of objects")
    view = build_view(db)
    labels = view["rows"]
    rows, exclusions, coverage, rejections = historical_candidates(labels, evidence)
    label_bytes = json.dumps(view, sort_keys=True, allow_nan=False).encode()
    return dict(schema_version=1, verified_label_sha256=hashlib.sha256(label_bytes).hexdigest(),
                feature_evidence_sha256=evidence_digest, large_cutoff_cr=config.LARGE_CUTOFF_CR,
                verified_label_count=len(labels), label_exclusions=view["exclusions"],
                timestamp_verified_historical=dict(rows=rows, exclusions=exclusions, coverage=coverage,
                                                   evidence_rejections=rejections),
                retrospective_reported_values=retrospective_inventory(db),
                prospective_scheduled_counts=prospective_inventory(db, labels))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=config.DB_PATH)
    parser.add_argument("--evidence", type=Path, help="Reviewed schedule decisions and feature evidence JSON")
    parser.add_argument("--output", type=Path, required=True, help="New output path. Existing files are preserved.")
    args = parser.parse_args(argv)
    try:
        raw = args.evidence.read_bytes() if args.evidence else b'{"schema_version":1}'
        evidence = json.loads(raw)
        with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            dataset = build_dataset(db, evidence, hashlib.sha256(raw).hexdigest())
        payload = json.dumps(dataset, indent=2, sort_keys=True, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8") as output:
            output.write(payload)
        print(json.dumps(dict(verified_labels=dataset["verified_label_count"],
                              candidate_rows=len(dataset["timestamp_verified_historical"]["rows"]),
                              sha256=hashlib.sha256(payload.encode()).hexdigest()), sort_keys=True))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Feature audit failed: {exc}\n")


if __name__ == "__main__":
    main()
