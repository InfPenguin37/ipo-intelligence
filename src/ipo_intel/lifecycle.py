"""Read-only, single-offer view of retained operational evidence."""
from datetime import timedelta
from itertools import groupby

from . import operations as ops
from .calendar import IST, status
from .checkpoints import available_times, bidding_sessions, decision_digest, instant
from .collection_evidence import records, schedule_at, selected_at
from .feature_availability import CORE
from .observation_jobs import (calendar_activity, checkpoint_reason, daily_source_quality,
                               decision_for_opportunity, issue_expectations, opportunity_id, source_label)


class LifecycleError(ValueError):
    """A controlled failure of the lifecycle CLI."""


def reference(row):
    return {**{name: ops.stamp(instant(row[name])) if instant(row.get(name)) else None
               for name in ("published_at", "observed_at", "ingested_at")},
            "source": source_label(row.get("source"))}


def dated_fields(fields, unit):
    return {key: {**{name: row[name] for name in ("value", "observed_at", "period", "basis") if name in row},
                  "source": source_label(row.get("source")), "unit": row.get("units") or unit}
            for key, row in fields.items()}


def _confirmation_captures(db, rows):
    """Give the fields of one documented receipt the same capture order."""
    def identity(row):
        return row["ingested_at"], {k: v for k, v in row.items()
                                    if k not in {"feature", "value", "_capture", "ingested_at"}}

    # accept_confirmation writes consecutive evidence rows and one receipt.
    # Clocks and revision alone can tie across separate partial imports. Match
    # the persisted receipt, without adding history or changing older rows.
    for (known, record), group in groupby(rows, key=identity):
        fields = list(group)
        if len(fields) < 2:
            continue
        receipts = {r[0] for r in db.execute("""SELECT content_digest FROM detail_receipts
            WHERE issue_id=? AND job='subscriptions' AND observed_at=? AND ingested_at=? AND source=?""",
            (record["issue_id"], record["observed_at"], known, record["source"]))}
        start = 0
        while start < len(fields):
            values = {}
            for end in range(start, min(len(fields), start + len(ops.SUB_COLS))):
                row = fields[end]
                if row["feature"] in values:
                    break
                values[row["feature"]] = row["value"]
                if ops.detail_digest(values, event=("confirmation", record)) in receipts:
                    for member in fields[start:end]:
                        member["_capture"] = row["_capture"]
                    start = end
                    break
            start += 1


def milestone_rows(db, key, at, schedule, *, source_reference=source_label, capture=False):
    grouped = {}
    explicit = records(db, key, "subscription_milestone", at, capture=capture)
    confirmations = [row for row in records(db, key, "observation", at, capture=capture) if
                     row.get("basis") == "confirmed_subscription" and row.get("feature") in ops.SUB_COLS]
    if capture:
        _confirmation_captures(db, confirmations)
    sessions = bidding_sessions(schedule) if schedule else None
    for row in [*explicit, *confirmations]:
        if not available_times(row, at):
            continue
        event = instant(row.get("event_at") or row.get("session_close"))
        if event is None:
            continue
        role = row.get("milestone") or ("final" if row.get("checkpoint") == "final_subscription" else "daily_close")
        ident = (event, row["source"], row["revision"], row["observed_at"], row["published_at"])
        if capture:
            ident += (row["_capture"],)
        entry = grouped.setdefault(ident, dict(event_at=ops.stamp(event), roles=set(),
            revision_ref=decision_digest(dict(issue=key, event=ops.stamp(event),
                source=row["source"], revision=row["revision"], observed=row["observed_at"])),
            values={}, **dict(reference(row), source=source_reference(row['source']))))
        if capture:
            entry["_capture"] = row["_capture"]
        entry["roles"].add(role)
        if role == "final":
            entry["roles"].add("daily_close")
        if "values" in row:
            entry["values"].update({field: row["values"][field] for field in ops.SUB_COLS if field in row["values"]})
        else:
            entry["values"][row["feature"]] = row["value"]
    def applicable_roles(event, roles):
        if not sessions:
            return []
        opening, closes = sessions
        expected = set()
        if event == opening:
            expected.add("opening")
        if event in closes:
            expected.add("daily_close")
        if event == closes[-1]:
            expected.add("final")
        return sorted(expected.intersection(roles))

    result = []
    for (event, *_), entry in sorted(grouped.items()):
        applicable = applicable_roles(event, entry["roles"])
        result.append(dict(entry, roles=sorted(entry["roles"]), unit="multiple",
                           applicable=bool(applicable), applicable_roles=applicable))
    return result


def outcome_report(db, key, at, item, facts, venue):
    outcome, state = ops.settlement_at(db, key, at)
    day = facts.get("listing_date", {}).get("value") or item.get("listing_date")
    price = facts.get("final_issue_price", {}).get("value")
    field = f"{venue.lower()}_open" if venue else None
    opening = facts.get(field, {}).get("value")
    missing = []
    if not day:
        missing.append("missing_listing_date")
    elif day > at.astimezone(IST).date().isoformat():
        missing.append("not_due")
    if not venue:
        missing.append("unconfirmed_venue")
    elif opening is None:
        missing.append(f"missing_{field}")
    if price is None:
        missing.append("missing_final_issue_price")
    gain = outcome[5] - outcome[4] if outcome else None
    aliases = set(ops.issue_aliases(db, key, at))
    revisions = [dict(revision=seq, verified_at=ops.stamp(instant(verified)), listing_date=listing,
                      applicable=bool(outcome and seq == outcome[2]))
                 for seq, owner, verified, listing in db.execute(
                     "SELECT revision,issue_id,verified_at,listing_date FROM listing_outcomes ORDER BY revision")
                 if owner in aliases and (when := instant(verified)) and when <= at]
    return dict(status=state, reason=("undefined_percentage" if outcome and not outcome[4] else None)
                if outcome else (missing[0] if missing else state),
                missing=missing, listing_date=day, listing_open_exchange=venue,
                final_issue_price=price, listing_open_price=opening, listing_open_gain_rupees=gain,
                listing_open_gain_pct=(gain / outcome[4] * 100 if outcome and outcome[4] else None),
                verified_at=outcome[0] if outcome else None, revision=outcome[2] if outcome else None,
                field_receipts={name: dict(value=fact["value"], **reference(fact))
                                for name, fact in facts.items() if name in {"final_issue_price", "nse_open", "bse_open"}},
                prior_revisions=revisions)


def lifecycle_report(db, issue_id, at):
    item = ops.tracked_issue(db, issue_id, at)
    if not item:
        raise LifecycleError("issue_not_found")
    key = item["issue_id"]
    aliases = set(ops.issue_aliases(db, key, at))
    schedule = schedule_at(db, key, at)
    session = bidding_sessions(schedule) if schedule else None
    captures = [(instant(raw), instant(known), source) for owner, raw, source, known in calendar_activity(db)
                if owner in aliases and instant(raw) and instant(raw) <= at
                and (known is None or (instant(known) and instant(known) <= at))]
    discovery = None
    if captures:
        observed, known, source = min(captures, key=lambda row: row[0])
        discovery = dict(observed_at=ops.stamp(observed), ingested_at=ops.stamp(known) if known else None,
                         source=source_label(source), authority="recorded_receipt" if known else "legacy",
                         before_bid_open=bool(known and session and max(known, observed) < session[0]))
    elif history := ops.canonical_calendar_history(db, key, at):
        observed, payload = history[0]
        discovery = dict(observed_at=ops.stamp(observed), ingested_at=None, source=None,
                         authority=payload.get("calendar_authority"), before_bid_open=False)
    schedule_view = None
    if session:
        opens = schedule.get("session_opens") or [ops.stamp(session[0])] + [None] * (len(session[1]) - 1)
        schedule_view = dict(**reference(schedule), revision_ref=decision_digest(dict(issue=key, source=schedule["source"],
                                 revision=schedule["revision"], observed=schedule["observed_at"])),
                             bid_open=ops.stamp(session[0]), sessions=[
            dict(opens_at=ops.stamp(instant(opens[i])) if opens[i] else None, closes_at=ops.stamp(close))
            for i, close in enumerate(session[1])])
    checkpoints = []
    limitations = set()
    for opportunity in issue_expectations(db, item, at):
        job, event, start, end, basis, revision, _ = opportunity
        if start > at:
            continue
        decision = decision_for_opportunity(db, item, job, at, opportunities=[opportunity])
        if basis == "verified" and not decision:
            # Terms arriving after this exclusive window cannot explain the earlier opportunity.
            cutoff = min(at, end - timedelta(microseconds=1))
            if not CORE <= selected_at(db, key, job, cutoff, None).keys():
                limitations.add("missing_terms")
        checkpoints.append(dict(checkpoint=job, event_at=ops.stamp(event), window_start=ops.stamp(start),
            window_end=ops.stamp(end), basis=basis, opportunity_revision_id=revision,
            opportunity_id=opportunity_id(key, job, event),
            reason=checkpoint_reason(basis, decision, end, at),
            decision_id=decision.get("decision_id") if decision else None,
            decision_digest=decision.get("decision_digest") if decision else None,
            cutoff_at=decision.get("cutoff_at") if decision else None))
    quality = []
    allowed = ("job", "last_attempt", "last_success", "attempts", "failures", "result", "last_error",
               "fields_received", "fields_omitted", "last_requests")
    for row in daily_source_quality(db, at=at)["sources"]:
        if row["issue_id"] != key:
            continue
        quality.append(dict({k: row.get(k) for k in allowed}, source=row["source"],
                            fields_carried=sorted(row.get("carried_fields", {}))))
    financials = dated_fields(ops.financial_fields(db, key, at), "INR crore")
    subscriptions = dated_fields(ops.live_subscription_fields(db, key, at), "multiple")
    facts, venue = ops.settlement_state(db, key, at)
    outcome = outcome_report(db, key, at, item, facts, venue)
    limitations.update(outcome["missing"])
    if not schedule_view:
        limitations.add("missing_schedule")
    if not discovery or discovery["ingested_at"] is None:
        limitations.add("unproven_discovery_ingestion")
    limitations.update(cp["reason"] for cp in checkpoints if cp["reason"] != "pending")
    return dict(schema_version=1, as_of=ops.stamp(at),
                issue=dict({k: item.get(k) for k in ("name", "visible", "opening_date", "closing_date")},
                           exchanges=facts.get("exchanges", {}).get("value", item.get("exchanges")),
                           issue_id=key, requested_id=issue_id, status=status(item, at),
                           listing_date=outcome["listing_date"]),
                discovery=discovery, schedule=schedule_view,
                financials=dict(fields=financials, unavailable=sorted(ops.CORE_FINANCIALS - financials.keys())),
                subscriptions=dict(fields=subscriptions, unavailable=sorted(set(ops.SUB_COLS) - subscriptions.keys())),
                milestones=milestone_rows(db, key, at, schedule), checkpoints=sorted(
                    checkpoints, key=lambda cp: (cp["event_at"], cp["checkpoint"])),
                activity=quality, outcome=outcome, limitations=sorted(limitations))
