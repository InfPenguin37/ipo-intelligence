"""Measure isolated rehearsal stores using the active database connection."""
from collections import Counter
from contextlib import closing
import sqlite3
from time import monotonic


def storage_metrics(db, path):
    wal = path.with_name(f"{path.name}-wal")
    return dict(pages=db.execute("PRAGMA page_count").fetchone()[0],
                page_size=db.execute("PRAGMA page_size").fetchone()[0], main_bytes=path.stat().st_size,
                wal_bytes=wal.stat().st_size if wal.exists() else 0,
                rows={table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] for table in
                      ("ipos", "refresh_log", "detail_receipts", "live_subscriptions", "checkpoint_decision_revisions",
                       "listing_outcomes")})


def backup_metrics(db, path):
    target = path.parent / ("rehearsal-copy-" + path.name)
    start = monotonic()
    with closing(sqlite3.connect(target)) as copy:
        db.backup(copy)
    with closing(sqlite3.connect(target)) as restored:
        assert restored.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert restored.execute("PRAGMA foreign_key_check").fetchall() == []
    return dict(backup_bytes=target.stat().st_size, backup_restore_seconds=round(monotonic()-start, 4))


def report_metrics(reports):
    jobs = [job for report in reports for job in report["summary"]["jobs"]]
    return dict(exits=dict(Counter(report["summary"]["exit_code"] for report in reports)),
                jobs=dict(Counter(f'{job["job"]}/{job["result"]}' for job in jobs)),
                retries=[dict(issue_id=job["issue_id"], job=job["job"], at=job["next_retry"])
                         for job in jobs if job["next_retry"]])
