"""Atomic single-document publisher and independent static read utilities."""
from datetime import datetime, time, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from zoneinfo import ZoneInfo

from .hosting_files import checked, lock, replace, safe, sync_dir, write_json
from .publication import PublicationError, cutoff, digest, encode, load, policy, validate

IST = ZoneInfo("Asia/Kolkata")


def inspect(doc, at):
    validate(doc)
    local = at.astimezone(IST)
    boundary = datetime.combine(local.date(), time(7, 30), IST)
    if local < boundary:
        boundary -= timedelta(days=1)
    known = doc["freshness"]["calendar_full_at"]
    full_for_period = bool(known and cutoff(known) >= boundary.replace(minute=0))
    calendar = ("partial" if doc["freshness"]["calendar_attempt_result"] == "partial"
                else "fresh" if full_for_period else "stale")
    subs = {}
    for issue in doc["issues"]:
        schedule = issue["schedule"]
        if schedule and any(s["opens_at"] and cutoff(s["opens_at"]) <= at < cutoff(s["closes_at"])
                            for s in schedule["sessions"]):
            subs[issue["issue_id"]] = sorted(k for k, v in issue["subscriptions"].items()
                                            if v["observed_at"] and at - cutoff(v["observed_at"]) >= timedelta(minutes=45))
    return dict(schema_version=1, revision_id=doc["revision_id"], as_of=doc["as_of"], published_at=doc["published_at"],
                calendar=calendar, calendar_overdue=not full_for_period,
                stale_subscription_fields=subs, issue_count=len(doc["issues"]))


def paths(root):
    return (safe(root, "publication", "current.json"), safe(root, "private", "current-meta.json"),
            safe(root, "private", "previous.json"), safe(root, "private"))


def publish(root, at, published, rules, builder=None, *, budget=None, hook=lambda _: None):
    root, rules = checked(root), policy(rules)
    if builder is None:
        from .publication_projection import build
        builder = build
    current, meta, previous, private = paths(root)
    fingerprint = digest(encode(rules))
    with lock(safe(root, "private", "publication.lock")), lock(safe(root, "private", "writer.lock")):
        try:
            old = validate(load(current)) if current.exists() else None
        except (ValueError, UnicodeError):
            old = None
        recorded = load(meta) if meta.exists() else {}
        matches = old and recorded.get("revision_id") == old["revision_id"]
        old_floor = max((cutoff(v) for v in (recorded.get("watermark"), old["as_of"] if old else None) if v),
                        default=None)
        if recorded.get("policy") != fingerprint and current.exists():
            # Rights changed or the preceding switch never finalized. Remove
            # serving eligibility before attempting a rebuild.
            current.unlink()
            sync_dir(current.parent)
            old = None
        if previous.exists():
            try:
                prior = load(previous)
                usable = prior["policy"] == fingerprint and published < cutoff(prior["expires_at"])
            except (ValueError, KeyError, TypeError):
                usable = False
            if not usable:
                previous.unlink()
                sync_dir(private)
        if old_floor and at < old_floor:
            raise PublicationError("newer_revision_exists")
        reservation = f"publish:{published.isoformat()}:{fingerprint}"
        if budget and not budget[0].reserve(reservation, *budget[1:], at, optional=True)["reserved"]:
            raise PublicationError("budget_denied")
        try:
            hook("before_validation")
            from .hosting_recovery import authority, db_path
            candidate = validate(builder(db_path(root, authority(root)["owner"]), at, published, rules))
            if cutoff(candidate["as_of"]) != at:
                raise PublicationError("invalid_cutoff")
            if matches and old and old["revision_id"] == candidate["revision_id"]:
                write_json(meta, dict(recorded, watermark=at.isoformat()), private)
                return dict(status="unchanged", revision_id=old["revision_id"])
            if old and matches:
                write_json(previous, dict(policy=fingerprint,
                                          expires_at=(published + timedelta(hours=24)).isoformat(), document=old),
                           private)
            hook("before_switch")
            replace(current, encode(candidate), private)
            hook("after_switch")
            validate(load(current))
            write_json(meta, dict(revision_id=candidate["revision_id"], policy=fingerprint,
                                  watermark=at.isoformat()), private)
            return dict(status="published", revision_id=candidate["revision_id"])
        finally:
            if budget:
                budget[0].settle(reservation, dispatched=True)


def rollback(root, revision, rules, at):
    root, rules = checked(root), policy(rules)
    current, meta, previous, private = paths(root)
    fingerprint = digest(encode(rules))
    with lock(safe(root, "private", "publication.lock")):
        recorded = load(meta) if meta.exists() else {}
        if recorded.get("policy") != fingerprint and current.exists():
            current.unlink()
            sync_dir(current.parent)
        prior = load(previous) if previous.exists() else {}
        if (not prior or prior["policy"] != fingerprint or cutoff(prior["expires_at"]) <= at
                or prior["document"]["revision_id"] != revision):
            raise PublicationError("rollback_unavailable")
        doc = validate(prior["document"])
        replace(current, encode(doc), private)
        write_json(meta, dict(revision_id=revision, policy=fingerprint,
                              watermark=recorded["watermark"]), private)
    return dict(status="rolled_back", revision_id=revision)


def response(path, method, target, etag=None):
    base = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if method not in {"GET", "HEAD"}:
        return HTTPStatus.METHOD_NOT_ALLOWED, dict(base, Allow="GET, HEAD"), b""
    if target != "/current.json":
        return HTTPStatus.NOT_FOUND, base, b""
    try:
        body = path.read_bytes()
        import json
        validate(json.loads(body))
    except (OSError, ValueError, UnicodeError):
        return HTTPStatus.SERVICE_UNAVAILABLE, base, b""
    tag = '"' + digest(body) + '"'
    headers = dict(base, ETag=tag)
    if etag == tag:
        return HTTPStatus.NOT_MODIFIED, headers, b""
    headers.update({"Content-Type": "application/json; charset=utf-8", "Content-Length": str(len(body))})
    return HTTPStatus.OK, headers, body if method == "GET" else b""


def handler(path):
    class StaticHandler(BaseHTTPRequestHandler):
        def serve(self):
            code, headers, body = response(path, self.command, self.path, self.headers.get("If-None-Match"))
            self.send_response(code)
            for name, value in headers.items():
                self.send_header(name, value)
            self.end_headers()
            if body:
                self.wfile.write(body)

        do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = serve

        def log_message(self, *args):
            return
    return StaticHandler
