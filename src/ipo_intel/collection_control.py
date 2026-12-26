"""SQLite coordination for collectors sharing one local store."""
from contextlib import contextmanager
from datetime import timedelta
from uuid import uuid4
from time import monotonic
from urllib.parse import urlsplit

SCHEMA = """
CREATE TABLE IF NOT EXISTS collection_source_limits (
    host TEXT PRIMARY KEY, next_at TEXT NOT NULL, blocked_until TEXT
);
CREATE TABLE IF NOT EXISTS collection_jobs (
    job TEXT NOT NULL, issue_id TEXT NOT NULL, window TEXT NOT NULL,
    token TEXT NOT NULL, expires_at TEXT NOT NULL,
    attempts INTEGER NOT NULL, state TEXT NOT NULL, retry_at TEXT,
    PRIMARY KEY (job, issue_id)
);
"""


def utc(at):
    from .operations import stamp
    return stamp(at)


def reservation_status(db, job, issue_id, window, at):
    row = db.execute(
        "SELECT window,state,expires_at,attempts,retry_at FROM collection_jobs WHERE job=? AND issue_id=?",
        (job, issue_id),
    ).fetchone()
    if not row:
        return None, None
    prior, state, expiry, attempts, retry = row
    now = utc(at)
    if state == "running" and expiry > now:
        return "busy", expiry
    if prior != utc(window):
        return None, None
    if retry and retry > now:
        return "cooldown", retry
    if state == "terminal" or (state != "complete" and attempts >= 3):
        return "exhausted", None
    return None, None


@contextmanager
def write_transaction(db):
    if db.in_transaction:
        raise ValueError("Finish pending database writes before live retrieval")
    with db:
        db.execute("BEGIN IMMEDIATE")
        yield


class ClaimLost(Exception):
    """The worker no longer owns the collection job."""


class Reservation:
    def __init__(self, db, job, issue_id, window, at, *, force=False, events=None, source=None):
        self.db = db
        self.key = job, issue_id
        self.window = utc(window)
        self.token = uuid4().hex
        self.attempt = 1
        self.reason = None
        if source:
            host = urlsplit(source).hostname
            blocked = db.execute("SELECT blocked_until FROM collection_source_limits WHERE host=?", (host,)).fetchone()
            if blocked and blocked[0] and blocked[0] > utc(at):
                self.reason = "source_cooldown"
        self.started = monotonic()
        self.transport = None
        row = db.execute(
            "SELECT window,expires_at,attempts,state,retry_at FROM collection_jobs "
            "WHERE job=? AND issue_id=?", self.key,
        ).fetchone()
        if row:
            previous_window, expires, attempts, state, retry = row
            if state == "running" and expires > utc(at):
                self.reason = "busy"
            elif previous_window == self.window:
                if retry and retry > utc(at):
                    self.reason = "cooldown"
                elif not force and (state == "terminal" or (state != "complete" and attempts >= 3)):
                    self.reason = "exhausted"
                self.attempt = attempts + 1
            elif previous_window > self.window:
                self.reason = "expired"
        self.event = dict(job=job, issue_id=issue_id or None, window_start=self.window,
                          job_id=f"{job}/{issue_id}/{self.window}", started_at=None if self.reason else utc(at),
                          finished_at=None, attempt=None if self.reason else self.attempt,
                          result="deferred" if self.reason else "running", reason=self.reason,
                          source=urlsplit(source).hostname if source else "Chittorgarh",
                          elapsed_ms=None, requests=0 if self.reason else None, next_retry=None,
                          window_end=None, fields_received=None, fields_missing=None,
                          fields_carried=None, rows_changed=None)
        if events is not None:
            events.append(self.event)
        if self.reason:
            return
        db.execute(
            """INSERT INTO collection_jobs VALUES (?,?,?,?,?,?,'running',NULL)
            ON CONFLICT(job,issue_id) DO UPDATE SET window=excluded.window,token=excluded.token,
            expires_at=excluded.expires_at,attempts=excluded.attempts,state='running',retry_at=NULL""",
            (*self.key, self.window, self.token, utc(at + timedelta(seconds=120)), self.attempt),
        )

    def verify(self, at):
        if not self.db.execute(
            "SELECT 1 FROM collection_jobs WHERE job=? AND issue_id=? AND token=? "
            "AND state='running' AND expires_at>?", (*self.key, self.token, utc(at)),
        ).fetchone():
            raise ClaimLost

    def finish(self, at, state, deadline=None, *, reason=None):
        self.verify(at)
        retry = None
        if state in ("retry", "partial") and self.attempt < 3:
            next_at = at + timedelta(minutes=5 * self.attempt)
            if deadline is None or next_at < deadline:
                retry = utc(next_at)
        self.db.execute(
            "UPDATE collection_jobs SET state=?,retry_at=? WHERE job=? AND issue_id=? AND token=?",
            (state, retry, *self.key, self.token),
        )
        self.event.update(result=state, reason=reason, finished_at=utc(at), next_retry=retry,
                          window_end=utc(deadline) if deadline else None,
                          elapsed_ms=round((monotonic() - self.started) * 1000),
                          requests=self.transport.requests if self.transport else None)
        return retry
