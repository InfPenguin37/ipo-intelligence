"""Review historical listing-open candidates without writing to SQLite."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sqlite3

from . import config
from .history_audit import history_frame, issuer_key, listing_day
from .outcomes import opening_gain, price, verified_history

VENUES = {"NSE only": "NSE", "NSE + BSE": "NSE", "BSE only": "BSE"}
SOURCE_FIELDS = (
    "issue_id", "company_name", "board_type", "listing_date", "issue_price_inr",
    "venue", "price_exchange", "listing_open_inr", "nse_symbol", "bse_symbol",
)
REVIEW_FIELDS = (*SOURCE_FIELDS, "status", "reason", "matched_history_name",
                 "identity_evidence", "opening_gain_pct")
CROSSWALK_FIELDS = {"issue_id", "listing_date", "history_name", "identity_kind", "identity_value", "evidence"}


def reconcile(history, candidates, crosswalk=None):
    """Classify leads for source review. Accepted rows are eligible for review only."""
    by_key = defaultdict(list)
    for index, row in history.iterrows():
        by_key[(issuer_key(row["name"]), listing_day(row["listing_date"]))].append(index)
    verified = set(verified_history(history).index)
    mainboard = [row for row in candidates if row.get("board_type") == "Main Board"]
    ids = Counter(row.get("issue_id") for row in mainboard)
    candidate_keys = Counter((issuer_key(row.get("company_name")), listing_day(row.get("listing_date")))
                             for row in mainboard)
    review = []
    mapped = defaultdict(list)
    for entry in crosswalk or []:
        mapped[entry["issue_id"]].append(entry)
    history_names = defaultdict(list)
    for index, row in history.iterrows():
        history_names[(row["name"], listing_day(row["listing_date"]))].append(index)
    for candidate in mainboard:
        row = {field: candidate.get(field) for field in SOURCE_FIELDS}
        day = listing_day(row["listing_date"])
        key = (issuer_key(row["company_name"]), day)
        entries = mapped[row["issue_id"]]
        matches, evidence = by_key[key], None
        if entries:
            entry = entries[0]
            matches = history_names[(entry["history_name"], day)]
            kind = entry["identity_kind"]
            source_value = candidate.get(kind)
            identifier_agrees = ((kind == "isin" and not source_value)
                                 or entry["identity_value"].upper() == str(source_value).upper())
            if (len(entries) != 1 or len(matches) != 1 or listing_day(entry["listing_date"]) != day
                    or not identifier_agrees):
                row.update(status="conflicting", reason="crosswalk_mismatch")
                review.append(row)
                continue
            evidence = entry["evidence"]
        status, reason, matched, gain = classify(
            row, history, matches, verified, ids, candidate_keys, evidence
        )
        row.update(status=status, reason=reason, matched_history_name=matched,
                   identity_evidence=evidence, opening_gain_pct=gain)
        review.append(row)
    return review


def classify(row, history, matches, verified, ids, candidate_keys, identity_evidence):
    day = listing_day(row["listing_date"])
    name = issuer_key(row["company_name"])
    venue = VENUES.get(row["venue"])
    issue, opening = price(row["issue_price_inr"]), price(row["listing_open_inr"])
    if not all((row["issue_id"], day, name, venue, issue, opening)):
        return "incomplete", "missing_identity_or_prices", None, None
    if ids[row["issue_id"]] > 1:
        return "duplicate", "nonunique_source_id", None, None
    if candidate_keys[(name, day)] > 1:
        return "conflicting", "ambiguous_source_issuer_date", None, None
    if row["price_exchange"] != venue:
        return "conflicting", "wrong_opening_exchange", None, None
    gain = opening_gain(issue, opening)[1]
    if not matches:
        return "incomplete", "no_exact_issuer_date_match", None, gain
    if len(matches) != 1:
        return "conflicting", "ambiguous_issuer_date", None, gain
    index = matches[0]
    existing = history.loc[index]
    matched = existing["name"]
    if index in verified:
        agrees = (
            venue == existing["listing_open_exchange"].upper()
            and math.isclose(issue, price(existing["final_issue_price"]))
            and math.isclose(opening, price(existing["listing_open_price"]))
        )
        if agrees:
            return "unchanged", "matches_existing_verified_outcome", matched, gain
        return "conflicting", "disagrees_with_verified_outcome", matched, gain
    if identity_evidence:
        return "accepted", "reviewed_identity_requires_outcome_evidence", matched, gain
    # These legacy prices only corroborate identity.
    clues = (price(existing["price_band_high"]), price(existing["listing_open_price"]))
    if clues == (None, None):
        return "incomplete", "missing_corroborating_terms", matched, gain
    if not any(value is not None and math.isclose(value, supplied, abs_tol=0.01)
               for value, supplied in zip(clues, (issue, opening))):
        return "conflicting", "legacy_terms_disagree", matched, gain
    return "accepted", "requires_independent_outcome_evidence", matched, gain


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate_csv", type=Path)
    parser.add_argument("--database", type=Path, default=config.DB_PATH)
    parser.add_argument("--review", type=Path, required=True, help="New CSV path. Existing files are preserved.")
    parser.add_argument("--crosswalk", type=Path, help="Optional independently reviewed identity CSV")
    args = parser.parse_args(argv)
    try:
        raw = args.candidate_csv.read_bytes()
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        if not set(SOURCE_FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("Candidate CSV is missing required source columns")
        candidates = list(reader)
        crosswalk_raw = args.crosswalk.read_bytes() if args.crosswalk else None
        crosswalk = read_crosswalk(crosswalk_raw) if crosswalk_raw is not None else []
        with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            review = reconcile(history_frame(db), candidates, crosswalk)
        with args.review.open("x", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=REVIEW_FIELDS)
            writer.writeheader()
            writer.writerows(review)
        print(json.dumps({
            "schema_version": 2,
            "candidate_sha256": hashlib.sha256(raw).hexdigest(),
            "crosswalk_sha256": hashlib.sha256(crosswalk_raw).hexdigest() if crosswalk_raw is not None else None,
            "source_rows": len(candidates),
            "excluded_board_rows": len(candidates) - len(review),
            "reviewed_rows": len(review),
            "statuses": dict(Counter(row["status"] for row in review)),
            "reasons": dict(Counter(row["reason"] for row in review)),
        }, sort_keys=True, indent=2))
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Reconciliation failed: {exc}\n")


def read_crosswalk(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    if not CROSSWALK_FIELDS.issubset(reader.fieldnames or []):
        raise ValueError("Crosswalk CSV is missing required identity columns")
    rows = []
    for number, row in enumerate(reader, start=2):
        entry = {key: (row.get(key) or "").strip() for key in CROSSWALK_FIELDS}
        if (not all(entry.values()) or not listing_day(entry["listing_date"])
                or entry["identity_kind"] not in {"isin", "nse_symbol", "bse_symbol"}
                or (entry["identity_kind"] == "isin"
                    and not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", entry["identity_value"].upper()))):
            raise ValueError(f"Invalid reviewed identity at crosswalk line {number}")
        rows.append(entry)
    return rows


if __name__ == "__main__":
    main()
