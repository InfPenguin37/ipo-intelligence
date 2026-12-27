"""Regression examples for the final Phase 3B collection decisions."""
import json
from datetime import datetime, timedelta, timezone

from ipo_intel import operations, tracking
from ipo_intel.collection_evidence import import_evidence
from ipo_intel.observation_jobs import daily_source_quality, observe_once, source_label
from ipo_intel.store import Store

AT = datetime(2026, 12, 24, 6, tzinfo=timezone.utc)
KEY = "chittorgarh:42"
IPO = dict(name="Company", source_id="42", opening_date="2026-12-22",
           closing_date="2026-12-24", listing_date="2026-12-30", exchanges="NSE",
           detail_url="https://www.chittorgarh.com/ipo/company/42/")


class Feed:
    calendar_source = "First source"
    calendar_warning = None

    def __init__(self, rows):
        self.rows = rows

    def fetch_active_ipo_schedule(self):
        return self.rows


def seed(db):
    db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (KEY, json.dumps(IPO), operations.stamp(AT)))
    db.commit()


def test_partial_source_amendments_apply_at_cutoff(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    db = Store().con
    seed(db)
    earlier = operations.tracked_issue(db, KEY, AT)
    later = AT + timedelta(minutes=10)
    feed = Feed([dict(source_id="42", name="New name", listing_date="2026-12-31")])
    feed.calendar_warning = "Other calendar page unavailable"
    result = operations.refresh_calendar(db, force=True, fetcher=feed, instant=later)
    item, = result["items"]
    assert item["name"] == "New name"
    assert item["listing_date"] == "2026-12-31"
    assert item["opening_date"] == IPO["opening_date"]
    assert operations.tracked_issue(db, KEY, AT) == earlier
    assert not operations.calendar_review(db, later)


def test_latest_subscription_state_with_receipts_and_no_intraday_history(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    db = Store().con
    seed(db)
    first = dict(sub_retail=5, sub_qib=12)
    operations.save_subscription(db, {"issue_id": KEY}, first, AT, "First")
    later = AT + timedelta(minutes=30)
    operations.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 0}, later, "Second")
    operations.save_subscription(db, {"issue_id": KEY}, {"sub_qib": -1}, later, "Second")
    assert operations.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 0}, later, "Second") == 0
    db.commit()
    copy = Store.read_snapshot(Store().path)
    latest = operations.live_subscription_fields(copy.con, KEY, later)
    assert latest["sub_qib"]["value"] == -1
    assert latest["sub_retail"] == dict(value=5, source="First", observed_at=operations.stamp(AT))
    assert db.execute("SELECT COUNT(*) FROM subscription_observation_revisions").fetchone() == (0,)
    assert db.execute("SELECT COUNT(*) FROM subscription_snapshots").fetchone() == (0,)
    assert db.execute("SELECT COUNT(*) FROM detail_receipts").fetchone() == (3,)
    report = observe_once(db, later + timedelta(days=2))
    assert report["quality"]["sources"] == []
    assert "subscriptions" not in report["coverage"]["opportunity_counts"]
    summary = daily_source_quality(db, at=later)["sources"]
    assert summary[-1]["carried_fields"]["sub_retail"] == dict(latest["sub_retail"], source=source_label("First"))


def test_confirmation_updates_and_offer_term_metadata_isolated():
    db = Store().con
    seed(db)
    meta = dict(issue_id=KEY, source="Notice", revision="one", observed_at=AT.isoformat(),
                published_at=AT.isoformat())
    schedule = dict(meta, bid_open="2026-12-24T04:30:00Z", session_closes=[AT.isoformat()],
                    listing_date=IPO["listing_date"])
    base = dict(meta, checkpoint="final_subscription", session_close=AT.isoformat())
    term = dict(base, feature="issue_size_cr", basis="offer_terms", value=300)
    import_evidence(db, dict(schema_version=1, schedules=[schedule], observations=[term]), AT)
    csv_row = dict(base, sub_retail=5, sub_qib=12)
    assert tracking.confirm_subscription(db, csv_row, AT)
    later = AT + timedelta(minutes=10)
    revised = dict(base, observed_at=later.isoformat(), source="Other notice", revision="two")
    report = import_evidence(db, dict(schema_version=1, observations=[
        dict(revised, feature="sub_qib", value=-2, basis="confirmed_subscription"),
        dict(revised, feature="sub_retail", value=5, basis="confirmed_subscription"),
    ]), later, report=True)
    assert report["inserted"] == 2
    assert operations.live_subscription_fields(db, KEY, later)["sub_qib"]["value"] == -2
    assert db.execute("SELECT COUNT(*) FROM collection_evidence WHERE kind='confirmation_review'").fetchone() == (0,)
    saved = db.execute("""SELECT payload FROM collection_evidence
                          WHERE json_extract(payload,'$.feature')='issue_size_cr'""").fetchone()[0]
    assert "checkpoint" not in json.loads(saved)


def test_repeated_partial_financial_receipt_refreshes_supplied_fields(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    db = Store().con
    seed(db)

    class FinancialFeed:
        def fetch_financials(self, *_):
            return {"latest_total_income_cr": 500}

    for at in (AT, AT + timedelta(days=1)):
        assert operations.refresh_details(db, fetcher=FinancialFeed(), instant=at)[KEY] == "ok"
    assert db.execute("SELECT COUNT(*) FROM financial_snapshots").fetchone() == (1,)
    day = (AT + timedelta(days=1)).date()
    row, = daily_source_quality(db, day, day, at=AT + timedelta(days=1))["sources"]
    assert row["result"] == "partial"
    assert row["fields_received"] == ["latest_total_income_cr"]
    assert "latest_annual_pat_cr" in row["fields_omitted"]


def test_documented_opening_kept_without_adding_forecast_checkpoint():
    from ipo_intel.collection_evidence import export_evidence

    db = Store().con
    seed(db)
    meta = dict(issue_id=KEY, source="Exchange", revision="first", observed_at=AT.isoformat(),
                published_at=AT.isoformat())
    open_event = AT.isoformat()
    close_event = (AT + timedelta(hours=4)).isoformat()
    schedule = dict(meta, bid_open=open_event, session_closes=[close_event], listing_date=IPO["listing_date"])
    opening = dict(meta, milestone="opening", event_at=open_event, values={"sub_qib": 0})
    bundle = dict(schema_version=1, schedules=[schedule], subscription_milestones=[opening])
    assert import_evidence(db, bundle, AT) == 2
    assert import_evidence(db, bundle, AT) == 0
    exported = export_evidence(db, AT)
    milestone, = exported["subscription_milestones"]
    assert milestone["values"] == {"sub_qib": 0}
    assert not exported["observations"]
    assert not exported["decisions"]


def test_financial_periods_keep_older_value_without_completing_new_year():
    from ipo_intel.observation_jobs import plan_jobs

    db = Store().con
    seed(db)
    first = dict(financial_period="FY2025", financial_units="INR crore", financial_basis="standalone",
                 latest_annual_pat_cr=50)
    second = dict(first, financial_period="FY2026", latest_total_income_cr=650, latest_net_worth_cr=260)
    del second["latest_annual_pat_cr"]
    later = AT + timedelta(days=1)
    for when, response in ((AT, first), (later, second)):
        db.execute("INSERT INTO financial_snapshots VALUES (?,?,?,?)",
                   (KEY, operations.stamp(when), IPO["detail_url"], json.dumps(response)))
    fields = operations.financial_fields(db, KEY, later)
    assert fields["latest_annual_pat_cr"]["period"] == "FY2025"
    assert fields["latest_total_income_cr"]["period"] == "FY2026"
    assert not operations.financial_statement_complete(db, KEY, later)
    assert next(row for row in plan_jobs(db, later) if row["job"] == "financials")["window_start"]


def test_zero_outcome_price_leaves_percentage_undefined():
    db = Store().con
    seed(db)
    at = AT + timedelta(days=6)
    row = dict(issue_id=KEY, listing_date=IPO["listing_date"],
               final_issue_price=0, nse_open=120, outcome_source="Exchange")
    result = tracking.record_outcome(db, row, at)
    assert result["listing_open_gain_rupees"] == 120
    assert result["listing_open_gain_pct"] is None
    correction = dict(row, nse_open=125)
    del correction["final_issue_price"]
    latest = tracking.record_outcome(db, correction, at + timedelta(minutes=1))
    assert latest["listing_open_gain_rupees"] == 125
    assert operations.settlement_at(db, KEY, at)[0][5] == 120


def test_actual_activity_parity_across_runner_cli_and_streamlit(monkeypatch, capsys):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    from ipo_intel import cli

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    db = Store().con
    seed(db)
    other = "chittorgarh:43"
    db.execute("INSERT INTO ipos VALUES (?,?,?,1)", (other, json.dumps(dict(
        IPO, name="Independent", source_id="43", detail_url="https://www.chittorgarh.com/ipo/independent/43/"
    )), operations.stamp(AT)))
    db.commit()
    first = Feed([IPO, dict(IPO, name="Independent", source_id="43",
                           detail_url="https://www.chittorgarh.com/ipo/independent/43/")])
    operations.refresh_calendar(db, fetcher=first, instant=AT)
    later = AT + timedelta(minutes=30)
    operations.save_subscription(db, {"issue_id": KEY}, {"sub_qib": 2}, AT, "First")
    operations.save_subscription(db, {"issue_id": KEY}, {"sub_retail": 0}, later, "Second")
    operations.save_subscription(db, {"issue_id": other}, {"sub_qib": 99}, later, "Second")
    db.commit()
    monkeypatch.setattr(operations.calendar, "now", lambda: later)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    runner = observe_once(db, later)["quality"]
    assert cli.main(["observe", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["quality"] == runner
    for basis in ("activity", "opportunity"):
        assert cli.main(["observation-quality", "--date-basis", basis, "--start", str(AT.date()),
                         "--end", str(AT.date())]) == 0
        assert json.loads(capsys.readouterr().out)["quality"]["sources"] == runner["sources"]
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    app = AppTest.from_file(Path(__file__).parents[1] / "src/ipo_intel/app.py").run()
    app.selectbox[0].select("Company").run()
    assert not app.exception
    table = next(node.value for node in app.dataframe if "Category" in node.value)
    assert set(table["Subscription"]) == {"0×", "2×"}
    assert table.loc[table["Subscription"] == "2×", "Status"].item() == "Carried forward"
    assert operations.live_subscription_fields(db, other, later)["sub_qib"]["value"] == 99


def test_legacy_reading_is_carried_after_upgrade_and_new_fetch():
    db = Store().con
    seed(db)
    raw = '{"sub_qib": 4}'
    db.execute("INSERT INTO subscription_snapshots VALUES (?,?,?,?,?,?)",
               (KEY, operations.stamp(AT), operations.stamp(AT), "Old source", raw, None))
    later = AT + timedelta(minutes=30)
    operations.save_subscription(db, {"issue_id": KEY}, {"sub_retail": 0}, later, "New source")
    db.commit()
    with Store().con as reopened:
        fields = operations.live_subscription_fields(reopened, KEY, later)
        assert fields["sub_qib"] == dict(value=4, source="Old source", observed_at=operations.stamp(AT))
        assert fields["sub_retail"]["value"] == 0
        assert reopened.execute("SELECT data FROM subscription_snapshots").fetchall() == [(raw,)]


def test_fixture_reinstatement_has_dated_forecast_transition():
    from ipo_intel.observation_jobs import reconcile_expectations

    db = Store().con
    seed(db)
    for minute, close_minutes, revision in ((0, 120, "original"), (10, 240, "extended"), (20, 120, "restored")):
        at = AT + timedelta(minutes=minute)
        close = AT + timedelta(minutes=close_minutes)
        notice = dict(issue_id=KEY, source="Exchange", revision=revision,
                      observed_at=at.isoformat(), published_at=at.isoformat(),
                      bid_open=(AT - timedelta(minutes=10)).isoformat(),
                      session_closes=[close.isoformat()], listing_date=IPO["listing_date"])
        import_evidence(db, dict(schema_version=1, schedules=[notice]), at)
        reconcile_expectations(db, at)
    rows = db.execute("""SELECT known_at,event_at,replacement_event_at,reason,source_evidence
                         FROM opportunity_transition_evidence WHERE job='final_subscription'""").fetchall()
    assert any(reason == "reinstated" and json.loads(raw)["schedules"][0]["revision"] == "restored"
               for _, _, _, reason, raw in rows)
    assert any(old != new for _, old, new, _, _ in rows if new)


def test_equivalent_csv_and_json_updates_do_not_create_conflicts():
    import sqlite3

    db = Store().con
    seed(db)
    base = dict(issue_id=KEY, source="Exchange", revision="base", observed_at=AT.isoformat(),
                published_at=AT.isoformat())
    import_evidence(db, dict(schema_version=1, schedules=[dict(
        base, bid_open=(AT - timedelta(hours=1)).isoformat(), session_closes=[AT.isoformat()],
        listing_date=IPO["listing_date"],
    )]), AT)
    confirmation = dict(base, checkpoint="final_subscription", session_close=AT.isoformat())
    tracking.confirm_subscription(db, dict(confirmation, sub_retail=5, sub_qib=10), AT)
    later = AT + timedelta(minutes=5)
    incoming = dict(confirmation, revision="latest", observed_at=later.isoformat(),
                    published_at=later.isoformat())
    csv = sqlite3.connect(":memory:")
    db.backup(csv)
    assert tracking.confirm_subscriptions(csv, [dict(incoming, sub_retail=5, sub_qib=12)], later)[0]["accepted"]
    report = import_evidence(db, dict(schema_version=1, observations=[
        dict(incoming, feature=field, value=value, basis="confirmed_subscription")
        for field, value in (("sub_retail", 5), ("sub_qib", 12))
    ]), later, report=True)
    assert report["inserted"] == 2
    assert operations.live_subscription_fields(csv, KEY, later) == operations.live_subscription_fields(db, KEY, later)
    for connection in (db, csv):
        assert not connection.execute("SELECT 1 FROM collection_evidence WHERE kind='confirmation_review'").fetchall()
    csv.close()


def test_outcome_fields_arrive_separately_and_late_csv_cannot_rewind(tmp_path):
    db = Store().con
    seed(db)
    day = AT + timedelta(days=6)
    base = dict(issue_id=KEY, listing_date=IPO["listing_date"], outcome_source="Exchange")
    assert tracking.record_outcome(db, dict(base, final_issue_price=98), day) == "Pending NSE opening price"
    db.close()
    db = Store().con
    later = day + timedelta(minutes=30)
    path = tmp_path / "prices.csv"
    path.write_text("issue_id,listing_date,outcome_source,nse_open,observed_at\n"
                    f"{KEY},{IPO['listing_date']},A,120,{later.isoformat()}\n"
                    f"{KEY},{IPO['listing_date']},B,110,{(day + timedelta(minutes=5)).isoformat()}\n")
    imported = later + timedelta(hours=1)
    tracking.import_outcomes(db, path, instant=imported)
    assert operations.settlement_at(db, KEY, later)[0] is None
    outcome = operations.settlement_at(db, KEY, imported)[0]
    assert outcome[4:6] == (98, 120)
    fields = json.loads(outcome[6])["field_receipts"]
    assert fields["nse_open"]["source"] == "A"
    assert fields["final_issue_price"]["observed_at"] == operations.stamp(day)
    assert db.execute("SELECT listing_open_gain_rupees FROM listing_outcomes").fetchall() == [(22,)]
    tracking.import_outcomes(db, path, instant=imported + timedelta(days=1))
    assert db.execute("SELECT COUNT(*) FROM listing_outcomes").fetchone() == (1,)


def test_outcome_repeated_amendments_retain_legacy_issue_price():
    db = Store().con
    seed(db)
    day = AT + timedelta(days=6)
    db.execute("""INSERT INTO listing_outcomes VALUES
        (1,?,?,?,'Exchange','{}','NSE',98,120,22,22.45)""",
        (KEY, operations.stamp(day), IPO["listing_date"]))
    for minute in (1, 2):
        result = tracking.record_outcome(db, dict(issue_id=KEY, listing_date=IPO["listing_date"],
            outcome_source="Updated", nse_open=120 + minute), day + timedelta(minutes=minute))
        assert result["listing_open_gain_rupees"] == 22 + minute


def test_financial_receipts_restore_repeated_source_values_and_periods():
    db = Store().con
    seed(db)
    first = dict(latest_total_income_cr=500, financial_period="FY2025",
                 financial_basis="standalone", financial_units="INR crore")
    second = dict(first, latest_total_income_cr=600, latest_annual_pat_cr=60)
    middle = AT + timedelta(minutes=1)
    latest = AT + timedelta(minutes=2)
    operations.save_financials(db, KEY, first, AT, "A")
    operations.save_financials(db, KEY, second, middle, "B")
    operations.save_financials(db, KEY, first, latest, "A")
    db.commit()
    db.close()
    db = Store().con
    assert db.execute("SELECT COUNT(*) FROM financial_snapshots").fetchone() == (2,)
    assert operations.financial_fields(db, KEY, middle)["latest_total_income_cr"]["value"] == 600
    fields = operations.financial_fields(db, KEY, latest)
    assert fields["latest_total_income_cr"] == dict(value=500, source="A", period="FY2025",
        observed_at=operations.stamp(latest), basis="standalone", units="INR crore")
    assert fields["latest_annual_pat_cr"]["observed_at"] == operations.stamp(middle)
    operations.save_financials(db, KEY, dict(first, financial_period="FY2026"), latest, "C")
    operations.save_financials(db, KEY, first, latest, "A")  # Exact retry
    final = operations.financial_fields(db, KEY, latest)["latest_total_income_cr"]
    assert (final["source"], final["period"]) == ("C", "FY2026")


def test_financial_same_time_receipts_preserve_each_field_and_latest_statement():
    db = Store().con
    seed(db)
    first = dict(latest_total_income_cr=500, latest_annual_pat_cr=30, latest_net_worth_cr=40,
                 financial_period="FY2025", financial_basis="standalone", financial_units="INR crore")
    operations.save_financials(db, KEY, first, AT, "A")
    operations.save_financials(db, KEY, {"latest_total_income_cr": 700, "financial_period": "FY2026"}, AT, "B")
    fields = operations.financial_fields(db, KEY, AT)
    assert fields["latest_total_income_cr"]["value"] == 700
    assert fields["latest_annual_pat_cr"]["period"] == "FY2025"
    assert not operations.financial_statement_complete(db, KEY, AT)


def test_financial_undated_repeat_does_not_inherit_a_period():
    db = Store().con
    seed(db)
    income = {"latest_total_income_cr": 500}
    for minute, response in enumerate([income, dict(income, financial_period="FY2025"), income]):
        operations.save_financials(db, KEY, response, AT + timedelta(minutes=minute), "A")
    current = operations.financial_fields(db, KEY, AT + timedelta(minutes=2))
    assert current["latest_total_income_cr"]["period"] is None


def test_json_subscription_quality_unites_same_receipt_only():
    import sqlite3

    db = Store().con
    seed(db)
    base = dict(issue_id=KEY, source="Exchange", revision="base", observed_at=AT.isoformat(),
                published_at=AT.isoformat())
    schedule = dict(base, bid_open=(AT - timedelta(hours=1)).isoformat(), session_closes=[AT.isoformat()],
                    listing_date=IPO["listing_date"])
    import_evidence(db, dict(schema_version=1, schedules=[schedule]), AT)
    csv = sqlite3.connect(":memory:")
    db.backup(csv)
    meta = dict(base, checkpoint="final_subscription", session_close=AT.isoformat())
    values = dict(sub_retail=0, sub_nii=2, sub_overall=3, sub_qib=4)
    tracking.confirm_subscription(csv, dict(meta, **values), AT)
    observations = [dict(meta, feature=k, value=v, basis="confirmed_subscription") for k, v in values.items()]
    import_evidence(db, dict(schema_version=1, observations=observations), AT)
    report = daily_source_quality(db, at=AT)
    assert report == daily_source_quality(csv, at=AT)
    row, = report["sources"]
    assert row["fields_received"] == sorted(values)
    assert row["result"] == "success" and not row["fields_omitted"]
    later = AT + timedelta(minutes=5)
    tracking.confirm_subscription(db, dict(meta, observed_at=later.isoformat(), sub_nii=8), later)
    row, = daily_source_quality(db, at=later)["sources"]
    assert row["fields_received"] == ["sub_nii"]
    assert row["result"] == "partial"
    assert set(row["carried_fields"]) == set(values) - {"sub_nii"}
    assert daily_source_quality(db, at=AT) == report
    csv.close()
