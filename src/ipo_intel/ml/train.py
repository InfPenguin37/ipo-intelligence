"""Train and load the current listing-open models."""
from __future__ import annotations

import hashlib
from io import BytesIO

import joblib
import numpy as np
import pandas as pd

from .. import config
from ..outcomes import verified_history
from .estimators import QuantileModel
from .evaluate import summarize, walk_forward_tier
from .features import FEATURE_CONTRACT, FEATURES, build_features
from .targets import TRAINING_TARGET

MODEL_FILENAME = "models_gmp_free.joblib"
MIN_LARGE_TRAIN = 25
OUTCOME_CONTRACT = "verified-nse-or-bse-only-open-final-issue-v1"


def train_all(history: pd.DataFrame, cutoff: float | None = None) -> dict:
    cutoff = config.LARGE_CUTOFF_CR if cutoff is None else cutoff
    fields = ["issue_size_cr", "price_band_high", TRAINING_TARGET]
    rows = verified_history(history)
    rows[fields] = rows.reindex(columns=fields).apply(pd.to_numeric, errors="coerce")
    eligible = rows.loc[
        np.isfinite(rows[fields]).all(axis=1)
        & rows["issue_size_cr"].gt(0)
        & rows["price_band_high"].gt(0)
    ].reset_index(drop=True)
    models = {
        "feature_contract": FEATURE_CONTRACT,
        "outcome_contract": OUTCOME_CONTRACT,
        "features": tuple(FEATURES),
        "training_target": TRAINING_TARGET,
        "cutoff": cutoff,
    }
    report = {
        "cutoff": cutoff,
        "training_target": TRAINING_TARGET,
        "history_rows": len(history),
        "unverified_rows": len(history) - len(rows),
        "coverage": {},
    }
    large = eligible["issue_size_cr"].ge(cutoff)
    for tier, frame, minimum in (
        ("small", eligible.loc[~large], config.MIN_SMALL_TRAIN),
        ("large", eligible.loc[large], MIN_LARGE_TRAIN),
    ):
        features = build_features(frame)
        report[f"n_{tier}"] = len(frame)
        report["coverage"][tier] = features.notna().sum().to_dict()
        models[tier] = None
        if len(frame) < minimum:
            report[f"{tier}_note"] = f"Need at least {minimum} eligible IPOs; have {len(frame)}."
            continue
        models[tier] = QuantileModel().fit(features, frame[TRAINING_TARGET])
        report[f"{tier}_walk_forward"] = summarize(
            walk_forward_tier(frame, min_train=minimum), ridge=True
        )

    if models["small"] is None and models["large"] is None:
        report["saved"] = False
        return report
    report["saved"] = True
    config.ensure_dirs()
    joblib.dump(models, config.MODELS_DIR / MODEL_FILENAME)
    return report


def _compatible(models: object) -> bool:
    return (
        isinstance(models, dict)
        and models.get("feature_contract") == FEATURE_CONTRACT
        and models.get("outcome_contract") == OUTCOME_CONTRACT
        and models.get("features") == tuple(FEATURES)
        and models.get("training_target") == TRAINING_TARGET
        and isinstance(models.get("cutoff"), (int, float))
        and np.isfinite(models["cutoff"])
        and models["cutoff"] > 0
        and all(
            models.get(tier) is None or isinstance(models[tier], QuantileModel)
            for tier in ("small", "large")
        )
    )


def load_models() -> dict | None:
    path = config.MODELS_DIR / MODEL_FILENAME
    if not path.is_file():
        return None
    try:
        raw = path.read_bytes()
        models = joblib.load(BytesIO(raw))
    except Exception:
        # Broken or incompatible local artifacts leave forecasting unavailable.
        return None
    if not _compatible(models):
        return None
    return dict(models, artifact_id=hashlib.sha256(raw).hexdigest())


def predict_one(models: dict | None, values: dict) -> dict | None:
    if not _compatible(models):
        return None
    features = build_features(pd.DataFrame([values]))
    if not np.isfinite(features[["log_size", "log_offer_price"]]).all(axis=None):
        return None
    tier = "large" if float(values["issue_size_cr"]) >= models["cutoff"] else "small"
    model = models.get(tier)
    if model is None:
        return None
    quantiles = model.predict(features).iloc[0][["q10", "q50", "q90"]]
    if not np.isfinite(quantiles).all():
        return None
    return {
        "tier": tier,
        "artifact_id": models.get("artifact_id"),
        "model_version": models["feature_contract"],
        "n_train": model.n_train,
        **{key: float(value) for key, value in quantiles.items()},
    }
