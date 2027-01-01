"""Exercise raw HTTP without requiring a listening socket or a Node install."""
from io import BytesIO
import gzip
import os
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.preview_phase5 import preview

FIXTURES = Path(__file__).parent / "fixtures/hosting"


@pytest.fixture
def site(tmp_path):
    dist = tmp_path / "dist"
    (dist / ".vite").mkdir(parents=True)
    (dist / "assets").mkdir()
    js = "assets/index-12345678.js"
    css = "assets/index-12345678.css"
    manifest = {"index.html": dict(isEntry=True, src="index.html", file=js, css=[css])}
    (dist / ".vite/manifest.json").write_text(json.dumps(manifest))
    (dist / js).write_text("application")
    (dist / css).write_text("styles")
    (dist / "index.html").write_text(f'"/{js}" "/{css}"')
    (dist / "secret").write_text("private detail")
    doc = tmp_path / "publication/current.json"
    doc.parent.mkdir()
    doc.write_bytes((FIXTURES / "publication-v2.json").read_bytes())
    return dist, doc


def request(handler, target="/current.json", method="GET", tag="", host="127.0.0.1:8000", accept=""):
    data = (f"{method} {target} HTTP/1.1\r\nHost: {host}\r\nIf-None-Match: {tag}\r\n"
            f"Accept-Encoding: {accept}\r\n\r\n")
    output = BytesIO()
    socket = SimpleNamespace(makefile=lambda *args: BytesIO(data.encode()), sendall=output.write)
    handler(socket, ("127.0.0.1", 1234), SimpleNamespace(server_port=8000))
    headers, body = output.getvalue().split(b"\r\n\r\n", 1)
    assert b"private detail" not in output.getvalue()
    assert b"no-store" in headers and b"frame-ancestors 'none'" in headers
    assert b"Access-Control-Allow-Origin" not in headers
    return int(headers.split()[1]), headers, body


def test_static_compression_keeps_document_identity_and_head_parity(site):
    dist, doc = site
    path = "/assets/index-12345678.js"
    raw = b"application" * 3000
    (dist / path[1:]).write_bytes(raw)
    handler = preview(*site)
    for accept in ("gzip, deflate, br", "GZip;q=1.0"):
        _, headers, data = request(handler, path, accept=accept)
        assert b"Content-Encoding: gzip" in headers and b"Vary: Accept-Encoding" in headers
        assert len(data) < len(raw) and gzip.decompress(data) == raw
        assert request(handler, path, "HEAD", accept=accept) == (200, headers, b"")
        _, headers, data = request(handler, accept=accept)
        assert b"Content-Encoding" not in headers and data == doc.read_bytes()
    for accept in ("", "br", "gzip;q=0, *", "gzip;q=0.000", "gzip;q=no"):
        _, headers, data = request(handler, path, accept=accept)
        assert b"Content-Encoding" not in headers and data == raw


@pytest.mark.parametrize("change", ["replace", "withdraw", "link", "twice"])
def test_publication_changes_between_open_and_stat(site, monkeypatch, change):
    dist, doc = site
    handler = preview(dist, doc)
    old = request(handler)[1].split(b"ETag: ")[1].split(b"\r")[0].decode()
    replacement = (FIXTURES / "publication-v1.json").read_bytes()
    fstat = os.fstat
    calls = 0

    def during_check(fd):
        nonlocal calls
        calls += 1
        if calls == 1 or change == "twice":
            if change in ("replace", "twice"):
                tmp = doc.with_suffix(".tmp")
                tmp.write_bytes(replacement)
                tmp.replace(doc)
            else:
                doc.unlink()
                if change == "link":
                    doc.symlink_to(dist / "secret")
        return fstat(fd)

    with monkeypatch.context() as patch:
        patch.setattr(os, "fstat", during_check)
        code, _, body = request(handler, tag=old)
    assert 1 <= calls <= 2
    if change == "replace":
        assert code == 200 and body == replacement
    else:
        assert code == 503 and not body


def test_allowlist(site):
    handler = preview(*site)
    for path in ["/", "/index.html", "/assets/index-12345678.js", "/assets/index-12345678.css"]:
        assert request(handler, path)[2]
        assert request(handler, path, "HEAD")[2] == b""
    for path in ["/secret", "/assets/", "/.vite/manifest.json", "/private/", "/current.json?q=x",
                 "/%2e%2e/secret", "//current.json", "/assets/../secret", "/assets/index-12345678.js.map"]:
        assert request(handler, path)[0] == 404
    for method in ["POST", "PUT", "OPTIONS", "DELETE", "PATCH", "TRACE", "CONNECT"]:
        assert request(handler, method=method)[0] == 405
    assert request(handler, host="elsewhere")[0] == 400


@pytest.mark.parametrize("version", [1, 2])
def test_revalidate_before_conditional(site, version):
    dist, doc = site
    handler = preview(*site)
    valid = (FIXTURES / f"publication-v{version}.json").read_bytes()
    doc.write_bytes(valid)
    status, headers, body = request(handler)
    assert status == 200 and body == valid
    tag = headers.split(b"ETag: ")[1].split(b"\r")[0].decode()
    assert request(handler, method="HEAD")[2] == b""
    assert request(handler, tag=tag)[0] == 304
    for broken in [b"", b"\xff", b'{"currency":"INR",' + valid[1:], valid.replace(b"Example IPO", b"Bad")]:
        doc.write_bytes(broken)
        status, _, body = request(handler, tag=tag)
        assert (status, body) == (503, b"")
    doc.unlink()
    assert request(handler, tag=tag)[0] == 503
    doc.write_bytes(valid)
    assert request(handler)[0] == 200
    doc.rename(dist / "secret")
    doc.symlink_to(dist / "secret")
    assert request(handler)[0] == 503
    doc.unlink()
    doc.parent.rmdir()
    doc.parent.symlink_to(dist)
    (dist / doc.name).write_bytes(valid)
    assert request(handler)[0] == 503


def test_reject_unsafe_roots_and_build(site):
    dist, doc = site
    for bad in [dist / doc.name, doc.with_name("previous.json"), dist / "../current.json",
                dist.parent / "private/current.json"]:
        with pytest.raises(ValueError):
            preview(dist, bad)
    doc.unlink()
    doc.symlink_to(dist / "secret")
    with pytest.raises(ValueError):
        preview(dist, doc)
    doc.unlink()
    js = dist / "assets/index-12345678.js"
    js.unlink()
    js.symlink_to(dist / "secret")
    with pytest.raises(OSError):
        preview(dist, doc)
    (dist / ".vite/manifest.json").write_text('{"index.html":{}}')
    with pytest.raises(KeyError):
        preview(dist, doc)
