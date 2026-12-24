"""Plan and run a single local collection cycle without a prediction model."""
from collections import Counter
from datetime import timedelta
import json

from . import calendar, config
from .checkpoints import CHECKPOINTS, bidding_sessions, instant
from .collection_evidence import checkpoint_inputs, freeze_decision, schedule_at
from .fetchers import ChittorgarhFetcher
from .ml.features import SUB_COLS
from .operations import issues, refresh_calendar, refresh_details, stamp


def latest_attempt(db, job, key=""):
    return db.execute("""SELECT attempted_at,success,message,source FROM refresh_log
        WHERE job=? AND issue_id=? ORDER BY attempted_at DESC,id DESC LIMIT 1""", (job, key)).fetchone()


def job_state(attempt, window, at):
    if not config.scrapers_enabled():
        return "disabled", "Live collection disabled"
    if attempt and instant(attempt[0]) >= window and attempt[1] and not attempt[2]:
        return "done", "Already refreshed in this window"
    if attempt and (not attempt[1] or attempt[2]) and at - instant(attempt[0]) < timedelta(minutes=5):
        return "skipped", "Waiting for retry cooldown"
    if attempt and instant(attempt[0]) < window and window - instant(attempt[0]) >= timedelta(minutes=30):
        return "overdue", "Latest required refresh window is missing"
    return "due", "Refresh window open"


def plan_jobs(db, at):
    local = at.astimezone(calendar.IST)
    day = local.date().isoformat()
    day_start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    calendar_window = day_start + timedelta(hours=7)
    if calendar_window > local:
        calendar_window -= timedelta(days=1)
    slot = local.replace(minute=local.minute // 30 * 30, second=0, microsecond=0)
    out = []

    def add(job, key, status, reason, window=None, eligible=False):
        out.append(dict(job=job, issue_id=key, status=status, reason=reason,
                        window=stamp(window) if window else None, eligible_checkpoint=eligible))

    state, reason = job_state(latest_attempt(db, "calendar"), calendar_window, at)
    add("calendar", "", state, reason, calendar_window)
    add("market", "", "skipped", "No approved timestamped market source configured")
    active = {item["issue_id"]: item for item in issues(db)}
    for key, raw in db.execute("SELECT id,data FROM ipos ORDER BY id"):
        item = dict(json.loads(raw), issue_id=key)
        status = calendar.status(item, at)
        listing = item.get("listing_date")
        settled = db.execute("SELECT 1 FROM listing_outcomes WHERE issue_id=?", (key,)).fetchone()
        if not settled and listing and day >= listing and status not in ("withdrawn", "postponed", "suspended"):
            add("outcome", key, "pending", "Awaiting verified exchange open and final issue price")
        if (key not in active or status in ("withdrawn", "postponed", "suspended", "listed", "awaiting dates")
                or (listing and day >= listing) or (not listing and status == "closed")):
            continue
        if item.get("detail_url"):
            state, reason = job_state(latest_attempt(db, "financials", key), day_start, at)
            add("financials", key, state, reason, day_start)
        schedule = schedule_at(db, key, at)
        if status in ("open", "closing today") and item.get("detail_url"):
            known = bidding_sessions(schedule) if schedule else None
            in_session = local.weekday() < 5
            if known:
                bid_open, closes = known
                in_session = bid_open <= at and any(
                    close.astimezone(calendar.IST).date() == local.date() and at <= close for close in closes
                )
            monitor_hours = config.MONITOR_FROM <= local.strftime("%H:%M") <= config.MONITOR_UNTIL
            if in_session and monitor_hours:
                state, reason = job_state(latest_attempt(db, "subscriptions", key), slot, at)
                if not known:
                    reason += ". Session unverified. Raw observations only"
                add("subscriptions", key, state, reason, slot)
            else:
                add("subscriptions", key, "skipped", "Outside evidenced session or monitoring hours", slot)
        for checkpoint in CHECKPOINTS:
            decision, _, state = checkpoint_inputs(db, item, checkpoint, at)
            if state != "Outside checkpoint window":
                existing = db.execute("SELECT 1 FROM collection_decisions WHERE issue_id=? AND checkpoint=?",
                                      (key, checkpoint)).fetchone()
                add(checkpoint, key, "done" if existing else "due" if state == "ready" else "pending",
                    "Decision already recorded" if existing else state, eligible=bool(decision))
    return out


def quality_report(db, jobs, at):
    date = at.astimezone(calendar.IST).date().isoformat()
    sources = {}
    decreases = []
    fields = Counter()
    count = 0
    for issue_id, raw in db.execute("SELECT id,data FROM ipos ORDER BY id"):
        detail = json.loads(raw).get("detail_url")
        if detail is None:
            continue
        for job in ("subscriptions", "financials"):
            attempt = latest_attempt(db, job, issue_id)
            if attempt:
                last_success = db.execute("""SELECT MAX(attempted_at) FROM refresh_log
                    WHERE issue_id=? AND job=? AND success=1""", (issue_id, job)).fetchone()[0]
                sources.setdefault(attempt[3], {}).setdefault(issue_id, {})[job] = dict(
                    last_attempt=attempt[0], last_success=last_success, success=bool(attempt[1]))
        snapshots = [(window, json.loads(data)) for window, data, observed in db.execute(
            """SELECT window,data,observed_at FROM subscription_snapshots
               WHERE issue_id=? AND confirmation IS NULL ORDER BY observed_at,window""", (issue_id,)
        ) if instant(observed).astimezone(calendar.IST).date().isoformat() == date]
        for window, values in snapshots:
            fields.update({field: int(field in values) for field in SUB_COLS})
        count += len(snapshots)
        for (_, before), (window, after) in zip(snapshots, snapshots[1:]):
            for field in before.keys() & after.keys():
                if after[field] < before[field]:
                    decreases.append(dict(issue_id=issue_id, window=window, field=field))
    expected = Counter(row["job"] for row in jobs if row["status"] in ("due", "overdue", "done"))
    eligible = Counter(row["job"] for row in jobs if row["eligible_checkpoint"])
    return dict(date_ist=date, expected_current_window=dict(expected), latest_attempt_by_source=sources,
                eligible_checkpoints=dict(eligible), subscription_snapshots_today=count,
                received_subscription_fields=dict(fields),
                missing_subscription_fields={field: count - fields[field] for field in SUB_COLS},
                stale_or_pending=[row for row in jobs if row["status"] in ("overdue", "pending")],
                decrease_review=decreases)


def observe_once(db, at=None, fetcher=None):
    injected_clock = at is not None
    at = at or calendar.now()
    scheduled = plan_jobs(db, at)
    results = {}
    if config.scrapers_enabled():
        fetcher = fetcher or ChittorgarhFetcher()
        if scheduled[0]["status"] in ("due", "overdue"):
            results["calendar"] = refresh_calendar(db, fetcher=fetcher, instant=at if injected_clock else None)
            at = at if injected_clock else calendar.now()
            scheduled = plan_jobs(db, at)
        for job in ("financials", "subscriptions"):
            keys = {row["issue_id"] for row in scheduled
                    if row["job"] == job and row["status"] in ("due", "overdue")}
            if keys:
                results[job] = refresh_details(db, job == "subscriptions", fetcher,
                                               at if injected_clock else None, issue_ids=keys)
        at = at if injected_clock else calendar.now()
        with db:
            for item in issues(db):
                for checkpoint in CHECKPOINTS:
                    decision, _, state = checkpoint_inputs(db, item, checkpoint, at)
                    if state == "ready":
                        freeze_decision(db, decision)
    final = plan_jobs(db, at)
    return dict(plan=final, results=results, quality=quality_report(db, final, at))
