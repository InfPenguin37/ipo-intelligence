"""Regressions for the Phase 3C independent closure review."""
import json
import os
import subprocess
import sys
from time import monotonic
from datetime import datetime, timedelta, timezone

import pytest
import requests

from ipo_intel import calendar, cli, config, operations as ops
from ipo_intel.collection_control import Reservation, write_transaction
from ipo_intel.fetchers.chittorgarh import ChittorgarhFetcher
from ipo_intel.fetchers.http import ObservationFetchError, ObservationSession
from ipo_intel.observation_jobs import source_label, daily_source_quality, plan_jobs
from ipo_intel.store import Store

AT = datetime(2026, 12, 24, 5, tzinfo=timezone.utc)
ROW = dict(name="Synthetic IPO", source_id="1", opening_date="2026-12-24",
           closing_date="2026-12-24", listing_date="2026-12-30",
           detail_url="https://www.chittorgarh.com/ipo/test/1/")
KEY = calendar.identity(ROW)
ROBOTS = b"User-agent: *\nAllow: /"


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(config, "MIN_REQUEST_DELAY_S", 0)
    monkeypatch.setattr(calendar, "now", lambda: AT)
    conn = Store().con
    with conn:
        conn.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, json.dumps(ROW), ops.stamp(AT)))
        ops.log(conn, "calendar", AT, "fixture")
    try:
        yield conn
    finally:
        conn.close()


def response(body, encoding="utf-8", status=200):
    result = requests.Response()
    result.encoding = encoding
    result.status_code = status
    result._content = body
    result._content_consumed = True
    return result


def test_p16_real_cli_contains_bad_encoding(db, monkeypatch, capsys):
    def fetch(self, url, **kwargs):
        return response(ROBOTS) if url.endswith("/robots.txt") else response(b"bad", "bad-charset-SECRET")

    monkeypatch.setattr(requests.Session, "get", fetch)
    assert cli.main(["observe"]) == 1
    captured = capsys.readouterr()
    assert "SECRET" not in captured.out + captured.err
    jobs = json.loads(captured.out)["summary"]["jobs"]
    assert all(job["result"] == "terminal" for job in jobs)
    assert db.execute("SELECT COUNT(*) FROM collection_jobs WHERE state='running'").fetchone() == (0,)


def test_p17_earlier_clock_cannot_replace_owner(db):
    with write_transaction(db):
        owner = Reservation(db, "subscriptions", KEY, AT, AT)
    contender = Store().con
    try:
        with write_transaction(contender):
            next_claim = Reservation(contender, "subscriptions", KEY, AT, AT - timedelta(milliseconds=1))
        assert next_claim.reason == "busy"
        assert db.execute("SELECT token,attempts FROM collection_jobs").fetchone() == (owner.token, 1)
    finally:
        contender.close()


def test_p18_terminal_primary_survives_unreadable_fallback(db):
    class Http(ObservationSession):
        def get(self, url, as_json=False):
            self.requests += 1
            self.received_at = AT
            return {"error": "changed schema"} if as_json else "<html>unreadable</html>"

    events = []
    ops.refresh_calendar(db, True, ChittorgarhFetcher(Http(db)), AT + timedelta(minutes=6), events=events)
    assert events[0]["result"] == "terminal"
    assert events[0]["next_retry"] is None
    assert [part["result"] for part in events[0]["components"]] == ["failed", "failed"]


def test_p19_historical_quality_excludes_later_carried_fields(db):
    with db:
        ops.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 4}, AT, "A")
        ops.save_subscription(db, {"issue_id": KEY}, {"sub_retail": 5}, AT + timedelta(days=1), "B")
    report = daily_source_quality(db, start=AT.date(), end=AT.date(), at=AT + timedelta(days=2))
    source = next(row for row in report["sources"] if row["source"] == source_label("A"))
    assert "sub_retail" not in source["carried_fields"]


@pytest.mark.parametrize(("body", "encoding", "expected"), [
    ("IPO ₹".encode(), None, "IPO ₹"),
    ("IPO ₹".encode("utf-16"), None, "IPO ₹"),
    ("IPO".encode("utf-32"), None, "IPO"),
    (b"Caf\xe9", "latin-1", "Café"),
    (b"\xff", "utf-8", None),
    (b"test", 5, None),
    (b"test", "base64_codec", None),
    (b"test", "utf-8\x00", None),
])
def test_managed_response_decoding(db, monkeypatch, body, encoding, expected):
    with write_transaction(db):
        claim = Reservation(db, "calendar", "", AT, AT)
    session = ObservationSession(db)
    session.start(claim, lambda: AT, None)
    monkeypatch.setattr(requests.Session, "get", lambda self, url, **kw:
                        response(ROBOTS) if url.endswith("/robots.txt") else response(body, encoding))
    if expected is None:
        with pytest.raises(ObservationFetchError, match="^invalid_response_encoding$") as error:
            session.get(ROW["detail_url"])
        assert not error.value.retryable
    else:
        assert session.get(ROW["detail_url"]) == expected
    assert session.requests == 2


@pytest.mark.parametrize(("body", "encoding", "reason"), [
    (ROBOTS, "unknown-encoding", "invalid_response_encoding"),
    (b"<html><title>Just a moment</title>Verify you are human</html>", "utf-8", "access_challenge"),
])
def test_robots_acquisition_failure_blocks_data_dispatch(db, monkeypatch, body, encoding, reason):
    calls = []
    with write_transaction(db):
        claim = Reservation(db, "calendar", "", AT, AT)
    session = ObservationSession(db)
    session.start(claim, lambda: AT, None)

    def fetch(self, url, **kwargs):
        calls.append(url)
        return response(body, encoding)

    monkeypatch.setattr(requests.Session, "get", fetch)
    with pytest.raises(ObservationFetchError, match=reason):
        session.get(ROW["detail_url"])
    assert len(calls) == 1 and calls[0].endswith("/robots.txt")


@pytest.mark.parametrize("job", ["calendar", "financials", "subscriptions"])
@pytest.mark.parametrize("offset", [-30_000_000, -1_000_000, -1000, -1, 0, 1, 119_999_999, 120_000_000, 120_000_001])
@pytest.mark.parametrize("force", [False, True])
def test_live_claim_owns_work_until_expiry(db, job, offset, force):
    key = "" if job == "calendar" else KEY
    with write_transaction(db):
        owner = Reservation(db, job, key, AT, AT)
    with Store().con as other:
        with write_transaction(other):
            contender = Reservation(other, job, key, AT, AT + timedelta(microseconds=offset), force=force)
    if offset < 120_000_000:
        assert contender.reason == "busy"
        assert contender.event["requests"] == 0
        assert db.execute("SELECT token,attempts,expires_at FROM collection_jobs").fetchone() == (
            owner.token, 1, ops.stamp(owner.expires))
    else:
        assert contender.reason is None
        assert db.execute("SELECT token,attempts FROM collection_jobs").fetchone() == (contender.token, 2)


def test_historical_preview_and_live_ownership_use_distinct_clocks(db):
    from ipo_intel.collection_control import reservation_status

    window = ops.calendar_refresh_deadline(AT)
    with write_transaction(db):
        Reservation(db, "calendar", "", window, AT)
    before = AT - timedelta(milliseconds=1)
    assert reservation_status(db, "calendar", "", window, before, historical=True) == (None, None)
    assert reservation_status(db, "calendar", "", window, before)[0] == "busy"


def test_guarded_claim_write_does_not_depend_on_advisory_read(db, monkeypatch):
    from ipo_intel import collection_control

    with write_transaction(db):
        owner = Reservation(db, "subscriptions", KEY, AT, AT)
    monkeypatch.setattr(collection_control, "reservation_status", lambda *args, **kwargs: (None, None))
    with write_transaction(db):
        contender = Reservation(db, "subscriptions", KEY, AT, AT)
    assert contender.reason == "busy"
    assert db.execute("SELECT token,attempts FROM collection_jobs").fetchone() == (owner.token, 1)


@pytest.mark.parametrize(("primary", "fallback", "state"), [
    ("invalid_json", "invalid_calendar_html", "terminal"),
    ("invalid_calendar_response", "invalid_calendar_html", "terminal"),
    ("network_error", "invalid_calendar_html", "retry"),
    ("network_error", "network_error", "retry"),
    ("network_error", "http_403", "terminal"),
    ("http_403", None, "terminal"),
    ("robots_denied", None, "terminal"),
    ("access_challenge", None, "terminal"),
    ("invalid_response_encoding", None, "terminal"),
    ("invalid_json", "valid", "partial"),
    ("network_error", "valid", "partial"),
])
def test_calendar_component_retry_matrix(db, monkeypatch, primary, fallback, state):
    now = AT + timedelta(minutes=10)
    # Use the real collector and parsers while supplying deterministic acquisition errors.
    monkeypatch.setattr(calendar, "now", lambda: now)
    calls = []
    with db:
        db.execute("DELETE FROM refresh_log")

    class Http(ObservationSession):
        def get(self, url, as_json=False):
            calls.append(as_json)
            self.requests += 1
            self.received_at = now
            if as_json:
                raise ObservationFetchError(primary, retryable=primary == "network_error")
            assert fallback is not None
            if fallback == "valid":
                return ('<div class="content-text"><p>Current mainboard active IPOs '
                        '<a href="/ipo/test/1/">Synthetic IPO</a></p></div>')
            if fallback == "invalid_calendar_html":
                return "<html>bad structure</html>"
            raise ObservationFetchError(fallback, retryable=fallback == "network_error")

    events = []
    ops.refresh_calendar(db, fetcher=ChittorgarhFetcher(Http(db)), events=events)
    assert events[0]["result"] == state
    assert calls == ([True, False] if fallback else [True])
    terminal = primary != "network_error" or fallback == "http_403"
    assert (events[0]["next_retry"] is None) == terminal
    assert events[0]["components"][0]["reason"] == primary
    now += timedelta(minutes=4)
    ops.refresh_calendar(db, fetcher=ChittorgarhFetcher(Http(db)), events=events)
    assert len(calls) == (2 if fallback else 1)
    now += timedelta(minutes=1)
    reopened = Store().con
    try:
        ops.refresh_calendar(reopened, fetcher=ChittorgarhFetcher(Http(reopened)), events=events)
    finally:
        reopened.close()
    if terminal:
        assert len(calls) == (2 if fallback else 1)
    elif fallback == "invalid_calendar_html":
        assert calls == [True, False, True]
    else:
        assert calls == [True, False, True, False]


@pytest.mark.parametrize("job", ["subscriptions", "financials"])
@pytest.mark.parametrize("variant", ["earlier", "later", "tie_after", "tie_before", "delayed", "overwritten"])
def test_carry_uses_receipt_time_ingestion_and_capture_order(db, job, variant):
    primary, carried = (("sub_qib", "sub_retail") if job == "subscriptions" else
                        ("latest_annual_pat_cr", "latest_net_worth_cr"))
    now = AT + timedelta(minutes=10)

    def save(field, value, when, source, arrived=None):
        if job == "subscriptions":
            ops.save_subscription(db, {"issue_id": KEY}, {field: value}, when, source, ingested=arrived)
        else:
            ops.save_financials(db, KEY, {field: value, "financial_period": "FY26",
                                          "financial_basis": "standalone", "financial_units": "INR crore"},
                                when, source, ingested=arrived)

    with db:
        if variant in {"earlier", "overwritten"}:
            save(carried, 0, AT, "B")
        if variant == "tie_before":
            save(carried, 0, now, "B")
        save(primary, -2, now, "A")
        if variant in {"later", "overwritten"}:
            save(carried, 9, now + timedelta(minutes=1), "B")
        if variant == "tie_after":
            save(carried, 9, now, "B")
        if variant == "delayed":
            save(carried, 9, AT, "B", now + timedelta(minutes=1))

    source = next(row for row in daily_source_quality(db, at=now + timedelta(hours=1))["sources"]
                  if row["source"] == source_label("A"))
    assert source["fields_received"] == [primary]
    assert carried in source["fields_omitted"]
    expect_carry = variant in {"earlier", "tie_before"} or (job == "financials" and variant == "overwritten")
    if expect_carry:
        assert source["carried_fields"][carried]["value"] == 0
        assert source["carried_fields"][carried]["source"] == source_label("B")
    else:
        assert carried not in source["carried_fields"]


def test_quality_end_date_caps_ingestion_at_ist_midnight(db, capsys):
    midnight = datetime(2026, 12, 25, tzinfo=calendar.IST)
    with db:
        for key, delta, ingested in (("before", -1, midnight - timedelta(microseconds=1)),
                                     ("delayed", -1, midnight), ("after", 0, midnight)):
            ops.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 4},
                                  midnight + timedelta(microseconds=delta), key, ingested=ingested)
    result = daily_source_quality(db, end=AT.date(), at=midnight + timedelta(days=1))
    assert {r["source"] for r in result["sources"]} == {source_label("before"), source_label("fixture")}
    assert cli.main(["observation-quality", "--end", str(AT.date()), "--as-of",
                     (midnight + timedelta(days=1)).isoformat()]) == 0
    assert json.loads(capsys.readouterr().out)["quality"] == result


def test_calendar_decode_and_access_failures_never_issue_fallback(db, monkeypatch):
    calls = []

    def get(self, url, **kwargs):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return response(ROBOTS)
        return response(b"{}", "unknown")

    monkeypatch.setattr(requests.Session, "get", get)
    with db:
        db.execute("DELETE FROM refresh_log")
    events = []
    ops.refresh_calendar(db, events=events)
    assert events[0]["result"] == "terminal"
    assert events[0]["components"][0]["reason"] == "invalid_response_encoding"
    assert len(calls) == 2
    assert config.URLS["ipo_list"] not in calls


def test_calendar_malformed_date_shape_is_structural(db, monkeypatch):
    def get(self, url, **kwargs):
        if url.endswith("/robots.txt"):
            return response(ROBOTS)
        if url == config.URLS["ipo_list"]:
            return response(b"<html>bad fallback</html>")
        return response(json.dumps({"reportTableData": [{"~IPO": "Broken calendar",
                              "Opening Date": ["24 Dec 2026", "25 Dec 2026"]}]}).encode())

    monkeypatch.setattr(requests.Session, "get", get)
    with db:
        db.execute("DELETE FROM refresh_log")
    events = []
    ops.refresh_calendar(db, events=events)
    assert events[0]["result"] == "terminal"
    assert events[0]["next_retry"] is None
    assert [part["reason"] for part in events[0]["components"]] == [
        "invalid_calendar_response", "invalid_calendar_html"]


def test_combined_clock_skew_decoding_isolation_and_historical_quality(db, monkeypatch, capsys):
    from collections import Counter
    from urllib.parse import urlsplit
    from rehearsal_metrics import backup_metrics, report_metrics, storage_metrics

    now = AT + timedelta(minutes=1)
    clock = [now]
    calls = []
    contended = []
    html = (b'<table><tr><th>Category</th><th>Subscription (Times)</th></tr>'
            b'<tr><td>Retail</td><td>0</td></tr></table>')
    fixture = dict.fromkeys(ops.CORE_FINANCIALS, 10)
    assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)

    def storage():
        wal = config.DB_PATH.with_name(config.DB_PATH.name + "-wal")
        return (db.execute("PRAGMA page_count").fetchone()[0], config.DB_PATH.stat().st_size,
                wal.stat().st_size if wal.exists() else 0)

    before = storage()
    measured_before = storage_metrics(db, config.DB_PATH)
    started = monotonic()
    with db:
        for n in range(1, 6):
            key = f"chittorgarh:{n}"
            if n != 1:
                detail = ROW | dict(name=f"Offer {n}", source_id=str(n),
                                    detail_url=f"https://www.chittorgarh.com/ipo/test/{n}/")
                db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (key, json.dumps(detail), ops.stamp(AT)))
            ops.save_financials(db, key, fixture, AT, "fixture")
        ops.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 1}, AT, ROW["detail_url"])

    child = """
import json,sys
from datetime import datetime
from unittest.mock import patch
import requests
from ipo_intel import operations as ops
from ipo_intel.store import Store
with patch.object(requests.Session,'get',side_effect=AssertionError('contender dispatched')):
    store=Store()
    events=[]
    ops.refresh_details(store.con,True,instant=datetime.fromisoformat(sys.argv[1]),
                        issue_ids={'chittorgarh:1'},force=True,events=events)
    print(json.dumps(events))
"""
    def fetch(self, url, **kwargs):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return response(ROBOTS)
        if url == ROW["detail_url"] and clock[0] == now:
            result = subprocess.run(
                [sys.executable, "-c", child, (now - timedelta(milliseconds=1)).isoformat()],
                env=dict(os.environ, IPO_HOME=str(config.DATA.parent)),
                capture_output=True, text=True, timeout=15, check=True)
            contended.extend(json.loads(result.stdout))
            return response(html, "invalid-charset")
        return response(html)

    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    monkeypatch.setattr(requests.Session, "get", fetch)
    assert cli.main(["observe"]) == 2
    mixed = json.loads(capsys.readouterr().out)
    assert len(calls) == 6
    assert mixed["summary"]["usable"] == 4
    assert mixed["summary"]["failures"] == 1
    assert [e["reason"] for e in contended] == ["busy"]
    assert [e["requests"] for e in contended] == [0]
    assert db.execute("SELECT state,attempts FROM collection_jobs WHERE issue_id=?", (KEY,)).fetchone() == ("terminal", 1)

    clock[0] += timedelta(minutes=6)
    assert cli.main(["observe"]) == 0
    idle = json.loads(capsys.readouterr().out)
    assert len(calls) == 6
    clock[0] = AT + timedelta(minutes=30)
    assert cli.main(["observe"]) == 0
    recovered = json.loads(capsys.readouterr().out)
    assert len(calls) == 12

    historical = daily_source_quality(db, at=now)
    previous = next(row for row in historical["sources"] if row["job"] == "subscriptions" and row["issue_id"] == KEY)
    assert previous["result"] == "failed" and previous["last_error"] == "invalid_response_encoding"
    assert previous["last_success"] == ops.stamp(AT)
    assert previous["fields_received"] == ["sub_qib"]
    assert "sub_retail" not in previous["carried_fields"]
    for cutoff, has_retail in ((now, False), (clock[0], True)):
        assert cli.main(["observation-lifecycle", "--issue", KEY, "--as-of", cutoff.isoformat()]) == 0
        report = json.loads(capsys.readouterr().out)
        assert ("sub_retail" in report["subscriptions"]["fields"]) == has_retail
    assert len(calls) == 12
    print(dict(before=measured_before, after=storage_metrics(db, config.DB_PATH),
               recovery=backup_metrics(db, config.DB_PATH),
               requests=dict(Counter((urlsplit(url).hostname, "robots" if url.endswith("/robots.txt") else "details")
                                     for url in calls)),
               **report_metrics([mixed, idle, recovered])))
    print(f"Combined rehearsal: 29 simulated minutes, 3 CLI invocations plus 1 contender, "
          f"{len(calls)} HTTP calls, exit codes 2/0/0, storage (pages, DB bytes, WAL bytes) "
          f"{before} to {storage()}, {monotonic() - started:.3f}s elapsed")


def test_equal_time_independent_receipt_does_not_merge_managed_fields(db):
    class Feed:
        def fetch(self, *args):
            return {"sub_qib": 1}

    assert ops.refresh_details(db, True, Feed(), AT) == {KEY: "ok"}
    with db:
        ops.save_subscription(db, {"issue_id": KEY}, {"sub_retail": 0}, AT, ROW["detail_url"])
    source = next(row for row in daily_source_quality(db, at=AT)["sources"] if row["job"] == "subscriptions")
    assert source["fields_received"] == ["sub_retail"]
    assert source["carried_fields"]["sub_qib"]["value"] == 1


@pytest.mark.parametrize("manual", [False, True])
def test_calendar_recovers_after_terminal_window_or_intentional_refresh(db, monkeypatch, manual):
    clock = [AT + timedelta(minutes=10)]
    monkeypatch.setattr(calendar, "now", lambda: clock[0])

    class Http(ObservationSession):
        repaired = False

        def get(self, url, as_json=False):
            self.requests += 1
            self.received_at = clock[0]
            if self.repaired:
                assert as_json
                return {"reportTableData": []}
            return {"error": True} if as_json else "<html>unreadable fallback</html>"

    with db:
        db.execute("DELETE FROM refresh_log")
    events = []
    ops.refresh_calendar(db, fetcher=ChittorgarhFetcher(Http(db)), events=events)
    assert events[-1]["result"] == "terminal"
    assert ops.tracked_issue(db, KEY, clock[0])["visible"]
    for minutes in (5, 15):
        retry = clock[0] + timedelta(minutes=minutes)
        assert plan_jobs(db, retry)[0]["status"] == "skipped"
    clock[0] += timedelta(minutes=16) if manual else timedelta(days=1)
    reopened = Store().con
    try:
        http = Http(reopened)
        http.repaired = True
        ops.refresh_calendar(reopened, force=manual, fetcher=ChittorgarhFetcher(http), events=events)
        assert events[-1]["result"] == "empty"
        assert not ops.tracked_issue(reopened, KEY, clock[0])["visible"]
        assert http.requests == 2
    finally:
        reopened.close()


@pytest.mark.parametrize("metadata", [{"totalRecords": 2}, {"totalRecords": "2"},
                                      {"totalRecords": "?"}, {"error": "partial"}])
def test_p20_incomplete_scope_preserves_unseen_membership(db, monkeypatch, metadata):
    now = AT + timedelta(minutes=10)
    monkeypatch.setattr(calendar, "now", lambda: now)
    row = {"~IPO": "Other Ltd", "Opening Date": "24 Dec 2026", "Closing Date": "25 Dec 2026"}

    def get(self, url, **kwargs):
        if url.endswith("/robots.txt"):
            return response(ROBOTS)
        payload = ({"reportTableData": [row], **metadata} if "/2026/" in url
                   else {"reportTableData": [], "totalRecords": 0})
        return response(json.dumps(payload).encode())

    monkeypatch.setattr(requests.Session, "get", get)
    events = []
    result = ops.refresh_calendar(db, force=True, events=events)
    assert result["state"] == "partial"
    assert events[0]["components"][0]["result"] == "partial"
    assert {item["name"] for item in result["items"]} == {"Synthetic IPO", "Other Ltd"}
    assert any(job["issue_id"] == KEY and job["job"] == "subscriptions"
               for job in plan_jobs(db, now))
    assert result["as_of"] == ops.stamp(AT)
    now += timedelta(minutes=6)
    metadata.clear()
    metadata["totalRecords"] = "1"
    result = ops.refresh_calendar(db, force=True)
    assert result["state"] == "live"
    assert [item["name"] for item in result["items"]] == ["Other Ltd"]


@pytest.mark.parametrize("fault,reason", [
    ("company", "invalid_calendar_response"), ("nested", "invalid_json"),
    ("port", "unsupported_destination"), ("bracket", "unsupported_destination"),
    ("prepare", "unsupported_destination"),
    ("fallback", "invalid_json"), ("robots", "invalid_robots"),
])
def test_p21_provider_fault_stays_local_to_calendar(db, monkeypatch, capsys, fault, reason):
    with db:
        db.execute("DELETE FROM refresh_log")
    calls = []

    def get(self, url, **kwargs):
        calls.append(url)
        if url.startswith("https://www.chittorgarh.com/"):
            if url.endswith("/robots.txt"):
                return response(ROBOTS)
            if url == config.URLS["ipo_list"]:
                return response(b'<div class="content-text"><p>Current mainboard active IPOs '
                                b'<a href="https://[bad/ipo/test/1/">Test</a></p></div>')
            return response(b"<html></html>")
        if url.endswith("/robots.txt"):
            if fault == "robots":
                return response(b"User-agent: *\nDisallow: https://[bad/")
            return response(ROBOTS)
        if fault == "company":
            return response(json.dumps({"reportTableData": [{"Opening Date": "24 Dec 2026",
                "Company": '<a href="https://[bad/ipo/test/1/">Test</a>'}]}).encode())
        if fault in {"nested", "fallback"}:
            return response(b"[" * 10000 + b"]" * 10000 if fault == "nested" else b"{")
        if fault == "prepare":
            raise ValueError("invalid redirect SECRET")
        redirect = response(b"", status=302)
        redirect.headers["Location"] = ("https://webnodejs.chittorgarh.com:bad/SECRET"
                                        if fault == "port" else "https://[bad/SECRET")
        return redirect

    monkeypatch.setattr(requests.Session, "get", get)
    assert cli.main(["observe"]) == 1
    output = capsys.readouterr().out
    assert "SECRET" not in output
    jobs = json.loads(output)["summary"]["jobs"]
    assert jobs[0]["result"] == "terminal" and jobs[0]["reason"] == reason
    assert {entry["job"] for entry in jobs} == {"calendar", "subscriptions", "financials"}
    assert ROW["detail_url"] in calls
    assert not any("SECRET" in url for url in calls)
    assert not db.execute("SELECT 1 FROM collection_jobs WHERE state='running'").fetchall()
    assert db.execute("SELECT active FROM ipos WHERE id=?", (KEY,)).fetchone() == (1,)


@pytest.mark.parametrize("status", [400, 404, 410, 422])
def test_p22_primary_recovers_without_retrying_permanent_html_failure(db, monkeypatch, status):
    with db:
        db.execute("DELETE FROM refresh_log")
    now = AT
    monkeypatch.setattr(calendar, "now", lambda: now)
    calls = []

    def get(self, url, **kwargs):
        if url.endswith("/robots.txt"):
            return response(ROBOTS)
        calls.append(url)
        if url == config.URLS["ipo_list"]:
            return response(b"", status=status)
        if now < AT + timedelta(minutes=15):
            return response(b"", status=503)
        return response(b'{"reportTableData": [], "totalRecords": 0}')

    monkeypatch.setattr(requests.Session, "get", get)
    events = []
    for minute, retry in [(0, 5), (5, 15), (15, None)]:
        now = AT + timedelta(minutes=minute)
        reopened = Store().con
        try:
            ops.refresh_calendar(reopened, events=events)
        finally:
            reopened.close()
        assert events[-1]["result"] == ("retry" if retry else "empty")
        assert events[-1]["next_retry"] == (ops.stamp(AT + timedelta(minutes=retry)) if retry else None)
    assert [c["reason"] for c in events[0]["components"]] == ["http_503", f"http_{status}"]
    assert events[0]["reason"] == "http_503"
    assert calls.count(config.URLS["ipo_list"]) == 1
    assert len(calls) == 5  # three primary attempts, one fallback, one adjacent year


@pytest.mark.parametrize("variant", ["normal", "equal", "late_ingest", "later_sequence"])
def test_p23_overwrite_cannot_resurrect_superseded_snapshot(db, variant):
    cut = AT + timedelta(hours=1)
    older = cut if variant in ("equal", "later_sequence") else AT + timedelta(minutes=30)
    item = {"issue_id": KEY}
    with db:
        db.execute("INSERT INTO subscription_snapshots VALUES (?,?,?,?,?,?)",
                   (KEY, ops.stamp(AT), ops.stamp(AT), "legacy",
                    json.dumps({"sub_qib": 4, "sub_nii": 0}), None))
        if variant == "later_sequence":
            ops.save_subscription(db, item, {"sub_retail": 0}, cut, "A")
        ops.save_subscription(db, item, {"sub_qib": 9}, older, "B",
                              ingested=cut + timedelta(seconds=1) if variant == "late_ingest" else older)
        if variant != "later_sequence":
            ops.save_subscription(db, item, {"sub_retail": 0}, cut, "A")

    def carried(conn):
        return next(r["carried_fields"] for r in daily_source_quality(conn, at=cut)["sources"]
                    if r["source"] == source_label("A"))

    applicable = variant in ("normal", "equal")
    assert carried(db)["sub_qib"]["value"] == (9 if applicable else 4)
    later = cut + timedelta(minutes=30)
    with db:
        ops.save_subscription(db, item, {"sub_qib": 11}, later, "B")
    reopened = Store().con
    try:
        fields = carried(reopened)
        assert fields["sub_nii"]["value"] == 0
        if applicable:
            assert "sub_qib" not in fields
        else:
            assert fields["sub_qib"]["value"] == 4
        historical = ops.live_subscription_fields(reopened, KEY, cut)
        assert ("sub_qib" in historical) == (variant == "late_ingest")
        assert ops.live_subscription_fields(reopened, KEY, later)["sub_qib"]["value"] == 11
        assert reopened.execute("SELECT COUNT(*) FROM subscription_snapshots").fetchone() == (1,)
    finally:
        reopened.close()
