import json
from datetime import datetime, timedelta

import pytest

from ipo_intel import cli, operations
from ipo_intel.observation_jobs import source_label, daily_source_quality
from ipo_intel.store import Store

AT = datetime.fromisoformat("2026-04-06T10:00:00+05:30")
KEY = "chittorgarh:50"


@pytest.mark.parametrize("kind", ["detail_receipt", "calendar_observation"])
def test_activity_requires_ingestion_and_preserves_receipt_time(kind, capsys):
    known = AT + timedelta(seconds=10)
    with Store().con as db:
        payload = json.dumps({"name": "Synthetic"}, sort_keys=True)
        db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, payload, operations.stamp(AT)))
        if kind == "detail_receipt":
            operations.save_subscription(db, {"issue_id": KEY}, {"sub_retail": 0}, AT,
                                         "Fixture", ingested=known)
            assert not daily_source_quality(db, at=known-timedelta(microseconds=1))["sources"]
        else:
            operations.save_calendar_observation(db, KEY, AT, "Fixture", payload, "accepted")
            cursor = db.execute("""INSERT INTO calendar_receipt_order
                (issue_id, observed_at, source, data) VALUES (?,?,?,?)""",
                (KEY, operations.stamp(AT), "Fixture", payload))
            db.execute("INSERT INTO calendar_receipt_ingestion VALUES (?,?)",
                       (cursor.lastrowid, operations.stamp(known)))
            assert not operations.tracked_issues(db, known-timedelta(microseconds=1))
    for cutoff, count in [(known-timedelta(microseconds=1), 0), (known, 1)]:
        assert cli.main(["observation-quality", "--date-basis", "activity", "--as-of",
                         cutoff.isoformat()]) == 0
        rows = json.loads(capsys.readouterr().out)["activity"]
        matching = [row for row in rows if row["job"] == kind]
        assert len(matching) == count
        if matching:
            assert matching[0]["activity_at"] == operations.stamp(AT)


def test_bounded_date_does_not_admit_next_day_ingestion_or_mapping(capsys):
    later = AT + timedelta(days=1)
    alias = "chittorgarh:51"
    with Store().con as db:
        for key in (KEY, alias):
            db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (key, '{"name":"Example"}', operations.stamp(AT)))
        operations.save_subscription(db, {"issue_id": alias}, {"sub_retail": 0}, AT, "Early")
        operations.save_subscription(db, {"issue_id": alias}, {"sub_qib": 3},
                                     AT + timedelta(minutes=1), "Late", ingested=later)
        db.execute("INSERT INTO identity_resolutions VALUES (?,?,?,?,?)",
                   (alias, KEY, operations.stamp(later), "Notice", "Same issuer"))
    options = ["--end", "2026-04-06", "--as-of", later.isoformat()]
    assert cli.main(["observation-quality", "--date-basis", "activity", *options]) == 0
    report = json.loads(capsys.readouterr().out)
    assert [(r["issue_id"], r["source"]) for r in report["activity"]] == [(alias, source_label("Early"))]
    assert [(r["issue_id"], r["source"]) for r in report["quality"]["sources"]] == [(alias, source_label("Early"))]
    assert cli.main(["observation-quality", "--start", "2026-04-07", *options]) == 1
