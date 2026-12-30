"""Project a single SQLite snapshot using existing observation selectors."""
from contextlib import closing

from . import calendar, operations as ops
from .checkpoints import bidding_sessions, instant
from .collection_evidence import schedule_at
from .lifecycle import milestone_rows
from .publication import (CALENDAR_FIELDS, FINANCIALS, SUBSCRIPTIONS, WITHHELD, PublicationError, digest, encode,
                          label_for, policy, project_fields, semantic, stamp, summarize, validate)
from .store import Store
from .venues import public_venues


def calendar_metadata(db, at, rules):
    from .observation_jobs import dated_attempts

    allowed = [(when, success, message) for when, success, message, source in
               dated_attempts(db, "calendar", "", at) if label_for(rules, source, "calendar")]
    latest = allowed[-1] if allowed else None
    return dict(calendar_full_at=next((when for when, success, message in reversed(allowed)
                                       if success and not message), None),
                calendar_attempt_at=latest[0] if latest else None,
                calendar_attempt_result=("partial" if latest[2] else "complete")
                if latest and latest[1] else ("failed" if latest else None))


def calendar_fields(db, key, at, rules):
    fields = {}
    ops.canonical_calendar_history(db, key, at, provenance=fields)
    latest = max((v[:2] for v in fields.values()), default=None)
    return {name: (value, dict(source=label, observed_at=stamp(when), ingested_at=stamp(known),
                               carried=(when, seq) < latest))
            for name, (when, seq, source, known, value) in fields.items()
            if known and (label := label_for(rules, source, "calendar"))}


def outcome_view(db, key, listing, at, rules, facts, venue):
    row, state = ops.settlement_at(db, key, at)
    receipts = {}
    raw = {}
    for name, field in (("final_issue_price", "final_issue_price"),
                        ("listing_open_price", f"{venue.lower()}_open" if venue else None)):
        if fact := facts.get(field):
            raw[name] = fact
            if label := label_for(rules, fact["source"], "outcome"):
                receipts[name] = dict(value=fact["value"], unit="INR/share", observed_at=fact["observed_at"],
                                      source=label, availability="available", carried=fact["carried"])
    issue = receipts.get("final_issue_price", {}).get("value")
    opening = receipts.get("listing_open_price", {}).get("value")
    verified = bool(row and venue and len(receipts) == 2 and
                    all(label_for(rules, fact["source"], "gain") for fact in raw.values()))
    listing = facts.get("listing_date", {}).get("value", listing)
    if facts.get("listing_date") and not label_for(rules, facts["listing_date"]["source"], "outcome"):
        listing = None
    if verified and not listing:
        verified = False
    if verified:
        gain = opening - issue
        reason = None if issue else "undefined_percentage"
    else:
        gain = None
        if row or len(raw) != len(receipts):
            reason = "rights_withheld"
        elif not listing:
            reason = "missing_listing_date"
        elif listing > at.astimezone(calendar.IST).date().isoformat():
            reason = "not_due"
        elif not venue:
            reason = "unconfirmed_venue"
        elif opening is None:
            reason = f"missing_{venue.lower()}_open"
        elif issue is None:
            reason = "missing_final_issue_price"
        else:
            reason = state
    return dict(status="verified" if verified else "invalid_latest_outcome"
                if state == "invalid_latest_outcome" else "outcome_pending",
                reason=reason, listing_date=listing, listing_open_exchange=venue,
                final_issue_price=issue, listing_open_price=opening, listing_open_gain_rupees=gain,
                listing_open_gain_pct=gain / issue * 100 if verified and issue else None,
                verified_at=stamp(instant(row[0])) if verified else None,
                revision=digest(encode([key, row[2], row[0]])) if verified else None, field_receipts=receipts)


def schedule_view(schedule, rules):
    sessions = bidding_sessions(schedule) if schedule else None
    label = label_for(rules, schedule["source"], "schedule") if sessions else None
    if not label:
        return None
    opening, closes = sessions
    opens = schedule.get("session_opens") or [stamp(opening)] + [None] * (len(closes) - 1)
    return dict(source=label, observed_at=stamp(instant(schedule["observed_at"])),
                sessions=[dict(opens_at=stamp(instant(o)) if o else None, closes_at=stamp(c))
                          for o, c in zip(opens, closes)])


def milestones(db, key, at, schedule, rules):
    rows = milestone_rows(db, key, at, schedule, source_reference=lambda source: source, capture=True)
    events = {}
    for row in sorted(rows, key=lambda r: (r["observed_at"], r["_capture"])):
        if row["applicable"]:
            fields = events.setdefault(row["event_at"], {})
            for field in row["values"]:
                fields[field] = row
    result = []
    for event, selected in sorted(events.items()):
        fields, roles = {}, set()
        latest = max((row["observed_at"], row["_capture"]) for row in selected.values())
        for name, row in selected.items():
            if label := label_for(rules, row["source"], "milestone"):
                fields[name] = dict(value=row["values"][name], unit="multiple", source=label,
                                    availability="available", carried=(row["observed_at"], row["_capture"]) != latest,
                                    **{k: row[k] for k in ("observed_at", "published_at", "ingested_at")})
                roles.update(row["applicable_roles"])
        if fields:
            result.append(dict(event_at=event, roles=sorted(roles), fields=fields))
    return result


def field_clock(db, key, job, at):
    aliases = ops.issue_aliases(db, key, at)
    import json
    # A later partial response may share the earlier observation clock.
    captures = ((instant(raw), seq, fields) for alias in aliases for seq, raw, known, fields in db.execute(
        "SELECT id,observed_at,ingested_at,fields FROM detail_receipts WHERE issue_id=? AND job=?", (alias, job))
        if instant(raw) and instant(known) and max(instant(raw), instant(known)) <= at)
    when, _, fields = max(captures, default=(None, None, "[]"))
    return when, set(json.loads(fields))


def project(db, at, published, rules):
    rules = policy(rules)
    allowed_ids = set(rules["issues"])
    issues = []
    for item in ops.tracked_issues(db, at):
        key = item["issue_id"]
        if key not in allowed_ids:
            continue
        fields = calendar_fields(db, key, at, rules)

        def approved(name):
            row = fields.get(name)
            return row[0] if row else None

        if not approved("name"):
            continue
        scoped = {name: approved(name) for name in ("opening_date", "closing_date", "listing_date", "source_status")}
        exchanges = approved("exchanges") or ""
        receipts = {k: row[1] for k, row in fields.items() if k in CALENDAR_FIELDS}
        facts, venue = ops.settlement_state(db, key, at, capture=True)
        latest = max((v["_capture"] for v in facts.values() if "_capture" in v), default=None)
        for fact in facts.values():
            fact["carried"] = fact.get("_capture") != latest
        for name in ("listing_date", "exchanges"):
            fact = facts.get(name)
            if not fact or (name == "exchanges" and "_capture" not in fact):
                continue
            # A frozen calendar benchmark in a previous settlement points
            # back to its original calendar receipt, not an operator source.
            if (name == "exchanges" and fact["source"] == "Calendar" and fact["_capture"][1] == 0
                    and name in receipts and receipts[name]["observed_at"] == fact["observed_at"]
                    and approved(name) == fact["value"]):
                continue
            receipts.pop(name, None)
            label = label_for(rules, fact["source"], "outcome")
            if name == "exchanges":
                exchanges = fact["value"] if label else ""
            if label:
                receipts[name] = dict(source=label, observed_at=fact["observed_at"],
                                      ingested_at=fact.get("ingested_at"), carried=fact["carried"])
        if venue != ops.benchmark(exchanges):
            venue = None
        outcome = outcome_view(db, key, scoped["listing_date"], at, rules, facts, venue)
        if outcome["status"] == "verified":
            scoped["source_status"] = "listed"
        schedule = schedule_at(db, key, at)
        public_schedule = schedule_view(schedule, rules)
        figures = project_fields(ops.financial_fields(db, key, at), FINANCIALS, "financial",
                                 rules, field_clock(db, key, "financials", at))
        withheld = any(v["availability"] == "rights_withheld" for v in figures.values())
        issues.append(dict(issue_id=key, name=approved("name"), visible=item["visible"],
                           status=calendar.status(scoped, at), opening_date=scoped["opening_date"],
                           closing_date=scoped["closing_date"], listing_date=outcome["listing_date"],
                           exchanges=public_venues(exchanges),
                           price_band_low=approved("price_band_low"), price_band_high=approved("price_band_high"),
                           issue_size_cr=approved("issue_size_cr"), calendar_source=receipts["name"]["source"],
                           calendar_receipts=receipts,
                           financials=figures,
                           subscriptions=project_fields(ops.live_subscription_fields(db, key, at), SUBSCRIPTIONS,
                                                        "subscription", rules, field_clock(db, key, "subscriptions", at)),
                           schedule=public_schedule, milestones=milestones(db, key, at, schedule, rules)
                           if public_schedule else [], outcome=outcome,
                           data_quality=[] if withheld or ops.financial_statement_complete(db, key, at)
                           else ["financial_statement_incomplete"]))
    issues.sort(key=lambda i: i["issue_id"])
    doc = dict(schema_version=2, activated_at=stamp(published), as_of=stamp(at), published_at=stamp(published), timezone="Asia/Kolkata",
               currency="INR", kind="synthetic", freshness=calendar_metadata(db, at, rules), issues=issues,
               forecasts=WITHHELD, accuracy=WITHHELD, results=summarize(issues, at),
               attribution=sorted({r["label"] for r in rules["sources"].values() if r["categories"]}))
    doc["revision_id"] = digest(encode(semantic(doc)))
    return validate(doc)


def build(src, at, published, rules):
    if not src.is_file():
        raise PublicationError("missing_store")
    with closing(Store.read_snapshot(src).con) as db:
        return project(db, at, published, rules)
