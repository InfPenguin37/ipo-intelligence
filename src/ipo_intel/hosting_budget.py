"""Offline workload estimates and prospective local quota reservations."""
from contextlib import closing, contextmanager
from .publication import PublicationError, stamp, cutoff, encode, digest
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
             wal_peak_bytes=1610952, build_seconds=60):
    for value in (snapshot_bytes, backup_bytes, runtime_seconds, retained_monthly_bytes,
                  installed_bytes, base_bytes, wal_peak_bytes, build_seconds):
        count(value)
    profile_inputs = PROFILES[profile] if isinstance(profile, str) else [profile[k] for k in PROFILE_FIELDS]
    readers, visits, pages, issues, bid_days, days, bots, retry, hours = map(count, profile_inputs)
    if not days or bid_days > days or not pages:
        raise ValueError("invalid_profile")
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
                build_minutes=publications * rounded(build_seconds, 60),
                peak_day_checks=132, peak_day_egress_bytes=rounded(uncached, days)
                + (1 + 2 * issues + 1) * backup_bytes + (1 + 2 * hours + issues) * snapshot_bytes,
                publications=publications, backups=backups, reader_requests=traffic, remote_db_rows_per_reader=0,
                egress_bytes=uncached + transfers, cached_egress_bytes=cached + transfers,
                storage_bytes={str(months): installed_bytes + base_bytes + months * retained_monthly_bytes
                               + wal_peak_bytes + 11 * (backup_bytes + months * retained_monthly_bytes) + 3 * snapshot_bytes
                               for months in (1, 3, 6, 12, 24)})


def count(value):
    if type(value) is not int or not 0 <= value < 2**63:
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

    @staticmethod
    def _suspend(db, resource, at):
        # Keep the last valid accounting window intact. A missing reading or
        # withdrawn free stop invalidates authority, not prior consumption.
        db.execute("""INSERT INTO suspensions VALUES (?,?) ON CONFLICT(resource)
                   DO UPDATE SET since=max(since,excluded.since)""", (resource, stamp(at)))
        db.execute("""UPDATE dispatch_grants SET basis=NULL WHERE resource=?
                   AND ticket IN (SELECT ticket FROM attempts WHERE status='prepared')""", (resource,))

    def reserve(self, operation, limits, usage, requested, at, *, optional=False):
        with closing(sqlite3.connect(self.path, isolation_level=None)) as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='budget'").fetchone():
                if db.execute("SELECT 1 FROM budget LIMIT 1").fetchone():
                    return denied("legacy_journal_unverified")
            db.execute("""CREATE TABLE IF NOT EXISTS windows (
                resource TEXT PRIMARY KEY, start TEXT, reset TEXT, measured TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS suspensions (
                resource TEXT PRIMARY KEY, since TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS attempts (
                ticket INTEGER PRIMARY KEY AUTOINCREMENT, operation TEXT, status TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS allocations (
                ticket INTEGER, resource TEXT, start TEXT, reset TEXT, amount INTEGER,
                PRIMARY KEY(ticket,resource))""")
            db.execute("""CREATE TABLE IF NOT EXISTS dispatch_grants (
                ticket INTEGER, resource TEXT, prepared_at TEXT, measured TEXT, max_age INTEGER, basis TEXT,
                PRIMARY KEY(ticket,resource))""")
            check = evaluate(limits, usage, requested, at)
            # Process every resource even on refusal. A mixed request can
            # contain both a new accounting period and an unusable meter.
            inconsistent = False
            active, periods, basis = {}, {}, {}
            for name, row in check["resources"].items():
                if row["projected"] is None:
                    self._suspend(db, name, at)
                    continue
                start, reset, measured = (stamp(instant(usage[name][k]))
                                          for k in ("period_start", "reset_at", "measured_at"))
                last = db.execute("SELECT start,reset,measured FROM windows WHERE resource=?", (name,)).fetchone()
                stop = db.execute("SELECT since FROM suspensions WHERE resource=?", (name,)).fetchone()
                if (stop and measured < stop[0]) or (last and measured < last[2]):
                    inconsistent = True
                    continue
                if last and (start, reset) != last[:2] and start < last[1]:
                    inconsistent = True
                    self._suspend(db, name, at)
                    continue
                if stop:
                    db.execute("DELETE FROM suspensions WHERE resource=?", (name,))
                periods[name] = start, reset, measured
                # A corrected reading can reuse its measurement timestamp.
                spec, meter = limits[name], usage[name]
                basis[name] = digest(encode([meter["used"], meter.get("shared", 0), spec["allowance"],
                    spec.get("increment", 1), spec.get("recovery", 0), spec.get("lag", 0),
                    spec.get("max_age_seconds", 300)]))
                db.execute('''UPDATE dispatch_grants SET basis=NULL WHERE resource=? AND basis!=?
                              AND ticket IN (SELECT ticket FROM attempts WHERE status='prepared')''',
                           (name, basis[name]))
                active[name] = db.execute("""SELECT coalesce(sum(amount),0) FROM allocations
                    JOIN attempts USING(ticket) WHERE resource=? AND start=? AND reset=?
                    AND status!='cancelled'""", (name, start, reset)).fetchone()[0]
            result = denied("inconsistent_meter") if inconsistent else evaluate(limits, usage, requested, at, active)
            db.executemany("INSERT OR REPLACE INTO windows VALUES (?,?,?,?)",
                           [(r, *period) for r, period in periods.items()])
            result["reserved"] = result["allows_optional" if optional else "allows_essential"]
            if result["reserved"]:
                ticket = db.execute("INSERT INTO attempts(operation,status) VALUES (?,'prepared')",
                                    (operation,)).lastrowid
                result["ticket"] = ticket
                for name, amount in requested.items():
                    increment = limits[name].get("increment", 1)
                    db.execute("INSERT INTO allocations VALUES (?,?,?,?,?)",
                               (ticket, name, *periods[name][:2], rounded(amount, increment) * increment))
                    db.execute("INSERT INTO dispatch_grants VALUES (?,?,?,?,?,?)",
                               (ticket, name, stamp(at), periods[name][2],
                                limits[name].get("max_age_seconds", 300), basis[name]))
            db.commit()
            return result

    @staticmethod
    def _check_dispatch(db, ticket, at):
        # A reset may have retired one resource while this process waited.
        # Check the whole ticket inside the same write transaction as dispatch.
        if at is None or at.utcoffset() is None or not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='dispatch_grants'").fetchone():
            raise PublicationError("invalid_dispatch_grant")
        rows = db.execute("""SELECT a.start,a.reset,w.start,w.reset,w.measured,
                                    g.prepared_at,g.measured,g.max_age,g.basis
                             FROM allocations a LEFT JOIN windows w USING(resource)
                             LEFT JOIN dispatch_grants g USING(ticket,resource)
                             WHERE a.ticket=?""", (ticket,)).fetchall()
        if not rows:
            raise PublicationError("invalid_dispatch_grant")
        for start, reset, live_start, live_reset, measured, prepared, granted, age, basis in rows:
            if (not basis or not granted or (start, reset, granted) != (live_start, live_reset, measured)
                    or not cutoff(prepared) <= at < cutoff(reset)
                    or not timedelta(0) <= at - cutoff(granted) <= timedelta(seconds=age)):
                raise PublicationError("expired_dispatch_grant")

    def transition(self, ticket, target, *, at=None):
        allowed = {"prepared": {"dispatching", "cancelled"}, "dispatching": {"consumed", "uncertain"}}
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM attempts WHERE ticket=?", (ticket,)).fetchone()
            if not row or type(ticket) is not int:
                raise PublicationError("unknown_ticket")
            if row[0] == target and target in {"consumed", "uncertain", "cancelled"}:
                return
            if target not in allowed.get(row[0], ()):
                raise PublicationError("invalid_settlement")
            if target == "dispatching":
                self._check_dispatch(db, ticket, at)
            db.execute("UPDATE attempts SET status=? WHERE ticket=?", (target, ticket))

    def settle(self, ticket, *, dispatched):
        if type(dispatched) is not bool:
            raise PublicationError("invalid_settlement")
        self.transition(ticket, "consumed" if dispatched else "cancelled")


def denied(reason):
    return dict(schema_version=1, state="UNKNOWN", reason=reason, reserved=False,
                resources={}, allows_essential=False, allows_optional=False)


@contextmanager
def dispatch(budget, operation, at, *, optional=False):
    if not budget:
        yield
        return
    journal, *args = budget
    result = journal.reserve(operation, *args, at, optional=optional)
    if not result["reserved"]:
        raise PublicationError("budget_denied")
    ticket = result["ticket"]
    try:
        journal.transition(ticket, "dispatching", at=at)
    except PublicationError:
        journal.settle(ticket, dispatched=False)
        raise
    try:
        yield
    except BaseException:
        journal.transition(ticket, "uncertain")
        raise
    else:
        journal.settle(ticket, dispatched=True)
