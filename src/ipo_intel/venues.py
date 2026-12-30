"""Exchange parsing shared with the dependency-free public reader."""
import re


def tokens(exchanges):
    return set(re.findall(r"[A-Z]+", str(exchanges).upper()))


def benchmark(exchanges):
    venues = tokens(exchanges)
    if "NSE" in venues:
        return "NSE"
    if venues == {"BSE"}:
        return "BSE"
    return None


def public_venues(exchanges):
    return sorted(tokens(exchanges) & {"NSE", "BSE"})
