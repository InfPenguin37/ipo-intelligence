"""Read-only inventory of the Phase 2A source databases."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import closing
from datetime import date, datetime
import json
from pathlib import Path
import re
import sqlite3
import unicodedata
from zoneinfo import ZoneInfo

import pandas as pd

from . import config
from .outcomes import EVIDENCE, price, verified_history

FEATURES = ("issue_size_cr", "price_band_high", "ofs_share",
            "sub_overall", "sub_qib", "sub_nii", "sub_retail")


def issuer_key(name):
    if not isinstance(name, str):
        return ""
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", name).casefold())
    while words and words[-1] in {"limited", "ltd", "ipo", "pvt", "private"}:
        words.pop()
    return " ".join(words)


def listing_day(value):
    """Keep ambiguous legacy date strings visible in the audit."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value).isoformat()
        if re.match(r"\d{4}-\d{2}-\d{2}[T ]", value):
            moment = datetime.fromisoformat(value)
            if moment.utcoffset() is not None:
                return moment.astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat()
    except ValueError:
        pass
    return None


def table_columns(db, table):
    return {row[0] for row in db.execute(
        "SELECT name FROM pragma_table_info(?)", (table,)
    )}


def history_frame(db, extra=()):
    fields = ("name", "listing_date", "source", "listing_open_gain_pct", *FEATURES, *EVIDENCE, *extra)
    existing = table_columns(db, "history")
    selected = [field for field in fields if field in existing]
    rows = pd.read_sql_query("SELECT " + ", ".join(selected) + " FROM history", db) if selected else pd.DataFrame()
    return rows.reindex(columns=fields)


def audit(db):
    rows = history_frame(db)
    verified = verified_history(rows)
    dates = rows.listing_date.map(listing_day)
    keys = Counter((name, day) for name, day in zip(rows.name.map(issuer_key), dates) if name and day)
    tier = rows.issue_size_cr.map(price).map(
        lambda value: "unknown" if pd.isna(value) else "small" if value < config.LARGE_CUTOFF_CR else "large"
    )
    fit = (
        dates.notna() & tier.ne("unknown") & rows.price_band_high.map(price).notna()
        & rows.index.isin(verified.index)
    )
    counts = {}
    for table in ("ipos", "subscription_snapshots", "listing_outcomes"):
        counts[table] = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] if table_columns(db, table) else 0
    counts["issues_with_outcomes"] = db.execute(
        "SELECT COUNT(DISTINCT issue_id) FROM listing_outcomes"
    ).fetchone()[0] if "issue_id" in table_columns(db, "listing_outcomes") else 0
    return {
        "history_rows": len(rows),
        "date_span": [min(dates.dropna()), max(dates.dropna())] if dates.notna().any() else [],
        "missing_dates": int(rows.listing_date.isna().sum()),
        "invalid_or_ambiguous_dates": int((rows.listing_date.notna() & dates.isna()).sum()),
        "duplicate_issuer_date_groups": sum(count > 1 for count in keys.values()),
        "source_counts": dict(Counter(rows.source.fillna("(missing)"))),
        "tier_counts": dict(Counter(tier)),
        "missing_outcome_evidence": {
            field: int((rows[field].isna() | rows[field].astype(str).str.strip().eq("")).sum())
            for field in EVIDENCE
        },
        "missing_features": {field: int(rows[field].isna().sum()) for field in FEATURES},
        "invalid_prices": {
            field: int((rows[field].notna() & rows[field].map(price).isna()).sum())
            for field in ("price_band_high", "final_issue_price", "listing_open_price")
        },
        "legacy_open_labels": int(rows.listing_open_gain_pct.notna().sum()),
        "verified_open_labels": len(verified),
        "verified_by_year": dict(Counter(day[:4] for day in dates.loc[verified.index].dropna())),
        "verified_by_tier": dict(Counter(tier.loc[verified.index])),
        "rows_with_verified_label_date_and_core_features": dict(Counter(tier[fit])),
        "operational": counts,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=config.DB_PATH)
    args = parser.parse_args(argv)
    try:
        with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            print(json.dumps(audit(db), indent=2, sort_keys=True))
    except sqlite3.Error as exc:
        parser.exit(1, f"History audit failed: {exc}\n")


if __name__ == "__main__":
    main()
