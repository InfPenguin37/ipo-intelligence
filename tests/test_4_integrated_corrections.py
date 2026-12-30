"""Combined Phase 4 actions against a single operational state."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from threading import Event, Thread

import pytest

from test_4_hosting import (AT, KEY, EXCHANGE, cli, current, fixture, issue, offline,
                            opening, reader, view)
from ipo_intel import operations as ops
from ipo_intel.hosting_budget import QuotaJournal
from ipo_intel.hosting_cli import status
from ipo_intel.hosting_demo import quota, sizes, traffic
from ipo_intel.hosting_recovery import authority, backup, restore, writer
from ipo_intel.publication import PublicationError, digest, stamp
from ipo_intel.publication_io import handler, publish, response
from ipo_intel.tracking import record_outcome

LATER = AT + timedelta(minutes=10)


def test_loopback_independent_static_reader(fixture):
    root, rules = fixture
    publish(root, AT, AT, rules)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler(reader(root)))
    except PermissionError:
        # Restricted runners can still exercise the actual HTTP parser.
        from io import BytesIO
        class Request:
            output = BytesIO()

            def makefile(self, *args):
                return BytesIO(b"GET /current.json HTTP/1.0\r\n\r\n")

            def sendall(self, data):
                self.output.write(data)
        request = Request()
        handler(reader(root))(request, ("127.0.0.1", 0), None)
        assert request.output.getvalue().endswith(reader(root).read_bytes())
        return
    with server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for method, path, expected in [("GET", "/current.json", 200), ("HEAD", "/current.json", 200),
                                            ("GET", "/private/policy.json", 404), ("POST", "/current.json", 405)]:
                client = HTTPConnection(*server.server_address, timeout=5)
                client.request(method, path)
                result = client.getresponse()
                assert result.status == expected
                assert result.read() == (reader(root).read_bytes() if method == "GET" and expected == 200 else b"")
                client.close()
        finally:
            server.shutdown()
            worker.join(5)


@pytest.mark.parametrize("size", [1048575, 1048576, 1048577])
def test_partition_boundary(size, monkeypatch):
    monkeypatch.setattr("ipo_intel.hosting_demo.gzip.compress", lambda body, mtime: bytes(size))
    assert sizes(b"x")["partition_recommended"] == (size > 1048576)


def test_k07_viral_traffic_during_provider_outage(fixture, monkeypatch):
    root, rules = fixture
    publish(root, AT, AT, rules)
    with writer(root, "operational", 1) as db:
        ops.log(db, "calendar", LATER, "Fictional calendar", "offline", success=False)
    budget = (QuotaJournal(root / "private/q.db"), *quota(AT))
    with pytest.raises(PublicationError, match="budget_denied"):
        publish(root, LATER, LATER, rules, budget=budget)
    def forbidden(*args, **kwargs):
        pytest.fail("unexpected connection")
    monkeypatch.setattr("socket.socket.connect", forbidden)
    monkeypatch.setattr("sqlite3.connect", forbidden)
    measured = traffic(reader(root), "viral")
    assert measured["clients"] == 50 and measured["ok"] + measured["revalidated"] == 1000
    assert measured["failures"] == 0


def test_k09_concurrent_failure_skew(fixture):
    root, rules = fixture
    publish(root, AT, AT, rules)
    opening(root, LATER, final_issue_price=98, nse_open=120)
    switched, ready = Event(), Event()
    def stop(stage):
        if stage == "after_switch":
            switched.set()
            assert ready.wait(5)
            raise OSError("interrupted")
    def contender():
        ready.set()
        publish(root, AT, LATER, rules)
    with ThreadPoolExecutor(2) as pool:
        newest = pool.submit(publish, root, LATER, LATER, rules, hook=stop)
        assert switched.wait(5)
        stale = pool.submit(contender)
        with pytest.raises(OSError):
            newest.result(5)
        with pytest.raises(PublicationError, match="newer_revision"):
            stale.result(5)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 22


def test_k19_restored_history_and_correction(fixture):
    root, rules = fixture
    opening(root, final_issue_price=98, nse_open=120)
    saved = backup(root, AT)
    opening(root, LATER, nse_open=121)
    (root / "operational").rename(root / "displaced")
    restore(root, saved["generation"], "new", recover_lost=True)
    publish(root, LATER, LATER, rules)
    assert status(root, LATER)["protection_gap_seconds"] == 600
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 22
    later = LATER + timedelta(minutes=1)
    with writer(root, "new", 2) as db:
        record_outcome(db, dict(issue_id=KEY, outcome_source=EXCHANGE, nse_open=123,
                               listing_date="2026-04-10"), later)
    publish(root, later, later, rules)
    assert status(root, LATER)["publication"] is None
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 25


def test_k20_concurrent_backup_handoff_correction_publication(fixture):
    root, rules = fixture
    opening(root, final_issue_price=98, nse_open=120)
    publish(root, AT, AT, rules)
    gen = backup(root, AT)["generation"]
    installed, release = Event(), Event()
    def pause(step):
        if step == "after_restore_commit":
            installed.set()
            assert release.wait(10)
    with ThreadPoolExecutor(4) as pool:
        move = pool.submit(restore, root, gen, "new", handoff=True, hook=pause)
        assert installed.wait(10)
        late = pool.submit(opening, root, LATER, nse_open=121)
        save = pool.submit(backup, root, LATER, kind="important", trigger=digest(b"handoff"))
        send = pool.submit(publish, root, LATER, LATER, rules)
        assert response(reader(root), "GET", "/current.json")[0] == 200
        release.set()
        assert move.result(10)["status"] == "restored"
        with pytest.raises(PublicationError, match="writer_fenced"):
            late.result(10)
        assert save.result(10)["status"] == "backed_up"
        assert send.result(10)["status"] == "unchanged"
    assert authority(root)["owner"] == "new"
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 22


def test_k06_withdrawal_rollback_and_quota(fixture):
    root, rules = fixture
    opening(root, final_issue_price=98, nse_open=120)
    previous = publish(root, AT, AT, rules)
    opening(root, LATER, nse_open=121)
    publish(root, LATER, LATER, rules)
    from ipo_intel.publication_io import rollback
    restricted = dict(rules, epoch=2, issues=[])
    with pytest.raises(PublicationError, match="rollback_unavailable"):
        rollback(root, previous["revision_id"], restricted, LATER)
    with pytest.raises(PublicationError, match="budget_denied"):
        publish(root, LATER, LATER, restricted, budget=(QuotaJournal(root/"private/q.db"), *quota(LATER,99)))
    assert not (root / "private/previous.json").exists()
    assert not reader(root).exists()
    publish(root, LATER, LATER, restricted)
    assert not current(root)["issues"]


def test_k08_delayed_identity_and_receipt_boundary(fixture):
    from ipo_intel.hosting_demo import calendar_row
    root, rules = fixture
    with writer(root, "operational", 1) as db:
        calendar_row(db, "fictional:3", {"name": "New name"}, AT, LATER)
        db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
                   ("fictional:3", KEY, stamp(AT), "fixture", "fixture mapping"))
    for offset in [-1, 0, 1]:
        when = LATER + timedelta(microseconds=offset)
        publish(root, when, when, rules)
        i = issue(current(root))
        assert i["name"] == ("New name" if offset >= 0 else "Example IPO")
        assert (i["calendar_receipts"]["name"]["ingested_at"] == stamp(LATER)) == (offset >= 0)


def test_k03_budget_boundary_before_and_after_important_backup(fixture):
    root, rules = fixture
    journal = QuotaJournal(root / "private/bound.db")
    opening(root, final_issue_price=98, nse_open=120)
    backup(root, AT, budget=(journal, *quota(AT, 97)))
    opening(root, LATER, nse_open=121)
    with pytest.raises(PublicationError, match="budget_denied"):
        backup(root, LATER, kind="important", trigger=digest(b"correction"), budget=(journal,*quota(LATER,97)))
    assert issue(view(fixture, LATER))["outcome"]["listing_open_gain_rupees"] == 23
    assert status(root, LATER)["protection_gap_seconds"] == 600


@pytest.mark.parametrize("stage", ["before_backup_commit", "after_backup_commit"])
def test_interrupted_backup_replay(fixture, stage):
    root, _ = fixture
    def stop(step):
        if step == stage:
            raise OSError
    with pytest.raises(OSError):
        backup(root, AT, hook=stop)
    result = backup(root, AT)
    assert result["status"] == ("unchanged" if stage == "after_backup_commit" else "backed_up")
    assert not status(root, AT)["backup_warnings"]
