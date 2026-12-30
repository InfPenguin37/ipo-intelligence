"""Filesystem boundaries shared by the local publication and recovery tools."""
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import tempfile

from .publication import PublicationError, encode, digest, load

MARKER = ".ipo-phase4-fictional"


def create_root(root):
    root = Path(root)
    if root.is_symlink() or (root.exists() and (not root.is_dir() or any(root.iterdir()))):
        raise PublicationError("unsafe_directory")
    root.mkdir(mode=0o700, parents=False, exist_ok=True)
    marker = root / MARKER
    with marker.open("x") as out:
        out.write("fictional-v1\n")
    for part in ("operational", "publication", "private", "backup", "restore"):
        (root / part).mkdir(mode=0o700)
    from datetime import datetime, timezone
    save_control(root / "private/writer.json", dict(version=2, owner="operational", epoch=1,
                 location="operational/ipo.db", generation=None, initializing=True,
                 activated_at=datetime.now(timezone.utc).isoformat()))
    save_control(root / "private/current-meta.json", dict(rules=None, watermark=None, active=None))
    return root.resolve()


def checked(root):
    path = Path(root)
    if path.is_symlink():
        raise PublicationError("unsafe_directory")
    root = path.resolve()
    if safe(root, MARKER).read_text() != "fictional-v1\n":
        raise PublicationError("unsafe_directory")
    return root


def safe(root, *parts):
    path = root
    for part in parts:
        if part in ("", ".", "..") or Path(part).name != part:
            raise PublicationError("unsafe_directory")
        path /= part
        if path.is_symlink():
            raise PublicationError("unsafe_directory")
    return path


@contextmanager
def lock(path, *, nonblocking=False):
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "rb") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | (fcntl.LOCK_NB if nonblocking else 0))
        except BlockingIOError:
            raise PublicationError("reservation_unavailable") from None
        yield


def sync_dir(root):
    fd = os.open(root, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, data, staging):
    fd, name = tempfile.mkstemp(dir=staging)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        sync_dir(path.parent)
    finally:
        Path(name).unlink(missing_ok=True)


def write_json(path, value, staging):
    replace(path, encode(value), staging)


def save_control(path, state):
    write_json(path, dict(state=state, checksum=digest(encode(state))), path.parent)


def read_control(path):
    try:
        obj = load(path)
        if obj["checksum"] == digest(encode(obj["state"])) and isinstance(obj["state"], dict):
            return obj["state"]
    except (OSError, KeyError, ValueError, TypeError):
        pass
    raise PublicationError("invalid_control_state")
