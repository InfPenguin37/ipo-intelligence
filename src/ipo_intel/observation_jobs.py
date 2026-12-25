"""Plan and run a single local collection cycle without a prediction model."""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
import json

from . import calendar, config
from .checkpoints import CHECKPOINTS, available_times, bidding_sessions, checkpoint_event, decision_digest, instant
from .collection_evidence import applicable_decision, artifact_inventory, checkpoint_inputs, confirmation_reviews, decode_payload, forecast_exclusion, freeze_decision, records, schedule_at, select_schedule
from .fetchers import ChittorgarhFetcher
from .ml.features import SUB_COLS
from .operations import (CORE_FINANCIALS, calendar_refresh_deadline, canonical_calendar_history, canonical_issue, dated_attempts, financial_refresh_window, identity_review, issue_aliases, refresh_calendar,
                         provisional_issues, refresh_details, review_job, settlement_at, stamp, subscription_readings, tracked_issues, valid_core_financial)


def missed_windows(attempts, windows):
    successes = [instant(row[0]) for row in attempts if row[1] and not row[2]]
    return sum(not any(start <= stamp_at < end for stamp_at in successes)
               for start, end in windows)


def job_state(attempt, window, at, missed=0):
    if not config.scrapers_enabled():
        return "disabled", "Live collection disabled"
    if attempt and window <= instant(attempt[0]) <= at and attempt[1] and not attempt[2]:
        return "done", "Already refreshed in this window"
    if attempt and (not attempt[1] or attempt[2]) and at - instant(attempt[0]) < timedelta(minutes=5):
        return "skipped", "Waiting for retry cooldown"
    if missed:
        return "overdue", "Earlier applicable refresh windows were missed"
    return "due", "Refresh window open"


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


def plan_jobs(db, at):
    local = at.astimezone(calendar.IST)
    day = local.date().isoformat()
    day_start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    calendar_window = calendar_refresh_deadline(at)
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

    def add(job, key, status, reason, window=None, eligible=False, missed=0, end=None):
        attempt = latest(job, key)
        if window and end is None:
            end = window + (HALF_HOUR if job == "subscriptions" else DAY)
        success = next((row[0] for row in reversed(history(job, key)) if row[1] and not row[2]), None)
        out.append(dict(job=job, issue_id=key, status=status, reason=reason,
                        window=stamp(window) if window else None, eligible_checkpoint=eligible,
                        window_start=stamp(window) if window else None, window_end=stamp(end) if end else None,
                        next_due_at=stamp(end) if end and end > at else None, missed_windows=missed,
                        last_attempt_at=attempt[0] if attempt else None, last_success_at=success))

    calendar_log = history("calendar", "")
    first = calendar_log[0][0] if calendar_log else None
    window = calendar_window - DAY
    earlier = []
    while first and window + DAY > instant(first):
        earlier.append((window, window + DAY))
        window -= DAY
    missed = missed_windows(calendar_log, earlier)
    calendar_attempt = latest("calendar", "")
    full = next((row for row in reversed(calendar_log) if row[1] and not row[2]), None)
    if full and instant(full[0]) >= calendar_window:
        calendar_attempt = full
    state, reason = job_state(calendar_attempt, calendar_window, at, missed)
    add("calendar", "", state, reason, calendar_window, missed=missed)
    add("market", "", "skipped", "No approved timestamped market source configured")
    for item in tracked_issues(db, at):
        key = item["issue_id"]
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
            window = financial_refresh_window(db, item, at)
            state, reason = job_state(latest("financials", key), window or day_start, at)
            if state != "disabled" and window is None:
                state, reason = "skipped", "Complete financials without a material revision"
            add("financials", key, state, reason, window)
        if (schedule or status in ("open", "closing today")) and item.get("detail_url") and (item["visible"] or schedule):
            windows = list(subscription_windows(schedule)) if schedule else []
            current = next((row for row in windows if row[1] <= at < row[2]), None)
            intervals = applicable_subscription_intervals(db, item, at) if current else []
            if current and not intervals:
                current = None
            fallback = (not schedule and item["visible"] and local.weekday() < 5
                        and config.MONITOR_FROM <= local.strftime("%H:%M") < config.MONITOR_UNTIL)
            if current or fallback:
                revisions = canonical_calendar_history(db, key, at)
                first_seen = revisions[0][0] if revisions else instant(item["observed_at"])
                known_since = max(first_seen, instant(schedule["ingested_at"])) if schedule else at
                earlier = [(start, end) for _, start, end, verified in windows
                           if verified and known_since < end <= slot]
                missed = missed_windows(history("subscriptions", key), earlier)
                attempt = latest("subscriptions", key)
                state, reason = job_state(attempt, slot, at, missed)
                if current and state == "done" and not any(
                    left <= instant(attempt[0]) < right for left, right in intervals
                ):
                    state, reason = job_state(None, slot, at, missed)
                if not current or not current[3]:
                    reason += ". Session timing unverified. Raw observations only"
                add("subscriptions", key, state, reason, slot, missed=missed,
                    end=current[2] if current else None)
            else:
                add("subscriptions", key, "skipped", "Outside evidenced session or monitoring hours", slot)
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


def derive_expectations(item, revisions, schedules, at):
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
        windows = [("subscriptions", slot, start, stop, "verified" if valid else "inferred")
                   for slot, start, stop, valid in subscription_windows(schedule)]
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
    for job, event, _, _, _, _, parts in issue_expectations(db, item, at):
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
                db.execute("INSERT OR IGNORE INTO opportunity_transitions VALUES (?,?,?,?,?,?,?,?)",
                           (item["issue_id"], known, job, event, old, new, reason, stamp(at)))
                db.execute("INSERT OR IGNORE INTO opportunity_transition_evidence VALUES (?,?,?,?,?,?,?,?,?,?)",
                           (item["issue_id"], known, job, event, old, target, new, reason, evidence, stamp(at)))
            for job, event, start, stop, basis, revision, _ in derive_expectations(item, revisions, schedules, at):
                signature = (item["issue_id"], job, stamp(event), revision)
                applicable.add(signature)
                db.execute("""INSERT OR IGNORE INTO observation_expectations VALUES (?,?,?,?,?,?,?,?,?)""",
                           (*signature, stamp(start), stamp(stop), stamp(start), stamp(at), basis))
        for row in db.execute("""SELECT issue_id,job,window_key,schedule_key,created_at
                              FROM observation_expectations""").fetchall():
            if row[:4] not in applicable and instant(row[4]) <= at:
                db.execute("INSERT OR IGNORE INTO expectation_supersessions VALUES (?,?,?,?,?)",
                           (*row[:4], stamp(at)))
    except Exception:
        db.execute("ROLLBACK TO reconcile_observations")
        raise
    finally:
        db.execute("RELEASE reconcile_observations")


def activity_report(db, at, start=None, end=None):
    events = []
    sources = (
        ("calendar_observation", "SELECT issue_id,observed_at,source FROM calendar_observations"),
        ("financials", "SELECT issue_id,observed_at,source FROM financial_snapshots"),

        ("forecast", "SELECT issue_id,forecasted_at,artifact_id FROM predictions WHERE origin='scheduled'"),
        ("identity_resolution", "SELECT alias,recorded_at,source FROM identity_resolutions"),
        ("outcome_verification", "SELECT issue_id,verified_at,source FROM listing_outcomes"),
        ("decision", """SELECT issue_id,CASE WHEN json_valid(payload) THEN json_extract(payload,'$.cutoff_at') END,checkpoint FROM collection_decisions
            UNION SELECT issue_id,CASE WHEN json_valid(payload) THEN json_extract(payload,'$.cutoff_at') END,checkpoint FROM checkpoint_decision_revisions"""),
        ("evidence", "SELECT issue_id,ingested_at,kind FROM collection_evidence"),
    )
    streams = [(job, db.execute(query)) for job, query in sources]
    streams.append(("subscriptions", ((key, when, source)
                                      for key, _, when, source, _, _ in subscription_readings(db))))
    for job, rows in streams:
        for key, when, source in rows:
            event = instant(when)
            if not event or event > at:
                continue
            day = event.astimezone(calendar.IST).date()
            if (start and day < start) or (end and day > end):
                continue
            events.append(dict(issue_id=canonical_issue(db, key, at), job=job, date_ist=day.isoformat(),
                               activity_at=stamp(event), source=source))
    return sorted(events, key=lambda row: (row["activity_at"], row["issue_id"], row["job"], row["source"] or ""))


def outcome_as_of(db, key, at):
    row, _ = settlement_at(db, key, at)
    return row[:3] if row else None


def coverage_report(db, at, start=None, end=None, *, date_basis="opportunity"):
    values = []
    counts = defaultdict(Counter)
    items = {item["issue_id"]: item for item in tracked_issues(db, at)}
    inventory = artifact_inventory(db, at)
    readings_by_slot = defaultdict(list)
    for key, window, observed, source, payload, invalid in subscription_readings(db):
        if (when := instant(observed)) and when <= at:
            readings_by_slot[canonical_issue(db, key, at), instant(window)].append(
                (when, source, json.loads(payload), json.loads(invalid)))
    opportunities = ((item["issue_id"], *row) for item in items.values()
                     for row in issue_expectations(db, item, at))
    for key, job, event, first, last, basis, revision, parts in opportunities:
        begin, stop = stamp(first), stamp(last)
        day = event.astimezone(calendar.IST).date()
        if first > at or (start and day < start) or (end and day > end):
            continue
        frozen = forecast_at = reading = None
        field_times = {}
        invalid_times = {}
        if job == "subscriptions":
            eligible = [row for row in readings_by_slot[key, event]
                        if any(left <= row[0] < right for left, right, _, _ in parts)]
            reading = max(eligible, key=lambda row: (bool(row[2]), row[0], row[1]), default=None)
            if reading:
                # Raw field coverage may use multiple revisions from the same provider.
                same_source = sorted((row for row in eligible if row[1] == reading[1]), key=lambda row: row[0])
                observed_fields = {}
                invalid_fields = set()
                for when, _, fields, invalid in same_source:
                    observed_fields.update(fields)
                    invalid_fields.update(invalid)
                    field_times.update(dict.fromkeys(fields, stamp(when)))
                    invalid_times.update(dict.fromkeys(invalid, stamp(when)))
                reading = (reading[0], reading[1], observed_fields, sorted(invalid_fields - observed_fields.keys()))
            received = bool(reading and reading[2])
            reason = "received" if received else "missed_window" if last <= at else "pending"
        else:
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
            reason = ("unverified_legacy" if basis == "unverified_legacy" else
                      "forecast_recorded" if forecast else "model_withheld" if frozen else
                      "missing_timely_evidence" if last <= at else "pending")
            counts[job]["ready"] += bool(frozen)
            counts[job]["forecasts"] += bool(forecast)
        if basis == "verified" and (job != "subscriptions" or last <= at):
            counts[job]["eligible"] += 1
            counts[job]["received"] += reason == "received"
            counts[job]["missed"] += reason == "missed_window"
        if basis == "disputed":
            reason = "retrospective_dispute"
            counts[job]["disputed"] += 1
        values.append(dict(issue_id=key, job=job, window_start=begin, window_end=stop,
                           date_ist=day.isoformat(), opportunity_date_ist=day.isoformat(), basis=basis, reason=reason,
                           decision_at=frozen["cutoff_at"] if frozen else None, forecasted_at=forecast_at,
                           completed=last <= at, observed_at=stamp(reading[0]) if reading else None,
                           source=reading[1] if reading else None, observed_fields=reading[2] if reading else {},
                           invalid_fields=reading[3] if reading else [],
                           field_observed_at={**invalid_times, **field_times},
                           opportunity_id=decision_digest(dict(issue_id=key, job=job, event=stamp(event))),
                           eligible_portions=[dict(start=stamp(left), end=stamp(right), basis=trust,
                                                   source=row["source"], revision=row["revision"])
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
    if date_basis == "activity":
        return dict(as_of=stamp(at), date_basis=date_basis, activity=activity_report(db, at, start, end))
    return dict(as_of=stamp(at), date_basis=date_basis, discovery_coverage=None, opportunity_counts=summary, opportunities=values, unresolved=unresolved,
                outcome_counts=dict(due=len(outcomes), verified=verified,
                                    coverage=verified / len(outcomes) if outcomes else None),
                outcomes=outcomes, evaluation_counts=dict(forecasts=evaluation_total,
                    verified=evaluation_verified,
                    coverage=evaluation_verified / evaluation_total if evaluation_total else None))


def provider_name(source, job):
    if job == "outcomes":
        return "Operator"
    source = (source or "").casefold()
    if source.startswith("chittorgarh") or source.startswith("https://www.chittorgarh.com/"):
        return "Chittorgarh"
    if source in ("fixture", "synthetic"):
        return "Synthetic"
    return "Unknown"


def daily_source_quality(db, opportunities, start=None, end=None, *, at=None, jobs=None):
    groups = {}
    anomalies = []

    def in_range(day):
        return (not start or day >= start) and (not end or day <= end)

    def bucket(day, issue_id, job, provider):
        key = (day.isoformat(), issue_id, job, provider)
        return groups.setdefault(key, dict(date_ist=key[0], issue_id=issue_id, job=job,
                                          provider=provider, attempts=0, failures=0, partial=0,
                                          expected=0, received=0, missing_windows=0,
                                          fields={}, expected_fields={}, pending_windows=0, inferred_windows=0,
                                          last_attempt=None, last_success=None, last_partial=None))

    latest_slots = {}
    if at is not None:
        jobs = plan_jobs(db, at) if jobs is None else jobs
        for job in jobs:
            kind = job["job"]
            if kind not in ("financials", "calendar") or not job["window_start"]:
                continue
            window = instant(job["window_start"])
            day = window.astimezone(calendar.IST).date()
            if not in_range(day):
                continue
            if kind == "financials" and job["status"] == "disabled":
                continue
            provider = "Chittorgarh"
            result = bucket(day, job["issue_id"], kind, provider)
            result["window_start"] = job["window_start"]
            result["last_success"] = job["last_success_at"]
            result["last_attempt"] = job["last_attempt_at"]
            if kind == "calendar":
                fresh = bool(instant(job["last_success_at"]) and instant(job["last_success_at"]) >= window)
                result.update(expected=1, received=int(fresh), missing_windows=int(not fresh), stale=not fresh)
            else:
                result["collection_pending"] = job["status"] in ("due", "overdue", "pending")
    tracked = {item["issue_id"]: item for item in tracked_issues(db, at)}
    for row in opportunities:
        if row["job"] != "subscriptions":
            day = date.fromisoformat(row["date_ist"])
            if in_range(day):
                result = bucket(day, row["issue_id"], row["job"], "Reviewed evidence")
                result.update(checkpoint=row["job"], basis=row["basis"],
                              pending_windows=int(not row["completed"]),
                              disputed_windows=int(row["basis"] == "disputed"),
                              decision_at=row["decision_at"])
            continue
        day = date.fromisoformat(row["date_ist"])
        url = tracked.get(row["issue_id"], {}).get("detail_url")
        provider = provider_name(row["source"] or url, row["job"])
        result = bucket(day, row["issue_id"], "subscriptions", provider)
        if row["basis"] != "verified":
            kind = "disputed_windows" if row["basis"] == "disputed" else "inferred_windows"
            result[kind] = result.get(kind, 0) + 1
            continue
        if row["completed"]:
            result["expected"] += 1
            result["missing_windows"] += row["reason"] == "missed_window"
            latest_slots[(row["issue_id"], provider)] = (row, result)
        else:
            result["pending_windows"] += 1
        for field in SUB_COLS:
            counts = result["expected_fields"].setdefault(field, dict(
                expected=0, received=0, missing=0, invalid=0, pending=0, unresolved=0,
                stale=False, last_observed_at=None, last_success_at=None))
            if not row["completed"]:
                counts["pending"] += 1
                continue
            state = ("received" if field in row["observed_fields"] else
                     "invalid" if field in row["invalid_fields"] else "missing")
            counts["expected"] += 1
            counts[state] += 1
            if state in ("received", "invalid"):
                counts["last_observed_at"] = row["field_observed_at"].get(field)
            if state == "received":
                counts["last_success_at"] = row["field_observed_at"].get(field)
    for row, result in latest_slots.values():
        for field, counts in result["expected_fields"].items():
            counts["stale"] = field not in row["observed_fields"]
    for job, key, attempted, source, success, message in db.execute("""
            SELECT job,issue_id,attempted_at,source,success,message FROM refresh_log
            WHERE job IN ('calendar','financials','subscriptions','outcomes') ORDER BY id"""):
        when = instant(attempted)
        if not when or (at and when > at) or not in_range(day := when.astimezone(calendar.IST).date()):
            continue
        result = bucket(day, canonical_issue(db, key, at), job, provider_name(source, job))
        result["attempts"] += 1
        result["failures"] += not success
        partial = bool(success and job == "calendar" and message)
        result["partial"] += partial
        if partial:
            result["last_partial"] = max(result["last_partial"] or stamp(when), stamp(when))
        result["last_attempt"] = max(result["last_attempt"] or stamp(when), stamp(when))
        if success and not partial:
            result["last_success"] = max(result["last_success"] or stamp(when), stamp(when))
            if job != "subscriptions" and "window_start" not in result:
                result["received"] += 1
    financial_vintages = defaultdict(list)
    for key, observed, source, payload in db.execute("""
            SELECT issue_id,observed_at,source,data FROM financial_snapshots
            ORDER BY julianday(observed_at),issue_id
    """):
        when = instant(observed)
        if not when or (at and when > at):
            continue
        day = when.astimezone(calendar.IST).date()
        key = canonical_issue(db, key, at)
        provider = provider_name(source, "financials")
        values = json.loads(payload)
        for field, value in values.items():
            if value is not None and (field not in CORE_FINANCIALS or valid_core_financial(value)):
                financial_vintages[(key, provider, field)].append((day.isoformat(), stamp(when)))
        if not in_range(day):
            continue
        result = bucket(day, key, "financials", provider)
        for field in sorted(CORE_FINANCIALS | values.keys()):
            field_count = result["fields"].setdefault(field, dict(received=0, missing=0))
            field_count["received" if values.get(field) is not None else "missing"] += 1
        result["latest_financial_fields"] = values
        result["financial_observed_at"] = stamp(when)

    for result in groups.values():
        if result["job"] != "financials":
            continue
        latest = result.pop("latest_financial_fields", {})
        fields = result["expected_fields"]
        for field in sorted(CORE_FINANCIALS | latest.keys()):
            observed = result.get("financial_observed_at")
            in_window = not result.get("window_start") or (observed is not None and observed >= result["window_start"])
            value = latest.get(field)
            invalid = int(in_window and value is not None and field in CORE_FINANCIALS
                          and not valid_core_financial(value))
            received = int(in_window and value is not None and not invalid)
            trusted = next((stamp_at for day, stamp_at in reversed(financial_vintages[(result["issue_id"], result["provider"], field)])
                            if day <= result["date_ist"]), None)
            fields[field] = dict(expected=1, received=received, missing=1-received-invalid, invalid=invalid,
                                 stale=bool(trusted and not received), last_trusted_at=trusted,
                                 last_observed_at=result.get("financial_observed_at"))
        result["expected"] = 1
        result["missing_windows"] = int(not any(field["received"] for field in fields.values()))

    previous = {}
    readings = [(when, canonical_issue(db, key, at), window, source, payload)
                for key, window, observed, source, payload, _ in subscription_readings(db)
                if (when := instant(observed)) and (not at or when <= at)]
    for when, key, window, source, payload in sorted(readings):
        day = when.astimezone(calendar.IST).date()
        values = json.loads(payload)
        before = previous.get((key, source), {})
        previous[(key, source)] = values
        if not in_range(day):
            continue
        result = bucket(day, key, "subscriptions", provider_name(source, "subscriptions"))
        result["received"] += 1
        for field in SUB_COLS:
            field_count = result["fields"].setdefault(field, dict(received=0, missing=0))
            field_count["received" if field in values else "missing"] += 1
            if field in before and (field not in values or values[field] < before[field]):
                anomalies.append(dict(date_ist=day.isoformat(), issue_id=key, window=window, field=field,
                                      reason="possible_retraction" if field not in values else "decrease"))
    for key, raw, ingested in db.execute(
        "SELECT issue_id,payload,ingested_at FROM collection_evidence WHERE kind='observation' ORDER BY id"
    ):
        evidence = json.loads(raw)
        checkpoint = evidence.get("checkpoint")
        close = instant(evidence.get("session_close"))
        known = instant(ingested)
        if checkpoint not in CHECKPOINTS or not close or not known or (at and known > at):
            continue
        day = close.astimezone(calendar.IST).date()
        if not in_range(day):
            continue
        result = bucket(day, canonical_issue(db, key, at), checkpoint, evidence["source"])
        result.update(checkpoint=checkpoint, basis="confirmed_subscription")
        field = result["fields"].setdefault(evidence["feature"], dict(received=0, last_observed_at=None))
        field["received"] += 1
        observed = stamp(instant(evidence["observed_at"]))
        field["last_observed_at"] = max(field["last_observed_at"] or observed, observed)

    identity = [row["issue_id"] for row in identity_review(db, at) if row["status"] == "pending"]
    conflicts = [row for row in confirmation_reviews(db, at)
                 if in_range(instant(row["ingested_at"]).astimezone(calendar.IST).date())
                 or (row["resolved_at"] and in_range(instant(row["resolved_at"]).astimezone(calendar.IST).date()))]
    return dict(sources=[groups[key] for key in sorted(groups)], subscription_anomalies=anomalies,
                identity_review=identity, confirmation_review=conflicts)


def quality_report(db, jobs, at):
    day = at.astimezone(calendar.IST).date()
    coverage = coverage_report(db, at, day, day)
    daily = daily_source_quality(db, coverage["opportunities"], day, day, at=at, jobs=jobs)
    fields = Counter()
    missing = Counter()
    invalid = Counter()
    count = 0
    for row in daily["sources"]:
        if row["job"] == "subscriptions":
            count += row["received"]
            fields.update({field: values["received"] for field, values in row["expected_fields"].items()})
            missing.update({field: values["missing"] for field, values in row["expected_fields"].items()})
            invalid.update({field: values["invalid"] for field, values in row["expected_fields"].items()})
    expected = Counter(row["job"] for row in jobs if row["status"] in ("due", "overdue", "done"))
    eligible = Counter(row["job"] for row in jobs if row["eligible_checkpoint"])
    return dict(date_ist=day.isoformat(), provisional=provisional_issues(db, at),
                expected_current_window=dict(expected),
                eligible_checkpoints=dict(eligible), subscription_snapshots_today=count,
                received_subscription_fields=dict(fields),
                missing_subscription_fields={field: missing[field] for field in SUB_COLS},
                invalid_subscription_fields={field: invalid[field] for field in SUB_COLS},
                stale_or_pending=[row for row in jobs if row["status"] in ("overdue", "pending")],
                decrease_review=[row for row in daily["subscription_anomalies"] if row["reason"] == "decrease"],
                **daily)


def observe_once(db, at=None, fetcher=None):
    injected_clock = at is not None
    at = at or calendar.now()
    scheduled = plan_jobs(db, at)
    results = {}
    if config.scrapers_enabled():
        fetcher = fetcher or ChittorgarhFetcher()
        if isinstance(fetcher, ChittorgarhFetcher):
            fetcher.clear_detail_cache()
        if scheduled[0]["status"] in ("due", "overdue"):
            results["calendar"] = refresh_calendar(db, fetcher=fetcher, instant=at if injected_clock else None)
            at = at if injected_clock else calendar.now()
            scheduled = plan_jobs(db, at)
        for job in ("financials", "subscriptions"):
            keys = {row["issue_id"] for row in scheduled
                    if row["job"] == job and row["status"] in ("due", "overdue")}
            if keys:
                if not injected_clock:
                    at = calendar.now()
                    scheduled = plan_jobs(db, at)
                    keys &= {row["issue_id"] for row in scheduled
                             if row["job"] == job and row["status"] in ("due", "overdue")}
                results[job] = refresh_details(db, job == "subscriptions", fetcher,
                                               at if injected_clock else None, issue_ids=keys)
        if isinstance(fetcher, ChittorgarhFetcher):
            fetcher.clear_detail_cache()
        at = at if injected_clock else calendar.now()
        with db:
            for item in tracked_issues(db, at):
                for checkpoint in CHECKPOINTS:
                    decision, _, state = checkpoint_inputs(db, item, checkpoint, at)
                    if state == "ready":
                        freeze_decision(db, decision)
    with db:
        reconcile_expectations(db, at)
    final = plan_jobs(db, at)
    return dict(plan=final, results=results, quality=quality_report(db, final, at), coverage=coverage_report(db, at))
