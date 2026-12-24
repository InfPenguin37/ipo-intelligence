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
