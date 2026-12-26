"""SQLite coordination for collectors sharing one local store."""
from contextlib import contextmanager
from datetime import timedelta
import re
from uuid import uuid4
from time import monotonic
from urllib.parse import urlsplit

LEASE_DURATION = timedelta(seconds=120)

SCHEMA = """
CREATE TABLE IF NOT EXISTS collection_source_limits (
    host TEXT PRIMARY KEY, next_at TEXT NOT NULL, blocked_until TEXT
);
CREATE TABLE IF NOT EXISTS collection_contexts (
    job TEXT NOT NULL, issue_id TEXT NOT NULL, context TEXT NOT NULL,
    PRIMARY KEY(job, issue_id)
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


def provider_retry_at(db, source, at):
    if not source:
        return None
    row = db.execute("SELECT blocked_until FROM collection_source_limits WHERE host=?",
                     (urlsplit(source).hostname,)).fetchone()
    return row[0] if row and row[0] and row[0] > utc(at) else None


def reservation_status(db, job, issue_id, window, at, *, force=False, source=None, context=None,
                       historical=False):
    from .checkpoints import instant
    from .operations import canonical_issue

    now = utc(at)
    row = db.execute(
        "SELECT window,state,expires_at,attempts,retry_at FROM collection_jobs WHERE job=? AND issue_id=?",
        (job, issue_id),
    ).fetchone()
    if row and historical and instant(row[2]) - LEASE_DURATION > at:
        row = None
    if row and row[1] == "running" and row[2] > now:
        return "busy", row[2]
    if issue_id:
        # Ownership is compared using the latest installed mapping for live
        # work, even if a contender's business clock precedes that mapping.
        mapping_at = at if historical else None
        equivalent = canonical_issue(db, issue_id, mapping_at)
        for alias, expiry in db.execute(
            "SELECT issue_id,expires_at FROM collection_jobs WHERE job=? AND issue_id<>? "
            "AND state='running' AND expires_at>?", (job, issue_id, now)
        ):
            if historical and instant(expiry) - LEASE_DURATION > at:
                continue
            if canonical_issue(db, alias, mapping_at) == equivalent:
                return "busy", expiry

    blocked = provider_retry_at(db, source, at)
    if blocked:
        local = row[4] if row and row[0] == utc(window) and not context_changed(db, job, issue_id, context) else None
        return "source_cooldown", max(blocked, local or blocked)
    if not row:
        return None, None
    prior, state, _, attempts, retry = row
    if prior > utc(window):
        return "obsolete_window", None
    if prior != utc(window) or context_changed(db, job, issue_id, context):
        return None, None
    if retry and retry > now:
        return "cooldown", retry
    if not force and (state == "terminal" or (state != "complete" and attempts >= 3)):
        return "exhausted", None
    return None, None


def context_changed(db, job, issue_id, context):
    row = db.execute("SELECT context FROM collection_contexts WHERE job=? AND issue_id=?",
                     (job, issue_id)).fetchone()
    return row is not None and context is not None and row[0] != context


def diagnostic_code(message):
    """Translate arbitrary stored provider text to a safe operational code."""
    known = {
        "attempt_timed_out", "calendar_component_incomplete", "invalid_calendar_response",
        "invalid_detail_or_obsolete_receipt", "invalid_subscription_structure", "invalid_financial_structure", "invalid_json",
        "invalid_response_encoding", "invalid_calendar_html", "invalid_robots", "access_challenge",
        "live_collection_disabled", "network_error", "rate_limited", "request_budget_expired",
        "robots_denied", "source_cooldown", "unsupported_destination", "response_too_large",
        "redirect_limit", "cross_host_redirect",
    }
    if not message:
        return None
    if message in known or (len(message) == 8 and message.startswith("http_") and message[5:].isascii()
                            and message[5:].isdigit()):
        return message
    return "source_error"


def diagnostic_source(value):
    if not value:
        return None
    if "://" in value:
        from .calendar import detail_url
        try:
            parts = urlsplit(value)
            return detail_url(value) or parts.hostname or "source"
        except ValueError:
            return "source"
    return value if re.fullmatch(r"[\w .-]{1,80}", value) else "source"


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
    def __init__(self, db, job, issue_id, window, at, *, force=False, events=None, source=None, context=None):
        self.db = db
        self.key = job, issue_id
        self.window = utc(window)
        self.context = context
        self.source = source
        self.token = uuid4().hex
        self.attempt = 1
        self.reason, retry_at = reservation_status(
            db, job, issue_id, window, at, force=force, source=source, context=context)
        self.started = monotonic()
        self.expires = at + LEASE_DURATION
        self.transport = None
        row = db.execute(
            "SELECT window,attempts,state FROM collection_jobs WHERE job=? AND issue_id=?", self.key
        ).fetchone()
        if (row and row[0] == self.window and row[2] != "complete"
                and not context_changed(db, job, issue_id, context)):
            self.attempt = row[1] + 1
        self.event = dict(job=job, issue_id=issue_id or None, window_start=self.window,
                          job_id=f"{job}/{issue_id}/{self.window}", started_at=None if self.reason else utc(at),
                          finished_at=None, attempt=None if self.reason else self.attempt,
                          result="deferred" if self.reason else "running", reason=self.reason,
                          source=urlsplit(source).hostname if source else "Chittorgarh",
                          elapsed_ms=None, requests=0 if self.reason else None, next_retry=retry_at,
                          window_end=None, fields_received=None, fields_missing=None,
                          fields_carried=None, rows_changed=None)
        if events is not None:
            events.append(self.event)
        if self.reason:
            return
        acquired = db.execute(
            """INSERT INTO collection_jobs VALUES (?,?,?,?,?,?,'running',NULL)
            ON CONFLICT(job,issue_id) DO UPDATE SET window=excluded.window,token=excluded.token,
            expires_at=excluded.expires_at,attempts=excluded.attempts,state='running',retry_at=NULL
            WHERE collection_jobs.state <> 'running' OR collection_jobs.expires_at <= ?""",
            (*self.key, self.window, self.token, utc(self.expires), self.attempt, utc(at)),
        )

        if not acquired.rowcount:
            self.reason = "busy"
            self.event.update(result="deferred", reason="busy", started_at=None, attempt=None, requests=0)
            return

        if context is not None:
            db.execute("INSERT INTO collection_contexts VALUES (?,?,?) "
                       "ON CONFLICT(job,issue_id) DO UPDATE SET context=excluded.context",
                       (*self.key, context))

    def elapsed(self):
        return monotonic() - self.started

    def verify(self, at):
        if not self.db.execute(
            "SELECT 1 FROM collection_jobs WHERE job=? AND issue_id=? AND token=? "
            "AND state='running' AND expires_at>?", (*self.key, self.token, utc(at)),
        ).fetchone():
            raise ClaimLost

    def conclude_lost(self, at, source, deadline=None):
        """Finalize an expired attempt only if the original token still owns its row."""
        from .operations import log

        elapsed = round(self.elapsed() * 1000)
        common = dict(finished_at=utc(at), elapsed_ms=elapsed,
                      requests=self.transport.requests if self.transport else None,
                      window_end=utc(deadline) if deadline else None)
        if at < self.expires:
            self.event.update(result="deferred", reason="ownership_lost", **common)
            return
        state = "exhausted" if self.attempt >= 3 else "abandoned"
        with write_transaction(self.db):
            changed = self.db.execute(
                "UPDATE collection_jobs SET state=?,retry_at=NULL "
                "WHERE job=? AND issue_id=? AND token=? AND state='running'",
                (state, *self.key, self.token),
            ).rowcount
            self.event.update(result=state, reason="attempt_timed_out", **common)
            if changed:
                log(self.db, self.key[0], at, source, "attempt_timed_out", False, self.key[1], claim=self)

    def finish(self, at, state, deadline=None, *, reason=None):
        self.verify(at)
        retry = None
        if state in ("retry", "partial") and self.attempt < 3:
            next_at = at + timedelta(minutes=5 * self.attempt)
            if deadline is None or next_at < deadline:
                retry = utc(next_at)
        provider = provider_retry_at(self.db, self.source, at)
        if self.transport and getattr(self.transport, "blocked_until", None):
            provider = max(filter(None, (provider, self.transport.blocked_until)))
        effective = max(retry, provider) if retry and provider else retry
        if effective and deadline and effective >= utc(deadline):
            effective = None
        if state == "retry" and self.attempt >= 3:
            state = "exhausted"
        self.db.execute(
            "UPDATE collection_jobs SET state=?,retry_at=? WHERE job=? AND issue_id=? AND token=?",
            (state, retry, *self.key, self.token),
        )
        if state in {"retry", "terminal", "exhausted"}:
            self.event.update(fields_received=None, fields_missing=None, fields_carried=None, rows_changed=None)
        self.event.update(result=state, reason=reason, finished_at=utc(at), next_retry=effective,
                          local_retry_at=retry, provider_retry_at=provider,
                          window_end=utc(deadline) if deadline else None,
                          elapsed_ms=round(self.elapsed() * 1000),
                          requests=self.transport.requests if self.transport else None)
        return effective
