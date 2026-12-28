"""Offline workload estimates and prospective local quota reservations."""
from contextlib import closing
from datetime import timedelta
from decimal import Decimal
import sqlite3

from .observation_time import instant

PROFILES = {
    "normal": (10, 3, 4, 3, 15, 30, 25, 10, 7),
    "busy": (25, 6, 6, 8, 22, 31, 100, 25, 7),
    "stress": (25, 12, 10, 15, 23, 31, 500, 50, 9),
    "viral": (25, 12, 10, 15, 23, 31, 10000, 50, 9),
}
PROFILE_FIELDS = ("readers", "visits", "pages", "issues", "bid_days", "days", "bots_pct", "retry_pct", "hours")


def rounded(n, d):
    return -(-n // d)


def workload(profile, snapshot_bytes=65536, backup_bytes=413696, runtime_seconds=60,
             retained_monthly_bytes=1048576, installed_bytes=210000000, base_bytes=380928,
             wal_peak_bytes=1610952):
    profile_inputs = PROFILES[profile] if isinstance(profile, str) else [profile[k] for k in PROFILE_FIELDS]
    readers, visits, pages, issues, bid_days, days, bots, retry, hours = map(count, profile_inputs)
    cold = readers * visits * days
    repeat = cold * max(0, pages - 1)
    checks = 132 * days
    calendar = 2 * days
    subscriptions = 2 * hours * issues * bid_days
    financials = issues * bid_days
    fallback = days
    data = calendar + subscriptions + financials + fallback
    retries = rounded(data * retry, 100)
    robots = data + retries  # upper bound, cache and host controls can reduce it
    publications = days + 2 * hours * bid_days + issues
    backups = days + issues * 2
    traffic = rounded((cold + repeat) * (100 + bots), 100)
    assets = cold * 500 * 1024 + repeat * 50 * 1024
    uncached = rounded(assets * (100 + bots), 100) + traffic * (snapshot_bytes + 1024)
    cached = rounded((cold * 500 * 1024 + repeat * 1024) * (100 + bots), 100) + traffic * 1024
    transfers = (backups + 1) * backup_bytes + publications * snapshot_bytes
    minutes = checks * rounded(runtime_seconds, 60)
    return dict(inputs=dict(zip(PROFILE_FIELDS, profile_inputs)), checks=checks, continuous_checks=288 * days,
                source_requests=dict(calendar=calendar, subscriptions=subscriptions, financials=financials,
                                     fallback=fallback, retries=retries, robots=robots, total=data + retries + robots),
                collector_minutes=minutes, standard_linux_usd=str(Decimal(minutes) * Decimal("0.006")),
                publications=publications, backups=backups, reader_requests=traffic, remote_db_rows_per_reader=0,
                egress_bytes=uncached + transfers, cached_egress_bytes=cached + transfers,
                storage_bytes={str(months): installed_bytes + base_bytes + months * retained_monthly_bytes
                               + wal_peak_bytes + 10 * backup_bytes + 2 * snapshot_bytes
                               for months in (1, 3, 6, 12, 24)})


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("invalid_quota")
    return value


def evaluate(limits, usage, requested, at, reserved=None):
    reserved = reserved or {}
    resources = {}
    for name, amount in sorted(requested.items()):
        row = {"projected": None, "remaining": None, "state": "UNKNOWN", "reason": "missing_or_stale_meter"}
        resources[name] = row
        spec, meter = limits.get(name), usage.get(name)
        if not isinstance(spec, dict) or not isinstance(meter, dict):
            continue
        try:
            measured, reset = instant(meter.get("measured_at")), instant(meter.get("reset_at"))
            start = instant(meter.get("period_start"))
            allowance = count(spec["allowance"])
            increment = count(spec.get("increment", 1))
            max_age = timedelta(seconds=count(spec.get("max_age_seconds", 300)))
            if not increment or not allowance:
                raise ValueError("invalid_quota")
            if spec.get("hard_free_stop") is not True:
                row.update(state="STOPPED", reason="charge_risk")
                continue
            if not (start and measured and reset and start <= measured <= at < reset and at - measured <= max_age):
                continue
            projected = (count(meter["used"]) + count(meter.get("shared", 0)) + count(reserved.get(name, 0))
                         + rounded(count(amount), increment) * increment + count(spec.get("lag", 0))
                         + count(spec.get("recovery", 0)))
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        state = ("STOPPED" if projected >= allowance else "DEGRADED" if projected * 100 >= allowance * 85
                 else "WARNING" if projected * 100 >= allowance * 70 else "NORMAL")
        row.update(state=state, reason=state.lower(), projected=projected, remaining=allowance - projected,
                   allowance=allowance, reset_at=meter["reset_at"])
    order = ("NORMAL", "WARNING", "DEGRADED", "UNKNOWN", "STOPPED")
    state = max((r["state"] for r in resources.values()), key=order.index, default="UNKNOWN")
    return dict(schema_version=1, state=state, resources=resources,
                allows_essential=state in order[:3], allows_optional=state in order[:2])


class QuotaJournal:
    """Keep interrupted use reserved until the applicable meter period ends."""

    def __init__(self, path):
        self.path = path

    def reserve(self, operation, limits, usage, requested, at, *, optional=False):
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS budget (
                operation TEXT, resource TEXT, period TEXT, amount INTEGER, status TEXT,
                PRIMARY KEY(operation,resource,period))""")
            db.execute("BEGIN IMMEDIATE")
            active = {}
            for resource in requested:
                meter = usage.get(resource)
                period = meter.get("period_start") if isinstance(meter, dict) else None
                active[resource] = db.execute(
                    "SELECT coalesce(sum(amount),0) FROM budget WHERE resource=? AND period=? AND status!='cancelled'",
                    (resource, period),
                ).fetchone()[0]
            result = evaluate(limits, usage, requested, at, active)
            permitted = result["allows_optional" if optional else "allows_essential"]
            keys = [(operation, r, usage[r]["period_start"]) for r in requested] if permitted else []
            if any(db.execute("SELECT 1 FROM budget WHERE operation=? AND resource=? AND period=?", key).fetchone()
                   for key in keys):
                permitted = False
                result["reason"] = "duplicate_operation"
            if permitted:
                for key in keys:
                    r = key[1]
                    inc = limits[r].get("increment", 1)
                    db.execute("INSERT INTO budget VALUES (?,?,?,?,'reserved')",
                               (*key, rounded(requested[r], inc) * inc))
            db.commit()
            result["reserved"] = permitted
            return result

    def settle(self, operation, *, dispatched):
        # A successful or possibly dispatched operation stays charged. An explicit
        # cancellation releases only work that the caller knows never started.
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE budget SET status=? WHERE operation=? AND status='reserved'",
                       ("consumed" if dispatched else "cancelled", operation))
