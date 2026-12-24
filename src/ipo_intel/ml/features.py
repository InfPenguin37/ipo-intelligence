"""GMP-free feature construction shared by training and prediction.

Missing values deliberately remain ``NaN``. The estimators can use the fields
that are available, which is important because subscription data arrives at
different times for different IPOs.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SUB_COLS = ["sub_overall", "sub_qib", "sub_nii", "sub_retail"]
FEATURES = [
    "log_size",
    "log_offer_price",
    "ofs_share",
    *[f"{c}_log" for c in SUB_COLS],
]

# Stored with a model artifact so a serialized model can never silently be
# applied to a different feature set.
FEATURE_CONTRACT = "gmp-free-offer-and-subscription-v1"


def _num(df: pd.DataFrame, col: str) -> pd.Series:
    if col in df:
        return pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
    return pd.Series(np.nan, index=df.index, dtype=float)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    price = _num(df, "price_band_high")
    out = pd.DataFrame(index=df.index)
    out["log_size"] = np.log10(_num(df, "issue_size_cr").where(lambda s: s > 0))
    out["log_offer_price"] = np.log10(price.where(price > 0))
    out["ofs_share"] = _num(df, "ofs_share").where(lambda s: s.between(0, 1))
    for c in SUB_COLS:
        out[f"{c}_log"] = np.log1p(_num(df, c).where(lambda s: s >= 0))
    return out[FEATURES]
