"""Fictional inputs for the local hosting rehearsal command."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import timedelta
import gzip
import json
import resource
import sqlite3
import sys
import time

from .hosting_budget import PROFILES, QuotaJournal, workload
from .hosting_files import create_root, safe, write_json
from .hosting_recovery import backup, restore, writer, verify, db_evidence, initial_store
from .publication import cutoff, digest, encode, load
from .publication_io import inspect, publish, response
from .publication_projection import build

DISCOVERY = "2026-04-06T07:05:00+05:30"
OPEN = "2026-04-10T10:00:00+05:30"
CALENDAR = "Fictional calendar"
ISSUER = "Fictional issuer"
EXCHANGE = "Fictional exchange"


def rules(keys):
    return dict(kind="synthetic", issues=keys, sources={
        CALENDAR: dict(label=CALENDAR, categories=["calendar", "schedule"]),
        ISSUER: dict(label=ISSUER, categories=["financial", "subscription"]),
        EXCHANGE: dict(label=EXCHANGE, categories=["outcome", "milestone", "gain"]),
    })


def initialize(path):
    from .store import Store
    # Store(path) creates config default directories too. The compatible
    # initializer here is scoped to this explicit SQLite connection.
    store = Store.__new__(Store)
    if path != safe(path.parent.parent, "operational", "ipo.db"):
        raise ValueError("invalid_initial_store")
    with initial_store(path.parent.parent) as db:
        store.con = db
        db.execute("PRAGMA journal_mode=WAL")
        store._initialize()


def calendar_row(db, key, values, observed, ingested=None):
    from . import operations as ops

    payload = json.dumps(values, sort_keys=True)
    timestamp = ops.stamp(observed)
    db.execute("INSERT OR IGNORE INTO ipos VALUES (?,?,?,1)", (key, payload, timestamp))
    ops.save_calendar_observation(db, key, observed, CALENDAR, payload, "accepted")
    receipt = db.execute("INSERT INTO calendar_receipt_order(issue_id,observed_at,source,data) VALUES (?,?,?,?)",
                         (key, timestamp, CALENDAR, payload))
    db.execute("INSERT INTO calendar_receipt_ingestion VALUES (?,?)", (receipt.lastrowid, ops.stamp(ingested or observed)))


def seed(root, number):
    from . import operations as ops
    from .collection_evidence import add_record

    initialize(safe(root, "operational", "ipo.db"))
    discovery = cutoff(DISCOVERY)
    keys = [f"fictional:{i + 1}" for i in range(number)]
    with writer(root, "operational", 1) as db:
        for key in keys:
            calendar_row(db, key, dict(name="Example IPO", opening_date="2026-04-06",
                                       closing_date="2026-04-09", listing_date="2026-04-10",
                                       exchanges="NSE,BSE", price_band_low=90, price_band_high=100,
                                       issue_size_cr=400), discovery)
            add_record(db, "schedule", dict(issue_id=key, source=CALENDAR, revision="fictional",
                       published_at=DISCOVERY, observed_at=DISCOVERY, listing_date="2026-04-10",
                       bid_open="2026-04-06T10:00:00+05:30",
                       session_closes=["2026-04-06T17:00:00+05:30", "2026-04-09T17:00:00+05:30"],
                       session_opens=["2026-04-06T10:00:00+05:30", "2026-04-09T10:00:00+05:30"]), discovery)
            ops.save_financials(db, key, dict(latest_total_income_cr=170, latest_annual_pat_cr=15,
                                             latest_net_worth_cr=75, financial_period="FY2026",
                                             financial_units="INR crore", financial_basis="consolidated"),
                                discovery, ISSUER)
            bid = cutoff("2026-04-06T10:00:00+05:30")
            ops.save_subscription(db, {"issue_id": key}, {"sub_qib": 12, "sub_retail": 5}, bid, ISSUER)
            ops.save_subscription(db, {"issue_id": key}, {"sub_qib": 0}, bid + timedelta(minutes=30), ISSUER)
            ops.save_subscription(db, {"issue_id": key}, {"sub_qib": -1}, bid + timedelta(hours=1), ISSUER)
            closing_time = cutoff("2026-04-09T17:00:00+05:30")
            add_record(db, "subscription_milestone", dict(issue_id=key, milestone="final", source=EXCHANGE,
                       revision="fixture", event_at=closing_time.isoformat(), published_at=closing_time.isoformat(),
                       observed_at=closing_time.isoformat(), values={"sub_retail": 7}), closing_time)
        ops.log(db, "calendar", discovery, CALENDAR)
    return keys


def quota(at, used=0, limit=100):
    start = at.replace(hour=0, minute=0, second=0, microsecond=0)
    return ({"operations": {"allowance": limit, "hard_free_stop": True, "recovery": 1}},
            {"operations": {"used": used, "period_start": start.isoformat(),
                            "measured_at": at.isoformat(), "reset_at": (start + timedelta(days=1)).isoformat()}},
            {"operations": 1})


def sizes(body):
    packed = len(gzip.compress(body, mtime=0))
    return dict(publication_bytes=len(body), gzip_bytes=packed, partition_recommended=packed > 1048576)


def traffic(file, profile):
    """Only the static adapter runs in the measured process."""
    from collections import Counter
    from statistics import median
    from threading import Barrier
    clients, waves = {"normal": (10, 1), "busy": (25, 1), "stress": (25, 10), "viral": (50, 20)}[profile]
    barrier = Barrier(clients, timeout=30)
    body = file.read_bytes()
    tag = '"' + digest(body) + '"'
    start = time.monotonic()

    def read(n):
        method, etag, expected = (("GET", None, 200), ("HEAD", None, 200), ("GET", tag, 304))[n % 3]
        barrier.wait()
        before = time.monotonic()
        code, headers, payload = response(file, method, "/current.json", etag)
        elapsed = time.monotonic() - before
        ok = code == expected and headers.get("ETag") == tag and payload == (body if n % 3 == 0 else b"")
        return code if ok else 0, len(payload), elapsed

    with ThreadPoolExecutor(clients) as pool:
        results = list(pool.map(read, range(clients * waves)))
    counts = Counter(code for code, _, _ in results)
    times = sorted(t for _, _, t in results)
    if counts[0]:
        raise ValueError("static_read_failed")
    return dict(clients=clients, static_reads=len(results), static_read_seconds=time.monotonic()-start,
                ok=counts[200], revalidated=counts[304], unavailable=counts[503], failures=counts[0],
                bytes_returned=sum(size for _, size, _ in results), median_ms=median(times)*1000,
                p95_ms=times[(95 * len(times)-1)//100]*1000)


def rehearse(directory, profile):
    from .tracking import record_outcome

    beginning = time.monotonic()
    root = create_root(directory)
    assumptions = workload(profile)
    keys = seed(root, PROFILES[profile][3])
    permission = rules(keys)
    write_json(safe(root, "private", "policy.json"), permission, safe(root, "private"))
    journal = QuotaJournal(safe(root, "private", "quota.db"))
    at = cutoff(OPEN)
    original_db = safe(root, "operational", "ipo.db")
    main_before = original_db.stat().st_size
    with closing(sqlite3.connect(original_db)) as keeper:
        keeper.execute("BEGIN")
        keeper.execute("SELECT count(*) FROM ipos").fetchone()
        wal = original_db.with_name("ipo.db-wal")
        wal_sizes = [wal.stat().st_size if wal.exists() else 0]
        with writer(root, "operational", 1) as db:
            base = dict(issue_id=keys[0], listing_date="2026-04-10", outcome_source=EXCHANGE, exchanges="NSE,BSE")
            record_outcome(db, dict(base, final_issue_price=98, bse_open=122), at - timedelta(minutes=30))
            record_outcome(db, dict(base, nse_open=120), at)
        wal_sizes.append(wal.stat().st_size if wal.exists() else 0)
        first = publish(root, at, at, permission, budget=(journal, *quota(at)))
        initial_gain = load(safe(root, "publication", "current.json"))["issues"][0]["outcome"]["listing_open_gain_rupees"]
        later = at + timedelta(hours=1)
        stale = inspect(build(original_db, at, at, permission), later)
        with writer(root, "operational", 1) as db:
            record_outcome(db, dict(base, nse_open=121), later)
        wal_sizes.append(wal.stat().st_size if wal.exists() else 0)
    corrected = publish(root, later, later, permission, budget=(journal, *quota(later)))
    replay = publish(root, later, later + timedelta(seconds=1), permission, budget=(journal, *quota(later)))
    backup_start = time.monotonic()
    saved = backup(root, later, kind="important", trigger=digest(encode(base)), budget=(journal, *quota(later)))
    backup_seconds = time.monotonic() - backup_start
    archive = safe(root, "backup", saved["generation"])
    manifest = verify(archive)
    archive_bytes = sum(f.stat().st_size for f in archive.iterdir())
    gap = (later - cutoff(manifest["cutoff_at"])).total_seconds()
    blocked = journal.reserve("viral", *quota(later, used=99), later)
    restore_start = time.monotonic()
    restore(root, saved["generation"], "copy")
    copy = safe(root, "restore", "copy", "ipo.db")
    reopen_start = time.monotonic()
    if db_evidence(copy) != manifest["evidence"] or build(copy, later, later, permission) != load(root / "publication/current.json"):
        raise ValueError("restore_mismatch")
    reopen_seconds = time.monotonic() - reopen_start
    restore_seconds = time.monotonic() - restore_start
    with closing(sqlite3.connect(copy)) as db:
        record_outcome(db, dict(base, nse_open=123), later + timedelta(hours=1))
    restored = build(copy, later + timedelta(hours=1), later + timedelta(hours=1), permission)
    body = safe(root, "publication", "current.json").read_bytes()
    current = load(root / "publication/current.json")
    with closing(sqlite3.connect(original_db)) as watch:
        before = watch.execute("PRAGMA data_version").fetchone()
        reads = traffic(root / "publication/current.json", profile)
        if before != watch.execute("PRAGMA data_version").fetchone():
            raise ValueError("unexpected_business_write")
    peak_rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(schema_version=1, profile=profile, assumptions=assumptions, first=first, corrected=corrected,
                unchanged=replay["status"] == "unchanged", blocked=blocked["state"], retained_calendar=stale["calendar"],
                current_gain=current["issues"][0]["outcome"]["listing_open_gain_rupees"],
                copy_gain=restored["issues"][0]["outcome"]["listing_open_gain_rupees"],
                initial_gain=initial_gain, peak_sampled_wal_bytes=max(wal_sizes), logical_outcome_imports=3,
                successful_publications=sum(item["status"] == "published" for item in (first, corrected, replay)), avoided_publications=int(replay["status"] == "unchanged"), issues=len(keys), synthetic_seconds=(later - cutoff(DISCOVERY)).total_seconds(),
                elapsed_seconds=time.monotonic() - beginning, peak_rss_bytes=peak_rss if sys.platform == "darwin" else peak_rss * 1024,
                database_before_bytes=main_before, database_after_bytes=original_db.stat().st_size,
                **sizes(body), backup_bytes=manifest["files"]["ipo.db"]["bytes"], archive_bytes=archive_bytes,
                backup_seconds=backup_seconds, restore_seconds=restore_seconds,
                recovery_point=manifest["cutoff_at"], restore_gap_seconds=gap, reopen_seconds=reopen_seconds,
                **reads, reader_business_writes=0, offline_scheduler_checks_executed=0,
                mocked_requests=0, live_requests=0)
