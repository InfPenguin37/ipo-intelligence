"""Second Phase 4 review. All roots and records are fictional."""
from datetime import timedelta
import shutil
import sqlite3
from contextlib import closing

import pytest

from test_4_hosting import (AT, KEY, EXCHANGE, ISSUER, calendar_row, cli, current, fixture,
                            issue, offline, opening, ops, reader, view)
from test_4_review_corrections import LATER, crash, milestone
from ipo_intel.hosting_budget import QuotaJournal
from ipo_intel.hosting_cli import status
from ipo_intel.hosting_demo import quota
from ipo_intel.hosting_recovery import backup, restore, writer
from ipo_intel.publication import PublicationError, digest, encode, semantic, stamp
from ipo_intel.publication_io import publish, response, rollback


@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_p44_ambiguous_switch(fixture, damage):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    publish(root, AT, AT, policy)
    opening(root, LATER, nse_open=121)
    crash(root, LATER, policy)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23
    if damage == "missing":
        reader(root).unlink()
    else:
        reader(root).write_bytes(b"broken")
    assert response(reader(root), "GET", "/current.json")[0] == 503
    for _ in range(2):
        with pytest.raises(PublicationError, match="newer_revision_exists"):
            publish(root, AT + timedelta(minutes=2), LATER, policy)
        assert not reader(root).exists()
    publish(root, LATER, LATER, policy)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23


def test_p44_activation_after_rollback(fixture):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    old = publish(root, AT, AT, policy)["revision_id"]
    opening(root, LATER, nse_open=121)
    publish(root, LATER, LATER, policy)
    activated = LATER + timedelta(minutes=5)
    rollback(root, old, policy, activated)
    with pytest.raises(PublicationError, match="newer_revision_exists"):
        publish(root, LATER, LATER, policy)
    assert current(root)["revision_id"] == old
    assert status(root, LATER)["publication"] is None
    publish(root, LATER, activated + timedelta(seconds=1), policy)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == 23


@pytest.mark.parametrize("action", ["replay", "write", "publish", "backup", "status"])
def test_p45_active_substitution(fixture, action):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    old = backup(root, AT)["generation"]
    opening(root, LATER, nse_open=121)
    gen = backup(root, LATER, kind="important", trigger=digest(b"correction"))["generation"]
    restore(root, gen, "active", handoff=True)
    path = root / "restore/active/ipo.db"
    shutil.copyfile(root / "backup" / old / "ipo.db", path)
    with pytest.raises(PublicationError):
        if action == "replay":
            restore(root, gen, "active", handoff=True)
        elif action == "publish":
            publish(root, LATER, LATER, policy)
        elif action == "write":
            with writer(root, "active", 2):
                pass
        elif action == "status":
            status(root, LATER)
        else:
            backup(root, LATER + timedelta(days=1))


@pytest.mark.parametrize("source", ["outcome", "calendar", "detail"])
def test_p46_first_backup_cannot_be_backdated(fixture, source):
    root, _ = fixture
    if source == "outcome":
        opening(root, LATER, final_issue_price=98, nse_open=121, observed_at=stamp(AT))
    else:
        with writer(root, "operational", 1) as db:
            if source == "calendar":
                calendar_row(db, KEY, {"price_band_high": 101}, AT, ingested=LATER)
            else:
                ops.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 0}, AT, ISSUER, ingested=LATER)
    with pytest.raises(PublicationError, match="backdated_backup"):
        backup(root, AT)
    assert status(root, AT)["last_verified_backup"] is None
    assert backup(root, LATER)["cutoff_at"] == stamp(LATER)


def test_p47_reset_fences_prepared_dispatch(fixture):
    root, _ = fixture
    q = QuotaJournal(root / "private/budget.db")
    tomorrow = AT + timedelta(days=1)
    old = q.reserve("first", *quota(AT, 97), AT)["ticket"]
    new = QuotaJournal(q.path).reserve("next", *quota(tomorrow, 97), tomorrow)["ticket"]
    with pytest.raises(PublicationError):
        q.transition(old, "dispatching", at=AT)
    q.settle(old, dispatched=False)
    q.transition(new, "dispatching", at=tomorrow)
    q.settle(new, dispatched=True)
    assert not q.reserve("extra", *quota(tomorrow, 97), tomorrow)["reserved"]


def test_p48_repeated_value_new_revision(fixture):
    root, policy = fixture
    policy["sources"][EXCHANGE]["categories"].append("subscription")
    with writer(root, "operational", 1) as db:
        assert [milestone(db, rev, value) for rev, value in
                [("z", 12), ("a", 0), ("b", 12), ("a", 0)]] == [1, 1, 1, 0]
    publish(root, AT, AT, policy)
    row = issue(current(root))
    assert row["milestones"][-1]["fields"]["sub_retail"]["value"] == 12
    assert row["subscriptions"]["sub_retail"]["value"] == 12


def test_p49_tied_amendment_after_frozen_venue(fixture):
    root, _ = fixture
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"exchanges": "BSE"}, AT)
    assert opening(root, final_issue_price=98, bse_open=120, nse_open=121)["exchange"] == "BSE"
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"exchanges": "NSE,BSE"}, AT, ingested=LATER)
        assert ops.settlement_state(db, KEY, AT)[1] == "BSE"
        assert ops.settlement_state(db, KEY, LATER)[1] == "NSE"
        assert ops.settlement_at(db, KEY, LATER)[0] is None
    row = issue(view(fixture, LATER))
    assert row["exchanges"] == ["BSE", "NSE"]
    assert row["outcome"]["listing_open_gain_rupees"] is None
    assert opening(root, LATER, nse_open=121)["listing_open_gain_rupees"] == 23
    assert issue(view(fixture, LATER))["outcome"]["listing_open_exchange"] == "NSE"


@pytest.mark.parametrize("job", ["financials", "subscriptions"])
def test_p50_same_time_partial_receipt(fixture, job):
    root, _ = fixture
    with writer(root, "operational", 1) as db:
        if job == "subscriptions":
            old, new = "sub_retail", "sub_qib"
            def save(data, when):
                ops.save_subscription(db, {"issue_id": KEY}, data, AT, ISSUER, ingested=when)
        else:
            old, new = "latest_total_income_cr", "latest_annual_pat_cr"
            def save(data, when):
                ops.save_financials(db, KEY, dict(data, financial_period="FY2026",
                    financial_basis="consolidated", financial_units="INR crore"), AT, ISSUER, ingested=when)
        save({old: 5, new: 12}, AT)
        save({new: 0}, LATER)
    fields = issue(view(fixture, LATER))[job]
    assert fields[old]["value"] == 5 and fields[old]["carried"]
    assert fields[old]["observed_at"] == stamp(AT)
    assert fields[new]["value"] == 0 and not fields[new]["carried"]


def test_p51_opening_requires_listing_day(fixture):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    publish(root, AT, AT, policy)
    doc = current(root)
    receipts = issue(doc)["outcome"]["field_receipts"]
    midnight = AT - timedelta(hours=10)
    receipts["final_issue_price"]["observed_at"] = stamp(midnight - timedelta(days=1))
    for us in (0, -1):
        receipts["listing_open_price"]["observed_at"] = stamp(midnight + timedelta(microseconds=us))
        doc["revision_id"] = digest(encode(semantic(doc)))
        body = encode(doc)
        reader(root).write_bytes(body)
        for method, tag in [("GET", None), ("HEAD", None), ("GET", '"' + digest(body) + '"')]:
            assert response(reader(root), method, "/current.json", tag)[0] == (503 if us else 304 if tag else 200)


def test_p49_explicit_venue_between_calendar_receipts(fixture):
    root, _ = fixture
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"exchanges": "BSE"}, AT)
    assert opening(root, exchanges="NSE", final_issue_price=100, nse_open=111)["exchange"] == "NSE"
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"price_band_low": 0}, AT)
        assert ops.settlement_state(db, KEY, AT)[1] == "NSE"
        calendar_row(db, KEY, {"exchanges": "bse"}, AT)
        assert ops.settlement_state(db, KEY, AT)[1] == "BSE"
    assert opening(root, exchanges="NSE", final_issue_price=100, nse_open=111) == "Unchanged"
    assert issue(view(fixture))["outcome"]["reason"] == "missing_bse_open"


def test_p44_ambiguous_rollback_needs_fresh_activation(fixture):
    root, policy = fixture
    old = publish(root, AT, AT, policy)["revision_id"]
    opening(root, LATER, final_issue_price=98, nse_open=121)
    publish(root, LATER, LATER, policy)
    active = LATER + timedelta(minutes=10)
    crash(root, active, policy, operation="rollback", revision=old)
    reader(root).write_bytes(b"broken")
    with pytest.raises(PublicationError, match="rollback_unavailable"):
        rollback(root, old, policy, active)
    with pytest.raises(PublicationError, match="newer_revision_exists"):
        publish(root, LATER, LATER, policy)
    assert not reader(root).exists()
    publish(root, LATER, active, policy)
    assert current(root)["activated_at"] == stamp(active)


def test_p44_no_success_on_damage_before_finalize(fixture):
    root, policy = fixture
    def damage(step):
        if step == "before_finalize":
            reader(root).write_bytes(b"broken")
    with pytest.raises(PublicationError, match="installation_failed"):
        publish(root, AT, AT, policy, hook=damage)
    assert not reader(root).exists()
    assert publish(root, AT, AT, policy)["status"] == "published"


@pytest.mark.parametrize("stage", ["before_binding", "after_binding"])
def test_p45_interrupted_identity_commit(fixture, stage):
    import subprocess
    import sys
    root, policy = fixture
    gen = backup(root, AT)["generation"]
    program = """
import os,sys
from ipo_intel.hosting_recovery import restore
root,gen,stage = sys.argv[1:]
restore(root,gen,"active",handoff=True,hook=lambda s:os._exit(29) if s==stage else None)
"""
    assert subprocess.run([sys.executable, "-c", program, root, gen, stage], timeout=15).returncode == 29
    with pytest.raises(PublicationError, match="unverified_store_identity"):
        publish(root, AT, AT, policy)
    assert restore(root, gen, "active", handoff=True)["status"] == "unchanged"
    with writer(root, "active", 2) as db:
        db.execute("UPDATE ipos SET active=0")
    assert restore(root, gen, "active", handoff=True)["status"] == "unchanged"
    assert publish(root, LATER, LATER, policy)["status"] == "published"


def test_p46_cli_refuses_future_wal_receipt(fixture):
    root, _ = fixture
    args = ("hosting-backup", "--root", root, "--as-of")
    with closing(sqlite3.connect(root / "operational/ipo.db")) as keeper:
        keeper.execute("BEGIN")
        keeper.execute("SELECT count(*) FROM ipos").fetchone()
        opening(root, LATER, final_issue_price=98, nse_open=121)
        assert (root / "operational/ipo.db-wal").stat().st_size
        assert cli(*args, stamp(AT), expected=1)["error"]["code"] == "backdated_backup"
        assert cli(*args, stamp(LATER))["status"] == "backed_up"
        assert cli(*args, stamp(AT), expected=1)["error"]["code"] == "backdated_backup"
    assert status(root, AT)["last_verified_backup"] is None


def test_p45_same_epoch_archive_has_no_live_authority(fixture):
    root, policy = fixture
    gen = backup(root, AT)["generation"]
    restore(root, gen, "active", handoff=True)
    newer = backup(root, LATER, kind="important", trigger=digest(b"important"))["generation"]
    with writer(root, "active", 2) as db:
        db.execute("UPDATE ipos SET active=0")
    shutil.copyfile(root / "backup" / newer / "ipo.db", root / "restore/active/ipo.db")
    with pytest.raises(PublicationError, match="unverified_store_identity"):
        publish(root, LATER, LATER, policy)


@pytest.mark.parametrize("failure", ["stale", "early", "reset", "superseded", "corrected", "missing"])
def test_p47_dispatch_checks_every_resource(fixture, failure):
    q = QuotaJournal(fixture[0] / "private/budget.db")
    limits, meter, requested = quota(AT)
    limits["storage"] = dict(limits["operations"], max_age_seconds=60)
    meter["storage"] = dict(meter["operations"], reset_at=stamp(AT + timedelta(seconds=90)))
    requested["storage"] = 1
    ticket = q.reserve("both", limits, meter, requested, AT)["ticket"]
    if failure in {"superseded", "corrected"}:
        if failure == "superseded":
            meter["storage"]["measured_at"] = stamp(AT + timedelta(seconds=1))
        meter["storage"]["used"] = 100
        assert not q.reserve("other", limits, meter, {"storage": 1}, AT + timedelta(seconds=1))["reserved"]
    times = dict(stale=61, early=-1, reset=90, superseded=2, corrected=2)
    when = None if failure == "missing" else AT + timedelta(seconds=times[failure])
    with pytest.raises(PublicationError):
        q.transition(ticket, "dispatching", at=when)
    q.settle(ticket, dispatched=False)


def test_p47_inflight_settles_after_reset_but_cannot_dispatch_twice(fixture):
    q = QuotaJournal(fixture[0] / "private/budget.db")
    ticket = q.reserve("old", *quota(AT, 97), AT)["ticket"]
    q.transition(ticket, "dispatching", at=LATER)
    with pytest.raises(PublicationError):
        q.transition(ticket, "dispatching", at=LATER)
    day = AT + timedelta(days=1)
    assert q.reserve("next", *quota(day, 97), day)["reserved"]
    q.settle(ticket, dispatched=True)
    q.settle(ticket, dispatched=True)
    assert not q.reserve("extra", *quota(day, 97), day)["reserved"]


@pytest.mark.parametrize("exchange", ["NSE", "BSE"])
def test_p51_operational_and_reader_agree_at_midnight(fixture, exchange):
    root, policy = fixture
    midnight = AT - timedelta(hours=10)
    values = dict(final_issue_price=99, exchanges=exchange, **{exchange.lower() + "_open": 94})
    opening(root, observed_at=stamp(midnight - timedelta(microseconds=1)), **values)
    publish(root, AT, AT, policy)
    assert issue(current(root))["outcome"]["listing_open_price"] is None
    opening(root, observed_at=stamp(midnight), **values)
    publish(root, AT, AT, policy)
    assert issue(current(root))["outcome"]["listing_open_gain_rupees"] == -5
    assert response(reader(root), "GET", "/current.json")[0] == 200
