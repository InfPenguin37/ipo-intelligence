import json
import sqlite3

from ipo_intel.history_audit import audit, history_frame, listing_day, main
from ipo_intel.history_reconciliation import reconcile
from ipo_intel.history_view import build_view
from ipo_intel.operations import SCHEMA


def test_read_only_audit_handles_empty_and_legacy(tmp_path, capsys):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as db:
        assert audit(db)["history_rows"] == 0
        db.execute("CREATE TABLE history (name, listing_date, issue_size_cr, price_band_high)")
        db.executemany("INSERT INTO history VALUES (?, ?, ?, ?)", [
            ("Example Ltd.", "2024-01-01T20:00:00Z", 100, 99),
            ("Example", "2024-01-02", 5000, -1),
            ("Unknown", "01/02/2024", None, None),
        ])
    before = path.read_bytes()
    main(["--database", str(path)])
    result = json.loads(capsys.readouterr().out)
    assert result["date_span"] == ["2024-01-02", "2024-01-02"]
    assert result["duplicate_issuer_date_groups"] == 1
    assert result["invalid_or_ambiguous_dates"] == 1
    assert result["invalid_prices"]["price_band_high"] == 1
    assert result["tier_counts"] == {"large": 1, "small": 1, "unknown": 1}
    assert result["verified_open_labels"] == 0
    assert path.read_bytes() == before
    assert listing_day("2024-01-01T20:00:00") is None


def test_reconciliation_recomputes_gain_and_rejects_ambiguous_matches():
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE history (name, listing_date, price_band_high, listing_open_price)")
        db.executemany("INSERT INTO history VALUES (?, ?, ?, ?)", [
            ("Example Limited", "2024-01-01", 100, 120),
            ("BSE Company", "2024-01-01", 100, 90),
            ("Duplicate Ltd", "2024-01-01", 100, 120),
            ("Duplicate", "2024-01-01", 100, 120),
        ])
        history = history_frame(db)
    base = dict(issue_id="one", company_name="Example", board_type="Main Board",
                listing_date="2024-01-01", issue_price_inr=98, venue="NSE + BSE",
                price_exchange="NSE", listing_open_inr=120)
    rows = reconcile(history, [
        base,
        dict(base, issue_id="two", company_name="BSE Company", issue_price_inr=100,
             venue="BSE only", price_exchange="BSE", listing_open_inr=90),
        dict(base, issue_id="three", company_name="Duplicate"),
        dict(base, issue_id="four", company_name="Other", price_exchange="BSE"),
        dict(base, issue_id="five", company_name="Unknown"),
        dict(base, board_type="SME Board"),
    ])
    assert [row["status"] for row in rows] == ["accepted", "accepted", "conflicting", "conflicting", "incomplete"]
    assert rows[0]["opening_gain_pct"] == 22 / 98 * 100
    assert rows[1]["opening_gain_pct"] == -10
    assert rows[2]["reason"] == "ambiguous_issuer_date"
    assert rows[3]["reason"] == "wrong_opening_exchange"
    assert all(row["status"] == "duplicate" for row in reconcile(history, [base, base]))


def test_history_view_uses_latest_operational_revision_and_quarantines_dispute():
    with sqlite3.connect(":memory:") as db:
        db.executescript(SCHEMA)
        db.execute("""CREATE TABLE history (name, listing_date, exchanges, listing_open_exchange,
                    final_issue_price, listing_open_price, outcome_source, outcome_verified_at,
                    price_band_high)""")
        db.execute("INSERT INTO history VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   ("Example Limited", "2024-01-02", "NSE,BSE", "NSE", 98, 120, "notice",
                    "2024-01-02T12:00:00Z", 101))
        db.execute("INSERT INTO ipos VALUES (?, ?, ?, ?)", ("source:1",
                   json.dumps({"name": "Example", "exchanges": "NSE,BSE"}), "2024-01-01", 0))
        for revision, opening in ((1, 110), (2, 120)):
            db.execute("""INSERT INTO listing_outcomes VALUES
                       (?, 'source:1', '2024-01-02T13:00:00Z', '2024-01-02', 'exchange',
                        '{}', 'NSE', 98, ?, NULL, NULL)""", (revision, opening))
        result = build_view(db)
        assert len(result["rows"]) == 1
        row = result["rows"][0]
        assert row["issue_id"] == "source:1"
        assert row["outcome_revision"] == 2
        assert row["listing_open_gain_pct"] == 22 / 98 * 100
        assert row["legacy_features"]["price_band_high"] == 101
        assert row["feature_availability_status"] == "unverified"
        assert len(row["matched_issue_ids"]) == 2
        assert db.execute("SELECT COUNT(*) FROM predictions").fetchone()[0] == 0
        db.execute("UPDATE history SET listing_open_price = 119")
        result = build_view(db)
        assert result["rows"] == []
        assert [row["reason"] for row in result["exclusions"]] == ["ambiguous_or_disputed_overlap"] * 2


def test_reviewed_identity_handles_renames_and_blocks_date_or_symbol_reuse():
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE history (name, listing_date)")
        db.execute("INSERT INTO history VALUES ('Former Issuer', '2024-01-01')")
        history = history_frame(db)
    candidate = dict(issue_id="abc", company_name="Renamed Issuer", board_type="Main Board",
                     listing_date="2024-01-01", issue_price_inr=98, venue="NSE + BSE",
                     price_exchange="NSE", listing_open_inr=120, nse_symbol="EXAMPLE")
    identity = dict(issue_id="abc", listing_date="2024-01-01", history_name="Former Issuer",
                    identity_kind="nse_symbol", identity_value="EXAMPLE", evidence="Exchange listing bulletin")
    reviewed = reconcile(history, [candidate], [identity])[0]
    assert reviewed["matched_history_name"] == "Former Issuer"
    assert reviewed["reason"] == "reviewed_identity_requires_outcome_evidence"
    assert reviewed["identity_evidence"] == "Exchange listing bulletin"
    stale = dict(identity, listing_date="2023-01-01")
    assert reconcile(history, [candidate], [stale])[0]["reason"] == "crosswalk_mismatch"
    reused = dict(candidate, nse_symbol="OTHER")
    assert reconcile(history, [reused], [identity])[0]["reason"] == "crosswalk_mismatch"
