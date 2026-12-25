from datetime import datetime, timezone

import pytest

from ipo_intel import calendar
from ipo_intel.fetchers import ChittorgarhFetcher, FetchError


def test_json_discovery_cross_year_and_open_first(monkeypatch):
    # Midnight in India is still the previous UTC day.
    instant = datetime(2026, 12, 23, 19, tzinfo=timezone.utc)
    monkeypatch.setattr(calendar, "now", lambda: instant)

    class Http:
        def get(self, url, as_json=False):
            assert as_json
            if "/2027/" in url:
                return {"reportTableData": [{"~IPO": "Next IPO", "Opening Date": "02-Jan-2027"}]}
            row = {"~IPO": "Today IPO", "~Issue_Open_Date": "2026-12-22",
                   "~IssueCloseDate": "2026-12-24", "Company": '<a href="/ipo/today/321/">Today</a>',
                   "Issue Category": "Mainboard", "Listing at": "BSE, NSE"}
            return {"reportTableData": [row, row, dict(row, **{"Issue Category": "SME", "~IPO": "SME"}),
                                        {"~IPO": "Old IPO", "Closing Date": "2026-12-20"}]}

    rows = ChittorgarhFetcher(Http()).fetch_active_ipo_schedule()
    assert [(r["name"], r["status"]) for r in rows] == [("Today", "closing today"), ("Next", "upcoming")]
    assert rows[0]["source_id"] == "321"
    assert calendar.detail_url("https://example.org/ipo/today/321/") is None


def test_invalid_response_is_distinct_from_empty():
    assert calendar.parse_feed({"reportTableData": []}) == []
    for invalid in ({}, {"reportTableData": [{}]}, {"reportTableData": "invalid"}):
        with pytest.raises(FetchError):
            calendar.parse_feed(invalid)


def test_stale_cache_survives_failure_and_valid_empty_replaces_it(monkeypatch):
    from datetime import timedelta
    from ipo_intel.operations import refresh_calendar
    from ipo_intel.store import Store

    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    instant = datetime(2026, 12, 24, 5, tzinfo=timezone.utc)
    db = Store().con

    class Source:
        def fetch_active_ipo_schedule(self):
            if self.rows is None:
                raise FetchError("outage")
            return self.rows

    source = Source()
    source.rows = [{"name": "A", "opening_date": "2026-12-28"}]
    assert refresh_calendar(db, fetcher=source, instant=instant)["state"] == "live"
    source.rows = None
    assert refresh_calendar(db, True, source, instant)["state"] == "cached"
    stale = refresh_calendar(db, True, source, instant + timedelta(hours=1))
    assert stale["state"] == "stale" and stale["items"][0]["name"] == "A"
    source.rows = []
    empty = refresh_calendar(db, True, source, instant + timedelta(hours=2))
    assert empty["items"] == [] and empty["state"] == "live"


def test_parser_preserves_conflicting_duplicate_rows():
    day_one = {"~IPO": "Example", "Opening Date": "22-Dec-2026",
               "Company": '<a href="/ipo/example/42/">Example</a>',
               "Listing Date": "30-Dec-2026"}
    day_two = dict(day_one, **{"Listing Date": "01-Jan-2027"})
    for candidates in ([day_one, day_two], [day_two, day_one]):
        rows = calendar.parse_feed({"reportTableData": candidates})
        assert {item["listing_date"] for item in rows} == {"2026-12-30", "2027-01-01"}


@pytest.mark.parametrize("reverse", [False, True])
def test_cross_year_conflicts_preserve_source_scope_and_clear_on_reuse(monkeypatch, reverse):
    from datetime import timedelta
    from ipo_intel import operations
    from ipo_intel.store import Store

    at = datetime(2026, 12, 23, 6, tzinfo=timezone.utc)
    monkeypatch.setattr(calendar, "now", lambda: at)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    db = Store().con

    class Http:
        empty = False

        def get(self, url, as_json=False):
            if self.empty:
                return {"reportTableData": []}
            revised = ("/2027/" in url) != reverse
            return {"reportTableData": [{"~IPO": "Year End", "Opening Date": "23-Dec-2026",
                "Closing Date": "28-Dec-2026", "Company": '<a href="/ipo/year-end/42/">Year End</a>',
                "Listing Date": "02-Jan-2027" if revised else "01-Jan-2027"}]}

    http = Http()
    fetcher = ChittorgarhFetcher(http)
    result = operations.refresh_calendar(db, fetcher=fetcher, instant=at)
    assert not result["items"]
    assert {r["evidence"]["listing_date"] for r in operations.calendar_review(db, at)} == {
        "2027-01-01", "2027-01-02"}
    assert db.execute("SELECT scope, status FROM calendar_sources ORDER BY scope").fetchall() == [
        ("2026", "complete"), ("2027", "complete")]
    http.empty = True
    at += timedelta(minutes=10)
    operations.refresh_calendar(db, force=True, fetcher=fetcher, instant=at)
    assert not fetcher.calendar_rows
    assert db.execute("SELECT COUNT(*) FROM calendar_sources WHERE data='[]'").fetchone()[0] == 2


def test_html_cold_start_is_visible_but_never_eligible(monkeypatch):
    from datetime import timedelta
    from ipo_intel import operations, pipeline
    from ipo_intel.observation_jobs import plan_jobs, quality_report
    from ipo_intel.store import Store

    at = datetime(2026, 11, 23, 6, tzinfo=timezone.utc)
    monkeypatch.setattr(calendar, "now", lambda: at)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    db = Store().con

    class Http:
        offline = True

        def get(self, url, as_json=False):
            if self.offline:
                raise FetchError("Unavailable")
            return {"reportTableData": [{"~IPO": "Candidate", "Opening Date": "23-Nov-2026",
                    "Closing Date": "26-Nov-2026", "Company": '<a href="/ipo/candidate/44/">Candidate</a>'}]}

    http = Http()
    fetcher = ChittorgarhFetcher(http)
    monkeypatch.setattr(fetcher, "fetch_active_ipo_names", lambda: ["Candidate"])
    result = operations.refresh_calendar(db, fetcher=fetcher, instant=at)
    assert not result["items"] and result["as_of"] is None
    assert [row["name"] for row in result["provisional"]] == ["Candidate"]
    jobs = plan_jobs(db, at)
    assert not any(row["issue_id"] for row in jobs)
    assert quality_report(db, jobs, at)["provisional"] == result["provisional"]
    monkeypatch.setattr(pipeline, "PoliteSession", lambda: pytest.fail("Unexpected fetch"))
    assert "provisional" in pipeline.collect("Candidate", scrape=True).warnings[0].lower()
    http.offline = False
    later = at + timedelta(minutes=10)
    full = operations.refresh_calendar(db, force=True, fetcher=fetcher, instant=later)
    assert not full["provisional"] and full["items"][0]["issue_id"] == "chittorgarh:44"
    assert operations.provisional_issues(db, at) == result["provisional"]
    assert not operations.identity_review(db, later)


def test_failed_adjacent_year_preserves_last_complete_visibility(monkeypatch):
    from datetime import timedelta
    from ipo_intel import operations
    from ipo_intel.store import Store

    at = datetime(2026, 12, 23, 6, tzinfo=timezone.utc)
    monkeypatch.setattr(calendar, "now", lambda: at)
    monkeypatch.setenv("IPO_ENABLE_SCRAPERS", "1")
    db = Store().con

    class Http:
        failed = False

        def get(self, url, as_json=False):
            if "/2027/" in url:
                if self.failed:
                    raise FetchError("Adjacent year unavailable")
                return {"reportTableData": []}
            return {"reportTableData": [{"~IPO": "Candidate" if self.failed else "Trusted",
                                        "Opening Date": "23-Dec-2026", "Closing Date": "28-Dec-2026"}]}

    http = Http()
    fetcher = ChittorgarhFetcher(http)
    original = operations.refresh_calendar(db, fetcher=fetcher, instant=at)
    at += timedelta(minutes=10)
    http.failed = True
    later = operations.refresh_calendar(db, force=True, fetcher=fetcher, instant=at)
    assert later["items"] == original["items"] and later["as_of"] == original["as_of"]
    assert later["state"] == "partial" and later["provisional"][0]["name"] == "Candidate"
    assert db.execute("SELECT COUNT(*) FROM ipos").fetchone() == (1,)
    assert db.execute("SELECT scope FROM calendar_sources WHERE status='failed'").fetchall() == [("2027",)]
