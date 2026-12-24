"""Time-ordered evaluation for the offer-and-subscription models."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .estimators import QuantileModel
from .features import build_features
from .targets import TRAINING_TARGET


def _mae(actual, predicted) -> float:
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    usable = ~(np.isnan(actual) | np.isnan(predicted))
    return float(np.mean(np.abs(actual[usable] - predicted[usable]))) if usable.any() else float("nan")


def _sign_acc(actual, predicted) -> float:
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    usable = ~(np.isnan(actual) | np.isnan(predicted))
    return float(np.mean((actual[usable] > 0) == (predicted[usable] > 0))) if usable.any() else float("nan")


def walk_forward_tier(df: pd.DataFrame, min_train: int = 60, step: int = 10) -> pd.DataFrame:
    """Train on earlier listings and predict subsequent batches for one size tier."""
    d = df.dropna(subset=[TRAINING_TARGET]).copy()
    if "listing_date" not in d:
        return pd.DataFrame()
    d["_date"] = pd.to_datetime(d["listing_date"], format="mixed", errors="coerce", utc=True).dt.normalize()
    d = d.dropna(subset=["_date"]).sort_values("_date").reset_index(drop=True)
    X = build_features(d)
    y = pd.to_numeric(d[TRAINING_TARGET], errors="coerce")
    parts = []
    boundaries = [*d.index[~d["_date"].duplicated()], len(d)]
    start = next(index for index in boundaries if index >= min(min_train, len(d)))
    while start < len(d):
        end = next(index for index in boundaries if index >= min(start + step, len(d)))
        train_slice, test_slice = slice(0, start), slice(start, end)
        pred = QuantileModel().fit(X.iloc[train_slice], y.iloc[train_slice]).predict(X.iloc[test_slice])
        pred["actual"] = y.iloc[test_slice].to_numpy()
        pred["historical_median"] = float(y.iloc[train_slice].median())
        pred["name"] = d.get("name", pd.Series(index=d.index, dtype=object)).iloc[test_slice].to_numpy()
        parts.append(pred)
        start = end
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def summarize(res: pd.DataFrame, model_col: str = "q50", ridge: bool = False) -> dict:
    """Summarize a walk-forward run against a no-input historical-median baseline."""
    if res.empty:
        return {"n": 0}
    out = {
        "n": int(len(res)),
        "mae_historical_median": _mae(res["actual"], res["historical_median"]),
        f"mae_{model_col}": _mae(res["actual"], res[model_col]),
        "sign_acc_historical_median": _sign_acc(res["actual"], res["historical_median"]),
        f"sign_acc_{model_col}": _sign_acc(res["actual"], res[model_col]),
        "interval_coverage_80": float(
            ((res["actual"] >= res["q10"]) & (res["actual"] <= res["q90"])).mean()
        ),
    }
    if ridge and "ridge" in res:
        out["mae_ridge"] = _mae(res["actual"], res["ridge"])
    return out


# Compatibility alias for callers that evaluated only the small tier. The
# implementation and feature contract are shared by both tiers.
walk_forward_small = walk_forward_tier
