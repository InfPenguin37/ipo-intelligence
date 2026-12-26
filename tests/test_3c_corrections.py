"""Regressions from the independent Phase 3C review."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ipo_intel import calendar, cli, operations as ops
from ipo_intel.fetchers.chittorgarh import ChittorgarhFetcher
from ipo_intel.fetchers.http import ObservationFetchError
from ipo_intel.observation_jobs import observation_summary, observe_once, plan_jobs
from ipo_intel.store import Store

AT = datetime(2026, 12, 24, 5, tzinfo=timezone.utc)
ROW = dict(name="Example", source_id="1", opening_date="2026-12-24",
           closing_date="2026-12-24", listing_date="2026-12-30",
           detail_url="https://www.chittorgarh.com/ipo/test/1/")
KEY = calendar.identity(ROW)


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    with Store().con as con:
        con.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, json.dumps(ROW), ops.stamp(AT)))
        ops.log(con, "calendar", AT, "fixture")
    yield con
    con.close()


def test_p1_challenge_is_failed_subscription(db):
    class Http:
        def get(self, *args, **kwargs):
            return "<html>Verify you are human</html>"

    events = []
    ops.refresh_details(db, True, ChittorgarhFetcher(Http()), AT, events=events)
    assert observation_summary(events)["exit_code"] == 1
    assert db.execute("SELECT success FROM refresh_log WHERE job='subscriptions'").fetchall() == [(0,)]
    assert not db.execute("SELECT id FROM detail_receipts").fetchall()


def test_p2_ancillary_rate_limit_preserves_first_scope(db, monkeypatch):
    class Http:
        calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 2:
                raise ObservationFetchError("rate_limited", retryable=True)
            return {"reportTableData": [{"~IPO": "New offer", "Opening Date": "24 Dec 2026",
                                          "Closing Date": "28 Dec 2026"}]}

    now = AT + timedelta(minutes=6)
    monkeypatch.setattr(calendar, "now", lambda: now)
    events = []
    result = ops.refresh_calendar(db, True, ChittorgarhFetcher(Http()), now, events=events)
    assert result["state"] == "partial"
    assert {row["name"] for row in result["items"]} == {"Example", "New offer"}
    assert observation_summary(events)["exit_code"] == 2


class Feed:
    def clear_detail_cache(self):
        pass

    def fetch(self, *args):
        return {"sub_retail": 0}


def subscription_status(db, at):
    return next(job["status"] for job in plan_jobs(db, at) if job["job"] == "subscriptions")


def test_p3_new_route_is_due(db):
    assert ops.refresh_details(db, True, Feed(), AT) == {KEY: "ok"}
    now = AT + timedelta(minutes=6)

    class Calendar:
        def fetch_active_ipo_schedule(self):
            return [dict(ROW, detail_url="https://www.chittorgarh.com/ipo/changed/1/")]

    ops.refresh_calendar(db, True, Calendar(), now)
    assert subscription_status(db, now) == "due"
    assert ops.refresh_details(db, True, Feed(), now) == {KEY: "ok"}


def test_p4_failed_old_slot_does_not_block_new_slot(db):
    class Error:
        def fetch(self, *args):
            raise ObservationFetchError("http_503", retryable=True)

    ops.refresh_details(db, True, Error(), AT + timedelta(minutes=29))
    now = AT + timedelta(minutes=30)
    assert subscription_status(db, now) == "due"
    assert ops.refresh_details(db, True, Feed(), now) == {KEY: "ok"}


def test_p5_late_workers_report_failed_attempts(db, monkeypatch):
    clock = [AT]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])

    class Slow:
        def fetch(self, *args):
            clock[0] += timedelta(seconds=125)
            return {"sub_retail": 1}

    for minute in (0, 3, 6):
        clock[0] = AT + timedelta(minutes=minute)
        events = []
        ops.refresh_details(db, True, Slow(), events=events)
        assert observation_summary(events)["exit_code"] == 1
    assert db.execute("SELECT state FROM collection_jobs").fetchone() == ("exhausted",)
    assert not db.execute("SELECT id FROM detail_receipts").fetchall()


def test_p6_probe_disabled(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    monkeypatch.setattr(cli.PoliteSession, "get", lambda *_: pytest.fail("Outbound call"))
    assert cli.main(["probe", "https://www.chittorgarh.com/"]) == 1


def test_p7_historical_error_is_redacted(db):
    marker = "SYNTHETICSECRET"
    with db:
        ops.log(db, "calendar", AT, "fixture", f"https://example.test/?token={marker}", False)
    assert marker not in json.dumps(observe_once(db, AT, Feed()), default=str)
    assert marker in db.execute("SELECT message FROM refresh_log WHERE success=0").fetchone()[0]


@pytest.mark.parametrize("job", ["calendar", "subscriptions", "financials"])
def test_processes_share_collection_reservation(db, tmp_path, job):
    import os
    import subprocess
    import sys
    import time

    root = tmp_path / "worker"
    root.mkdir()
    started, release = root / "started", root / "release"
    path = db.execute("PRAGMA database_list").fetchone()[2]
    child = """
import json, sys, time
from datetime import datetime
from pathlib import Path
from pathlib import Path
from ipo_intel import operations as ops
from ipo_intel.store import Store

path, key, job, stamp, started, release = sys.argv[1:]
db = Store(path).con
at = datetime.fromisoformat(stamp)
class Feed:
    def fetch(self, *args):
        if not Path(started).exists():
            Path(started).touch()
            deadline = time.monotonic() + 10
            while not Path(release).exists() and time.monotonic() < deadline:
                time.sleep(.01)
        else:
            raise AssertionError("Second worker fetched")
        return {"sub_retail": 1}
    def fetch_active_ipo_schedule(self):
        self.fetch()
        return []
events = []
if job == "calendar":
    ops.refresh_calendar(db, True, Feed(), at, events=events)
else:
    ops.refresh_details(db, job == "subscriptions", Feed(), at, {key}, True, events=events)
print(json.dumps(events))
"""
    args = [sys.executable, "-c", child, path, KEY, job, (AT + timedelta(minutes=6)).isoformat(),
            str(started), str(release)]
    env = dict(os.environ, IPO_HOME=str(root), IPO_ENABLE_SCRAPERS="1")
    with subprocess.Popen(args, stdout=subprocess.PIPE, text=True, env=env) as first:
        try:
            deadline = time.monotonic() + 8
            while not started.exists() and first.poll() is None and time.monotonic() < deadline:
                time.sleep(.01)
            assert started.exists()
            second = subprocess.run(args, check=True, capture_output=True, text=True, env=env, timeout=8)
            assert json.loads(second.stdout)[0]["reason"] == "busy"
            with db:
                ops.log(db, "unrelated", AT, "fixture")
        finally:
            release.touch()
            output, _ = first.communicate(timeout=12)
    assert first.returncode == 0
    assert json.loads(output)[0]["result"] in ("empty", "partial")


@pytest.mark.parametrize("failure", [False, True])
def test_cli_real_runner_emits_committed_outcomes(db, monkeypatch, capsys, failure):
    from ipo_intel import observation_jobs

    class Source(Feed):
        def fetch_financials(self, *args):
            if failure:
                raise ObservationFetchError("http_503", retryable=True)
            return dict.fromkeys(ops.CORE_FINANCIALS, 10)

    monkeypatch.setattr(observation_jobs, "ChittorgarhFetcher", Source)
    monkeypatch.setattr(calendar, "now", lambda: AT)
    assert cli.main(["observe"]) == (2 if failure else 0)
    output = json.loads(capsys.readouterr().out)
    assert output["summary"]["failures"] == int(failure)
    assert sorted((job, success) for job, success in db.execute(
        "SELECT job,success FROM refresh_log WHERE job<>'calendar'"
    )) == [("financials", int(not failure)), ("subscriptions", 1)]


def test_cli_failed_receipt_rolls_back(db, monkeypatch, capsys):
    from ipo_intel import observation_jobs

    class Source(Feed):
        def fetch_financials(self, *args):
            return dict.fromkeys(ops.CORE_FINANCIALS, 10)

    db.execute("""CREATE TRIGGER interrupt_receipt BEFORE INSERT ON live_subscriptions
                  BEGIN SELECT RAISE(ABORT, 'synthetic write failure'); END""")
    monkeypatch.setattr(observation_jobs, "ChittorgarhFetcher", Source)
    clock = [AT]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    assert cli.main(["observe"]) == 1
    assert json.loads(capsys.readouterr().out)["summary"]["reason"] == "observation_run_failed"
    assert db.execute("SELECT job FROM detail_receipts").fetchall() == [("financials",)]
    db.execute("DROP TRIGGER interrupt_receipt")
    clock[0] += timedelta(minutes=3)
    assert cli.main(["observe"]) == 0
    assert db.execute("SELECT job FROM detail_receipts ORDER BY id").fetchall() == [
        ("financials",), ("subscriptions",)
    ]


def test_http_switch_checked_after_robots(monkeypatch):
    from ipo_intel.fetchers import FetchError
    from ipo_intel.fetchers.http import PoliteSession

    http = PoliteSession()
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")

    def disable(url):
        monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
        return True

    monkeypatch.setattr(http, "allowed", disable)
    monkeypatch.setattr(http.s, "get", lambda *args, **kw: pytest.fail("Outbound request"))
    with pytest.raises(FetchError, match="disabled"):
        http.get("https://www.chittorgarh.com/")


def test_concurrent_upgrade_of_wal_backup(tmp_path):
    import os
    import sqlite3
    import subprocess
    import sys

    original = tmp_path / "older.db"
    restored = tmp_path / "restored.db"
    migrated = tmp_path / "migrated.db"
    with sqlite3.connect(original) as source:
        source.execute("PRAGMA journal_mode=WAL")
        schema = Path(__file__).with_name("fixtures") / "observation_schemas" / "4bf30b2.sql"
        source.executescript(schema.read_text())
        source.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, json.dumps(ROW), ops.stamp(AT)))
        source.commit()
        expected = source.execute("SELECT * FROM ipos").fetchall()
        for path in (restored, migrated):
            with sqlite3.connect(path) as target:
                source.backup(target)

    child = """
import sys
from ipo_intel.store import Store
assert sys.stdin.readline() == 'start\\n'
db = Store(sys.argv[1]).con
assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
assert db.execute('PRAGMA foreign_key_check').fetchall() == []
"""
    root = tmp_path / "child"
    env = dict(os.environ, IPO_HOME=str(root))
    from contextlib import ExitStack
    with ExitStack() as stack:
        workers = [stack.enter_context(subprocess.Popen(
            [sys.executable, "-c", child, str(migrated)], env=env, stdin=subprocess.PIPE, text=True
        )) for _ in range(2)]
        for worker in workers:
            worker.stdin.write("start\n")
            worker.stdin.close()
        for worker in workers:
            assert worker.wait(timeout=12) == 0
    for _ in range(2):
        opened = Store(migrated).con
        assert opened.execute("SELECT * FROM ipos").fetchall() == expected
        opened.close()
    with sqlite3.connect(restored) as prior:
        assert prior.execute("SELECT * FROM ipos").fetchall() == expected
        assert not prior.execute("SELECT 1 FROM sqlite_master WHERE name='collection_contexts'").fetchall()
