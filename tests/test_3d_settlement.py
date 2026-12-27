import json
from datetime import datetime, timedelta

import pytest

from ipo_intel import calendar, cli, operations, tracking
from ipo_intel.observation_jobs import coverage_report, plan_jobs
from ipo_intel.store import Store

KEY = "chittorgarh:50"
FIRST = datetime.fromisoformat("2026-04-10T10:00:00+05:30")
CHANGE = FIRST + timedelta(days=3)
DAY = "2026-04-10"


def seed(venue="BSE"):
    with Store().con as db:
        db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, json.dumps(dict(
            name="Synthetic", listing_date=DAY, exchanges=venue)),
            operations.stamp(FIRST - timedelta(days=5))))


def receipt(**fields):
    return dict(dict(issue_id=KEY, listing_date=DAY, outcome_source="Fixture"), **fields)


@pytest.mark.parametrize("change,missing,later,gain", [
    (dict(exchanges="NSE,BSE"), "NSE", dict(nse_open=117), 17),
    (dict(exchanges="BSE", listing_date="2026-04-13"), "BSE",
     dict(bse_open=96), -4),
])
def test_partial_amendment_invalidates_old_settlement(change, missing, later, gain, monkeypatch, tmp_path, capsys):
    seed()
    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120), FIRST)
    fields = receipt(final_issue_price=100, **change)
    path = tmp_path / "outcome.csv"
    path.write_text(",".join(fields) + "\n" + ",".join(f'"{v}"' for v in fields.values()) + "\n")
    monkeypatch.setattr(calendar, "now", lambda: CHANGE)
    assert cli.main(["refresh-outcomes", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)[KEY] == f"Pending {missing} opening price"
    with Store().con as db:
        assert operations.settlement_at(db, KEY, FIRST)[0][5] == 120
        assert operations.settlement_at(db, KEY, CHANGE) == (None, "outcome_pending")
        assert coverage_report(db, CHANGE)["outcomes"][0]["listing_date"] == fields["listing_date"]
        assert coverage_report(db, CHANGE)["outcome_counts"]["verified"] == 0
        assert any(row["job"] == "outcome" for row in plan_jobs(db, CHANGE))
        assert db.execute("SELECT count(*) FROM listing_outcomes").fetchone() == (1,)
        result = tracking.record_outcome(db, receipt(**change, **later), CHANGE + timedelta(minutes=1))
        assert result["listing_open_gain_rupees"] == gain


def test_premature_open_preserved_but_cannot_settle():
    seed("NSE")
    with Store().con as db:
        midnight = FIRST.replace(hour=0)
        early = receipt(final_issue_price=100, nse_open=120,
                        observed_at=(midnight - timedelta(microseconds=1)).isoformat())
        assert tracking.record_outcome(db, early, FIRST) == "Pending NSE opening price"
        assert db.execute("SELECT count(*) FROM collection_evidence").fetchone() == (1,)
        assert operations.settlement_at(db, KEY, FIRST) == (None, "outcome_pending")
        result = tracking.record_outcome(db, receipt(nse_open=118, observed_at=midnight.isoformat()),
                                         FIRST + timedelta(minutes=1))
        assert result["listing_open_gain_rupees"] == 18
