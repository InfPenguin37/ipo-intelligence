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


def test_failed_amendment_write_keeps_prior_verified_and_original_bytes():
    import sqlite3

    seed("NSE")
    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=100, nse_open=120), FIRST)
        previous = db.execute("SELECT * FROM listing_outcomes").fetchall()
        db.execute("""CREATE TEMP TRIGGER reject_outcome BEFORE INSERT ON listing_outcomes
                     BEGIN SELECT RAISE(ABORT,'fixture abort'); END""")
        with pytest.raises(sqlite3.IntegrityError, match="fixture abort"):
            tracking.record_outcome(db, receipt(nse_open=121), CHANGE)
        assert db.execute("SELECT * FROM listing_outcomes").fetchall() == previous
        assert db.execute("SELECT count(*) FROM collection_evidence WHERE kind='outcome_receipt'").fetchone() == (1,)
        assert operations.settlement_at(db, KEY, CHANGE)[0][5] == 120


def test_return_to_prior_actual_date_requires_new_opening():
    seed()
    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120), FIRST)
        tracking.record_outcome(db, receipt(listing_date="2026-04-13", final_issue_price=98), CHANGE)
        revert = CHANGE + timedelta(minutes=1)
        tracking.record_outcome(db, receipt(final_issue_price=100), revert)
        assert operations.settlement_at(db, KEY, revert) == (None, "outcome_pending")
        assert operations.settlement_at(db, KEY, FIRST)[0][5] == 120
        result = tracking.record_outcome(db, receipt(bse_open=100), revert + timedelta(minutes=1))
        assert result["listing_open_gain_pct"] == result["listing_open_gain_rupees"] == 0


def test_later_calendar_venue_amendment_disqualifies_old_bse(monkeypatch):
    seed()
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")

    class Source:
        def fetch_active_ipo_schedule(self):
            return [dict(name="Synthetic", source_id="50", exchanges="BSE,NSE", listing_date=DAY)]

    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120), FIRST)
        operations.refresh_calendar(db, force=True, fetcher=Source(), instant=CHANGE)
        assert operations.settlement_at(db, KEY, CHANGE) == (None, "outcome_pending")
        assert operations.settlement_at(db, KEY, FIRST)[0][5] == 120
        later = CHANGE + timedelta(minutes=1)
        result = tracking.record_outcome(db, receipt(nse_open=90), later)
        assert result["listing_open_gain_rupees"] == -10
        assert operations.settlement_at(db, KEY, later)[0][3:6] == ("NSE", 100, 90)


@pytest.mark.parametrize("opening_first", [False, True])
def test_split_prices_capture_order_and_explicit_replay(opening_first):
    from datetime import timezone

    seed("NSE,BSE")
    first, second = (dict(nse_open=120), dict(final_issue_price=98)) if opening_first else (
        dict(final_issue_price=98), dict(nse_open=120))
    later = FIRST + timedelta(minutes=1)
    with Store().con as db:
        assert tracking.record_outcome(db, receipt(**first), FIRST).startswith("Pending")
        assert tracking.record_outcome(db, receipt(**second), later)["listing_open_gain_rupees"] == 22
        assert tracking.record_outcome(db, receipt(nse_open=121), later)["listing_open_gain_rupees"] == 23
        replay = receipt(nse_open=121, observed_at=later.astimezone(timezone.utc).isoformat())
        assert tracking.record_outcome(db, replay, later + timedelta(minutes=1)) == "Unchanged"
        assert tracking.record_outcome(db, receipt(nse_open=121),
                                       later + timedelta(minutes=2))["listing_open_gain_rupees"] == 23
        assert operations.settlement_state(db, KEY, later)[0]["nse_open"]["observed_at"] == operations.stamp(later)
        at = later + timedelta(minutes=2)
        assert operations.settlement_state(db, KEY, at)[0]["nse_open"]["observed_at"] == operations.stamp(at)
        assert db.execute("SELECT count(*) FROM listing_outcomes").fetchone() == (3,)
