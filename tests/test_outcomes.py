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
