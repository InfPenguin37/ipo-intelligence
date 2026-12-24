"""Append-only forecast records with CSV export and outcome import."""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from . import config
from .outcomes import benchmark, opening_gain, price

FORECAST_COLUMNS = [
    "forecast_id",
    "forecasted_at_utc",
    "ipo_name",
    "listing_date",
    "days_to_listing",
    "issue_size_cr",
    "offer_price",
    "price_band_high",
    "final_issue_price",
    "exchanges",
    "listing_open_exchange",
    "listing_open_gain_rupees",
    "structure",
    "ofs_share",
    "sub_overall",
    "sub_qib",
    "sub_nii",
    "sub_retail",
    "predicted_open_gain_pct",
    "prediction_basis",
    "model_version",
    "artifact_id",
    "ml_tier",
    "ml_training_rows",
    "ml_q10",
    "ml_q50",
    "ml_q90",
    "short_verdict",
    "inputs_and_sources_json",
    "actual_listing_open_price",
    "actual_listing_open_gain_pct",
    "actual_listing_close_price",
    "actual_listing_close_gain_pct",
    "outcome_source",
    "outcome_recorded_at_utc",
]

# Only values used to make a current forecast are recorded in new rows. Keeping
# this list explicit also prevents a legacy provenance payload from being copied
# into a new ledger row.
FORECAST_INPUT_FIELDS = frozenset(
    {
        "listing_date",
        "issue_size_cr",
        "price_band_high",
        "price_band_low",
        "final_issue_price",
        "structure",
        "ofs_share",
        "sub_overall",
        "sub_qib",
        "sub_nii",
        "sub_retail",
    }
)

DISPLAY_COLUMNS = [
    "forecasted_at_utc",
    "ipo_name",
    "listing_date",
    "predicted_open_gain_pct",
    "ml_q10",
    "ml_q50",
    "ml_q90",
    "actual_listing_open_gain_pct",
    "actual_listing_close_gain_pct",
]

OUTCOME_COLUMNS = {
    "final_issue_price",
    "exchanges",
    "listing_open_exchange",
    "actual_listing_open_price",
    "actual_listing_open_gain_pct",
    "actual_listing_close_price",
    "actual_listing_close_gain_pct",
    "outcome_source",
    "outcome_recorded_at_utc",
}


def _read_ledger(path: Path) -> pd.DataFrame:
    """Read an existing ledger without discarding retired columns.

    Earlier ledger files may contain retired forecast inputs. They remain on
    disk so appending a current forecast or importing outcomes never destroys a
    historical record. Public reads return the active schema below.
    """
    if not path.exists():
        return pd.DataFrame(columns=FORECAST_COLUMNS)
    frame = pd.read_csv(path, dtype={"forecast_id": str})
    if "forecast_id" not in frame:
        raise ValueError("Forecast ledger is missing the forecast_id column.")
    for column in FORECAST_COLUMNS:
        if column not in frame:
            frame[column] = None
    return frame


def _ledger_path(path: Path | str | None) -> Path:
    if path is not None:
        return Path(path)
    return Path(
        getattr(
            config,
            "FORECAST_LEDGER_PATH",
            config.ROOT / "research" / "forecast_ledger.csv",
        )
    )


def build_forecast_record(report: dict) -> dict:
    if report.get("headline_gain") is None:
        raise ValueError("Cannot record a forecast without a predicted opening gain.")

    provenance = {
        row["field"]: {
            "value": row["value"],
            "source": row["source"],
            "fetched_at": row["fetched_at"],
        }
        for row in report.get("provenance", [])
        if row["field"] in FORECAST_INPUT_FIELDS
    }
    inputs = {field: item["value"] for field, item in provenance.items()}
    forecasted_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    listing_date = inputs.get("listing_date")
    days_to_listing = None
    if listing_date:
        try:
            days_to_listing = (
                date.fromisoformat(str(listing_date)[:10])
                - datetime.now(timezone.utc).date()
            ).days
        except ValueError:
            days_to_listing = None

    ml = report.get("ml") or {}
    record = {
        "forecast_id": str(uuid.uuid4()),
        "forecasted_at_utc": forecasted_at,
        "ipo_name": report["name"],
        "listing_date": listing_date,
        "days_to_listing": days_to_listing,
        "issue_size_cr": inputs.get("issue_size_cr"),
        "offer_price": inputs.get("final_issue_price"),
        "final_issue_price": inputs.get("final_issue_price"),
        "price_band_high": inputs.get("price_band_high"),
        "structure": inputs.get("structure"),
        "ofs_share": inputs.get("ofs_share"),
        "sub_overall": inputs.get("sub_overall"),
        "sub_qib": inputs.get("sub_qib"),
        "sub_nii": inputs.get("sub_nii"),
        "sub_retail": inputs.get("sub_retail"),
        "predicted_open_gain_pct": report["headline_gain"],
        "prediction_basis": report.get("basis"),
        "model_version": ml.get("model_version"),
        "artifact_id": ml.get("artifact_id"),
        "ml_tier": ml.get("tier"),
        "ml_training_rows": ml.get("n_train"),
        "ml_q10": ml.get("q10"),
        "ml_q50": ml.get("q50"),
        "ml_q90": ml.get("q90"),
        "short_verdict": report.get("short_verdict"),
        "inputs_and_sources_json": json.dumps(provenance, sort_keys=True, default=str),
    }
    return {column: record.get(column) for column in FORECAST_COLUMNS}


def load_forecasts(path: Path | str | None = None) -> pd.DataFrame:
    ledger_path = _ledger_path(path)
    frame = _read_ledger(ledger_path)
    active = frame[FORECAST_COLUMNS].copy()
    active["inputs_and_sources_json"] = active["inputs_and_sources_json"].map(_active_provenance)
    return active


def _active_provenance(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        inputs = json.loads(value)
    except ValueError:
        return None
    if not isinstance(inputs, dict):
        return None
    return json.dumps({key: item for key, item in inputs.items() if key in FORECAST_INPUT_FIELDS})


def append_forecast(report: dict, path: Path | str | None = None) -> dict:
    ledger_path = _ledger_path(path)
    record = build_forecast_record(report)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    frame = _read_ledger(ledger_path)
    frame.loc[len(frame)] = record
    frame.to_csv(ledger_path, index=False)
    return record


def merge_uploaded_forecasts(
    uploaded: pd.DataFrame,
    path: Path | str | None = None,
) -> pd.DataFrame:
    if "forecast_id" not in uploaded:
        raise ValueError("Uploaded CSV must include the forecast_id column.")
    if uploaded["forecast_id"].isna().any() or uploaded["forecast_id"].astype(str).str.strip().eq("").any():
        raise ValueError("Every uploaded row must have a forecast_id.")
    if uploaded["forecast_id"].duplicated().any():
        raise ValueError("Uploaded CSV contains duplicate forecast_id values.")

    missing = {"ipo_name", "forecasted_at_utc", "predicted_open_gain_pct"} - set(uploaded.columns)
    if missing:
        raise ValueError(f"Uploaded CSV is missing columns: {', '.join(sorted(missing))}")

    ledger_path = _ledger_path(path)
    existing = _read_ledger(ledger_path)
    imported = uploaded.copy()

    # Preserve historical extension columns from either file. Retired fields
    # are not returned by load_forecasts() or added to new records, but an
    # outcome import must not erase them from existing history.
    all_columns = list(dict.fromkeys([*existing.columns, *imported.columns, *FORECAST_COLUMNS]))
    existing = existing.reindex(columns=all_columns)
    imported = imported.reindex(columns=all_columns)
    combined = existing.set_index("forecast_id").astype(object)
    for _, row in imported.iterrows():
        forecast_id = str(row["forecast_id"])
        values = row.drop(labels="forecast_id")
        if forecast_id in combined.index:
            for column, value in values.items():
                if column in OUTCOME_COLUMNS and pd.notna(value):
                    combined.loc[forecast_id, column] = value
        else:
            combined.loc[forecast_id, values.index] = values

    result = combined.reset_index().reindex(columns=all_columns)
    for idx, row in result.iterrows():
        issue = price(row.final_issue_price)
        if issue is None:
            continue
        if price(row.actual_listing_close_price):
            result.at[idx, "actual_listing_close_gain_pct"] = opening_gain(issue, row.actual_listing_close_price)[1]
        venue = benchmark(row.exchanges)
        if venue and venue == row.listing_open_exchange and price(row.actual_listing_open_price):
            gain, pct = opening_gain(issue, row.actual_listing_open_price)
            result.at[idx, "listing_open_gain_rupees"] = gain
            result.at[idx, "actual_listing_open_gain_pct"] = pct

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(ledger_path, index=False)
    return load_forecasts(ledger_path)
