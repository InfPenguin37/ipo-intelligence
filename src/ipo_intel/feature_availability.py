"""Build a read-only, point-in-time candidate dataset for Phase 2B."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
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
from .checkpoints import CHECKPOINTS, available_times, checkpoint_event, decision_digest, documented_times, instant, session_window

CORE = {"issue_size_cr", "price_band_high"}
SUBSCRIPTIONS = set(SUB_COLS)
BASES = {**dict.fromkeys(SUB_COLS, "confirmed_subscription"),
         "issue_size_cr": "offer_terms", "price_band_high": "published_upper_band",
         "ofs_share": "offer_terms"}


def feature_value(field, value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    valid = number > 0 if field in CORE else 0 <= number <= 1 if field == "ofs_share" else number >= 0
    return number if math.isfinite(number) and valid else None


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
            ingested = instant(record.get("ingested_at")) if "ingested_at" in record else observed
            if not ingested or ingested < observed:
                exclusions["invalid_or_unsupported_feature_evidence"] += 1
                continue
            if not available_times(record, cutoff, allow_legacy=True):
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
        if field in SUBSCRIPTIONS:
            features[field].update(checkpoint=checkpoint, session_close=close.isoformat())
        if "ingested_at" in record:
            features[field]["ingested_at"] = record["ingested_at"]
    return features, exclusions


def tier_for(size):
    return "unknown" if size is None else "large" if size >= config.LARGE_CUTOFF_CR else "small"


def valid_frozen_decision(record, owner, checkpoint, cutoff, selected):
    """Verify both generations of v2 IDs against an independent feature selection."""
    event = checkpoint_event(record, checkpoint)
    if (type(record.get("decision_schema_version")) is not int or record["decision_schema_version"] != 2
            or record.get("issue_id") != owner or record.get("checkpoint") != checkpoint
            or not event or not available_times(record, cutoff) or not CORE <= selected.keys()
            or (checkpoint != "pre_open" and not SUBSCRIPTIONS.intersection(selected))
            or any(not available_times(value, cutoff) for value in selected.values())):
        return False
    expected = f"{owner}/{checkpoint}"
    if "opportunity_event_at" in record:
        if instant(record["opportunity_event_at"]) != event:
            return False
        expected += f"/{event.isoformat(timespec='microseconds')}"
    try:
        return (record.get("decision_id") == expected
                and record.get("decision_digest") == decision_digest(record)
                and json.dumps(record.get("features"), sort_keys=True, allow_nan=False)
                == json.dumps(selected, sort_keys=True, allow_nan=False))
    except (ValueError, TypeError):
        return False


def historical_candidates(labels, evidence, *, resolve=None):
    def canonical(key):
        return resolve(key) if resolve and isinstance(key, str) else key

    label_by_id = {row["issue_id"]: row for row in labels}
    observations = defaultdict(lambda: defaultdict(list))
    reasons = Counter()
    for record in evidence.get("observations", []):
        field = record.get("feature")
        if field not in BASES or canonical(record.get("issue_id")) not in label_by_id:
            reasons["unmapped_observation"] += 1
            continue
        observations[canonical(record["issue_id"])][field].append(record)
    decisions = defaultdict(list)
    envelope = evidence.get("schema_version", 1)
    for record in evidence.get("decisions", []):
        version = record.get("decision_schema_version")
        legacy = (envelope == 1 and "decision_schema_version" not in record
                  and not {"decision_digest", "decision_id", "features"} & record.keys())
        modern = (envelope == 2 and type(version) is int and version == 2
                  and isinstance(record.get("decision_id"), str) and bool(record["decision_id"])
                  and isinstance(record.get("features"), dict))
        if not (legacy or modern):
            reasons["invalid_decision_contract"] += 1
            continue
        key = (canonical(record.get("issue_id")), record.get("checkpoint"))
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
                inputs = observations[issue_id]
                if resolve:
                    # Later mappings identify the label but cannot supply new inputs at the cutoff.
                    owner = resolve(decision["issue_id"], cutoff)
                    inputs = {field: [r for r in rows if resolve(r["issue_id"], cutoff) == owner]
                              for field, rows in inputs.items()}
                features, rejected = select_features(inputs, checkpoint, cutoff, close)
                reasons.update(rejected)
                if decision.get("decision_schema_version") == 2:
                    valid = valid_frozen_decision(decision, decision["issue_id"], checkpoint, cutoff, features)
                    if not valid:
                        reasons["invalid_frozen_decision"] += 1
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
            verified_ingestion = bool(decision.get("ingested_at")) and all(
                item.get("ingested_at") for item in features.values())
            bucket["ready_rows" if verified_ingestion else "legacy_unverified_rows"] += 1
            rows.append(dict(issue_id=issue_id, decision_issue_id=decision["issue_id"],
                             outcome_issue_id=label.get("outcome_issue_id", issue_id),
                             listing_date=label["listing_date"], checkpoint=checkpoint,
                             tier=tier, cutoff_at=cutoff.isoformat(), features=features,
                             evidence_status=("frozen" if decision.get("decision_schema_version") == 2 else
                                              "legacy_reconstructed" if verified_ingestion else "legacy_unverified"),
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


def retrospective_inventory(db, *, as_of=None):
    groups = defaultdict(Counter)
    for row in history_frame(db).to_dict("records"):
        if as_of is not None:
            verified = instant(row.get("outcome_verified_at"))
            if not verified or verified > as_of:
                continue
        day = listing_day(row["listing_date"]) or "unknown"
        tier = tier_for(feature_value("issue_size_cr", row["issue_size_cr"]))
        bucket = groups[(day[:4], tier)]
        bucket["rows"] += 1
        for field in FEATURES:
            bucket["reported_" + field] += int(feature_value(field, row[field]) is not None)
    return [dict(year=key[0], reported_tier=key[1], **counts) for key, counts in sorted(groups.items())]


def prospective_inventory(db, labels, *, as_of=None):
    if table_columns(db, "artifact_availability_evidence"):
        from .tracking import evaluate

        result = {}
        for checkpoint in CHECKPOINTS:
            report = evaluate(db, checkpoint, as_of=as_of)
            counts = Counter(
                "prelisting_with_verified_label" if row["status"] == "verified" else "pending_label"
                for row in report["records"]
            )
            for reason, count in report["exclusions"].items():
                counts[f"excluded_{reason}"] += count
            result[checkpoint] = dict(counts)
        return result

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
            if as_of is not None and (not at or at > as_of):
                continue
            reported_day = listing_day(json.loads(payload).get("listing_date"))
            actual_day = actual_days.get(issue_id)
            day = actual_day or reported_day
            if not at or not day or at.astimezone(IST).date().isoformat() >= day:
                counts[checkpoint]["excluded_invalid_or_late"] += 1
            else:
                counts[checkpoint]["prelisting_with_verified_label" if actual_day else "pending_label"] += 1
    return {key: dict(count) for key, count in counts.items()}


def build_dataset(db, evidence, evidence_digest, *, as_of=None):
    if (not isinstance(evidence, dict) or type(evidence.get("schema_version")) is not int
            or evidence["schema_version"] not in (1, 2)):
        raise ValueError("Expected evidence schema version 1 or 2")
    for key in ("decisions", "observations"):
        records = evidence.get(key, [])
        if not isinstance(records, list) or any(not isinstance(record, dict) for record in records):
            raise ValueError(f"Evidence {key} must be an array of objects")
    if "as_of" in evidence:
        evidence_at = instant(evidence["as_of"])
        if evidence_at is None:
            raise ValueError("Evidence as_of must be an offset-aware instant")
        if as_of and evidence_at > as_of:
            raise ValueError("Evidence export is newer than the requested cutoff")
        as_of = as_of or evidence_at
    view = build_view(db, as_of=as_of)
    labels = view["rows"]
    resolver = None
    if table_columns(db, "reviewed_source_aliases"):
        from functools import lru_cache
        from .operations import canonical_issue

        @lru_cache(maxsize=None)
        def resolver(key, cutoff=as_of):
            return canonical_issue(db, key, cutoff)

    rows, exclusions, coverage, rejections = historical_candidates(labels, evidence, resolve=resolver)
    legacy = [row for row in rows if row["evidence_status"] == "legacy_unverified"]
    rows = [row for row in rows if row["evidence_status"] != "legacy_unverified"]
    label_bytes = json.dumps(view, sort_keys=True, allow_nan=False).encode()
    return dict(schema_version=1, verified_label_sha256=hashlib.sha256(label_bytes).hexdigest(),
                feature_evidence_sha256=evidence_digest, large_cutoff_cr=config.LARGE_CUTOFF_CR,
                verified_label_count=len(labels), label_exclusions=view["exclusions"],
                timestamp_verified_historical=dict(rows=rows, exclusions=exclusions, coverage=coverage,
                                                   evidence_rejections=rejections),
                legacy_unverified_candidates=legacy,
                retrospective_reported_values=retrospective_inventory(db, as_of=as_of),
                prospective_scheduled_counts=prospective_inventory(db, labels, as_of=as_of))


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
