"""Plan and run a single local collection cycle without a prediction model."""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
import json
from urllib.parse import urlsplit

from . import calendar, config
from .checkpoints import CHECKPOINTS, available_times, bidding_sessions, checkpoint_event, decision_digest, instant
from .collection_evidence import applicable_decision, artifact_inventory, checkpoint_inputs, decode_payload, forecast_exclusion, freeze_decision, records, schedule_at, select_schedule
from .fetchers import ChittorgarhFetcher
from .ml.features import SUB_COLS
from .operations import (CORE_FINANCIALS, TRIAL_SCOPE_LOST, TrialScopeError, collection_decision, financial_fields,
                         canonical_calendar_history, canonical_issue, dated_attempts, financial_refresh_window,
                         issue_aliases, refresh_calendar, refresh_details, review_job, settlement_at, stamp,
                         subscription_readings, tracked_issue, tracked_issues, live_subscription_fields)


HALF_HOUR = timedelta(minutes=30)
DAY = timedelta(days=1)


def slot_floor(value):
    return value.replace(minute=value.minute // 30 * 30, second=0, microsecond=0)


def subscription_windows(schedule):
    """Yield slots with evidenced or explicitly inferred opening times."""
    known = bidding_sessions(schedule)
    if not known:
        return
    first, closes = known
    for index, close in enumerate(closes):
        end = close.astimezone(calendar.IST)
        start = end.replace(hour=0, minute=0, second=0, microsecond=0)
        monitor_start = start.replace(hour=time.fromisoformat(config.MONITOR_FROM).hour,
                                      minute=time.fromisoformat(config.MONITOR_FROM).minute)
        monitor_end = start.replace(hour=time.fromisoformat(config.MONITOR_UNTIL).hour,
                                    minute=time.fromisoformat(config.MONITOR_UNTIL).minute)
        explicit = schedule.get("session_opens")
        verified = explicit is not None or index == 0
        opening = instant(explicit[index]) if explicit else first if index == 0 else monitor_start
        earliest = max(opening, monitor_start).astimezone(calendar.IST)
        latest = min(end, monitor_end)
        slot = slot_floor(earliest)
        while slot < latest:
            yield slot, max(earliest, slot), min(latest, slot + HALF_HOUR), verified
            slot += HALF_HOUR


def plan_jobs(db, at, *, historical=True, issue_id=None):
    local = at.astimezone(calendar.IST)
    day = local.date().isoformat()
    slot = slot_floor(local)
    out = []

    attempts = {}

    def history(job, key):
        if (job, key) not in attempts:
            attempts[job, key] = dated_attempts(db, job, key, at)
        return attempts[job, key]

    def latest(job, key):
        rows = history(job, key)
        return rows[-1] if rows else None

    def add(job, key, status, reason, window=None, eligible=False, end=None, retry=None):
        attempt = latest(job, key)
        if window and end is None:
            end = window + (HALF_HOUR if job == "subscriptions" else DAY)
        success = next((row[0] for row in reversed(history(job, key)) if row[1] and not row[2]), None)
        out.append(dict(job=job, issue_id=key, status=status, reason=reason,
                        window=stamp(window) if window else None, eligible_checkpoint=eligible,
                        window_start=stamp(window) if window else None, window_end=stamp(end) if end else None,
                        next_due_at=retry or (stamp(end) if end and end > at else None),
                        last_attempt_at=attempt[0] if attempt else None, last_success_at=success))

    if issue_id is None:
        decision = collection_decision(db, at, historical=historical)
        add("calendar", "", decision.state, decision.reason, decision.window, retry=decision.retry)
        add("market", "", "skipped", "No approved timestamped market source configured")
    for item in tracked_issues(db, at):
        key = item["issue_id"]
        if issue_id is not None and key != issue_id:
            continue
        status = calendar.status(item, at)
        listing = item.get("listing_date")
        if review := review_job(item):
            add(review, key, "pending", ", ".join(item.get("review_reasons", ["identity_review_required"])))
            continue
        settled = outcome_as_of(db, key, at)
        if not settled and listing and day >= listing and status not in ("withdrawn", "postponed", "suspended"):
            add("outcome", key, "pending", "Awaiting verified exchange open and final issue price")
        if (settled or status in ("withdrawn", "postponed", "suspended", "listed", "awaiting dates")
                or (listing and day >= listing) or (not listing and status == "closed")):
            continue
        schedule = schedule_at(db, key, at)
        if item.get("detail_url") and (item["visible"] or schedule):
            for job in ("financials", "subscriptions"):
                subscriptions = job == "subscriptions"
                if subscriptions and not (schedule or status in ("open", "closing today")):
                    continue
                collection = collection_decision(db, at, item=item, job=job, historical=historical)
                if collection is None:
                    state = "skipped" if config.scrapers_enabled() else "disabled"
                    reason = ("Outside evidenced session or monitoring hours" if subscriptions
                              else "Complete financials without a material revision")
                    add(job, key, state, reason, slot if subscriptions else None)
                    continue
                reason = collection.reason
                if subscriptions and (not schedule or not any(
                    row[1] <= at < row[2] and row[3] for row in subscription_windows(schedule)
                )):
                    reason += ". Session timing unverified. Raw observations only"
                add(job, key, collection.state, reason, collection.window,
                    end=collection.deadline if subscriptions else None, retry=collection.retry)
        for checkpoint in CHECKPOINTS:
            decision, _, state = checkpoint_inputs(db, item, checkpoint, at)
            if state != "Outside checkpoint window":
                frozen = decision_for_opportunity(db, item, checkpoint, at)
                add(checkpoint, key, "done" if frozen else "due" if state == "ready" else "pending",
                    "Decision already recorded" if frozen else state, eligible=bool(decision))
    return out


def checkpoint_windows(schedule, listing_date):
    bid_open, closes = bidding_sessions(schedule)
    listing = datetime.combine(date.fromisoformat(listing_date), time.min, calendar.IST)
    if closes[-1] >= listing:
        return
    yield "pre_open", None, bid_open
    for index, close in enumerate(closes[:-1][:2]):
        local = close.astimezone(calendar.IST)
        midnight = (local + DAY).replace(hour=0, minute=0, second=0, microsecond=0)
        yield CHECKPOINTS[index + 1], close, midnight
    yield "final_subscription", closes[-1], listing


def retrospective_dispute(job, event, portions, schedules, at):
    """Identify completed portions explicitly contradicted by a reviewed revision."""
    for left, right, _, previous in portions:
        # Only a linked, later correction covering this portion can resolve a dispute.
        correction = previous
        visited = {correction["revision"]}
        while True:
            successors = [row for row in schedules
                          if row.get("corrects_revision") == correction["revision"]
                          and row["revision"] not in visited
                          and available_times(row, at)
                          and instant(row["ingested_at"]) >= instant(correction["ingested_at"])
                          and instant(row.get("effective_at"))
                          and instant(row["effective_at"]) < right <= instant(row["ingested_at"])]
            if not successors:
                break
            correction = max(successors, key=lambda row: (instant(row["ingested_at"]),
                                                          instant(row["published_at"]), row["revision"]))
            visited.add(correction["revision"])
        if correction is previous:
            continue
        if job == "subscriptions":
            kept = any(slot == event and start <= max(left, instant(correction["effective_at"])) and right <= end
                       for slot, start, end, verified in subscription_windows(correction) if verified)
        else:
            kept = checkpoint_event(correction, job) == event
        if not kept:
            return {key: correction[key] for key in ("source", "revision", "effective_at", "ingested_at")}
    return None


def listing_date_supported(item, schedule, listing_date):
    return item.get("listing_date_authority", item.get("calendar_authority")) == "accepted" or (
        listing_date and schedule.get("listing_date") == listing_date
    )


def derive_expectations(item, revisions, schedules, at, *, current_subscriptions=False):
    """Derive the applicable intervals using only dated evidence."""
    first = revisions[0][0] if revisions else instant(item["observed_at"])
    schedule_dates = {instant(row["ingested_at"]) for row in schedules}
    boundaries = sorted(value for value in {first, *schedule_dates, *(when for when, _ in revisions)}
                        if value is not None and first <= value <= at)
    inactive = {"withdrawn", "postponed", "suspended", "listed", "historical_unresolved"}
    segments = []
    for begin in boundaries:
        schedule = select_schedule(schedules, begin)
        snapshot = next((payload for when, payload in reversed(revisions) if when <= begin), item)
        listing = snapshot.get("listing_date")
        verified_listing = schedule and listing_date_supported(snapshot, schedule, listing)
        state = (schedule, listing, snapshot.get("source_status") in inactive, bool(verified_listing))
        if not segments or state != segments[-1][1]:
            segments.append((begin, state))

    grouped = defaultdict(list)
    for index, (begin, (schedule, listing_date, blocked, verified_listing)) in enumerate(segments):
        end = segments[index + 1][0] if index + 1 < len(segments) else None
        if schedule is None or blocked:
            continue
        windows = []
        if current_subscriptions:
            slot_now = slot_floor(at.astimezone(calendar.IST))
            windows.extend(("subscriptions", slot, start, stop, "verified" if valid else "inferred")
                           for slot, start, stop, valid in subscription_windows(schedule) if slot == slot_now)
        if listing_date:
            windows.extend((cp, start or stop, start or first, stop, "verified" if verified_listing else "unverified_legacy")
                           for cp, start, stop in checkpoint_windows(schedule, listing_date))
        for job, event, start, stop, basis in windows:
            left = max(start, begin)
            right = min(stop, end) if end else stop
            if left < right:
                grouped[job, event].append((left, right, basis, schedule, stop))

    for (job, event), segments in sorted(grouped.items()):
        start, stop = segments[0][0], segments[-1][1]
        parts = [segment[:4] for segment in segments]
        dispute = retrospective_dispute(job, event, parts, schedules, at)
        if job != "subscriptions" and stop < segments[-1][4] and not dispute:
            continue
        authorities = {part[2] for part in parts}
        if authorities == {"verified"} or (job != "subscriptions" and "verified" in authorities):
            basis = "verified"
        else:
            basis = "unverified_legacy" if "unverified_legacy" in authorities else "inferred"
        intervals = []
        for left, right, interval_basis, _ in parts:
            if intervals and intervals[-1][1] == stamp(left) and intervals[-1][2] == interval_basis:
                intervals[-1] = (intervals[-1][0], stamp(right), interval_basis)
            else:
                intervals.append((stamp(left), stamp(right), interval_basis))
        if dispute:
            basis = "disputed"
        revision_facts = dict(issue_id=item["issue_id"], job=job, event=stamp(event),
                              intervals=intervals, basis=basis,
                              evidence=sorted({(row["source"], row["revision"]) for *_, row in parts}))
        if dispute:
            revision_facts["dispute"] = dispute
        revision = decision_digest(revision_facts)
        yield job, event, start, stop, basis, revision, parts


def expectation_evidence(db, item, at):
    key = item["issue_id"]
    return canonical_calendar_history(db, key, at), records(db, key, "schedule", at)


def issue_expectations(db, item, at):
    if review_job(item):
        return iter(())
    revisions, schedules = expectation_evidence(db, item, at)
    return derive_expectations(item, revisions, schedules, at)


def decision_for_opportunity(db, item, checkpoint, at, *, listing_date=None, opportunities=None):
    """Select a frozen decision whose cutoff belongs to an eligible opportunity."""
    listing = listing_date or item.get("listing_date")
    for job, event, _, _, basis, _, parts in (
        issue_expectations(db, item, at) if opportunities is None else opportunities
    ):
        if job != checkpoint or basis != "verified":
            continue
        schedule = parts[-1][3]
        decision = applicable_decision(db, item["issue_id"], checkpoint, schedule, listing, at)
        cut = instant(decision["cutoff_at"]) if decision else None
        if cut and any(left <= cut < right and trust == "verified" for left, right, trust, _ in parts):
            return decision
    return None


def opportunity_transitions(item, revisions, schedules, at):
    """Reconstruct projection changes even if no runner executed at the time."""
    boundaries = {when for when, _ in revisions}
    boundaries.update(instant(schedule["ingested_at"]) for schedule in schedules)
    previous = {}
    seen = {}
    for when in sorted(boundary for boundary in boundaries if boundary and boundary <= at):
        current = {(job, event): (revision, basis) for job, event, _, _, basis, revision, _
                   in derive_expectations(item, revisions, schedules, when)}
        evidence = {
            "schedules": [{k: row[k] for k in ("source", "revision", "published_at", "observed_at",
                           "ingested_at", "effective_at", "corrects_revision") if k in row}
                          for row in schedules if instant(row["ingested_at"]) == when],
            "calendar": [dict(observed_at=stamp(t), digest=decision_digest(payload))
                         for t, payload in revisions if t == when],
        }
        raw = json.dumps(evidence, sort_keys=True)
        for (job, event), (prior, prior_basis) in sorted(previous.items()):
            target = (job, event)
            if target not in current and job != "subscriptions":
                alternatives = [key for key, (_, basis) in current.items()
                                if key[0] == job and basis != "disputed"]
                if len(alternatives) == 1:
                    target = alternatives[0]
            replacement, basis = current.get(target, (None, None))
            if prior == replacement:
                continue
            if basis == "disputed":
                reason = "retrospective_dispute"
            elif prior_basis == "disputed" and replacement:
                reason = "dispute_resolved"
            else:
                reason = "interval_revised" if replacement else "projection_removed"
            yield (stamp(when), job, stamp(event), prior, replacement, reason,
                   stamp(target[1]) if replacement else None, raw)
        for key, (revision, basis) in sorted(current.items()):
            if key in seen and key not in previous:
                job, event = key
                yield (stamp(when), job, stamp(event), seen[key], revision,
                       "reinstated", stamp(event), raw)
            seen[key] = revision
        previous = current


def applicable_subscription_intervals(db, item, at):
    """Return the evidenced portions of the current slot that may satisfy collection."""
    slot = slot_floor(at.astimezone(calendar.IST))
    revisions, schedules = expectation_evidence(db, item, at)
    for job, event, _, _, _, _, parts in derive_expectations(item, revisions, schedules, at,
                                                            current_subscriptions=True):
        if job == "subscriptions" and event == slot:
            intervals = [(left, right) for left, right, _, _ in parts]
            return intervals if any(left <= at < right for left, right in intervals) else []
    return []


def reconcile_expectations(db, at):
    """Persist derived revisions and retire every obsolete projection atomically."""
    db.execute("SAVEPOINT reconcile_observations")
    try:
        applicable = set()
        for item in tracked_issues(db, at):
            if review_job(item):
                continue
            revisions, schedules = expectation_evidence(db, item, at)
            for change in opportunity_transitions(item, revisions, schedules, at):
                known, job, event, old, new, reason, target, evidence = change
                if job == "subscriptions":
                    continue
                db.execute("INSERT OR IGNORE INTO opportunity_transitions VALUES (?,?,?,?,?,?,?,?)",
                           (item["issue_id"], known, job, event, old, new, reason, stamp(at)))
                db.execute("INSERT OR IGNORE INTO opportunity_transition_evidence VALUES (?,?,?,?,?,?,?,?,?,?)",
                           (item["issue_id"], known, job, event, old, target, new, reason, evidence, stamp(at)))
            for job, event, start, stop, basis, revision, _ in derive_expectations(item, revisions, schedules, at):
                if job == "subscriptions":
                    continue
                signature = (item["issue_id"], job, stamp(event), revision)
                applicable.add(signature)
                db.execute("""INSERT OR IGNORE INTO observation_expectations VALUES (?,?,?,?,?,?,?,?,?)""",
                           (*signature, stamp(start), stamp(stop), stamp(start), stamp(at), basis))
        for row in db.execute("""SELECT issue_id,job,window_key,schedule_key,created_at
                              FROM observation_expectations""").fetchall():
            if row[1] != "subscriptions" and row[:4] not in applicable and instant(row[4]) <= at:
                db.execute("INSERT OR IGNORE INTO expectation_supersessions VALUES (?,?,?,?,?)",
                           (*row[:4], stamp(at)))
    except Exception:
        db.execute("ROLLBACK TO reconcile_observations")
        raise
    finally:
        db.execute("RELEASE reconcile_observations")


def source_label(source):
    if isinstance(source, str) and "://" in source:
        try:
            host = urlsplit(source).hostname
        except ValueError:
            host = None
        if host in {"chittorgarh.com", "www.chittorgarh.com", "webnodejs.chittorgarh.com",
                    "www.nseindia.com", "www.bseindia.com", "www.sebi.gov.in"}:
            return host
    return "source_" + decision_digest({"source": source})[:16] if source else None


def activity_cutoff(at, start, end):
    if start and end and start > end:
        raise ValueError("--start must be on or before --end")
    if end and end < at.astimezone(calendar.IST).date():
        return datetime.combine(end + DAY, time.min, calendar.IST) - timedelta(microseconds=1)
    return at


def calendar_activity(db):
    """Use modern receipts and suppress their mirrored legacy events."""
    mirrored = set()
    for key, when, source, data, known in db.execute("""
            SELECT r.issue_id,r.observed_at,r.source,r.data,i.ingested_at
            FROM calendar_receipt_order r LEFT JOIN calendar_receipt_ingestion i ON i.receipt_id=r.id
            ORDER BY r.id"""):
        mirrored.add((key, instant(when), source, data))
        yield key, when, source, known
    for key, when, source, data in db.execute(
            "SELECT issue_id,observed_at,source,data FROM calendar_observations"):
        if source != "Stored calendar" and (key, instant(when), source, data) not in mirrored:
            yield key, when, source, None


def activity_report(db, at, start=None, end=None):
    at = activity_cutoff(at, start, end)
    events = []
    sources = (
        ("detail_receipt", "SELECT issue_id,observed_at,source,ingested_at FROM detail_receipts"),
        ("forecast", "SELECT issue_id,forecasted_at,artifact_id,NULL FROM predictions WHERE origin='scheduled'"),
        ("identity_resolution", "SELECT alias,recorded_at,source,NULL FROM identity_resolutions"),
        ("outcome_verification", "SELECT issue_id,verified_at,source,NULL FROM listing_outcomes"),
        ("decision", """SELECT issue_id,CASE WHEN json_valid(payload) THEN json_extract(payload,'$.cutoff_at') END,checkpoint,NULL FROM collection_decisions
            UNION SELECT issue_id,CASE WHEN json_valid(payload) THEN json_extract(payload,'$.cutoff_at') END,checkpoint,NULL FROM checkpoint_decision_revisions"""),
        ("evidence", "SELECT issue_id,ingested_at,kind,NULL FROM collection_evidence"),
    )
    streams = [(job, db.execute(query)) for job, query in sources]
    streams.append(("calendar_observation", calendar_activity(db)))
    streams.append(("subscriptions", ((key, when, source, None)
                                      for key, _, when, source, _, _ in subscription_readings(db))))
    for job, rows in streams:
        for key, when, source, known in rows:
            event = instant(when)
            arrival = instant(known) if known is not None else event
            if not event or not arrival or max(event, arrival) > at:
                continue
            day = event.astimezone(calendar.IST).date()
            if (start and day < start) or (end and day > end):
                continue
            events.append(dict(issue_id=canonical_issue(db, key, at), job=job, date_ist=day.isoformat(),
                               activity_at=stamp(event), source=source_label(source)))
    return sorted(events, key=lambda row: (row["activity_at"], row["issue_id"], row["job"], row["source"] or ""))


def outcome_as_of(db, key, at):
    row, _ = settlement_at(db, key, at)
    return row[:3] if row else None


def opportunity_id(key, job, event):
    return decision_digest(dict(issue_id=key, job=job, event=stamp(event)))


def checkpoint_reason(basis, decision, end, at, *, forecast=False):
    if basis == "disputed":
        return "retrospective_dispute"
    if basis == "unverified_legacy":
        return basis
    if forecast:
        return "forecast_recorded"
    if decision:
        return "model_withheld"
    return "missing_timely_evidence" if end <= at else "pending"


def coverage_report(db, at, start=None, end=None, *, date_basis="opportunity"):
    if date_basis == "activity":
        return dict(as_of=stamp(at), date_basis=date_basis, activity=activity_report(db, at, start, end))
    values = []
    counts = defaultdict(Counter)
    items = {item["issue_id"]: item for item in tracked_issues(db, at)}
    inventory = artifact_inventory(db, at)
    opportunities = ((item["issue_id"], *row) for item in items.values()
                     for row in issue_expectations(db, item, at))
    for key, job, event, first, last, basis, revision, parts in opportunities:
        begin, stop = stamp(first), stamp(last)
        day = event.astimezone(calendar.IST).date()
        if first > at or (start and day < start) or (end and day > end):
            continue
        forecast_at = None
        if job in CHECKPOINTS:
            listing = items[key].get("listing_date")
            frozen = decision_for_opportunity(
                db, items[key], job, at, listing_date=listing,
                opportunities=[(job, event, first, last, basis, revision, parts)],
            )
            if frozen:
                forecast_at = next((
                    timestamp for alias in issue_aliases(db, key, at)
                    for timestamp, payload, artifact, tier, contract in db.execute("""
                        SELECT forecasted_at,payload,artifact_id,tier,model_version FROM predictions
                        WHERE issue_id=? AND checkpoint=? AND origin='scheduled'
                        ORDER BY forecasted_at""", (alias, job))
                    if not forecast_exclusion(decode_payload(payload), frozen, job, listing, instant(timestamp), at,
                                              artifact=artifact, tier=tier, contract=contract,
                                              inventory=inventory, portions=parts)
                ), None)
            forecast = forecast_at is not None
            reason = checkpoint_reason(basis, frozen, last, at, forecast=forecast)
            counts[job]["ready"] += bool(frozen)
            counts[job]["forecasts"] += bool(forecast)
        if basis == "verified":
            counts[job]["eligible"] += 1
        if basis == "disputed":
            counts[job]["disputed"] += 1
        values.append(dict(issue_id=key, job=job, window_start=begin, window_end=stop,
                           date_ist=day.isoformat(), opportunity_date_ist=day.isoformat(), basis=basis, reason=reason,
                           decision_at=frozen["cutoff_at"] if frozen else None, forecasted_at=forecast_at,
                           completed=last <= at,
                           opportunity_id=opportunity_id(key, job, event),
                           eligible_portions=[dict(start=stamp(left), end=stamp(right), basis=trust,
                                                   source=source_label(row["source"]),
                                                   revision=decision_digest({"revision": row["revision"]}))
                                              for left, right, trust, row in parts],
                           opportunity_revision_id=revision))
    summary = {}
    for job, bucket in sorted(counts.items()):
        total = bucket["eligible"]
        numerator = bucket["received" if job == "subscriptions" else "forecasts"]
        summary[job] = dict(bucket, eligible=total, coverage=numerator / total if total else None)
        if job != "subscriptions":
            summary[job]["decision_coverage"] = bucket["ready"] / total if total else None
    outcomes = []
    unresolved = []
    for key, item in items.items():
        lifecycle = calendar.status(item, at)
        if review_job(item):
            unresolved.append(dict(issue_id=key, reason=review_job(item) + "_required"))
            continue
        if lifecycle in ("suspended", "withdrawn", "postponed"):
            unresolved.append(dict(issue_id=key, reason=f"issue_{lifecycle}"))
        elif item.get("source_status") == "historical_unresolved":
            unresolved.append(dict(issue_id=key, reason="missing_calendar_vintage"))
        elif lifecycle != "listed" and not schedule_at(db, key, at):
            reason = "ambiguous_schedule" if any(instant(r["ingested_at"]) <= at for r in
                                                 records(db, key, "schedule", at)) else "missing_schedule"
            unresolved.append(dict(issue_id=key, reason=reason))
        settled, settlement_status = settlement_at(db, key, at)
        listing = settled[1] if settled else item.get("listing_date")
        if not listing or (not settled and lifecycle in ("suspended", "withdrawn", "postponed")):
            continue
        day = date.fromisoformat(listing)
        if day > at.astimezone(calendar.IST).date() or (start and day < start) or (end and day > end):
            continue
        outcomes.append(dict(issue_id=key, listing_date=listing, verified_at=settled[0] if settled else None,
                             revision=settled[2] if settled else None,
                             status=settlement_status))
    verified = sum(row["status"] == "verified" for row in outcomes)
    applicable_forecasts = [row for row in values if row["forecasted_at"]]
    evaluation_total = len(applicable_forecasts)
    evaluation_verified = sum(outcome_as_of(db, row["issue_id"], at) is not None
                              for row in applicable_forecasts)
    return dict(as_of=stamp(at), date_basis=date_basis, discovery_coverage=None, opportunity_counts=summary, opportunities=values, unresolved=unresolved,
                outcome_counts=dict(due=len(outcomes), verified=verified,
                                    coverage=verified / len(outcomes) if outcomes else None),
                outcomes=outcomes, evaluation_counts=dict(forecasts=evaluation_total,
                    verified=evaluation_verified,
                    coverage=evaluation_verified / evaluation_total if evaluation_total else None))


def daily_source_quality(db, start=None, end=None, *, at):
    """Describe retrievals that actually happened within the selected dates."""
    from .collection_control import diagnostic_code

    at = activity_cutoff(at, start, end)

    def included(raw):
        when = instant(raw)
        if not when or when > at:
            return False
        day = when.astimezone(calendar.IST).date()
        return (not start or start <= day) and (not end or day <= end)

    groups = {}
    def bucket(job, key, source):
        group = (job, canonical_issue(db, key, at), source)
        return groups.setdefault(group, dict(job=job, issue_id=group[1], source=source_label(source),
                                             last_attempt=None, last_success=None, attempts=0,
                                             failures=0, last_error=None, fields_received=[]))

    managed_capture_times = set()
    attempts = db.execute(
        """SELECT job,issue_id,attempted_at,source,success,message,
                  started_at,result,requests,received_fields,components
           FROM refresh_log LEFT JOIN refresh_attempt_context ON refresh_attempt_context.log_id=id
           LEFT JOIN refresh_attempt_reports ON refresh_attempt_reports.log_id=id
           WHERE ingested_at IS NULL OR ingested_at<=? ORDER BY id""", (stamp(at),))
    for job, key, raw, source, success, message, started, result, requests, fields, components in sorted(
        attempts, key=lambda entry: instant(entry[6] or entry[2]) or datetime.min.replace(tzinfo=calendar.IST)
    ):
        if not included(raw):
            continue
        row = bucket(job, key, source)
        row.update(last_attempt=started or raw,
                   result="failed" if not success else "partial" if message or result == "partial" else "success",
                   last_requests=requests)
        row["attempts"] += 1
        if components and (parts := json.loads(components)):
            row["components"] = parts
        if success:
            if not row["last_success"] or instant(raw) >= instant(row["last_success"]):
                row["last_success"] = raw
                if fields and (received := json.loads(fields)) is not None:
                    row["fields_received"] = received
                    required = set(SUB_COLS) if job == "subscriptions" else CORE_FINANCIALS
                    if job in {"subscriptions", "financials"}:
                        row["fields_omitted"] = sorted(required.difference(received))
                    managed_capture_times.add(((job, row["issue_id"], source), instant(raw)))
        else:
            row["failures"] += 1
            row["last_error"] = diagnostic_code(message)

    # JSON can store one receipt per field for a single observation.
    latest_receipts = {}
    for seq, job, key, raw, source, fields, ingested in db.execute("""
            SELECT id,job,issue_id,observed_at,source,fields,ingested_at
            FROM detail_receipts ORDER BY id"""):
        arrival = instant(ingested)
        if not included(raw) or arrival > at:
            continue
        row = bucket(job, key, source)
        group = (job, row["issue_id"], source)
        when = instant(raw)
        if group not in latest_receipts or when > latest_receipts[group][0]:
            latest_receipts[group] = (when, seq, arrival, key, set(json.loads(fields)))
        elif when == latest_receipts[group][0]:
            received = set(json.loads(fields))
            if (group, when) not in managed_capture_times:
                received |= latest_receipts[group][-1]
            latest_receipts[group] = (when, seq, arrival, key, received)

    for group, (when, sequence, arrival, original, values) in latest_receipts.items():
        row = groups[group]
        job = row["job"]
        raw = stamp(when)
        row["fields_received"] = sorted(values)
        row["last_success"] = raw
        required = set(SUB_COLS) if job == "subscriptions" else CORE_FINANCIALS
        row["fields_omitted"] = sorted(required - values)
        if (not row["last_attempt"] or when >= instant(row["last_attempt"])) and row.get("result") != "failed":
            row["result"] = "partial" if row["fields_omitted"] else "success"
        fields_at_receipt = live_subscription_fields if job == "subscriptions" else financial_fields
        fields_now = fields_at_receipt(db, original, arrival, receipt=(when, sequence))
        row["carried_fields"] = {field: dict(info, source=source_label(info["source"]))
                                 for field, info in fields_now.items()
                                 if field not in values}
    return dict(sources=[groups[key] for key in sorted(groups)])


def quality_report(db, jobs, at):
    day = at.astimezone(calendar.IST).date()
    return dict(date_ist=day.isoformat(), **daily_source_quality(db, day, day, at=at))


def failed_observation(event):
    return (event["result"] in ("retry", "terminal", "abandoned", "exhausted")
            or event["reason"] == "source_component_failed")


def observation_summary(events, *, disabled=False):
    from uuid import uuid4

    usable = sum(event["result"] in ("complete", "partial", "empty") for event in events)
    failures = sum(failed_observation(event) for event in events)
    return dict(version=1, run_id=uuid4().hex, jobs=events, usable=usable, failures=failures,
                disabled=disabled, exit_code=(2 if usable else 1) if failures else 0)


def trial_report(scope, plan, results, events, *, disabled=False, error=None, access_stop=None, dry_run=False):
    summary = observation_summary(events, disabled=disabled)
    error = error or access_stop
    if error and not any(failed_observation(event) and error in (event["reason"], event.get("stop_reason"))
                         for event in events):
        summary["failures"] += 1
        summary["exit_code"] = 2 if summary["usable"] else 1
    if access_stop:
        plan = [dict(row, status="skipped", reason=f"Stopped in this invocation: {access_stop}")
                if row["job"] in ("financials", "subscriptions") and row["status"] in ("due", "overdue")
                else row for row in plan]
    report = dict(scope=dict(issue_id=scope.issue_id, mode="manual", calendar_excluded=True),
                  plan=plan, results=results, summary=summary)
    if dry_run:
        report["dry_run"] = True
    if error:
        summary["reason"] = error
    elif disabled:
        summary["reason"] = "live_collection_disabled"
    elif not events and not dry_run:
        summary["reason"] = "no_detail_attempts"
    return report


def observe_once(db, at=None, fetcher=None, *, trial_scope=None):
    from .collection_control import write_transaction
    injected_clock = at is not None
    clock = None if injected_clock else calendar.now
    at = at or calendar.now()
    issue_id = trial_scope.issue_id if trial_scope else None
    scheduled = plan_jobs(db, at, historical=False, issue_id=issue_id)
    results = {}
    events = []
    scope_error = None
    access_stop = None
    if config.scrapers_enabled():
        fetcher = fetcher or ChittorgarhFetcher()
        if isinstance(fetcher, ChittorgarhFetcher):
            fetcher.clear_detail_cache()
        if trial_scope is None and scheduled[0]["status"] in ("due", "overdue"):
            results["calendar"] = refresh_calendar(db, fetcher=fetcher, instant=at if injected_clock else None, events=events)
            at = at if injected_clock else calendar.now()
            scheduled = plan_jobs(db, at, historical=False)
        for job in ("financials", "subscriptions"):
            if not injected_clock:
                at = calendar.now()
                scheduled = plan_jobs(db, at, historical=False, issue_id=issue_id)
            keys = {row["issue_id"] for row in scheduled
                    if row["job"] == job and row["status"] in ("due", "overdue")}
            if keys:
                try:
                    scope_args = {"trial_scope": trial_scope} if trial_scope else {}
                    results[job] = refresh_details(db, job == "subscriptions", fetcher,
                                                   at if injected_clock else None, issue_ids=keys, events=events,
                                                   **scope_args)
                except TrialScopeError as exc:
                    scope_error = str(exc)
                    break
                stop = next((row["stop_reason"] for row in events if "stop_reason" in row), None)
                if stop:
                    if stop in TRIAL_SCOPE_LOST:
                        scope_error = stop
                    else:
                        access_stop = stop
                    break
        if isinstance(fetcher, ChittorgarhFetcher):
            fetcher.clear_detail_cache()
        try:
            with write_transaction(db):
                at = clock() if clock else at
                if trial_scope:
                    trial_scope.check_identity(db, issue_id, at)
                    item = tracked_issue(db, issue_id, at)
                    trial_scope.verify(db, at, item)
                    items = [item] if scope_error is None else []
                else:
                    items = tracked_issues(db, at)
                for item in items:
                    for checkpoint in CHECKPOINTS:
                        decision_at = clock() if clock else at
                        decision, _, state = checkpoint_inputs(db, item, checkpoint, decision_at)
                        if state == "ready":
                            freeze_decision(db, decision, clock=clock)
        except TrialScopeError as exc:
            scope_error = scope_error or str(exc)
    if scope_error:
        return trial_report(trial_scope, [], results, events, error=scope_error, access_stop=access_stop)
    with write_transaction(db):
        at = clock() if clock else at
        reconcile_expectations(db, at)
    at = clock() if clock else at
    final = plan_jobs(db, at, historical=False, issue_id=issue_id)
    if trial_scope:
        return trial_report(trial_scope, final, results, events,
                            disabled=not config.scrapers_enabled(), access_stop=access_stop)
    return dict(plan=final, results=results, quality=quality_report(db, final, at), coverage=coverage_report(db, at),
                summary=observation_summary(events, disabled=not config.scrapers_enabled()))
