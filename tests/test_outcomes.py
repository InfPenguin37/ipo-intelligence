import pytest

from ipo_intel.outcomes import opening_gain, benchmark, verified_history
from conftest import make_history


def test_benchmark_requires_nse_except_for_bse_only():
    assert benchmark("BSE, NSE") == benchmark("NSE") == "NSE"
    assert benchmark("BSE") == "BSE"
    assert benchmark(None) is None
    assert opening_gain(98, 120) == pytest.approx((22, 22.44897959))
    assert opening_gain(100, 80) == (-20, -20)
    assert opening_gain(100, 100) == (0, 0)
    for invalid in (0, -10, None, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            opening_gain(100, invalid)


def test_training_excludes_ambiguous_prices_and_venues():
    rows = make_history(5, 0)
    rows.loc[0, "listing_open_exchange"] = "BSE"
    rows.loc[1, "final_issue_price"] = None
    rows.loc[2, "listing_open_price"] = None
    rows.loc[3, "outcome_source"] = None
    rows.loc[4, ["final_issue_price", "listing_open_price"]] = [98, 120]
    assert verified_history(rows).listing_open_gain_pct.tolist() == pytest.approx([22 / 98 * 100])


def test_history_import_recomputes_from_verified_prices():
    from ipo_intel.store import Store

    store = Store()
    rows = make_history(1, 0)
    rows.loc[0, ["price_band_high", "final_issue_price", "listing_open_price"]] = [100, 98, 120]
    store.upsert_history(rows)
    assert store.load_history().listing_open_gain_pct.iloc[0] == pytest.approx(22 / 98 * 100)


def test_unverified_history_cannot_replace_saved_model():
    from ipo_intel import config
    from ipo_intel.ml.train import train_all, MODEL_FILENAME

    config.ensure_dirs()
    path = config.MODELS_DIR / MODEL_FILENAME
    path.write_bytes(b"original")
    report = train_all(make_history(70, 30).drop(columns="listing_open_exchange"))
    assert report["unverified_rows"] == 100 and report["saved"] is False
    assert path.read_bytes() == b"original"


def test_incomplete_import_cannot_borrow_verification():
    from ipo_intel.store import Store

    store = Store()
    rows = make_history(1, 0)
    store.upsert_history(rows.drop(columns="listing_open_price"))
    store.upsert_history(rows[["name", "listing_open_price"]])
    assert verified_history(store.load_history()).empty
    store.upsert_history(rows)
    store.upsert_history(rows[["name"]].assign(listing_open_price=999))
    assert verified_history(store.load_history()).listing_open_price.iloc[0] == rows.listing_open_price.iloc[0]
