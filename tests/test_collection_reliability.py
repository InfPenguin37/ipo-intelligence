from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ipo_intel import operations
from ipo_intel.collection_control import ClaimLost, Reservation, write_transaction
from ipo_intel.store import Store

AT = datetime(2026, 12, 26, 6, tzinfo=timezone.utc)


def test_calendar_forced_overlap_uses_same_reservation(tmp_path):
    path = tmp_path / "shared.db"
    first, second = Store(path).con, Store(path).con
    calls = []

    class Feed:
        def fetch_active_ipo_schedule(self):
            calls.append("fetch")
            assert not first.in_transaction
            if len(calls) == 1:
                operations.refresh_calendar(second, force=True, fetcher=self, instant=AT)
            return []

    assert operations.refresh_calendar(first, True, Feed(), AT)["state"] == "live"
    assert calls == ["fetch"]
    assert second.execute("SELECT COUNT(*) FROM refresh_log").fetchone() == (1,)
    assert operations.refresh_calendar(second, True, Feed(), AT + timedelta(minutes=5))["state"] == "live"
    assert calls == ["fetch", "fetch"]


def test_expired_worker_cannot_finish_replacement(tmp_path):
    path = tmp_path / "shared.db"
    first, second = Store(path).con, Store(path).con
    with write_transaction(first):
        old = Reservation(first, "calendar", "", AT, AT)

    later = AT + timedelta(minutes=3)
    with write_transaction(second):
        replacement = Reservation(second, "calendar", "", AT, later)
        replacement.finish(later, "complete")
    with pytest.raises(ClaimLost), write_transaction(first):
        old.finish(later, "retry")
    assert first.execute("SELECT token,attempts,state FROM collection_jobs").fetchall() == [
        (replacement.token, 2, "complete")
    ]


@pytest.mark.parametrize(("header", "delay"), [
    ("600", 10), ("Sat, 26 Dec 2026 06:15:00 GMT", 15), ("invalid", 5),
])
def test_rate_limit_persists_across_jobs(tmp_path, monkeypatch, header, delay):
    from ipo_intel.fetchers.http import ObservationFetchError, ObservationSession

    path = tmp_path / "shared.db"
    db = Store(path).con
    url = "https://www.chittorgarh.com/sample"
    monkeypatch.setattr(operations.config, "MIN_REQUEST_DELAY_S", 0)
    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        status_code = 429
        headers = {"Retry-After": header}

    def request(*args, **kwargs):
        calls.append(args[0])
        return Response()

    for number in range(2):
        with write_transaction(db):
            claim = Reservation(db, "financials", str(number), AT, AT)
        session = ObservationSession(db)
        session.start(claim, lambda: AT, None)
        monkeypatch.setattr(session.s, "get", request)
        with pytest.raises(ObservationFetchError, match="rate_limited" if not number else "source_cooldown"):
            session._response(url)
        db.close()
        db = Store(path).con

    assert calls == [url]
    assert db.execute("SELECT blocked_until FROM collection_source_limits").fetchone() == (
        operations.stamp(AT + timedelta(minutes=delay)),
    )


@pytest.mark.parametrize(("states", "code"), [
    (["complete", "deferred"], 0), (["retry", "deferred"], 1),
    (["complete", "retry"], 2), (["partial"], 0),
])
def test_observe_cli_exit_codes(monkeypatch, capsys, states, code):
    import json
    from ipo_intel import cli
    from ipo_intel.observation_jobs import observation_summary

    events = [{"result": state, "reason": None} for state in states]
    monkeypatch.setattr(cli, "observe_once", lambda db: {"summary": observation_summary(events)})
    assert cli.main(["observe"]) == code
    assert json.loads(capsys.readouterr().out)["summary"]["exit_code"] == code


@pytest.mark.parametrize(("live", "automatic"), [("0", "0"), ("1", "0"), ("0", "1"), ("1", "1")])
def test_scheduled_requires_both_switches(monkeypatch, capsys, live, automatic):
    import json
    from ipo_intel import cli, config
    from ipo_intel.observation_jobs import observation_summary

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", live)
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", automatic)
    monkeypatch.setattr(cli, "observe_once", lambda db: {"summary": observation_summary([])})
    allowed = live == automatic == "1"
    assert cli.main(["observe", "--scheduled"]) == 0
    assert json.loads(capsys.readouterr().out)["summary"]["disabled"] == (not allowed)
    assert config.DB_PATH.exists() == allowed
    assert config.scrapers_enabled() == (live == "1")


def test_dry_run_with_missing_store(monkeypatch, capsys):
    import json
    from ipo_intel import cli, config

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", "1")
    assert cli.main(["observe", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["plan"]
    assert not config.DATA.exists()


@pytest.mark.parametrize("committed", [False, True, "claim", "fetch"])
def test_worker_process_exits_before_or_after_commit(tmp_path, committed):
    import os
    import subprocess
    import sys

    path = tmp_path / "shared.db"
    store = Store(path)
    store.con.close()
    child = """
import os
import sys
from datetime import datetime
from ipo_intel import operations
from ipo_intel.collection_control import Reservation, write_transaction
from ipo_intel.store import Store
db = Store(sys.argv[1]).con
at = datetime.fromisoformat(sys.argv[2])
with write_transaction(db):
    claim = Reservation(db, 'calendar', '', operations.calendar_refresh_deadline(at), at)
if sys.argv[3] == 'claim':
    os._exit(33)
def fake_fetch():
    return []
fake_fetch()
if sys.argv[3] == 'fetch':
    os._exit(33)
with write_transaction(db):
    claim.finish(at, 'complete')
    operations.log(db, 'calendar', at, 'fixture')
    if sys.argv[3] == 'False':
        os._exit(33)
os._exit(33)
"""
    completed = subprocess.run([sys.executable, "-c", child, str(path), AT.isoformat(), str(committed)],
                               timeout=15, check=False, env=dict(os.environ, IPO_HOME=str(tmp_path / "worker")))
    assert completed.returncode == 33

    db = Store(path).con
    calls = []

    class Feed:
        def fetch_active_ipo_schedule(self):
            calls.append(1)
            return []

    operations.refresh_calendar(db, fetcher=Feed(), instant=AT + timedelta(minutes=1))
    assert calls == []
    operations.refresh_calendar(db, fetcher=Feed(), instant=AT + timedelta(minutes=3))
    assert len(calls) == int(committed is not True)
    assert db.execute("SELECT COUNT(*) FROM refresh_log").fetchone() == (1,)
    assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    db.close()


def test_wal_backup_preserves_history_and_completion(tmp_path):
    source = Store(tmp_path / "source.db").con
    source.execute("PRAGMA journal_mode=WAL")
    with source:
        operations.log(source, "calendar", AT, "legacy")
    backup = Store(tmp_path / "backup.db").con
    source.backup(backup)
    backup.close()

    class Feed:
        def fetch_active_ipo_schedule(self):
            pytest.fail("Stored legacy success should prevent a duplicate request")

    for _ in range(2):
        restored = Store(tmp_path / "backup.db").con
        assert operations.refresh_calendar(restored, fetcher=Feed(), instant=AT)["state"] == "cached"
        assert restored.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert restored.execute("SELECT source FROM refresh_log").fetchall() == [("legacy",)]
        restored.close()
    source.close()


def test_mixed_batch_continues_and_retries_only_failed_job(monkeypatch):
    from ipo_intel.fetchers import FetchError
    from ipo_intel.observation_jobs import observe_once

    at = datetime(2026, 12, 24, 5, tzinfo=timezone.utc)
    db = Store().con
    calls = []
    rows = [dict(name=f"Example {i}", source_id=str(i),
                 opening_date="2026-12-24", closing_date="2026-12-24",
                 listing_date="2026-12-30",
                 detail_url=f"https://www.chittorgarh.com/ipo/example/{i}/")
            for i in range(1, 11)]

    class Feed:
        def fetch_active_ipo_schedule(self):
            return rows

        def fetch_financials(self, name, url):
            return dict.fromkeys(operations.CORE_FINANCIALS, 10)

        def fetch_subscriptions(self, name, url):
            calls.append(name)
            if name == "Example 1" and calls.count(name) == 1:
                raise FetchError("fixture timeout")
            return {"sub_retail": 0}

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    report = observe_once(db, at, Feed())
    assert report["summary"]["exit_code"] == 2
    assert len(calls) == 10
    assert db.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone() == (9,)
    assert observe_once(db, at + timedelta(minutes=4), Feed())["summary"]["exit_code"] == 0
    assert len(calls) == 10
    assert observe_once(db, at + timedelta(minutes=5), Feed())["summary"]["exit_code"] == 0
    assert calls[10:] == ["Example 1"]
    assert db.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone() == (10,)


def test_locked_database_has_no_leaked_transaction(tmp_path):
    import sqlite3

    path = tmp_path / "shared.db"
    first, second = Store(path).con, Store(path).con
    second.execute("PRAGMA busy_timeout=25")
    with write_transaction(first):
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            operations.refresh_calendar(second, instant=AT)
        assert not second.in_transaction
    assert first.execute("SELECT COUNT(*) FROM collection_jobs").fetchone() == (0,)
    first.close()
    second.close()


def test_bidding_day_only_fetches_current_half_hours():
    import time
    from ipo_intel.observation_jobs import observe_once

    start = datetime(2026, 12, 24, 4, 30, tzinfo=timezone.utc)
    db = Store().con
    calls = []
    row = dict(name="Example", source_id="1", opening_date="2026-12-24",
               closing_date="2026-12-24", listing_date="2026-12-30",
               detail_url="https://www.chittorgarh.com/ipo/example/1/")

    class Feed:
        def fetch_active_ipo_schedule(self):
            calls.append("calendar")
            return [row]

        def fetch_financials(self, name, url):
            calls.append("financials")
            return dict.fromkeys(operations.CORE_FINANCIALS, 10)

        def fetch_subscriptions(self, name, url):
            calls.append("subscriptions")
            return {"sub_retail": 1}

    db_path = db.execute("PRAGMA database_list").fetchone()[2]
    initial_size = Path(db_path).stat().st_size
    wall_start = time.monotonic()
    for offset in range(0, 420, 5):
        if 90 <= offset < 270:
            continue  # Collector offline for these three hours.
        if offset == 270:
            db.close()
            db = Store(db_path).con
        observe_once(db, start + timedelta(minutes=offset), Feed())
    assert calls.count("calendar") == calls.count("financials") == 1
    assert calls.count("subscriptions") == 8
    assert db.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone() == (1,)
    assert db.execute("SELECT COUNT(*) FROM subscription_snapshots").fetchone() == (0,)
    assert db.execute("SELECT COUNT(*) FROM predictions").fetchone() == (0,)
    size_change = Path(db_path).stat().st_size - initial_size
    print(f"7 simulated hours, 3 offline, {len(calls)} fetch calls, "
          f"{time.monotonic() - wall_start:.3f}s wall, {size_change} bytes database growth")
    db.close()


@pytest.mark.parametrize("linked", [False, True])
@pytest.mark.parametrize("same_window", [False, True])
def test_subscription_http_cache_uses_eligible_receipt(monkeypatch, linked, same_window):
    from ipo_intel.fetchers import chittorgarh

    at = datetime(2026, 12, 24, 5, tzinfo=timezone.utc)
    timestamp = at - timedelta(minutes=1)
    start = at - timedelta(minutes=30) if same_window else at
    url = "https://www.chittorgarh.com/ipo/example/1/"
    link = "https://www.chittorgarh.com/ipo/example/1/subscription/"
    calls = []

    class HTTP:
        received_at = None

        def get(self, requested):
            calls.append(requested)
            self.received_at = at + timedelta(seconds=len(calls))
            return "linked" if requested == link else "new inline"

    http = HTTP()
    fetcher = chittorgarh.ChittorgarhFetcher(http)
    fetcher.subscription_intervals = [(start, at + timedelta(minutes=30))]
    fetcher._detail_cache[url] = ("cached inline", timestamp)
    monkeypatch.setattr(chittorgarh, "find_subscription_url", lambda *_: link if linked else None)
    monkeypatch.setattr(chittorgarh.T, "read_tables", lambda body: body)
    monkeypatch.setattr(chittorgarh, "parse_subscription", lambda body, **kwargs: body)
    assert fetcher.fetch_subscriptions("Example", url) == (
        "linked" if linked else "cached inline" if same_window else "new inline"
    )
    assert calls == ([] if same_window else [url]) + ([link] if linked else [])
    assert http.received_at == (at + timedelta(seconds=len(calls)) if calls else timestamp)


def test_financial_receipt_waits_for_ingestion():
    db = Store().con
    ingested = AT + timedelta(seconds=5)
    with db:
        db.execute("INSERT INTO ipos VALUES (?,?,?,1)", ("example", "{}", operations.stamp(AT)))
        operations.save_financials(db, "example", {"latest_annual_pat_cr": -1},
                                   AT, "fixture", ingested=ingested)
    assert operations.financial_fields(db, "example", AT) == {}
    assert operations.financial_fields(db, "example", ingested)["latest_annual_pat_cr"]["value"] == -1


def test_calendar_day_key_rolls_at_seven_ist():
    from ipo_intel.observation_jobs import plan_jobs

    db = Store().con
    seven = datetime(2026, 12, 26, 1, 30, tzinfo=timezone.utc)
    first = plan_jobs(db, seven - timedelta(minutes=1))[0]
    second = plan_jobs(db, seven)[0]
    assert first["window"] == operations.stamp(seven - timedelta(days=1))
    assert second["window"] == operations.stamp(seven)


def test_cli_fatal_store_error_reports_json(monkeypatch, capsys):
    import json
    import sqlite3
    from ipo_intel import cli

    def fail():
        raise sqlite3.DatabaseError("private error body")
    monkeypatch.setattr(cli, "Store", fail)
    assert cli.main(["observe"]) == 1
    output = capsys.readouterr().out
    assert "private error body" not in output
    assert json.loads(output)["summary"]["reason"] == "observation_run_failed"


@pytest.mark.parametrize("subscriptions", [False, True])
def test_detail_overlap_uses_same_reservation(tmp_path, subscriptions):
    import json

    at = datetime(2026, 12, 24, 5, tzinfo=timezone.utc)
    path = tmp_path / "shared.db"
    first, second = Store(path).con, Store(path).con
    calls = []
    key = "chittorgarh:1"
    row = dict(name="Example", source_id="1", opening_date="2026-12-24",
               closing_date="2026-12-24", listing_date="2026-12-30",
               detail_url="https://www.chittorgarh.com/ipo/example/1/")
    with first:
        first.execute("INSERT INTO ipos VALUES (?,?,?,1)", (key, json.dumps(row), operations.stamp(at)))

    class Feed:
        def fetch(self, name, url):
            calls.append(name)
            assert not first.in_transaction
            if len(calls) == 1:
                operations.refresh_details(second, subscriptions, self, at, {key}, force=True)
            return {"sub_retail": 0, "latest_annual_pat_cr": -1}

    assert operations.refresh_details(first, subscriptions, Feed(), at, {key}) == {key: "ok"}
    assert calls == ["Example"]
    assert second.execute("SELECT COUNT(*) FROM refresh_log").fetchone() == (1,)


def test_calendar_retry_budget_survives_restart(tmp_path):
    from ipo_intel.fetchers.http import ObservationFetchError

    path = tmp_path / "shared.db"
    calls = []

    class Feed:
        def fetch_active_ipo_schedule(self):
            calls.append(1)
            raise ObservationFetchError("network_error", retryable=True)

    for minute, expected in [(0, 1), (4, 1), (5, 2), (14, 2), (15, 3), (50, 3), (1440, 4)]:
        db = Store(path).con
        operations.refresh_calendar(db, fetcher=Feed(), instant=AT + timedelta(minutes=minute))
        assert len(calls) == expected
        db.close()


def test_managed_robots_denial_stops_before_data_request(monkeypatch):
    from ipo_intel.fetchers.http import ObservationFetchError, ObservationSession

    db = Store().con
    with write_transaction(db):
        claim = Reservation(db, "calendar", "", AT, AT)
    http = ObservationSession(db)
    http.start(claim, lambda: AT, None)
    requests = []

    def robots(url, **kwargs):
        requests.append(url)
        return "User-agent: *\nDisallow: /"

    monkeypatch.setattr(http, "_response", robots)
    with pytest.raises(ObservationFetchError, match="robots_denied"):
        http.get("https://www.chittorgarh.com/report/test")
    assert requests == ["https://www.chittorgarh.com/robots.txt"]
