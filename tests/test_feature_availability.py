from contextlib import closing
import sqlite3

from ipo_intel.feature_availability import build_dataset, historical_candidates
from ipo_intel.operations import SCHEMA


def label():
    return dict(issue_id="test:1", listing_date="2026-04-10", outcome_revision=1,
                outcome_source="exchange report", outcome_verified_at="2026-04-10T07:00:00Z",
                final_issue_price=98, listing_open_gain_pct=22 / 98 * 100)


def decision(checkpoint, at):
    # There is no bidding session on Tuesday. The explicit schedule is authoritative.
    return dict(issue_id="test:1", checkpoint=checkpoint, cutoff_at=at,
                bid_open="2026-04-06T04:30:00Z",
                session_closes=["2026-04-06T11:30:00Z", "2026-04-08T11:30:00Z", "2026-04-09T11:30:00Z"],
                source="exchange schedule", revision="notice-1",
                published_at="2026-04-01T00:00:00Z", observed_at="2026-04-02T00:00:00Z")


def observation(feature, value, basis, **changes):
    return dict(dict(issue_id="test:1", feature=feature, value=value, basis=basis,
                     source="issuer", revision="v1", published_at="2026-04-02T01:00:00Z",
                     observed_at="2026-04-02T02:00:00Z"), **changes)


def test_selects_confirmed_snapshot_and_ignores_revisions_learned_later():
    terms = [observation("issue_size_cr", 5000, "offer_terms"),
             observation("price_band_high", 100, "published_upper_band")]
    corrected_band = observation("price_band_high", 103, "published_upper_band",
                                 revision="late", published_at="2026-04-08T06:00:00Z",
                                 observed_at="2026-04-08T13:00:00Z")
    day2 = observation("sub_qib", 0, "confirmed_subscription", checkpoint="day_2_close",
                       session_close="2026-04-08T11:30:00Z", published_at="2026-04-08T11:40:00Z",
                       observed_at="2026-04-08T11:50:00Z")
    final = dict(day2, checkpoint="final_subscription")
    rows, exclusions, _, reasons = historical_candidates([label()], {
        "decisions": [decision("day_2_close", "2026-04-08T12:00:00Z")],
        "observations": [*terms, corrected_band, final, day2],
    })
    assert len(rows) == 1
    row = rows[0]
    assert row["tier"] == "large"
    assert row["features"]["sub_qib"]["value"] == 0
    assert "sub_nii" not in row["features"]
    assert row["features"]["price_band_high"]["value"] == 100
    assert row["listing_open_gain_pct"] == 22 / 98 * 100
    assert len(exclusions) == 3
    assert reasons == {"feature_arrived_after_cutoff": 1, "subscription_checkpoint_mismatch": 1}


def test_rejects_naive_late_and_unsupported_values():
    pre_open = decision("pre_open", "2026-04-06T03:00:00Z")
    size = observation("issue_size_cr", 123, "offer_terms")
    band = observation("price_band_high", 98, "final_issue_price")
    rows, excluded, _, _ = historical_candidates([label()], {
        "decisions": [pre_open, decision("final_subscription", "2026-04-09T20:00:00Z"),
                      decision("day_1_close", "2026-04-06T12:00:00")],
        "observations": [size, band],
    })
    assert not rows
    assert {row["checkpoint"]: row["reason"] for row in excluded} == {
        "pre_open": "missing_required_features", "final_subscription": "missing_or_invalid_cutoff_evidence",
        "day_1_close": "missing_or_invalid_cutoff_evidence", "day_2_close": "missing_or_invalid_cutoff_evidence",
    }


def test_inventory_separates_unverified_history_and_manual_predictions():
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        db.execute("CREATE TABLE history (name, listing_date, price_band_high)")
        db.execute("INSERT INTO history VALUES ('Legacy', '2024-01-01', 100)")
        for origin in ("manual", "scheduled"):
            db.execute("INSERT INTO predictions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                origin, "test:1", origin, "2026-04-09T12:00:00Z", "final_subscription",
                "v1", origin, "small", '{"listing_date":"2026-04-10"}',
            ))
        report = build_dataset(db, {"schema_version": 1}, "digest")
    assert report["verified_label_count"] == 0
    assert report["retrospective_reported_values"][0]["reported_price_band_high"] == 1
    assert report["prospective_scheduled_counts"]["final_subscription"] == {"excluded_missing_decision_digest": 1}
    assert report["timestamp_verified_historical"]["rows"] == []


def test_legacy_inventory_excludes_later_records_at_explicit_cutoff():
    from datetime import datetime, timezone

    at = datetime(2026, 4, 9, 12, tzinfo=timezone.utc)
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        db.execute("DROP TABLE artifact_availability_evidence")
        db.execute("CREATE TABLE history (name, listing_date, price_band_high, outcome_verified_at)")
        db.execute("INSERT INTO history VALUES ('Old', '2024-01-01', 98, '2024-01-01T13:00:00Z')")
        def report():
            return build_dataset(db, {"schema_version": 1}, "fixture", as_of=at)

        before = report()
        assert before["retrospective_reported_values"][0]["rows"] == 1
        db.execute("INSERT INTO history VALUES ('Later', '2026-04-10', 100, '2026-04-10T13:00:00Z')")
        db.execute("INSERT INTO predictions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            "later", "test:1", "scheduled", "2026-04-09T08:00:01-04:00", "final_subscription",
            "v1", "fixture", "small", '{"listing_date":"2026-04-10"}'))
        assert report() == before
