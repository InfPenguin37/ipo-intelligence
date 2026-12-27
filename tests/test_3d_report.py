import hashlib
import json
import os
import subprocess
import sys

import pytest
import requests

from ipo_intel import cli, config, operations, tracking
from ipo_intel.store import Store
from test_3d_settlement import FIRST, KEY, receipt, seed


def forbidden(*args, **kwargs):
    raise AssertionError("Unexpected side effect")


def report_args():
    return ["observation-lifecycle", "--issue", KEY, "--as-of", FIRST.isoformat()]


def test_report_real_child_and_read_only(monkeypatch, capsys, tmp_path):
    root = tmp_path / "child"
    monkeypatch.setattr(config, "DB_PATH", root / "data" / "ipo.db")
    seed("NSE,BSE")
    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=98, nse_open=120, bse_open=122,
                                            outcome_source="https://fixture.invalid/?SECRET=x"), FIRST)
    path = config.DB_PATH
    before = hashlib.sha256(path.read_bytes()).digest()
    inventory = sorted(root.rglob("*"))
    monkeypatch.setattr(Store, "__init__", forbidden)
    monkeypatch.setattr(requests.Session, "get", forbidden)
    monkeypatch.setattr(tracking, "load_models", forbidden)
    monkeypatch.setattr(tracking, "predict_one", forbidden)
    assert cli.main(report_args()) == 0
    output = capsys.readouterr().out
    child = subprocess.run([sys.executable, "-m", "ipo_intel.cli", *report_args()],
                           env=dict(os.environ, IPO_HOME=str(root), IPO_ENABLE_AUTOMATION="0",
                                    IPO_ENABLE_SCRAPERS="0"), capture_output=True, text=True, timeout=20)
    assert child.returncode == 0 and child.stdout == output and not child.stderr
    report = json.loads(output)
    assert "SECRET" not in output
    assert report["schema_version"] == 1
    assert report["issue"]["issue_id"] == KEY
    assert report["outcome"]["listing_open_gain_rupees"] == 22
    assert report["outcome"]["listing_open_gain_pct"] == pytest.approx(22 / 98 * 100)
    assert report["outcome"]["listing_open_exchange"] == "NSE"
    assert report["schedule"] is None and report["checkpoints"] == []
    assert hashlib.sha256(path.read_bytes()).digest() == before
    assert sorted(root.rglob("*")) == inventory


@pytest.mark.parametrize(("state", "options", "code"), [
    ("missing", [], "store_missing"),
    ("missing", ["--as-of", "2026-04-10"], "invalid_as_of"),
    ("missing", ["--issue", " "], "invalid_issue"),
    ("empty", [], "issue_not_found"),
    ("broken", [], "store_unavailable"),
    ("malformed", [], "unreadable_evidence"),
])
def test_report_errors_are_structured(state, options, code, capsys):
    if state == "empty":
        Store().con.close()
    elif state == "broken":
        config.DB_PATH.parent.mkdir()
        config.DB_PATH.write_bytes(b"broken database")
    elif state == "malformed":
        seed()
        with Store().con as db:
            db.execute("UPDATE ipos SET data='invalid'")
    assert cli.main(report_args() + options) == 1
    assert json.loads(capsys.readouterr().out) == {"schema_version": 1, "error": {"code": code}}
    if state == "missing":
        assert not config.DB_PATH.parent.exists()


def test_snapshot_remains_consistent_during_wal_correction(monkeypatch, capsys):
    from ipo_intel import lifecycle
    from datetime import timedelta

    seed("NSE")
    later = FIRST + timedelta(minutes=1)
    with Store().con as writer:
        assert writer.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
        tracking.record_outcome(writer, receipt(final_issue_price=98, nse_open=120), FIRST)
        real_report = lifecycle.lifecycle_report

        def correct_before_composing(snapshot, issue_id, cutoff):
            tracking.record_outcome(writer, receipt(nse_open=124), later)
            return real_report(snapshot, issue_id, cutoff)

        args = report_args() + ["--as-of", later.isoformat()]
        with monkeypatch.context() as patch:
            patch.setattr(lifecycle, "lifecycle_report", correct_before_composing)
            assert cli.main(args) == 0
        first = json.loads(capsys.readouterr().out)["outcome"]
        assert first["listing_open_price"] == 120 and first["listing_open_gain_rupees"] == 22
        assert cli.main(args) == 0
        second = json.loads(capsys.readouterr().out)["outcome"]
        assert second["listing_open_price"] == 124 and second["listing_open_gain_rupees"] == 26
