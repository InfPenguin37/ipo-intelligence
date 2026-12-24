import json
from datetime import datetime, timedelta, timezone

import pytest

from ipo_intel import tracking, operations, cli
from ipo_intel.store import Store

AT = datetime(2026, 12, 24, 6, tzinfo=timezone.utc)
ITEM = dict(name="Company", source_id="42", opening_date="2026-12-22",
            closing_date="2026-12-24", listing_date="2026-12-30",
            issue_size_cr=400, price_band_high=100, exchanges="BSE, NSE",
            detail_url="https://www.chittorgarh.com/ipo/company/42/")
KEY = "chittorgarh:42"


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    con = Store().con
    con.execute("INSERT INTO ipos VALUES(?,?,?,1)", (KEY, json.dumps(ITEM), operations.stamp(AT)))
    con.commit()
    return con


def test_batches_are_repeatable_and_retain_zero(db):
    class Source:
        def fetch(self, name, url):
            return {"sub_retail": 0, "pe": 18}

    for offset in (0, 5, 30):
        for subs in (True, False):
            operations.refresh_details(db, subs, Source(), AT + timedelta(minutes=offset))
    assert db.execute("SELECT COUNT(*) FROM financial_snapshots").fetchone()[0] == 1
    assert db.execute("SELECT data FROM subscription_snapshots").fetchall() == [('{"sub_retail": 0}',)] * 2
    assert not operations.refresh_details(db, False, Source(), AT + timedelta(days=7))


def test_checkpoint_and_corrected_outcome(db, monkeypatch):
    monkeypatch.setattr(tracking, "load_models", lambda: dict(artifact_id="a", cutoff=5000,
                                                             feature_contract="test"))
    monkeypatch.setattr(tracking, "predict_one", lambda models, values:
                        dict(q10=-10, q50=20, q90=30, tier="small", n_train=70))
    cp = "final_subscription"
    assert "Awaiting" in tracking.record_predictions(db, cp, AT)[KEY]
    assert tracking.evaluate(db)["summary"][0]["forecast_coverage"] == 0
    row = dict(issue_id=KEY, checkpoint=cp, source="reported final", sub_overall="8")
    assert tracking.confirm_subscription(db, row, AT) == 1
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Recorded"
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Already recorded"
    assert tracking.evaluate(db)["summary"][0]["n"] == 0
    before = db.execute("SELECT * FROM predictions").fetchall()
    listing = AT + timedelta(days=6)
    outcome = dict(issue_id=KEY, listing_date="2026-12-30", final_issue_price=98,
                   bse_open=122, outcome_source="exchange")
    assert "Pending NSE" in tracking.record_outcome(db, outcome, listing)
    outcome["nse_open"] = 120
    tracking.record_outcome(db, outcome, listing)
    assert tracking.record_outcome(db, outcome, listing) == "Unchanged"
    summary = tracking.evaluate(db)["summary"][0]
    assert summary["n"] == 1 and summary["mae"] == pytest.approx(22 / 98 * 100 - 20)
    assert summary["interval_coverage"] == summary["direction_accuracy"] == 1
    outcome["nse_open"] = 90
    with pytest.raises(ValueError, match="Conflicting"):
        tracking.record_outcome(db, outcome, listing)
    tracking.record_outcome(db, outcome, listing, correct=True)
    assert tracking.evaluate(db)["summary"][0]["direction_accuracy"] == 0
    assert db.execute("SELECT * FROM predictions").fetchall() == before
    assert db.execute("SELECT COUNT(*) FROM listing_outcomes").fetchone()[0] == 2


def test_missed_short_issue_and_post_listing(db):
    two_day = dict(ITEM, opening_date="2026-12-23")
    assert not tracking.in_window(two_day, "day_2_close", AT)
    assert not tracking.in_window(ITEM, "pre_open", AT)
    assert not tracking.in_window(ITEM, "final_subscription", AT + timedelta(days=6))
    with pytest.raises(ValueError):
        tracking.confirm_subscription(db, dict(source="test", issue_id=KEY, checkpoint="day_1_close"), AT)


def test_migration_is_archival_and_idempotent(db, tmp_path):
    ledger = tmp_path / "legacy.csv"
    original = "forecast_id,ipo_name,origin,legacy_field\nabc,Test,scheduled,123\n"
    ledger.write_text(original)
    assert tracking.migrate_ledger(db, ledger) == 1
    assert tracking.migrate_ledger(db, ledger) == 0
    assert ledger.read_text() == original
    origin, data = db.execute("SELECT origin,payload FROM predictions").fetchone()
    assert origin == "legacy" and json.loads(data)["legacy_field"] == "123"
    assert not tracking.evaluate(db)["records"]


def test_commands_with_no_live_sources(db, tmp_path, monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    assert cli.main(["refresh-calendar"]) == 0
    assert cli.main(["record-predictions"]) == 0
    assert cli.main(["evaluate-predictions"]) == 0
    assert cli.main(["refresh-subscriptions"]) == 1
    assert cli.main(["refresh-outcomes", str(tmp_path / "missing.csv")]) == 1


def test_bse_only_import_and_repeated_jobs(db, tmp_path):
    db.execute("UPDATE ipos SET data=?", (json.dumps(dict(ITEM, exchanges="BSE")),))
    path = tmp_path / "outcomes.csv"
    path.write_text("issue_id,listing_date,final_issue_price,bse_open,outcome_source\n"
                    "chittorgarh:42,2026-12-30,98,120,BSE\n")
    day = AT + timedelta(days=6)
    assert tracking.import_outcomes(db, path, instant=day)[KEY]["exchange"] == "BSE"
    assert tracking.import_outcomes(db, path, instant=day)[KEY] == "Unchanged"


def test_model_integration_and_no_backdating(db):
    from conftest import make_history
    from ipo_intel.ml import train_all

    train_all(make_history(60, 0))
    assert tracking.record_predictions(db, "pre_open", AT)[KEY] == "Outside checkpoint window"
    assert tracking.record_predictions(db, "pre_open", AT - timedelta(days=4))[KEY].startswith("Schedule")
    row = dict(issue_id=KEY, checkpoint="final_subscription", sub_retail=1.3, source="test")
    tracking.confirm_subscription(db, row, AT)
    assert tracking.record_predictions(db, "final_subscription", AT)[KEY] == "Recorded"
    result = tracking.evaluate(db)
    assert len(result["records"][0]["artifact"]) == 64
    assert result["records"][0]["status"] == "pending"
    assert not tracking.evaluate(db, tier="large")["records"]
    assert not tracking.evaluate(db, end="2026-12-29")["records"]
    with pytest.raises(ValueError, match="Conflicting"):
        tracking.confirm_subscription(db, dict(row, sub_retail=2.0), AT)


def test_post_listing_predictions_excluded(db):
    db.execute("INSERT INTO predictions VALUES(?,?,?,?,?,?,?,?,?)",
               ("late", KEY, "scheduled", "2026-12-30T00:00:00+00:00", "final_subscription",
                "test", "abc", "small", json.dumps({"listing_date": "2026-12-30"})))
    assert not tracking.evaluate(db)["records"]
