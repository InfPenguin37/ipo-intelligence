"""Export verified listing-open labels for Phase 2A research."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

import pandas as pd

from . import calendar, config
from .checkpoints import instant
from .history_audit import FEATURES, history_frame, issuer_key, listing_day, table_columns
from .operations import canonical_issue, review_job, settlement_at, tracked_issues
from .outcomes import EVIDENCE, benchmark, price, verified_history


def operational_rows(db, as_of=None, exclusions=None):
    required = {"revision", "issue_id", "verified_at", "listing_date", "source", "evidence",
                "listing_open_exchange", "final_issue_price", "listing_open_price"}
    if not required <= table_columns(db, "listing_outcomes") or not {"id", "data"} <= table_columns(db, "ipos"):
        return []
    if table_columns(db, "outcome_supersessions"):
        at = as_of or calendar.now()
        keys = {canonical_issue(db, key, at) for key, verified in db.execute(
            "SELECT issue_id,verified_at FROM listing_outcomes WHERE issue_id IS NOT NULL"
        ) if (when := instant(verified)) and when <= at}
        rows = []
        dated = None
        if as_of is not None and table_columns(db, "calendar_baselines"):
            dated = {item["issue_id"]: item for item in tracked_issues(db, at)}
        for key in sorted(keys):
            if dated is not None and (key not in dated or review_job(dated[key])):
                if exclusions is not None:
                    exclusions.append({"issue_id": key, "reason": "unresolved_calendar_at_cutoff"})
                continue
            selected, status = settlement_at(db, key, at)
            if not selected:
                if exclusions is not None:
                    exclusions.append({"issue_id": key, "reason": status})
                continue
            outcome = db.execute("""
                SELECT ?,o.revision,i.data,o.listing_date,o.source,o.verified_at,o.evidence,
                       o.listing_open_exchange,o.final_issue_price,o.listing_open_price,o.issue_id
                FROM listing_outcomes o LEFT JOIN ipos i ON i.id=?
                WHERE o.revision=?
                """, (key, key, selected[2])).fetchone()
            if dated is not None:
                outcome = (*outcome[:2], json.dumps(dated[key]), *outcome[3:])
            rows.append(outcome)
        return rows
    historical = db.execute("""
        SELECT o.issue_id, o.revision, i.data, o.listing_date, o.source, o.verified_at,
               o.evidence, o.listing_open_exchange, o.final_issue_price, o.listing_open_price, o.issue_id
        FROM listing_outcomes o LEFT JOIN ipos i ON o.issue_id = i.id
        ORDER BY o.revision
    """)
    latest = {}
    for row in historical:
        if as_of is None or ((when := instant(row[5])) and when <= as_of):
            latest[row[0]] = row
    return list(latest.values())


def build_view(db, as_of=None):
    """Keep outcome revisions distinct from unresolved feature provenance."""
    history = history_frame(db)
    groups = defaultdict(list)
    exclusions = []
    for row in verified_history(history).to_dict("records"):
        if as_of is not None and (not (verified := instant(row.get("outcome_verified_at"))) or verified > as_of):
            continue
        day = listing_day(row["listing_date"])
        name = issuer_key(row["name"])
        local_id = f"history:{row['name']}"
        if not day or not name:
            exclusions.append({"issue_id": local_id, "reason": "missing_history_identity"})
            continue
        groups[(name, day)].append(dict(row, listing_date=day, issue_id=local_id, outcome_revision=None))

    for issue_id, revision, raw, raw_date, source, verified_at, evidence, venue, issue, opening, original in operational_rows(db, as_of, exclusions):
        item = json.loads(raw or "{}")
        recorded = json.loads(evidence or "{}")
        exchanges = recorded.get("exchanges") or item.get("exchanges")
        day = listing_day(raw_date)
        name = issuer_key(item.get("name"))
        if not name or not day or (benchmark(item.get("exchanges")) and
                                   benchmark(item.get("exchanges")) != benchmark(exchanges)):
            exclusions.append({"issue_id": issue_id, "reason": "unresolved_operational_identity_or_venue"})
            continue
        # Current calendar rows have no point-in-time feature guarantee.
        row = dict(name=item["name"], listing_date=day, outcome_source=source, outcome_verified_at=verified_at,
                   exchanges=exchanges, listing_open_exchange=venue, final_issue_price=issue,
                   listing_open_price=opening)
        checked = verified_history(pd.DataFrame([row]))
        if checked.empty:
            exclusions.append({"issue_id": issue_id, "reason": "invalid_latest_outcome"})
            continue
        groups[(name, day)].append(dict(checked.iloc[0], issue_id=issue_id, outcome_revision=revision, outcome_issue_id=original))

    output = []
    for key in sorted(groups):
        group = groups[key]
        history_rows = [row for row in group if row["outcome_revision"] is None]
        tracked = [row for row in group if row["outcome_revision"] is not None]
        if len(tracked) > 1 and table_columns(db, "outcome_supersessions"):
            exclusions.extend({"issue_id": row["issue_id"], "reason": "ambiguous_or_disputed_overlap"}
                              for row in history_rows)
            independent = [[row] for row in tracked]
        else:
            independent = [group]
        for group in independent:
            history_rows = [row for row in group if row["outcome_revision"] is None]
            tracked = [row for row in group if row["outcome_revision"] is not None]
            labels = {(row["listing_open_exchange"].upper(), price(row["final_issue_price"]),
                       price(row["listing_open_price"])) for row in group}
            if len(history_rows) > 1 or len(tracked) > 1 or len(labels) != 1:
                exclusions.extend({"issue_id": row["issue_id"], "reason": "ambiguous_or_disputed_overlap"}
                                  for row in group)
                continue
            winner = (tracked or history_rows)[0]
            fields = ("issue_id", "name", "listing_date", "outcome_revision", "listing_open_gain_pct", *EVIDENCE)
            result = {field: winner[field] for field in fields}
            result["outcome_issue_id"] = winner.get("outcome_issue_id", winner["issue_id"])
            result["matched_issue_ids"] = sorted(row["issue_id"] for row in group)
            result["legacy_features"] = {
                feature: None if pd.isna(history_rows[0].get(feature)) else history_rows[0][feature]
                for feature in FEATURES
            } if history_rows else {}
            result["feature_availability_status"] = "unverified"
            output.append(result)

    return {
        "schema_version": 1,
        "purpose": "verified_labels_for_research",
        "rows": output,
        "exclusions": sorted(exclusions, key=lambda record: (record["issue_id"], record["reason"])),
        "counts_by_year": dict(Counter(row["listing_date"][:4] for row in output)),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=config.DB_PATH)
    parser.add_argument("--output", type=Path, required=True, help="New JSON path for the verified label view")
    args = parser.parse_args(argv)
    try:
        with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            view = build_view(db)
        payload = json.dumps(view, indent=2, sort_keys=True, allow_nan=False) + "\n"
        with args.output.open("x", encoding="utf-8") as output:
            output.write(payload)
        print(json.dumps({"rows": len(view["rows"]), "exclusions": len(view["exclusions"]),
                          "sha256": hashlib.sha256(payload.encode()).hexdigest()}, sort_keys=True))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"History export failed: {exc}\n")


if __name__ == "__main__":
    main()
