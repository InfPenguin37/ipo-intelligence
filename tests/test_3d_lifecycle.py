"""Offline managed HTTP and CLI rehearsal with a fixed IST clock."""
from collections import Counter
from datetime import datetime, timedelta
import json
import sqlite3
from time import monotonic
from urllib.parse import urlsplit

import pytest
import requests

from ipo_intel import calendar, cli, config, operations, tracking
from ipo_intel.store import Store
from test_3c_bidding_day import HTML, ROBOTS, Response
from test_3d_settlement import KEY


def at(day, hour, minute=0):
    return datetime(2026, 4, day, hour, minute, tzinfo=calendar.IST)


@pytest.fixture
def rehearsal(monkeypatch, capsys, tmp_path):
    from test_3d_report import forbidden

    root = tmp_path / "stage"
    monkeypatch.setattr(config, "DB_PATH", root / "data" / "ipo.db")
    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", "0")
    monkeypatch.setattr(tracking, "load_models", forbidden)
    monkeypatch.setattr(tracking, "predict_one", forbidden)
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", forbidden)
    now = [at(6, 7, 5)]
    calls, invocations = [], []
    issues = [{"~IPO": f"Example {n}", "Company": f'<a href="/ipo/offer/{n}/">Example {n}</a>',
               "Opening Date": "6 Apr 2026", "Closing Date": "9 Apr 2026", "Listing Date": "10 Apr 2026",
               "Listing at": "NSE,BSE"} for n in (50, 51)]

    def fetch(self, url, **kwargs):
        parts = urlsplit(url)
        calls.append((now[0], parts.hostname, parts.path))
        if parts.path == "/robots.txt":
            return Response(ROBOTS)
        if parts.hostname == "webnodejs.chittorgarh.com" and "/2026/" in parts.path:
            return Response(json.dumps(dict(reportTableData=issues, totalRecords=len(issues))))
        assert parts.path in {"/ipo/offer/50/", "/ipo/offer/51/"}
        if now[0] == at(6, 10):
            return Response(HTML.replace("</table>", "<tr><td>QIB</td><td>12</td><td>17</td></tr></table>", 1)
                            .replace("<td>Retail</td><td>0</td>", "<td>Retail</td><td>5</td>"))
        if now[0] in (at(6, 10, 30), at(6, 11)):
            return Response(HTML.replace("<td>Retail</td><td>0</td>",
                            f"<td>QIB</td><td>{-1 if now[0].hour == 11 else 0}</td>"))
        return Response(HTML)

    monkeypatch.setattr(requests.Session, "get", fetch)
    monkeypatch.setattr(calendar, "now", lambda: now[0])

    def run(when, *args, code=0):
        now[0] = when
        actual = cli.main(list(args))
        output = capsys.readouterr()
        assert actual == code, (args, actual, output)
        decoded = json.loads(output.out) if output.out else None
        invocations.append((args[0], actual, (decoded or {}).get("summary", {}).get("jobs", [])))
        return decoded

    return run, root, calls, invocations, issues


def test_multiday_lifecycle_restart_and_copy_only_correction(rehearsal, tmp_path, capsys):
    run_multiday(rehearsal, tmp_path, capsys)


def run_multiday(rehearsal, tmp_path, capsys, publication=None, *, scoped=False):
    run, root, calls, invocations, _ = rehearsal
    if scoped:
        original_run = run

        def run(when, command, *args, **kwargs):
            if command == "observe":
                if when == at(6, 7, 5):
                    original_run(when, "refresh-calendar", "--skip-details")
                args = ("--issue", KEY, *args)
            return original_run(when, command, *args, **kwargs)
    start = monotonic()
    schedule_path = tmp_path / "schedules.json"
    confirmation_path = tmp_path / "confirmation.csv"
    outcome_path = tmp_path / "outcome.csv"
    expected_keys = (KEY, "chittorgarh:51")
    days = (6, 8, 9)
    discovered = at(6, 7, 5)
    imported = at(6, 7, 10)

    def meta(key, revision, when):
        return dict(issue_id=key, source="Synthetic notice", revision=revision,
                    published_at=when.isoformat(), observed_at=when.isoformat())

    def import_json(when, **blocks):
        schedule_path.write_text(json.dumps(dict(schema_version=1, **blocks)))
        return run(when, "import-observation-evidence", str(schedule_path))

    def inspect(when, cutoff=None):
        return run(when, "observation-lifecycle", "--issue", KEY, "--as-of", (cutoff or when).isoformat())

    def confirm(day, hour, minute, cp, code=0):
        when = at(day, hour, minute)
        confirmation_path.write_text(
            "issue_id,checkpoint,source,revision,published_at,observed_at,session_close,sub_retail\n"
            f"{KEY},{cp},Synthetic notice,{cp},{when.isoformat()},{when.isoformat()},{at(day,17).isoformat()},0\n")
        return run(when, "refresh-subscriptions", "--confirm", str(confirmation_path), code=code)

    def settlement(when, final="", nse="", bse=""):
        outcome_path.write_text(
            "issue_id,listing_date,exchanges,final_issue_price,nse_open,bse_open,outcome_source,observed_at\n"
            f'{KEY},2026-04-10,"NSE,BSE",{final},{nse},{bse},Synthetic exchange,{when.isoformat()}\n')
        return run(when, "refresh-outcomes", str(outcome_path))[KEY]

    assert run(discovered, "observe")["summary"]["exit_code"] == 0
    if publication:
        publication("discovery", discovered)
    from rehearsal_metrics import storage_metrics

    keeper = Store().con
    try:
        assert keeper.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        before = storage_metrics(keeper, config.DB_PATH)
    finally:
        keeper.close()
    schedules = [dict(meta(key, "schedule", imported), listing_date="2026-04-10",
                      bid_open=at(6, 10).isoformat(), session_opens=[at(d, 10).isoformat() for d in days],
                      session_closes=[at(d, 17).isoformat() for d in days]) for key in expected_keys]
    terms = [dict(meta(KEY, "terms", imported), feature=field, basis=basis, value=value)
             for field, basis, value in [("price_band_high", "published_upper_band", 100),
                                         ("issue_size_cr", "offer_terms", 400)]]
    assert import_json(imported, schedules=schedules, observations=terms)["inserted"] == 4
    assert import_json(imported, schedules=schedules, observations=terms)["inserted"] == 0
    assert run(at(6, 8, 30), "observe")["summary"]["exit_code"] == 0
    run(at(6, 8, 35), "observe")
    r = inspect(at(6, 8, 35))
    assert r["discovery"]["before_bid_open"]
    assert r["milestones"] == []
    assert [cp["reason"] for cp in r["checkpoints"]] == ["model_withheld"]
    run(at(6, 10), "observe")
    previous = len(calls)
    run(at(6, 10, 5), "observe")
    assert len(calls) == previous
    imp = at(6, 10, 10)
    import_json(imp, subscription_milestones=[dict(meta(KEY, "opening", imp), milestone="opening",
                    event_at=at(6, 10).isoformat(), values={"sub_qib": 12})])
    run(at(6, 10, 30), "observe")
    assert inspect(at(6, 10, 30))["subscriptions"]["fields"]["sub_qib"]["value"] == 0
    run(at(6, 11), "observe")
    fields = inspect(at(6, 11))["subscriptions"]["fields"]
    assert fields["sub_qib"]["value"] == -1
    assert fields["sub_retail"]["value"] == 5
    assert fields["sub_retail"]["observed_at"] == operations.stamp(at(6, 10))
    if publication:
        publication("partial", at(6, 11))
    confirm(6, 16, 59, "day_1_close", code=1)
    assert confirm(6, 17, 30, "day_1_close")["confirmed"] == 1
    run(at(6, 17, 30), "observe")
    previous = len(calls)
    run(at(7, 10, 30), "observe")
    assert all("/ipo/offer/" not in path for _, _, path in calls[previous:])
    run(at(8, 10), "observe")
    second = at(8, 17, 30)
    assert import_json(second, observations=[dict(meta(KEY, "day_2_close", second),
        feature="sub_retail", value=0, basis="confirmed_subscription", checkpoint="day_2_close",
        session_close=at(8, 17).isoformat())])["inserted"] == 1
    assert confirm(8, 17, 30, "day_2_close")["confirmed"] == 0
    run(second, "observe")
    confirm(9, 11, 30, "final_subscription", code=1)
    run(at(9, 11, 30), "observe")
    previous = len(calls)
    run(at(9, 17), "observe")
    assert len(calls) == previous
    assert confirm(9, 17, 30, "final_subscription")["confirmed"] == 1
    run(at(9, 17, 30), "observe")

    def frozen(db):
        return db.execute("SELECT * FROM checkpoint_decision_revisions ORDER BY checkpoint,event_at").fetchall()

    with Store().con as db:
        decisions = frozen(db)
        assert len(decisions) == 4
        assert all(json.loads(row[-1])["features"]["price_band_high"]["value"] == 100 for row in decisions)
    amended = at(9, 17, 45)
    updates = [
        dict(meta(KEY, "updated", amended), feature="price_band_high", basis="published_upper_band", value=103),
        dict(meta(KEY, "revised-final", amended), feature="sub_retail", basis="confirmed_subscription",
             checkpoint="final_subscription", session_close=at(9, 17).isoformat(), value=7),
    ]
    assert import_json(amended, observations=updates)["inserted"] == 2
    assert import_json(amended, observations=updates)["inserted"] == 0
    current = inspect(amended)
    finals = [r for r in current["milestones"] if "final" in r["roles"]]
    assert [r["values"]["sub_retail"] for r in finals] == [0, 7]
    assert finals[-1]["observed_at"] == operations.stamp(amended)
    assert current["subscriptions"]["fields"]["sub_retail"]["value"] == 7
    from ipo_intel.collection_evidence import selected_at
    with Store().con as db:
        terms = selected_at(db, KEY, "final_subscription", amended, at(9, 17))
        assert terms["price_band_high"]["value"] == 103
        assert terms["price_band_high"]["revision"] == "updated"
        assert terms["sub_retail"]["value"] == 7
        assert frozen(db) == decisions
    if publication:
        publication("milestones", amended)
    assert settlement(at(10, 9), final=98) == "Pending NSE opening price"
    assert settlement(at(10, 9, 30), bse=122) == "Pending NSE opening price"
    assert inspect(at(10, 9, 30))["outcome"]["listing_open_gain_rupees"] is None
    if publication:
        publication("pending", at(10, 9, 30))
    assert settlement(at(10, 10), nse=120)["listing_open_gain_rupees"] == 22
    r = inspect(at(10, 10))
    assert r["outcome"]["listing_open_gain_pct"] == pytest.approx(22.4489795918)
    assert [cp["reason"] for cp in r["checkpoints"]] == ["model_withheld"] * 4
    if publication:
        publication("settled", at(10, 10))
    assert settlement(at(10, 11), nse=121)["listing_open_gain_rupees"] == 23
    assert settlement(at(10, 11), nse=121) == "Unchanged"
    if publication:
        publication("corrected", at(10, 11))
    assert inspect(at(10, 11), at(10, 10))["outcome"] == r["outcome"]
    assert not any(job["job"] in ("financials", "subscriptions") and job["issue_id"] == KEY
                   for job in run(at(10, 11), "observe", "--dry-run")["plan"])
    assert run(at(10, 11), "observation-quality", "--date-basis", "activity")["activity"]
    assert run(at(10, 11), "observation-quality")["outcome_counts"]["verified"] == 1
    export = tmp_path / "evidence.json"
    run(at(10, 11), "export-observation-evidence", str(export))
    assert len(json.loads(export.read_text())["decisions"]) == 4
    path = root / "restore.db"
    with Store().con as db, sqlite3.connect(path) as backup:
        restore_start = monotonic()
        db.backup(backup)
        assert backup.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert backup.execute("PRAGMA foreign_key_check").fetchall() == []
        assert frozen(db) == decisions == frozen(backup)
        assert db.execute("SELECT count(*) FROM predictions").fetchone() == (0,)
        assert db.execute("SELECT count(*) FROM subscription_snapshots").fetchone() == (0,)
        assert db.execute("SELECT count(*) FROM listing_outcomes").fetchone() == (2,)
        if scoped:
            assert not db.execute("SELECT 1 FROM detail_receipts WHERE issue_id=?", (expected_keys[1],)).fetchone()
            assert not db.execute("SELECT 1 FROM collection_jobs WHERE issue_id=?", (expected_keys[1],)).fetchone()
        after = storage_metrics(db, config.DB_PATH)
        assert tracking.record_outcome(backup, dict(issue_id=KEY, listing_date="2026-04-10",
            outcome_source="Synthetic exchange", nse_open=123), at(10, 12))["listing_open_gain_rupees"] == 25
        assert operations.settlement_at(db, KEY, at(10, 12))[0][5] == 121
        restored = monotonic() - restore_start
    with capsys.disabled():
        print(dict(simulated=str(at(10, 12)-discovered), elapsed_s=round(monotonic()-start, 3),
                   invocations=dict(Counter(f"{cmd}/{code}" for cmd, code, _ in invocations)),
                   jobs=dict(Counter(f"{job['job']}/{job['result']}" for _, _, jobs in invocations for job in jobs)),
                   requests=dict(Counter(f"{host}/{ 'robots' if path == '/robots.txt' else 'data'}"
                                         for _, host, path in calls)), storage=[before, after],
                   backup_bytes=path.stat().st_size, restore_and_check_s=round(restored, 3)))


def test_partial_calendar_and_malformed_detail_allow_independent_work(rehearsal, monkeypatch):
    run_partial_calendar(rehearsal, monkeypatch)


def run_partial_calendar(rehearsal, monkeypatch, *, timeout=False):
    run, _, calls, _, issues = rehearsal
    run(at(6, 7, 5), "observe")
    original_get = requests.Session.get

    def damaged(self, url, **kwargs):
        if url == config.URLS["ipo_schedule"].format(year=2026, financial_year="2026-27"):
            calls.append((at(8, 10), urlsplit(url).hostname, urlsplit(url).path))
            return Response(json.dumps(dict(reportTableData=issues[:1], totalRecords=2)))
        if url.endswith("/ipo/offer/50/"):
            calls.append((at(8, 10), urlsplit(url).hostname, urlsplit(url).path))
            if timeout:
                raise requests.Timeout("fictional detail timeout")
            result = requests.Response()
            result._content = b"unreadable"
            result._content_consumed = True
            result.encoding = "fixture-invalid"
            result.status_code = 200
            return result
        return original_get(self, url, **kwargs)

    with monkeypatch.context() as branch:
        branch.setattr(requests.Session, "get", damaged)
        report = run(at(8, 10), "observe", code=2)
    jobs = report["summary"]["jobs"]
    assert [(job["job"], job["result"]) for job in jobs] == [
        ("calendar", "partial"), ("subscriptions", "retry" if timeout else "terminal"), ("subscriptions", "partial")]
    assert run(at(8, 10), "observation-lifecycle", "--issue",
               "chittorgarh:51")["subscriptions"]["fields"]["sub_retail"]["value"] == 0
    after = run(at(8, 10, 30), "observe")
    assert after["results"]["subscriptions"][KEY] == "ok"
    with Store().con as db:
        assert not db.execute("SELECT 1 FROM collection_jobs WHERE state='running'").fetchone()
        assert db.execute("SELECT active FROM ipos WHERE id=?", ("chittorgarh:51",)).fetchone() == (1,)


@pytest.mark.parametrize("session_count", [1, 2, 4])
def test_lifecycle_short_and_long_schedules(rehearsal, tmp_path, session_count):
    run, _, calls, _, issues = rehearsal
    days = [6, 7, 8, 9][:session_count]
    issues[0]["Closing Date"] = f"{days[-1]} Apr 2026"
    run(at(6, 7, 5), "observe")
    when = at(6, 7, 10).isoformat()
    schedule = dict(issue_id=KEY, source="Synthetic notice", revision="schedule", published_at=when,
                    observed_at=when, bid_open=at(6, 10).isoformat(), listing_date="2026-04-10",
                    session_opens=[at(day, 10).isoformat() for day in days],
                    session_closes=[at(day, 17).isoformat() for day in days])
    path = tmp_path / "short.json"
    path.write_text(json.dumps(dict(schema_version=1, schedules=[schedule])))
    run(at(6, 7, 10), "import-observation-evidence", str(path))
    result = run(at(10, 9), "observation-lifecycle", "--issue", KEY)
    expected = ["pre_open"] + ["day_1_close", "day_2_close"][:session_count - 1] + ["final_subscription"]
    assert [cp["checkpoint"] for cp in result["checkpoints"]] == expected
    assert all(cp["reason"] == "missing_timely_evidence" for cp in result["checkpoints"])
    assert result["milestones"] == []
    assert len(result["schedule"]["sessions"]) == session_count
    assert all(when == at(6, 7, 5) for when, _, _ in calls)


def test_operator_guide_examples_match_cli(rehearsal, tmp_path):
    import re
    from pathlib import Path

    guide = (Path(__file__).resolve().parents[1] / "docs/roadmap/03D-operations.md").read_text()
    examples = [json.loads(body) for body in re.findall(r"```json\n(.*?)\n```", guide, re.S)]
    output, schedule, opening = examples
    confirmation, prices = re.findall(r"```csv\n(.*?)\n```", guide, re.S)
    run, _, _, _, _ = rehearsal
    run(at(6, 7, 5), "observe")
    evidence = tmp_path / "reviewed.json"
    for when, bundle, count in [(at(6, 7, 10), schedule, 2), (at(6, 10, 10), opening, 1)]:
        evidence.write_text(json.dumps(bundle))
        assert run(when, "import-observation-evidence", str(evidence))["inserted"] == count
    close = tmp_path / "confirmed.csv"
    close.write_text(confirmation + "\n")
    assert run(at(6, 17, 30), "refresh-subscriptions", "--confirm", str(close))["confirmed"] == 1
    outcome = tmp_path / "prices.csv"
    outcome.write_text(prices + "\n")
    assert run(at(10, 10), "refresh-outcomes", str(outcome))[KEY]["listing_open_gain_rupees"] == 22
    report = run(at(10, 10), "observation-lifecycle", "--issue", KEY, "--as-of", at(10, 10).isoformat())
    assert report["schema_version"] == output["schema_version"] and report["as_of"] == output["as_of"]
    assert {k: report["outcome"][k] for k in output["outcome"]} == output["outcome"]
    snapshot = tmp_path / "export.json"
    run(at(10, 10), "export-observation-evidence", str(snapshot))
    assert snapshot.exists()


@pytest.mark.parametrize("committed", [False, True])
def test_outcome_child_crash_and_restart(rehearsal, tmp_path, committed):
    import os
    import subprocess
    import sys

    run, root, _, _, _ = rehearsal
    run(at(6, 7, 5), "observe")
    when = at(10, 10)
    prices = tmp_path / "crash.csv"
    prices.write_text("issue_id,listing_date,final_issue_price,nse_open,outcome_source,observed_at\n"
                      f"{KEY},2026-04-10,98,120,Synthetic exchange,{when.isoformat()}\n")
    program = """
import os, sys
from datetime import datetime
from unittest.mock import patch
from ipo_intel import calendar, cli, tracking
real = tracking.record_outcome
def crash(db, *args, **kwargs):
    if sys.argv[3] == 'before':
        db.set_trace_callback(lambda sql: os._exit(23) if sql == 'COMMIT' else None)
    real(db, *args, **kwargs)
    os._exit(23)
def fail(*args, **kwargs):
    raise AssertionError('Unexpected HTTP or model call')
with patch.object(calendar, 'now', return_value=datetime.fromisoformat(sys.argv[2])), \
     patch.object(tracking, 'record_outcome', crash), \
     patch.object(tracking, 'load_models', fail), \
     patch('requests.adapters.HTTPAdapter.send', fail):
    cli.main(['refresh-outcomes', sys.argv[1]])
"""
    child = subprocess.run([sys.executable, "-c", program, str(prices), when.isoformat(),
                            "after" if committed else "before"],
                           env=dict(os.environ, IPO_HOME=str(root), IPO_ENABLE_AUTOMATION="0",
                                    IPO_ENABLE_SCRAPERS="0"), capture_output=True, text=True, timeout=20)
    assert child.returncode == 23 and not child.stdout
    report = run(when, "observation-lifecycle", "--issue", KEY)
    assert report["outcome"]["listing_open_gain_rupees"] == (22 if committed else None)
    with Store().con as db:
        assert db.execute("SELECT count(*) FROM listing_outcomes").fetchone() == (int(committed),)
        assert db.execute("SELECT count(*) FROM collection_evidence WHERE kind='outcome_receipt'").fetchone() == (
            int(committed),)
    outcome = run(when, "refresh-outcomes", str(prices))[KEY]
    assert outcome == ("Unchanged" if committed else
                       dict(exchange="NSE", listing_open_gain_rupees=22, listing_open_gain_pct=22/98*100))
    with Store().con as db:
        assert db.execute("SELECT count(*) FROM listing_outcomes").fetchone() == (1,)


def test_amended_calendar_preserves_issuer_and_defers_settlement(rehearsal):
    run, _, _, _, issues = rehearsal
    run(at(6, 7, 5), "observe")
    initial = run(at(6, 8), "observation-lifecycle", "--issue", KEY)
    assert initial["issue"]["name"] == "Example 50"
    issues[0].update({"~IPO": "Renamed example", "Status": "Suspended", "Listing Date": "13 Apr 2026"})
    suspended = run(at(7, 7, 5), "observe")
    assert not any(job["issue_id"] == KEY and job["job"] in ("financials", "subscriptions")
                   for job in suspended["summary"]["jobs"])
    assert run(at(7, 9), "observation-lifecycle", "--issue", KEY)["issue"]["status"] == "suspended"
    issues[0]["Status"] = "Open"
    run(at(8, 7, 5), "observe")
    resumed = run(at(8, 10), "observe")
    assert resumed["results"]["subscriptions"][KEY] == "ok"
    current = run(at(10, 10), "observation-lifecycle", "--issue", KEY)
    assert current["issue"]["name"] == "Renamed example"
    assert current["outcome"]["listing_date"] == "2026-04-13"
    assert current["outcome"]["reason"] == "not_due"
    assert not any(row["issue_id"] == KEY and row["job"] == "outcome"
                   for row in run(at(10, 10), "observe", "--dry-run")["plan"])
    issues[0]["Status"] = "Withdrawn"
    run(at(11, 7, 5), "observe")
    assert run(at(11, 8), "observation-lifecycle", "--issue", KEY)["issue"]["status"] == "withdrawn"
    old = run(at(11, 8), "observation-lifecycle", "--issue", KEY, "--as-of", at(6, 8).isoformat())
    assert old["issue"] == initial["issue"]
