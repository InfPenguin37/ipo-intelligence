"""Independent Phase 4 reproductions, using the same isolated operator as H0–H14."""
import copy
from datetime import timedelta
import sqlite3
import subprocess
import sys

import pytest

from test_4_hosting import (AT, KEY, EXCHANGE, cli, current, fixture, issue, offline,
                            opening, reader, view)
from ipo_intel.collection_evidence import accept_subscription_milestone
from ipo_intel.hosting_budget import QuotaJournal
from ipo_intel.hosting_cli import status
from ipo_intel.hosting_demo import quota
from ipo_intel.hosting_recovery import authority, backup, restore, verify, writer
from ipo_intel.publication import PublicationError, digest, encode, load, semantic, stamp
from ipo_intel.publication_io import publish, response, rollback

LATER = AT + timedelta(minutes=5)


def crash(root, at, rules, stage="after_switch", operation="publish", revision=""):
    path = root / "private/trial.json"
    path.write_bytes(encode(rules))
    program = """
import os,sys
from ipo_intel.publication_io import publish,rollback
from ipo_intel.publication import cutoff, load
root, when, path, stage, op, rev = sys.argv[1:]
def stop(step):
    if step == stage:
        os._exit(73)
at = cutoff(when)
if op == 'publish':
    publish(root, at, at, load(path), hook=stop)
else:
    rollback(root, rev, load(path), at, hook=stop)
"""
    assert subprocess.run([sys.executable, "-c", program, root, stamp(at), path, stage, operation, revision],
                          timeout=15).returncode == 73


def test_p29_k11_withdrawal_after_crash(fixture):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    restricted = copy.deepcopy(policy)
    restricted["sources"][EXCHANGE]["categories"].remove("gain")
    rev = publish(root, AT, AT, restricted)["revision_id"]
    policy["epoch"] = 2
    crash(root, LATER, policy)
    restricted["epoch"] = 3
    tag = response(reader(root), "GET", "/current.json")[1]["ETag"]
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 22
    with pytest.raises(PublicationError, match="rollback_unavailable"):
        rollback(root, rev, restricted, LATER)
    for method, etag in (("GET", None), ("HEAD", None), ("GET", tag)):
        assert response(reader(root), method, "/current.json", etag)[0] == 503


def test_p30_k13_equivalent_quota_periods(fixture):
    root, _ = fixture
    q = QuotaJournal(root / "private/q.db")
    limits, meter, _ = quota(AT, used=95)
    assert q.reserve("a", limits, meter, {"operations": 2}, AT)["reserved"]
    row = meter["operations"]
    row["period_start"] = row["period_start"].replace("+00:00", "Z")
    assert not q.reserve("b", limits, meter, {"operations": 2}, AT)["reserved"]


def test_p31_reserved_destination(fixture):
    root, _ = fixture
    gen = backup(root, AT)["generation"]
    (root / "operational").rename(root / "detached")
    with pytest.raises(PublicationError, match="unsafe_directory"):
        restore(root, gen, "operational", recover_lost=True)
    assert not (root / "restore/operational").exists()


def test_p32_k16_wrong_generation_handoff(fixture):
    root, _ = fixture
    opening(root, final_issue_price=98, nse_open=120)
    old = backup(root, AT)["generation"]
    opening(root, LATER, nse_open=121)
    new = backup(root, LATER, kind="important", trigger=digest(b"new"))["generation"]
    (root / "backup" / new).rename(root / "detached")
    (root / "backup" / old).rename(root / "backup" / new)
    (root / "operational").rename(root / "lost")
    with pytest.raises(PublicationError):
        restore(root, new, "candidate", recover_lost=True)
    with pytest.raises(PublicationError, match="missing_store"):
        authority(root)
    assert authority(root, allow_lost=True)["epoch"] == 1


def test_p33_k15_timestamp_corruption(fixture):
    root, _ = fixture
    gen = backup(root, AT)["generation"]
    manifest = root / "backup" / gen / "manifest.json"
    altered = dict(load(manifest), completed_at=stamp(LATER), cutoff_at=stamp(LATER))
    manifest.write_bytes(encode(altered))
    assert status(root, LATER)["last_verified_backup"] is None
    (root / "operational").rename(root / "lost")
    with pytest.raises(PublicationError):
        restore(root, gen, "lost-copy", recover_lost=True)


def milestone(db, rev, value, source=EXCHANGE, known=AT):
    return accept_subscription_milestone(db, dict(issue_id=KEY, milestone="final",
        event_at="2026-04-09T17:00:00+05:30", source=source, revision=rev,
        values={"sub_retail": value}, published_at=stamp(AT), observed_at=stamp(AT)), known)


def test_p34_milestone_order(fixture):
    root, rules = fixture
    rules["sources"][EXCHANGE]["categories"].append("subscription")
    with writer(root, "operational", 1) as db:
        assert milestone(db, "z", 12) and milestone(db, "a", 0)
    row = issue(view(fixture))
    assert row["subscriptions"]["sub_retail"]["value"] == 0
    assert row["milestones"][-1]["fields"]["sub_retail"]["value"] == 0


@pytest.mark.parametrize("replay", [True, False])
def test_p35_k17_missing_active_db(fixture, replay):
    root, _ = fixture
    gen = backup(root, AT)["generation"]
    restore(root, gen, "active", handoff=True)
    db = root / "restore/active/ipo.db"
    db.rename(root / "lost")
    with pytest.raises(PublicationError):
        if replay:
            restore(root, gen, "active", handoff=True)
        else:
            with writer(root, "active", 2):
                pass
    assert not db.exists()


def test_p36_backdated_retention(fixture):
    root, _ = fixture
    for h in (3, 4):
        backup(root, AT + timedelta(hours=h), kind="important", trigger=digest(bytes(h)))
    with pytest.raises(PublicationError, match="backdated"):
        backup(root, AT + timedelta(hours=2), kind="important", trigger=digest(b"earlier"))


def test_p37_corrupt_daily_retry(fixture):
    root, _ = fixture
    gen = backup(root, AT)["generation"]
    (root / "backup" / gen / "ipo.db").write_bytes(b"corrupt")
    replacement = backup(root, AT)
    assert verify(root / "backup" / replacement["generation"])


@pytest.mark.parametrize("duplicate", [False, True])
def test_p38_unsafe_json(fixture, duplicate):
    root, rules = fixture
    opening(root, final_issue_price=98, nse_open=120)
    publish(root, AT, AT, rules)
    doc = current(root)
    if duplicate:
        raw = b'{"issues":["PRIVATE_MARKER"],' + encode(doc)[1:]
    else:
        issue(doc)["outcome"]["listing_open_exchange"] = "BSE"
        doc["revision_id"] = digest(encode(semantic(doc)))
        raw = encode(doc)
    reader(root).write_bytes(raw)
    code, _, body = response(reader(root), "GET", "/current.json")
    assert code == 503 and not body


def test_p39_k12_rollback_watermark_after_crash(fixture):
    root, rules = fixture
    opening(root, final_issue_price=98, nse_open=120)
    rev = publish(root, AT, AT, rules)["revision_id"]
    opening(root, LATER, nse_open=121)
    crash(root, LATER, rules)
    rollback(root, rev, rules, LATER + timedelta(minutes=1))
    with pytest.raises(PublicationError, match="newer_revision_exists"):
        publish(root, AT + timedelta(minutes=2), LATER + timedelta(minutes=2), rules)


def test_p39_reordered_policy(fixture):
    root, rules = fixture
    publish(root, LATER, LATER, rules)
    with pytest.raises(PublicationError):
        publish(root, AT, LATER, dict(rules, issues=rules["issues"][::-1]))
    assert reader(root).exists()


def test_p40_settlement_scope(fixture):
    root, _ = fixture
    q = QuotaJournal(root / "private/q.db")
    next_day = AT + timedelta(days=1)
    a = q.reserve("logical", *quota(AT, used=97), AT)
    assert q.reserve("logical", *quota(next_day, used=97), next_day)["reserved"]
    q.settle(a.get("ticket", "logical"), dispatched=False)
    assert not q.reserve("more", *quota(next_day, used=97), next_day)["reserved"]


def test_p40_k14_retry_budgeted_backup(fixture):
    root, _ = fixture
    journal = QuotaJournal(root / "private/q.db")
    def fail(stage):
        if stage == "before_backup_commit":
            raise OSError
    with pytest.raises(OSError):
        backup(root, AT, budget=(journal, *quota(AT)), hook=fail)
    assert backup(root, AT, budget=(journal, *quota(AT)))["status"] == "backed_up"


@pytest.mark.parametrize("venues", ["nse,bse", "NSE/BSE"])
def test_p41_normalize(fixture, venues):
    opening(fixture[0], final_issue_price=98, nse_open=120, exchanges=venues)
    assert issue(view(fixture))["exchanges"] == ["BSE", "NSE"]


def test_p42_carried(fixture):
    opening(fixture[0], final_issue_price=98, nse_open=120)
    opening(fixture[0], LATER, nse_open=121)
    assert issue(view(fixture, LATER))["outcome"]["field_receipts"]["final_issue_price"]["carried"]


def test_p43_future_publication(fixture):
    root, rules = fixture
    publish(root, LATER, LATER, rules)
    assert status(root, AT)["publication"] is None


@pytest.mark.parametrize("key", ["name", "latest_annual_pat_cr", "field_receipts", "sub_retail", "event_at"])
def test_p38_nested_duplicate_rejected_before_etag(fixture, key):
    root, rules = fixture
    publish(root, AT, AT, rules)
    path = reader(root)
    token = encode(key) + b":"
    raw = path.read_bytes()
    assert token in raw
    raw = raw.replace(token, token + b'"PRIVATE_MARKER",' + token, 1)
    path.write_bytes(raw)
    for method in ("GET", "HEAD"):
        assert response(path, method, "/current.json", '"' + digest(raw) + '"')[0] == 503
    assert cli("publication-check", "--input", path, expected=1)["error"]["code"] == "invalid_json"


@pytest.mark.parametrize("payload", [b'{"x":NaN}', b'{"x":1e400}', b'"\\ud800"', b'\xff'])
def test_p38_invalid_encoding_numbers(payload):
    from ipo_intel.publication import decode
    with pytest.raises(PublicationError):
        decode(payload)


@pytest.mark.parametrize("stage", ["before_validation", "after_intent", "before_switch", "after_switch",
                                   "after_verification", "before_finalize", "after_finalize"])
def test_crash_publication_boundary(fixture, stage):
    root, rules = fixture
    opening(root, final_issue_price=98, nse_open=120)
    rev = publish(root, AT, AT, rules)["revision_id"]
    opening(root, LATER, nse_open=121)
    crash(root, LATER, rules, stage)
    publish(root, LATER, LATER, rules)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23
    rollback(root, rev, rules, LATER)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 22


def test_withdrawal_crash_and_stale_policy(fixture):
    root, rules = fixture
    publish(root, AT, AT, rules)
    restricted = dict(rules, epoch=2, issues=[])
    crash(root, LATER, restricted, "after_withdrawal")
    assert not reader(root).exists()
    with pytest.raises(PublicationError, match="stale_policy"):
        publish(root, LATER, LATER, rules)
    publish(root, LATER, LATER, restricted)
    assert not current(root)["issues"]
    with pytest.raises(PublicationError, match="conflict"):
        publish(root, LATER, LATER, dict(rules, epoch=2))
    assert not reader(root).exists()


def test_rollback_crash_and_corrupt_control(fixture):
    root, rules = fixture
    rev = publish(root, AT, AT, rules)["revision_id"]
    opening(root, LATER, final_issue_price=98, nse_open=120)
    publish(root, LATER, LATER, rules)
    crash(root, LATER, rules, "after_switch", "rollback", rev)
    with pytest.raises(PublicationError, match="newer_revision"):
        publish(root, AT, LATER, rules)
    assert current(root)["revision_id"] == rev
    (root / "private/current-meta.json").write_bytes(b"{}")
    with pytest.raises(PublicationError, match="control"):
        publish(root, LATER, LATER, rules)
    assert not reader(root).exists()


@pytest.mark.parametrize("field", ["application_revision", "companion_excluded", "sequence", "cutoff_at", "sidecar", "bytes"])
def test_manifest_strict(fixture, field):
    root, _ = fixture
    gen = backup(root, AT)["generation"]
    directory = root / "backup" / gen
    path = directory / "manifest.json"
    if field == "sidecar":
        (directory / "ipo.db-wal").write_bytes(b"x")
    elif field == "bytes":
        data = (directory / "ipo.db").read_bytes()
        (directory / "ipo.db").write_bytes(b"x" + data[1:])
    else:
        path.write_bytes(encode(dict(load(path), **{field: False})))
    with pytest.raises(PublicationError):
        verify(directory)


def test_retention_equal_time_companions_and_cleanup(fixture, monkeypatch):
    from ipo_intel import hosting_recovery as recovery
    root, _ = fixture
    backup(root, AT)
    (root / "private/manual.json").write_bytes(b"{}")
    item = backup(root, AT, include=["manual.json"])
    assert "manual.json" in verify(root / "backup" / item["generation"])["files"]
    for h in range(1, 8):
        backup(root, AT + timedelta(days=h))
    now = AT + timedelta(days=8)
    for h in range(3):
        backup(root, now, kind="important", trigger=digest(bytes(h)))
    verified = recovery.generations(root)
    assert len(verified) == 9
    assert [m["trigger"] for m in verified[-2:]] == [digest(bytes(h)) for h in (1, 2)]
    def fail(*args):
        raise OSError
    monkeypatch.setattr(recovery, "prune", fail)
    assert backup(root, now)["warning"] == "retention_failed"


def test_legacy_backup_compare_only(fixture):
    root, _ = fixture
    directory = root / "backup" / backup(root, AT)["generation"]
    m = verify(directory)
    del m["sequence"]
    gen = digest(encode({k:m[k] for k in ("kind","trigger","files","evidence")}))
    m.update(generation=gen, schema_version=1, application_revision="phase4-v1")
    (directory / "manifest.json").write_bytes(encode(m))
    directory.rename(root / "backup" / gen)
    assert restore(root, gen, "old")["cutoff_at"] is None
    assert status(root, AT)["last_verified_backup"] is None
    with pytest.raises(PublicationError):
        restore(root, gen, "transfer", handoff=True)


@pytest.mark.parametrize("damage", ["metadata", "empty", "unrelated"])
def test_writer_invalid_store(fixture, damage):
    root, _ = fixture
    db = root / "operational/ipo.db"
    if damage == "metadata":
        (root / "private/writer.json").rename(root / "lost")
    else:
        db.write_bytes(b"")
        if damage == "unrelated":
            with sqlite3.connect(db) as con:
                con.execute("CREATE TABLE unrelated (x)")
    with pytest.raises(PublicationError):
        with writer(root, "operational", 1):
            pytest.fail("admitted")


@pytest.mark.parametrize("stage", ["before_restore_commit", "after_restore_commit", "before_authority", "after_authority"])
def test_crash_handoff_and_updated_replay(fixture, stage):
    root, _ = fixture
    gen = backup(root, AT)["generation"]
    program = """
import os,sys
from ipo_intel.hosting_recovery import restore
root,gen,stage=sys.argv[1:]
restore(root,gen,"next",handoff=True,hook=lambda s:os._exit(29) if s==stage else None)
"""
    assert subprocess.run([sys.executable, "-c", program, root, gen, stage], timeout=10).returncode == 29
    assert authority(root)["epoch"] == (2 if stage == "after_authority" else 1)
    restore(root, gen, "next", handoff=True)
    with writer(root, "next", 2) as db:
        db.execute("UPDATE ipos SET active=0")
    assert restore(root, gen, "next", handoff=True)["status"] == "unchanged"
    with pytest.raises(PublicationError, match="writer_fenced"):
        opening(root)
    with pytest.raises(PublicationError, match="source_changed"):
        restore(root, gen, "another", handoff=True)
    fresh = backup(root, LATER, kind="important", trigger=digest(b"back"))
    restore(root, fresh["generation"], "return-copy", handoff=True)
    assert authority(root)["epoch"] == 3


def test_concurrent_quota_subprocess_interruption(fixture):
    root, _ = fixture
    path = root / "private/parallel.db"
    program = """
from ipo_intel.hosting_budget import QuotaJournal
from ipo_intel.hosting_demo import quota
from ipo_intel.publication import cutoff
import os, sys
at = cutoff(sys.argv[2])
limits, meter, _ = quota(at, 95)
meter["operations"]["period_start"] = sys.argv[3]
q = QuotaJournal(sys.argv[1])
print("ready", flush=True)
input()
result = q.reserve("logical", limits, meter, dict(operations=2), at)
if result["reserved"]:
    q.transition(result["ticket"], "dispatching", at=at)
    os._exit(77)
assert result["resources"]["operations"]["projected"] == 100
"""
    children = [subprocess.Popen([sys.executable, "-c", program, path, stamp(AT), start],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for start in
                ("2026-04-10T00:00:00Z", "2026-04-10T05:30:00.000000+05:30")]
    for child in children:
        assert child.stdout.readline().strip() == "ready"
    for child in children:
        child.stdin.write("\n")
        child.stdin.flush()
    assert sorted(child.wait(10) for child in children) == [0, 77]
    q = QuotaJournal(path)
    assert not q.reserve("later", *quota(AT, 96), AT)["reserved"]
    day = AT + timedelta(days=1)
    assert q.reserve("later", *quota(day, 96), day)["reserved"]


def test_quota_multiple_resources_and_transition(fixture):
    q = QuotaJournal(fixture[0] / "private/q.db")
    limits, usage, requested = quota(AT, 97)
    assert not q.reserve("bad", limits, usage, dict(requested, missing=1), AT)["reserved"]
    ticket = q.reserve("ok", limits, usage, requested, AT)["ticket"]
    q.settle(ticket, dispatched=False)
    q.settle(ticket, dispatched=False)
    with pytest.raises(PublicationError):
        q.settle(ticket, dispatched=True)
    for key in ("period_start", "reset_at"):
        changed = copy.deepcopy(usage)
        changed["operations"][key] = stamp(AT - timedelta(hours=1) if key=="period_start" else LATER)
        assert not q.reserve("changed", limits, changed, requested, AT)["reserved"]
    with sqlite3.connect(q.path) as db:
        assert db.execute("SELECT count(*) FROM allocations").fetchone()[0] == 1


def test_quota_legacy_preserved(fixture):
    q = QuotaJournal(fixture[0] / "private/q.db")
    with sqlite3.connect(q.path) as db:
        db.execute("CREATE TABLE budget AS SELECT 'unknown' AS operation")
    assert q.reserve("a", *quota(AT), AT)["reason"] == "legacy_journal_unverified"


def test_k04_crash_quota_replay(fixture):
    root, rules = fixture
    journal = QuotaJournal(root / "private/q.db")
    budget = (journal, *quota(AT))
    def fail(stage):
        if stage == "after_switch":
            raise OSError
    with pytest.raises(OSError):
        publish(root, AT, AT, rules, hook=fail, budget=budget)
    assert publish(root, AT, AT, rules, budget=budget)["status"] == "unchanged"
    backup(root, AT, budget=budget)
    assert backup(root, AT, budget=budget)["status"] == "unchanged"
    with sqlite3.connect(journal.path) as db:
        assert db.execute("SELECT status FROM attempts ORDER BY ticket").fetchall() == [("uncertain",), ("consumed",)]


def test_p34_k18_restricted_milestone(fixture):
    root, _ = fixture
    with writer(root, "operational", 1) as db:
        assert milestone(db, "z", 12)
        assert milestone(db, "a", 0, source="private", known=LATER)
    assert issue(view(fixture))["milestones"][-1]["fields"]["sub_retail"]["value"] == 12
    assert not issue(view(fixture, LATER))["milestones"]


def test_p42_calendar_same_value_and_omission(fixture):
    from ipo_intel.hosting_demo import calendar_row
    root, rules = fixture
    first = publish(root, AT, AT, rules)
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"price_band_high": 100}, LATER)
    assert publish(root, LATER, LATER, rules)["revision_id"] != first["revision_id"]
    fields = issue(current(root))["calendar_receipts"]
    assert fields["price_band_high"]["observed_at"] == stamp(LATER)
    assert fields["name"]["carried"] and not fields["price_band_high"]["carried"]


def test_p42_same_time_outcome(fixture):
    opening(fixture[0], final_issue_price=98, nse_open=120)
    opening(fixture[0], nse_open=121)
    receipts = issue(view(fixture))["outcome"]["field_receipts"]
    assert receipts["final_issue_price"]["carried"]
    assert not receipts["listing_open_price"]["carried"]


@pytest.mark.parametrize("version", [1, 2])
def test_contract_examples(version):
    from pathlib import Path
    from ipo_intel.publication import validate
    doc = load(Path(__file__).parent / f"fixtures/hosting/publication-v{version}.json")
    assert validate(doc)["schema_version"] == version
    assert issue(doc)["outcome"]["listing_open_gain_rupees"] == 22


@pytest.mark.parametrize("us", [-1, 0, 1])
def test_p43_cutoffs(fixture, us):
    from ipo_intel.publication_io import inspect
    root, policy = fixture
    at = LATER + timedelta(microseconds=us)
    rev = publish(root, AT, LATER, policy)["revision_id"]
    backup(root, LATER)
    journal = QuotaJournal(root / "private/j.db")
    with pytest.raises(PublicationError):
        backup(root, LATER, kind="important", trigger=digest(b"test"), budget=(journal,*quota(LATER, 99)))
    report = status(root, at)
    for name in ("publication", "last_verified_backup", "backup_warning"):
        assert bool(report[name]) == (us >= 0)
    opening(root, LATER, final_issue_price=98, nse_open=120)
    publish(root, LATER, LATER, policy)
    active = LATER + timedelta(hours=1)
    rollback(root, rev, policy, active)
    result = inspect(current(root), active + timedelta(microseconds=us))
    assert ("revision_id" in result) == (us >= 0)
    assert ("issue_count" in result) == (us >= 0)


@pytest.mark.parametrize("us", [-1, 0, 1])
def test_ist_and_subscription_cutoffs(fixture, us):
    from ipo_intel.publication import cutoff
    from ipo_intel.publication_io import inspect
    d = timedelta(microseconds=us)
    early = cutoff("2026-04-06T11:00:00+05:30")
    doc = view(fixture, early)
    stale = inspect(doc, early + timedelta(minutes=45) + d)["stale_subscription_fields"]
    assert ("sub_qib" in stale[KEY]) == (us >= 0)
    assert inspect(doc, cutoff("2026-04-07T07:30:00+05:30") + d)["calendar_overdue"] == (us >= 0)
    assert view(fixture, cutoff("2026-04-10T00:00:00+05:30") + d)["results"]["pending"] == (2 if us>=0 else 0)
