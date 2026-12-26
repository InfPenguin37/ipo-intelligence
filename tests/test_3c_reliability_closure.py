"""Regressions for the Phase 3C independent closure review."""
import json
from datetime import datetime, timedelta, timezone

import pytest
import requests

from ipo_intel import calendar, cli, config, operations as ops
from ipo_intel.collection_control import Reservation, write_transaction
from ipo_intel.fetchers.chittorgarh import ChittorgarhFetcher
from ipo_intel.fetchers.http import ObservationFetchError, ObservationSession
from ipo_intel.observation_jobs import daily_source_quality, plan_jobs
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
    source = next(row for row in report["sources"] if row["source"] == "A")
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


def test_undecodable_robots_blocks_data_dispatch(db, monkeypatch):
    calls = []
    with write_transaction(db):
        claim = Reservation(db, "calendar", "", AT, AT)
    session = ObservationSession(db)
    session.start(claim, lambda: AT, None)

    def fetch(self, url, **kwargs):
        calls.append(url)
        return response(ROBOTS, "unknown-encoding")

    monkeypatch.setattr(requests.Session, "get", fetch)
    with pytest.raises(ObservationFetchError, match="invalid_response_encoding"):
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
                  if row["source"] == "A")
    assert source["fields_received"] == [primary]
    assert carried in source["fields_omitted"]
    expect_carry = variant in {"earlier", "tie_before"} or (job == "financials" and variant == "overwritten")
    if expect_carry:
        assert source["carried_fields"][carried]["value"] == 0
        assert source["carried_fields"][carried]["source"] == "B"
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
    assert {r["source"] for r in result["sources"]} == {"before", "fixture"}
    assert cli.main(["observation-quality", "--end", str(AT.date()), "--as-of",
                     (midnight + timedelta(days=1)).isoformat()]) == 0
    assert json.loads(capsys.readouterr().out)["quality"] == result
