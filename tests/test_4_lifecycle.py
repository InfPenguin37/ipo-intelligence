"""Extend the existing mocked April timeline across the publication boundary."""
from contextlib import closing
import sqlite3

import pytest

from ipo_intel import config
from ipo_intel.hosting_demo import initialize
from ipo_intel.hosting_files import create_root
from ipo_intel.hosting_recovery import backup, restore
from ipo_intel.publication import load
from ipo_intel.publication_io import publish
from ipo_intel.publication_projection import build
from ipo_intel.store import Store
from test_3d_lifecycle import rehearsal, run_multiday, run_partial_calendar

KEYS = ["chittorgarh:50", "chittorgarh:51"]


def fixture_policy(db):
    # Derive labels only from the transport-trapped test store. These entries
    # grant no production permission and are never emitted as raw sources.
    sources = {}
    for label, categories, sql in (
        ("Fictional calendar", ["calendar"],
         "SELECT source FROM calendar_receipt_order UNION SELECT source FROM refresh_log WHERE job='calendar'"),
        ("Fictional issuer", ["financial", "subscription"], "SELECT DISTINCT source FROM detail_receipts"),
    ):
        for (source,) in db.execute(sql):
            if source is not None:
                rule = sources.setdefault(source, dict(label=label, categories=[]))
                rule["categories"].extend(categories)
    sources.update({
        "Synthetic notice": dict(label="Fictional exchange", categories=["schedule", "milestone", "subscription"]),
        "Synthetic exchange": dict(label="Fictional exchange", categories=["outcome", "gain"]),
    })
    return dict(kind="synthetic", issues=KEYS, sources=sources)


def managed_lifecycle(monkeypatch, root):
    # Run the mocked collector against the bound test store from discovery.
    # Replacing the live SQLite file between stages would break its identity.
    monkeypatch.setattr(config, "DB_PATH", root / "operational/ipo.db")
    initialize(config.DB_PATH)
    return root


def test_april_cli_lifecycle_publishes_and_restores(rehearsal, tmp_path, capsys, monkeypatch):
    root = managed_lifecycle(monkeypatch, create_root(tmp_path / "publication-test"))
    rehearsal[1].mkdir(exist_ok=True)  # Separate Phase 3D restore exercise.
    seen = {}
    policy = None
    import ipo_intel.publication as contract
    from urllib.parse import urlsplit
    stage_calls = []

    def capture(stage, at):
        nonlocal policy
        calls = rehearsal[2]
        count = len(calls)
        with closing(sqlite3.connect(root / "operational/ipo.db")) as db:
            rules = fixture_policy(db)
            for source, rule in rules["sources"].items():
                if "://" in source:
                    # Exact source matching may legitimately contain URL syntax;
                    # only the fixed fictional attribution is published.
                    assert urlsplit(source).hostname.endswith("chittorgarh.com")
            policy = rules
        result = publish(root, at, at, rules)
        seen[stage] = load(root / "publication/current.json")
        contract.validate(seen[stage])
        assert len(calls) == count
        assert result["revision_id"] == seen[stage]["revision_id"]
        assert len(seen[stage]["issues"]) == 2
        stage_calls.append(stage)

    run_multiday(rehearsal, tmp_path, capsys, publication=capture)
    assert stage_calls == ["discovery", "partial", "milestones", "pending", "settled", "corrected"]
    assert seen["partial"]["issues"][0]["subscriptions"]["sub_qib"]["value"] == -1
    assert seen["milestones"]["issues"][0]["milestones"][-1]["fields"]["sub_retail"]["value"] == 7
    assert seen["pending"]["issues"][0]["outcome"]["reason"] == "missing_nse_open"
    assert seen["settled"]["issues"][0]["outcome"]["listing_open_gain_rupees"] == 22
    assert seen["corrected"]["issues"][0]["outcome"]["listing_open_gain_rupees"] == 23
    last = contract.cutoff(seen["corrected"]["as_of"])
    generation = backup(root, last)["generation"]
    restore(root, generation, "independent")
    assert build(root / "restore/independent/ipo.db", last, last, policy) == seen["corrected"]
    from ipo_intel.tracking import record_outcome
    from datetime import timedelta
    copy = root / "restore/independent/ipo.db"
    later = last + timedelta(minutes=1)
    with closing(sqlite3.connect(copy)) as restored:
        frozen = restored.execute("SELECT * FROM checkpoint_decision_revisions ORDER BY rowid").fetchall()
        record_outcome(restored, dict(issue_id=KEYS[0], outcome_source="Synthetic exchange",
                       listing_date=seen["corrected"]["issues"][0]["listing_date"], nse_open=123), later)
        assert restored.execute("SELECT * FROM checkpoint_decision_revisions ORDER BY rowid").fetchall() == frozen
    assert build(copy, later, later, policy)["issues"][0]["outcome"]["listing_open_gain_rupees"] == 25
    assert build(root / "operational/ipo.db", later, later, policy)["issues"][0]["outcome"]["listing_open_gain_rupees"] == 23
    with closing(Store().con) as db:
        assert db.execute("SELECT COUNT(*) FROM checkpoint_decision_revisions").fetchone()[0] == 4
        assert db.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 0


@pytest.mark.parametrize("timeout", [False, True])
def test_partial_calendar_and_detail_failure_publishes_unchanged_membership(rehearsal, tmp_path, monkeypatch, timeout):
    from test_3d_lifecycle import at

    root = managed_lifecycle(monkeypatch, create_root(tmp_path / "partial-pub"))
    run_partial_calendar(rehearsal, monkeypatch, timeout=timeout)
    with closing(sqlite3.connect(root / "operational/ipo.db")) as db:
        rules = fixture_policy(db)
    publish(root, at(8, 10), at(8, 10), rules)
    current = load(root / "publication/current.json")
    assert [i["issue_id"] for i in current["issues"]] == KEYS
    assert current["freshness"]["calendar_attempt_result"] == "partial"
    assert current["issues"][1]["subscriptions"]["sub_retail"]["availability"] == "missing"
    publish(root, at(8, 10, 30), at(8, 10, 30), rules)
    assert load(root / "publication/current.json")["issues"][1]["subscriptions"]["sub_retail"]["value"] == 0
