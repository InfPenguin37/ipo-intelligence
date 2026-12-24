"""One benchmark for exchange opens, history and forecast evaluation."""
import math
import re

import pandas as pd


def price(value):
    try:
        number = float(value)
    except (ValueError, TypeError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def benchmark(exchanges):
    venues = set(re.findall(r"[A-Z]+", str(exchanges).upper()))
    if "NSE" in venues:
        return "NSE"
    if venues == {"BSE"}:
        return "BSE"
    return None


def opening_gain(final_issue_price, listing_open_price):
    issue, opening = price(final_issue_price), price(listing_open_price)
    if issue is None or opening is None:
        raise ValueError("Both the final issue price and opening price must be finite and positive")
    gain = opening - issue
    return gain, gain / issue * 100


def verified_history(history):
    """Recompute training labels from attributable opening and final prices."""
    rows = history.copy()
    required = ["exchanges", "listing_open_exchange", "final_issue_price",
                "listing_open_price", "outcome_source", "outcome_verified_at"]
    evidence = rows.reindex(columns=required)
    venue = evidence.exchanges.map(benchmark)
    valid = (
        venue.notna() & venue.eq(evidence.listing_open_exchange.astype(str).str.upper())
        & evidence.final_issue_price.map(price).notna()
        & evidence.listing_open_price.map(price).notna()
        & evidence.outcome_source.fillna("").astype(str).str.strip().ne("")
        & pd.to_datetime(evidence.outcome_verified_at, utc=True, errors="coerce", format="mixed").notna()
    )
    rows = rows.loc[valid].copy()
    rows["listing_open_gain_pct"] = [
        opening_gain(a, b)[1] for a, b in zip(evidence.loc[valid, "final_issue_price"],
                                              evidence.loc[valid, "listing_open_price"])
    ]
    return rows
