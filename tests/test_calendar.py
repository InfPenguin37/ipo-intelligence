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
