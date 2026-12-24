import json

from ipo_intel import config
from ipo_intel.pipeline import flatten_case
from ipo_intel.scoring import long_term, short_verdict


def test_verdict_bands():
    assert short_verdict(20) == "STRONG APPLY"
    assert short_verdict(8) == "APPLY"
    assert short_verdict(2).startswith("NEUTRAL")
    assert short_verdict(-1) == "AVOID"


def test_long_term_score_for_jio_seed():
    case = json.loads(config.SEED_PATH.read_text())["target"]["Jio Platforms (Oct 2026)"]
    res = long_term(flatten_case(case))
    assert res["score"] == 64.0
    assert res["verdict"] == "ACCUMULATE / HOLD 3Y+"
    assert res["parts"]["concentration / regulatory"] == 3


def test_long_term_reports_partial_score_and_missing_fields():
    result = long_term({"ebitda_margin_pct": 2.62, "roce_pct": 4.0})

    assert result["score"] == 26.0
    assert result["coverage_pct"] == 25
    assert result["provisional"] is True
    assert result["verdict"].startswith("PROVISIONAL")
    assert set(result["parts"]) == {"profitability", "returns (ROCE)"}
    assert "pat_cagr_pct" in result["missing_fields"]


def test_long_term_marks_loss_making_valuation_unusable():
    result = long_term(
        {
            "pe": -14.17,
            "ebitda_margin_pct": 2.62,
            "ipowatch_no_listed_peers": 1.0,
        }
    )

    assert result["score"] == 30.0
    assert result["coverage_pct"] == 15
    assert any("not meaningful" in note for note in result["unusable_fields"])
    assert any("no listed peer" in note for note in result["unusable_fields"])
