"""P57 and P58. Fictional roots, isolated CLI calls and the static reader."""
from contextlib import closing
import sqlite3

import pytest

from ipo_intel.hosting_files import read_control, save_control
from ipo_intel.hosting_recovery import authority, backup, db_path, restore, verify
from ipo_intel.publication import PublicationError, digest, encode, semantic
from ipo_intel.publication_io import publish, response
from test_4_hosting import (AT, KEY, calendar_row, cli, current, fixture, issue, offline,
                            opening, reader, writer)


@pytest.mark.parametrize("condition", ["missing", "promoted_missing", "unbound"])
def test_p57_compare_before_transfer(fixture, condition):
    root, policy = fixture
    opening(root, final_issue_price=98, nse_open=120)
    publish(root, AT, AT, policy)
    gen = backup(root, AT)["generation"]
    if condition == "promoted_missing":
        restore(root, gen, "active", handoff=True)
        gen = backup(root, AT, kind="important", trigger=digest(b"next"))["generation"]
    control = root / "private/writer.json"
    state = read_control(control)
    source = db_path(root, state["owner"])
    if condition == "unbound":
        # Pre-binding writer metadata still identifies the protected destination.
        state.pop("token")
        save_control(control, state)
        with closing(sqlite3.connect(source)) as db:
            db.execute("DROP TABLE hosting_binding")
    else:
        source.rename(root / "displaced.db")

    before = control.read_bytes(), reader(root).read_bytes()
    args = ("hosting-restore", "--root", root, "--generation", gen, "--destination", "inspect")
    assert cli(*args)["status"] == "restored"
    assert cli(*args)["status"] == "unchanged"
    folder = root / "restore/inspect"
    assert verify(folder, gen) == verify(root / "backup" / gen, gen)
    with closing(sqlite3.connect((folder / "ipo.db").as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("SELECT listing_open_gain_rupees FROM listing_outcomes").fetchone() == (22,)
        assert db.execute("SELECT token FROM hosting_binding").fetchone() == (None,)
    with pytest.raises(PublicationError):
        authority(root)
    assert cli(*args, "--handoff", expected=1)["error"]
    assert (control.read_bytes(), reader(root).read_bytes()) == before
    assert not (root / "private/handoff.json").exists()
    if condition == "unbound":
        assert cli(*args, "--recover-lost", expected=1)["error"]
        assert source.exists() and control.read_bytes() == before[0]
    else:
        assert not source.exists()
        assert cli(*args, "--recover-lost")["status"] == "unchanged"
        assert authority(root) == {"owner": "inspect", "epoch": state["epoch"] + 1}


def document(root, policy, version, exchanges):
    with writer(root, "operational", 1) as db:
        calendar_row(db, KEY, {"exchanges": exchanges}, AT)
    publish(root, AT, AT, policy)
    doc = current(root)
    if version == 1:
        doc["schema_version"] = 1
        del doc["activated_at"]
        for row in doc["issues"]:
            del row["calendar_receipts"]
    return doc


def read_codes(root, doc):
    doc["revision_id"] = digest(encode(semantic(doc)))
    body = encode(doc)
    reader(root).write_bytes(body)
    return [response(reader(root), method, "/current.json", tag)[0]
            for method, tag in (("GET", None), ("HEAD", None), ("GET", '"' + digest(body) + '"'))]


@pytest.mark.parametrize("version", [1, 2])
@pytest.mark.parametrize("exchanges", ["NSE", "bse/nse"])
def test_p58_confirmed_nse_cannot_omit_benchmark(fixture, version, exchanges):
    root, policy = fixture
    doc = document(root, policy, version, exchanges)
    outcome = issue(doc)["outcome"]
    assert outcome["listing_open_exchange"] == "NSE" and outcome["reason"] == "missing_nse_open"
    assert read_codes(root, doc) == [200, 200, 304]
    outcome.update(listing_open_exchange=None, reason="unconfirmed_venue")
    assert read_codes(root, doc) == [503, 503, 503]
