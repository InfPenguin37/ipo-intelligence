from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from conftest import make_history
from ipo_intel import cli, config, pipeline
from ipo_intel.fetchers import ChittorgarhFetcher, IPOWatchFetcher, ScreenerFetcher
from ipo_intel.report import to_text
from ipo_intel.store import Store

APP = str(Path(__file__).resolve().parents[1] / "src" / "ipo_intel" / "app.py")


def test_parse_overrides():
    assert pipeline.parse_overrides(["sub_retail=2.4", "", "issue_size_cr = 1,250"]) == {"sub_retail": 2.4, "issue_size_cr": 1250.0}
    with pytest.raises(ValueError, match="unknown field"):
        pipeline.parse_overrides(["gmp_final=1"])
    with pytest.raises(ValueError, match="key=value"):
        pipeline.parse_overrides(["nonsense"])
    with pytest.raises(ValueError, match="bad value"):
        pipeline.parse_overrides(["sub_retail=abc"])


def test_store_migrates_legacy_listing_gains_as_ambiguous(tmp_path):
    import sqlite3

    path = tmp_path / "legacy-history.db"
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE history (name TEXT PRIMARY KEY, listing_gain_pct REAL)"
        )
        connection.execute(
            "INSERT INTO history (name, listing_gain_pct) VALUES (?, ?)",
            ("Legacy IPO", 12.5),
        )

    history = Store(path).load_history()

    assert history.loc[0, "listing_gain_pct"] == 12.5
    assert history.loc[0, "listing_gain_basis"] == "source_defined_ambiguous"
    assert pd.isna(history.loc[0, "listing_open_gain_pct"])


def test_legacy_database_and_manual_data_stay_intact(tmp_path):
    import json
    import sqlite3

    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE history (name TEXT PRIMARY KEY, gmp_final REAL)")
        connection.execute("INSERT INTO history VALUES ('Old IPO', 25)")
        connection.execute("CREATE TABLE gmp_history (ipo TEXT, gmp REAL)")
        connection.execute("INSERT INTO gmp_history VALUES ('Old IPO', 25)")
    store = Store(path)
    store.upsert_history(pd.DataFrame([{"name": "Old IPO", "sub_retail": 2.0}]))
    assert "gmp_final" not in store.load_history()
    assert store.con.execute("SELECT gmp_final FROM history").fetchone() == (25,)
    assert store.con.execute("SELECT gmp FROM gmp_history").fetchone() == (25,)

    config.MANUAL_DIR.mkdir(exist_ok=True)
    manual = config.MANUAL_DIR / "old-ipo.json"
    manual.write_text(json.dumps({"gmp_final": 25, "issue_size_cr": 500}))
    snapshot = pipeline.collect("Old IPO", overrides={"gmp_latest": 30}, store=store)
    assert snapshot.values() == {"issue_size_cr": 500}
    pipeline.save_manual("Old IPO", {"sub_retail": 2.0, "gmp_final": 40})
    assert json.loads(manual.read_text())["gmp_final"] == 25


def test_jio_run_from_seed_before_subscription():
    rep = pipeline.run("Jio Platforms")
    assert rep["missing_short_term"] == []
    assert rep["headline_gain"] is None
    assert "No compatible listing model" in rep["ml_status"]
    assert rep["long_term"]["score"] == 64.0
    assert any("seed data" in r["source"] for r in rep["provenance"])


def test_overrides_beat_seed():
    rep = pipeline.run("Jio Platforms", overrides={"issue_size_cr": 2500.0})
    srcs = {row["field"]: row["source"] for row in rep["provenance"]}
    assert srcs["issue_size_cr"] == "user override"


def test_saved_overrides_persist():
    pipeline.run("Jio Platforms", overrides={"sub_retail": 0.8}, save=True)
    rep = pipeline.run("Jio Platforms")
    srcs = {r["field"]: r["source"] for r in rep["provenance"]}
    assert srcs["sub_retail"] == "manual file"


def test_screener_url_adds_fundamentals_with_source(monkeypatch, tmp_path):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    url = "https://www.screener.in/company/id/1286259/consolidated/"
    monkeypatch.setattr(IPOWatchFetcher, "fetch", lambda self, name: {})
    monkeypatch.setattr(ChittorgarhFetcher, "fetch", lambda self, name: {})
    monkeypatch.setattr(ScreenerFetcher, "fetch", lambda self, name, company_url: {"roce_pct": 4.0})

    snapshot = pipeline.collect(
        "Zetwerk",
        scrape=True,
        screener_url=url,
        store=Store(tmp_path / "screener.db"),
    )

    assert snapshot.get("roce_pct") == 4.0
    assert next(row for row in snapshot.provenance() if row["field"] == "roce_pct")["source"] == "screener.in"


def test_debt_repayment_conflict_is_warned_and_excluded(monkeypatch, tmp_path):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(
        IPOWatchFetcher,
        "fetch",
        lambda self, name: {"ipowatch_debt_repayment_cr": 1800.0, "ipowatch_no_listed_peers": 1.0},
    )
    monkeypatch.setattr(
        ChittorgarhFetcher,
        "fetch",
        lambda self, name: {
            "chittorgarh_debt_repayment_cr": 2160.0,
            "chittorgarh_net_proceeds_cr": 2160.0,
            "ebitda_margin_pct": 2.62,
        },
    )

    snapshot = pipeline.collect(
        "Zetwerk",
        scrape=True,
        store=Store(tmp_path / "debt-conflict.db"),
    )

    assert snapshot.get("proceeds_to_debt_repay_pct") is None
    assert any("Chittorgarh reports ₹2,160 Cr" in warning for warning in snapshot.warnings)


def test_unknown_ipo_reports_what_is_missing():
    rep = pipeline.run("Totally Unknown Ltd")
    assert set(rep["missing_short_term"]) == {"issue_size_cr", "price_band_high"}
    assert rep["long_term"]["score"] is None
    assert rep["long_term"]["coverage_pct"] == 0


def test_report_discloses_provisional_long_term_coverage_and_missing_fields(tmp_path):
    snapshot = pipeline.collect(
        "Unknown Company",
        store=Store(tmp_path / "unknown-report.db"),
    )
    text = to_text(pipeline.analyse(snapshot, models=None))

    assert "Score N/A" in text
    assert "Fundamental coverage: 0%" in text
    assert "PAT CAGR across positive annual profits" in text


def test_scrape_flag_is_refused_when_not_enabled(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    rep = pipeline.run("Jio Platforms", scrape=True)
    assert any("IPO_ENABLE_SCRAPERS=0" in w for w in rep["warnings"])


def test_scrapers_are_enabled_by_default(monkeypatch):
    monkeypatch.delenv("IPO_ENABLE_SCRAPERS", raising=False)
    assert config.scrapers_enabled()


def test_cli_fetches_live_data_by_default(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli.pipeline, "run", lambda name, **kwargs: calls.append(kwargs) or {})
    monkeypatch.setattr(cli.report, "to_text", lambda rep: "analysis")

    assert cli.main(["run", "Example IPO"]) == 0
    assert calls[-1]["scrape"] is True
    assert cli.main(["run", "Example IPO", "--no-scrape"]) == 0
    assert calls[-1]["scrape"] is False
    url = "https://www.screener.in/company/id/1286259/consolidated/"
    assert cli.main(["run", "Example IPO", "--screener-url", url]) == 0
    assert calls[-1]["screener_url"] == url
    assert cli.main(["run", "Example IPO", "--no-scrape", "--screener-url", url]) == 2
    assert capsys.readouterr().out.count("analysis") == 3


def test_scraper_failures_become_warnings_not_crashes(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    from ipo_intel.fetchers import FetchError, IPOWatchFetcher, ChittorgarhFetcher

    def boom(self, name):
        raise FetchError("network down")

    monkeypatch.setattr(IPOWatchFetcher, "fetch", boom)
    monkeypatch.setattr(ChittorgarhFetcher, "fetch", boom)
    rep = pipeline.run("Jio Platforms", scrape=True)
    assert len([w for w in rep["warnings"] if "network down" in w]) == 2
    assert rep["long_term"]["score"] == 64.0  # seed data still works


def test_cli_run_backtest_and_errors(monkeypatch, capsys):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    assert cli.main(["run", "jio", "--no-scrape"]) == 0
    out = capsys.readouterr().out
    assert "SHORT TERM" in out and "LONG TERM" in out and "not investment advice" in out
    assert "No compatible listing model" in out
    assert cli.main(["run", "jio", "--set", "bogus=1"]) == 2
    assert cli.main(["collect-history"]) == 2  # explicitly disabled for this test


def test_cli_import_and_train(tmp_path, capsys):
    csv = tmp_path / "h.csv"
    make_history().drop(columns=["listing_gain_pct"]).to_csv(csv, index=False)
    assert cli.main(["import-csv", str(csv)]) == 0
    assert cli.main(["train"]) == 0
    assert "small_walk_forward" in capsys.readouterr().out
    rep = pipeline.run("Jio Platforms", overrides={"issue_size_cr": 2500, "sub_overall": 8})
    assert rep["ml"]["tier"] == "small"


def test_web_app_runs_end_to_end(monkeypatch, tmp_path):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    from ipo_intel import config
    from ipo_intel.forecast_ledger import load_forecasts

    ledger_path = tmp_path / "forecast_ledger.csv"
    monkeypatch.setattr(config, "FORECAST_LEDGER_PATH", ledger_path)

    from ipo_intel.ml import train_all

    train_all(make_history(n_small=60, n_large=25))
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert at.checkbox[0].value is False
    at.text_input[0].input("Jio Platforms")
    at.text_area[0].input("sub_retail=2.4")
    at.form_submit_button[0].click().run()
    assert not at.exception
    assert "Short term" in [s.value for s in at.subheader]
    metric_labels = {metric.label for metric in at.metric}
    assert "Estimated listing gain" in metric_labels
    assert "Model uncertainty range" in metric_labels
    assert any(
        "Short-term signal" in item.value and "verdict-badge" in item.value
        for item in at.markdown
    )
    assert any("Score" in m.label for m in at.metric)
    assert "#### Reported subscription" in [s.value for s in at.markdown]
    assert [field.label for field in at.text_input] == ["IPO name"]
    assert any(
        "Source" in str(dataframe.proto) and "Snapshot time (UTC)" in str(dataframe.proto)
        for dataframe in at.dataframe
    )
    assert "Prediction history" in [item.value for item in at.subheader]
    forecasts = load_forecasts(ledger_path)
    assert len(forecasts) == 1
    assert forecasts.iloc[0]["ipo_name"] == "Jio Platforms"
    assert forecasts.iloc[0]["predicted_open_gain_pct"] != ""
    at.text_input[0].input("Another IPO").run()
    assert any(m.label == "Estimated listing gain" for m in at.metric)
    assert len(load_forecasts(ledger_path)) == 1


def test_web_app_honors_deployment_secret_to_disable_live_fetch(monkeypatch):
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")

    at = AppTest.from_file(APP, default_timeout=60).run()

    assert not at.exception
    assert at.checkbox[0].value is False
    assert at.checkbox[0].disabled is True


def test_web_app_defaults_to_live_fetch_without_deployment_secret(monkeypatch):
    import streamlit as st

    from ipo_intel.fetchers import ChittorgarhFetcher

    monkeypatch.delenv("IPO_ENABLE_SCRAPERS", raising=False)
    monkeypatch.setattr(
        ChittorgarhFetcher,
        "fetch_active_ipo_schedule",
        lambda self: [
            {
                "name": "Jio Platforms",
                "opening_date": "2026-10-21",
                "closing_date": "2026-10-23",
                "listing_date": "2026-10-28",
            },
            {
                "name": "Paras Healthcare",
                "opening_date": "2026-10-21",
                "closing_date": "2026-10-23",
                "listing_date": None,
            },
        ],
    )
    from datetime import datetime, timezone
    from ipo_intel import calendar
    monkeypatch.setattr(calendar, "now", lambda: datetime(2026, 10, 20, tzinfo=timezone.utc))
    st.cache_data.clear()

    at = AppTest.from_file(APP, default_timeout=60).run()

    assert not at.exception
    assert at.checkbox[0].value is True
    assert at.checkbox[0].disabled is False
    assert at.selectbox[0].label == "IPO name"
    assert at.selectbox[0].options == [
        "Jio Platforms",
        "Paras Healthcare",
    ]
    at.selectbox[0].select("Jio Platforms").run()
    assert "IPO schedule" in [item.value for item in at.subheader]
    assert [item.value for item in at.metric][-3:] == [
        "21 Oct 2026",
        "23 Oct 2026",
        "28 Oct 2026",
    ]


def test_calendar_empty_and_unavailable_are_distinct(monkeypatch):
    from ipo_intel.fetchers import FetchError

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    monkeypatch.setattr(ChittorgarhFetcher, "fetch_active_ipo_schedule", lambda self: [])
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert any("No open or upcoming" in i.value for i in at.info)
    assert at.text_input[0].label == "IPO name"

    def fail(self):
        raise FetchError("offline")

    monkeypatch.setattr(config, "DB_PATH", config.DATA / "unreachable.db")
    monkeypatch.setattr(ChittorgarhFetcher, "fetch_active_ipo_schedule", fail)
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert any("calendar unavailable" in i.value for i in at.error)


def test_streamlit_selects_distinct_same_name_ipos(monkeypatch):
    from datetime import datetime, timezone
    from ipo_intel import calendar

    at = datetime(2026, 10, 20, tzinfo=timezone.utc)
    monkeypatch.setattr(calendar, "now", lambda: at)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    items = [
        dict(name="Example", source_id="42", opening_date="2026-10-21", listing_date="2026-10-28"),
        dict(name="Example", source_id="567", opening_date="2026-10-22", listing_date="2026-10-29"),
    ]
    monkeypatch.setattr(ChittorgarhFetcher, "fetch_active_ipo_schedule", lambda self: items)
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert app.selectbox[0].options == [
        "Example · 2026-10-21 · chittorgarh:42", "Example · 2026-10-22 · chittorgarh:567",
    ]
    app.selectbox[0].select_index(1).run()
    assert not app.exception
    assert [item.value for item in app.metric][-3:] == ["22 Oct 2026", "Not announced", "29 Oct 2026"]


def test_streamlit_keeps_disputed_listing_visible_until_resolution(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from ipo_intel import calendar, operations

    now = datetime(2026, 10, 20, tzinfo=timezone.utc)
    monkeypatch.setattr(calendar, "now", lambda: now)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    item = dict(name="Example", source_id="42", opening_date="2026-10-21",
                closing_date="2026-10-23", listing_date="2026-10-28")
    db = Store().con
    for rows in ([item], [dict(item, listing_date="2026-10-29")], []):
        monkeypatch.setattr(ChittorgarhFetcher, "fetch_active_ipo_schedule", lambda self: rows)
        operations.refresh_calendar(db, force=True, instant=now)
        now += timedelta(minutes=10)
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert app.selectbox[0].options == ["Example"]
    app.selectbox[0].select_index(0).run()
    assert not app.exception
    assert any("under review" in warning.value for warning in app.warning)
    assert app.metric[-1].value == "28 Oct 2026"

    review = operations.calendar_review(db, now)[0]
    with db:
        operations.resolve_calendar(db, "chittorgarh:42", review["revision"], "notice", "Confirmed", now)
    app.run()
    assert not app.exception
    assert not any("under review" in warning.value for warning in app.warning)
    assert app.metric[-1].value == "29 Oct 2026"


def test_streamlit_separates_provisional_names_from_selection(monkeypatch):
    from ipo_intel.fetchers import FetchError

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")

    def incomplete(self):
        self.calendar_source = "Chittorgarh HTML"
        self.calendar_warning = str(FetchError("JSON unavailable"))
        return [dict(name="Provisional example")]

    monkeypatch.setattr(ChittorgarhFetcher, "fetch_active_ipo_schedule", incomplete)
    app = AppTest.from_file(APP, default_timeout=30).run()
    assert not app.exception
    assert any("Awaiting confirmation" in message.value for message in app.info)
    assert app.dataframe[0].value["Provisional IPO"].tolist() == ["Provisional example"]
    assert not any(box.label == "IPO name" for box in app.selectbox)
    assert app.text_input[0].label == "IPO name"


def test_performance_cache_tracks_semantic_changes(monkeypatch):
    from ipo_intel import tracking

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "0")
    calls = []
    evaluate = tracking.evaluate

    def counted(db, *args, **kwargs):
        calls.append(1)
        return evaluate(db, *args, **kwargs)

    monkeypatch.setattr(tracking, "evaluate", counted)
    db = Store().con
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.run()
    assert not app.exception and len(calls) == 1
    with db:
        db.execute("INSERT INTO ipos VALUES ('a','{}','2026-01-01T00:00:00Z',1)")
    app.run()
    with db:
        db.execute("UPDATE ipos SET active=0 WHERE id='a'")
    app.run()
    assert not app.exception and len(calls) == 3
    with db:
        db.execute("INSERT INTO refresh_log(job,source) VALUES ('financials','fixture')")
    app.run()
    assert len(calls) == 3
    at = "2026-01-01T00:00:00Z"
    with db:
        db.execute("INSERT INTO collection_evidence(issue_id,kind,ingested_at,payload) VALUES ('a','schedule',?,'{}')", (at,))
    app.run()
    with db:
        db.execute("INSERT INTO identity_resolutions VALUES ('old','a',?,'notice','fixture')", (at,))
    app.run()
    with db:
        db.execute("INSERT INTO listing_outcomes(issue_id,verified_at,listing_date) VALUES ('a',?,'2026-01-01')", (at,))
    app.run()
    assert not app.exception and len(calls) == 6
    db.close()
