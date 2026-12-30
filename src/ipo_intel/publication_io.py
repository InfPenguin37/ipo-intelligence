"""Atomic single-document publisher and independent static read utilities."""
from datetime import datetime, time, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from zoneinfo import ZoneInfo

from .hosting_files import checked, lock, replace, safe, read_control, save_control, sync_dir, write_json
from .publication import PublicationError, cutoff, decode, stamp, digest, encode, load, policy, validate

IST = ZoneInfo("Asia/Kolkata")


def inspect(doc, at):
    validate(doc)
    activation = doc.get("activated_at")
    if cutoff(activation or doc["published_at"]) > at:
        return dict(schema_version=1, availability="unavailable", reason="outside_cutoff")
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
    return dict(schema_version=1, availability="available", activated_at=activation,
                activation_verified=bool(activation), revision_id=doc["revision_id"], as_of=doc["as_of"], published_at=doc["published_at"],
                calendar=calendar, calendar_overdue=not full_for_period,
                stale_subscription_fields=subs, issue_count=len(doc["issues"]))


def paths(root):
    return (safe(root, "publication", "current.json"), safe(root, "private", "current-meta.json"),
            safe(root, "private", "previous.json"), safe(root, "private"))


def remove(path):
    if path.exists():
        path.unlink()
        sync_dir(path.parent)


def fingerprint(rules):
    return digest(encode({k: v for k, v in rules.items() if k != "epoch"}))


def activation_floor(state):
    # Older control files keep this clock only inside the active entry.
    return state.get("activation_floor") or (state["active"] or {}).get("activated_at")


def reconcile(current, meta, previous, private):
    """Resolve the durable intent by the installed bytes, even after os._exit."""
    try:
        state = read_control(meta)
        raw = current.read_bytes() if current.exists() else None
        installed = digest(raw) if raw is not None else None
        pending = state.pop("pending", None)
        if pending:
            target = pending["state"]
            if not target["active"] or installed == target["active"]["digest"]:
                if not target["active"]:
                    remove(current)
                if pending["previous"]:
                    write_json(previous, pending["previous"], private)
                else:
                    remove(previous)
                state = target
            elif not state["active"] or installed != state["active"]["digest"]:
                # Neither set of bytes proves what was last served. Keep both
                # ordering fences from the intent, but no rollback eligibility.
                remove(current)
                remove(previous)
                state = dict(target, active=None, activation_floor=activation_floor(target))
            save_control(meta, state)
        if installed and state["active"] and installed == state["active"]["digest"]:
            return state, validate(decode(raw))
        if current.exists():
            remove(current)
        return state, None
    except (ValueError, TypeError, KeyError, AttributeError):
        remove(current)
        raise PublicationError("invalid_control_state") from None


def switch(paths_, state, target, candidate, prior, hook):
    current, meta, previous, private = paths_
    save_control(meta, dict(state, pending=dict(state=target, previous=prior)))
    if candidate is None:
        remove(current)
        hook("after_withdrawal")
    else:
        hook("after_intent")
        hook("before_switch")
        replace(current, encode(candidate), private)
        hook("after_switch")
        if digest(current.read_bytes()) != target["active"]["digest"]:
            remove(current)
            raise PublicationError("installation_failed")
        validate(load(current))
        hook("after_verification")
    hook("before_finalize")
    final, _ = reconcile(*paths_)
    if final != target:
        raise PublicationError("installation_failed")
    hook("after_finalize")


def covers(allowed, required):
    return (set(required["issues"]) <= set(allowed["issues"]) and
            all(source in allowed["sources"]
                and rule["label"] == allowed["sources"][source]["label"]
                and set(rule["categories"]) <= set(allowed["sources"][source]["categories"])
                for source, rule in required["sources"].items()))


def prepare(paths_, rules, when, hook, *, reverting=False):
    current, meta, previous, private = paths_
    state, old = reconcile(*paths_)
    active = state["rules"]
    rules = policy(rules)
    if active and rules["epoch"] < active["epoch"]:
        raise PublicationError("stale_policy")
    changed = active and fingerprint(active) != fingerprint(rules)
    if changed or state.get("blocked"):
        conflict = rules["epoch"] == active["epoch"]
        # Rollback accepts restrictions only. A mixed grant/withdrawal must
        # remove serving eligibility until a later explicit publication.
        if reverting and not covers(active, rules):
            conflict = True
        denied = dict(rules=rules, active=None, watermark=state["watermark"], blocked=conflict,
                      activation_floor=activation_floor(state))
        if not conflict and not reverting and covers(rules, active):
            # Existing bytes remain permitted while a wider build is attempted.
            denied["active"] = state["active"]
            save_control(meta, denied)
            remove(previous)
            return denied, old, None
        switch(paths_, state, denied, None, None, hook)
        if conflict:
            raise PublicationError("policy_epoch_conflict")
        if reverting:
            raise PublicationError("rollback_unavailable")
        state, old = denied, None
    elif active != rules:
        state["rules"] = rules
        save_control(meta, state)
    prior = None
    if previous.exists():
        try:
            saved = load(previous)
            if (saved["policy"] == fingerprint(rules) and when < cutoff(saved["expires_at"])
                    and saved["checksum"] == digest(encode({k:v for k,v in saved.items() if k != "checksum"}))):
                validate(saved["document"])
                prior = saved
        except (ValueError, TypeError, KeyError):
            pass
        if not prior:
            remove(previous)
    return state, old, prior


def installed(state, doc, when, floor):
    return dict(rules=state["rules"], watermark=stamp(floor),
                active=dict(revision_id=doc["revision_id"], digest=digest(encode(doc)), activated_at=stamp(when)))


def publish(root, at, published, rules, builder=None, *, budget=None, hook=lambda _: None):
    from .hosting_recovery import authority, db_path, check_store
    from .publication_projection import build
    root = checked(root)
    files = paths(root)
    _, meta, _, private = files
    with lock(safe(private, "publication.lock")), lock(safe(private, "writer.lock")):
        state, old, _ = prepare(files, rules, published, hook)
        floor = activation_floor(state)
        if ((state["watermark"] and at < cutoff(state["watermark"]))
                or (floor and published < cutoff(floor))):
            raise PublicationError("newer_revision_exists")
        hook("before_validation")
        src = db_path(root, authority(root)["owner"])
        check_store(src)
        candidate = validate(build(src, at, published, state["rules"]))
        if builder and validate(builder(src, at, published, state["rules"])) != candidate:
            raise PublicationError("stale_candidate")
        if old and old["revision_id"] == candidate["revision_id"]:
            save_control(meta, dict(state, watermark=stamp(at)))
            return dict(status="unchanged", revision_id=old["revision_id"])
        prior = None
        if old:
            prior = dict(policy=fingerprint(state["rules"]), expires_at=stamp(published + timedelta(hours=24)),
                         document=old)
            prior["checksum"] = digest(encode(prior))
        reservation = "publish:" + candidate["revision_id"]
        from .hosting_budget import dispatch
        with dispatch(budget, reservation, published, optional=True):
            switch(files, state, installed(state, candidate, published, at), candidate, prior, hook)
        return dict(status="published", revision_id=candidate["revision_id"])


def rollback(root, revision, rules, at, *, hook=lambda _: None):
    files = paths(checked(root))
    private = files[-1]
    with lock(safe(private, "publication.lock")), lock(safe(private, "writer.lock")):
        state, _, prior = prepare(files, rules, at, hook, reverting=True)
        floor = activation_floor(state)
        if (not prior or prior["document"]["revision_id"] != revision or at < cutoff(state["watermark"])
                or (floor and at < cutoff(floor))):
            raise PublicationError("rollback_unavailable")
        doc = prior["document"]
        if doc["schema_version"] == 2:
            doc = validate(dict(doc, activated_at=stamp(at)))
        switch(files, state, installed(state, doc, at, cutoff(state["watermark"])), doc, None, hook)
    return dict(status="rolled_back", revision_id=revision)


def response(path, method, target, etag=None):
    base = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if method not in {"GET", "HEAD"}:
        return HTTPStatus.METHOD_NOT_ALLOWED, dict(base, Allow="GET, HEAD"), b""
    if target != "/current.json":
        return HTTPStatus.NOT_FOUND, base, b""
    try:
        body = path.read_bytes()
        validate(decode(body))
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
