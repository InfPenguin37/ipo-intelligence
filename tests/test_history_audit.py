import json
import sqlite3

from ipo_intel.history_audit import audit, history_frame, listing_day, main
from ipo_intel.history_reconciliation import reconcile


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
