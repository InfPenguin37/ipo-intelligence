"""Loopback-only preview of one local static build and one Phase 4 publication."""
import argparse
from contextlib import ExitStack
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import stat
import sys

from ipo_intel.publication_io import response

HOST = "127.0.0.1"
SECURITY = {
    "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex, nofollow",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
        "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    ),
}


def local_path(path):
    path = Path(path).absolute()
    # Standard system aliases on macOS. Reject user symlinks including parents.
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    forbidden = {"private", "operational", "backup", "restore", "data", "models", ".git", "src", "seed"}
    if (".." in path.parts or path.resolve() != path or
            any(part.casefold() in forbidden for part in path.parts[2 if path.parts[1:2] == ("private",) else 1:])):
        raise ValueError("Unsafe preview path")
    return path


class RegularFile:
    """Open anew without following links, including after an atomic replacement."""

    def __init__(self, path):
        self.path = path

    def read_bytes(self):
        # An atomic rename can unlink our open descriptor before fstat.
        # Reopen the complete path once. Never serve the unlinked bytes.
        for _ in range(2):
            data = self._read_linked()
            if data is not None:
                return data
        raise OSError("Preview file changed during both reads")

    def _read_linked(self):
        with ExitStack() as stack:
            parent = None
            for part in self.path.parts[:-1]:
                parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                stack.callback(os.close, parent)
            fd = os.open(self.path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            stack.callback(os.close, fd)
            meta = os.fstat(fd)
            if meta.st_nlink == 0 and self.path.name == "current.json":
                return None
            if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
                raise OSError("Unsafe preview file")
            with os.fdopen(fd, "rb", closefd=False) as file:
                return file.read()


def assets(dist):
    manifest = json.loads(RegularFile(dist / ".vite/manifest.json").read_bytes())
    entry = manifest["index.html"]
    if (list(manifest) != ["index.html"] or entry["isEntry"] is not True or
            entry["src"] != "index.html" or len(entry["css"]) != 1):
        raise ValueError("Unexpected build layout")
    index = RegularFile(dist / "index.html").read_bytes()
    routes = {key: ("text/html", index) for key in ("/", "/index.html")}
    for name, ext, mime in ((entry["file"], "js", "text/javascript"), (entry["css"][0], "css", "text/css")):
        if not re.fullmatch(r"assets/index-[A-Za-z0-9_-]{8,}\." + ext, name) or (
                '"/' + name + '"').encode() not in index:
            raise ValueError("Unexpected asset")
        routes["/" + name] = (mime, RegularFile(dist / name).read_bytes())
    return routes


def preview(dist, publication):
    dist, publication = local_path(dist), local_path(publication)
    if (dist.name != "dist" or publication.name != "current.json" or publication.is_relative_to(dist)
            or not publication.parent.is_dir() or (publication.exists() and not publication.is_file())):
        raise ValueError("Expected separate dist and current.json")
    routes, source = assets(dist), RegularFile(publication)
    # Only immutable shell assets are compressed, once per server start.
    # The reader's exact-byte ETag contract for current.json stays untouched.
    compressed = {path: gzip.compress(body, mtime=0) for path, (_, body) in routes.items()}

    class Handler(BaseHTTPRequestHandler):
        def handle_request(self, method, target):
            if method not in ("GET", "HEAD"):
                return 405, {"Allow": "GET, HEAD"}, b""
            if target == "/current.json":
                return response(source, method, target, self.headers.get("If-None-Match"))
            if target not in routes:
                return 404, {}, b""
            mime, body = routes[target]
            headers = {"Content-Type": mime + "; charset=utf-8", "Vary": "Accept-Encoding"}
            # Be conservative. Only select explicitly requested gzip at full preference.
            encodings = self.headers.get("Accept-Encoding", "").lower().split(",")
            if (len(compressed[target]) < len(body) and
                    any(re.fullmatch(r"gzip(?:\s*;\s*q=1(?:\.0{0,3})?)?", item.strip()) for item in encodings)):
                body = compressed[target]
                headers["Content-Encoding"] = "gzip"
            headers["Content-Length"] = str(len(body))
            return 200, headers, body if method == "GET" else b""

        def serve(self):
            # Use the original target. BaseHTTPRequestHandler collapses leading slashes.
            if self.headers.get_all("Host") != [f"{HOST}:{self.server.server_port}"]:
                return self.send_error(400)
            try:
                code, headers, body = self.handle_request(self.command, self.requestline.split()[1])
            except (ValueError, RecursionError, OverflowError):
                return self.send_error(503)
            self.reply(code, headers, body)

        def reply(self, code, headers, body):
            self.send_response_only(code)
            for name, value in {**SECURITY, **headers}.items():
                self.send_header(name, value)
            self.end_headers()
            if body:
                self.wfile.write(body)

        def send_error(self, code, *args, **kwargs):
            self.reply(code, {}, b"")

        do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_TRACE = do_CONNECT = serve

        def log_message(self, *args):
            pass

    return Handler


class PreviewServer(ThreadingHTTPServer):
    # Allow one 50-reader burst plus browser traffic to queue while the
    # existing workers validate documents. The default backlog is only five.
    request_queue_size = 64


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", required=True, type=Path)
    parser.add_argument("--publication", required=True, type=Path)
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()
    try:
        server = PreviewServer((HOST, args.port), preview(args.dist, args.publication))
    except (ValueError, OSError, OverflowError, KeyError, TypeError, IndexError, RuntimeError):
        parser.error("Cannot open the requested loopback preview. Check build, publication path and port.")
    with server:
        print(f"http://{HOST}:{server.server_port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
