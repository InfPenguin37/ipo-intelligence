"""R0 findings on the merged synthetic hosting rehearsal."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from datetime import timedelta
import shutil
import sqlite3
from threading import Event

import pytest

from ipo_intel.collection_evidence import accept_confirmation
from ipo_intel.hosting_budget import QuotaJournal
from ipo_intel.hosting_cli import status
from ipo_intel.hosting_demo import quota
from ipo_intel.hosting_recovery import backup, restore, writer
from ipo_intel.publication import PublicationError, cutoff, digest, encode, semantic, stamp
from ipo_intel.publication_io import publish, response
from ipo_intel.store import Store
from test_4_hosting import AT, EXCHANGE, KEY, cli, current, fixture, issue, offline, opening, reader

LATER = AT + timedelta(minutes=5)
CLOSE = cutoff("2026-04-09T17:30:00+05:30")


@pytest.mark.parametrize("reason", ["charge_risk", "missing", "reset", "exhausted"])
def test_p52_stop_during_publication(fixture, reason):
    root, policy = fixture
    ready, resume = Event(), Event()

    class Paused(QuotaJournal):
        def transition(self, ticket, target, **kwargs):
            if target == "dispatching":
                ready.set()
                assert resume.wait(10)
            return super().transition(ticket, target, **kwargs)

    first = Paused(root / "private/quota.db")
    other = QuotaJournal(first.path)
    limits, usage, amounts = quota(AT)
    with ThreadPoolExecutor(1) as pool:
        work = pool.submit(publish, root, AT, AT, policy, budget=(first, limits, usage, amounts))
        try:
            assert ready.wait(10)
            now = AT + timedelta(seconds=1)
            updated, meters, requested = deepcopy((limits, usage, amounts))
            if reason == "charge_risk":
                updated["operations"]["hard_free_stop"] = False
            elif reason == "missing":
                meters.clear()
            else:
                # The other resource lacks a reading. The good observation
                # must still retire the earlier grant on operations.
                requested["storage"] = 1
                if reason == "reset":
                    now = AT + timedelta(days=1)
                    meters = quota(now)[1]
                else:
                    meters["operations"].update(measured_at=stamp(now), shared=99)
            denied = other.reserve("contender", updated, meters, requested, now)
            assert not denied["reserved"]
            assert denied["state"] == ("UNKNOWN" if reason in ("missing", "reset") else "STOPPED")
        finally:
            resume.set()
        with pytest.raises(PublicationError, match="expired_dispatch_grant"):
            work.result()
    assert not reader(root).exists()
    with closing(sqlite3.connect(first.path)) as db:
        assert db.execute("SELECT status FROM attempts").fetchall() == [("cancelled",)]
    if reason in ("reset", "exhausted"):
        assert not other.reserve("old", *quota(AT), AT)["reserved"]
    assert publish(root, now, now, policy, budget=(other, *quota(now)))["status"] == "published"


def test_p53_cli_first_snapshot_cutoff(fixture, monkeypatch):
    root, _ = fixture
    args = ("hosting-backup", "--root", root, "--as-of")
    with closing(sqlite3.connect(root / "operational/ipo.db")) as keeper:
        keeper.execute("BEGIN")
        keeper.execute("SELECT count(*) FROM snapshots")
        with writer(root, "operational", 1) as db:
            store = Store.__new__(Store)
            store.con = db
            monkeypatch.setattr("ipo_intel.store.now_iso", lambda: "2026-04-10T10:05:00+05:30")
            store.save_snapshot(KEY, {"fictional": True})
        assert cli(*args, stamp(AT), expected=1)["error"]["code"] == "backdated_backup"
        assert status(root, AT)["last_verified_backup"] is None
        saved = cli(*args, stamp(LATER))
        assert saved["cutoff_at"] == stamp(LATER)
    restore(root, saved["generation"], "verified")
    with closing(sqlite3.connect(root / "restore/verified/ipo.db")) as db:
        assert db.execute("SELECT ts FROM snapshots").fetchone()[0] == "2026-04-10T10:05:00+05:30"


@pytest.mark.parametrize("action", ["publish", "backup", "write", "status", "handoff"])
def test_p56_initial_writer_rejects_archive(fixture, action):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    old = backup(root, AT)["generation"]
    opening(root, LATER, nse_open=121)
    publish(root, LATER, LATER, policy)
    shutil.copyfile(root / "backup" / old / "ipo.db", root / "operational/ipo.db")
    with pytest.raises(PublicationError, match="unverified_store_identity"):
        if action == "publish":
            publish(root, LATER, LATER, policy)
        elif action == "backup":
            backup(root, LATER, kind="important", trigger=digest(b"correction"))
        elif action == "write":
            with writer(root, "operational", 1):
                pass
        elif action == "status":
            status(root, LATER)
        else:
            restore(root, old, "other", handoff=True)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23


def confirm(root, rev, values, known=CLOSE):
    with writer(root, "operational", 1) as db:
        return accept_confirmation(db, dict(issue_id=KEY, source=EXCHANGE, revision=rev,
            checkpoint="final_subscription", published_at=stamp(CLOSE), observed_at=stamp(CLOSE)), values, known)


def test_p54_joint_and_partial_confirmations(fixture):
    root, policy = fixture
    policy["sources"][EXCHANGE]["categories"].append("subscription")
    values = dict(sub_retail=12, sub_qib=8, sub_nii=0, sub_overall=-1)
    assert confirm(root, "joint", values) == 4
    for revision, supplied in [("joint", values), ("a", {"sub_retail": 0}), ("b", {"sub_retail": 12})]:
        assert confirm(root, revision, supplied) == (0 if revision == "joint" else 1)
        values.update(supplied)
        publish(root, AT, AT, policy)
        row = issue(current(root))
        for fields in (row["subscriptions"], row["milestones"][-1]["fields"]):
            assert {k: v["value"] for k, v in fields.items()} == values
            assert {k for k, v in fields.items() if not v["carried"]} == set(supplied)
    assert confirm(root, "a", {"sub_retail": 0}) == 0
    assert publish(root, AT, AT, policy)["status"] == "unchanged"


def test_p54_omitted_explicit_venue(fixture):
    root, policy = fixture
    opening(root, exchanges="BSE", final_issue_price=98, bse_open=120)
    opening(root, LATER, bse_open=119)
    publish(root, LATER, LATER, policy)
    row = issue(current(root))
    venue = row["calendar_receipts"]["exchanges"]
    assert venue["carried"] and venue["observed_at"] == stamp(AT) and venue["source"] == EXCHANGE
    assert row["outcome"]["listing_open_gain_rupees"] == 21


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("case", ["fresh", "open", "role", "event", "reason", "financial"])
def test_p55_contradictory_publication(fixture, version, case):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    publish(root, AT, AT, policy)
    doc = current(root)
    if version == 1:
        doc["schema_version"] = 1
        doc.pop("activated_at")
        for row in doc["issues"]:
            row.pop("calendar_receipts")
    row = issue(doc)
    if case == "fresh":
        doc["freshness"]["calendar_full_at"] = stamp(AT)
    elif case == "open":
        row["status"] = "open"
    elif case == "role":
        row["milestones"][-1]["roles"] = ["opening"]
    elif case == "event":
        row["milestones"][-1]["event_at"] = stamp(AT)
    elif case == "reason":
        doc["issues"][1]["outcome"]["reason"] = "missing_bse_open"
    else:
        row["financials"]["latest_annual_pat_cr"].update(availability="rights_withheld",
            value=None, observed_at=None, source=None, carried=False)
    doc["revision_id"] = digest(encode(semantic(doc)))
    raw = encode(doc)
    reader(root).write_bytes(raw)
    codes = [response(reader(root), method, "/current.json", tag)[0]
             for method, tag in [("GET", None), ("HEAD", None), ("GET", '"' + digest(raw) + '"')]]
    assert codes == [503, 503, 503]


def test_p52_suspension_is_scoped_and_durable(fixture):
    journal = QuotaJournal(fixture[0] / "private/quota.db")
    limits, meter, amounts = quota(AT)
    limits["storage"] = dict(limits["operations"])
    meter["storage"] = dict(meter["operations"])
    active = journal.reserve("active", limits, meter, amounts, AT)["ticket"]
    journal.transition(active, "dispatching", at=AT)
    both = journal.reserve("combined", limits, meter, dict(amounts, storage=1), AT)["ticket"]
    separate = journal.reserve("separate", limits, meter, {"storage": 1}, AT)["ticket"]
    now = AT + timedelta(seconds=2)
    assert not journal.reserve("missing", limits, {}, amounts, now)["reserved"]
    reopened = QuotaJournal(journal.path)
    assert not reopened.reserve("stale", limits, meter, amounts, now)["reserved"]
    reopened.transition(separate, "dispatching", at=now)
    reopened.settle(separate, dispatched=True)
    reopened.settle(active, dispatched=True)
    meter["operations"]["measured_at"] = stamp(now)
    assert reopened.reserve("fresh", limits, meter, amounts, now)["reserved"]
    with pytest.raises(PublicationError, match="expired_dispatch_grant"):
        reopened.transition(both, "dispatching", at=now)
    reopened.settle(both, dispatched=False)


def test_p53_verification_rechecks_snapshot_time(fixture):
    from ipo_intel.hosting_recovery import verify
    from ipo_intel.publication import load

    root, _ = fixture
    with writer(root, "operational", 1) as db:
        db.execute("INSERT INTO snapshots VALUES (?,?,?)", (KEY, stamp(LATER), "{}"))
    saved = backup(root, LATER)
    folder = root / "backup" / saved["generation"]
    manifest = load(folder / "manifest.json")
    del manifest["generation"]
    manifest["cutoff_at"] = stamp(LATER - timedelta(microseconds=1))
    gen = digest(encode(manifest))
    target = root / "backup" / gen
    folder.rename(target)
    (target / "manifest.json").write_bytes(encode(dict(manifest, generation=gen)))
    with pytest.raises(PublicationError, match="invalid_backup"):
        verify(target, gen)
    assert status(root, LATER)["last_verified_backup"] is None
    assert backup(root, LATER)["status"] == "backed_up"


def test_p53_classify_operational_clocks(fixture):
    # Make adding a new timestamp an explicit cutoff decision.
    from ipo_intel.hosting_recovery import EVIDENCE_CLOCKS, TABLE_CLOCKS

    with writer(fixture[0], "operational", 1) as db:
        clocks = db.execute("""SELECT m.name,p.name FROM sqlite_master m
            JOIN pragma_table_info(m.name) p WHERE m.type='table'""")
        excluded = {(t, c) for t, c in clocks if (c.endswith("_at") or c == "ts")
                    and c not in EVIDENCE_CLOCKS and c not in TABLE_CLOCKS.get(t, ())}
        assert excluded == {
            ("collection_jobs", "expires_at"), ("collection_jobs", "retry_at"),
            ("collection_source_limits", "next_at"), ("checkpoint_decision_revisions", "event_at"),
            ("opportunity_transition_evidence", "event_at"), ("opportunity_transitions", "event_at"),
            ("opportunity_transition_evidence", "replacement_event_at"),
            ("artifact_availability_evidence", "available_at"),
            ("artifact_availability_evidence", "unavailable_at"),
        }
        db.execute("CREATE TABLE unrelated (ts TEXT)")
        db.execute("INSERT INTO unrelated VALUES (?)", (stamp(LATER),))
        db.execute("INSERT INTO snapshots VALUES (?,?,?)", (KEY, None, "{}"))
    assert backup(fixture[0], AT)["status"] == "backed_up"


def test_p56_interrupted_initialization_never_adopts(fixture, tmp_path, monkeypatch):
    from ipo_intel import hosting_recovery
    from ipo_intel.hosting_demo import initialize
    from ipo_intel.hosting_files import create_root

    root = create_root(tmp_path / "interrupted")
    path = root / "operational/ipo.db"

    def stop(*args):
        raise OSError("interrupted after binding")

    monkeypatch.setattr(hosting_recovery, "save_control", stop)
    with pytest.raises(OSError, match="interrupted"):
        initialize(path)
    with pytest.raises(PublicationError, match="unverified_store_identity"):
        initialize(path)
    assert cli("hosting-inventory", "--root", root, expected=1)["error"]["code"] == "unverified_store_identity"
    other, _ = fixture
    shutil.copyfile(path, other / "operational/ipo.db")
    with pytest.raises(PublicationError, match="unverified_store_identity"):
        status(other, AT)


def test_p56_sealed_initial_backup_and_repeated_handoff(fixture):
    from ipo_intel.hosting_demo import initialize
    from ipo_intel.hosting_recovery import authority

    root, _ = fixture
    first = backup(root, AT)["generation"]
    with closing(sqlite3.connect(root / "backup" / first / "ipo.db")) as db:
        assert db.execute("SELECT * FROM hosting_binding").fetchall() == [(None, "operational", 1, None)]
    path = root / "operational/ipo.db"
    path.rename(root / "displaced")
    with pytest.raises(PublicationError):
        initialize(path)
    assert not path.exists()
    restore(root, first, "recovered", recover_lost=True)
    assert restore(root, first, "recovered", handoff=True)["status"] == "unchanged"
    second = backup(root, LATER, kind="important", trigger=digest(b"move"))["generation"]
    restore(root, second, "moved", handoff=True)
    assert authority(root) == {"owner": "moved", "epoch": 3}
    with pytest.raises(PublicationError, match="writer_fenced"):
        with writer(root, "recovered", 2):
            pass


def test_p54_same_revision_separate_captures_and_retry(fixture):
    root, policy = fixture
    policy["sources"][EXCHANGE]["categories"].append("subscription")
    assert confirm(root, "one", {"sub_qib": 8, "sub_nii": 5}) == 2
    assert confirm(root, "one", {"sub_retail": 7, "sub_overall": -1}) == 2
    assert confirm(root, "one", {"sub_nii": 5, "sub_qib": 8}) == 0
    publish(root, AT, AT, policy)
    row = issue(current(root))
    for fields in (row["subscriptions"], row["milestones"][-1]["fields"]):
        assert {k for k, v in fields.items() if v["carried"]} == {"sub_qib", "sub_nii"}
        assert all(v["source"] == EXCHANGE and v["observed_at"] == stamp(CLOSE) for v in fields.values())
    # A new tied receipt is distinguishable even if only one value changes.
    assert confirm(root, "two", {"sub_nii": 5, "sub_qib": 0}, known=LATER) == 2
    publish(root, LATER, LATER, policy)
    row = issue(current(root))
    for fields in (row["subscriptions"], row["milestones"][-1]["fields"]):
        assert {k for k, v in fields.items() if not v["carried"]} == {"sub_qib", "sub_nii"}
        assert fields["sub_qib"]["value"] == 0


def test_p54_tied_venue_and_new_explicit_venue(fixture):
    root, policy = fixture
    opening(root, exchanges="BSE", final_issue_price=100, bse_open=103)
    opening(root, bse_open=99)
    publish(root, AT, AT, policy)
    assert issue(current(root))["calendar_receipts"]["exchanges"]["carried"]
    opening(root, exchanges="NSE,BSE", nse_open=101)
    publish(root, AT, AT, policy)
    row = issue(current(root))
    assert not row["calendar_receipts"]["exchanges"]["carried"]
    assert row["outcome"]["listing_open_exchange"] == "NSE"
    assert row["outcome"]["listing_open_gain_rupees"] == 1


@pytest.mark.parametrize("case", ["no_attempt", "no_result", "old_full", "status", "no_schedule",
                                  "clock", "duplicate", "session_order", "scope", "not_due", "missing_price"])
def test_p55_adjacent_contradictions(fixture, case):
    root, policy = fixture
    publish(root, AT, AT, policy)
    doc = current(root)
    row = issue(doc)
    latest = row["milestones"][-1]
    if case == "no_attempt":
        doc["freshness"]["calendar_attempt_at"] = None
    elif case == "no_result":
        doc["freshness"]["calendar_attempt_result"] = None
    elif case == "old_full":
        doc["freshness"]["calendar_attempt_at"] = stamp(AT)
    elif case == "status":
        row["status"] = "closing today"
    elif case == "no_schedule":
        row["schedule"] = None
    elif case == "clock":
        event = cutoff(latest["event_at"])
        latest["fields"]["sub_retail"]["published_at"] = stamp(event - timedelta(microseconds=1))
    elif case == "duplicate":
        row["milestones"].append(dict(latest, event_at="2026-04-09T17:00:00+05:30"))
    elif case == "session_order":
        row["schedule"]["sessions"].reverse()
    elif case == "scope":
        row["financials"]["latest_total_income_cr"].update(availability="missing", period=None,
            basis=None, value=None, observed_at=None, source=None, carried=False)
    elif case == "not_due":
        row["outcome"]["reason"] = "not_due"
    else:
        row["outcome"]["reason"] = "missing_final_issue_price"
    doc["revision_id"] = digest(encode(semantic(doc)))
    reader(root).write_bytes(encode(doc))
    code, headers, body = response(reader(root), "GET", "/current.json")
    assert code == 503 and not body and "ETag" not in headers


def test_p55_partial_calendar_unknown_session_and_withheld_scope(fixture):
    from ipo_intel import operations as ops
    from ipo_intel.collection_evidence import add_record
    from ipo_intel.hosting_demo import CALENDAR, ISSUER
    from ipo_intel.publication_io import inspect

    root, policy = fixture
    policy["sources"][ISSUER]["categories"].remove("financial")
    first = cutoff("2026-04-09T07:05:00+05:30")
    second = first + timedelta(days=1)
    with writer(root, "operational", 1) as db:
        ops.log(db, "calendar", first, CALENDAR)
        ops.log(db, "calendar", second, CALENDAR, "partial", success=True)
        add_record(db, "schedule", dict(issue_id=KEY, revision="short", source=CALENDAR,
            listing_date="2026-04-10", observed_at=stamp(first), published_at=stamp(first),
            bid_open="2026-04-06T10:00:00+05:30",
            session_closes=["2026-04-06T17:00:00+05:30", "2026-04-09T17:00:00+05:30"]), first)
    publish(root, first, first, policy)
    assert issue(current(root))["schedule"]["sessions"][-1]["opens_at"] is None
    assert KEY not in inspect(current(root), first + timedelta(hours=4))["stale_subscription_fields"]
    publish(root, second, second, policy)
    doc = current(root)
    boundary = second + timedelta(minutes=25)
    assert not inspect(doc, boundary - timedelta(microseconds=1))["calendar_overdue"]
    assert inspect(doc, boundary)["calendar_overdue"]
    assert inspect(doc, boundary)["calendar"] == "partial"
    assert issue(doc)["milestones"][-1]["roles"] == ["daily_close", "final"]
    for field in issue(doc)["financials"].values():
        assert field["availability"] == "rights_withheld"
        assert all(field[k] is None for k in ("period", "basis", "source", "unit", "value"))
    assert response(reader(root), "GET", "/current.json")[0] == 200


def test_r0_combined_budget_outage_recovery_and_withdrawal(fixture):
    root, policy = fixture
    policy["sources"][EXCHANGE]["categories"].append("subscription")
    assert confirm(root, "joint", {"sub_qib": 0, "sub_retail": 12}) == 2
    opening(root, exchanges="BSE", final_issue_price=98, bse_open=120)
    publish(root, AT, AT, policy)
    first = reader(root).read_bytes()
    opening(root, LATER, bse_open=121)
    with writer(root, "operational", 1) as db:
        db.execute("INSERT INTO snapshots VALUES (?,?,?)", (KEY, stamp(LATER), '{"note":"private"}'))
    journal = QuotaJournal(root / "private/q.db")
    grant = journal.reserve("waiting", *quota(AT), AT)["ticket"]
    limits, usage, costs = quota(LATER)
    limits["operations"]["hard_free_stop"] = False
    with pytest.raises(PublicationError, match="budget_denied"):
        backup(root, LATER, budget=(journal, limits, usage, costs))
    assert reader(root).read_bytes() == first
    with pytest.raises(PublicationError, match="expired_dispatch_grant"):
        journal.transition(grant, "dispatching", at=AT)
    journal.settle(grant, dispatched=False)
    with pytest.raises(PublicationError, match="backdated_backup"):
        backup(root, AT)
    valid = (journal, *quota(LATER))
    saved = backup(root, LATER, budget=valid)
    restore(root, saved["generation"], "standby", handoff=True)
    publish(root, LATER, LATER, policy, budget=valid)
    row = issue(current(root))
    assert row["outcome"]["listing_open_gain_rupees"] == 23
    assert row["calendar_receipts"]["exchanges"]["carried"]
    assert all(not f["carried"] for f in row["milestones"][-1]["fields"].values())
    assert b"private" not in reader(root).read_bytes()
    # Withdrawal must take effect even if another outage blocks the rebuild.
    restricted = dict(policy, epoch=2, issues=[])
    with pytest.raises(PublicationError, match="budget_denied"):
        publish(root, LATER, LATER, restricted, budget=(journal, limits, usage, costs))
    assert response(reader(root), "GET", "/current.json", '"' + digest(first) + '"')[0] == 503
    assert publish(root, LATER, LATER, restricted, budget=valid)["status"] == "published"
    assert current(root)["issues"] == []
    assert current(root)["results"]["verified"] == 0
