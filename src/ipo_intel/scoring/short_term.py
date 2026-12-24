"""Research verdict bands for estimated listing-open gains."""
from __future__ import annotations

import math


def short_verdict(gain: float | None) -> str:
    if gain is None or not math.isfinite(gain):
        return "INSUFFICIENT DATA"
    if gain >= 15:
        return "STRONG APPLY"
    if gain >= 6:
        return "APPLY"
    if gain >= 0:
        return "NEUTRAL (flat listing likely)"
    return "AVOID"
