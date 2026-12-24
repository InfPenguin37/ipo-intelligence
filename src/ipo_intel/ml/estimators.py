"""Quantile estimator used for each IPO-size tier.

The model intentionally uses only offer terms and subscription data. It has no
dependency on grey-market data, so a model trained with this class has a clear
and stable feature contract.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import FEATURES


class QuantileModel:
    """Gradient-boosted quantiles with a regularized linear comparison model."""

    def __init__(self, quantiles=(0.1, 0.5, 0.9), random_state: int = 0):
        self.quantiles = quantiles
        self.random_state = random_state

    def fit(self, X: pd.DataFrame, y: pd.Series) -> "QuantileModel":
        keep = y.notna()
        X = X.loc[keep].reindex(columns=FEATURES)
        y = pd.to_numeric(y.loc[keep], errors="coerce")
        keep = y.notna()
        X, y = X.loc[keep], y.loc[keep]
        self.n_train = len(y)
        self.gbm_features = [column for column in FEATURES if X[column].notna().any()]
        self.gbm: dict = {}
        self.fallback_quantiles = None
        self.ridge = None
        self.ridge_value = float(y.median()) if len(y) else float("nan")

        if self.gbm_features:
            self.gbm = {
                q: HistGradientBoostingRegressor(
                    loss="quantile",
                    quantile=q,
                    max_depth=3,
                    learning_rate=0.05,
                    max_iter=200,
                    min_samples_leaf=10,
                    l2_regularization=1.0,
                    random_state=self.random_state,
                ).fit(X[self.gbm_features], y)
                for q in self.quantiles
            }
            self.ridge = make_pipeline(
                SimpleImputer(strategy="median", add_indicator=True),
                StandardScaler(),
                RidgeCV(alphas=np.logspace(-2, 3, 12)),
            ).fit(X[self.gbm_features], y)
        else:
            self.fallback_quantiles = np.quantile(y, self.quantiles)
        return self

    def predict(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.reindex(columns=FEATURES)
        if self.gbm:
            q = np.column_stack([self.gbm[k].predict(X[self.gbm_features]) for k in self.quantiles])
        else:
            q = np.tile(self.fallback_quantiles, (len(X), 1))
        q.sort(axis=1)  # Quantiles must not cross.
        out = pd.DataFrame(q, columns=["q10", "q50", "q90"], index=X.index)
        out["ridge"] = (
            self.ridge.predict(X[self.gbm_features])
            if self.ridge is not None
            else self.ridge_value
        )
        return out


# Kept as a source-compatible name for callers that previously constructed the
# small-tier estimator directly. It now has the same GMP-free contract as every
# other tier.
SmallModel = QuantileModel
