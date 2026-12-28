"""WAL-aware fictional backup, validation and explicit writer handoff."""
from contextlib import closing, contextmanager
from base64 import b64encode
from datetime import timedelta
import hashlib
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile

from .hosting_files import checked, lock, safe, sync_dir, write_json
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


def verify(directory):
    manifest = load(safe(directory, "manifest.json"))
    if (not isinstance(manifest, dict) or manifest.get("schema_version") != 1
            or not GENERATION.fullmatch(manifest.get("generation", ""))
            or manifest.get("validation") != "passed"
            or not {"ipo.db"} <= manifest.get("files", {}).keys() <= {"ipo.db", *COMPANIONS}):
        raise PublicationError("invalid_backup")
    fields = {k: manifest[k] for k in ("kind", "trigger", "files", "evidence")}
    if manifest["generation"] != digest(encode(fields)):
        raise PublicationError("invalid_backup")
    for name, item in manifest["files"].items():
        file = safe(directory, name)
        if file.stat().st_size != item["bytes"] or hash_file(file) != item["sha256"]:
            raise PublicationError("invalid_backup")
    if encode(db_evidence(safe(directory, "ipo.db"))) != encode(manifest["evidence"]):
        raise PublicationError("invalid_backup")
    return manifest


def generations(root):
    backup = safe(root, "backup")
    result = []
    for child in sorted(backup.iterdir()):
        if not GENERATION.fullmatch(child.name) or child.is_symlink() or not child.is_dir():
            continue
        try:
            manifest = verify(child)
            if manifest["generation"] == child.name:
                result.append(manifest)
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
            continue
    return sorted(result, key=lambda v: (cutoff(v["completed_at"]), v["generation"]))


def authority(root):
    path = safe(root, "private", "writer.json")
    return load(path) if path.exists() else {"owner": "operational", "epoch": 1}


def db_path(root, owner):
    if owner == "operational":
        return safe(root, "operational", "ipo.db")
    if re.fullmatch(r"[a-z][a-z0-9-]{0,39}", owner):
        return safe(root, "restore", owner, "ipo.db")
    raise PublicationError("unsafe_directory")


@contextmanager
def writer(root, owner, epoch):
    root = checked(root)
    with lock(safe(root, "private", "writer.lock")):
        if authority(root) != {"owner": owner, "epoch": epoch}:
            raise PublicationError("writer_fenced")
        with closing(sqlite3.connect(db_path(root, owner))) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            yield db


def backup(root, at, *, kind="daily", trigger=None, include=(), budget=None, hook=lambda _: None):
    root = checked(root)
    if kind not in ("daily", "important") or any(k not in COMPANIONS for k in include):
        raise PublicationError("invalid_backup_request")
    if kind == "daily":
        from zoneinfo import ZoneInfo
        trigger = at.astimezone(ZoneInfo("Asia/Kolkata")).date().isoformat()
    elif not isinstance(trigger, str) or not GENERATION.fullmatch(trigger):
        raise PublicationError("invalid_backup_request")
    identity = kind + ":" + trigger
    with lock(safe(root, "private", "writer.lock")), lock(safe(root, "private", "backup.lock")):
        old = generations(root)
        if found := next((v for v in old if v["kind"] == kind and v["trigger"] == trigger), None):
            return dict(status="unchanged", generation=found["generation"], cutoff_at=found["cutoff_at"])
        status = safe(root, "private", "backup-status.json")
        if budget and not budget[0].reserve(identity, *budget[1:], at)["reserved"]:
            write_json(status, {"failure": "budget_denied", "at": stamp(at), "kind": kind}, status.parent)
            raise PublicationError("budget_denied")
        parent = safe(root, "backup")
        source = db_path(root, authority(root)["owner"])
        try:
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
                generation = digest(encode(fields))
                manifest = dict(**fields, schema_version=1, generation=generation, validation="passed",
                                application_revision="phase4-v1", cutoff_at=stamp(at), completed_at=stamp(at),
                                companion_excluded=sorted(set(COMPANIONS) - set(include)))
                for path in stage.iterdir():
                    with path.open("rb") as file:
                        os.fsync(file.fileno())
                write_json(stage / "manifest.json", manifest, stage)
                verify(stage)
                hook("before_backup_commit")
                os.rename(stage, safe(parent, generation))
                sync_dir(parent)
            for category, keep in (("daily", 7), ("important", 2)):
                same = [v for v in old + [manifest] if v["kind"] == category]
                same.sort(key=lambda v: (cutoff(v["completed_at"]), v["generation"]))
                for expired in same[:-keep]:
                    shutil.rmtree(safe(parent, expired["generation"]))
            previous_status = load(status) if status.exists() else {}
            if previous_status.get("kind") == kind:
                status.unlink(missing_ok=True)
            return dict(status="backed_up", generation=generation, cutoff_at=manifest["cutoff_at"])
        except (OSError, ValueError, sqlite3.Error):
            try:
                write_json(status, {"failure": "backup_failed", "at": stamp(at), "kind": kind}, status.parent)
            except OSError:
                # The backup error still reaches the operator when the disk cannot log it.
                pass
            raise
        finally:
            if budget:
                budget[0].settle(identity, dispatched=True)


def restore(root, generation, destination, *, handoff=False, recover_lost=False, hook=lambda _: None):
    root = checked(root)
    if not GENERATION.fullmatch(generation) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}", destination):
        raise PublicationError("unsafe_directory")
    original = safe(root, "backup", generation)
    parent = safe(root, "restore")
    target = safe(parent, destination)
    with lock(safe(root, "private", "writer.lock")), lock(safe(root, "private", "backup.lock")):
        manifest = verify(original)
        old = authority(root)
        handoff = handoff or recover_lost
        if target.exists() and old["owner"] == destination:
            if handoff and load(safe(target, "manifest.json"))["generation"] == generation:
                return dict(status="unchanged", generation=generation)
            raise PublicationError("unsafe_directory")
        active = db_path(root, old["owner"])
        if recover_lost and active.exists():
            raise PublicationError("authoritative_store_present")
        if handoff and not recover_lost and db_evidence(active) != manifest["evidence"]:
            raise PublicationError("source_changed_since_backup")
        if target.exists():
            if verify(target)["generation"] != generation:
                raise PublicationError("unsafe_directory")
            if handoff:
                commit_handoff(root, destination, old["epoch"] + 1)
            return dict(status="unchanged", generation=generation)
        with tempfile.TemporaryDirectory(dir=parent) as work:
            stage = Path(work) / "copy"
            stage.mkdir(mode=0o700)
            for file in sorted({*manifest["files"], "manifest.json"}):
                shutil.copyfile(safe(original, file), stage / file)
                with (stage / file).open("rb") as stream:
                    os.fsync(stream.fileno())
            verify(stage)
            sync_dir(stage)
            hook("before_restore_commit")
            os.rename(stage, target)
            sync_dir(parent)
        hook("after_restore_commit")
        if handoff:
            commit_handoff(root, destination, old["epoch"] + 1)
        return dict(status="restored", generation=generation, cutoff_at=manifest["cutoff_at"])



def commit_handoff(root, destination, epoch):
    private = safe(root, "private")
    write_json(safe(private, "writer.json"), {"owner": destination, "epoch": epoch}, private)
