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
