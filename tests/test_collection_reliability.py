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


def test_rate_limit_persists_across_jobs(tmp_path, monkeypatch):
    from ipo_intel.fetchers.http import ObservationFetchError, ObservationSession

    path = tmp_path / "shared.db"
    db = Store(path).con
    url = "https://www.chittorgarh.com/sample"
    monkeypatch.setattr(operations.config, "MIN_REQUEST_DELAY_S", 0)
    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        status_code = 429
        headers = {"Retry-After": "600"}

    def request(*args, **kwargs):
        calls.append(args[0])
        return Response()

    for number in range(2):
        with write_transaction(db):
            claim = Reservation(db, "financials", str(number), AT, AT)
        session = ObservationSession(db)
        session.start(claim, lambda: AT, None)
        monkeypatch.setattr(session.s, "get", request)
        with pytest.raises(ObservationFetchError, match="rate_limited" if not number else "source_cooldown"):
            session._response(url)
        db.close()
        db = Store(path).con

    assert calls == [url]
    assert db.execute("SELECT blocked_until FROM collection_source_limits").fetchone() == (
        operations.stamp(AT + timedelta(minutes=10)),
    )


@pytest.mark.parametrize(("states", "code"), [
    (["complete", "deferred"], 0), (["retry", "deferred"], 1),
    (["complete", "retry"], 2), (["partial"], 0),
])
def test_observe_cli_exit_codes(monkeypatch, capsys, states, code):
    import json
    from ipo_intel import cli
    from ipo_intel.observation_jobs import observation_summary

    events = [{"result": state, "reason": None} for state in states]
    monkeypatch.setattr(cli, "observe_once", lambda db: {"summary": observation_summary(events)})
    assert cli.main(["observe"]) == code
    assert json.loads(capsys.readouterr().out)["summary"]["exit_code"] == code


@pytest.mark.parametrize(("live", "automatic"), [("0", "0"), ("1", "0"), ("0", "1"), ("1", "1")])
def test_scheduled_requires_both_switches(monkeypatch, capsys, live, automatic):
    import json
    from ipo_intel import cli, config
    from ipo_intel.observation_jobs import observation_summary

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", live)
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", automatic)
    monkeypatch.setattr(cli, "observe_once", lambda db: {"summary": observation_summary([])})
    allowed = live == automatic == "1"
    assert cli.main(["observe", "--scheduled"]) == 0
    assert json.loads(capsys.readouterr().out)["summary"]["disabled"] == (not allowed)
    assert config.DB_PATH.exists() == allowed
    assert config.scrapers_enabled() == (live == "1")


def test_dry_run_with_missing_store(monkeypatch, capsys):
    import json
    from ipo_intel import cli, config

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setenv("IPO_ENABLE_AUTOMATION", "1")
    assert cli.main(["observe", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["plan"]
    assert not config.DATA.exists()
