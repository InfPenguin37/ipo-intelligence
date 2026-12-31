"""Test process for J14. Pause one validated reply during real HTTP fan-out."""
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Event, Lock
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.preview_phase5 import HOST, preview


def forbid_side_effects(event, args):
    forbidden = event in {"sqlite3.connect", "socket.connect", "socket.sendto", "subprocess.Popen",
                          "os.system", "os.remove", "os.rename", "os.mkdir", "os.link", "os.symlink"}
    if event == "open":
        path, _, flags = args
        forbidden = flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
        if isinstance(path, str):
            forbidden = forbidden or path.endswith((".db", ".sqlite", ".sqlite3", ".pkl", ".joblib"))
    if forbidden:
        print("forbidden "+event, file=sys.stderr, flush=True)
        os._exit(3)


def run(publication):
    active = False
    lock = Lock()
    release = Event()
    sys.addaudithook(forbid_side_effects)

    class Instrumented(preview("dist", publication)):
        def reply(self, code, headers, body):
            nonlocal active
            with lock:
                pause = active and self.path == "/current.json"
                if pause:
                    active = False
            if pause:
                print("held", flush=True)
                if not release.wait(20):
                    os._exit(4)
            super().reply(code, headers, body)

    with ThreadingHTTPServer((HOST, 0), Instrumented) as server:
        from threading import Thread
        Thread(target=server.serve_forever, daemon=True).start()
        print(f"http://{HOST}:{server.server_port}/", flush=True)
        for command in sys.stdin:
            if command.strip() == "hold":
                with lock:
                    release.clear()
                    active = True
                print("armed", flush=True)
            elif command.strip() == "release":
                release.set()
            else:
                break
        server.shutdown()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
