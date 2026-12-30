"""Shared evidenced bidding-session rules for collection and research."""
from .observation_time import IST, instant

CHECKPOINTS = ("pre_open", "day_1_close", "day_2_close", "final_subscription")


def documented_times(record):
    """An evidence reference identifies the document or captured source revision."""
    if not all(isinstance(record.get(key), str) and record[key].strip() for key in ("source", "revision")):
        return None
    published, observed = (instant(record.get(key)) for key in ("published_at", "observed_at"))
    return (published, observed) if published and observed and published <= observed else None


def available_times(record, cutoff, *, allow_legacy=False):
    times = documented_times(record)
    if not times:
        return None
    ingested = instant(record.get("ingested_at"))
    if allow_legacy and "ingested_at" not in record:
        ingested = times[1]
    if ingested is None or not times[1] <= ingested <= cutoff:
        return None
    return (*times, ingested)


def bidding_sessions(record):
    bid_open = instant(record.get("bid_open"))
    raw_closes = record.get("session_closes")
    closes = [instant(value) for value in raw_closes] if isinstance(raw_closes, list) else []
    if (not bid_open or not closes or None in closes
            or not bid_open < closes[0] or closes != sorted(set(closes))
            or bid_open.astimezone(IST).date() != closes[0].astimezone(IST).date()
            or len({close.astimezone(IST).date() for close in closes}) != len(closes)):
        return None
    if "session_opens" in record:
        raw_opens = record["session_opens"]
        opens = [instant(value) for value in raw_opens] if isinstance(raw_opens, list) else []
        if len(opens) != len(closes) or opens[0] != bid_open or any(
            not start or start >= end or start.astimezone(IST).date() != end.astimezone(IST).date()
            for start, end in zip(opens, closes)
        ):
            return None
    return bid_open, closes


def milestone_roles(event, opening, closes):
    """Roles supported by the documented sessions at this exact instant."""
    roles = set()
    if event == opening:
        roles.add("opening")
    if event in closes:
        roles.add("daily_close")
        if event == closes[-1]:
            roles.add("final")
    return roles


def session_window(record, cutoff, actual_day):
    """Use an evidenced issue session list, including holidays and revisions."""
    times = available_times(record, cutoff, allow_legacy=True)
    sessions = bidding_sessions(record)
    if not sessions or not times or times[1] > cutoff or record.get("checkpoint") not in CHECKPOINTS:
        return False, None
    bid_open, closes = sessions
    if closes[-1].astimezone(IST).date().isoformat() >= actual_day:
        return False, None
    if cutoff.astimezone(IST).date().isoformat() >= actual_day:
        return False, None
    checkpoint = record["checkpoint"]
    if checkpoint == "pre_open":
        return cutoff < bid_open, None
    if checkpoint == "final_subscription":
        return cutoff >= closes[-1], closes[-1]
    index = {"day_1_close": 0, "day_2_close": 1}[checkpoint]
    if index >= len(closes) - 1:
        return False, None
    close = closes[index]
    return cutoff >= close and cutoff.astimezone(IST).date() == close.astimezone(IST).date(), close


def decision_digest(decision):
    import hashlib
    import json

    payload = {key: value for key, value in decision.items() if key != "decision_digest"}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def checkpoint_event(schedule, checkpoint):
    sessions = bidding_sessions(schedule)
    if not sessions:
        return None
    opening, closes = sessions
    if checkpoint == "pre_open":
        return opening
    if checkpoint == "final_subscription":
        return closes[-1]
    index = {"day_1_close": 0, "day_2_close": 1}.get(checkpoint)
    return closes[index] if index is not None and index < len(closes) - 1 else None
