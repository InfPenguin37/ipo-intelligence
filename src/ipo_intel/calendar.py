"""Mainboard schedule parsing and India-local lifecycle rules."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

import pandas as pd
from bs4 import BeautifulSoup

from .fetchers.base import FetchError
from .fetchers import tables as T

IST = ZoneInfo("Asia/Kolkata")


def now():
    return datetime.now(timezone.utc)


def status(issue, instant):
    day = instant.astimezone(IST).date().isoformat()
    state = issue.get("source_status", "")
    if state in ("withdrawn", "postponed", "suspended", "listed"):
        return state
    start, end = issue.get("opening_date"), issue.get("closing_date")
    if start and start > day:
        return "upcoming"
    if end and end < day:
        return "closed"
    if not start or not end:
        return "awaiting dates"
    if end == day:
        return "closing today"
    return "open"


def detail_url(href):
    url = urlsplit(urljoin("https://www.chittorgarh.com/", href))
    if (url.scheme == "https" and url.netloc == "www.chittorgarh.com"
            and re.fullmatch(r"/ipo/[\w-]+/\d+/?", url.path)):
        return "https://www.chittorgarh.com" + url.path
    return None


def complete_feed(payload):
    """Compare the envelope to raw rows before filtering or deduplicating."""
    if payload.get("error"):
        return False
    total = payload.get("totalRecords")
    if total is None:
        return True
    if isinstance(total, str):
        total = total.strip()
        if not total.isascii() or not total.isdecimal():
            return False
        return (total.lstrip("0") or "0") == str(len(payload["reportTableData"]))
    return type(total) is int and total == len(payload["reportTableData"])


def parse_feed(payload):
    rows = payload.get("reportTableData") if isinstance(payload, dict) else None
    if not isinstance(rows, list) or (not rows and not complete_feed(payload)):
        raise FetchError("Invalid mainboard schedule response")
    issues = []
    for row in rows:
        if not isinstance(row, dict):
            raise FetchError("Invalid schedule row")
        if "main" not in str(row.get("Issue Category", "Mainboard")).lower():
            continue
        company = BeautifulSoup(str(row.get("Company") or ""), "html.parser")
        link = company.find("a", href=True)
        name = row.get("~IPO") or (link or company).get_text(" ", strip=True)
        name = re.sub(r"\s+IPO$", "", str(name).strip(), flags=re.I)
        if not name or not any(k in row for k in ("Opening Date", "~Issue_Open_Date", "Closing Date", "~IssueCloseDate")):
            raise FetchError("Unrecognized mainboard schedule fields")
        url = detail_url(link["href"]) if link else None
        item = {"name": name, "detail_url": url}
        for field, key, alternate in (
            ("opening_date", "~Issue_Open_Date", "Opening Date"),
            ("closing_date", "~IssueCloseDate", "Closing Date"),
            ("listing_date", "~ListingDate", "Listing Date"),
        ):
            raw = row.get(key) or row.get(alternate)
            if raw is not None and (isinstance(raw, bool) or not isinstance(raw, (str, int, float))):
                raise FetchError(f"Invalid {field} structure")
            parsed = pd.to_datetime(raw, errors="coerce", utc=True)
            item[field] = parsed.tz_convert(IST).date().isoformat() if pd.notna(parsed) else None
            if raw and not item[field] and str(raw).lower() not in ("tba", "tbd", "-", "na"):
                raise FetchError(f"Invalid {field} for {name}")
        item["source_status"] = str(row.get("Status", "")).lower().strip()
        item["exchanges"] = str(row.get("Listing at") or "").upper()
        item["issue_size_cr"] = T.to_num(row.get("Issue Amount (Rs.cr.)"))
        ofs_pct = T.to_num(row.get("Offer for sale as % of Issue Amount"))
        if ofs_pct is not None:
            item["ofs_share"] = ofs_pct / 100
        prices = T.numbers(str(row.get("Issue Price (Rs.)") or ""))
        if prices:
            item["price_band_low"], item["price_band_high"] = min(prices), max(prices)
        item["source_id"] = url.rstrip("/").split("/")[-1] if url else None
        if item not in issues:
            issues.append(item)
    if rows and not issues:
        raise FetchError("No mainboard rows in the mainboard feed")
    return issues


def identity(item):
    if item.get("source_id"):
        return "chittorgarh:" + str(item["source_id"])
    return f"{T.norm(item['name'])}:{item.get('opening_date')}:{item.get('closing_date')}"


def active(items, instant):
    order = {"closing today": 0, "open": 1, "upcoming": 2, "awaiting dates": 3}
    visible = [dict(item, status=status(item, instant)) for item in items if status(item, instant) in order]
    return sorted(visible, key=lambda item: (order[item["status"]], item.get("opening_date") or "", item["name"]))
