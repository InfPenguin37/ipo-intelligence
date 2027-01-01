"""Independent regressions for the supervised CLI, managed transport and SQLite."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import timedelta
import json
import sqlite3
from threading import Event
from urllib.parse import urlsplit

import pytest
import requests

from ipo_intel import calendar, cli, collection_control, config, operations
from test_3c_bidding_day import HTML, Response
from test_3d_lifecycle import rehearsal
from test_6_trial_scope import KEY, OTHER, at, discovered, map_alias


ISSUER = "/ipo/offer/50/"
ROBOTS = "/robots.txt"


def read(sql, params=()):
    with closing(sqlite3.connect(config.DB_PATH)) as db:
        return db.execute(sql, params).fetchall()


def observe(capsys, when, monkeypatch, *flags, key=KEY):
    monkeypatch.setattr(calendar, "now", lambda: when)
    code = cli.main(["observe", "--issue", key, *flags])
    output = capsys.readouterr()
    assert not output.err
    return code, json.loads(output.out)


def due_jobs(capsys, when, monkeypatch):
    code, report = observe(capsys, when, monkeypatch, "--dry-run")
    assert code == 0, report
    return {row["job"] for row in report["plan"] if row["status"] == "due"}


def import_terms(discovered, tmp_path):
    run, _, _, _, _ = discovered
    when = at(6, 7, 10)
    sessions = [6, 7, 8, 9]

    def meta(key, revision):
        return dict(issue_id=key, source="Fixture", revision=revision,
                    observed_at=when.isoformat(), published_at=when.isoformat())

    path = tmp_path / "notice.json"
    path.write_text(json.dumps(dict(
        schema_version=1,
        schedules=[dict(meta(key, "schedule"), bid_open=at(6, 10).isoformat(),
                        listing_date="2026-04-10",
                        session_opens=[at(day, 10).isoformat() for day in sessions],
                        session_closes=[at(day, 17).isoformat() for day in sessions])
                   for key in (KEY, OTHER)],
        observations=[dict(meta(key, "terms"), feature=field, basis=basis, value=value)
                      for key in (KEY, OTHER)
                      for field, basis, value in (("price_band_high", "published_upper_band", 100),
                                                  ("issue_size_cr", "offer_terms", 400))],
    )))
    assert run(when, "import-observation-evidence", str(path))["inserted"] == 6


def probe(discovered, capsys, monkeypatch, fault, when=None):
    when = when or at(6, 10)
    paths = []
    get = requests.Session.get

    def intercepted(session, url, **kwargs):
        path = urlsplit(url).path
        paths.append(path)
        response = fault(path, paths)
        return response if response is not None else get(session, url, **kwargs)

    monkeypatch.setattr(requests.Session, "get", intercepted)
    code, report = observe(capsys, when, monkeypatch)
    claims = read("SELECT issue_id,job,state FROM collection_jobs WHERE issue_id<>''")
    receipts = read("SELECT issue_id,job FROM detail_receipts")
    decisions = read("SELECT issue_id,checkpoint FROM checkpoint_decision_revisions")
    return code, report, paths, claims, receipts, decisions


@pytest.mark.parametrize("persistent", [False, True])
def test_trial_f1_denial_stops_shared_page(discovered, capsys, monkeypatch, persistent):
    assert due_jobs(capsys, at(6, 10), monkeypatch) == {"financials", "subscriptions"}

    def deny(path, paths):
        if path == ISSUER and (persistent or paths.count(ISSUER) == 1):
            return Response(status=403)

    result = probe(discovered, capsys, monkeypatch, deny)
    code, report, paths, claims, receipts, decisions = result
    assert (code, paths, claims, receipts, decisions) == (
        1, [ROBOTS, ISSUER], [(KEY, "financials", "terminal")], [], []), result
    assert report["summary"]["failures"] == 1
    assert report["summary"]["reason"] == "http_403"
    assert report["summary"]["jobs"][0]["next_retry"] is None


def test_trial_f2_complete_calendar_removal_rejects_selection(discovered, capsys, monkeypatch, tmp_path):
    run, _, calls, _, feed = discovered
    import_terms(discovered, tmp_path)
    del feed[0]
    calendar_result = run(at(7, 7, 5), "refresh-calendar", "--skip-details")
    assert calendar_result["state"] == "live"
    assert [row["issue_id"] for row in calendar_result["items"]] == [OTHER]
    assert read("SELECT active FROM ipos WHERE id=?", (KEY,)) == [(0,)]
    calls.clear()
    outcomes = [observe(capsys, at(7, 10), monkeypatch, *flags)
                for flags in (("--dry-run",), ())]
    claims = read("SELECT issue_id FROM collection_jobs WHERE issue_id<>''")
    receipts = read("SELECT issue_id FROM detail_receipts")
    assert [code for code, _ in outcomes] == [1, 1], (outcomes, calls, claims, receipts)
    assert all(report["summary"]["reason"] == "trial_issue_inactive" and not report.get("plan")
               for _, report in outcomes)
    assert not (calls or claims or receipts)
    assert run(at(7, 10), "observation-lifecycle", "--issue", KEY)["issue"]["visible"] is False


def test_trial_f3_committed_alias_vetoes_skewed_reader(discovered, capsys, monkeypatch):
    when = at(6, 10)
    assert due_jobs(capsys, when, monkeypatch) == {"financials", "subscriptions"}

    def remap(path, paths):
        if path == ROBOTS:
            map_alias(when + timedelta(milliseconds=10))
            with closing(sqlite3.connect(config.DB_PATH)) as db:
                assert operations.follow_identity(db, KEY) == OTHER
                assert operations.follow_identity(db, KEY, when) == KEY

    result = probe(discovered, capsys, monkeypatch, remap, when)
    code, report, paths, claims, receipts, decisions = result
    assert (code, paths, claims, receipts, decisions) == (
        1, [ROBOTS], [(KEY, "financials", "terminal")], [], []), result
    assert report["summary"]["reason"] == "trial_identity_changed"


@pytest.mark.parametrize("when_changed", ["before_claim", ROBOTS, ISSUER])
@pytest.mark.parametrize("change", ["membership", "route", "alias"])
def test_trial_rechecks_current_authority(discovered, capsys, monkeypatch, when_changed, change):
    from ipo_intel import observation_jobs

    run, _, _, _, _ = discovered
    run(at(6, 8), "observe", "--issue", OTHER)
    when = at(6, 10)
    future = when + timedelta(milliseconds=10)
    before = read("SELECT * FROM detail_receipts WHERE issue_id=?", (OTHER,))
    reason = {"membership": "trial_issue_inactive", "route": "trial_route_changed",
              "alias": "trial_identity_changed"}[change]

    def amend():
        if change == "alias":
            map_alias(future)
        else:
            with closing(sqlite3.connect(config.DB_PATH)) as db, db:
                if change == "membership":
                    db.execute("UPDATE ipos SET active=0 WHERE id=?", (KEY,))
                    db.execute("INSERT INTO calendar_visibility_events(issue_id,changed_at,visible) VALUES (?,?,0)",
                               (KEY, operations.stamp(future)))
                else:
                    raw, = db.execute("SELECT data FROM ipos WHERE id=?", (KEY,)).fetchone()
                    row = json.loads(raw)
                    row["detail_url"] = "https://www.chittorgarh.com/ipo/renamed/50/"
                    operations.save_calendar_observation(db, KEY, future, "Fixture", json.dumps(row), "accepted")
                    db.execute("UPDATE ipos SET data=?,observed_at=? WHERE id=?",
                               (json.dumps(row), operations.stamp(future), KEY))

    if when_changed == "before_claim":
        refresh = observation_jobs.refresh_details

        def changed(*args, **kwargs):
            amend()
            return refresh(*args, **kwargs)

        monkeypatch.setattr(observation_jobs, "refresh_details", changed)

    def fault(path, _):
        if path == when_changed:
            amend()

    code, report, paths, claims, receipts, decisions = probe(discovered, capsys, monkeypatch, fault, when)
    expected = {"before_claim": [], ROBOTS: [ROBOTS], ISSUER: [ROBOTS, ISSUER]}[when_changed]
    assert (code, report["summary"]["reason"], paths) == (1, reason, expected)
    assert receipts == [(OTHER, "financials")]
    assert not decisions
    assert not any(state == "running" for _, _, state in claims)
    assert read("SELECT * FROM detail_receipts WHERE issue_id=?", (OTHER,)) == before
    old = run(when, "observation-lifecycle", "--issue", KEY)
    assert old["issue"]["visible"]


def test_trial_rejects_identity_cycle_before_collection(discovered, capsys, monkeypatch):
    _, _, calls, _, _ = discovered
    when = at(6, 8)
    map_alias(when)
    with closing(sqlite3.connect(config.DB_PATH)) as db, db:
        db.execute("INSERT INTO reviewed_source_aliases VALUES (?,?,?,?,?)",
                   (OTHER, KEY, operations.stamp(when), "Fixture", "Cycle"))
    calls.clear()
    for flags in ((), ("--dry-run",)):
        code, report = observe(capsys, when, monkeypatch, *flags)
        assert (code, report["summary"]["reason"]) == (1, "trial_identity_changed")
    assert not calls


def contend(capsys, monkeypatch, start, release, change=None):
    """Advance the CLI clock while a separate SQLite writer owns the lock."""
    clock = [start]
    ready, attempted = Event(), Event()
    transaction = collection_control.write_transaction

    def traced(db):
        db.set_trace_callback(lambda sql: attempted.set() if sql == "BEGIN IMMEDIATE" else None)
        return transaction(db)

    def writer():
        with closing(sqlite3.connect(config.DB_PATH)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            ready.set()
            assert attempted.wait(5), "collector never attempted its write transaction"
            clock[0] = release
            if change:
                change(db)

    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    monkeypatch.setattr(collection_control, "write_transaction", traced)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(writer)
        assert ready.wait(5)
        code = cli.main(["observe", "--issue", KEY])
        future.result(timeout=7)
    return code, json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("offset_ms", [-10, 0, 10])
def test_trial_f4_pre_open_freeze_waits_for_write_authority(discovered, capsys, monkeypatch, tmp_path, offset_ms):
    run, _, calls, _, _ = discovered
    run(at(6, 7, 6), "observe", "--issue", KEY)
    import_terms(discovered, tmp_path)
    start = at(6, 10) - timedelta(milliseconds=50)
    release = at(6, 10) + timedelta(milliseconds=offset_ms)
    assert due_jobs(capsys, start, monkeypatch) == {"pre_open"}
    assert not read("SELECT 1 FROM checkpoint_decision_revisions")
    calls.clear()
    code, report = contend(capsys, monkeypatch, start, release)
    decisions = read("SELECT payload FROM checkpoint_decision_revisions")
    assert code == 0 and not calls
    if offset_ms < 0:
        assert len(decisions) == 1
        payload = json.loads(decisions[0][0])
        assert (payload["issue_id"], payload["cutoff_at"]) == (KEY, operations.stamp(release))
        assert read("SELECT payload FROM collection_decisions") == decisions
    else:
        assert not decisions, (report, decisions, release.isoformat())
        assert not read("SELECT 1 FROM collection_decisions")
        assert not any(row["job"] == "pre_open" and row["status"] in {"due", "done"} for row in report["plan"])


@pytest.mark.parametrize(("checkpoint", "close_day", "end_day"), [
    ("day_1_close", 6, 7),
    ("final_subscription", 9, 10),
])
def test_trial_expired_close_freeze_waits_for_write_authority(
    discovered, capsys, monkeypatch, tmp_path, checkpoint, close_day, end_day
):
    run, _, calls, _, _ = discovered
    run(at(6, 7, 6), "observe", "--issue", KEY)
    import_terms(discovered, tmp_path)
    close, observed = at(close_day, 17), at(close_day, 17, 30)
    proof = tmp_path / "close.csv"
    proof.write_text("issue_id,checkpoint,source,revision,published_at,observed_at,session_close,sub_retail\n"
                     f"{KEY},{checkpoint},Fixture,close,{observed.isoformat()},{observed.isoformat()},"
                     f"{close.isoformat()},0\n")
    assert run(observed, "refresh-subscriptions", "--confirm", str(proof))["confirmed"] == 1
    release = at(end_day, 0)
    start = release - timedelta(milliseconds=50)
    assert due_jobs(capsys, start, monkeypatch) == {checkpoint}
    calls.clear()
    code, _ = contend(capsys, monkeypatch, start, release)
    assert code == 0 and not calls
    assert not read("SELECT 1 FROM checkpoint_decision_revisions")
    assert not read("SELECT 1 FROM collection_decisions")


def test_trial_does_not_insert_when_window_expires_during_evaluation(discovered, capsys, monkeypatch, tmp_path):
    from ipo_intel import observation_jobs

    run, _, calls, _, _ = discovered
    run(at(6, 7, 6), "observe", "--issue", KEY)
    import_terms(discovered, tmp_path)
    start = at(6, 10) - timedelta(milliseconds=1)
    assert due_jobs(capsys, start, monkeypatch) == {"pre_open"}
    inputs = observation_jobs.checkpoint_inputs
    clock = [start]

    def delayed(db, item, checkpoint, when):
        result = inputs(db, item, checkpoint, when)
        if db.in_transaction and checkpoint == "pre_open":
            assert result[2] == "ready"
            clock[0] = at(6, 10)
        return result

    monkeypatch.setattr(observation_jobs, "checkpoint_inputs", delayed)
    monkeypatch.setattr(calendar, "now", lambda: clock[0])
    calls.clear()
    assert cli.main(["observe", "--issue", KEY]) == 0
    assert not calls
    assert not read("SELECT 1 FROM checkpoint_decision_revisions")
    assert not read("SELECT 1 FROM collection_decisions")


def test_trial_f5_robots_redirect_cannot_fetch_issuer(discovered, capsys, monkeypatch):
    assert due_jobs(capsys, at(6, 10), monkeypatch) == {"financials", "subscriptions"}

    def redirect(path, paths):
        if path == ROBOTS:
            return Response(status=302, headers={"Location": ISSUER})

    result = probe(discovered, capsys, monkeypatch, redirect)
    code, report, paths, claims, receipts, decisions = result
    assert (code, paths, claims, receipts, decisions) == (
        1, [ROBOTS], [(KEY, "financials", "terminal")], [], []), result
    assert report["summary"]["reason"] == "trial_destination_out_of_scope"


@pytest.mark.parametrize(("start", "target", "expected", "reason"), [
    (ROBOTS, ISSUER, [ROBOTS], "trial_destination_out_of_scope"),
    (ROBOTS, "/ipo_subscription/example-50/50/", [ROBOTS], "trial_destination_out_of_scope"),
    (ROBOTS, "/ipo/offer/51/", [ROBOTS], "trial_destination_out_of_scope"),
    (ROBOTS, "/robots.txt?alt=1", [ROBOTS], "trial_destination_out_of_scope"),
    (ROBOTS, "https://www.chittorgarh.com:invalid/robots.txt", [ROBOTS], "unsupported_destination"),
    (ROBOTS, "https://chittorgarh.com/robots.txt", [ROBOTS], "cross_host_redirect"),
    (ROBOTS, ROBOTS, [ROBOTS] * 4, "redirect_limit"),
    (ISSUER, ROBOTS, [ROBOTS, ISSUER], "trial_destination_out_of_scope"),
])
def test_trial_redirect_preserves_request_purpose(discovered, capsys, monkeypatch, start, target, expected, reason):
    def redirect(path, _):
        if path == start:
            return Response(status=302, headers={"Location": target})

    code, report, paths, claims, receipts, decisions = probe(discovered, capsys, monkeypatch, redirect, at(6, 8))
    assert (code, paths, receipts, decisions) == (1, expected, [], [])
    assert report["summary"]["jobs"][0]["reason"] == reason
    assert claims == [(KEY, "financials", "terminal")]


@pytest.mark.parametrize(("rules", "expected", "code"), [
    (Response("User-agent: *\nDisallow: /ipo/"), [ROBOTS], 1),
    (Response("User-agent: *\nAllow: /"), [ROBOTS, ISSUER], 0),
    (Response(status=404), [ROBOTS, ISSUER], 0),
])
def test_trial_robots_controls(discovered, capsys, monkeypatch, rules, expected, code):
    actual, _, paths, _, receipts, _ = probe(
        discovered, capsys, monkeypatch, lambda path, _: rules if path == ROBOTS else None, at(6, 8)
    )
    assert (actual, paths) == (code, expected)
    assert receipts == ([] if code else [(KEY, "financials")])


@pytest.mark.parametrize(("failure", "reason", "expected"), [
    ("challenge", "access_challenge", [ROBOTS, ISSUER]),
    ("wrong_redirect", "trial_destination_out_of_scope", [ROBOTS, ISSUER]),
    ("401", "http_401", [ROBOTS, ISSUER]),
    ("429", "rate_limited", [ROBOTS, ISSUER]),
    ("disallow", "robots_denied", [ROBOTS]),
    ("robots_timeout", "network_error", [ROBOTS]),
    ("robots_encoding", "invalid_response_encoding", [ROBOTS]),
])
def test_trial_access_stop_preserves_cause(discovered, capsys, monkeypatch, failure, reason, expected):
    assert due_jobs(capsys, at(6, 10), monkeypatch) == {"financials", "subscriptions"}

    def fail(path, _):
        if path == ROBOTS:
            if failure == "disallow":
                return Response("User-agent: *\nDisallow: /ipo/")
            if failure == "robots_timeout":
                raise requests.Timeout("private provider text")
            if failure == "robots_encoding":
                response = Response("User-agent: *\nAllow: /")
                response.encoding = "unrecognized-codec"
                return response
        if path == ISSUER:
            if failure == "challenge":
                return Response("<title>Just a moment</title>")
            if failure == "wrong_redirect":
                return Response(status=302, headers={"Location": "/ipo/offer/51/"})
            if failure.isdecimal():
                return Response(status=int(failure), headers={"Retry-After": "900"})

    code, report, paths, claims, receipts, decisions = probe(discovered, capsys, monkeypatch, fail)
    assert (code, paths, receipts, decisions) == (1, expected, [], [])
    assert len(claims) == 1 and claims[0][0:2] == (KEY, "financials")
    summary = report["summary"]
    assert (summary["reason"], summary["failures"], summary["usable"]) == (reason, 1, 0)
    assert summary["jobs"][0]["result"] == ("retry" if failure in ("429", "robots_timeout") else "terminal")
    assert "private provider text" not in json.dumps(report)
    assert all(row["status"] != "due" for row in report["plan"] if row["job"] == "subscriptions")
    if failure == "429":
        assert summary["jobs"][0]["next_retry"] == operations.stamp(at(6, 10, 15))


def test_trial_permitted_subscription_survives_invalid_financial_table(discovered, capsys, monkeypatch):
    subscription_table = HTML.split("</table>", 1)[0] + "</table>"
    code, report, paths, _, receipts, _ = probe(
        discovered, capsys, monkeypatch,
        lambda path, _: Response(subscription_table) if path == ISSUER else None,
    )
    assert (code, paths, receipts) == (2, [ROBOTS, ISSUER], [(KEY, "subscriptions")])
    assert [job["reason"] for job in report["summary"]["jobs"]] == ["invalid_financial_structure", None]


def test_trial_link_denial_preserves_prior_subscription_and_recovers(discovered, capsys, monkeypatch):
    prior = at(6, 10)
    with monkeypatch.context() as branch:
        code, _, _, _, receipts, _ = probe(
            discovered, capsys, branch,
            lambda path, _: Response(HTML.split("</table>", 1)[0] + "</table>") if path == ISSUER else None,
            prior,
        )
    assert (code, receipts) == (2, [(KEY, "subscriptions")])
    # Advance to the next eligible financial day. Yesterday's subscription remains provable.
    now = at(7, 10)
    linked = "/ipo_subscription/example-50/50/"

    def deny_link(path, _):
        if path == linked:
            return Response(status=403)
        if path == ISSUER:
            return Response(HTML + f'<a href="{linked}">Subscription</a>')

    with monkeypatch.context() as branch:
        code, report, paths, _, receipts, _ = probe(discovered, capsys, branch, deny_link, now)
    assert (code, paths) == (2, [ROBOTS, ISSUER, linked])
    assert receipts.count((KEY, "subscriptions")) == 1
    assert report["summary"]["usable"] == report["summary"]["failures"] == 1
    run, _, calls, _, _ = discovered
    field = run(now, "observation-lifecycle", "--issue", KEY)["subscriptions"]["fields"]["sub_retail"]
    assert field["observed_at"] == operations.stamp(prior) and field["value"] == 0
    calls.clear()
    assert run(at(7, 10, 30), "observe", "--issue", KEY)["results"]["subscriptions"] == {KEY: "ok"}
    assert [path for _, _, path in calls] == [ROBOTS, ISSUER]
