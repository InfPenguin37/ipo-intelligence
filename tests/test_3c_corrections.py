"""Regressions from the independent Phase 3C review."""
import json
from datetime import datetime, timedelta, timezone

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
