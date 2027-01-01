"""Stage T through the CLI and managed transport with invented offers."""
from contextlib import closing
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
