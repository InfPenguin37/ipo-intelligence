"""Lightweight time primitives shared with the static publication reader."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def instant(value):
    try:
        stamp = datetime.fromisoformat(value)
        return stamp.astimezone(timezone.utc) if stamp.utcoffset() is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def opening_eligible(observed, listing_day):
    """An exchange opening cannot be observed before its actual IST listing day."""
    return bool(observed and listing_day and observed.astimezone(IST).date().isoformat() >= listing_day)


def calendar_status(issue, instant):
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
