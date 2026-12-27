"""Independent Phase 3D review regressions, using disposable stores."""
import json
from datetime import timedelta

import pytest

from ipo_intel import cli, operations, tracking
from ipo_intel.collection_evidence import add_record
from ipo_intel.lifecycle import lifecycle_report
from ipo_intel.observation_jobs import activity_report, coverage_report
from ipo_intel.store import Store
from test_3d_settlement import CHANGE, DAY, FIRST, KEY, receipt, seed


@pytest.mark.parametrize("original,new,first,second,exchange", [
    ("BSE", "NSE,BSE", "bse_open", "nse_open", "NSE"),
    ("NSE", "BSE", "nse_open", "bse_open", "BSE"),
])
def test_p24_calendar_supersedes_explicit_venue(monkeypatch, original, new, first, second, exchange):
    seed(original)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")

    class Source:
        def fetch_active_ipo_schedule(self):
            return [dict(name="Synthetic", source_id="50", exchanges=new, listing_date=DAY)]

    later = CHANGE + timedelta(minutes=1)
    with Store().con as db:
        tracking.record_outcome(db, receipt(exchanges=original, final_issue_price=100, **{first: 120}), FIRST)
        operations.refresh_calendar(db, force=True, fetcher=Source(), instant=CHANGE)
        assert operations.settlement_at(db, KEY, CHANGE) == (None, "outcome_pending")
        row = receipt(observed_at=later.isoformat(), **{second: 90})
        assert tracking.record_outcome(db, row, later)["listing_open_gain_rupees"] == -10
    with Store().con as db:
        assert operations.settlement_at(db, KEY, later)[1] == "verified"
        assert coverage_report(db, later)["outcome_counts"]["verified"] == 1
        result = lifecycle_report(db, KEY, later)["outcome"]
        assert (result["listing_open_exchange"], result["listing_open_gain_rupees"]) == (exchange, -10)
        assert lifecycle_report(db, KEY, FIRST)["outcome"]["listing_open_gain_rupees"] == 20
        assert tracking.record_outcome(db, row, later) == "Unchanged"
        assert db.execute("SELECT count(*) FROM listing_outcomes").fetchone() == (2,)


def test_p25_baseline_preservation_is_not_activity():
    seed()
    earlier = FIRST - timedelta(days=1)
    with Store().con as db:
        before = activity_report(db, earlier)
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120), FIRST)
        assert activity_report(db, earlier) == before
        assert operations.tracked_issue(db, KEY, earlier)["name"] == "Synthetic"


@pytest.mark.parametrize("source", ["Bearer PRIVATE_MARKER", "https://PRIVATE_MARKER.example/path"])
def test_p26_private_source_never_printed(capsys, source):
    seed()
    with Store().con as db:
        operations.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 0}, FIRST, source)
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120, outcome_source=source), FIRST)
    for args in (["observation-quality", "--date-basis", "activity"], ["observation-lifecycle", "--issue", KEY]):
        assert cli.main([*args, "--as-of", FIRST.isoformat()]) == 0
        output = capsys.readouterr()
        assert "private_marker" not in (output.out + output.err).lower()
        assert json.loads(output.out)


@pytest.mark.parametrize("supported", [False, True])
def test_p27_same_checkpoint_evidence(supported):
    seed()
    at = FIRST - timedelta(days=4, hours=2)
    schedule = dict(issue_id=KEY, source="Example", revision="1", observed_at=at.isoformat(),
                    published_at=at.isoformat(), bid_open=at.replace(hour=10).isoformat(),
                    session_closes=[at.replace(hour=17).isoformat()])
    if supported:
        schedule["listing_date"] = DAY
    with Store().con as db:
        add_record(db, "schedule", schedule, at)
        report = lifecycle_report(db, KEY, FIRST)
        expected = {r["job"]: r for r in coverage_report(db, FIRST)["opportunities"]}
        assert len(report["checkpoints"]) == len(expected) == 2
        for cp in report["checkpoints"]:
            for field in ("opportunity_id", "opportunity_revision_id", "basis", "reason"):
                assert cp[field] == expected[cp["checkpoint"]][field]
        if supported:
            assert "missing_terms" in report["limitations"]
        else:
            assert "unverified_legacy" in report["limitations"]


@pytest.mark.parametrize("fields", [None, [], {"nse_open": None}, {"bse_open": {}}])
def test_p28_bad_field_receipts_are_controlled(fields, capsys):
    seed()
    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120), FIRST)
        db.execute("UPDATE listing_outcomes SET evidence=?", (json.dumps({"field_receipts": fields}),))
    assert cli.main(["observation-lifecycle", "--issue", KEY, "--as-of", FIRST.isoformat()]) == 1
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "unreadable_evidence"


def test_p28_unrepresentable_cutoff(capsys):
    assert cli.main(["observation-lifecycle", "--issue", KEY, "--as-of", "0001-01-01T00:00:00+05:30"]) == 1
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "invalid_as_of"


def test_p24_manual_amendment_updates_issue_and_benchmark_together():
    seed()
    with Store().con as db:
        tracking.record_outcome(db, receipt(final_issue_price=100, bse_open=120), FIRST)
        tracking.record_outcome(db, receipt(exchanges="NSE,BSE"), CHANGE)
        report = lifecycle_report(db, KEY, CHANGE)
        assert report["issue"]["exchanges"] == "NSE,BSE"
        assert report["outcome"]["reason"] == "missing_nse_open"
        assert lifecycle_report(db, KEY, FIRST)["issue"]["exchanges"] == "BSE"
