"""Offline lifecycle and additive storage rehearsals."""
import hashlib
import json
import sqlite3
from datetime import datetime

import pytest

from ipo_intel import calendar, cli, config, operations, tracking
from ipo_intel.collection_evidence import export_evidence, import_evidence
from ipo_intel.feature_availability import build_dataset
from ipo_intel.observation_jobs import observe_once
from ipo_intel.store import Store


def when(day, clock):
    return datetime.fromisoformat(f"2026-04-{day:02d}T{clock}:00+05:30")


def test_april_observation_lifecycle(monkeypatch, tmp_path):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(tracking, "load_models", lambda: None)
    item = dict(name="Fictional Industries", source_id="50", detail_url="https://www.chittorgarh.com/ipo/fictional-industries/50/",
                exchanges="NSE,BSE", opening_date="2026-04-06", closing_date="2026-04-09",
                listing_date="2026-04-10")
    key = calendar.identity(item)
    other = dict(item, name="Independent", source_id="51", detail_url=None)
    other_key = calendar.identity(other)

    class Source:
        def __init__(self):
            self.rows = [item, other]

        def fetch_active_ipo_schedule(self):
            return self.rows

        def fetch_financials(self, name, url):
            return {"latest_annual_pat_cr": -1, "latest_total_income_cr": 42, "latest_net_worth_cr": 23}

        def fetch_subscriptions(self, name, url):
            return {"sub_retail": 0}

    source = Source()
    db = Store().con
    discover = when(6, "07:05")
    observe_once(db, discover, source)
    evidence = dict(issue_id=key, source="exchange fixture", revision="one",
                    published_at=discover.isoformat(), observed_at=discover.isoformat())
    import_evidence(db, dict(schema_version=1, schedules=[dict(
        evidence, bid_open=when(6, "10:00").isoformat(),
        session_opens=[when(day, "10:00").isoformat() for day in (6, 8, 9)],
        session_closes=[when(day, "17:00").isoformat() for day in (6, 8, 9)],
    )], observations=[
        dict(evidence, feature="price_band_high", value=100, basis="published_upper_band"),
        dict(evidence, feature="issue_size_cr", value=400, basis="offer_terms"),
    ]), discover)
    observe_once(db, when(6, "08:30"), source)
    assert tracking.record_predictions(db, "day_1_close", when(6, "10:30"))[key] == "Outside checkpoint window"
    observe_once(db, when(6, "10:30"), source)
    observe_once(db, when(6, "10:35"), source)
    assert db.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone()[0] == 1
    for day, cp in ((6, "day_1_close"), (8, "day_2_close"), (9, "final_subscription")):
        if day == 9:
            assert tracking.record_predictions(db, cp, when(day, "11:30"))[key] == "Outside checkpoint window"
            source.rows = []
            operations.refresh_calendar(db, force=True, fetcher=source, instant=when(day, "12:00"))
            assert operations.issues(db) == []
        at = when(day, "17:30")
        tracking.confirm_subscription(db, dict(issue_id=key, checkpoint=cp,
              sub_retail=0, source="exchange fixture", revision=cp, published_at=at.isoformat()), at)
        observe_once(db, at, source)
    correction = when(9, "17:45")
    import_evidence(db, dict(schema_version=1, observations=[dict(
        evidence, revision="late", published_at=correction.isoformat(), observed_at=correction.isoformat(),
        feature="price_band_high", basis="published_upper_band", value=103)]), correction)
    listing = when(10, "10:00")
    outcome = dict(issue_id=key, listing_date="2026-04-10", exchanges="NSE,BSE",
                   final_issue_price=98, nse_open=120, bse_open=122, outcome_source="exchange fixture")
    settled = tracking.record_outcome(db, outcome, listing)
    assert settled["listing_open_gain_rupees"] == 22
    assert settled["listing_open_gain_pct"] == pytest.approx(22.44898)
    tracking.record_outcome(db, dict(outcome, nse_open=121), when(10, "11:00"), correct=True)
    frozen_before = db.execute("SELECT * FROM collection_decisions ORDER BY checkpoint").fetchall()
    assert not operations.settlement_at(db, other_key, when(10, "11:00"))[0]
    restore_path = tmp_path / "rehearsal-restored.db"
    with sqlite3.connect(restore_path) as restored:
        db.backup(restored)
    db.close()
    with Store(restore_path).con as restarted:
        assert restarted.execute("SELECT * FROM collection_decisions ORDER BY checkpoint").fetchall() == frozen_before
        assert restarted.execute("SELECT COUNT(*) FROM ipos WHERE id=?", (other_key,)).fetchone() == (1,)
        report = observe_once(restarted, when(10, "11:05"), source)
        assert report["coverage"]["outcome_counts"]["verified"] == 1
        assert not any(row["date_ist"] == "2026-04-07" and row["job"] == "subscriptions"
                       for row in report["coverage"]["opportunities"])
        rows = build_dataset(restarted, export_evidence(restarted), "fixture")["timestamp_verified_historical"]["rows"]
        assert {row["checkpoint"] for row in rows} == {
            "pre_open", "day_1_close", "day_2_close", "final_subscription",
        }
        assert all(row["features"]["price_band_high"]["value"] == 100 for row in rows)
        assert restarted.execute("SELECT COUNT(*) FROM collection_decisions").fetchone()[0] == 4
        assert restarted.execute("SELECT COUNT(*) FROM listing_outcomes").fetchone()[0] == 2
        assert restarted.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 0
        tracking.record_outcome(restarted, dict(outcome, nse_open=123), when(10, "12:00"))
        assert operations.settlement_at(restarted, key, when(10, "12:00"))[0][5] == 123
        assert restarted.execute("SELECT * FROM collection_decisions ORDER BY checkpoint").fetchall() == frozen_before
    restarted.close()
    with Store().con as original:
        assert operations.settlement_at(original, key, when(10, "12:00"))[0][5] == 121


@pytest.mark.parametrize("fixture", ["empty", "phase1", "phase2", "pr3", "pass1", "stale", "legacy", "identity", "settled", "conflict"])
def test_additive_upgrade_and_restore(tmp_path, fixture):
    path = tmp_path / f"{fixture}.db"
    backup = tmp_path / "before.db"
    legacy_tables = {"checkpoint_decision_revisions", "identity_resolutions", "identity_review_timestamps",
                     "subscription_observation_revisions", "opportunity_transitions",
                     "calendar_observation_authority"}
    if fixture in {"phase1", "phase2", "pr3"}:
        legacy_tables |= {"observation_expectations", "expectation_supersessions", "issue_identity_review"}
    if fixture in {"phase1", "phase2"}:
        legacy_tables |= {"collection_evidence", "collection_decisions", "calendar_observations"}
    with sqlite3.connect(path) as original:
        if fixture != "empty":
            original.executescript(operations.SCHEMA)
            for table in sorted(legacy_tables):
                original.execute(f"DROP TABLE {table}")
            original.execute("INSERT INTO ipos VALUES ('sample','{}','2026-04-01T00:00:00+00:00',0)")
            if fixture == "stale":
                original.execute("""INSERT INTO observation_expectations VALUES
                    ('sample','subscriptions','window','superseded','start','end','start',
                     '2026-04-01T08:00:00+00:00','verified')""")
            if fixture == "identity":
                original.execute("INSERT INTO issue_identity_review VALUES ('sample','[]')")
            if fixture == "conflict":
                original.execute("""INSERT INTO collection_evidence (issue_id,kind,ingested_at,payload)
                    VALUES ('sample','confirmation_review','2026-04-01T08:00:00+00:00','{}')""")
            if fixture in {"legacy", "settled"}:
                original.execute("INSERT INTO collection_decisions VALUES ('sample','pre_open','{}')")
            if fixture == "settled":
                original.execute("INSERT INTO predictions VALUES ('immutable','sample','legacy',NULL,NULL,NULL,NULL,NULL,'{}')")
                for n in (1, 2):
                    original.execute("INSERT INTO listing_outcomes VALUES (?,'sample',NULL,NULL,NULL,'{}',NULL,98,120,22,22.45)", (n,))
        original.commit()
        with sqlite3.connect(backup) as copy:
            original.backup(copy)
    original.close()

    def payloads(db):
        return {name: hashlib.sha256(json.dumps(db.execute(f"SELECT * FROM {name} ORDER BY rowid")
                    .fetchall()).encode()).hexdigest()
                for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    with sqlite3.connect(backup) as before:
        expected = payloads(before)
        for _ in range(2):
            migrated = Store(path).con
            actual = payloads(migrated)
            assert {name: actual[name] for name in expected} == expected
            if fixture == "stale":
                from ipo_intel.observation_jobs import reconcile_expectations
                reconcile_expectations(migrated, when(7, "17:00"))
                assert migrated.execute("SELECT COUNT(*) FROM expectation_supersessions").fetchone()[0] == 0
                assert migrated.execute("SELECT COUNT(*) FROM observation_expectations").fetchone()[0] == 1
                expected["expectation_supersessions"] = payloads(migrated)["expectation_supersessions"]
            assert migrated.execute("PRAGMA integrity_check").fetchone() == ("ok",)
            assert not migrated.execute("PRAGMA foreign_key_check").fetchall()
            migrated.close()
        with sqlite3.connect(tmp_path / "restored.db") as restored:
            before.backup(restored)
            restored_payloads = payloads(restored)
            assert restored_payloads == payloads(before)
        restored.close()
    before.close()


def test_quality_cli_and_export_leave_database_intact(tmp_path):
    writer = Store().con
    assert writer.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    writer.execute("INSERT INTO ipos VALUES ('wal-issue','{}','2026-04-01T00:00:00+00:00',0)")
    writer.commit()
    original = config.DB_PATH.read_bytes()
    wal = config.DB_PATH.with_name(config.DB_PATH.name + "-wal")
    wal_original = wal.read_bytes()
    assert cli.main(["observe", "--dry-run"]) == 0
    assert cli.main(["observation-quality", "--start", "2026-04-01", "--end", "2026-04-30"]) == 0
    assert cli.main(["observation-quality", "--date-basis", "activity",
                     "--as-of", "2026-04-02T15:00:00+05:30"]) == 0
    assert cli.main(["observation-quality", "--as-of", "2026-04-02T15:00:00"]) == 1
    before = list(writer.iterdump())
    assert cli.main(["identity-review"]) == 0
    assert cli.main(["evaluate-predictions"]) == 0
    assert list(writer.iterdump()) == before
    assert cli.main(["observation-quality", "--start", "2026-05-01", "--end", "2026-04-30"]) == 1
    path = tmp_path / "export.json"
    assert cli.main(["export-observation-evidence", str(path)]) == 0
    assert json.loads(path.read_text())["schema_version"] == 2
    assert cli.main(["export-observation-evidence", str(path)]) == 1
    assert config.DB_PATH.read_bytes() == original
    assert wal.read_bytes() == wal_original
    assert writer.execute("SELECT id FROM ipos").fetchall() == [("wal-issue",)]
    assert writer.execute("SELECT COUNT(*) FROM observation_expectations").fetchone()[0] == 0
    writer.close()


@pytest.mark.parametrize("revision", ["8d30ecb", "4bf30b2", "6d2f6cd", "d9dece9", "ee2c24e", "e62e49d"])
def test_original_schema_restart_and_independent_restore(tmp_path, revision):
    from pathlib import Path

    path = tmp_path / "original.sqlite"
    restored = tmp_path / "restored.sqlite"
    historical_sql = Path(__file__).with_name("fixtures") / "observation_schemas" / f"{revision}.sql"
    payload = json.dumps({"name": "Historical issuer", "source_id": "42", "exchanges": "NSE",
                          "opening_date": "2026-04-06", "closing_date": "2026-04-09",
                          "listing_date": "2026-04-10"})
    original = sqlite3.connect(path)
    original.execute("PRAGMA foreign_keys=ON")
    original.executescript(historical_sql.read_text())
    original.execute("INSERT INTO ipos VALUES (?,?,?,1)", ("chittorgarh:42", payload, operations.stamp(when(5, "12:00"))))
    forecast = ("fixture", "chittorgarh:42", "legacy", None, None, None, None, None, "{}")
    original.execute("INSERT INTO predictions VALUES (?,?,?,?,?,?,?,?,?)", forecast)
    alias = ("chittorgarh:567", "chittorgarh:42", operations.stamp(when(5, "12:00")),
             "old provider", "Exact validated detail URL")
    has_alias = original.execute("SELECT 1 FROM sqlite_master WHERE name='identity_resolutions'").fetchone()
    if has_alias:
        original.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)", alias)
    original.commit()
    target = sqlite3.connect(restored)
    original.backup(target)
    target.close()
    original.close()
    outputs = []
    for copy in (path, restored):
        for repeat in range(2):
            with sqlite3.connect(copy) as _:
                store = Store(copy)
                connection = store.con
                assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
                assert not connection.execute("PRAGMA foreign_key_check").fetchall()
                assert connection.execute("SELECT * FROM predictions").fetchone() == forecast
                assert connection.execute("SELECT data FROM ipos").fetchone() == (payload,)
                if has_alias:
                    assert connection.execute("SELECT * FROM identity_resolutions").fetchone() == alias
                    if repeat == 0:
                        with connection:
                            operations.resolve_identity(connection, alias[0], alias[1],
                                                        "reviewed notice", "Same IPO", when(5, "13:00"))
                    assert operations.canonical_issue(connection, alias[0]) == alias[1]
                connection.close()
        connection = sqlite3.connect(copy)
        outputs.append(list(connection.iterdump()))
        connection.close()
    assert outputs[0] == outputs[1]


def test_observation_query_count_scales_with_independent_issues():
    from ipo_intel.observation_jobs import coverage_report, plan_jobs, reconcile_expectations

    statement_counts = {}
    at = when(6, "11:30")
    for count in (10, 100, 500):
        db = sqlite3.connect(":memory:")
        db.executescript(operations.SCHEMA)
        for index in range(count):
            key = f"chittorgarh:{index}"
            item = dict(name=f"Fixture {index}", source_id=str(index), opening_date="2026-04-06",
                        closing_date="2026-04-06", listing_date="2026-04-10")
            db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (key, json.dumps(item), operations.stamp(at)))
            evidence = dict(issue_id=key, source="fixture", revision="stub", listing_date="2026-04-10",
                            published_at=operations.stamp(when(5, "10:00")), observed_at=operations.stamp(at),
                            bid_open=operations.stamp(when(6, "10:00")),
                            session_closes=[operations.stamp(when(6, "17:00"))])
            import_evidence(db, dict(schema_version=1, schedules=[evidence]), at)
        statement_counts[count] = []
        for operation in (plan_jobs, coverage_report, reconcile_expectations):
            statements = []
            db.set_trace_callback(statements.append)
            operation(db, at)
            db.set_trace_callback(None)
            statement_counts[count].append(len(statements))
        before = list(db.iterdump())
        plan_jobs(db, at)
        coverage_report(db, at)
        assert list(db.iterdump()) == before
        db.close()
    for index in range(3):
        assert statement_counts[100][index] < 12 * statement_counts[10][index]
        assert statement_counts[500][index] < 6 * statement_counts[100][index]


@pytest.mark.parametrize("revision", ["8d30ecb", "4bf30b2", "6d2f6cd", "d9dece9", "ee2c24e", "e62e49d"])
def test_legacy_baseline_is_preserved_through_reopen_and_amendment(tmp_path, revision, monkeypatch):
    from pathlib import Path

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    path = tmp_path / "history.sqlite"
    sql = Path(__file__).with_name("fixtures") / "observation_schemas" / f"{revision}.sql"
    first = when(5, "09:00")
    key = "chittorgarh:42"
    original = dict(name="Legacy", source_id="42", opening_date="2026-04-06",
                    closing_date="2026-04-09", listing_date="2026-04-10", exchanges="NSE")
    baseline = (key, first.isoformat(), json.dumps(original))
    initial = sqlite3.connect(path)
    initial.executescript(sql.read_text())
    initial.execute("INSERT INTO ipos(id,observed_at,data,active) VALUES (?,?,?,1)", baseline)
    initial.commit()
    initial.close()

    class Source:
        def fetch_active_ipo_schedule(self):
            return [dict(original, listing_date="2026-04-13")]

    db = Store(path).con
    before = operations.tracked_issue(db, key, first)
    assert before["calendar_authority"] == "dated_legacy"
    db.execute("""CREATE TEMP TRIGGER interrupt BEFORE INSERT ON calendar_baselines
                  BEGIN SELECT RAISE(ABORT, 'baseline interrupted'); END""")
    with pytest.raises(sqlite3.IntegrityError, match="baseline interrupted"):
        operations.refresh_calendar(db, True, Source(), when(5, "10:00"))
    assert operations.tracked_issue(db, key, first) == before
    assert not db.execute("SELECT * FROM refresh_log").fetchall()
    db.close()
    db = Store(path).con
    operations.refresh_calendar(db, True, Source(), when(5, "10:03"))
    assert not operations.calendar_review(db, when(5, "10:04"))
    operations.refresh_calendar(db, True, Source(), when(5, "10:10"))
    db.close()
    db = Store(path).con
    assert db.execute("SELECT * FROM calendar_baselines").fetchall() == [baseline]
    assert operations.tracked_issue(db, key, first) == before
    assert operations.tracked_issue(db, key, when(5, "10:04"))["listing_date"] == "2026-04-13"
    assert operations.tracked_issue(db, key, when(5, "10:11"))["listing_date"] == "2026-04-13"
    assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    db.close()


def test_interrupted_additive_upgrade_preserves_historical_rows(tmp_path):
    from pathlib import Path

    path = tmp_path / "interrupted.sqlite"
    fixture = Path(__file__).with_name("fixtures") / "observation_schemas" / "e62e49d.sql"
    old = ("chittorgarh:41", '{"name":"Previous issuer"}', operations.stamp(when(5, "12:00")), 1)
    connection = sqlite3.connect(path)
    connection.executescript(fixture.read_text())
    connection.execute("INSERT INTO ipos VALUES (?,?,?,?)", old)
    before = connection.execute("SELECT * FROM ipos").fetchall()
    connection.commit()

    upgrade = Store.__new__(Store)
    upgrade.con = connection

    def interrupt(action, table, *_):
        if action == sqlite3.SQLITE_CREATE_TABLE and table == "live_subscriptions":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    connection.set_authorizer(interrupt)
    with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
        upgrade._initialize()
    assert connection.execute("SELECT * FROM ipos").fetchall() == before
    assert not connection.in_transaction
    assert not connection.execute("SELECT 1 FROM sqlite_master WHERE name='refresh_attempt_context'").fetchone()
    connection.close()
    with Store(path).con as retried:
        assert retried.execute("SELECT * FROM ipos").fetchall() == before
        assert retried.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert not retried.execute("PRAGMA foreign_key_check").fetchall()
        assert retried.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone() == (0,)
