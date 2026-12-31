from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import timedelta
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
import requests

from ipo_intel import operations as ops
from ipo_intel.hosting_budget import PROFILES, QuotaJournal, evaluate, workload
from ipo_intel.hosting_demo import CALENDAR, EXCHANGE, ISSUER, calendar_row, initialize, quota, rules, seed
from ipo_intel.hosting_files import create_root, write_json
from ipo_intel.hosting_recovery import authority, backup, db_evidence, initial_store, restore, writer
from ipo_intel.publication import PublicationError, cutoff, digest, encode, load, semantic, stamp, validate
from ipo_intel.publication_io import inspect, publish, response, rollback
from ipo_intel.publication_projection import build
from ipo_intel.tracking import record_outcome

AT = cutoff("2026-04-10T10:00:00+05:30")
KEY = "fictional:1"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("network dispatch")
    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", fail)
    from ipo_intel import tracking
    monkeypatch.setattr(tracking, "load_models", fail)
    monkeypatch.setattr(tracking, "predict_one", fail)


@pytest.fixture
def fixture(tmp_path):
    root = create_root(tmp_path / "phase4")
    permission = rules(seed(root, 2))
    write_json(root / "private/policy.json", permission, root / "private")
    return root, permission


def opening(root, at=AT, **values):
    with writer(root, "operational", 1) as db:
        return record_outcome(db, dict(issue_id=KEY, outcome_source=EXCHANGE,
                                      listing_date="2026-04-10", **values), at)


def reader(root):
    return root / "publication/current.json"


def current(root):
    return validate(load(reader(root)))


def view(fixture, at=AT):
    root, permission = fixture
    return build(root / "operational/ipo.db", at, at, permission)


def issue(doc):
    return doc["issues"][0]


def cli(*args, expected=0, standalone=True):
    module = "ipo_intel.hosting_cli" if standalone else "ipo_intel.cli"
    child = subprocess.run([sys.executable, "-m", module, *map(str, args)], capture_output=True, text=True, timeout=15)
    assert child.returncode == expected, child.stdout + child.stderr
    assert child.stderr == ""
    return json.loads(child.stdout)


@pytest.mark.parametrize("used,state", [(69, "NORMAL"), (70, "WARNING"), (84, "WARNING"),
                                         (85, "DEGRADED"), (99, "DEGRADED"), (100, "STOPPED")])
def test_budget_thresholds(used, state):
    limits, meter, _ = quota(AT, used)
    limits["operations"]["recovery"] = 0
    assert evaluate(limits, meter, {"operations": 0}, AT)["state"] == state


def test_budget_shared_stale_reset_and_interruption(fixture):
    root, _ = fixture
    limits, meter, requested = quota(AT, 85)
    m = meter["operations"]
    m["shared"] = 10
    limits["operations"].update(increment=2, lag=1)
    q = QuotaJournal(root / "private/budget.db")
    assert not q.reserve("optional", limits, meter, requested, AT, optional=True)["reserved"]
    assert q.reserve("essential", limits, meter, requested, AT)["reserved"]
    assert not QuotaJournal(q.path).reserve("replacement", limits, meter, requested, AT)["reserved"]
    assert evaluate(limits, meter, requested, AT + timedelta(minutes=6))["state"] == "UNKNOWN"
    assert evaluate(limits, {}, requested, AT)["state"] == "UNKNOWN"
    next_at = AT + timedelta(days=1)
    assert q.reserve("next-period", *quota(next_at), next_at)["reserved"]
    assert not evaluate({"operations": {"allowance": 100}}, meter, requested, AT)["allows_essential"]


def test_concurrent_quota_reservations(fixture):
    root, _ = fixture
    q = QuotaJournal(root / "private/budget.db")
    limits, meter, _ = quota(AT, 95)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda n: q.reserve(str(n), limits, meter, {"operations": 2}, AT), (1, 2)))
    assert sorted(r["reserved"] for r in results) == [False, True]
    chosen = next(r["ticket"] for r in results if r["reserved"])
    q.settle(chosen, dispatched=False)
    assert q.reserve("after-cancel", limits, meter, {"operations": 2}, AT)["reserved"]


@pytest.mark.parametrize("profile", PROFILES)
def test_workload_scenarios(profile):
    result = workload(profile)
    assert result["checks"] == 132 * result["inputs"]["days"]
    assert result["continuous_checks"] > result["checks"] >= result["source_requests"]["calendar"]
    assert result["source_requests"]["robots"] and result["source_requests"]["fallback"]
    assert result["egress_bytes"] > result["cached_egress_bytes"] > 0
    assert result["storage_bytes"]["24"] > result["storage_bytes"]["1"]
    assert result["remote_db_rows_per_reader"] == 0
    if profile == "viral":
        assert result["reader_requests"] > workload("stress")["reader_requests"]


def test_public_projection_and_open_current_history(fixture):
    root, permission = fixture
    before = view(fixture, cutoff("2026-04-06T11:00:00+05:30"))
    sub = issue(before)["subscriptions"]
    assert sub["sub_retail"]["value"] == 5 and sub["sub_retail"]["carried"]
    assert sub["sub_qib"]["value"] == -1
    assert sub["sub_nii"]["availability"] == "missing"
    assert issue(before)["financials"]["latest_annual_pat_cr"]["period"] == "FY2026"
    opening(root, final_issue_price=98, bse_open=122)
    assert issue(view(fixture))["outcome"]["reason"] == "missing_nse_open"
    later = AT + timedelta(minutes=5)
    opening(root, later, nse_open=120)
    assert issue(view(fixture, later))["outcome"]["listing_open_gain_rupees"] == 22
    correction = later + timedelta(minutes=5)
    opening(root, correction, nse_open=121)
    doc = view(fixture, correction)
    assert doc["results"]["mean_pct"] == pytest.approx(23 / 98 * 100)
    assert doc["results"]["percentage_count"] == doc["results"]["verified"] == 1
    assert doc["results"]["pending"] == 1
    assert [m["roles"] for m in issue(doc)["milestones"]] == [["daily_close", "final"]]
    assert set(doc["accuracy"].values()) == {"withheld", "ml_deferred", None}
    assert issue(view(fixture, later))["outcome"]["listing_open_gain_rupees"] == 22
    assert len(doc["issues"]) == 2 and doc["issues"][0]["name"] == doc["issues"][1]["name"]


@pytest.mark.parametrize("exchange,field,price,opened,expected", [
    ("NSE,BSE", "nse_open", 98, 98, 0), ("BSE", "bse_open", 98, 91, -7),
    ("NSE", "nse_open", 0, -2, -2),
])
def test_outcome_numeric_boundaries(fixture, exchange, field, price, opened, expected):
    root, _ = fixture
    opening(root, exchanges=exchange, final_issue_price=price, **{field: opened})
    outcome = issue(view(fixture))["outcome"]
    assert outcome["listing_open_gain_rupees"] == expected
    assert outcome["listing_open_gain_pct"] == (expected / price * 100 if price else None)
    assert outcome["listing_open_exchange"] == field.split("_")[0].upper()
    if not price:
        assert outcome["reason"] == "undefined_percentage"


def test_exchange_and_actual_date_amendments(fixture):
    root, _ = fixture
    opening(root, exchanges="BSE", final_issue_price=98, bse_open=120)
    change = AT + timedelta(minutes=3)
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"exchanges": "BSE,NSE"}, change)
    assert issue(view(fixture, change))["outcome"]["reason"] == "missing_nse_open"
    opening(root, change + timedelta(minutes=1), nse_open=120)
    assert issue(view(fixture, change + timedelta(minutes=1)))["outcome"]["listing_open_gain_rupees"] == 22
    next_day = AT + timedelta(days=1)
    with writer(root, "operational", 1) as db:
        record_outcome(db, dict(issue_id=KEY, outcome_source=EXCHANGE, listing_date="2026-04-11",
                                final_issue_price=98), next_day)
    result = issue(view(fixture, next_day))["outcome"]
    assert result["listing_date"] == "2026-04-11" and result["listing_open_price"] is None


def test_private_fields_and_revoked_outcome_rights(fixture):
    root, permission = fixture
    opening(root, final_issue_price=98, nse_open=120)
    mark = "PRIVATE_LIFECYCLE_MARKER"
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"detail_url": f"https://example.invalid/?secret={mark}"}, AT)
        ops.save_subscription(db, {"issue_id": KEY}, {"sub_retail": 7}, AT, mark)
        ops.log(db, "calendar", AT, CALENDAR, mark, issue_id="")
        db.execute("INSERT INTO snapshots VALUES (?,?,?)", (KEY, stamp(AT), mark))
    original = publish(root, AT, AT, permission)
    assert mark.encode() not in reader(root).read_bytes()
    assert issue(current(root))["subscriptions"]["sub_retail"]["availability"] == "rights_withheld"
    permission["epoch"] = 2
    permission["sources"][EXCHANGE]["categories"].remove("gain")
    changed = AT + timedelta(minutes=1)
    with pytest.raises(PublicationError, match="rollback_unavailable"):
        rollback(root, original["revision_id"], permission, changed)
    assert not reader(root).exists()
    publish(root, changed, changed, permission)
    assert issue(current(root))["outcome"]["reason"] == "rights_withheld"
    assert current(root)["results"]["verified"] == 0


def test_unknown_schema_optional_and_nested_field(fixture):
    doc = view(fixture)
    bad = dict(doc, schema_version=99)
    with pytest.raises(PublicationError, match="unsupported_schema"):
        validate(bad)
    doc["next_refresh_at"] = stamp(AT + timedelta(hours=1))
    doc["revision_id"] = digest(encode(semantic(doc)))
    assert validate(doc)
    issue(doc)["subscriptions"]["sub_nii"]["secret"] = "PRIVATE_TOKEN"
    doc["revision_id"] = digest(encode(semantic(doc)))
    with pytest.raises(PublicationError, match="publication_invalid"):
        validate(doc)


def test_partial_delayed_renamed_and_alias(fixture):
    root, _ = fixture
    delta = AT + timedelta(minutes=5)
    with writer(root, "operational", 1) as db:
        calendar_row(db, "fictional:3", {"name": "Renamed IPO", "closing_date": "2026-04-10"}, AT, delta)
        db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
                   ("fictional:3", KEY, stamp(AT), "fixture", "fixture mapping"))
        ops.log(db, "calendar", AT, CALENDAR, "partial")
    before = view(fixture, delta - timedelta(microseconds=1))
    after = view(fixture, delta)
    assert issue(before)["name"] == "Example IPO"
    assert issue(after)["name"] == "Renamed IPO"
    assert len(after["issues"]) == 2
    assert inspect(after, delta)["calendar"] == "partial"


def test_ist_midnight_and_stale_source(fixture):
    root, permission = fixture
    at = cutoff("2026-04-10T00:00:00+05:30")
    doc = view(fixture, at)
    assert doc["results"]["pending"] == 2
    assert view(fixture, at - timedelta(microseconds=1))["results"]["pending"] == 0
    publish(root, at, at, permission)
    before = reader(root).read_bytes()
    with writer(root, "operational", 1) as db:
        ops.log(db, "calendar", AT, CALENDAR, "timeout", success=False)
    assert inspect(current(root), AT)["calendar"] == "stale"
    assert reader(root).read_bytes() == before
    assert view(fixture)["freshness"]["calendar_attempt_result"] == "failed"


def test_identical_and_same_value_later(fixture):
    root, permission = fixture
    earlier = AT - timedelta(days=3)
    first = publish(root, earlier, earlier, permission)
    assert publish(root, earlier, earlier, permission)["status"] == "unchanged"
    with writer(root, "operational", 1) as db:
        ops.save_subscription(db, {"issue_id": KEY}, {"sub_qib": -1}, earlier, ISSUER)
    other = publish(root, earlier, earlier, permission)
    assert other["revision_id"] != first["revision_id"]
    assert issue(current(root))["subscriptions"]["sub_qib"]["value"] == -1
    assert len(list((root / "publication").iterdir())) == 1


def test_http_read_only_and_private_inaccessible(fixture):
    root, permission = fixture
    publish(root, AT, AT, permission)
    file = reader(root)
    code, headers, body = response(file, "GET", "/current.json")
    assert code == 200 and validate(json.loads(body))
    assert response(file, "GET", "/current.json", headers["ETag"])[0] == 304
    assert response(file, "HEAD", "/current.json")[2] == b""
    assert response(file, "POST", "/current.json")[0] == 405
    assert response(file, "GET", "/../private/policy.json")[0] == 404
    assert response(file, "GET", "/")[0] == 404
    standalone = subprocess.run([sys.executable, "-c",
        "import sys;from pathlib import Path;from ipo_intel.publication_io import response;"
        "print(response(Path(sys.argv[1]),'GET','/current.json')[0]);"
        "assert 'sklearn' not in sys.modules and 'sqlite3' not in sys.modules and 'requests' not in sys.modules",
        str(file)], capture_output=True, text=True, timeout=8)
    assert standalone.returncode == 0 and standalone.stdout == "200\n", standalone.stderr


@pytest.mark.parametrize("stage", ["before_validation", "before_switch", "after_switch"])
def test_crash_then_restart_publication(fixture, stage):
    root, permission = fixture
    opening(root, final_issue_price=98, nse_open=120)
    first = publish(root, AT, AT, permission)
    later = AT + timedelta(minutes=5)
    opening(root, later, nse_open=121)
    program = """
import os, sys
from pathlib import Path
from ipo_intel.publication import cutoff, load
from ipo_intel.publication_io import publish
root, when, stage = sys.argv[1:]
at = cutoff(when)
def stop(point):
    if point == stage:
        os._exit(23)
publish(root, at, at, load(Path(root) / 'private/policy.json'), hook=stop)
"""
    status = subprocess.run([sys.executable, "-c", program, str(root), stamp(later), stage],
                            timeout=10, check=False).returncode
    assert status == 23
    gain = issue(current(root))["outcome"]["listing_open_gain_rupees"]
    assert gain == (23 if stage == "after_switch" else 22)
    assert publish(root, later, later, permission)["revision_id"] != first["revision_id"]
    assert publish(root, later, later, permission)["status"] == "unchanged"


def test_concurrent_publish_read_and_clock_skew(fixture):
    root, permission = fixture
    opening(root, final_issue_price=98, nse_open=120)
    first = publish(root, AT, AT, permission)
    later = AT + timedelta(minutes=5)
    opening(root, later, nse_open=121)
    from threading import Event
    switched = Event()
    release = Event()

    def hold(stage):
        if stage == "before_switch":
            switched.set()
            assert release.wait(5)

    with ThreadPoolExecutor(2) as pool:
        new = pool.submit(publish, root, later, later, permission, hook=hold)
        try:
            assert switched.wait(5)
            contender = pool.submit(publish, root, AT, later, permission)
            assert current(root)["revision_id"] == first["revision_id"]
        finally:
            release.set()
        assert new.result()["status"] == "published"
        with pytest.raises(PublicationError, match="newer_revision_exists"):
            contender.result()
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23


def test_corrupt_candidate_current_and_expired_rollback(fixture):
    root, permission = fixture
    older = publish(root, AT, AT, permission)
    later = AT + timedelta(minutes=10)
    opening(root, later, final_issue_price=98, nse_open=120)
    with pytest.raises(PublicationError):
        publish(root, later, later, permission, builder=lambda *args: {})
    assert current(root)["revision_id"] == older["revision_id"]
    publish(root, later, later, permission)
    reader(root).write_bytes(b"broken")
    assert response(reader(root), "GET", "/current.json")[0] == 503
    assert rollback(root, older["revision_id"], permission, later)["status"] == "rolled_back"
    with pytest.raises(PublicationError, match="rollback_unavailable"):
        rollback(root, older["revision_id"], permission, later + timedelta(hours=24))


def test_missing_store_empty_and_unsafe_paths(tmp_path):
    root = create_root(tmp_path / "empty")
    with pytest.raises(PublicationError, match="missing_store"):
        publish(root, AT, AT, rules([]))
    assert not reader(root).exists()
    initialize(root / "operational/ipo.db")
    publish(root, AT, AT, rules([]))
    assert current(root)["issues"] == []
    link = tmp_path / "linked"
    link.symlink_to(root, target_is_directory=True)
    with pytest.raises(PublicationError, match="unsafe_directory"):
        publish(link, AT, AT, rules([]))


def test_wal_backup_companion_restore_and_copy_only(fixture):
    root, permission = fixture
    path = root / "operational/ipo.db"
    companion = root / "private/ledger.csv"
    companion.write_text("private synthetic marker\n")
    with closing(sqlite3.connect(path)) as keeper:
        assert keeper.execute("PRAGMA journal_mode=WAL").fetchone()[0] == "wal"
        keeper.execute("BEGIN")
        keeper.execute("SELECT count(*) FROM ipos").fetchone()
        opening(root, final_issue_price=98, nse_open=120)
        assert path.with_name("ipo.db-wal").stat().st_size > 0
        saved = backup(root, AT, include=("ledger.csv",))
        generation = saved["generation"]
        assert backup(root, AT)["status"] == "unchanged"
        restored = restore(root, generation, "restored")
        assert restored["status"] == "restored"
        assert restore(root, generation, "restored")["status"] == "unchanged"
        copy_db = root / "restore/restored/ipo.db"
        assert db_evidence(copy_db) == db_evidence(path, sealed=True)
        assert (copy_db.parent / "ledger.csv").read_bytes() == companion.read_bytes()
        later = AT + timedelta(minutes=5)
        with closing(sqlite3.connect(copy_db)) as db:
            record_outcome(db, dict(issue_id=KEY, listing_date="2026-04-10", outcome_source=EXCHANGE,
                                    nse_open=123), later)
        assert issue(build(copy_db, later, later, permission))["outcome"]["listing_open_gain_rupees"] == 25
        assert issue(view(fixture, later))["outcome"]["listing_open_gain_rupees"] == 22


def test_migration_interrupt_late_writer_and_resume(fixture):
    root, permission = fixture
    opening(root, final_issue_price=98, nse_open=120)
    saved = backup(root, AT)
    gen = saved["generation"]

    def interrupted(stage):
        if stage == "before_restore_commit":
            raise OSError("transfer interrupted")

    with pytest.raises(OSError):
        restore(root, gen, "stage", handoff=True, hook=interrupted)
    assert authority(root) == {"owner": "operational", "epoch": 1}
    restore(root, gen, "stage", handoff=True)
    assert authority(root) == {"owner": "stage", "epoch": 2}
    with pytest.raises(PublicationError, match="writer_fenced"):
        opening(root, AT + timedelta(minutes=5), nse_open=121)
    later = AT + timedelta(minutes=10)
    with writer(root, "stage", 2) as db:
        record_outcome(db, dict(issue_id=KEY, listing_date="2026-04-10", outcome_source=EXCHANGE, nse_open=121), later)
    publish(root, later, later, permission)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23


def test_budget_and_backup_failure_isolate_business_commit(fixture):
    root, _ = fixture
    saved = backup(root, AT)
    important = digest(b"important-event")
    opening(root, final_issue_price=98, nse_open=120)
    journal = QuotaJournal(root / "private/budget.db")
    with pytest.raises(PublicationError, match="budget_denied"):
        backup(root, AT, kind="important", trigger=important, budget=(journal, *quota(AT, used=99)))

    def interrupt(stage):
        if stage == "before_backup_commit":
            raise OSError("disk outage")

    with pytest.raises(OSError):
        backup(root, AT, kind="important", trigger=important, hook=interrupt)
    assert issue(view(fixture))["outcome"]["listing_open_gain_rupees"] == 22
    assert len(list((root / "backup").iterdir())) == 1
    restore(root, saved["generation"], "host-loss")
    assert issue(build(root / "restore/host-loss/ipo.db", AT, AT, fixture[1]))["outcome"]["status"] == "outcome_pending"
    assert backup(root, AT, kind="important", trigger=important)["status"] == "backed_up"
    assert backup(root, AT, kind="important", trigger=important)["status"] == "unchanged"
    corrupt = root / "backup" / saved["generation"] / "ipo.db"
    corrupt.write_bytes(b"broken")
    with pytest.raises(PublicationError, match="invalid_backup"):
        restore(root, saved["generation"], "corrupt")


@pytest.mark.parametrize("sql", sorted((Path(__file__).parent / "fixtures/observation_schemas").glob("*.sql")),
                         ids=lambda p: p.stem)
def test_historical_schema_restore(tmp_path, sql):
    root = create_root(tmp_path / "historical")
    path = root / "operational/ipo.db"
    source = root / "private/legacy.db"
    with closing(sqlite3.connect(source)) as db, db:
        db.executescript(sql.read_text())
        db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, '{"name":"Synthetic legacy"}', stamp(AT)))
        db.execute("INSERT INTO history(name,listing_date) VALUES ('Legacy',NULL)")
        db.execute("INSERT INTO predictions(forecast_id,issue_id,origin,payload) VALUES (?,?,?,?)",
                   ("legacy-private", KEY, "legacy", "PRIVATE_RECORD"))
        db.commit()
    original = db_evidence(source)
    with closing(sqlite3.connect(source)) as orig, initial_store(root) as dest:
        orig.backup(dest)
    before = db_evidence(path, sealed=True)
    saved = backup(root, AT)
    restore(root, saved["generation"], "legacy")
    legacy = root / "restore/legacy/ipo.db"
    assert db_evidence(legacy) == db_evidence(path, sealed=True) == before
    program = """import sys,json
from pathlib import Path
from ipo_intel.hosting_recovery import db_evidence
print(json.dumps(db_evidence(Path(sys.argv[1]))))
"""
    child = subprocess.run([sys.executable, "-c", program, legacy], capture_output=True,
                           check=True, text=True, timeout=10)
    assert json.loads(child.stdout) == before
    assert build(legacy, AT, AT, rules([]))["issues"] == []
    assert db_evidence(legacy) == before
    # Compare every original schema object and row after excluding just
    # the hosting-only table from a disposable inspection copy.
    check = tmp_path / "business.db"
    with closing(sqlite3.connect(legacy)) as restored, closing(sqlite3.connect(check)) as scratch:
        restored.backup(scratch)
        scratch.execute("DROP TABLE hosting_binding")
    assert db_evidence(source) == db_evidence(check) == original


def test_operator_cli(tmp_path):
    root = tmp_path / "demo"
    output = cli("hosting-rehearsal", "--root", root, "--profile", "normal", standalone=False)
    assert output["current_gain"] == 23 and output["copy_gain"] == 25
    path = reader(root)
    assert cli("publication-check", "--input", path)["status"] == "valid"
    assert cli("publication-inspect", "--input", path, "--as-of", stamp(AT))["availability"] == "unavailable"
    assert cli("publication-inspect", "--input", path, "--as-of", stamp(AT + timedelta(hours=1)))["issue_count"] == 3
    assert cli("hosting-status", "--root", root, "--as-of", stamp(AT))["operational_store"]
    assert cli("hosting-inventory", "--root", root)["objects"]
    assert cli("publication-check", "--input", path.parent / "missing", expected=1)["error"]
    assert cli("hosting-rehearsal", "--root", root, "--profile", "normal", expected=1)["error"]["code"] == "unsafe_directory"



def test_restore_process_dies_after_install_and_handoff_resumes(fixture):
    root, _ = fixture
    saved = backup(root, AT)
    gen = saved["generation"]
    child = """
import os, sys
from ipo_intel.hosting_recovery import restore
def stop(stage):
    if stage == 'after_restore_commit':
        os._exit(23)
restore(sys.argv[1], sys.argv[2], 'stage', handoff=True, hook=stop)
"""
    assert subprocess.run([sys.executable, "-c", child, str(root), gen], timeout=10).returncode == 23
    assert authority(root)["owner"] == "operational"
    assert restore(root, gen, "stage", handoff=True)["status"] == "unchanged"
    assert authority(root)["owner"] == "stage"
    with pytest.raises(PublicationError, match="writer_fenced"):
        opening(root, nse_open=1)


def test_snapshot_excludes_wal_commit_made_after_capture(fixture, monkeypatch):
    from ipo_intel import publication_projection as projection
    root, _ = fixture
    opening(root, final_issue_price=98, nse_open=120)
    at = AT + timedelta(minutes=1)
    original = projection.project

    def during_snapshot(db, cutoff_at, published_at, policy):
        opening(root, at, nse_open=121)
        return original(db, cutoff_at, published_at, policy)

    with monkeypatch.context() as patch:
        patch.setattr(projection, "project", during_snapshot)
        assert issue(view(fixture, at))["outcome"]["listing_open_gain_rupees"] == 22
    assert issue(view(fixture, at))["outcome"]["listing_open_gain_rupees"] == 23


def test_newer_noop_advances_publication_cutoff_guard(fixture):
    root, permission = fixture
    publish(root, AT, AT, permission)
    later = AT + timedelta(minutes=10)
    assert publish(root, later, later, permission)["status"] == "unchanged"
    with pytest.raises(PublicationError, match="newer_revision_exists"):
        publish(root, AT + timedelta(minutes=5), later, permission)


def test_stale_quota_and_viral_traffic_during_provider_outage(fixture):
    root, permission = fixture
    publish(root, AT, AT, permission)
    later = AT + timedelta(minutes=6)
    journal = QuotaJournal(root / "private/budget.db")
    before = reader(root).read_bytes()
    with writer(root, "operational", 1) as db:
        ops.log(db, "calendar", later, CALENDAR, "provider outage", success=False)
    with pytest.raises(PublicationError, match="budget_denied"):
        publish(root, later, later, permission, budget=(journal, *quota(AT)))
    assert reader(root).read_bytes() == before
    assert response(reader(root), "GET", "/current.json")[0] == 200
    assert workload("viral")["reader_requests"] > 100000
    assert inspect(current(root), later)["calendar_overdue"]


def test_budget_and_backup_cli(fixture, tmp_path):
    root, _ = fixture
    limits, usage, _ = quota(AT)
    for name, data in (("limits", limits), ("usage", usage), ("measurements", {"snapshot_bytes": 8000})):
        (tmp_path / f"{name}.json").write_bytes(encode(data))
    assert cli("hosting-budget", "--profile", "normal", "--as-of", stamp(AT),
               "--limits", tmp_path / "limits.json", "--usage", tmp_path / "usage.json",
               "--measurements", tmp_path / "measurements.json")["state"] == "UNKNOWN"
    saved = cli("hosting-backup", "--root", root, "--as-of", stamp(AT))
    assert cli("hosting-restore", "--root", root, "--generation", saved["generation"],
               "--destination", "cli-restore")["status"] == "restored"
    policy_path = root / "private/policy.json"
    published = cli("publication-build", "--output", root, "--as-of", stamp(AT), "--policy", policy_path)
    later = AT + timedelta(minutes=5)
    opening(root, later, final_issue_price=98, nse_open=120)
    cli("publication-build", "--output", root, "--as-of", stamp(later), "--policy", policy_path)
    assert cli("publication-rollback", "--root", root, "--revision", published["revision_id"],
               "--as-of", stamp(later), "--policy", policy_path)["status"] == "rolled_back"


def test_verified_recovery_after_simulated_host_loss(fixture):
    root, permission = fixture
    opening(root, final_issue_price=98, nse_open=120)
    saved = backup(root, AT)
    later = AT + timedelta(minutes=10)
    opening(root, later, nse_open=121)
    with pytest.raises(PublicationError, match="authoritative_store_present"):
        restore(root, saved["generation"], "disaster", recover_lost=True)
    path = root / "operational"
    path.rename(root / "lost-host-disk")
    restore(root, saved["generation"], "disaster", recover_lost=True)
    assert authority(root) == {"owner": "disaster", "epoch": 2}
    publish(root, later, later, permission)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 22
    assert (later - cutoff(saved["cutoff_at"])).total_seconds() == 600
    assert issue(build(root / "lost-host-disk/ipo.db", later, later, permission))["outcome"]["listing_open_gain_rupees"] == 23


def test_year_boundary_and_daily_calendar_grace(tmp_path):
    root = create_root(tmp_path / "new-year")
    initialize(root / "operational/ipo.db")
    december = cutoff("2026-12-31T07:01:00+05:30")
    jan_early = cutoff("2027-01-01T07:20:00+05:30")
    jan_grace = cutoff("2027-01-01T07:30:00+05:30")
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"name": "January Issue", "opening_date": "2027-01-01"}, december)
        ops.log(db, "calendar", december, CALENDAR)
        ops.log(db, "calendar", jan_early, CALENDAR, "one scope delayed")
        ops.log(db, "calendar", jan_grace, CALENDAR)
    permission = rules([KEY])
    first = build(root / "operational/ipo.db", jan_early, jan_early, permission)
    assert issue(first)["status"] == "awaiting dates"
    assert not inspect(first, jan_early)["calendar_overdue"]
    assert inspect(first, jan_grace)["calendar_overdue"]
    assert inspect(build(root / "operational/ipo.db", jan_grace, jan_grace, permission), jan_grace)["calendar"] == "fresh"


def test_partial_financial_statement_scope_preserved(fixture):
    root, _ = fixture
    later = AT + timedelta(minutes=5)
    with writer(root, "operational", 1) as db:
        ops.save_financials(db, KEY, dict(latest_total_income_cr=200, financial_period="FY2027",
                                        financial_units="INR crore", financial_basis="standalone"), later, ISSUER)
    i = issue(view(fixture, later))
    assert i["financials"]["latest_total_income_cr"]["value"] == 200
    assert i["financials"]["latest_total_income_cr"]["basis"] == "standalone"
    assert i["financials"]["latest_annual_pat_cr"]["period"] == "FY2026"
    assert i["financials"]["latest_annual_pat_cr"]["carried"]
    assert i["data_quality"] == ["financial_statement_incomplete"]


def test_restore_expired_job_cannot_authorize_retired_writer(fixture):
    from ipo_intel.collection_control import Reservation
    from ipo_intel.observation_jobs import plan_jobs
    root, _ = fixture
    with writer(root, "operational", 1) as db:
        claim = Reservation(db, "subscriptions", KEY, AT, AT)
        assert not claim.reason
    gen = backup(root, AT)["generation"]
    later = AT + timedelta(hours=1)

    def interrupt(stage):
        if stage == "before_restore_commit":
            raise OSError("simulated interruption")

    with pytest.raises(OSError, match="simulated interruption"):
        restore(root, gen, "next-owner", handoff=True, hook=interrupt)
    assert authority(root)["owner"] == "operational"
    restore(root, gen, "next-owner", handoff=True)
    with pytest.raises(PublicationError, match="writer_fenced"):
        with writer(root, "operational", 1):
            raise AssertionError("late writer passed admission")
    with writer(root, "next-owner", 2) as db:
        rows = plan_jobs(db, later, historical=False)
        assert all(row["job"] != "subscriptions" for row in rows)


def test_publication_retention_only_one_previous(fixture):
    root, permission = fixture
    at = AT
    for i in range(4):
        opening(root, at, final_issue_price=98, nse_open=120 + i)
        publish(root, at, at, permission)
        at += timedelta(minutes=30)
    assert list((root / "publication").iterdir()) == [reader(root)]
    assert len(list((root / "private").glob("previous*.json"))) == 1
    assert load(root / "private/previous.json")["document"]["results"]["mean_pct"] == pytest.approx(24 / 98 * 100)


def test_fictional_phase5_interface_example():
    example = Path(__file__).parent / "fixtures/hosting/publication-v1.json"
    assert issue(validate(load(example)))["outcome"]["listing_open_gain_rupees"] == 22


def test_backup_warning_preserved_after_important_failure(fixture):
    from ipo_intel.hosting_cli import status
    root, _ = fixture
    backup(root, AT)
    event = digest(b"a correction")
    later = AT + timedelta(minutes=5)
    with pytest.raises(PublicationError, match="budget_denied"):
        backup(root, later, kind="important", trigger=event,
               budget=(QuotaJournal(root / "private/q.db"), *quota(later, used=99)))
    report = status(root, later)
    assert report["last_verified_backup"] == stamp(AT)
    assert report["backup_warning"]["failure"] == "budget_denied"
    backup(root, later, kind="important", trigger=event)
    assert status(root, later)["backup_warning"] is None
