import json
from datetime import datetime, timedelta, timezone

import pytest

from ipo_intel import tracking, operations, cli
from ipo_intel.collection_evidence import export_evidence, import_evidence
from ipo_intel.feature_availability import build_dataset
from ipo_intel.observation_jobs import observe_once, plan_jobs
from ipo_intel.fetchers import FetchError
from ipo_intel.store import Store

AT = datetime(2026, 12, 24, 6, tzinfo=timezone.utc)
ITEM = dict(name="Company", source_id="42", opening_date="2026-12-22",
            closing_date="2026-12-24", listing_date="2026-12-30",
            issue_size_cr=400, price_band_high=100, exchanges="BSE, NSE",
            detail_url="https://www.chittorgarh.com/ipo/company/42/")
KEY = "chittorgarh:42"
CONFIRMATION = dict(revision="final-1", published_at=AT.isoformat())


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    con = Store().con
    con.execute("INSERT INTO ipos VALUES(?,?,?,1)", (KEY, json.dumps(ITEM), operations.stamp(AT)))
    con.commit()
    earlier = dict(issue_id=KEY, source="exchange", revision="notice-1",
                   published_at="2026-12-18T00:00:00Z", observed_at="2026-12-18T01:00:00Z")
    import_evidence(con, dict(schema_version=1, schedules=[
        dict(earlier, listing_date=ITEM["listing_date"], bid_open="2026-12-22T04:30:00Z",
        session_opens=["2026-12-22T04:30:00Z", "2026-12-23T04:30:00Z", "2026-12-24T04:30:00Z"], session_closes=[
            "2026-12-22T11:30:00Z", "2026-12-23T11:30:00Z", AT.isoformat(),
        ]),
    ], observations=[
        dict(earlier, feature="issue_size_cr", basis="offer_terms", value=400),
        dict(earlier, feature="price_band_high", basis="published_upper_band", value=100),
    ]), AT)
    return con


def test_batches_are_repeatable_and_retain_zero(db):
    extend_session(db)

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
    monkeypatch.setattr(tracking, "load_models", lambda: dict(available_at=AT.isoformat(), artifact_id="a", cutoff=5000,
                                                             feature_contract="test"))
    monkeypatch.setattr(tracking, "predict_one", lambda models, values:
                        dict(q10=-10, q50=20, q90=30, tier="small", n_train=70))
    cp = "final_subscription"
    assert "Awaiting" in tracking.record_predictions(db, cp, AT)[KEY]
    assert tracking.evaluate(db)["summary"] == []  # No proven eligible artifact opportunity yet.
    row = dict(issue_id=KEY, checkpoint=cp, source="reported final", sub_overall="8", **CONFIRMATION)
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
    summary = tracking.evaluate(db, as_of=listing)["summary"][0]
    assert summary["n"] == 1 and summary["mae"] == pytest.approx(22 / 98 * 100 - 20)
    assert summary["interval_coverage"] == summary["direction_accuracy"] == 1
    outcome["nse_open"] = 90
    with pytest.raises(ValueError, match="Conflicting"):
        tracking.record_outcome(db, outcome, listing)
    tracking.record_outcome(db, outcome, listing, correct=True)
    assert tracking.evaluate(db, as_of=listing)["summary"][0]["direction_accuracy"] == 0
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


def test_model_integration_and_no_backdating(db, monkeypatch):
    from conftest import make_history
    from ipo_intel.ml import train_all

    train_all(make_history(60, 0))
    model = tracking.load_models()
    monkeypatch.setattr(tracking, "load_models", lambda: dict(model, available_at=AT.isoformat()))
    assert tracking.record_predictions(db, "pre_open", AT)[KEY] == "Outside checkpoint window"
    row = dict(issue_id=KEY, checkpoint="final_subscription", sub_retail=1.3, source="test", **CONFIRMATION)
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


def test_observation_runner_and_evidence_export(db, monkeypatch):
    class Source:
        def __init__(self):
            self.calls = 0

        def fetch_active_ipo_schedule(self):
            return [ITEM]

        def fetch(self, name, url):
            return {"pe": 18}

        def fetch_subscriptions(self, name, url):
            self.calls += 1
            if self.calls == 2:
                raise FetchError("Fixture outage")
            return {"sub_retail": 0}

    # Replace the synthetic early close with a documented later one.
    earlier = dict(issue_id=KEY, source="exchange", revision="notice-2",
                   published_at="2026-12-20T00:00:00Z", observed_at="2026-12-20T01:00:00Z")
    close = AT + timedelta(hours=4)
    import_evidence(db, dict(schema_version=1, schedules=[dict(
        earlier, listing_date=ITEM["listing_date"], bid_open="2026-12-22T04:30:00Z",
        session_opens=["2026-12-22T04:30:00Z", "2026-12-23T04:30:00Z", "2026-12-24T04:30:00Z"],
        session_closes=["2026-12-22T11:30:00Z", "2026-12-23T11:30:00Z", close.isoformat()],
    )]), AT)
    source = Source()
    assert observe_once(db, AT, source)["results"]["subscriptions"][KEY] == "ok"
    observe_once(db, AT + timedelta(minutes=5), source)
    assert source.calls == 1
    assert any(row["job"] == "subscriptions" and row["status"] == "due"
               for row in plan_jobs(db, AT + timedelta(minutes=30)))
    missed = plan_jobs(db, AT + timedelta(minutes=65))
    assert any(row["job"] == "subscriptions" and row["status"] == "overdue" for row in missed)
    later = AT + timedelta(minutes=65)
    assert observe_once(db, later, source)["results"]["subscriptions"][KEY] == "Fixture outage"
    observe_once(db, later, source)
    assert source.calls == 2
    assert observe_once(db, later + timedelta(minutes=5), source)["results"]["subscriptions"][KEY] == "ok"
    assert source.calls == 3

    with pytest.raises(ValueError, match="Outside"):
        tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint="final_subscription",
                                               source="exchange", sub_retail="0", **CONFIRMATION), AT)
    cutoff = close + timedelta(minutes=5)
    confirmation = dict(issue_id=KEY, checkpoint="final_subscription", source="exchange",
                        sub_retail="0", revision="closing-1", published_at=close.isoformat())
    tracking.confirm_subscription(db, confirmation, cutoff)
    observe_once(db, cutoff, source)
    observe_once(db, cutoff, source)
    outcome = dict(issue_id=KEY, listing_date="2026-12-30", outcome_source="exchange",
                   final_issue_price=98, exchanges="NSE,BSE", nse_open=120)
    tracking.record_outcome(db, outcome, AT + timedelta(days=6))
    observed = cutoff + timedelta(minutes=1)
    import_evidence(db, dict(schema_version=1, observations=[dict(
        earlier, feature="price_band_high", value=103, basis="published_upper_band",
        published_at=(AT + timedelta(minutes=1)).isoformat(), observed_at=observed.isoformat(),
    )]), observed)
    evaluation_at = AT + timedelta(days=6)
    report = build_dataset(db, export_evidence(db, evaluation_at), "fixture", as_of=evaluation_at)
    rows = report["timestamp_verified_historical"]["rows"]
    assert len(rows) == 1 and rows[0]["checkpoint"] == "final_subscription"
    assert rows[0]["features"]["price_band_high"]["value"] == 100
    assert rows[0]["features"]["sub_retail"]["value"] == 0
    assert db.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 0
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    assert observe_once(db, AT, source)["results"] == {}
    assert len(export_evidence(db)["decisions"]) == 1


def test_research_and_operational_checkpoint_parity():
    from test_feature_availability import decision
    from ipo_intel.checkpoints import session_window

    item = {"listing_date": "2026-04-10"}
    for checkpoint, moment, expected in [
        ("pre_open", "2026-04-06T03:00:00Z", True),
        ("day_1_close", "2026-04-06T05:00:00Z", False),
        ("day_2_close", "2026-04-08T12:00:00Z", True),
        ("final_subscription", "2026-04-09T06:00:00Z", False),
    ]:
        schedule = decision(checkpoint, moment)
        at = datetime.fromisoformat(moment)
        assert session_window(schedule, at, item["listing_date"])[0] == expected
        assert tracking.in_window(item, checkpoint, at, schedule) == expected


def test_partial_calendar_keeps_last_full_issue_and_as_of(db):
    class Source:
        calendar_source = "structured fixture"
        calendar_warning = None

        def fetch_active_ipo_schedule(self):
            return [dict(ITEM, name="Partial Name", price_band_high=None)] if self.calendar_warning else [ITEM]

    source = Source()
    first = operations.refresh_calendar(db, fetcher=source, instant=AT)
    source.calendar_warning = "One part of the feed failed"
    partial = operations.refresh_calendar(db, force=True, fetcher=source, instant=AT + timedelta(minutes=6))
    assert partial["state"] == "partial"
    assert partial["as_of"] == first["as_of"]
    assert json.loads(db.execute("SELECT data FROM ipos WHERE id=?", (KEY,)).fetchone()[0])["price_band_high"] == 100
    assert db.execute("SELECT COUNT(*) FROM calendar_observations").fetchone()[0] == 2


def test_partial_calendar_preserves_final_opportunity(db):
    from ipo_intel.observation_jobs import coverage_report

    class Feed:
        calendar_warning = None
        row = ITEM

        def fetch_active_ipo_schedule(self):
            return [self.row]

    feed = Feed()
    operations.refresh_calendar(db, fetcher=feed, instant=AT)
    later = AT + timedelta(hours=1)
    before = coverage_report(db, later)
    feed.calendar_warning = "Partial feed"
    feed.row = dict(ITEM, listing_date=None, source_status="withdrawn")
    operations.refresh_calendar(db, force=True, fetcher=feed, instant=AT + timedelta(minutes=10))
    after = coverage_report(db, later)
    assert before["opportunities"] == after["opportunities"]
    assert after["opportunity_counts"]["final_subscription"]["eligible"] == 1
    assert operations.tracked_issues(db, later)[0]["listing_date"] == ITEM["listing_date"]


def test_frozen_decision_inputs_survive_later_offer_revision(db):
    from ipo_intel.collection_evidence import checkpoint_inputs, freeze_decision

    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="exchange",
                                           sub_retail="0", **CONFIRMATION), AT)
    item = dict(ITEM, issue_id=KEY)
    decision, _, state = checkpoint_inputs(db, item, cp, AT)
    assert state == "ready"
    freeze_decision(db, decision)
    later = AT + timedelta(minutes=1)
    import_evidence(db, dict(schema_version=1, observations=[dict(
        issue_id=KEY, feature="price_band_high", basis="published_upper_band", value=103,
        source="exchange", revision="correction", published_at=later.isoformat(),
        observed_at=later.isoformat(),
    )]), later)
    _, features, state = checkpoint_inputs(db, item, cp, later)
    assert state == "ready"
    assert features["price_band_high"]["value"] == 100


def test_schedule_ingestion_after_cutoff_rejected(db):
    from ipo_intel.checkpoints import session_window
    from ipo_intel.collection_evidence import schedule_at

    schedule = schedule_at(db, KEY, AT)
    decision = dict(schedule, checkpoint="final_subscription")
    assert session_window(decision, AT, ITEM["listing_date"])[0]
    decision["ingested_at"] = (AT + timedelta(microseconds=1)).isoformat()
    assert not session_window(decision, AT, ITEM["listing_date"])[0]


def test_calendar_expiry_preserves_final_confirmation_and_settlement(db):
    class Empty:
        def fetch_active_ipo_schedule(self):
            return []

    response = operations.refresh_calendar(db, fetcher=Empty(), instant=AT)
    assert response["state"] == "live" and response["items"] == []
    cp = "final_subscription"
    row = dict(issue_id=KEY, checkpoint=cp, source="exchange", sub_retail=0, **CONFIRMATION)
    assert tracking.confirm_subscription(db, row, AT) == 1
    assert any(r["job"] == cp and r["eligible_checkpoint"] for r in plan_jobs(db, AT))
    listing = AT + timedelta(days=6)
    assert any(r["job"] == "outcome" for r in plan_jobs(db, listing))
    result = tracking.record_outcome(db, dict(issue_id=KEY, listing_date="2026-12-30",
                                     final_issue_price=98, nse_open=120, outcome_source="exchange"), listing)
    assert result["listing_open_gain_rupees"] == 22


def test_reconciliation_counts_missed_windows_and_no_model(db, monkeypatch):
    from ipo_intel.observation_jobs import coverage_report, reconcile_expectations

    amended_close = AT + timedelta(hours=5)
    import_evidence(db, dict(schema_version=1, schedules=[dict(
        issue_id=KEY, source="exchange", revision="extended", listing_date=ITEM["listing_date"],
        published_at=AT.isoformat(), observed_at=AT.isoformat(),
        bid_open="2026-12-22T04:30:00Z",
        session_opens=["2026-12-22T04:30:00Z", "2026-12-23T04:30:00Z", "2026-12-24T04:30:00Z"],
        session_closes=["2026-12-22T11:30:00Z", "2026-12-23T11:30:00Z", amended_close.isoformat()],
    )]), AT)
    item = dict(ITEM, issue_id=KEY)
    for slot in range(6):
        operations.save_subscription(db, item, {"sub_retail": 0}, AT + timedelta(minutes=30 * slot), "fixture")
    # Restart after all ten windows closed, with no runner attempts for the last four.
    later = amended_close + timedelta(minutes=1)
    for _ in range(2):
        reconcile_expectations(db, later)
    report = coverage_report(db, later)
    assert report["opportunity_counts"]["subscriptions"] == {
        "eligible": 10, "received": 6, "missed": 4, "coverage": 0.6,
    }
    assert report["opportunity_counts"]["final_subscription"]["coverage"] == 0
    assert len(report["opportunities"]) == 11


def test_source_report_distinguishes_decreases_missing_and_zero(db):
    from ipo_intel.observation_jobs import daily_source_quality

    item = dict(ITEM, issue_id=KEY)
    operations.save_subscription(db, item, {"sub_retail": 5.2, "sub_qib": 0}, AT, "fixture")
    operations.save_subscription(db, item, {"sub_retail": 4.9, "sub_nii": 0},
                                 AT + timedelta(days=1), "fixture")
    report = daily_source_quality(db, [], (AT + timedelta(days=1)).date())
    assert {(e["field"], e["reason"]) for e in report["subscription_anomalies"]} == {
        ("sub_retail", "decrease"), ("sub_qib", "possible_retraction"),
    }
    assert report["sources"][0]["fields"]["sub_nii"] == {"received": 1, "missing": 0}
    assert report == daily_source_quality(db, [], (AT + timedelta(days=1)).date())


def test_forecast_references_frozen_decision_and_requires_model_at_cutoff(db, monkeypatch):
    from ipo_intel.collection_evidence import checkpoint_inputs, freeze_decision

    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="exchange",
                                           sub_retail=1, **CONFIRMATION), AT)
    decision, _, _ = checkpoint_inputs(db, dict(ITEM, issue_id=KEY), cp, AT)
    freeze_decision(db, decision)
    model = dict(artifact_id="fixture", cutoff=5000, feature_contract="fixture")
    monkeypatch.setattr(tracking, "load_models", lambda: model)
    monkeypatch.setattr(tracking, "predict_one", lambda models, values: dict(tier="small", q10=0, q50=5, q90=10))
    later = AT + timedelta(seconds=1)
    assert tracking.record_predictions(db, cp, later)[KEY] == "Model availability at cutoff unproven"
    model["available_at"] = AT.isoformat()
    assert tracking.record_predictions(db, cp, later)[KEY] == "Recorded"
    payload, at = db.execute("SELECT payload,forecasted_at FROM predictions").fetchone()
    assert json.loads(payload)["decision_digest"] == decision["decision_digest"]
    assert json.loads(payload)["provenance"] == decision["features"]
    assert datetime.fromisoformat(at) == later


@pytest.mark.parametrize("strategy", ["incremental", "hourly", "duplicate", "backup_restore"])
def test_shortened_schedule_replays_identically(db, strategy):
    import sqlite3

    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report, reconcile_expectations

    def amend(connection, minutes, hours):
        at = AT + timedelta(minutes=minutes)
        schedule = schedule_at(connection, KEY, AT)
        schedule.update(revision=f"amendment-{minutes}", published_at=at.isoformat(),
                        observed_at=at.isoformat())
        schedule["session_closes"][-1] = (AT + timedelta(hours=hours)).isoformat()
        import_evidence(connection, dict(schema_version=1, schedules=[schedule]), at)

    amend(db, 1, 4)
    with sqlite3.connect(":memory:") as clean:
        db.backup(clean)
        reconcile_expectations(db, AT + timedelta(minutes=2))
        if strategy == "backup_restore":
            with sqlite3.connect(":memory:") as backup:
                db.backup(backup)
                backup.backup(db)
        as_of = AT + timedelta(hours=5)
        for connection in (db, clean):
            amend(connection, 10, 2)
            if connection is db and strategy == "duplicate":
                amend(connection, 10, 2)
            if connection is db and strategy == "hourly":
                for hour in range(1, 5):
                    reconcile_expectations(connection, AT + timedelta(hours=hour))
            reconcile_expectations(connection, as_of)
        actual = coverage_report(db, as_of)
        assert actual == coverage_report(clean, as_of)
        assert actual["opportunity_counts"]["subscriptions"]["eligible"] == 4
        assert actual["opportunity_counts"]["final_subscription"]["eligible"] == 1
        transitions = """SELECT issue_id,effective_at,job,event_at,prior_revision,replacement_revision,reason
                         FROM opportunity_transitions ORDER BY 1,2,3,4,5,7"""
        expected = clean.execute(transitions).fetchall()
        assert expected
        assert db.execute(transitions).fetchall() == expected



def test_extended_final_cannot_reuse_original_decision(db, monkeypatch):
    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report, reconcile_expectations

    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="exchange",
                                           sub_retail=1, **CONFIRMATION), AT)
    monkeypatch.setattr(tracking, "load_models", lambda: dict(
        available_at=AT.isoformat(), artifact_id="fixture", cutoff=5000, feature_contract="fixture"))
    monkeypatch.setattr(tracking, "predict_one", lambda *args: dict(tier="small", q10=0, q50=1, q90=2))
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Recorded"
    original = db.execute("SELECT payload FROM predictions").fetchone()[0]
    revision = AT + timedelta(minutes=1)
    close = AT + timedelta(hours=1)
    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="extended", published_at=revision.isoformat(), observed_at=revision.isoformat())
    schedule["session_closes"][-1] = close.isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), revision)
    plan = plan_jobs(db, close)
    assert not any(row["job"] == cp and row["status"] == "done" for row in plan)
    reconcile_expectations(db, close)
    assert coverage_report(db, close)["opportunity_counts"][cp]["coverage"] == 0
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="exchange",
                                           sub_retail=2, revision="new-final", published_at=close.isoformat()), close)
    assert tracking.record_predictions(db, cp, close)[KEY] != "Recorded"
    assert db.execute("SELECT payload FROM predictions").fetchone()[0] == original
    assert len(export_evidence(db)["decisions"]) == 1
    assert len(export_evidence(db)["historical_decisions"]) == 1


def test_immediate_forecast_rejects_future_model_and_unknown_decision(db, monkeypatch):
    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="exchange",
                                           sub_retail=1, **CONFIRMATION), AT)
    monkeypatch.setattr(tracking, "load_models", lambda: dict(
        available_at=(AT + timedelta(days=2)).isoformat(),
        artifact_id="future", cutoff=5000, feature_contract="fixture"))
    monkeypatch.setattr(tracking, "predict_one", lambda *args: dict(tier="small", q10=0, q50=1, q90=2))
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Model availability at cutoff unproven"
    evidence = export_evidence(db)
    evidence["decisions"][0].update(decision_schema_version=99, decision_digest="invalid")
    tracking.record_outcome(db, dict(issue_id=KEY, listing_date="2026-12-30", outcome_source="exchange",
                                     final_issue_price=98, nse_open=120), AT + timedelta(days=6))
    assert not build_dataset(db, evidence, "fixture")["timestamp_verified_historical"]["rows"]


def test_fallback_to_provider_identity_is_reviewed_and_resolved(db):
    class CalendarFeed:
        def fetch_active_ipo_schedule(self):
            return [self.row]

    feed = CalendarFeed()
    feed.row = dict(ITEM, name="Fictional Alias", source_id=None, detail_url=None)
    fallback = operations.calendar.identity(feed.row)
    operations.refresh_calendar(db, fetcher=feed, instant=AT)
    feed.row.update(source_id="567", detail_url="https://www.chittorgarh.com/ipo/fictional-alias/567/")
    later = AT + timedelta(minutes=10)
    operations.refresh_calendar(db, force=True, fetcher=feed, instant=later)
    pending = [item["issue_id"] for item in operations.tracked_issues(db)]
    assert fallback in pending and "chittorgarh:567" not in pending
    assert operations.identity_review(db)[0]["candidate_issue_ids"] == [fallback]
    operations.resolve_identity(db, "chittorgarh:567", fallback, "official notice", "Same offer", later)
    assert operations.tracked_issue(db, "chittorgarh:567")["issue_id"] == fallback
    assert db.execute("SELECT COUNT(*) FROM calendar_observations").fetchone()[0] == 2
    assert len([row for row in plan_jobs(db, AT + timedelta(days=6))
                if row["job"] == "outcome" and row["issue_id"] in (fallback, "chittorgarh:567")]) == 1


def test_final_opportunity_and_activity_use_close_and_actual_dates(db, monkeypatch):
    from ipo_intel.observation_jobs import coverage_report

    cp = "final_subscription"
    later = AT + timedelta(days=1)
    monkeypatch.setattr(tracking, "load_models", lambda: None)
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="exchange",
                                           sub_retail=1, **CONFIRMATION), later)
    tracking.record_predictions(db, cp, later)
    before = coverage_report(db, AT, AT.date(), AT.date())
    assert before["opportunity_counts"][cp]["ready"] == 0
    after = coverage_report(db, later, AT.date(), AT.date())
    assert after["opportunity_counts"][cp]["ready"] == 1
    activity = coverage_report(db, later, later.date(), later.date(), date_basis="activity")
    assert any(row["job"] == "decision" for row in activity["activity"])
    assert not coverage_report(db, later, later.date(), later.date())["opportunities"]


@pytest.mark.parametrize("first_json", [False, True])
def test_subscription_conflict_policy_agrees_between_csv_and_json(db, first_json):
    from ipo_intel.collection_evidence import checkpoint_inputs

    cp = "final_subscription"
    base = dict(issue_id=KEY, checkpoint=cp, source="exchange", revision="original",
                published_at=AT.isoformat())

    def write(use_json, value, at, revision, **flags):
        row = dict(base, revision=revision, published_at=at.isoformat())
        if use_json:
            evidence = dict(row, feature="sub_retail", value=value, basis="confirmed_subscription",
                            session_close=AT.isoformat(), observed_at=at.isoformat())
            return import_evidence(db, dict(schema_version=1, observations=[evidence]), at, **flags)
        return tracking.confirm_subscription(db, dict(row, sub_retail=value), at, **flags)

    write(first_json, 1, AT, "original")
    later = AT + timedelta(minutes=2)
    with pytest.raises(ValueError, match="Conflicting"):
        write(not first_json, 9, later, "correction")
    assert db.execute("SELECT COUNT(*) FROM collection_evidence WHERE kind='confirmation_review'").fetchone()[0] == 1
    assert checkpoint_inputs(db, dict(ITEM, issue_id=KEY), cp, later)[1]["sub_retail"]["value"] == 1
    write(not first_json, 9, later, "correction", correct=True, reason="Revised exchange notice")
    assert checkpoint_inputs(db, dict(ITEM, issue_id=KEY), cp, later)[1]["sub_retail"]["value"] == 9


def test_quality_counts_field_missing_even_in_absent_windows(db):
    from ipo_intel.observation_jobs import coverage_report, daily_source_quality

    close = AT + timedelta(hours=5)
    from ipo_intel.collection_evidence import schedule_at
    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="extended", published_at=AT.isoformat(), observed_at=AT.isoformat())
    schedule["session_closes"][-1] = close.isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), AT)
    for index in range(8):
        fields = dict(sub_overall=0, sub_retail=1)
        if index < 7:
            fields["sub_qib"] = 2
        if index < 6:
            fields["sub_nii"] = 3
        operations.save_subscription(db, dict(ITEM, issue_id=KEY), fields,
                                     AT + timedelta(minutes=30 * index), ITEM["detail_url"])
    at = close + timedelta(minutes=1)
    report = coverage_report(db, at)
    quality = daily_source_quality(db, report["opportunities"], at=at)
    fields = next(row["expected_fields"] for row in quality["sources"]
                  if row["job"] == "subscriptions" and row["expected"])
    assert {key: row["received"] for key, row in fields.items()} == dict(
        sub_overall=8, sub_qib=7, sub_nii=6, sub_retail=8)
    assert {key: row["missing"] for key, row in fields.items()} == dict(
        sub_overall=2, sub_qib=3, sub_nii=4, sub_retail=2)


def test_expectation_insert_and_supersession_roll_back_together(db):
    from ipo_intel.observation_jobs import reconcile_expectations

    db.execute("INSERT INTO observation_expectations VALUES (?,?,?,?,?,?,?,?,?)", (
        KEY, "subscriptions", "old-window", "old-schedule", "start", "stop", operations.stamp(AT),
        operations.stamp(AT), "verified"))
    db.execute("""CREATE TRIGGER fail_expectation_retirement BEFORE INSERT ON expectation_supersessions
                  BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
    import sqlite3

    with pytest.raises(sqlite3.IntegrityError, match="fixture failure"):
        reconcile_expectations(db, AT)
    assert db.execute("SELECT window_key FROM observation_expectations").fetchall() == [("old-window",)]
    db.execute("DROP TRIGGER fail_expectation_retirement")
    reconcile_expectations(db, AT)
    assert db.execute("SELECT COUNT(*) FROM expectation_supersessions").fetchone()[0] == 1


def test_later_eligible_reading_can_follow_a_reading_outside_the_window(db):
    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report

    item = dict(ITEM, issue_id=KEY)
    operations.save_subscription(db, item, {"sub_overall": 8}, AT, "fixture")
    at = AT + timedelta(minutes=10)
    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="extended", published_at=at.isoformat(), observed_at=at.isoformat())
    schedule["session_closes"][-1] = (AT + timedelta(minutes=30)).isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), at)
    assert coverage_report(db, AT + timedelta(minutes=31))["opportunity_counts"]["subscriptions"]["received"] == 0
    operations.save_subscription(db, item, {"sub_overall": 0}, at, "fixture")
    report = coverage_report(db, AT + timedelta(minutes=31))
    assert report["opportunity_counts"]["subscriptions"]["received"] == 1
    assert next(row for row in report["opportunities"] if row["job"] == "subscriptions")["observed_fields"] == {
        "sub_overall": 0,
    }


def test_alternating_provider_and_fallback_identity(db):
    class Feed:
        def fetch_active_ipo_schedule(self):
            return [self.row]

    feed = Feed()
    fallback = dict(ITEM, name="Alternating IPO", source_id=None, detail_url=None)
    provider = dict(fallback, source_id="567",
                    detail_url="https://www.chittorgarh.com/ipo/alternating-ipo/567/")
    key = operations.calendar.identity(fallback)
    for n in range(10):
        feed.row = provider if n % 2 else fallback
        at = AT + timedelta(minutes=10 * n)
        operations.refresh_calendar(db, force=True, fetcher=feed, instant=at)
        assert {item["issue_id"] for item in operations.tracked_issues(db, at)} == {KEY, key}
    assert [row["issue_id"] for row in operations.identity_review(db)] == ["chittorgarh:567"]


def test_conflicting_provider_identifiers_require_review(db):
    class Feed:
        def fetch_active_ipo_schedule(self):
            return [dict(ITEM, source_id="567")]

    operations.refresh_calendar(db, force=True, fetcher=Feed(), instant=AT)
    assert operations.canonical_issue(db, "chittorgarh:567") == "chittorgarh:567"
    assert operations.identity_review(db)[0]["candidate_issue_ids"] == [KEY]
    assert operations.tracked_issue(db, KEY)


def test_unverified_forecast_is_preserved_outside_accuracy(db):
    db.execute("INSERT INTO predictions VALUES(?,?,?,?,?,?,?,?,?)",
               ("old", KEY, "scheduled", AT.isoformat(), "final_subscription", "test",
                "abc", "small", json.dumps(dict(ITEM, q10=1, q50=5, q90=10))))
    at = AT + timedelta(days=6)
    tracking.record_outcome(db, dict(issue_id=KEY, listing_date=ITEM["listing_date"],
                                   final_issue_price=98, nse_open=120, outcome_source="fixture"), at)
    report = tracking.evaluate(db, as_of=at)
    assert report["records"] == report["summary"] == []
    assert report["exclusions"] == {"missing_decision_digest": 1}
    assert db.execute("SELECT forecast_id FROM predictions").fetchall() == [("old",)]


def test_confirmation_batch_reports_all_errors_and_rolls_back(db):
    from ipo_intel.collection_evidence import EvidenceBatchError

    row = dict(issue_id=KEY, checkpoint="final_subscription", source="exchange",
               sub_retail=1, **CONFIRMATION)
    tracking.confirm_subscription(db, row, AT)
    at = AT + timedelta(minutes=5)
    rows = [dict(row, sub_nii=2), dict(row, sub_retail=9), dict(row, sub_retail=-1),
            dict(row, sub_retail=8)]
    for _ in range(2):
        with pytest.raises(EvidenceBatchError) as error:
            tracking.confirm_subscriptions(db, rows, at)
        assert [row["status"] for row in error.value.rows] == [
            "rolled_back", "conflict", "invalid", "conflict"]
    assert db.execute("SELECT COUNT(*) FROM collection_evidence WHERE kind='confirmation_review'").fetchone()[0] == 2
    assert db.execute("SELECT COUNT(*) FROM collection_evidence WHERE kind='observation'").fetchone()[0] == 3


def test_legacy_auto_merge_of_conflicting_ids_requires_review(db):
    other = "chittorgarh:567"
    db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (other, json.dumps(dict(ITEM, source_id="567")),
                                                    operations.stamp(AT)))
    row = (other, KEY, operations.stamp(AT), "fixture", "Exact validated detail URL")
    db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)", row)
    assert operations.canonical_issue(db, other) == other
    assert operations.identity_review(db)[0]["status"] == "pending"
    later = AT + timedelta(hours=1)
    operations.resolve_identity(db, other, other, "exchange notice", "Separate offer", later)
    assert operations.identity_review(db)[0]["status"] == "resolved"
    assert db.execute("SELECT * FROM identity_resolutions").fetchone() == row


class ClosureFeed:
    calendar_warning = None

    def fetch_active_ipo_schedule(self):
        return self.rows


def test_partial_discovery_cannot_establish_duplicate_identity(db):
    feed = ClosureFeed()
    fallback = dict(ITEM, name="New offer", source_id=None, detail_url=None)
    provider = dict(fallback, source_id="567", detail_url="https://www.chittorgarh.com/ipo/new/567/")
    feed.rows = [ITEM, fallback]
    operations.refresh_calendar(db, fetcher=feed, instant=AT)
    feed.rows = [ITEM, provider]
    for minutes, warning in [(10, "Partial"), (20, None)]:
        feed.calendar_warning = warning
        at = AT + timedelta(minutes=minutes)
        operations.refresh_calendar(db, force=True, fetcher=feed, instant=at)
        assert {item["issue_id"] for item in operations.tracked_issues(db, at)} == {
            KEY, operations.calendar.identity(fallback)}
    assert operations.identity_review(db)[0]["issue_id"] == "chittorgarh:567"


def test_known_identity_keeps_trusted_url_on_conflict(db):
    feed = ClosureFeed()
    feed.rows = [dict(ITEM, detail_url="https://www.chittorgarh.com/ipo/other/567/")]
    result = operations.refresh_calendar(db, fetcher=feed, instant=AT + timedelta(minutes=10))
    assert result["items"][0]["detail_url"] == ITEM["detail_url"]
    assert result["items"][0]["calendar_review_required"]


def test_equivalent_refresh_retains_original_discovery(db, monkeypatch):
    from ipo_intel.observation_jobs import coverage_report

    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="notice",
                                           sub_retail=2, **CONFIRMATION), AT)
    monkeypatch.setattr(tracking, "load_models", lambda: dict(
        available_at=AT.isoformat(), artifact_id="fixture", cutoff=5000, feature_contract="fixture"))
    monkeypatch.setattr(tracking, "predict_one", lambda *args: dict(tier="small", q10=0, q50=1, q90=2))
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Recorded"
    before = coverage_report(db, AT)["opportunities"]
    assert before
    feed = ClosureFeed()
    feed.rows = [ITEM]
    operations.refresh_calendar(db, fetcher=feed, instant=AT + timedelta(hours=1))
    assert coverage_report(db, AT)["opportunities"] == before
    assert coverage_report(db, AT + timedelta(hours=2))["opportunities"][0]["window_start"] == before[0]["window_start"]

    later = AT + timedelta(hours=2)
    assert len(tracking.evaluate(db, as_of=later)["records"]) == 1
    assert len(export_evidence(db, later)["decisions"]) == 1
    assert coverage_report(db, later)["evaluation_counts"]["forecasts"] == 1


def test_legacy_alias_without_ipo_row_can_be_resolved(db):
    alias = "chittorgarh:567"
    db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
               (alias, KEY, operations.stamp(AT), "fixture", "Exact validated detail URL"))
    assert operations.resolve_identity(db, alias, KEY, "notice", "Confirmed same issue", AT) == KEY
    assert operations.canonical_issue(db, alias) == KEY
    assert not db.execute("SELECT 1 FROM ipos WHERE id=?", (alias,)).fetchone()


def test_future_partial_calendar_cannot_change_financial_window(db):
    item = dict(ITEM, issue_id=KEY)
    db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?)",
               (KEY, operations.stamp(AT), "fixture", json.dumps(dict.fromkeys(operations.CORE_FINANCIALS, 1))))
    assert operations.financial_refresh_window(db, item, AT) is None
    operations.save_calendar_observation(db, KEY, AT + timedelta(hours=1), "fixture", "{}", "partial")
    assert operations.financial_refresh_window(db, item, AT) is None


def test_simultaneous_calendar_conflict_keeps_trusted_state_until_review(db):
    from ipo_intel.observation_jobs import coverage_report

    feed = ClosureFeed()
    feed.rows = [ITEM, dict(ITEM, listing_date="2027-01-01")]
    at = AT + timedelta(minutes=10)
    result = operations.refresh_calendar(db, fetcher=feed, instant=at)
    assert result["items"][0]["listing_date"] == ITEM["listing_date"]
    assert result["items"][0]["calendar_review_required"]
    assert {row["job"] for row in plan_jobs(db, at) if row["issue_id"] == KEY} == {"calendar_review"}
    assert not coverage_report(db, at)["opportunities"]
    assert len(operations.calendar_review(db, at)) == 2
    later = at + timedelta(minutes=1)
    operations.resolve_calendar(db, KEY, "retain", "notice", "Confirmed original date", later)
    assert not operations.calendar_review(db, later)
    assert len(operations.calendar_review(db, at)) == 2
    assert coverage_report(db, later)["opportunity_counts"]["final_subscription"]["eligible"] == 1


def test_conflicting_alias_outcomes_remain_pending_until_reviewed(db):
    from ipo_intel.observation_jobs import coverage_report

    alias = "chittorgarh:567"
    db.execute("INSERT INTO ipos VALUES (?,?,?,0)", (alias, json.dumps(ITEM), operations.stamp(AT)))
    at = AT + timedelta(days=6)
    outcome = dict(issue_id=KEY, listing_date=ITEM["listing_date"], final_issue_price=98,
                   nse_open=120, outcome_source="NSE notice")
    tracking.record_outcome(db, outcome, at)
    tracking.record_outcome(db, dict(outcome, issue_id=alias, nse_open=124), at)
    db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
               (alias, KEY, operations.stamp(at), "notice", "Same IPO"))
    assert operations.settlement_at(db, KEY, at)[1] == "conflicting_alias_outcomes"
    assert coverage_report(db, at)["outcomes"][0]["status"] == "conflicting_alias_outcomes"
    later = at + timedelta(minutes=1)
    tracking.record_outcome(db, outcome, later, correct=True)
    assert operations.settlement_at(db, KEY, later)[1] == "verified"
    tracking.record_outcome(db, dict(outcome, nse_open=121), later, correct=True)
    assert operations.settlement_at(db, KEY, later)[1] == "verified"
    assert operations.settlement_at(db, KEY, at)[1] == "conflicting_alias_outcomes"
    assert db.execute("SELECT COUNT(*) FROM listing_outcomes").fetchone()[0] == 4


@pytest.mark.parametrize("entry_point", ["csv", "json"])
def test_confirmation_and_reconciliation_roll_back_together(db, entry_point):
    import sqlite3

    row = dict(issue_id=KEY, checkpoint="final_subscription", source="notice",
               sub_retail=2, **CONFIRMATION)

    def fail(connection, at):
        assert connection.execute("SELECT COUNT(*) FROM collection_evidence").fetchone()[0] == 4
        raise sqlite3.IntegrityError("Injected projection failure")

    def apply(reconcile):
        if entry_point == "csv":
            return tracking.confirm_subscriptions(db, [row], AT, reconcile=reconcile)
        observation = {key: value for key, value in row.items() if key != "sub_retail"}
        observation.update(observed_at=AT.isoformat(), session_close=AT.isoformat(), value=2,
                           basis="confirmed_subscription", feature="sub_retail")
        return import_evidence(db, dict(schema_version=1, observations=[observation]), AT,
                               reconcile=reconcile)

    with pytest.raises(sqlite3.IntegrityError, match="Injected projection failure"):
        apply(fail)
    assert db.execute("SELECT COUNT(*) FROM collection_evidence").fetchone()[0] == 3
    assert not db.execute("SELECT 1 FROM subscription_snapshots").fetchone()
    apply(None)
    assert db.execute("SELECT COUNT(*) FROM collection_evidence").fetchone()[0] == 4


REPLAY_SCENARIOS = (
    "unchanged", "extended", "shortened", "extension_shortening", "reversion",
    "suspension", "withdrawal", "partial", "identity_alternation", "identity_mapping",
    "confirmation_correction", "settlement_correction",
)
REPLAY_STRATEGIES = ("final_only", "per_event", "hourly", "daily", "restart", "duplicate", "restore", "failure_retry")


@pytest.mark.parametrize("scenario", REPLAY_SCENARIOS)
@pytest.mark.parametrize("strategy", REPLAY_STRATEGIES)
def test_observation_replay_matrix(db, tmp_path, scenario, strategy):
    import sqlite3

    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report, reconcile_expectations

    def events():
        def refresh(connection, at, rows, warning=None):
            feed = ClosureFeed()
            feed.rows, feed.calendar_warning = rows, warning
            operations.refresh_calendar(connection, force=True, fetcher=feed, instant=at)

        def amend(connection, at, hours):
            schedule = schedule_at(connection, KEY, AT)
            schedule.update(revision=at.isoformat(), published_at=at.isoformat(), observed_at=at.isoformat())
            schedule["session_closes"][-1] = (AT + timedelta(hours=hours)).isoformat()
            import_evidence(connection, dict(schema_version=1, schedules=[schedule]), at)

        if scenario in {"unchanged", "extended", "shortened", "extension_shortening", "reversion"}:
            yield AT, lambda c, t: refresh(c, t, [ITEM])
            revisions = {"unchanged": (), "extended": (4,), "shortened": (4, 1),
                         "extension_shortening": (4, 2), "reversion": (4, 2, 4)}
            for index, hours in enumerate(revisions[scenario], 1):
                yield AT + timedelta(minutes=10 * index), lambda c, t, hours=hours: amend(c, t, hours)
        elif scenario in {"suspension", "withdrawal", "partial"}:
            yield AT + timedelta(minutes=1), lambda c, t: amend(c, t, 3)
            state = {"suspension": "suspended", "withdrawal": "withdrawn", "partial": "withdrawn"}[scenario]
            yield AT + timedelta(minutes=10), lambda c, t: refresh(
                c, t, [dict(ITEM, source_status=state)], "partial" if scenario == "partial" else None
            )
            if scenario == "suspension":
                yield AT + timedelta(minutes=20), lambda c, t: refresh(c, t, [ITEM])
        elif scenario in {"identity_alternation", "identity_mapping"}:
            fallback = dict(ITEM, name="Alternate", source_id=None, detail_url=None)
            provider = dict(fallback, source_id="567", detail_url="https://www.chittorgarh.com/ipo/alternate/567/")
            yield AT, lambda c, t: refresh(c, t, [ITEM, fallback])
            yield AT + timedelta(minutes=10), lambda c, t: refresh(c, t, [ITEM, provider], "partial")
            yield AT + timedelta(minutes=20), lambda c, t: refresh(c, t, [ITEM, provider])
            if scenario == "identity_mapping":
                def resolve(c, t):
                    operations.resolve_identity(c, "chittorgarh:567", operations.calendar.identity(fallback),
                                                "notice", "Same IPO", t)
                    c.commit()
                yield AT + timedelta(minutes=30), resolve
            else:
                yield AT + timedelta(minutes=30), lambda c, t: refresh(c, t, [ITEM, fallback])
        elif scenario == "confirmation_correction":
            base = dict(issue_id=KEY, checkpoint="final_subscription", source="notice")
            yield AT, lambda c, t: tracking.confirm_subscription(c, dict(base, sub_retail=1, **CONFIRMATION), t)
            yield AT + timedelta(minutes=10), lambda c, t: tracking.confirm_subscription(
                c, dict(base, sub_retail=2, revision="corrected", published_at=t.isoformat()),
                t, correct=True, reason="Fixture notice")
        else:
            base = dict(issue_id=KEY, listing_date=ITEM["listing_date"], final_issue_price=98, outcome_source="NSE")
            yield AT + timedelta(days=6), lambda c, t: tracking.record_outcome(c, dict(base, nse_open=120), t)
            yield AT + timedelta(days=7), lambda c, t: tracking.record_outcome(c, dict(base, nse_open=121), t, correct=True)

    end = AT + timedelta(days=8)
    script = list(events())

    def replay(mode, filename):
        path = tmp_path / filename
        connection = sqlite3.connect(path)
        db.backup(connection)
        interval = timedelta(days=1) if mode == "daily" else timedelta(hours=1)
        tick = AT
        for index, (at, apply) in enumerate(script):
            if mode in {"hourly", "daily"}:
                while tick < at:
                    reconcile_expectations(connection, tick)
                    tick += interval
            apply(connection, at)
            if mode == "duplicate":
                apply(connection, at)
            if mode == "restart":
                connection.commit()
                connection.close()
                connection = sqlite3.connect(path)
            if mode == "restore" and index == 0:
                restored = sqlite3.connect(tmp_path / (filename + ".restored"))
                connection.backup(restored)
                connection.close()
                connection = restored
            if mode in {"per_event", "restart", "duplicate", "restore", "failure_retry"}:
                if mode == "failure_retry" and index == 0:
                    connection.execute("""CREATE TEMP TRIGGER fail_replay BEFORE INSERT ON observation_expectations
                                          BEGIN SELECT RAISE(ABORT, 'fixture interrupted'); END""")
                    prior = connection.execute("SELECT COUNT(*) FROM opportunity_transitions").fetchone()
                    with pytest.raises(sqlite3.IntegrityError, match="fixture interrupted"):
                        reconcile_expectations(connection, at)
                    assert connection.execute("SELECT COUNT(*) FROM opportunity_transitions").fetchone() == prior
                    assert not connection.execute("SELECT 1 FROM opportunity_transition_evidence").fetchall()
                    connection.execute("DROP TRIGGER fail_replay")
                reconcile_expectations(connection, at)
        if mode in {"hourly", "daily"}:
            while tick < end:
                reconcile_expectations(connection, tick)
                tick += interval
        reconcile_expectations(connection, end)
        report = coverage_report(connection, end)
        transitions = connection.execute("""
            SELECT issue_id,effective_at,job,event_at,prior_revision,replacement_revision,reason
            FROM opportunity_transitions ORDER BY 1,2,3,4,5,7""").fetchall()
        links = connection.execute("""SELECT issue_id,known_at,job,event_at,prior_revision,replacement_event_at,
            replacement_revision,reason,source_evidence FROM opportunity_transition_evidence
            ORDER BY 1,2,3,4,5,8""").fetchall()
        result = report, transitions, export_evidence(connection, end), links, [
            (item["issue_id"], item.get("listing_date")) for item in operations.tracked_issues(connection, end)
        ]
        connection.close()
        return result

    actual = replay(strategy, "variant.db")
    assert actual == replay("final_only", "reference.db")
    if scenario == "extension_shortening":
        assert actual[0]["opportunity_counts"]["subscriptions"]["eligible"] == 4
    if scenario == "settlement_correction":
        assert actual[0]["outcome_counts"]["verified"] == 1
    if scenario.startswith("identity"):
        assert actual[0]["outcome_counts"]["due"] == 2  # Independent Company and Alternate.


def test_artifact_issuance_has_independent_denominator(db, monkeypatch):
    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="notice",
                                           sub_retail=2, **CONFIRMATION), AT)
    monkeypatch.setattr(tracking, "load_models", lambda: None)
    tracking.record_predictions(db, cp, AT)
    assert not tracking.evaluate(db, as_of=AT)["summary"]
    db.execute("INSERT INTO artifact_availability_evidence VALUES (?,?,?,?,?,?,?,?)",
               ("a", "fixture", "small", 5000, operations.stamp(AT), None,
                operations.stamp(AT), "synthetic dated inventory"))
    summary = tracking.evaluate(db, as_of=AT)["summary"][0]
    assert summary["eligible"] == 1 and summary["forecast_coverage"] == 0
    assert summary["settlement_coverage"] is None
    monkeypatch.setattr(tracking, "load_models", lambda: dict(
        artifact_id="a", cutoff=5000, available_at=AT.isoformat(), feature_contract="fixture"))
    monkeypatch.setattr(tracking, "predict_one", lambda *args: dict(tier="small", q10=0, q50=1, q90=2))
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Recorded"
    summary = tracking.evaluate(db, as_of=AT)["summary"][0]
    assert summary["eligible"] == 1 and summary["forecast_coverage"] == 1


def test_retrospective_schedule_dispute_preserves_previous_as_of(db):
    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report

    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="extended", published_at=AT.isoformat(), observed_at=AT.isoformat())
    schedule["session_closes"][-1] = (AT + timedelta(hours=2)).isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), AT)
    before = AT + timedelta(hours=3)
    original = coverage_report(db, before)
    assert original["opportunity_counts"]["subscriptions"]["eligible"] == 4
    after = before + timedelta(minutes=1)
    correction = dict(schedule, revision="retrospective", corrects_revision="extended",
                      effective_at=(AT + timedelta(hours=1)).isoformat(),
                      published_at=after.isoformat(), observed_at=after.isoformat())
    correction["session_closes"] = [*schedule["session_closes"][:-1],
                                     (AT + timedelta(hours=1)).isoformat()]
    import_evidence(db, dict(schema_version=1, schedules=[correction]), after)
    revised = coverage_report(db, after)
    assert revised["opportunity_counts"]["subscriptions"]["eligible"] == 2
    assert revised["opportunity_counts"]["subscriptions"]["disputed"] == 2
    assert coverage_report(db, before) == original


def test_dated_legacy_listing_requires_corroborating_evidence(db, monkeypatch):
    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report

    schedule = schedule_at(db, KEY, AT)
    schedule.pop("listing_date")
    schedule.update(revision="no-listing-date", published_at=AT.isoformat(), observed_at=AT.isoformat())
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), AT)
    assert operations.tracked_issue(db, KEY, AT)["listing_date"] == ITEM["listing_date"]
    original = coverage_report(db, AT)
    assert original["opportunities"][0]["basis"] == "unverified_legacy"
    assert original["opportunity_counts"]["final_subscription"]["coverage"] is None
    monkeypatch.setattr(tracking, "load_models", lambda: None)
    assert tracking.record_predictions(db, "final_subscription", AT)[KEY] == "Listing date evidence requires corroboration"
    feed = ClosureFeed()
    feed.rows = [ITEM]
    later = AT + timedelta(hours=1)
    operations.refresh_calendar(db, fetcher=feed, instant=later)
    assert coverage_report(db, AT) == original
    assert coverage_report(db, later)["opportunity_counts"]["final_subscription"]["eligible"] == 1


def test_legacy_identity_cycle_enters_review_without_crashing(db):
    alias = "chittorgarh:567"
    db.execute("INSERT INTO ipos VALUES (?,?,?,0)", (alias, json.dumps(dict(ITEM, source_id="567")),
                                                     operations.stamp(AT)))
    for first, second in ((alias, KEY), (KEY, alias)):
        db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
                   (first, second, operations.stamp(AT), "legacy", "Imported mapping"))
    assert {row["issue_id"] for row in operations.identity_review(db) if row["status"] == "pending"} == {KEY, alias}
    assert not operations.tracked_issues(db, AT)
    operations.resolve_identity(db, alias, alias, "notice", "Reviewed separate identity", AT + timedelta(minutes=1))
    assert operations.canonical_issue(db, alias) == alias
    assert db.execute("SELECT COUNT(*) FROM identity_resolutions").fetchone()[0] == 2


def test_failed_financial_attempt_counts_each_expected_field(db):
    from ipo_intel.observation_jobs import daily_source_quality

    earlier = AT - timedelta(days=1)
    db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?)",
               (KEY, operations.stamp(earlier), ITEM["detail_url"],
                json.dumps(dict.fromkeys(operations.CORE_FINANCIALS, 10))))
    operations.log(db, "financials", AT, ITEM["detail_url"], "Fixture outage", False, KEY)
    quality = daily_source_quality(db, [], AT.date(), AT.date(), at=AT)
    row, = (row for row in quality["sources"] if row["job"] == "financials")
    assert row["expected"] == row["failures"] == row["missing_windows"] == 1
    for field in operations.CORE_FINANCIALS:
        result = row["expected_fields"][field]
        assert result["expected"] == result["missing"] == 1
        assert result["received"] == result["invalid"] == 0
        assert result["last_trusted_at"] == operations.stamp(earlier)
        assert result["stale"]


def closure_refresh(db, minute, *rows):
    feed = ClosureFeed()
    feed.rows = list(rows)
    at = AT + timedelta(minutes=minute)
    operations.refresh_calendar(db, force=True, fetcher=feed, instant=at)
    return at


FALLBACK = dict(ITEM, source_id=None, detail_url=None)
NEW_DATE = dict(ITEM, listing_date="2027-01-01")


def test_reviewed_alias_cannot_replace_listing_date(db):
    closure_refresh(db, 0, ITEM, FALLBACK)
    alias = operations.calendar.identity(FALLBACK)
    operations.resolve_identity(db, alias, KEY, "notice", "Same IPO", AT + timedelta(minutes=1))
    at = closure_refresh(db, 10, dict(FALLBACK, listing_date=NEW_DATE["listing_date"]))
    item = operations.tracked_issue(db, alias, at)
    assert item["listing_date"] == ITEM["listing_date"]
    assert item["calendar_review_required"]
    assert operations.calendar_review(db, at)[0]["issue_id"] == KEY


def test_missing_listing_date_does_not_reset_authority(db):
    closure_refresh(db, 0, ITEM)
    missing = closure_refresh(db, 10, dict(ITEM, listing_date=None, issue_size_cr=410))
    at = closure_refresh(db, 20, NEW_DATE)
    item = operations.tracked_issue(db, KEY, missing)
    assert item["issue_size_cr"] == 410
    assert item["listing_date"] == ITEM["listing_date"]
    assert operations.tracked_issue(db, KEY, at)["calendar_review_required"]
    raw = db.execute("SELECT data FROM calendar_observations WHERE observed_at=?",
                     (operations.stamp(missing),)).fetchone()
    assert json.loads(raw[0])["listing_date"] is None


def test_disputed_listing_survives_omission_until_review(db):
    closure_refresh(db, 0, ITEM)
    closure_refresh(db, 10, NEW_DATE)
    at = closure_refresh(db, 20)
    assert operations.issues(db, at)[0]["calendar_review_required"]
    reviewed = at + timedelta(minutes=1)
    operations.resolve_calendar(db, KEY, "retain", "exchange", "Confirmed", reviewed)
    assert operations.issues(db, reviewed)[0]["listing_date"] == ITEM["listing_date"]
    assert operations.issues(db, at)[0]["calendar_review_required"]
    assert not operations.issues(db, closure_refresh(db, 30))


def test_first_conflict_becomes_visible_on_review(db):
    candidate = dict(ITEM, name="New", source_id="777", detail_url=None)
    at = closure_refresh(db, 0, candidate, dict(candidate, listing_date="2027-01-01"))
    review = operations.calendar_review(db, at)[0]
    later = at + timedelta(minutes=1)
    operations.resolve_calendar(db, review["issue_id"], review["revision"], "notice", "Confirmed", later)
    assert operations.issues(db, later)[0]["listing_date"] == review["evidence"]["listing_date"]
    assert not operations.issues(db, at)


def test_pending_identity_visibility_is_historical(db):
    closure_refresh(db, 0, ITEM)
    at = closure_refresh(db, 10, FALLBACK)
    before = operations.tracked_issue(db, KEY, at)
    assert before["visible"] and before["identity_review_required"]
    later = closure_refresh(db, 20, ITEM)
    assert operations.tracked_issue(db, KEY, at) == before
    assert not operations.tracked_issue(db, KEY, later).get("identity_review_required")


def test_provider_alias_compared_to_canonical_history(db):
    fallback = dict(FALLBACK, name="Alternate")
    provider = dict(fallback, source_id="567", detail_url="https://www.chittorgarh.com/ipo/alternate/567/")
    key = operations.calendar.identity(fallback)
    closure_refresh(db, 0, fallback)
    at = closure_refresh(db, 10, provider)
    operations.resolve_identity(db, "chittorgarh:567", key, "notice", "Same IPO", at)
    assert operations.tracked_issue(db, key, at)["visible"]
    same = closure_refresh(db, 20, provider, fallback)
    assert not operations.calendar_review(db, same)
    changed = closure_refresh(db, 30, dict(provider, listing_date="2027-01-01"))
    assert operations.tracked_issue(db, key, changed)["listing_date"] == ITEM["listing_date"]
    assert operations.calendar_review(db, changed)[0]["issue_id"] == key
    assert not operations.calendar_review(db, same)


def test_missing_date_does_not_promote_legacy_authority(db):
    at = closure_refresh(db, 10, dict(ITEM, listing_date=None))
    assert operations.tracked_issue(db, KEY, at)["listing_date_authority"] == "dated_legacy"
    assert operations.canonical_calendar_history(db, KEY, at)[-1][1]["listing_date_authority"] == "dated_legacy"


def test_ambiguous_live_name_cannot_bypass_review(db, monkeypatch):
    from ipo_intel import pipeline
    other = dict(ITEM, source_id="43", detail_url="https://www.chittorgarh.com/ipo/company/43/")
    closure_refresh(db, 0, ITEM, other)
    at = closure_refresh(db, 10, NEW_DATE, other)
    monkeypatch.setattr(operations.calendar, "now", lambda: at)
    calls = []
    def fetch(self, *args):
        calls.append(args)
        return {}
    for provider in (pipeline.ChittorgarhFetcher, pipeline.IPOWatchFetcher):
        monkeypatch.setattr(provider, "fetch", fetch)
    rep = pipeline.run("Company", scrape=True)
    assert not calls
    assert any("ambiguous" in warning.lower() for warning in rep["warnings"])
    pipeline.collect("Company", scrape=True, issue=operations.tracked_issue(db, "chittorgarh:43", at))
    assert calls == [("Company", other["detail_url"])]


def test_direct_collection_rechecks_stale_selection_and_unresolved_names(db, monkeypatch):
    from ipo_intel import pipeline

    closure_refresh(db, 0, ITEM)
    stale = operations.tracked_issue(db, KEY, AT)
    first = dict(ITEM, name="Cold start", source_id="88", detail_url=None)
    at = closure_refresh(db, 10, NEW_DATE, first, dict(first, listing_date="2027-01-01"))
    monkeypatch.setattr(operations.calendar, "now", lambda: at)
    monkeypatch.setattr(pipeline, "PoliteSession", lambda: pytest.fail("Unexpected live request"))
    for name, selection in [("Company", stale), (" Cold   Start ", None)]:
        snapshot = pipeline.collect(name, issue=selection, scrape=True, overrides={"sub_retail": 0})
        assert snapshot.get("sub_retail") == 0
        assert any("review" in warning for warning in snapshot.warnings)


@pytest.mark.parametrize("keep", [True, False])
def test_identity_approval_does_not_approve_contradictory_calendar(db, keep):
    alias = operations.calendar.identity(FALLBACK)
    closure_refresh(db, 0, ITEM)
    before = closure_refresh(db, 10, dict(FALLBACK, listing_date="2027-01-01"))
    prior = operations.tracked_issue(db, KEY, before)
    at = before + timedelta(minutes=1)
    args = (db, alias, KEY, "exchange", "Same entity", at)
    assert operations.resolve_identity(*args) == KEY
    assert operations.resolve_identity(*args) == KEY
    review, = operations.calendar_review(db, at)
    assert review["issue_id"] == KEY and review["evidence"]["listing_date"] == "2027-01-01"
    assert operations.tracked_issue(db, alias, at)["listing_date"] == ITEM["listing_date"]
    assert operations.tracked_issue(db, alias, at)["calendar_review_required"]
    assert operations.tracked_issue(db, KEY, before) == prior
    assert not operations.calendar_review(db, before)
    assert {row["job"] for row in plan_jobs(db, at) if row["issue_id"] == KEY} == {"calendar_review"}
    later = at + timedelta(minutes=1)
    operations.resolve_calendar(db, KEY, "retain" if keep else review["revision"], "exchange", "Checked", later)
    assert operations.tracked_issue(db, KEY, later)["listing_date"] == (
        ITEM["listing_date"] if keep else "2027-01-01")
    assert operations.tracked_issue(db, KEY, at)["calendar_review_required"]
    assert operations.identity_review(db, before)[0]["status"] == "pending"
    assert operations.identity_review(db, later)[0]["reason"] == "Same entity"
    assert not operations.calendar_review(db, later)


def test_identity_approval_rolls_back_on_calendar_failure(db):
    import sqlite3

    at = closure_refresh(db, 10, dict(FALLBACK, listing_date="2027-01-01"))
    alias = operations.calendar.identity(FALLBACK)
    db.execute("""CREATE TEMP TRIGGER interrupt BEFORE INSERT ON calendar_conflicts
                  BEGIN SELECT RAISE(ABORT, 'fixture failure'); END""")
    args = (db, alias, KEY, "exchange", "same", at + timedelta(minutes=1))
    with pytest.raises(sqlite3.IntegrityError, match="fixture failure"):
        operations.resolve_identity(*args)
    assert not operations.identity_mapping(db, alias)
    assert not operations.calendar_review(db, args[-1])
    db.execute("DROP TRIGGER interrupt")
    assert operations.resolve_identity(*args) == KEY
    assert len(operations.calendar_review(db, args[-1])) == 1


def test_mapping_audit_preserves_rejected_edge_and_dated_override(db):
    alias = "chittorgarh:567"
    db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
               (alias, KEY, operations.stamp(AT), "historical", "Exact validated detail URL"))
    later = AT + timedelta(minutes=1)
    operations.resolve_identity(db, alias, KEY, "exchange", "Matching offer", later)
    early, = operations.identity_review(db, AT)
    late, = operations.identity_review(db, later)
    assert early["status"] == "pending" and late["status"] == "resolved"
    assert [edge["source"] for edge in early["mapping_history"]] == ["historical"]
    assert [edge["source"] for edge in late["mapping_history"]] == ["historical", "exchange"]
    assert operations.identity_review(db, AT - timedelta(seconds=1)) == []
    assert not db.execute("SELECT 1 FROM ipos WHERE id=?", (alias,)).fetchone()


def test_legacy_baseline_survives_partial_first_and_later_settlement(db):
    earlier = operations.tracked_issue(db, KEY, AT)
    partial = AT + timedelta(minutes=8)
    operations.save_calendar_observation(db, KEY, partial, "fixture", json.dumps(NEW_DATE), "partial")
    assert operations.tracked_issue(db, KEY, AT) == earlier
    assert operations.tracked_issue(db, KEY, partial)["listing_date"] == ITEM["listing_date"]
    closure_refresh(db, 20, ITEM)
    closure_refresh(db, 30, ITEM)
    settled = AT + timedelta(days=6)
    tracking.record_outcome(db, dict(issue_id=KEY, listing_date=ITEM["listing_date"],
                                     final_issue_price=98, nse_open=120, outcome_source="NSE"), settled)
    assert operations.tracked_issue(db, KEY, settled)["source_status"] == "listed"
    assert operations.tracked_issue(db, KEY, AT) == earlier
    assert db.execute("SELECT COUNT(*) FROM calendar_baselines WHERE issue_id=?", (KEY,)).fetchone() == (1,)


def test_planning_is_invariant_to_future_attempts_and_future_discovery(db):
    from ipo_intel.collection_evidence import schedule_at
    from ipo_intel.observation_jobs import coverage_report, quality_report
    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="extension", published_at=AT.isoformat(), observed_at=AT.isoformat())
    schedule["session_closes"][-1] = (AT + timedelta(hours=4)).isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), AT)
    at = AT + timedelta(minutes=68)

    def reports():
        plan = plan_jobs(db, at)
        return plan, coverage_report(db, at), quality_report(db, plan, at)

    before = reports()
    assert next(row["missed_windows"] for row in before[0] if row["job"] == "subscriptions") == 2
    future = at + timedelta(minutes=1)
    for job, key in (("calendar", ""), ("subscriptions", KEY), ("financials", KEY)):
        db.execute("INSERT INTO refresh_log(job,issue_id,attempted_at,source,success,message) VALUES (?,?,?,?,1,'')",
                   (job, key, future.astimezone(timezone(timedelta(hours=-4))).isoformat(), "fixture"))
    operations.save_calendar_observation(db, KEY, future, "fixture", json.dumps(ITEM), "accepted")
    assert reports() == before


def test_checkpoint_inputs_do_not_use_future_alias_approval(db):
    from ipo_intel.collection_evidence import checkpoint_inputs

    candidate = operations.calendar.identity(FALLBACK)
    closure_refresh(db, 0, ITEM, FALLBACK)
    at = closure_refresh(db, 10, ITEM)
    db.execute("UPDATE collection_evidence SET issue_id=? WHERE kind='observation'", (candidate,))

    def inputs():
        return checkpoint_inputs(db, operations.tracked_issue(db, KEY, at), "final_subscription", at)

    before = inputs()
    assert before[2] == "Awaiting independently sourced offer terms"
    operations.resolve_identity(db, candidate, KEY, "notice", "Same", at + timedelta(minutes=2))
    assert inputs() == before


def extend_session(db):
    from ipo_intel.collection_evidence import schedule_at

    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="extended", published_at=AT.isoformat(), observed_at=AT.isoformat())
    schedule["session_closes"][-1] = (AT + timedelta(hours=1)).isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), AT)


@pytest.mark.parametrize("subscriptions", [False, True])
@pytest.mark.parametrize("change", ["conflict", "url"])
def test_detail_receipt_rechecks_calendar_and_source(db, monkeypatch, subscriptions, change):
    import sqlite3

    closure_refresh(db, 0, ITEM)
    extend_session(db)
    now = AT + timedelta(minutes=5)
    monkeypatch.setattr(operations.calendar, "now", lambda: now)
    path = db.execute("PRAGMA database_list").fetchone()[2]

    class Source:
        def fetch(self, name, url):
            nonlocal now
            assert not db.in_transaction
            updated = NEW_DATE if change == "conflict" else dict(
                ITEM, detail_url="https://www.chittorgarh.com/ipo/renamed/42/")
            with sqlite3.connect(path) as other:
                now = closure_refresh(other, 10, updated)
            return {"sub_retail": 10, "pe": 15}

    result = operations.refresh_details(db, subscriptions, Source(), issue_ids={KEY})
    assert result[KEY] != "ok"
    assert not db.execute("SELECT * FROM financial_snapshots").fetchall()
    assert not db.execute("SELECT * FROM subscription_snapshots").fetchall()
    assert db.execute("SELECT attempted_at,success FROM refresh_log WHERE issue_id=?", (KEY,)).fetchone() == (
        operations.stamp(now), 0)


def test_direct_subscription_respects_known_close_and_future_cooldown(db):
    class Source:
        def fetch(self, name, url):
            return {"sub_retail": 0}

    assert not operations.refresh_details(db, True, Source(), AT)
    extend_session(db)
    operations.log(db, "subscriptions", AT + timedelta(minutes=15), "fixture", "future", False, KEY)
    db.commit()
    assert operations.refresh_details(db, True, Source(), AT)[KEY] == "ok"


def test_pipeline_discards_live_data_if_review_opens_during_fetch(db, monkeypatch):
    from ipo_intel import pipeline

    now = closure_refresh(db, 0, ITEM)
    monkeypatch.setattr(operations.calendar, "now", lambda: now)

    def change(self, name, url):
        nonlocal now
        now = closure_refresh(db, 10, NEW_DATE)
        return {"sub_retail": 20}

    monkeypatch.setattr(pipeline.ChittorgarhFetcher, "fetch", change)
    monkeypatch.setattr(pipeline.IPOWatchFetcher, "fetch", lambda *a: pytest.fail("Unexpected fallback"))
    snap = pipeline.collect("Company", scrape=True)
    assert snap.get("sub_retail") is None
    assert any("review" in message for message in snap.warnings)


def test_identity_review_pauses_only_affected_issue_across_consumers(db):
    from ipo_intel.collection_evidence import checkpoint_inputs
    from ipo_intel.observation_jobs import coverage_report

    other = dict(ITEM, name="Second", source_id="43", detail_url="https://www.chittorgarh.com/ipo/second/43/")
    at = closure_refresh(db, 10, FALLBACK, other)
    item = operations.tracked_issue(db, KEY, at)
    assert item["visible"] and item["identity_review_required"]
    plan = plan_jobs(db, at)
    assert {job["job"] for job in plan if job["issue_id"] == KEY} == {"identity_review"}
    assert any(job["job"] == "financials" and job["issue_id"] == "chittorgarh:43" for job in plan)
    assert not checkpoint_inputs(db, item, "final_subscription", at)[0]
    assert not coverage_report(db, at)["opportunities"]
    with pytest.raises(ValueError, match="review"):
        tracking.record_outcome(db, dict(issue_id=KEY), at)
    calls = []

    class Source:
        def fetch(self, name, url):
            calls.append(name)
            return {"pe": 12}

    assert operations.refresh_details(db, False, Source(), at) == {"chittorgarh:43": "ok"}
    assert calls == ["Second"]


def test_subscription_receipt_rejects_amended_close(db, monkeypatch):
    from ipo_intel.collection_evidence import schedule_at

    extend_session(db)
    now = AT + timedelta(minutes=5)
    monkeypatch.setattr(operations.calendar, "now", lambda: now)

    class Source:
        def fetch(self, name, url):
            nonlocal now
            assert not db.in_transaction
            revised = schedule_at(db, KEY, now)
            revised.update(revision="early-close", observed_at=now.isoformat(), published_at=now.isoformat())
            revised["session_closes"][-1] = (AT + timedelta(minutes=8)).isoformat()
            import_evidence(db, dict(schema_version=1, schedules=[revised]), now)
            now += timedelta(minutes=5)
            return {"sub_retail": 10}

    assert operations.refresh_details(db, True, Source(), issue_ids={KEY})[KEY] != "ok"
    assert not list(operations.subscription_readings(db))


def test_historical_reports_ignore_future_only_outcomes_and_offset_changes(db):
    from ipo_intel.history_view import build_view
    from ipo_intel.observation_jobs import coverage_report

    closure_refresh(db, 0, ITEM)
    before = build_view(db, AT)
    at = AT + timedelta(days=6)
    outcome = dict(issue_id=KEY, listing_date=ITEM["listing_date"], final_issue_price=98,
                   nse_open=120, outcome_source="NSE")
    tracking.record_outcome(db, outcome, at)
    assert build_view(db, AT) == before
    current = build_view(db, at)
    assert current["rows"][0]["listing_open_price"] == 120
    tracking.record_outcome(db, dict(outcome, nse_open=124), at + timedelta(minutes=2), correct=True)
    db.execute("UPDATE listing_outcomes SET verified_at=? WHERE revision=2",
               ((at + timedelta(minutes=2)).astimezone(timezone(timedelta(hours=-4))).isoformat(),))
    db.execute("UPDATE ipos SET data=? WHERE id=?", (json.dumps(dict(ITEM, name="Later rename")), KEY))
    assert build_view(db, at) == current
    assert coverage_report(db, at)["outcomes"][0]["revision"] == 1


def test_pre_upgrade_read_only_evaluation_does_not_require_hold_table(db):
    closure_refresh(db, 0, ITEM)
    db.execute("DROP TABLE alias_calendar_holds")
    db.execute("PRAGMA query_only=ON")
    assert tracking.evaluate(db, as_of=AT)["records"] == []


def test_microsecond_boundary_excludes_future_financial_and_calendar_rows(db):
    baseline = operations.tracked_issue(db, KEY, AT)
    future = AT + timedelta(microseconds=1)
    operations.save_calendar_observation(db, KEY, future, "fixture", json.dumps(NEW_DATE), "partial")
    db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?)",
               (KEY, operations.stamp(future), ITEM["detail_url"], json.dumps(dict.fromkeys(operations.CORE_FINANCIALS, 5))))
    assert operations.tracked_issue(db, KEY, AT) == baseline
    assert operations.financial_refresh_window(db, baseline, AT) is not None


def revise_session(db, minute, close_minutes, revision, **extra):
    from ipo_intel.collection_evidence import schedule_at

    when = AT + timedelta(minutes=minute)
    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision=revision, published_at=when.isoformat(), observed_at=when.isoformat(), **extra)
    schedule["session_closes"][-1] = (AT + timedelta(minutes=close_minutes)).isoformat()
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), when)
    return when


def test_transition_evidence_links_replaced_and_reinstated_events(db):
    from ipo_intel.observation_jobs import reconcile_expectations, coverage_report

    revise_session(db, 1, 240, "extended")
    revise_session(db, 10, 120, "short")
    last = revise_session(db, 15, 240, "restored")
    end = AT + timedelta(hours=5)
    for _ in range(2):
        reconcile_expectations(db, end)
    query = """SELECT event_at,replacement_event_at,reason,source_evidence,recorded_at
               FROM opportunity_transition_evidence WHERE job='final_subscription' ORDER BY known_at,reason"""
    links = db.execute(query).fetchall()
    first = operations.stamp(AT + timedelta(hours=4))
    second = operations.stamp(AT + timedelta(hours=2))
    assert any(a == first and b == second and json.loads(raw)["schedules"][0]["revision"] == "short"
               for a, b, _, raw, _ in links)
    assert sum(reason == "reinstated" and b == first for _, b, reason, _, _ in links) == 1
    assert all(recorded == operations.stamp(end) for *_, recorded in links)
    assert not any(r["completed"] for r in coverage_report(db, last)["opportunities"])
    assert coverage_report(db, end)["opportunity_counts"]["subscriptions"]["eligible"] == 8


def test_dispute_reversal_requires_linked_evidence_and_preserves_cutoff(db):
    from ipo_intel.observation_jobs import coverage_report, reconcile_expectations

    revise_session(db, 0, 120, "extended")
    effective = (AT + timedelta(hours=1)).isoformat()
    disputed = revise_session(db, 180, 60, "withdraw", corrects_revision="extended", effective_at=effective)
    before = coverage_report(db, disputed)
    assert before["opportunity_counts"]["subscriptions"]["disputed"] == 2
    assert before["opportunity_counts"]["final_subscription"]["disputed"] == 1
    after = revise_session(db, 190, 120, "restore", corrects_revision="withdraw", effective_at=effective)
    reconcile_expectations(db, after)
    assert coverage_report(db, after)["opportunity_counts"]["subscriptions"]["eligible"] == 4
    assert coverage_report(db, disputed) == before
    assert db.execute("""SELECT COUNT(*) FROM opportunity_transitions
        WHERE job='subscriptions' AND reason='dispute_resolved'""").fetchone() == (2,)


def test_suspension_gap_excludes_readings_inside_only(db):
    from ipo_intel.observation_jobs import coverage_report

    extend_session(db)
    closure_refresh(db, 10, dict(ITEM, source_status="suspended"))
    closure_refresh(db, 20, ITEM)
    for minute, values in [(15, {"sub_qib": 9}), (25, {"sub_retail": 0})]:
        operations.save_subscription(db, dict(ITEM, issue_id=KEY), values,
                                     AT + timedelta(minutes=minute), ITEM["detail_url"])
    report = coverage_report(db, AT + timedelta(minutes=30))
    row = next(row for row in report["opportunities"] if row["job"] == "subscriptions")
    assert row["observed_fields"] == {"sub_retail": 0}
    assert len(row["eligible_portions"]) == 2


def fixture_model(monkeypatch, artifact="fixture", available=AT.isoformat()):
    model = dict(available_at=available, artifact_id=artifact, cutoff=5000, feature_contract="fixture")
    monkeypatch.setattr(tracking, "load_models", lambda: model)
    monkeypatch.setattr(tracking, "predict_one", lambda *args: dict(tier="small", q10=-5, q50=5, q90=10))
    return model


def confirmed_decision(db):
    from ipo_intel.collection_evidence import checkpoint_inputs

    cp = "final_subscription"
    tracking.confirm_subscription(db, dict(issue_id=KEY, checkpoint=cp, source="notice",
                                           sub_retail=0, **CONFIRMATION), AT)
    return checkpoint_inputs(db, operations.tracked_issue(db, KEY, AT), cp, AT)[0]


@pytest.mark.parametrize("mutation", ["identity", "id", "event", "terms", "value", "schedule",
                                      "version", "digest", "naive", "corrupt"])
def test_invalid_frozen_input_is_archived_across_consumers(db, monkeypatch, mutation):
    from ipo_intel.checkpoints import decision_digest
    from ipo_intel.observation_jobs import coverage_report

    decision = confirmed_decision(db)
    cp, event = decision["checkpoint"], decision["opportunity_event_at"]
    if mutation == "terms":
        del decision["features"]["price_band_high"]
    elif mutation == "value":
        decision["features"]["issue_size_cr"]["value"] = 999
    elif mutation == "identity":
        decision["issue_id"] = "other"
    elif mutation == "event":
        decision["opportunity_event_at"] = (AT + timedelta(hours=1)).isoformat()
    elif mutation == "id":
        decision["decision_id"] = "wrong"
    elif mutation == "schedule":
        decision["revision"] = "unfounded"
    elif mutation == "version":
        decision["decision_schema_version"] = True
    elif mutation == "naive":
        decision["cutoff_at"] = AT.replace(tzinfo=None).isoformat()
    decision["decision_digest"] = "incorrect" if mutation == "digest" else decision_digest(decision)
    raw = "broken" if mutation == "corrupt" else json.dumps(decision)
    db.execute("INSERT INTO checkpoint_decision_revisions VALUES (?,?,?,?)", (KEY, cp, event, raw))
    fixture_model(monkeypatch)
    assert tracking.record_predictions(db, cp, AT)[KEY] != "Recorded"
    assert not db.execute("SELECT * FROM predictions").fetchall()
    assert db.execute("SELECT payload FROM checkpoint_decision_revisions").fetchone()[0] == raw
    assert not export_evidence(db, AT)["decisions"]
    assert not tracking.evaluate(db, as_of=AT)["records"]
    assert not any(r["job"] == cp and r["status"] == "done" for r in plan_jobs(db, AT))
    assert coverage_report(db, AT)["opportunity_counts"][cp]["ready"] == 0


@pytest.mark.parametrize("available,expected", [
    (None, False), ("bad", False), ("2026-12-24T06:00:00", False),
    ((AT + timedelta(microseconds=1)).isoformat(), False),
    (AT.isoformat(), True), ((AT - timedelta(days=1)).isoformat(), True)])
def test_cutoff_time_matrix(db, monkeypatch, available, expected):
    fixture_model(monkeypatch, available=available)
    cp = confirmed_decision(db)["checkpoint"]
    assert (tracking.record_predictions(db, cp, AT)[KEY] == "Recorded") == expected
    assert bool(tracking.evaluate(db, as_of=AT)["records"]) == expected


def add_inventory(db, artifact="fixture", until=None, threshold=5000):
    db.execute("INSERT INTO artifact_availability_evidence VALUES (?,?,?,?,?,?,?,?)",
               (artifact, "fixture", "small", threshold, operations.stamp(AT), until, operations.stamp(AT), "fixture"))


def test_independent_denominators_and_multi_artifact_coverage(db, monkeypatch):
    from ipo_intel.collection_evidence import schedule_at, records
    from ipo_intel.observation_jobs import coverage_report

    cp = "final_subscription"
    fixture_model(monkeypatch)
    add_inventory(db)
    template = schedule_at(db, KEY, AT)
    terms = records(db, KEY, "observation", AT)
    keys = [KEY] + [f"test:{i}" for i in range(1, 10)]
    for index, key in enumerate(keys):
        if index:
            db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (key, json.dumps(dict(ITEM, name=f"Co {index}")),
                                                           operations.stamp(AT)))
            observations = [dict(row, issue_id=key) for row in terms]
            if index >= 5:
                next(row for row in observations if row["feature"] == "issue_size_cr")["value"] = (
                    4500 if index == 5 else 6000)
            import_evidence(db, dict(schema_version=1, schedules=[dict(template, issue_id=key)],
                                     observations=observations), AT)
        if index < 8:
            tracking.confirm_subscription(db, dict(issue_id=key, checkpoint=cp, source="fixture",
                                                   sub_retail=2, **CONFIRMATION), AT)
        if index == 3:
            tracking.record_predictions(db, cp, AT)
    monkeypatch.setattr(tracking, "load_models", lambda: None)
    tracking.record_predictions(db, cp, AT)
    end = AT + timedelta(days=6)
    for key in keys[:3]:
        tracking.record_outcome(db, dict(issue_id=key, listing_date=ITEM["listing_date"], nse_open=120,
                                         final_issue_price=98, outcome_source="NSE"), end)
    report = tracking.evaluate(db, cp, as_of=end)
    summary, = report["summary"]
    assert (summary["eligible"], summary["forecasts"], summary["n"]) == (6, 4, 3)
    assert summary["forecast_coverage"] == pytest.approx(4/6)
    assert summary["settlement_coverage"] == .75
    assert report["opportunities"] == dict(eligible=10, decisions=8, forecasts=4, settled=3,
                                           decision_coverage=.8, forecast_coverage=.4, settlement_coverage=.75)
    assert len(summary["eligible_opportunities"]) == 6
    assert {r["opportunity_revision_id"] for r in summary["eligible_opportunities"]} <= {
        r["opportunity_revision_id"] for r in coverage_report(db, end)["opportunities"]}
    assert tracking.evaluate(db, cp, as_of=AT)["opportunities"]["settled"] == 0
    add_inventory(db, "unused", threshold=4250)
    unused, = tracking.evaluate(db, cp, artifact="unused", as_of=end)["summary"]
    assert unused["eligible"] == 5 and unused["forecast_coverage"] == 0
    assert unused["settlement_coverage"] is None


def test_two_artifacts_one_opportunity(db, monkeypatch):
    from ipo_intel.observation_jobs import coverage_report

    cp = confirmed_decision(db)["checkpoint"]
    for artifact in ("one", "two"):
        fixture_model(monkeypatch, artifact)
        add_inventory(db, artifact)
        assert tracking.record_predictions(db, cp, AT)[KEY] == "Recorded"
    result = tracking.evaluate(db, cp, as_of=AT)
    assert len(result["summary"]) == len(result["records"]) == 2
    assert result["opportunities"]["forecasts"] == 1
    assert result["opportunities"]["forecast_coverage"] == 1
    assert coverage_report(db, AT)["opportunity_counts"][cp]["coverage"] == 1


@pytest.mark.parametrize("until", [AT.isoformat(), "invalid", "2026-12-25T00:00:00"])
def test_invalid_or_expired_inventory_blocks_issuance(db, monkeypatch, until):
    cp = confirmed_decision(db)["checkpoint"]
    fixture_model(monkeypatch)
    add_inventory(db, until=until)
    assert tracking.record_predictions(db, cp, AT)[KEY] != "Recorded"
    assert not tracking.evaluate(db, as_of=AT)["records"]


def test_research_maps_approved_alias_without_rewriting_frozen_bytes(db, monkeypatch):
    from ipo_intel.observation_jobs import coverage_report
    from ipo_intel.history_view import build_view

    fixture_model(monkeypatch)
    cp = confirmed_decision(db)["checkpoint"]
    assert tracking.record_predictions(db, cp, AT)[KEY] == "Recorded"
    raw = db.execute("SELECT payload FROM predictions").fetchone()[0]
    decision = db.execute("SELECT payload FROM collection_decisions").fetchone()[0]
    listing = AT + timedelta(days=6)
    tracking.record_outcome(db, dict(issue_id=KEY, listing_date=ITEM["listing_date"], final_issue_price=98,
                                     nse_open=120, bse_open=122, outcome_source="NSE"), listing)
    before = export_evidence(db, listing)
    target = "verified:42"
    later = listing + timedelta(minutes=1)
    db.execute("INSERT INTO ipos VALUES (?,?,?,0)", (target, json.dumps(ITEM), operations.stamp(later)))
    db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
               (KEY, target, operations.stamp(later), "notice", "same IPO"))
    evidence = export_evidence(db, later)
    assert evidence["decisions"] == before["decisions"]
    actual = tracking.evaluate(db, cp, as_of=later)["records"]
    assert len(actual) == 1 and actual[0]["issue_id"] == target
    assert coverage_report(db, later)["evaluation_counts"]["verified"] == 1
    rows = build_dataset(db, evidence, "fixture")["timestamp_verified_historical"]["rows"]
    assert len(rows) == 1 and rows[0]["issue_id"] == target
    assert rows[0]["decision_issue_id"] == KEY
    assert build_view(db, later)["rows"][0]["outcome_issue_id"] == KEY
    assert export_evidence(db, listing) == before
    assert db.execute("SELECT payload FROM predictions").fetchone()[0] == raw
    assert db.execute("SELECT payload FROM collection_decisions").fetchone()[0] == decision


@pytest.mark.parametrize("venue,opening,expected", [
    ("NSE", 98, 0), ("NSE", 90, -8/98*100), ("BSE", 122, None), ("NSE", -1, None),
])
def test_canonical_settlement_validates_open_and_recomputes_gain(db, monkeypatch, venue, opening, expected):
    from ipo_intel.history_view import build_view
    from ipo_intel.observation_jobs import coverage_report

    fixture_model(monkeypatch)
    cp = confirmed_decision(db)["checkpoint"]
    tracking.record_predictions(db, cp, AT)
    at = AT + timedelta(days=6)
    db.execute("""INSERT INTO listing_outcomes VALUES
               (1,?,?,?,'exchange','{}',?,98,?,999,999)""",
               (KEY, operations.stamp(at), ITEM["listing_date"], venue, opening))
    actual = tracking.evaluate(db, cp, as_of=at)["records"][0]["actual"]
    assert coverage_report(db, at)["outcome_counts"]["verified"] == int(expected is not None)
    labels = build_view(db, at)["rows"]
    if expected is None:
        assert actual is None and not labels
        assert any(job["job"] == "outcome" for job in plan_jobs(db, at))
    else:
        assert actual == pytest.approx(expected)
        assert labels[0]["listing_open_gain_pct"] == pytest.approx(expected)
    assert db.execute("SELECT listing_open_gain_pct FROM listing_outcomes").fetchone()[0] == 999


def test_same_name_same_day_labels_remain_independent(db):
    from ipo_intel.history_view import build_view
    from ipo_intel.observation_jobs import coverage_report

    other = dict(ITEM, source_id="88", exchanges="BSE", detail_url="https://www.chittorgarh.com/ipo/company/88/")
    closure_refresh(db, 0, ITEM, other)
    at = AT + timedelta(days=6)
    outcome = dict(listing_date=ITEM["listing_date"], final_issue_price=98,
                   bse_open=122, outcome_source="exchange")
    assert tracking.record_outcome(db, dict(outcome, issue_id=KEY), at) == "Pending NSE opening price"
    tracking.record_outcome(db, dict(outcome, issue_id=KEY, nse_open=120), at)
    tracking.record_outcome(db, dict(outcome, issue_id="chittorgarh:88"), at)
    labels = build_view(db, at)["rows"]
    assert {row["issue_id"]: row["listing_open_price"] for row in labels} == {KEY: 120, "chittorgarh:88": 122}
    assert coverage_report(db, at)["outcome_counts"]["verified"] == 2


@pytest.mark.parametrize("damage", ["missing", "boolean", "order", "infinite", "artifact", "contract", "gap"])
def test_invalid_official_forecast_never_counts_or_blocks_as_fulfilled(db, monkeypatch, damage):
    from ipo_intel.collection_evidence import freeze_decision
    from ipo_intel.observation_jobs import coverage_report

    model = fixture_model(monkeypatch)
    decision = freeze_decision(db, confirmed_decision(db))
    cp = decision["checkpoint"]
    payload = dict(name=ITEM["name"], q10=-1, q50=1, q90=3, decision_id=decision["decision_id"],
                   decision_digest=decision["decision_digest"], artifact_available_at=AT.isoformat(),
                   tier="small", feature_contract="fixture", artifact_id="fixture",
                   inputs={k: v["value"] for k, v in decision["features"].items()},
                   provenance=decision["features"])
    if damage == "missing":
        del payload["artifact_available_at"]
    elif damage == "boolean":
        payload.update(q50=True)
    elif damage == "order":
        payload.update(q10=10)
    elif damage == "infinite":
        payload.update(q90=float("inf"))
    elif damage == "artifact":
        payload.update(artifact_id="unknown")
    elif damage == "contract":
        payload.update(feature_contract="other")
    else:
        closure_refresh(db, 10, dict(ITEM, source_status="suspended"))
        closure_refresh(db, 20, ITEM)
    raw = json.dumps(payload)
    db.execute("INSERT INTO predictions VALUES (?,?,?,?,?,?,?,?,?)",
               ("archive", KEY, "scheduled", operations.stamp(AT + timedelta(minutes=15)), cp,
                "fixture", model["artifact_id"], "small", raw))
    at = AT + timedelta(minutes=25)
    assert tracking.evaluate(db, cp, as_of=at)["opportunities"]["forecasts"] == 0
    assert coverage_report(db, at)["evaluation_counts"]["forecasts"] == 0
    assert tracking.record_predictions(db, cp, at)[KEY] == "Earlier forecast requires schedule review"
    assert db.execute("SELECT payload FROM predictions").fetchall() == [(raw,)]


def test_financial_refresh_ignores_cosmetic_and_missing_terms(db):
    closure_refresh(db, 0, ITEM)
    db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?)",
               (KEY, operations.stamp(AT), ITEM["detail_url"],
                json.dumps(dict.fromkeys(operations.CORE_FINANCIALS, 1))))
    at = closure_refresh(db, 10, dict(ITEM, name="Company Ltd", issue_size_cr=None))
    assert operations.financial_refresh_window(db, operations.tracked_issue(db, KEY, at), at) is None
    at = closure_refresh(db, 20, dict(ITEM, issue_size_cr=410, listing_date=None))
    assert operations.financial_refresh_window(db, operations.tracked_issue(db, KEY, at), at) == at


def test_calendar_planner_uses_complete_daily_refresh_through_partial(db):
    closure_refresh(db, 0, ITEM)
    at = AT + timedelta(minutes=10)
    feed = ClosureFeed()
    feed.rows, feed.calendar_warning = [], "Adjacent year unavailable"
    assert operations.refresh_calendar(db, True, feed, at)["state"] == "partial"
    assert plan_jobs(db, at)[0]["status"] == "done"
    before_due = AT.replace(hour=1, minute=29) + timedelta(days=1)
    assert plan_jobs(db, before_due)[0]["status"] == "done"
    assert plan_jobs(db, before_due + timedelta(minutes=1))[0]["status"] == "due"


def test_quality_counts_wholly_missed_slots_and_exact_field_times(db, monkeypatch, capsys):
    from ipo_intel.observation_jobs import quality_report, observe_once

    revise_session(db, 0, 300, "ten slots")
    for index in range(6):
        when = AT + timedelta(minutes=index * 30)
        operations.save_subscription(db, dict(ITEM, issue_id=KEY), {"sub_retail": 0}, when, ITEM["detail_url"])
        operations.save_subscription(db, dict(ITEM, issue_id=KEY), {"sub_qib": 2}, when + timedelta(minutes=2),
                                     ITEM["detail_url"])
    db.commit()
    at = AT + timedelta(hours=5, minutes=1)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    report = quality_report(db, plan_jobs(db, at), at)
    assert report["missing_subscription_fields"]["sub_retail"] == 4
    source, = (r for r in report["sources"] if r["job"] == "subscriptions")
    fields = source["expected_fields"]
    assert fields["sub_retail"]["last_success_at"] == operations.stamp(AT + timedelta(minutes=150))
    assert fields["sub_qib"]["last_success_at"] == operations.stamp(AT + timedelta(minutes=152))
    assert all(f["expected"] == f["received"] + f["missing"] + f["invalid"] for f in fields.values())
    assert observe_once(db, at)["coverage"]["opportunity_counts"]["subscriptions"]["coverage"] == .6
    monkeypatch.setattr(operations.calendar, "now", lambda: at)
    assert cli.main(["observe", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["quality"] == report
    for basis in ("activity", "opportunity"):
        assert cli.main(["observation-quality", "--date-basis", basis, "--start", str(AT.date()),
                         "--end", str(AT.date())]) == 0
        assert json.loads(capsys.readouterr().out)["quality"]["sources"] == report["sources"]


def test_quality_shows_unattempted_financial_work_and_stale_calendar(db):
    from ipo_intel.observation_jobs import quality_report

    report = quality_report(db, plan_jobs(db, AT), AT)
    rows = {r["job"]: r for r in report["sources"]}
    assert rows["financials"]["attempts"] == 0 and rows["financials"]["collection_pending"]
    assert rows["financials"]["expected_fields"]["latest_net_worth_cr"]["missing"] == 1
    assert rows["calendar"]["stale"]
    closure_refresh(db, 0, ITEM)
    report = quality_report(db, plan_jobs(db, AT), AT)
    assert not next(r for r in report["sources"] if r["job"] == "calendar")["stale"]


@pytest.mark.parametrize("route", ["csv", "json"])
def test_mixed_confirmation_classifies_existing_and_tentative_duplicates(db, route):
    from ipo_intel.collection_evidence import EvidenceBatchError

    base = dict(issue_id=KEY, checkpoint="final_subscription", source="notice",
                sub_retail=0, **CONFIRMATION)
    tracking.confirm_subscription(db, base, AT)
    when = AT + timedelta(minutes=1)
    if route == "csv":
        submit = lambda: tracking.confirm_subscriptions(
            db, [base, dict(base, sub_nii=1), dict(base, sub_nii=1),
                 dict(base, session_close=when.isoformat()), dict(base, sub_retail="nan")], when)
    else:
        metadata = dict(base, session_close=AT.isoformat(), observed_at=AT.isoformat(),
                        basis="confirmed_subscription")
        rows = [dict(metadata, feature="sub_retail", value=0),
                dict(metadata, feature="sub_nii", value=1),
                dict(metadata, feature="sub_nii", value=1, observed_at=when.isoformat()),
                dict(metadata, feature="sub_retail", value=0, session_close=when.isoformat()),
                dict(metadata, feature="sub_qib", value="nan")]
        submit = lambda: import_evidence(db, dict(schema_version=1, observations=rows), when)
    with pytest.raises(EvidenceBatchError) as caught:
        submit()
    statuses = [row["status"] for row in caught.value.rows]
    assert statuses == ["unchanged", "rolled_back", "rolled_back", "invalid", "invalid"]
    assert db.execute("SELECT COUNT(*) FROM collection_evidence WHERE kind='observation'").fetchone() == (3,)


def test_confirmation_review_resolution_is_dated_and_matches_proposed_values(db):
    from ipo_intel.collection_evidence import EvidenceBatchError, confirmation_reviews

    base = dict(issue_id=KEY, checkpoint="final_subscription", source="notice", sub_retail=1, **CONFIRMATION)
    tracking.confirm_subscription(db, base, AT)
    proposed = AT + timedelta(minutes=1)
    for value in (9, 8, 9):
        with pytest.raises(EvidenceBatchError):
            tracking.confirm_subscription(db, dict(base, sub_retail=value, revision=f"p{value}",
                                                   published_at=proposed.isoformat()), proposed)
    corrected = proposed + timedelta(minutes=1)
    tracking.confirm_subscription(db, dict(base, sub_retail=9, revision="checked",
                                           published_at=corrected.isoformat()), corrected, correct=True, reason="Checked")
    assert [row["status"] for row in confirmation_reviews(db, proposed)] == ["pending", "pending"]
    reviews = confirmation_reviews(db, corrected)
    assert [row["status"] for row in reviews] == ["resolved", "pending"]
    assert reviews[0]["replacement_revision"] == "checked"


def test_review_write_failure_rolls_back_all_review_events_and_can_retry(db):
    import sqlite3
    from ipo_intel.collection_evidence import EvidenceBatchError, confirmation_reviews

    base = dict(issue_id=KEY, checkpoint="final_subscription", source="notice", sub_retail=1, **CONFIRMATION)
    tracking.confirm_subscription(db, base, AT)
    at = AT + timedelta(minutes=1)
    rows = [dict(base, sub_retail=value, revision=str(value), published_at=at.isoformat()) for value in (2, 3)]
    db.execute("""CREATE TEMP TRIGGER fail_second_review BEFORE INSERT ON collection_evidence
               WHEN NEW.kind='confirmation_review' AND json_extract(NEW.payload,'$.revision')='3'
               BEGIN SELECT RAISE(ABORT,'fixture review failure'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="fixture review failure"):
        tracking.confirm_subscriptions(db, rows, at)
    assert not confirmation_reviews(db, at)
    db.execute("DROP TRIGGER fail_second_review")
    with pytest.raises(EvidenceBatchError):
        tracking.confirm_subscriptions(db, rows, at)
    assert len(confirmation_reviews(db, at)) == 2


def test_json_batch_can_confirm_schedule_from_same_bundle(db):
    from ipo_intel.collection_evidence import schedule_at

    close = AT + timedelta(minutes=5)
    schedule = schedule_at(db, KEY, AT)
    schedule.update(revision="new close", published_at=AT.isoformat(), observed_at=AT.isoformat())
    schedule["session_closes"][-1] = close.isoformat()
    confirmation = dict(issue_id=KEY, checkpoint="final_subscription", source="notice", revision="reported",
                        published_at=close.isoformat(), observed_at=close.isoformat(), session_close=close.isoformat(),
                        basis="confirmed_subscription", feature="sub_qib", value=0)
    result = import_evidence(db, dict(schema_version=1, schedules=[schedule],
                                     observations=[confirmation, confirmation]), close, report=True)
    assert result["inserted"] == 2
    assert [row["status"] for row in result["rows"]] == ["accepted", "accepted", "unchanged"]


def test_invalid_financial_fields_do_not_make_work_complete(db):
    from ipo_intel.observation_jobs import quality_report

    payload = {"latest_total_income_cr": 10, "latest_annual_pat_cr": -2, "latest_net_worth_cr": "unknown"}
    db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?)",
               (KEY, operations.stamp(AT), ITEM["detail_url"], json.dumps(payload)))
    at = AT + timedelta(minutes=1)
    item = operations.tracked_issue(db, KEY, at)
    assert operations.financial_refresh_window(db, item, at) is not None
    report = quality_report(db, plan_jobs(db, at), at)
    fields = next(row["expected_fields"] for row in report["sources"] if row["job"] == "financials")
    assert fields["latest_annual_pat_cr"]["received"] == 1
    assert fields["latest_net_worth_cr"]["invalid"] == 1
    assert fields["latest_net_worth_cr"]["missing"] == 0
    assert fields["latest_net_worth_cr"]["last_trusted_at"] is None
