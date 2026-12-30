"""WAL-aware fictional backup, validation and explicit writer handoff."""
from contextlib import closing, contextmanager
from base64 import b64encode
from .observation_time import IST
import hashlib
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile

from .hosting_files import read_control, save_control, checked, lock, safe, sync_dir, write_json
from .publication import PublicationError, cutoff, digest, encode, load, stamp

GENERATION = re.compile(r"[a-f0-9]{64}")
COMPANIONS = ("ledger.csv", "manual.json")


def read_db(path):
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def hash_file(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def inventory(db):
    return [dict(kind=kind, name=name, table=table, sql=sql,
                 **(dict(columns=db.execute("SELECT * FROM pragma_table_info(?)", (name,)).fetchall(),
                         foreign_keys=db.execute("SELECT * FROM pragma_foreign_key_list(?)", (name,)).fetchall(),
                         indexes=db.execute("SELECT * FROM pragma_index_list(?)", (name,)).fetchall())
                    if kind == "table" else {}))
            for kind, name, table, sql in db.execute(
                "SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name")]


def sqlite_value(value):
    if isinstance(value, bytes):
        return "blob", b64encode(value).decode("ascii")
    if isinstance(value, float):
        return "real", value.hex()
    return type(value).__name__, str(value)


def db_evidence(path):
    with closing(read_db(path)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():
            raise PublicationError("integrity_failed")
        db.execute("SELECT id,data,observed_at,active FROM ipos LIMIT 0")
        schema = inventory(db)
        counts = {row["name"]: db.execute('SELECT count(*) FROM "' + row["name"].replace('"', '""') + '"').fetchone()[0]
                  for row in schema if row["kind"] == "table"}
        anchors = {}
        for table in counts:
            quoted = '"' + table.replace('"', '""') + '"'
            rows = sorted(tuple(sqlite_value(value) for value in row)
                          for row in db.execute("SELECT * FROM " + quoted))
            anchors[table] = digest(encode(rows))
        return dict(schema=digest(encode(schema)), counts=counts, anchors=anchors)


def verify(directory, expected=None, *, legacy=False):
    """Verify a sealed copy, binding every stage to the requested generation."""
    try:
        m = load(safe(directory, "manifest.json"))
        version = m["schema_version"]
        if type(version) is not int or not (version == 2 or legacy and version == 1):
            raise ValueError
        fields = {"schema_version", "kind", "trigger", "generation", "application_revision",
                  "files", "companion_excluded", "validation", "cutoff_at", "completed_at", "evidence"}
        if version == 2:
            fields.add("sequence")
            if type(m["sequence"]) is not int or m["sequence"] < 1:
                raise ValueError
        if (set(m) != fields or m["validation"] != "passed" or m["kind"] not in ("important", "daily")
                or m["application_revision"] != f"phase4-v{version}"):
            raise ValueError
        gen = m["generation"]
        if expected is None and GENERATION.fullmatch(directory.name):
            expected = directory.name
        if expected is not None and gen != expected:
            raise ValueError
        covered = fields - {"generation"} if version == 2 else {"kind", "trigger", "files", "evidence"}
        if digest(encode({k: m[k] for k in covered})) != gen:
            raise ValueError
        point, completed = (cutoff(m[k]) for k in ("cutoff_at", "completed_at"))
        if (point > completed or stamp(point) != m["cutoff_at"] or stamp(completed) != m["completed_at"]
                or (m["kind"] == "daily" and m["trigger"] != point.astimezone(IST).date().isoformat())
                or (m["kind"] == "important" and not GENERATION.fullmatch(m["trigger"]))):
            raise ValueError
        files = set(m["files"])
        if (not {"ipo.db"} <= files <= {"ipo.db", *COMPANIONS}
                or m["companion_excluded"] != sorted(set(COMPANIONS) - files)
                or {f.name for f in directory.iterdir()} != files | {"manifest.json"}):
            raise ValueError
        for name, item in m["files"].items():
            file = safe(directory, name)
            if (not file.is_file() or set(item) != {"bytes", "sha256"} or type(item["bytes"]) is not int
                    or file.stat().st_size != item["bytes"] or hash_file(file) != item["sha256"]):
                raise ValueError
        if encode(db_evidence(safe(directory, "ipo.db"))) != encode(m["evidence"]):
            raise ValueError
        return m
    except (ValueError, TypeError, KeyError, AttributeError, OSError, sqlite3.Error):
        raise PublicationError("invalid_backup") from None


def generations(root):
    result = []
    for child in safe(root, "backup").iterdir():
        if GENERATION.fullmatch(child.name) and not child.is_symlink() and child.is_dir():
            try:
                result.append(verify(child, child.name))
            except PublicationError:
                continue
    return sorted(result, key=lambda v: (cutoff(v["completed_at"]), v["sequence"]))


def warnings(root):
    path = safe(root, "private", "backup-status.json")
    return load(path) if path.exists() else {}


def warn(root, identity, at, failure=None):
    path = safe(root, "private", "backup-status.json")
    items = warnings(root)
    if failure:
        items[identity] = dict(at=stamp(at), failure=failure, kind=identity.split(":")[0])
    else:
        items.pop(identity, None)
    write_json(path, items, path.parent)


def prune(root, items):
    for kind, limit in (("daily", 7), ("important", 2)):
        for old in [m for m in items if m["kind"] == kind][:-limit]:
            path = safe(root, "backup", old["generation"])
            verify(path, old["generation"])
            shutil.rmtree(path)
    sync_dir(safe(root, "backup"))


RESERVED = {"operational", "publication", "private", "backup", "restore"}


def writer_state(root):
    state = read_control(safe(root, "private", "writer.json"))
    try:
        path = db_path(root, state["owner"])
        if (state["version"] == 2 and type(state["epoch"]) is int and state["epoch"] >= 1
                and state["location"] == str(path.relative_to(root)) and cutoff(state["activated_at"])
                and ((state["owner"] == "operational" and state["epoch"] == 1 and state["generation"] is None)
                     or (state["owner"] != "operational" and state["epoch"] > 1
                         and GENERATION.fullmatch(state["generation"])))):
            return state
    except (KeyError, TypeError, ValueError):
        pass
    raise PublicationError("invalid_authority")


def authority(root):
    state = writer_state(root)
    return {k: state[k] for k in ("owner", "epoch")}


def check_store(path, *, full=False):
    if not path.is_file() or not path.stat().st_size:
        raise PublicationError("missing_store")
    try:
        with closing(read_db(path)) as db:
            db.execute("SELECT id,data,observed_at,active FROM ipos LIMIT 0")
            db.execute("SELECT id,kind,ingested_at,payload FROM collection_evidence LIMIT 0")
            db.execute("SELECT revision,listing_date FROM listing_outcomes LIMIT 0")
            if full and (db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]
                         or db.execute("PRAGMA foreign_key_check").fetchone()):
                raise PublicationError("invalid_store")
    except sqlite3.Error:
        raise PublicationError("invalid_store") from None


def db_path(root, owner):
    if owner == "operational":
        return safe(root, "operational", "ipo.db")
    if owner not in RESERVED and re.fullmatch(r"[a-z][a-z0-9-]{0,39}", owner):
        return safe(root, "restore", owner, "ipo.db")
    raise PublicationError("unsafe_directory")


@contextmanager
def writer(root, owner, epoch):
    root = checked(root)
    with lock(safe(root, "private", "writer.lock")):
        if authority(root) != {"owner": owner, "epoch": epoch}:
            raise PublicationError("writer_fenced")
        path = db_path(root, owner)
        check_store(path)
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            yield db


def backup(root, at, *, kind="daily", trigger=None, include=(), budget=None, hook=lambda _: None):
    root = checked(root)
    if kind not in ("daily", "important") or any(k not in COMPANIONS for k in include):
        raise PublicationError("invalid_backup_request")
    if kind == "daily":
        trigger = at.astimezone(IST).date().isoformat()
    elif not isinstance(trigger, str) or not GENERATION.fullmatch(trigger):
        raise PublicationError("invalid_backup_request")
    identity = kind + ":" + trigger
    with lock(safe(root, "private", "writer.lock")), lock(safe(root, "private", "backup.lock")):
        old = generations(root)
        if found := next((v for v in reversed(old) if v["kind"] == kind and v["trigger"] == trigger
                          and set(include) <= v["files"].keys()), None):
            result = dict(status="unchanged", generation=found["generation"], cutoff_at=found["cutoff_at"])
            try:
                prune(root, old)
                verify(safe(root, "backup", found["generation"]), found["generation"])
                warn(root, identity, at)
            except (OSError, ValueError):
                verify(safe(root, "backup", found["generation"]), found["generation"])
                warn(root, identity, at, "retention_failed")
                result["warning"] = "retention_failed"
            return result
        counter = safe(root, "private", "backup-sequence.json")
        last = read_control(counter) if counter.exists() else None
        if ((last and at < cutoff(last["at"])) or (old and at < cutoff(old[-1]["completed_at"]))):
            raise PublicationError("backdated_backup")
        sequence = max(last["sequence"] if last else 0, max((v["sequence"] for v in old), default=0)) + 1
        from .hosting_budget import dispatch
        parent = safe(root, "backup")
        source = db_path(root, authority(root)["owner"])
        try:
            with dispatch(budget, identity, at):
                with tempfile.TemporaryDirectory(dir=parent) as work:
                    stage = Path(work) / "copy"
                    stage.mkdir(mode=0o700)
                    target = stage / "ipo.db"
                    with closing(read_db(source)) as original, closing(sqlite3.connect(target)) as copy:
                        original.backup(copy)
                        copy.execute("PRAGMA journal_mode=DELETE")
                    hook("after_database")
                    for name in include:
                        companion = safe(root, "private", name)
                        before = hash_file(companion)
                        shutil.copyfile(companion, stage / name)
                        if before != hash_file(companion) or before != hash_file(stage / name):
                            raise PublicationError("companion_changed")
                    evidence = db_evidence(target)
                    files = {p.name: dict(bytes=p.stat().st_size, sha256=hash_file(p)) for p in stage.iterdir()}
                    fields = dict(kind=kind, trigger=trigger, files=files, evidence=evidence)
                    manifest = dict(**fields, schema_version=2, sequence=sequence, validation="passed",
                                    application_revision="phase4-v2", cutoff_at=stamp(at), completed_at=stamp(at),
                                    companion_excluded=sorted(set(COMPANIONS) - set(include)))
                    generation = manifest["generation"] = digest(encode(manifest))
                    for path in stage.iterdir():
                        with path.open("rb") as file:
                            os.fsync(file.fileno())
                    write_json(stage / "manifest.json", manifest, stage)
                    verify(stage, generation)
                    hook("before_backup_commit")
                    save_control(counter, dict(sequence=sequence, at=stamp(at)))
                    if safe(parent, generation).exists():
                        raise PublicationError("generation_collision")
                    os.rename(stage, safe(parent, generation))
                    sync_dir(parent)
                hook("after_backup_commit")
                verify(safe(parent, generation), generation)
                result = dict(status="backed_up", generation=generation, cutoff_at=manifest["cutoff_at"])
                try:
                    prune(root, generations(root))
                    warn(root, identity, at)
                except (OSError, ValueError):
                    result["warning"] = "retention_failed"
                    warn(root, identity, at, result["warning"])
                verify(safe(parent, generation), generation)
                return result
        except (OSError, ValueError, sqlite3.Error) as exc:
            try:
                warn(root, identity, at, "budget_denied" if str(exc) == "budget_denied" else "backup_failed")
            except OSError:
                pass
            raise


def restore(root, generation, destination, *, handoff=False, recover_lost=False, hook=lambda _: None):
    root = checked(root)
    if destination.casefold() in RESERVED or not GENERATION.fullmatch(generation) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", destination):
        raise PublicationError("unsafe_directory")
    original = safe(root, "backup", generation)
    parent = safe(root, "restore")
    target = safe(parent, destination)
    with lock(safe(root, "private", "writer.lock")), lock(safe(root, "private", "backup.lock")):
        legacy = not (handoff or recover_lost)
        manifest = verify(original, generation, legacy=legacy)
        old = authority(root)
        handoff = handoff or recover_lost
        pending = safe(root, "private", "handoff.json")
        if old["owner"] == destination:
            check_store(db_path(root, destination), full=True)
            if (handoff and writer_state(root)["generation"] == generation
                    and load(safe(target, "manifest.json")) == manifest):
                pending.unlink(missing_ok=True)
                return dict(status="unchanged", generation=generation)
            raise PublicationError("unsafe_directory")
        active = db_path(root, old["owner"])
        if recover_lost and active.exists():
            raise PublicationError("authoritative_store_present")
        if handoff and not recover_lost and db_evidence(active) != manifest["evidence"]:
            raise PublicationError("source_changed_since_backup")
        if handoff:
            save_control(pending, dict(previous=old, destination=destination, generation=generation))
        if target.exists():
            if verify(target, generation, legacy=legacy)["generation"] != generation:
                raise PublicationError("unsafe_directory")
            if handoff:
                commit_handoff(root, pending, hook)
            return dict(status="unchanged", generation=generation)
        with tempfile.TemporaryDirectory(dir=parent) as work:
            stage = Path(work) / "copy"
            stage.mkdir(mode=0o700)
            for file in sorted({*manifest["files"], "manifest.json"}):
                shutil.copyfile(safe(original, file), stage / file)
                with (stage / file).open("rb") as stream:
                    os.fsync(stream.fileno())
            verify(stage, generation, legacy=legacy)
            sync_dir(stage)
            hook("before_restore_commit")
            os.rename(stage, target)
            sync_dir(parent)
        hook("after_restore_commit")
        verify(target, generation, legacy=legacy)
        if handoff:
            commit_handoff(root, pending, hook)
        return dict(status="restored", generation=generation, cutoff_at=manifest["cutoff_at"] if manifest["schema_version"] == 2 else None)


def commit_handoff(root, pending, hook):
    from datetime import datetime, timezone
    transition = read_control(pending)
    previous, destination, generation = (transition[k] for k in ("previous", "destination", "generation"))
    path = db_path(root, destination)
    if path != safe(root, "restore", destination, "ipo.db") or authority(root) != previous:
        raise PublicationError("writer_fenced")
    hook("before_authority")
    verify(path.parent, generation)
    check_store(path, full=True)
    state = dict(version=2, owner=destination, epoch=previous["epoch"] + 1, generation=generation,
                 location=str(path.relative_to(root)), activated_at=stamp(datetime.now(timezone.utc)))
    save_control(safe(root, "private", "writer.json"), state)
    hook("after_authority")
    if writer_state(root) != state:
        raise PublicationError("invalid_authority")
    check_store(path, full=True)
    pending.unlink(missing_ok=True)
    sync_dir(pending.parent)
