"""SQLite store for saved runs and the historical training table."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .schema import now_iso
from .outcomes import EVIDENCE, verified_history
from .operations import SCHEMA as OPERATIONS_SCHEMA

HISTORY_COLUMNS = [
    "name",
    "listing_date",
    "issue_size_cr",
    "price_band_high",
    "price_band_low",
    "final_issue_price",
    "listing_open_exchange",
    "exchanges",
    "outcome_source",
    "outcome_verified_at",
    "ofs_share",
    "sub_overall",
    "sub_qib",
    "sub_nii",
    "sub_retail",
    "listing_gain_pct",
    "listing_open_price",
    "listing_close_price",
    "listing_open_gain_pct",
    "listing_close_gain_pct",
    "listing_gain_basis",
    "day1_close_pct",
    "source",
]

_HISTORY_COLUMN_TYPES = {
    "listing_date": "TEXT",
    "issue_size_cr": "REAL",
    "price_band_high": "REAL",
    "price_band_low": "REAL",
    "final_issue_price": "REAL",
    "listing_open_exchange": "TEXT",
    "exchanges": "TEXT",
    "outcome_source": "TEXT",
    "outcome_verified_at": "TEXT",
    "ofs_share": "REAL",
    "sub_overall": "REAL",
    "sub_qib": "REAL",
    "sub_nii": "REAL",
    "sub_retail": "REAL",
    "listing_gain_pct": "REAL",
    "listing_open_price": "REAL",
    "listing_close_price": "REAL",
    "listing_open_gain_pct": "REAL",
    "listing_close_gain_pct": "REAL",
    "listing_gain_basis": "TEXT",
    "day1_close_pct": "REAL",
    "source": "TEXT",
}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots (ipo TEXT, ts TEXT, payload TEXT);
CREATE TABLE IF NOT EXISTS history (
  name TEXT PRIMARY KEY, listing_date TEXT, issue_size_cr REAL, price_band_high REAL, ofs_share REAL,
  sub_overall REAL, sub_qib REAL, sub_nii REAL, sub_retail REAL, listing_gain_pct REAL,
  listing_open_price REAL, listing_close_price REAL, listing_open_gain_pct REAL,
  listing_close_gain_pct REAL, listing_gain_basis TEXT, day1_close_pct REAL, source TEXT
);
"""


class Store:
    def __init__(self, path: Path | str | None = None):
        config.ensure_dirs()
        self.path = Path(path) if path else config.DB_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(self.path)
        try:
            self._initialize()
        except Exception:
            self.con.close()
            raise

    def _initialize(self):
        self.con.execute("PRAGMA foreign_keys=ON")
        with self.con:
            self.con.executescript("BEGIN IMMEDIATE;\n" + _SCHEMA + OPERATIONS_SCHEMA)
            self._migrate_history_schema()

    @classmethod
    def read_snapshot(cls, path, *, require_existing=False):
        """Initialize a compatible in-memory copy without writing to the source."""
        store = cls.__new__(cls)
        store.path = Path(path)
        store.con = sqlite3.connect(":memory:")
        try:
            if require_existing or store.path.exists():
                source = sqlite3.connect(store.path.resolve().as_uri() + "?mode=ro", uri=True)
                try:
                    source.backup(store.con)
                finally:
                    source.close()
            store._initialize()
        except Exception:
            store.con.close()
            raise
        return store

    def _migrate_history_schema(self) -> None:
        """Add active fields without rewriting legacy user data.

        Earlier databases can contain retired columns and tables. They are left in
        place deliberately: current code neither reads nor writes them, while a
        non-destructive upgrade keeps a user's historical records intact.
        """
        existing = {
            row[1] for row in self.con.execute("PRAGMA table_info(history)").fetchall()
        }
        for column, sql_type in _HISTORY_COLUMN_TYPES.items():
            if column not in existing:
                self.con.execute(f"ALTER TABLE history ADD COLUMN {column} {sql_type}")
        self.con.execute(
            """
            UPDATE history SET listing_gain_basis = 'source_defined_ambiguous'
            WHERE listing_gain_pct IS NOT NULL AND listing_gain_basis IS NULL
            """
        )

    # -- runs ---------------------------------------------------------------------
    def save_snapshot(self, ipo: str, payload: dict) -> None:
        self.con.execute("INSERT INTO snapshots VALUES (?,?,?)", (ipo, now_iso(), json.dumps(payload, default=str)))
        self.con.commit()

    # -- training table -------------------------------------------------------------
    def upsert_history(self, df: pd.DataFrame) -> int:
        d = df.reindex(columns=HISTORY_COLUMNS).reset_index(drop=True)
        verified = verified_history(d)
        # Only a complete observation can attest to prices. A later partial
        # import must never inherit a prior observation's verification.
        d.loc[~d.index.isin(verified.index), "outcome_verified_at"] = None
        if not verified.empty:
            d.loc[verified.index, "listing_open_gain_pct"] = verified["listing_open_gain_pct"]
        d = d.astype(object).where(d.notna(), None)
        rows = [tuple(None if (isinstance(v, float) and np.isnan(v)) else v for v in r) for r in d.itertuples(index=False)]
        updates = ",".join(
            (f"{column}=CASE WHEN history.outcome_verified_at IS NOT NULL "
             f"AND excluded.outcome_verified_at IS NULL THEN history.{column} "
             f"ELSE COALESCE(excluded.{column},history.{column}) END"
             if column in EVIDENCE or column == "listing_open_gain_pct"
             else f"{column}=COALESCE(excluded.{column},history.{column})")
            for column in HISTORY_COLUMNS
            if column != "name"
        )
        self.con.executemany(
            f"""
            INSERT INTO history ({','.join(HISTORY_COLUMNS)})
            VALUES ({','.join('?' * len(HISTORY_COLUMNS))})
            ON CONFLICT(name) DO UPDATE SET {updates}
            """,
            rows,
        )
        self.con.commit()
        return len(rows)

    def load_history(self) -> pd.DataFrame:
        return pd.read_sql_query(
            f"SELECT {','.join(HISTORY_COLUMNS)} FROM history",
            self.con,
        )
