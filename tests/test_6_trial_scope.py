"""Stage T through the CLI and managed transport with invented offers."""
from contextlib import closing
import json
import sqlite3

import pytest

from ipo_intel import config
from test_3d_lifecycle import at, rehearsal
from test_3d_settlement import KEY

OTHER = "chittorgarh:51"
DISCOVERY = at(6, 7, 5)


@pytest.fixture
def discovered(rehearsal, monkeypatch):
    run, root, calls, _, issues = rehearsal
    monkeypatch.setenv("IPO_HOME", str(root))
    issues[1]["~IPO"] = issues[0]["~IPO"]
    result = run(DISCOVERY, "refresh-calendar", "--skip-details")
    assert {row["issue_id"] for row in result["items"]} == {KEY, OTHER}
    assert all(host == "webnodejs.chittorgarh.com" for _, host, _ in calls)
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert set(db.execute("SELECT id FROM ipos")) == {(KEY,), (OTHER,)}
    return rehearsal


def test_default_observe_runs_calendar_and_both_issuers(rehearsal):
    run, _, calls, _, _ = rehearsal
    result = run(DISCOVERY, "observe")
    assert {job["issue_id"] for job in result["summary"]["jobs"]} == {None, KEY, OTHER}
    assert {path for _, _, path in calls if path.startswith("/ipo/")} == {"/ipo/offer/50/", "/ipo/offer/51/"}
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert set(db.execute("SELECT issue_id FROM detail_receipts")) == {(KEY,), (OTHER,)}


def test_scoped_dry_run_is_read_only(discovered):
    run, root, calls, _, _ = discovered
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    count = len(calls)
    result = run(at(7, 8), "observe", "--issue", KEY, "--dry-run")
    assert result["scope"] == dict(issue_id=KEY, mode="manual", calendar_excluded=True)
    assert result["plan"] and {row["issue_id"] for row in result["plan"]} == {KEY}
    assert len(calls) == count
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_scoped_execute_contact_and_receipt(discovered):
    run, _, calls, _, _ = discovered
    count = len(calls)
    result = run(at(7, 8), "observe", "--issue", KEY)
    assert all(job["issue_id"] == KEY for job in result["summary"]["jobs"])
    assert result["results"]["financials"] == {KEY: "ok"}
    assert {path for _, _, path in calls[count:]} == {"/robots.txt", "/ipo/offer/50/"}
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert set(db.execute("SELECT issue_id FROM detail_receipts")) == {(KEY,)}
        assert set(db.execute("SELECT issue_id FROM collection_jobs")) == {("",), (KEY,)}


@pytest.mark.parametrize("args", [
    ["--issue", ""], ["--issue", "*"], ["--issue", "Example 50"],
    ["--issue", "https://www.chittorgarh.com/ipo/offer/50/"],
    ["--issue", f"{KEY},{OTHER}"], ["--issue", KEY, "--issue", KEY],
    ["--issue", KEY, "--scheduled"], ["--issue", KEY, "--scheduled", "--dry-run"],
])
def test_bad_scope_syntax_never_initializes_store(rehearsal, capsys, args):
    from ipo_intel import cli

    with pytest.raises(SystemExit) as stopped:
        cli.main(["observe", *args])
    assert stopped.value.code == 2
    output = capsys.readouterr()
    assert not output.out and "requires one canonical" in output.err
    assert not config.DB_PATH.parent.exists()


def test_scope_requires_explicit_home_and_existing_readable_store(rehearsal, monkeypatch):
    run, root, calls, _, _ = rehearsal
    monkeypatch.delenv("IPO_HOME", raising=False)
    assert run(DISCOVERY, "observe", "--issue", KEY, "--dry-run", code=1)["summary"]["reason"] == "trial_home_required"
    monkeypatch.setenv("IPO_HOME", str(root))
    for flags in ((), ("--dry-run",)):
        assert run(DISCOVERY, "observe", "--issue", KEY, *flags, code=1)["summary"]["reason"] == "trial_store_missing"
    assert not root.exists()
    config.DB_PATH.parent.mkdir(parents=True)
    config.DB_PATH.write_bytes(b"bad private record")
    report = run(DISCOVERY, "observe", "--issue", KEY, code=1)
    assert report["summary"]["reason"] == "observation_run_failed"
    assert config.DB_PATH.read_bytes() == b"bad private record"
    assert not calls


@pytest.mark.parametrize("setting", [None, "0"])
def test_disabled_scope_never_opens_writable_store(discovered, monkeypatch, setting):
    run, _, calls, _, _ = discovered
    count = len(calls)
    if setting is None:
        monkeypatch.delenv("IPO_ENABLE_SCRAPERS")
    else:
        monkeypatch.setenv("IPO_ENABLE_SCRAPERS", setting)
    before = config.DB_PATH.read_bytes()
    for flags in ((), ("--dry-run",)):
        result = run(at(7, 10), "observe", "--issue", KEY, *flags)
        assert result["summary"]["reason"] == "live_collection_disabled"
        assert result["summary"]["disabled"]
        assert result["summary"]["jobs"] == []
        assert all(row["status"] not in {"due", "overdue"} for row in result["plan"])
    assert config.DB_PATH.read_bytes() == before
    assert len(calls) == count


def test_unknown_and_superseded_identity_stop_before_writes(discovered):
    run, _, calls, _, _ = discovered
    count = len(calls)
    assert run(at(6, 10), "observe", "--issue", "chittorgarh:999", code=1)["summary"]["reason"] == "trial_issue_not_found"
    map_alias(at(6, 9))
    for flags in ((), ("--dry-run",)):
        result = run(at(6, 10), "observe", "--issue", KEY, *flags, code=1)
        assert result["summary"]["reason"] == "trial_identity_changed"
    assert len(calls) == count


def map_alias(when):
    from ipo_intel import operations

    with closing(sqlite3.connect(config.DB_PATH)) as db, db:
        db.execute("INSERT INTO reviewed_source_aliases(alias,canonical_id,recorded_at,source,reason) VALUES (?,?,?,?,?)",
                   (KEY, OTHER, operations.stamp(when), "Fixture", "Scoped test"))


def test_identity_change_between_plan_and_claim(discovered, monkeypatch):
    from ipo_intel import observation_jobs

    run, _, calls, _, _ = discovered
    count = len(calls)
    original = observation_jobs.refresh_details

    def remapped(*args, **kwargs):
        map_alias(at(7, 8))
        return original(*args, **kwargs)

    monkeypatch.setattr(observation_jobs, "refresh_details", remapped)
    result = run(at(7, 8), "observe", "--issue", KEY, code=1)
    assert result["summary"]["reason"] == "trial_identity_changed"
    assert not result["summary"]["jobs"]
    assert len(calls) == count
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert db.execute("SELECT issue_id FROM collection_jobs").fetchall() == [("",)]


def test_alias_change_during_request_discards_receipt(discovered, monkeypatch):
    import requests

    run, _, calls, _, _ = discovered
    get = requests.Session.get
    count = len(calls)

    def remapped(self, url, **kwargs):
        if url.endswith("/ipo/offer/50/"):
            map_alias(at(7, 8))
        return get(self, url, **kwargs)

    monkeypatch.setattr(requests.Session, "get", remapped)
    result = run(at(7, 8), "observe", "--issue", KEY, code=1)
    assert result["summary"]["reason"] == "trial_identity_changed"
    assert result["summary"]["jobs"][0]["result"] == "terminal"
    assert {path for _, _, path in calls[count:]} == {"/robots.txt", "/ipo/offer/50/"}
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert not db.execute("SELECT 1 FROM detail_receipts").fetchone()
        assert not db.execute("SELECT 1 FROM collection_jobs WHERE state='running'").fetchone()


@pytest.mark.parametrize("destination", ["/ipo/offer/51/", "/ipo_subscription/example-50/51/"])
def test_scoped_redirect_cannot_contact_other_issuer(discovered, monkeypatch, destination):
    import requests
    from test_3c_bidding_day import Response

    run, _, calls, _, _ = discovered
    get = requests.Session.get
    attempted = []

    def redirect(self, url, **kwargs):
        attempted.append(url)
        if url.endswith("/ipo/offer/50/"):
            return Response(status=302, headers={"Location": destination})
        return get(self, url, **kwargs)

    monkeypatch.setattr(requests.Session, "get", redirect)
    result = run(at(7, 8), "observe", "--issue", KEY, code=1)
    assert result["results"]["financials"] == {KEY: "trial_destination_out_of_scope"}
    assert all(not url.endswith(destination) for url in attempted)


def test_multiday_scoped_trial(rehearsal, monkeypatch, tmp_path, capsys):
    from test_3d_lifecycle import run_multiday

    _, root, calls, _, _ = rehearsal
    monkeypatch.setenv("IPO_HOME", str(root))
    run_multiday(rehearsal, tmp_path, capsys, scoped=True)
    assert all(path != "/ipo/offer/51/" for _, _, path in calls)
    restored = tmp_path / "reopened"
    (restored / "data").mkdir(parents=True)
    (root / "restore.db").rename(restored / "data" / "ipo.db")
    args = ["observation-lifecycle", "--issue", KEY, "--as-of", at(10, 11).isoformat()]
    original, backup = [child_cli(path, at(10, 11), args) for path in (root, restored)]
    assert original.returncode == backup.returncode == 0, (original.stderr, backup.stderr)
    assert json.loads(original.stdout) == json.loads(backup.stdout)
    assert json.loads(backup.stdout)["outcome"]["listing_open_gain_rupees"] == 23


def child_cli(root, when, args):
    import os
    from pathlib import Path
    import subprocess
    import sys

    # The child uses its own clock and transport guard. Parent patches do not carry across exec.
    program = """
import sys
from datetime import datetime
from unittest.mock import patch
from ipo_intel import calendar, cli, tracking
def deny(*args, **kwargs):
    raise AssertionError("Unexpected HTTP or model load in CLI child")
with patch.object(calendar, "now", return_value=datetime.fromisoformat(sys.argv[1])), \\
     patch("requests.Session.get", deny), patch("requests.adapters.HTTPAdapter.send", deny), \\
     patch("socket.socket.connect", deny), patch("socket.socket.connect_ex", deny), \\
     patch.object(tracking, "load_models", deny):
    raise SystemExit(cli.main(sys.argv[2:]))
"""
    source = Path(__file__).resolve().parents[1] / "src"
    return subprocess.run([sys.executable, "-c", program, when.isoformat(), *args],
                          env=dict(os.environ, PYTHONPATH=str(source), IPO_HOME=str(root),
                                   IPO_FORECAST_LEDGER_PATH=str(root / "ledger.csv"),
                                   IPO_ENABLE_SCRAPERS="1", IPO_ENABLE_AUTOMATION="0"),
                          capture_output=True, text=True, timeout=20)


def test_active_owner_blocks_scoped_child_and_next_window_recovers(discovered):
    from ipo_intel import operations
    from ipo_intel.collection_control import Reservation, write_transaction

    run, root, calls, _, _ = discovered
    when = at(6, 8)
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        with write_transaction(db):
            issue = operations.tracked_issue(db, KEY, when)
            decision = operations.collection_decision(db, when, item=issue, job="financials")
            claim = Reservation(db, "financials", KEY, decision.window, when, source=decision.source,
                                context=decision.context)
            assert claim.reason is None
        child = child_cli(root, when, ["observe", "--issue", KEY])
        assert child.returncode == 0 and not child.stderr, child
        report = json.loads(child.stdout)
        assert report["summary"]["jobs"] == []
        assert any(row["job"] == "financials" and "busy" in row["reason"] for row in report["plan"])
        assert db.execute("SELECT token, state FROM collection_jobs WHERE issue_id=?", (KEY,)).fetchone() == (
            claim.token, "running")
    count = len(calls)
    result = run(at(6, 8, 5), "observe", "--issue", KEY)
    assert result["results"]["financials"] == {KEY: "ok"}
    assert {path for _, _, path in calls[count:]} == {"/robots.txt", "/ipo/offer/50/"}


def test_scoped_with_eligible_subscription_link_and_same_slot_skip(discovered, monkeypatch):
    import requests
    from test_3c_bidding_day import HTML, Response

    run, _, calls, _, _ = discovered
    get = requests.Session.get
    sub = "/ipo_subscription/example-50/50/"

    def linked(self, url, **kwargs):
        if url.endswith(sub):
            calls.append((at(6, 10), "www.chittorgarh.com", sub))
            return Response(HTML)
        result = get(self, url, **kwargs)
        if url.endswith("/ipo/offer/50/"):
            result.body += f'<a href="{sub}">Subscription</a>'
        return result

    monkeypatch.setattr(requests.Session, "get", linked)
    count = len(calls)
    report = run(at(6, 10), "observe", "--issue", KEY)
    assert {(job["job"], job["result"]) for job in report["summary"]["jobs"]} == {
        ("financials", "complete"), ("subscriptions", "partial")}
    assert [path for _, _, path in calls[count:]] == ["/robots.txt", "/ipo/offer/50/", sub]
    sub_plan = next(row for row in report["plan"] if row["job"] == "subscriptions")
    assert "Session timing unverified" in sub_plan["reason"]
    lifecycle = run(at(6, 10), "observation-lifecycle", "--issue", KEY)
    assert lifecycle["milestones"] == []
    assert lifecycle["subscriptions"]["fields"]["sub_retail"]["value"] == 0
    count = len(calls)
    assert not run(at(6, 10, 5), "observe", "--issue", KEY)["summary"]["jobs"]
    assert len(calls) == count


def test_january_calendar_partial_supplies_current_year_without_details(rehearsal, monkeypatch):
    from datetime import datetime
    from urllib.parse import urlsplit

    import requests
    from ipo_intel import calendar
    from test_3c_bidding_day import ROBOTS, Response

    run, _, calls, _, _ = rehearsal
    when = datetime(2027, 1, 4, 8, tzinfo=calendar.IST)
    row = {"~IPO": "Trial January", "Company": '<a href="/ipo/trial-jan/50/">Trial January</a>',
           "Opening Date": "5 Jan 2027", "Closing Date": "8 Jan 2027"}

    def january(self, url, **kwargs):
        parts = urlsplit(url)
        calls.append((when, parts.hostname, parts.path))
        if parts.path == "/robots.txt":
            return Response(ROBOTS)
        if "/2027/" in parts.path:
            return Response(json.dumps(dict(reportTableData=[row], totalRecords=1)))
        assert "/2026/" in parts.path
        return Response(status=404)

    monkeypatch.setattr(requests.Session, "get", january)
    result = run(when, "refresh-calendar", "--skip-details")
    assert result["state"] == "partial" and result["as_of"] is None
    assert {row["issue_id"] for row in result["items"]} == {KEY}
    assert len(calls) == 3
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert list(db.execute("SELECT id FROM ipos")) == [(KEY,)]


def test_scoped_reconciliation_preserves_other_issuer(discovered, tmp_path):
    run, _, calls, _, _ = discovered
    point = at(6, 7, 10).isoformat()
    schedules = [
        dict(issue_id=key, source="Fixture", revision="schedule", published_at=point, observed_at=point,
             bid_open=at(6, 10).isoformat(), listing_date="2026-04-10",
             session_closes=[at(6, 17).isoformat(), at(9, 17).isoformat()])
        for key in (KEY, OTHER)
    ]
    terms = [
        dict(issue_id=key, source="Fixture", revision="terms", published_at=point, observed_at=point,
             feature=feature, basis=basis, value=value)
        for key in (KEY, OTHER)
        for feature, basis, value in [("price_band_high", "published_upper_band", 100),
                                      ("issue_size_cr", "offer_terms", 400)]
    ]
    path = tmp_path / "terms.json"
    path.write_text(json.dumps(dict(schema_version=1, schedules=schedules, observations=terms)))
    assert run(at(6, 7, 10), "import-observation-evidence", str(path))["inserted"] == 6
    run(at(6, 8), "observe", "--issue", OTHER)
    tables = ("detail_receipts", "checkpoint_decision_revisions", "collection_jobs",
              "observation_expectations", "expectation_supersessions")

    def rows(db, key):
        return {table: db.execute(f"SELECT * FROM {table} WHERE issue_id=? ORDER BY rowid", (key,)).fetchall()
                for table in tables}

    with closing(sqlite3.connect(config.DB_PATH)) as db:
        before = rows(db, OTHER)
        assert all(before[table] for table in tables[:-1])
        assert not before["expectation_supersessions"]
    count = len(calls)
    run(at(6, 8, 30), "observe", "--issue", KEY)
    assert all(path != "/ipo/offer/51/" for _, _, path in calls[count:])
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert rows(db, OTHER) == before
        assert rows(db, KEY)["checkpoint_decision_revisions"]


@pytest.mark.parametrize("failure", ["timeout", "denied"])
def test_scoped_mixed_failure_closes_claim_and_preserves_cooldown(discovered, monkeypatch, failure):
    import requests
    from test_3c_bidding_day import Response

    run, _, calls, _, _ = discovered
    get = requests.Session.get
    sub = "/ipo_subscription/example-50/50/"

    def fetch(self, url, **kwargs):
        if url.endswith(sub):
            calls.append((at(6, 10), "www.chittorgarh.com", sub))
            if failure == "timeout":
                raise requests.Timeout("private text")
            return Response(status=403)
        result = get(self, url, **kwargs)
        if url.endswith("/ipo/offer/50/"):
            result.body += f'<a href="{sub}">Subscription</a>'
        return result

    monkeypatch.setattr(requests.Session, "get", fetch)
    report = run(at(6, 10), "observe", "--issue", KEY, code=2)
    assert [(job["job"], job["result"]) for job in report["summary"]["jobs"]] == [
        ("financials", "complete"), ("subscriptions", "retry" if failure == "timeout" else "terminal")]
    assert "private text" not in json.dumps(report)
    count = len(calls)
    result = run(at(6, 10, 1), "observe", "--issue", KEY)
    assert not result["summary"]["jobs"]
    assert len(calls) == count
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert not db.execute("SELECT 1 FROM collection_jobs WHERE state='running'").fetchone()
        assert db.execute("SELECT job, issue_id FROM detail_receipts").fetchall() == [("financials", KEY)]


def test_names_only_fallback_is_unselectable(rehearsal, monkeypatch):
    from urllib.parse import urlsplit

    import requests
    from test_3c_bidding_day import ROBOTS, Response

    run, root, calls, _, _ = rehearsal
    monkeypatch.setenv("IPO_HOME", str(root))

    def fallback(self, url, **kwargs):
        parts = urlsplit(url)
        calls.append((DISCOVERY, parts.hostname, parts.path))
        if parts.path == "/robots.txt":
            return Response(ROBOTS)
        if parts.hostname == "webnodejs.chittorgarh.com":
            return Response("not JSON")
        assert parts.path.startswith("/report/")
        return Response('<div class="content-text"><p>Current mainboard active IPOs '
                        '<a href="/ipo/offer/50/">Provisional IPO</a></p></div>')

    monkeypatch.setattr(requests.Session, "get", fallback)
    result = run(DISCOVERY, "refresh-calendar", "--skip-details")
    assert result["state"] == "partial" and result["as_of"] is None
    assert any(row["name"] == "Provisional" and not row.get("detail_url") and row["issue_id"] != KEY
               for row in result["items"])
    count = len(calls)
    assert run(DISCOVERY, "observe", "--issue", KEY, code=1)["summary"]["reason"] == "trial_issue_not_found"
    assert len(calls) == count


def test_scoped_subscription_past_deadline_does_not_commit(discovered, monkeypatch):
    import requests
    from ipo_intel import calendar

    run, _, calls, _, _ = discovered
    run(at(6, 8), "observe", "--issue", KEY)
    when = [at(6, 16, 59)]
    get = requests.Session.get

    def late(self, url, **kwargs):
        result = get(self, url, **kwargs)
        if url.endswith("/ipo/offer/50/"):
            when[0] = at(6, 17)
        return result

    with monkeypatch.context() as branch:
        branch.setattr(calendar, "now", lambda: when[0])
        branch.setattr(requests.Session, "get", late)
        report = run(when[0], "observe", "--issue", KEY, code=1)
    assert report["summary"]["jobs"][0]["reason"] == "request_budget_expired"
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        assert not db.execute("SELECT 1 FROM live_subscriptions").fetchone()
        assert not db.execute("SELECT 1 FROM collection_jobs WHERE state='running'").fetchone()
    count = len(calls)
    report = run(at(7, 10), "observe", "--issue", KEY)
    assert report["results"]["subscriptions"] == {KEY: "ok"}
    assert {path for _, _, path in calls[count:]} == {"/robots.txt", "/ipo/offer/50/"}


def test_scoped_dry_run_sees_committed_wal_content(discovered):
    run, root, calls, _, _ = discovered
    with closing(sqlite3.connect(config.DB_PATH)) as writer:
        assert writer.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        # The scope check must see this committed alias even before checkpoint.
        writer.execute("BEGIN")
        assert writer.execute("SELECT count(*) FROM reviewed_source_aliases").fetchone() == (0,)
        base_db = config.DB_PATH.read_bytes()
        map_alias(at(6, 8))
        assert config.DB_PATH.read_bytes() == base_db
        before = {p.name: p.read_bytes() for p in root.joinpath("data").glob("ipo.db*") if p.suffix != ".db-shm"}
        count = len(calls)
        result = run(at(6, 8), "observe", "--issue", KEY, "--dry-run", code=1)
        assert result["summary"]["reason"] == "trial_identity_changed"
        assert len(calls) == count
        assert {p.name: p.read_bytes() for p in root.joinpath("data").glob("ipo.db*") if p.suffix != ".db-shm"} == before
