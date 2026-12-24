import joblib
import pandas as pd
from pandas.testing import assert_frame_equal

from conftest import make_history
from ipo_intel import config
from ipo_intel.ml import load_models, predict_one, train_all
from ipo_intel.ml.evaluate import summarize, walk_forward_tier
from ipo_intel.ml.features import build_features
from ipo_intel.ml.train import MODEL_FILENAME


def test_features_ignore_legacy_fields():
    rows = make_history(n_small=5, n_large=0)
    assert_frame_equal(build_features(rows), build_features(rows.assign(gmp_final=500)))


def test_train_all_saves_models_and_predicts_both_tiers():
    history = make_history(n_small=70, n_large=30)
    history.loc[0, "listing_open_price"] = None
    history["listing_close_gain_pct"] = history["listing_gain_pct"] + 20
    report = train_all(history)
    assert report["n_small"] + report["n_large"] == 99
    assert report["training_target"] == "listing_open_gain_pct"
    models = load_models()
    for size, tier in ((900, "small"), (10000, "large")):
        p = predict_one(models, {"issue_size_cr": size, "price_band_high": 400})
        assert p["tier"] == tier
        assert p["q10"] <= p["q50"] <= p["q90"]
    assert predict_one(models, {"issue_size_cr": 900, "price_band_high": 0}) is None


def test_walk_forward_preserves_same_day_groups_and_reports_baselines():
    rows = make_history(n_small=81, n_large=0)
    rows["listing_date"] = rows["listing_date"].sort_values().reset_index(drop=True)
    rows.loc[60, "listing_date"] = rows.loc[59, "listing_date"]
    rows.loc[80, "listing_date"] = None
    result = walk_forward_tier(rows)
    assert result.name.tolist()[0] == rows.name.iloc[61]
    metrics = summarize(result, ridge=True)
    assert metrics["n"] == 19
    assert {"mae_historical_median", "mae_q50", "mae_ridge"} <= metrics.keys()


def test_legacy_models_are_never_loaded(monkeypatch):
    config.MODELS_DIR.mkdir(parents=True)
    (config.MODELS_DIR / "models.joblib").write_bytes(b"legacy")
    attempts = []
    monkeypatch.setattr(joblib, "load", lambda path: attempts.append(path))
    assert load_models() is None
    assert attempts == []


def test_incompatible_current_filename_is_rejected():
    config.MODELS_DIR.mkdir(parents=True)
    joblib.dump({"small": "legacy"}, config.MODELS_DIR / MODEL_FILENAME)
    assert load_models() is None
    assert predict_one({"small": "legacy"}, {"issue_size_cr": 900}) is None


def test_insufficient_data_withholds_predictions():
    report = train_all(make_history(n_small=10, n_large=4))
    assert "small_note" in report and "large_note" in report
    assert predict_one(load_models(), {"issue_size_cr": 900, "price_band_high": 400}) is None


def test_prior_open_label_contract_is_rejected():
    train_all(make_history(n_small=60, n_large=0))
    path = config.MODELS_DIR / MODEL_FILENAME
    previous = joblib.load(path)
    previous.pop("outcome_contract")
    joblib.dump(previous, path)
    assert load_models() is None
