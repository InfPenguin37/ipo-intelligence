"""Paths, thresholds and source URLs. Everything can be overridden with environment variables."""
from __future__ import annotations

import os
from contextvars import ContextVar
from pathlib import Path

ROOT = Path(os.environ.get("IPO_HOME") or Path(__file__).resolve().parents[2])
DATA = ROOT / "data"
DB_PATH = DATA / "ipo.db"
RAW_DIR = DATA / "raw"
MANUAL_DIR = DATA / "manual"
MODELS_DIR = DATA / "models"
SEED_PATH = ROOT / "seed" / "ipo_cases.json"
FORECAST_LEDGER_PATH = Path(
    os.environ.get("IPO_FORECAST_LEDGER_PATH", ROOT / "research" / "forecast_ledger.csv")
)

# Issues at or above this size (Rs crore) are treated as "large" by the ML layer.
LARGE_CUTOFF_CR = float(os.environ.get("IPO_LARGE_CUTOFF_CR", "5000"))
# Minimum number of small-tier IPOs with known outcomes before the gradient-boosted model is trained.
MIN_SMALL_TRAIN = 60

# Polling limits only. These do not establish the actual bidding cutoff.
MONITOR_FROM = os.environ.get("IPO_MONITOR_FROM", "09:00")
MONITOR_UNTIL = os.environ.get("IPO_MONITOR_UNTIL", "18:00")

USER_AGENT = "ipo-intelligence/0.1 (personal research tool)"
MIN_REQUEST_DELAY_S = float(os.environ.get("IPO_REQUEST_DELAY_S", "2.5"))

# Source URLs. Chittorgarh's performance tracker endpoint returns JSON by calendar year;
# override IPO_PERF_URL if its endpoint changes.
URLS = {
    "ipowatch": "https://ipowatch.in/ipo-calendar/",
    "ipo_list": os.environ.get(
        "IPO_LIST_URL",
        "https://www.chittorgarh.com/report/ipo-in-india-list-main-board-sme/82/mainboard/",
    ),
    "ipo_schedule": os.environ.get(
        "IPO_SCHEDULE_URL",
        "https://webnodejs.chittorgarh.com/cloud/report/data-read/82/1/10/"
        "{year}/{financial_year}/0/mainboard/0?search=",
    ),
    "perf_tracker": os.environ.get(
        "IPO_PERF_URL",
        "https://webnodejs.chittorgarh.com/cloud/report/data-read/236/1/10/"
        "{year}/{financial_year}/0/mainboard/0?search=",
    ),
}


SCHEDULED_COLLECTION = ContextVar("scheduled_collection", default=False)


def automation_enabled() -> bool:
    return os.environ.get("IPO_ENABLE_AUTOMATION", "0") == "1"


def scrapers_enabled() -> bool:
    return (os.environ.get("IPO_ENABLE_SCRAPERS", "1") == "1"
            and (not SCHEDULED_COLLECTION.get() or automation_enabled()))


def ensure_dirs() -> None:
    for d in (DATA, RAW_DIR, MANUAL_DIR, MODELS_DIR):
        d.mkdir(parents=True, exist_ok=True)
