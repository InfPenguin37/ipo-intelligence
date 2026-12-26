from datetime import datetime, timedelta, timezone

import pytest

from ipo_intel import operations
from ipo_intel.collection_control import ClaimLost, Reservation, write_transaction
from ipo_intel.store import Store

AT = datetime(2026, 12, 26, 6, tzinfo=timezone.utc)


def test_calendar_forced_overlap_uses_same_reservation(tmp_path):
    path = tmp_path / "shared.db"
    first, second = Store(path).con, Store(path).con
    calls = []

    class Feed:
        def fetch_active_ipo_schedule(self):
            calls.append("fetch")
            assert not first.in_transaction
            if len(calls) == 1:
                operations.refresh_calendar(second, force=True, fetcher=self, instant=AT)
            return []

    assert operations.refresh_calendar(first, True, Feed(), AT)["state"] == "live"
    assert calls == ["fetch"]
    assert second.execute("SELECT COUNT(*) FROM refresh_log").fetchone() == (1,)
    assert operations.refresh_calendar(second, True, Feed(), AT + timedelta(minutes=5))["state"] == "live"
    assert calls == ["fetch", "fetch"]


def test_expired_worker_cannot_finish_replacement(tmp_path):
    path = tmp_path / "shared.db"
    first, second = Store(path).con, Store(path).con
    with write_transaction(first):
        old = Reservation(first, "calendar", "", AT, AT)

    later = AT + timedelta(minutes=3)
    with write_transaction(second):
        replacement = Reservation(second, "calendar", "", AT, later)
        replacement.finish(later, "complete")
    with pytest.raises(ClaimLost), write_transaction(first):
        old.finish(later, "retry")
    assert first.execute("SELECT token,attempts,state FROM collection_jobs").fetchall() == [
        (replacement.token, 2, "complete")
    ]
