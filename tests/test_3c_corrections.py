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


@pytest.mark.parametrize(("reason", "retryable"), [
    ("rate_limited", True), ("http_403", False), ("network_error", True), ("invalid_json", False)
])
def test_p2_ancillary_failure_preserves_first_scope(db, monkeypatch, reason, retryable):
    class Http:
        calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 2:
                raise ObservationFetchError(reason, retryable=retryable)
            return {"reportTableData": [{"~IPO": "New offer", "Opening Date": "24 Dec 2026",
                                          "Closing Date": "28 Dec 2026"}]}

    now = AT + timedelta(minutes=6)
    monkeypatch.setattr(calendar, "now", lambda: now)
    events = []
    result = ops.refresh_calendar(db, True, ChittorgarhFetcher(Http()), now, events=events)
    assert result["state"] == "partial"
    assert {row["name"] for row in result["items"]} == {"Example", "New offer"}
    assert observation_summary(events)["exit_code"] == 2
    assert [part["reason"] for part in events[0]["components"]] == [None, reason]
    assert events[0]["next_retry"] is not None if retryable else events[0]["next_retry"] is None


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


@pytest.mark.parametrize("revision", ["4bf30b2", "6d2f6cd", "8d30ecb", "d9dece9", "e62e49d", "ee2c24e"])
def test_concurrent_upgrade_of_wal_backup(tmp_path, revision):
    import os
    import sqlite3
    import subprocess
    import sys

    original = tmp_path / "older.db"
    restored = tmp_path / "restored.db"
    migrated = tmp_path / "migrated.db"
    with sqlite3.connect(original) as source:
        source.execute("PRAGMA journal_mode=WAL")
        schema = Path(__file__).with_name("fixtures") / "observation_schemas" / f"{revision}.sql"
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


def test_year_boundary_cli_recovery_timeline(db, monkeypatch, capsys):
    from collections import Counter
    from rehearsal_metrics import backup_metrics, report_metrics, storage_metrics
    import time
    from urllib.parse import urlsplit
    import requests
    from ipo_intel import config

    open_at = AT - timedelta(minutes=30)
    seven = open_at - timedelta(hours=3)
    clock = [seven]
    calls = []
    payload = {"reportTableData": [
        {"~IPO": f"Offer {n}", "Company": f'<a href="/ipo/test/{n}/">Offer {n}</a>',
         "Opening Date": "24 Dec 2026", "Closing Date": "24 Dec 2026",
         "Listing Date": "30 Dec 2026"} for n in (1, 2)
    ]}
    html = """<table><tr><th>Category</th><th>Subscription Times</th></tr>
              <tr><td>QIB</td><td>-</td></tr><tr><td>Retail</td><td>0</td></tr></table>
              <table><tr><th>Particulars</th><th>31 Mar 2026</th></tr>
              <tr><td>Total Income</td><td>20</td></tr><tr><td>Profit After Tax</td><td>5</td></tr>
              <tr><td>Net Worth</td><td>20</td></tr></table>"""

    class Response:
        encoding = "utf-8"

        def __init__(self, code, body="", headers=None):
            self.status_code = code
            self.body = body
            self.headers = headers or {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def iter_content(self, size):
            yield self.body.encode()

    def request(self, url, **kwargs):
        parts = urlsplit(url)
        if parts.path == "/robots.txt":
            calls.append((clock[0], "robots", parts.hostname))
            return Response(200, "User-agent: *\nAllow: /")
        if parts.hostname == "webnodejs.chittorgarh.com":
            year = "next" if "/2027/" in parts.path else "current"
            calls.append((clock[0], "calendar", year))
            if clock[0] == seven and year == "next":
                return Response(429, headers={"Retry-After": "600"})
            return Response(200, json.dumps(payload if year == "current" else {"reportTableData": []}))
        assert parts.hostname == "www.chittorgarh.com" and parts.path in ("/ipo/test/1/", "/ipo/test/2/")
        calls.append((clock[0], "detail", parts.path))
        if clock[0] == open_at and parts.path.endswith("/1/"):
            raise requests.Timeout("fixture")
        return Response(200, html)

    # Financials are seeded separately so the timeline isolates calendar and subscriptions.
    with db:
        db.execute("DELETE FROM refresh_log")
        ops.log(db, "calendar", seven - timedelta(days=1), "fixture")
        for n in (1, 2):
            row = dict(ROW, name=f"Offer {n}", source_id=str(n),
                       detail_url=f"https://www.chittorgarh.com/ipo/test/{n}/")
            db.execute("INSERT OR REPLACE INTO ipos VALUES (?,?,?,1)",
                       (f"chittorgarh:{n}", json.dumps(row), ops.stamp(seven - timedelta(days=1))))
            ops.save_financials(db, f"chittorgarh:{n}", dict.fromkeys(ops.CORE_FINANCIALS, 10),
                               seven - timedelta(hours=1), "fixture")

    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    monkeypatch.setattr(config, "MONITOR_FROM", "10:00")
    monkeypatch.setattr(config, "MONITOR_UNTIL", "17:00")
    monkeypatch.setattr(requests.Session, "get", request)
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", "1")
    page_count = db.execute("PRAGMA page_count").fetchone()[0]
    elapsed = time.monotonic()
    measured_before = storage_metrics(db, config.DB_PATH)
    reports = []
    # Expected sequence: prior complete day, partial day, blocked, recovered,
    # mixed open, retry, no-op, disabled, next-slot recovery, offline through close.
    timeline = [
        (seven - timedelta(minutes=5), 0, 0, "1"),
        (seven, 2, 6, "1"),
        (seven + timedelta(minutes=5), 0, 0, "1"),
        (seven + timedelta(minutes=10), 0, 3, "1"),
        (open_at, 2, 3, "1"),
        (open_at + timedelta(minutes=5), 0, 2, "1"),
        (open_at + timedelta(minutes=10), 0, 0, "1"),
        (AT, 0, 0, "0"),
        (AT + timedelta(minutes=5), 0, 3, "1"),
        (open_at + timedelta(hours=7, minutes=5), 0, 0, "1"),
    ]
    for now, code, expected_calls, enabled in timeline:
        clock[0] = now
        monkeypatch.setenv("IPO_ENABLE_AUTOMATION", enabled)
        previous = len(calls)
        assert cli.main(["observe", "--scheduled"]) == code
        result = json.loads(capsys.readouterr().out)
        reports.append(result)
        assert result["summary"]["exit_code"] == code
        assert len(calls) - previous == expected_calls, (now, calls[previous:])
    assert db.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone() == (2,)
    assert db.execute("SELECT COUNT(*) FROM subscription_snapshots").fetchone() == (0,)
    assert db.execute("SELECT COUNT(*) FROM predictions").fetchone() == (0,)
    for cutoff, expected_success in ((seven - timedelta(microseconds=1), None),
                                     (open_at + timedelta(minutes=5), ops.stamp(open_at + timedelta(minutes=5)))):
        prior_calls = len(calls)
        assert cli.main(["observation-lifecycle", "--issue", "chittorgarh:1",
                         "--as-of", cutoff.isoformat()]) == 0
        issue = json.loads(capsys.readouterr().out)
        successes = [r["last_success"] for r in issue["activity"] if r["job"] == "subscriptions"]
        assert max((v for v in successes if v), default=None) == expected_success
        assert len(calls) == prior_calls
    pages = db.execute("PRAGMA page_count").fetchone()[0] - page_count
    print(dict(simulated=str(timeline[-1][0] - timeline[0][0]), before=measured_before,
               after=storage_metrics(db, config.DB_PATH), recovery=backup_metrics(db, config.DB_PATH),
               requests=dict(Counter((purpose, route) for _, purpose, route in calls)),
               **report_metrics(reports)))
    print(f"10 scheduled checks, {len(calls)} HTTP calls, {pages} extra pages, {time.monotonic()-elapsed:.3f}s")


def test_cli_failure_log_error_preserves_earlier_commit(db, monkeypatch, capsys):
    from ipo_intel import observation_jobs

    class Source(Feed):
        def fetch_financials(self, *args):
            return dict.fromkeys(ops.CORE_FINANCIALS, 4)

        def fetch_subscriptions(self, *args):
            raise ObservationFetchError("http_503", retryable=True)

    db.execute("""CREATE TRIGGER interrupt_failure BEFORE INSERT ON refresh_log
                  WHEN NEW.success=0 BEGIN SELECT RAISE(ABORT, 'synthetic log failure'); END""")
    monkeypatch.setattr(observation_jobs, "ChittorgarhFetcher", Source)
    clock = [AT]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    assert cli.main(["observe"]) == 1
    assert json.loads(capsys.readouterr().out)["summary"]["reason"] == "observation_run_failed"
    assert db.execute("SELECT job FROM detail_receipts").fetchall() == [("financials",)]
    assert db.execute("SELECT state FROM collection_jobs WHERE job='subscriptions'").fetchone() == ("running",)
    db.execute("DROP TRIGGER interrupt_failure")
    monkeypatch.setattr(Source, "fetch_subscriptions", Feed.fetch)
    clock[0] += timedelta(minutes=3)
    assert cli.main(["observe"]) == 0
    assert db.execute("SELECT job FROM detail_receipts ORDER BY id").fetchall() == [
        ("financials",), ("subscriptions",)
    ]


@pytest.mark.parametrize(("args", "expected"), [
    (["probe", "https://www.chittorgarh.com/", "--ignore-robots"], 1),
    (["refresh-calendar", "--force"], 0),
    (["refresh-subscriptions"], 1),
    (["collect-history"], 2),
    (["observe", "--scheduled"], 0),
    (["observe", "--dry-run"], 0),
    (["observe"], 0),
    (["run", "Example", "--json"], 0),
])
def test_disabled_cli_makes_no_http_request(db, monkeypatch, capsys, args, expected):
    import requests
    from ipo_intel import config

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", "1")
    monkeypatch.setattr(calendar, "now", lambda: AT)
    monkeypatch.setattr(requests.Session, "request", lambda *args, **kwargs: pytest.fail("Live transport"))
    assert cli.main(args) == expected
    capsys.readouterr()
    assert not list(config.RAW_DIR.iterdir())


@pytest.mark.parametrize("returns_error", [False, True])
def test_expired_worker_cannot_affect_replacement(db, monkeypatch, returns_error):
    path = db.execute("PRAGMA database_list").fetchone()[2]
    other = Store(path).con
    clock = [AT]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])

    class Superseded:
        def fetch(self, *args):
            clock[0] += timedelta(seconds=125)
            assert ops.refresh_details(other, True, Feed(), clock[0]) == {KEY: "ok"}
            if returns_error:
                raise ObservationFetchError("http_503", retryable=True)
            return {"sub_retail": 99}

    events = []
    ops.refresh_details(db, True, Superseded(), events=events)
    assert observation_summary(events)["exit_code"] == 1
    assert db.execute("SELECT success FROM refresh_log WHERE job='subscriptions'").fetchall() == [(1,)]
    assert db.execute("SELECT state,attempts FROM collection_jobs").fetchone() == ("complete", 2)
    assert ops.live_subscription_fields(db, KEY, clock[0])["sub_retail"]["value"] == 0
    other.close()


def test_provider_pause_applies_across_windows(db):
    with db:
        db.execute("INSERT INTO collection_source_limits VALUES (?,?,?)",
                   ("www.chittorgarh.com", ops.stamp(AT), ops.stamp(AT + timedelta(minutes=35))))
    assert subscription_status(db, AT + timedelta(minutes=30)) == "skipped"
    assert ops.refresh_details(db, True, Feed(), AT + timedelta(minutes=30)) == {}
    assert subscription_status(db, AT + timedelta(minutes=35)) == "due"


def test_p9_late_failure_does_not_consume_new_slot(db, monkeypatch):
    class Feed:
        calls = 0

        def fetch(self, *args):
            self.calls += 1
            if self.calls == 1:
                clock[0] += timedelta(seconds=2)
            return {"sub_retail": 0}

    clock = [AT + timedelta(minutes=29, seconds=59)]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    feed = Feed()
    assert ops.refresh_details(db, True, feed)[KEY] != "ok"
    job = next(row for row in plan_jobs(db, clock[0]) if row["job"] == "subscriptions")
    assert job["status"] == "due"
    assert ops.refresh_details(db, True, feed)[KEY] == "ok"
    assert feed.calls == 2


def test_p10_force_reuses_current_financial_revision(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")

    class Feed:
        def fetch_active_ipo_schedule(self):
            return [ROW]

        def fetch(self, *args):
            return dict.fromkeys(ops.CORE_FINANCIALS, 10)

    with Store().con as con:
        feed = Feed()
        ops.refresh_calendar(con, fetcher=feed, instant=AT)
        assert ops.refresh_details(con, fetcher=feed, instant=AT + timedelta(seconds=1))[KEY] == "ok"
        assert ops.refresh_details(con, fetcher=feed, instant=AT + timedelta(minutes=1)) == {}
        assert ops.refresh_details(con, fetcher=feed, instant=AT + timedelta(minutes=2), force=True)[KEY] == "ok"


@pytest.mark.parametrize(("delta", "state"), [(0, None), (1, "suspended"), (1, "withdrawn"), (6, None)])
def test_detail_eligibility_matches_plan_and_dispatch(db, delta, state):
    at = AT + timedelta(days=delta)
    if state:
        with db:
            db.execute("UPDATE ipos SET data=? WHERE id=?",
                       (json.dumps(dict(ROW, source_status=state, closing_date="2026-12-28")), KEY))

    class Counting(Feed):
        calls = 0

        def fetch(self, *args):
            self.calls += 1
            return super().fetch(*args)

    feed = Counting()
    planned = {row["job"] for row in plan_jobs(db, at) if row["issue_id"] == KEY and row["status"] == "due"}
    for job in ("financials", "subscriptions"):
        prior = feed.calls
        result = ops.refresh_details(db, job == "subscriptions", feed, at)
        assert bool(result) == (feed.calls == prior + 1) == (job in planned)
    assert planned == ({"subscriptions", "financials"} if delta == 0 else set())


def test_financial_plan_and_dispatch_follow_material_revision(db):
    class Source:
        def __init__(self, **kwargs):
            self.terms = ROW | kwargs

        def fetch_active_ipo_schedule(self):
            return [self.terms]

        def fetch_financials(self, *args):
            return dict.fromkeys(ops.CORE_FINANCIALS, 10)

    def status(at):
        return next(row["status"] for row in plan_jobs(db, at) if row["job"] == "financials")

    initial = AT + timedelta(minutes=10)
    discovery = Source(price_band_high=100)
    ops.refresh_calendar(db, True, discovery, initial)
    assert status(initial) == "due"
    assert ops.refresh_details(db, fetcher=discovery, instant=initial) == {KEY: "ok"}
    assert status(initial) == "skipped"
    cosmetic_time = initial + timedelta(minutes=10)
    cosmetic = Source(name="Renamed", price_band_high=100)
    ops.refresh_calendar(db, True, cosmetic, cosmetic_time)
    assert status(cosmetic_time) == "skipped"
    assert not ops.refresh_details(db, fetcher=cosmetic, instant=cosmetic_time)
    revised_time = cosmetic_time + timedelta(minutes=10)
    revised = Source(price_band_high=101)
    ops.refresh_calendar(db, True, revised, revised_time)
    assert status(revised_time) == "due"
    assert ops.refresh_details(db, fetcher=revised, instant=revised_time) == {KEY: "ok"}
    assert status(revised_time) == "skipped"


@pytest.mark.parametrize("first", ["cli", "app"])
def test_streamlit_and_cli_compete_for_calendar(db, monkeypatch, capsys, first):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from streamlit.testing.v1 import AppTest

    clock = [AT]
    entered, release = Event(), Event()
    calls = []

    class Calendar(Feed):
        def fetch_active_ipo_schedule(self):
            calls.append(clock[0])
            assert len(calls) == 1 or release.is_set()
            entered.set()
            assert release.wait(12)
            return [ROW]

    monkeypatch.setattr(ops, "ChittorgarhFetcher", Calendar)
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    app = AppTest.from_file(str(Path(ops.__file__).with_name("app.py")), default_timeout=15).run()
    assert not app.exception
    button = next(button for button in app.button if button.label == "Refresh calendar")
    clock[0] += timedelta(minutes=6)

    def command():
        return cli.main(["refresh-calendar", "--force", "--skip-details"])

    def page():
        return button.click().run()

    with ThreadPoolExecutor(max_workers=1) as pool:
        winner = pool.submit(command if first == "cli" else page)
        try:
            assert entered.wait(12)
            if first == "cli":
                assert any("already in progress" in entry.value for entry in page().info)
            else:
                assert command() == 0
                assert json.loads(capsys.readouterr().out)["deferred"] == "busy"
        finally:
            release.set()
        winner.result(timeout=15)
    assert len(calls) == 1
    assert db.execute("SELECT COUNT(*) FROM refresh_log WHERE job='calendar'").fetchone() == (2,)
    clock[0] += timedelta(minutes=6)
    assert command() == 0
    assert len(calls) == 2


def test_distinct_issue_progresses_while_owner_waits(db):
    second = ROW | dict(source_id="2", detail_url="https://www.chittorgarh.com/ipo/test/2/")
    key = calendar.identity(second)
    with db:
        db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (key, json.dumps(second), ops.stamp(AT)))

    class Concurrent(Feed):
        def fetch(self, *args):
            path = db.execute("PRAGMA database_list").fetchone()[2]
            other = Store(path).con
            try:
                assert ops.refresh_details(other, True, Feed(), AT, {key}) == {key: "ok"}
            finally:
                other.close()
            return super().fetch(*args)

    assert ops.refresh_details(db, True, Concurrent(), AT, {KEY}) == {KEY: "ok"}


def test_forced_alias_worker_cannot_take_canonical_lease(db):
    alias = "chittorgarh:alias"
    with db:
        db.execute("INSERT INTO reviewed_source_aliases VALUES (?,?,?,?,?)",
                   (alias, KEY, ops.stamp(AT), "fixture", "same offer"))
    events = []

    class Winner(Feed):
        def fetch(self, *args):
            assert not ops.refresh_details(db, True, Feed(), AT, {alias}, True, events=events)
            return super().fetch(*args)

    assert ops.refresh_details(db, True, Winner(), AT, {KEY}) == {KEY: "ok"}
    assert [(event["issue_id"], event["reason"]) for event in events] == [(KEY, "busy")]


def test_p11_calendar_parser_cannot_commit_after_attempt_budget(monkeypatch):
    from ipo_intel import collection_control
    from ipo_intel.fetchers.http import ObservationSession

    begin = datetime(2026, 6, 24, 5, tzinfo=timezone.utc)
    elapsed = [0]
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(calendar, "now", lambda: begin + timedelta(seconds=elapsed[0]))
    monkeypatch.setattr(collection_control, "monotonic", lambda: elapsed[0])
    original = calendar.parse_feed

    def slow_parser(payload):
        elapsed[0] += 95
        return original(payload)

    class Session(ObservationSession):
        def get(self, *args, **kwargs):
            self.received_at = calendar.now()
            return {"reportTableData": [{"~IPO": "Synthetic", "Opening Date": "24 Jun 2026",
                                         "Closing Date": "29 Jun 2026"}]}

    monkeypatch.setattr(calendar, "parse_feed", slow_parser)
    with Store().con as con:
        events = []
        result = ops.refresh_calendar(con, fetcher=ChittorgarhFetcher(Session(con)), events=events)
        assert result["state"] == "unavailable"
        assert not result["items"]
        assert events[0]["result"] == "retry"
        assert events[0]["elapsed_ms"] == 95_000
        assert con.execute("SELECT COUNT(*) FROM ipos").fetchone() == (0,)


@pytest.mark.parametrize("failure", [408, 503, "timeout", "stalled_stream"])
def test_managed_retry_budget_survives_reopen(db, monkeypatch, failure):
    import requests

    from ipo_intel import collection_control, config
    from ipo_intel.fetchers.http import ObservationSession

    path = db.execute("PRAGMA database_list").fetchone()[2]
    clock = [AT]
    monotonic = [0]
    calls = []
    attempts = []
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    monkeypatch.setattr(collection_control, "monotonic", lambda: monotonic[0])
    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)

    class Response:
        status_code = failure if isinstance(failure, int) else 200
        headers = {}
        encoding = "UTF-8"

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def iter_content(self, size):
            monotonic[0] += 91
            yield b"late"

    def get(url, *, timeout, stream, allow_redirects):
        assert timeout == (5, 25) and stream and not allow_redirects
        calls.append(clock[0])
        if failure == "timeout":
            raise requests.Timeout("synthetic timeout")
        return Response()

    for moment in (0, 4, 5, 14, 15, 20):
        clock[0] = AT + timedelta(minutes=moment)
        con = Store(path).con
        try:
            http = ObservationSession(con)
            http.allowed = lambda *_: True
            http.s.get = get
            assert not any(value == "ok" for value in ops.refresh_details(
                con, True, ChittorgarhFetcher(http), events=attempts).values())
        finally:
            con.close()
    assert calls == [AT + timedelta(minutes=minute) for minute in (0, 5, 15)]
    performed = [event for event in attempts if event["started_at"]]
    assert [event["result"] for event in performed] == ["retry", "retry", "exhausted"]
    assert [event["requests"] for event in performed] == [1, 1, 1]


@pytest.mark.parametrize(("label", "multiple", "expected"), [
    ("QIB", "1.75", {"sub_qib": 1.75}), ("QIB", "-", {}),
    ("Retail", "0", {"sub_retail": 0}), ("NII", "-1.25", {"sub_nii": -1.25}),
])
def test_p8_subscription_uses_named_multiple_column(label, multiple, expected):
    from ipo_intel.fetchers import tables
    from ipo_intel.fetchers.chittorgarh import parse_subscription

    html = f"""<table><tr><th>Subscription (Times)</th><th>Category</th><th>Shares Bid</th></tr>
    <tr><td>{multiple}</td><td>{label}</td><td>12,500</td></tr></table>"""
    assert parse_subscription(tables.read_tables(html), require_structure=True) == expected


def test_p13_retry_report_respects_provider_deadline(db, monkeypatch):
    from ipo_intel.fetchers.http import ObservationSession

    class Limited:
        status_code = 429
        headers = {"Retry-After": "3600"}

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(calendar, "now", lambda: AT)
    http = ObservationSession(db)
    http.allowed = lambda *_: True
    http.s.get = lambda *args, **kwargs: Limited()
    events = []
    ops.refresh_details(db, True, ChittorgarhFetcher(http), events=events)
    blocked = ops.stamp(AT + timedelta(hours=1))
    assert events[0]["provider_retry_at"] == blocked
    assert events[0]["next_retry"] is None
    job = next(row for row in plan_jobs(db, AT + timedelta(seconds=1)) if row["job"] == "subscriptions")
    assert job["next_due_at"] == blocked


@pytest.mark.parametrize(("body", "valid"), [
    ("<html>Verify you are human</html>", False),
    ("<table><tr><th>IPO Details</th><th>Value</th></tr><tr><td>Issue Size</td><td>100</td></tr></table>", False),
    ("<table><tr><th>Particulars</th><th>31 Mar 2026</th></tr><tr><td>Net Worth</td><td>-</td></tr></table>", True),
])
def test_financial_observation_requires_statement_structure(db, body, valid):
    class Http:
        def get(self, *args, **kwargs):
            return body

    events = []
    ops.refresh_details(db, fetcher=ChittorgarhFetcher(Http()), instant=AT, events=events)
    assert events[0]["result"] == ("partial" if valid else "terminal")
    assert observation_summary(events)["exit_code"] == (0 if valid else 1)


def test_p12_historical_cutoff_hides_uncommitted_calendar_from_all_reads(monkeypatch):
    from ipo_intel.fetchers.http import ObservationSession
    from ipo_intel.observation_jobs import daily_source_quality

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    at = datetime(2026, 6, 24, 5, tzinfo=timezone.utc)
    clock = [at]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    original = calendar.parse_feed

    def delayed_parser(payload):
        clock[0] += timedelta(seconds=10)
        return original(payload)

    class Session(ObservationSession):
        def get(self, *args, **kwargs):
            self.received_at = clock[0]
            return {"reportTableData": [{"~IPO": "Synthetic", "Opening Date": "24 Jun 2026",
                                         "Closing Date": "29 Jun 2026"}]}

    monkeypatch.setattr(calendar, "parse_feed", delayed_parser)
    with Store().con as con:
        assert ops.refresh_calendar(con, fetcher=ChittorgarhFetcher(Session(con)))["state"] == "live"
        before = at + timedelta(seconds=2)
        assert not ops.tracked_issues(con, before)
        assert plan_jobs(con, before)[0]["status"] == "due"
        assert not daily_source_quality(con, at=before)["sources"]
        assert plan_jobs(con, clock[0])[0]["last_success_at"] == ops.stamp(at)
        assert len(ops.tracked_issues(con, clock[0])) == 1


@pytest.mark.parametrize(("month", "scopes"), [(12, (2026, 2027)), (1, (2027, 2026))])
@pytest.mark.parametrize("error", ["rate_limited", "http_403", "network_error", "invalid_json", None])
def test_calendar_scope_matrix_with_empty_primary(monkeypatch, month, scopes, error):
    import re

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    at = datetime(scopes[0], month, 7, 5, tzinfo=timezone.utc)
    clock = [at]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    visible = dict(ROW, opening_date=at.date().isoformat(), closing_date=at.date().isoformat(),
                   listing_date=(at + timedelta(days=3)).date().isoformat())

    class Initial:
        def fetch_active_ipo_schedule(self):
            return [visible]

    class Responses:
        def __init__(self, failure):
            self.failure = failure
            self.scopes = []
            self.received_at = None

        def get(self, url, as_json):
            assert as_json
            self.scopes.append(int(re.search(r"/(20[0-9]{2})/", url).group(1)))
            self.received_at = clock[0]
            if len(self.scopes) == 2 and self.failure:
                raise ObservationFetchError(self.failure, retryable=self.failure == "network_error")
            return {"reportTableData": []}

    with Store().con as con:
        ops.refresh_calendar(con, fetcher=Initial())
        clock[0] += timedelta(minutes=7)
        responses = Responses(error)
        events = []
        result = ops.refresh_calendar(con, True, ChittorgarhFetcher(responses), events=events)
        assert tuple(responses.scopes) == scopes
        assert result["state"] == ("partial" if error else "live")
        assert bool(result["items"]) == bool(error)
        assert observation_summary(events)["exit_code"] == (2 if error else 0)
        if error:
            clock[0] += timedelta(minutes=7)
            recovered = ops.refresh_calendar(con, True, ChittorgarhFetcher(Responses(None)))
            assert recovered["state"] == "live" and not recovered["items"]
        assert len(ops.tracked_issues(con, clock[0])) == 1


def test_p15_same_time_failed_attempt_does_not_replace_previous_success(db):
    from ipo_intel.observation_jobs import daily_source_quality

    class Complete(Feed):
        def fetch(self, *args):
            return dict.fromkeys(ops.SUB_COLS, 1)

    class Failed(Feed):
        def fetch(self, *args):
            raise ObservationFetchError("network_error", retryable=True)

    assert ops.refresh_details(db, True, Complete(), AT) == {KEY: "ok"}
    assert ops.refresh_details(db, True, Failed(), AT, force=True) == {KEY: "network_error"}
    source = next(row for row in daily_source_quality(db, at=AT)["sources"] if row["job"] == "subscriptions")
    assert source["attempts"] == 2 and source["failures"] == 1
    assert source["result"] == "failed"
    assert source["last_success"] == ops.stamp(AT)
    assert source["last_error"] == "network_error"
    assert source["fields_received"] == sorted(ops.SUB_COLS)


def test_cli_current_error_capture_is_sanitized(db, monkeypatch, capsys):
    from ipo_intel import observation_jobs
    from ipo_intel.fetchers import FetchError

    marker = "TEST_QUERY_SECRET"
    class Failure(Feed):
        def fetch(self, *args):
            raise FetchError(f"https://example.test/?token={marker} /Users/synthetic header=value")

    monkeypatch.setattr(observation_jobs, "ChittorgarhFetcher", Failure)
    monkeypatch.setattr(calendar, "now", lambda: AT)
    assert cli.main(["observe"]) == 1
    captured = capsys.readouterr()
    assert marker not in captured.out + captured.err
    assert json.loads(captured.out)["summary"]["failures"] == 2
    assert marker not in "\n".join(db.iterdump())


def test_cli_busy_and_pending_are_not_failed_attempts(db, monkeypatch, capsys):
    from ipo_intel import observation_jobs
    from ipo_intel.collection_control import Reservation, write_transaction

    class NeverFetch(Feed):
        def fetch(self, *args):
            pytest.fail("Busy work dispatched")

    with write_transaction(db):
        for job in ("subscriptions", "financials"):
            decision = ops.collection_decision(db, AT, item=ops.tracked_issue(db, KEY, AT), job=job)
            Reservation(db, job, KEY, decision.window, AT, source=decision.source, context=decision.context)
    monkeypatch.setattr(observation_jobs, "ChittorgarhFetcher", NeverFetch)
    monkeypatch.setattr(calendar, "now", lambda: AT)
    assert cli.main(["observe"]) == 0
    captured = capsys.readouterr()
    output = json.loads(captured.out)
    assert not captured.err
    assert output["summary"]["failures"] == 0
    assert any(job["status"] == "pending" for job in output["plan"])
    assert sum("busy" in job["reason"] for job in output["plan"]) == 2


@pytest.mark.parametrize("status", [302, 503])
def test_p14_ordinary_client_rechecks_live_switch_per_dispatch(monkeypatch, status):
    import requests

    from ipo_intel.fetchers import FetchError
    from ipo_intel.fetchers.http import PoliteSession

    http = PoliteSession(min_delay=0, keep_raw=False)
    calls = []

    def send(request, **kwargs):
        calls.append(request.url)
        response = requests.Response()
        response.request = request
        response.url = request.url
        response._content_consumed = True
        response._content = b"User-agent: *\nAllow: /"
        response.status_code = 200
        if not request.url.endswith("/robots.txt"):
            response.status_code = status
            response.headers["Location"] = "/next/"
            monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
        return response

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(http.s.get_adapter("https://"), "send", send)
    if status == 503:
        with pytest.raises(FetchError):
            http.get(ROW["detail_url"])
    else:
        with pytest.raises(FetchError, match="disabled"):
            http.get(ROW["detail_url"])
    assert calls == ["https://www.chittorgarh.com/robots.txt", ROW["detail_url"]]


def test_disabled_watch_and_streamlit_never_dispatch(db, monkeypatch, capsys):
    import requests
    from streamlit.testing.v1 import AppTest

    from ipo_intel import config

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")

    def unexpected(*args, **kwargs):
        pytest.fail("Outbound HTTP started with collection disabled")

    def stop(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", unexpected)
    with monkeypatch.context() as context:
        context.setattr(cli.time, "sleep", stop)
        assert cli.main(["watch", "Example"]) == 0
    assert "Refreshing" in capsys.readouterr().out
    app = AppTest.from_file(str(Path(ops.__file__).with_name("app.py")), default_timeout=15).run()
    assert not app.exception
    assert not any(button.label == "Refresh calendar" for button in app.button)
    assert not any(config.RAW_DIR.glob("**/*"))


@pytest.mark.parametrize("change", ["suspended", "withdrawn", "alias"])
def test_inflight_lifecycle_or_alias_change_rejects_old_receipt(db, monkeypatch, change):
    from ipo_intel.observation_jobs import reconcile_expectations

    clock = [AT]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    replacement = ROW | dict(source_id="2", detail_url="https://www.chittorgarh.com/ipo/test/2/")
    canonical = calendar.identity(replacement)

    class Amending(Feed):
        def fetch(self, *args):
            clock[0] += timedelta(seconds=1)
            with db:
                if change == "alias":
                    db.execute("INSERT INTO ipos VALUES (?,?,?,1)",
                               (canonical, json.dumps(replacement), ops.stamp(clock[0])))
                    db.execute("INSERT INTO reviewed_source_aliases VALUES (?,?,?,?,?)",
                               (KEY, canonical, ops.stamp(clock[0]), "fixture", "corrected identity"))
                else:
                    db.execute("UPDATE ipos SET data=? WHERE id=?",
                               (json.dumps(ROW | {"source_status": change}), KEY))
            if change == "alias":
                events = []
                assert not ops.refresh_details(db, True, Feed(), clock[0], {canonical}, events=events)
                assert events[0]["reason"] == "busy"
            return {"sub_retail": 99}

    assert ops.refresh_details(db, True, Amending(), issue_ids={KEY})[KEY] != "ok"
    assert not db.execute("SELECT * FROM live_subscriptions").fetchall()
    with db:
        reconcile_expectations(db, clock[0])
        counts = db.execute("SELECT COUNT(*) FROM expectation_supersessions").fetchone()
        reconcile_expectations(db, clock[0])
        assert db.execute("SELECT COUNT(*) FROM expectation_supersessions").fetchone() == counts
    if change == "alias":
        assert ops.refresh_details(db, True, Feed(), clock[0], {KEY}) == {canonical: "ok"}
    else:
        assert not ops.refresh_details(db, True, Feed(), clock[0], {KEY})


@pytest.mark.parametrize("failure", ["denied", "redirect_robots"])
def test_managed_denial_has_no_fallback_and_keeps_prior_values(db, monkeypatch, failure):
    from ipo_intel import config
    from ipo_intel.fetchers.http import ObservationSession

    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    assert ops.refresh_details(db, True, Feed(), AT) == {KEY: "ok"}
    now = AT + timedelta(minutes=30)
    monkeypatch.setattr(calendar, "now", lambda: now)
    http = ObservationSession(db)
    calls = []

    class Response:
        encoding = "UTF-8"

        def __init__(self, code, text="", headers=None):
            self.status_code, self.text, self.headers = code, text, headers or {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def iter_content(self, size):
            yield self.text.encode()

    def get(url, **kwargs):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return Response(200, "User-agent: *\nDisallow: /restricted/")
        assert url == ROW["detail_url"]
        if failure == "redirect_robots":
            return Response(302, headers={"Location": "/restricted/"})
        return Response(403)

    http.s.get = get
    events = []
    ops.refresh_details(db, True, ChittorgarhFetcher(http), events=events)
    assert events[0]["result"] == "terminal"
    assert observation_summary(events)["exit_code"] == 1
    assert calls == ["https://www.chittorgarh.com/robots.txt", ROW["detail_url"]]
    assert ops.live_subscription_fields(db, KEY, now)["sub_retail"]["observed_at"] == ops.stamp(AT)
    assert not ops.refresh_details(db, True, ChittorgarhFetcher(http), now + timedelta(minutes=6))
    assert len(calls) == 2


def test_same_clock_overlapping_force_observes_committed_winner(db, monkeypatch):
    from contextlib import contextmanager

    clock = AT + timedelta(minutes=6)
    normal_transaction = ops.write_transaction
    interleaved = False
    calls = []

    class Calendar(Feed):
        def fetch_active_ipo_schedule(self):
            calls.append(clock)
            return [ROW]

    @contextmanager
    def interleave_before_lock(connection):
        nonlocal interleaved
        if not interleaved:
            interleaved = True
            assert ops.refresh_calendar(db, True, Calendar(), clock)["state"] == "live"
        with normal_transaction(connection):
            yield

    monkeypatch.setattr(ops, "write_transaction", interleave_before_lock)
    result = ops.refresh_calendar(db, True, Calendar(), clock)
    assert result["deferred"] == "already_completed"
    assert calls == [clock]


def test_host_restriction_shared_without_blocking_other_host(db, monkeypatch):
    from ipo_intel import config
    from ipo_intel.collection_control import Reservation, write_transaction
    from ipo_intel.fetchers.http import ObservationSession

    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    other = Store(db.execute("PRAGMA database_list").fetchone()[2]).con
    calls = []

    class Response:
        encoding = "UTF-8"

        def __init__(self, status):
            self.status_code = status
            self.headers = {"Retry-After": "600"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def iter_content(self, size):
            yield b"{}"

    def get(url, **kwargs):
        calls.append(url)
        return Response(429 if url == ROW["detail_url"] else 200)

    def run(connection, job, source):
        with write_transaction(connection):
            claim = Reservation(connection, job, "", AT, AT)
        http = ObservationSession(connection)
        http.allowed = lambda *_: True
        http.s.get = get
        http.start(claim, lambda: AT, None)
        return http.get(source)

    other_host = "https://webnodejs.chittorgarh.com/test"
    try:
        with pytest.raises(ObservationFetchError, match="rate_limited"):
            run(db, "subscriptions", ROW["detail_url"])
        with pytest.raises(ObservationFetchError, match="source_cooldown"):
            run(other, "financials", ROW["detail_url"])
        assert run(other, "calendar", other_host) == "{}"
    finally:
        other.close()
    assert calls == [ROW["detail_url"], other_host]


def test_real_cli_empty_calendar_is_success(db, monkeypatch, capsys):
    from ipo_intel import observation_jobs

    class Empty(Feed):
        def fetch_active_ipo_schedule(self):
            return []

    at = AT + timedelta(days=1)
    monkeypatch.setattr(observation_jobs, "ChittorgarhFetcher", Empty)
    monkeypatch.setattr(calendar, "now", lambda: at)
    assert cli.main(["observe"]) == 0
    captured = capsys.readouterr()
    assert not captured.err
    report = json.loads(captured.out)
    assert report["summary"]["jobs"][0]["result"] == "empty"
    assert report["summary"]["failures"] == 0
    assert not report["results"]["calendar"]["items"]


def test_legacy_diagnostic_secret_hidden_from_ui_and_export(db, monkeypatch, capsys, tmp_path):
    from streamlit.testing.v1 import AppTest

    from ipo_intel import config

    marker = "SYNTHETIC_PRIVATE_TOKEN"
    at = AT + timedelta(seconds=1)
    monkeypatch.setattr(calendar, "now", lambda: at)
    with db:
        ops.log(db, "calendar", at, "fixture", f"/private/{marker}?token={marker}", False)
    app = AppTest.from_file(str(Path(ops.__file__).with_name("app.py")), default_timeout=15).run()
    assert not app.exception
    assert any("Last fetched" in item.value for item in app.caption)
    assert marker not in str(app)
    assert cli.main(["observation-quality"]) == 0
    captured = capsys.readouterr()
    assert marker not in captured.out + captured.err
    export = tmp_path / "evidence.json"
    assert cli.main(["export-observation-evidence", str(export)]) == 0
    assert marker not in export.read_text()
    assert not any(config.RAW_DIR.glob("**/*"))
    assert marker in db.execute("SELECT message FROM refresh_log WHERE success=0").fetchone()[0]


def test_zero_request_inline_cache_reports_real_provenance(db, monkeypatch):
    from ipo_intel import config
    from ipo_intel.fetchers.http import ObservationSession
    from ipo_intel.observation_jobs import daily_source_quality

    html = """<table><tr><th>Category</th><th>Subscription (Times)</th></tr>
    <tr><td>Retail</td><td>0</td></tr></table>
    <table><tr><th>Particulars</th><th>31 Mar 2026</th></tr>
    <tr><td>Total Income</td><td>20</td></tr><tr><td>Profit After Tax</td><td>5</td></tr>
    <tr><td>Net Worth</td><td>20</td></tr></table>"""

    class Response:
        status_code = 200
        headers = {}
        encoding = "UTF-8"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def iter_content(self, size):
            yield html.encode()

    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return Response()

    monkeypatch.setattr(calendar, "now", lambda: AT)
    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    http = ObservationSession(db)
    http.allowed = lambda *_: True
    http.s.get = get
    report = observe_once(db, fetcher=ChittorgarhFetcher(http))
    assert calls == [ROW["detail_url"]]
    assert [event["requests"] for event in report["summary"]["jobs"]] == [1, 0]
    source = next(item for item in daily_source_quality(db, at=AT)["sources"] if item["job"] == "subscriptions")
    assert source["last_success"] == ops.stamp(AT)
    assert source["last_requests"] == 0
    assert source["fields_received"] == ["sub_retail"]
    assert source["result"] == "partial"
    assert source["attempts"] == 1


def test_unreadable_supplied_multiple_is_not_a_sparse_success(db):
    class Http:
        def get(self, *args, **kwargs):
            return """<table><tr><th>Category</th><th>Subscription (Times)</th></tr>
                      <tr><td>Retail</td><td>Error code 123</td></tr></table>"""

    events = []
    ops.refresh_details(db, True, ChittorgarhFetcher(Http()), AT, events=events)
    assert events[0]["result"] == "terminal"
    assert not db.execute("SELECT COUNT(*) FROM detail_receipts").fetchone()[0]


@pytest.mark.parametrize(("before", "expected"), [(-1, False), (0, True), (30, True), (60, False)])
def test_verified_open_and_close_have_matching_plan_and_dispatch(db, before, expected):
    from ipo_intel.collection_evidence import import_evidence

    closes = AT + timedelta(minutes=60)
    imported = AT - timedelta(minutes=60)
    import_evidence(db, dict(schema_version=1, schedules=[
        dict(issue_id=KEY, source="exchange", revision="timed", published_at=imported.isoformat(),
             observed_at=imported.isoformat(), listing_date=ROW["listing_date"], bid_open=AT.isoformat(),
             session_opens=[AT.isoformat()], session_closes=[closes.isoformat()])
    ]), imported)
    now = AT + timedelta(minutes=before)
    planned = [row for row in plan_jobs(db, now) if row["job"] == "subscriptions"]
    assert any(row["status"] == "due" for row in planned) == expected
    assert bool(ops.refresh_details(db, True, Feed(), now)) == expected


def test_raw_weekend_and_financial_midnight_replan(db):
    monday = AT + timedelta(days=4)
    with db:
        db.execute("UPDATE ipos SET data=? WHERE id=?",
                   (json.dumps(ROW | {"closing_date": monday.date().isoformat()}), KEY))
    saturday = AT + timedelta(days=2)
    assert subscription_status(db, saturday) == "skipped"
    assert not ops.refresh_details(db, True, Feed(), saturday)
    assert subscription_status(db, monday) == "due"

    class Incomplete(Feed):
        def fetch(self, *args):
            return {"latest_net_worth_cr": 10}

    midnight = AT.replace(hour=18, minute=30)
    assert ops.refresh_details(db, fetcher=Incomplete(), instant=midnight - timedelta(seconds=1)) == {KEY: "ok"}
    assert next(job for job in plan_jobs(db, midnight) if job["job"] == "financials")["status"] == "due"
    assert ops.refresh_details(db, fetcher=Incomplete(), instant=midnight) == {KEY: "ok"}


def test_flag_change_while_waiting_for_host_spacing(db, monkeypatch):
    from ipo_intel.collection_control import Reservation, write_transaction
    from ipo_intel.fetchers import http

    with write_transaction(db):
        claim = Reservation(db, "calendar", "", AT, AT)
        db.execute("INSERT INTO collection_source_limits VALUES (?,?,NULL)",
                   ("www.chittorgarh.com", ops.stamp(AT + timedelta(seconds=2))))
    session = http.ObservationSession(db)
    session.start(claim, lambda: AT, None)
    session.allowed = lambda *_: True
    session.s.get = lambda *args, **kwargs: pytest.fail("HTTP started after disabling collection")
    with monkeypatch.context() as context:
        context.setattr(http.time, "sleep", lambda _: context.setenv("IPO_ENABLE_SCRAPERS", "0"))
        with pytest.raises(ObservationFetchError, match="live_collection_disabled"):
            session.get(ROW["detail_url"])
    assert session.requests == 0
