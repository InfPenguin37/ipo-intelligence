"""Offline full-day rehearsal with managed HTTP, normal CLI and a crashed worker."""

import json
import os
import subprocess
import sys
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from datetime import datetime, timedelta
from pathlib import Path
from time import monotonic
from urllib.parse import urlsplit

import requests

from ipo_intel import calendar, cli, config, operations
from ipo_intel.collection_evidence import import_evidence
from ipo_intel.observation_jobs import daily_source_quality, reconcile_expectations
from ipo_intel.store import Store


HTML = """<table><tr><th>Category</th><th>Subscription (Times)</th><th>Shares Bid</th></tr>
<tr><td>Retail</td><td>0</td><td>12500</td></tr></table>
<table><tr><th>Particulars</th><th>31 Mar 2026</th></tr>
<tr><td>Total Income</td><td>20</td></tr><tr><td>Profit After Tax</td><td>5</td></tr>
<tr><td>Net Worth</td><td>20</td></tr></table>"""
ROBOTS = "User-agent: *\nAllow: /"
COMMAND = ["observe", "--scheduled"]


class Response:
    encoding = "utf-8"

    def __init__(self, body="", *, status=200, headers=None):
        self.body = body
        self.status_code = status
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_content(self, size):
        yield self.body.encode()


def crash_after_subscription_write():
    """Executed in a separate process sharing the synthetic database."""
    from unittest.mock import patch

    at = datetime.fromisoformat(sys.argv[-1])
    real_save = operations.save_subscription

    def fetch(session, url, **kwargs):
        path = urlsplit(url).path
        print(path, flush=True)
        assert path in {"/robots.txt", "/ipo/test/1/"}
        return Response(ROBOTS if path == "/robots.txt" else HTML)

    def stop_inside_transaction(*args, **kwargs):
        real_save(*args, **kwargs)
        os._exit(23)

    with patch.object(calendar, "now", return_value=at), patch.object(requests.Session, "get", fetch):
        with patch.object(operations, "save_subscription", stop_inside_transaction):
            cli.main(COMMAND)


def test_full_bidding_day_crash_contention_and_recovery(monkeypatch, capsys):
    from rehearsal_metrics import backup_metrics, report_metrics, storage_metrics

    def at(hour, minute=0):
        return datetime(2026, 11, 24, hour, minute, tzinfo=calendar.IST)

    opening, closing = at(10), at(17)
    listing_date = "2026-11-30"
    clock = [at(6, 55)]
    calls = []
    reports = []
    contenders = []
    payload = {"reportTableData": [
        {"~IPO": f"Offer {n}", "Company": f'<a href="/ipo/test/{n}/">Offer {n}</a>',
         "Opening Date": "24 Nov 2026", "Closing Date": "24 Nov 2026", "Listing Date": "30 Nov 2026"}
        for n in (1, 2)
    ]}

    def request(session, url, **kwargs):
        parts = urlsplit(url)
        if parts.path == "/robots.txt":
            calls.append((clock[0], parts.hostname, "robots"))
            return Response(ROBOTS)
        if parts.hostname == "webnodejs.chittorgarh.com":
            calls.append((clock[0], parts.hostname, "calendar"))
            if clock[0] == at(7):
                raise requests.Timeout("synthetic calendar timeout")
            return Response(json.dumps(payload))
        assert parts.hostname == "www.chittorgarh.com"
        if url == config.URLS["ipo_list"]:
            calls.append((clock[0], parts.hostname, "fallback"))
            return Response('<div class="content-text"><p>Current mainboard active IPOs '
                            '<a href="/ipo/test/1/">Offer 1</a></p></div>')
        assert parts.path in {"/ipo/test/1/", "/ipo/test/2/"}
        calls.append((clock[0], parts.hostname, parts.path))
        if clock[0] == opening and parts.path.endswith("/1/"):
            raise requests.Timeout("synthetic detail timeout")
        if clock[0] == at(10, 30) and parts.path.endswith("/1/"):
            return Response(status=429, headers={"Retry-After": "1860"})
        if clock[0] == at(12) and parts.path.endswith("/1/"):
            # A second CLI opens an independent connection while the first is in HTTP.
            output = StringIO()
            with redirect_stdout(output):
                assert cli.main(COMMAND) == 0
            contender = json.loads(output.getvalue())
            assert any("busy" in job["reason"] for job in contender["plan"])
            assert [job["issue_id"] for job in contender["summary"]["jobs"]] == ["chittorgarh:2"]
            contenders.append(contender)
        return Response(HTML)

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    monkeypatch.setattr(config, "MONITOR_FROM", "10:00")
    monkeypatch.setattr(config, "MONITOR_UNTIL", "17:00")
    monkeypatch.setattr(requests.Session, "get", request)
    db = Store().con
    db.execute("PRAGMA journal_mode=WAL")
    with db:
        operations.log(db, "calendar", at(7) - timedelta(days=1), "fixture")

    def storage():
        dbfile = config.DB_PATH
        wal = dbfile.with_name(dbfile.name + "-wal")
        return (db.execute("PRAGMA page_count").fetchone()[0], dbfile.stat().st_size,
                wal.stat().st_size if wal.exists() else 0)

    before = storage()
    measured_before = storage_metrics(db, config.DB_PATH)
    start = monotonic()
    # Calendar at 07:00 and 07:05, current-slot retries at 10:05,
    # host cooldown to 11:01, lease recovery at 11:35 and usual half hours.
    # Skip invocations during downtime, ending one interval after close.
    planned_calls = {
        at(7): (2, 4), at(7, 5): (0, 5), opening: (2, 3), at(10, 5): (0, 2),
        at(10, 30): (1, 2), at(11, 5): (0, 3), at(11, 30): (0, 2), at(11, 35): (0, 2),
        **{at(hour, minute): (0, 3) for hour in range(12, 16) for minute in (0, 30)},
        at(12): (0, 4), at(16): (0, 3),
    }
    disabled = at(10, 25)
    offline = {at(*divmod(minute, 60)) for minute in range(16 * 60 + 5, 17 * 60 + 1, 5)}

    def run(now, expected, *, enabled=True):
        clock[0] = now
        monkeypatch.setenv("IPO_ENABLE_AUTOMATION", "1" if enabled else "0")
        previous = len(calls)
        actual = cli.main(COMMAND)
        report = json.loads(capsys.readouterr().out)
        assert (actual, len(calls) - previous) == expected, (now, report.get("summary"))
        assert report["summary"]["exit_code"] == actual
        reports.append(report)
        return report

    for n in range(int((at(17, 5) - clock[0]).total_seconds() // 300) + 1):
        now = at(6, 55) + timedelta(minutes=5 * n)
        if now in offline:
            continue
        if now == at(11, 30):
            crashed = subprocess.run(
                [sys.executable, "-c",
                 "import runpy; runpy.run_path(__import__('sys').argv[1])['crash_after_subscription_write']()",
                 str(Path(__file__)), now.isoformat()],
                env=dict(os.environ, IPO_HOME=str(config.DATA.parent), IPO_ENABLE_AUTOMATION="1",
                         IPO_REQUEST_DELAY_S="0", IPO_MONITOR_FROM="10:00", IPO_MONITOR_UNTIL="17:00"),
                capture_output=True, text=True, timeout=20,
            )
            assert crashed.returncode == 23, crashed.stderr
            assert crashed.stdout.splitlines() == ["/robots.txt", "/ipo/test/1/"]
            assert db.execute("SELECT state FROM collection_jobs WHERE job='subscriptions' AND issue_id='chittorgarh:1'").fetchone() == ("running",)
            assert db.execute("SELECT COUNT(*) FROM detail_receipts WHERE observed_at=? AND job='subscriptions'",
                              (operations.stamp(now),)).fetchone() == (0,)
        report = run(now, planned_calls.get(now, (0, 0)), enabled=now != disabled)
        if now == at(7, 5):
            assert len(report["results"]["financials"]) == 2
            import_evidence(db, dict(schema_version=1, schedules=[
                dict(issue_id=f"chittorgarh:{n}", source="exchange", revision="day-1",
                     listing_date=listing_date, bid_open=opening.isoformat(),
                     session_opens=[opening.isoformat()], session_closes=[closing.isoformat()],
                     published_at=now.isoformat(), observed_at=now.isoformat())
                for n in (1, 2)
            ]), now)
        if now in (at(11, 30), at(11, 35)):
            active = [job for job in report["summary"]["jobs"] if job["job"] == "subscriptions"]
            assert [job["issue_id"] for job in active] == [f"chittorgarh:{2 if now == at(11, 30) else 1}"]
            assert active[0]["attempt"] == (1 if now == at(11, 30) else 2)
        if now in (opening, at(10, 5), at(11, 35)):
            run(now, (0, 0))

    assert len(contenders) == 1
    reports.extend(contenders)
    after = storage()
    measured_after = storage_metrics(db, config.DB_PATH)
    recovery = backup_metrics(db, config.DB_PATH)
    db.close()
    reopened = Store().con
    try:
        assert reopened.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert reopened.execute("SELECT COUNT(*) FROM predictions").fetchone() == (0,)
        assert reopened.execute("SELECT COUNT(*) FROM subscription_snapshots").fetchone() == (0,)
        assert reopened.execute("SELECT COUNT(*) FROM live_subscriptions").fetchone() == (2,)
        visible = [row for row in operations.tracked_issues(reopened, at(17, 5)) if row["visible"]]
        assert {row["name"] for row in visible} == {"Offer 1", "Offer 2"}
        assert all(row["issue_id"] in {"chittorgarh:1", "chittorgarh:2"} for row in visible)
        quality = daily_source_quality(reopened, at=at(17, 5))
        final = [row for row in quality["sources"] if row["job"] == "subscriptions"]
        assert len(final) == 2
        assert all(row["last_success"] == operations.stamp(at(16)) for row in final)
        assert all(row["fields_received"] == ["sub_retail"] and row["result"] == "partial" for row in final)
        frozen = reopened.execute("SELECT * FROM collection_decisions ORDER BY issue_id,checkpoint").fetchall()
        with reopened:
            reconcile_expectations(reopened, at(17, 5))
            reconcile_expectations(reopened, at(17, 5))
        assert reopened.execute("SELECT * FROM collection_decisions ORDER BY issue_id,checkpoint").fetchall() == frozen
    finally:
        reopened.close()
    for cutoff in (at(7, 5), at(17, 5)):
        assert cli.main(["observation-lifecycle", "--issue", "chittorgarh:1",
                         "--as-of", cutoff.isoformat()]) == 0
        inspected = json.loads(capsys.readouterr().out)
        assert inspected["discovery"]["observed_at"] == operations.stamp(at(7, 5))
        assert inspected["milestones"] == []
        assert ("sub_retail" in inspected["subscriptions"]["fields"]) == (cutoff == at(17, 5))
    assert len(calls) == 51
    purposes = Counter((host, purpose) for _, host, purpose in calls)
    outcomes = Counter(report["summary"]["exit_code"] for report in reports)
    print(dict(before=measured_before, after=measured_after, recovery=recovery, **report_metrics(reports)))
    print(f"{len(reports)} completed invocations, exit codes {dict(outcomes)}, "
          f"{len(calls)} HTTP calls plus 2 from crashed worker, calls {dict(purposes)}, "
          f"storage (pages, DB bytes, WAL bytes) {before} to {after}, "
          f"{(at(17, 5) - at(6, 55))} simulated, {monotonic() - start:.3f}s elapsed")
