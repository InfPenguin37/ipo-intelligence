"""Rebuild the local lab tables from Playwright's aggregate-only measurements."""
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

from ipo_intel.hosting_budget import PROFILES, workload


def stats(seq):
    data = sorted(seq)
    return f"{median(data):.1f} / {data[ceil(.75 * len(data))-1]:.1f} / {max(data):.1f}"


def report(lab, traffic):
    assert len(lab) == 60
    sizes = {tuple(sorted((r["path"], r["body"], r["decoded"], r["transfer"])
                          for r in sample["resources"])) for sample in lab}
    assert len(sizes) == 1
    sizes = sizes.pop()
    assert len(sizes) == 4
    print("## Paint and readiness\n")
    print("Milliseconds as median / nearest-rank p75 / worst, with five visits per row. CLS is unitless.\n")
    print("| Profile and route | Visit | Shell | LCP | Usable | CLS |")
    print("| --- | --- | --- | --- | --- | --- |")
    for mobile, profile in [(True, "Mobile"), (False, "Desktop")]:
        for route in ("home", "detail", "results"):
            for visit in ("cold", "warm"):
                rows = [s for s in lab if (s["mobile"], s["view"], s["visit"]) == (mobile, route, visit)]
                assert sorted(s["run"] for s in rows) == [1, 2, 3, 4, 5]
                values = [stats(r[k] for r in rows) for k in ("shell", "lcp", "usable")]
                cls = sorted(r["cls"] for r in rows)
                print(f"| {profile} {route} | {visit} | " + " | ".join(values) +
                      f" | {median(cls):.4f} / {cls[3]:.4f} / {cls[-1]:.4f} |")
    print("\n| Interaction proxy · ms | Open search (30) | Sort Results (10) | Follow link (30) |")
    print("| --- | --- | --- | --- |")
    for mobile, profile in [(True, "Mobile"), (False, "Desktop")]:
        rows = [s["interactions"] for s in lab if s["mobile"] == mobile]
        print(f"| {profile} | " + " | ".join(stats(r[k] for r in rows if k in r)
                                            for k in ("search", "sort", "navigate")) + " |")
    print("\n## Browser transfer\n")
    print("| Path | Encoded body bytes | Decoded bytes | Resource Timing transferSize |")
    print("| --- | ---: | ---: | ---: |")
    for path, body, decoded, transfer in sizes:
        print(f"| {path} | {body:,} | {decoded:,} | {transfer:,} |")
    shell = sum(r[1] for r in sizes if r[0] != "/current.json")
    snapshot = next(r[1] for r in sizes if r[0] == "/current.json")
    print(f"\nShell {shell:,} bytes. Initial body total {shell+snapshot:,} bytes. "
          f"Browser transferSize sum {sum(r[3] for r in sizes):,} bytes.")
    print("\n## HTTP traffic\n")
    print("| Profile | Clients | Reads | 200 / 304 / deliberate 503 | Body bytes | p50 / p95 / worst ms |")
    print("| --- | ---: | ---: | --- | ---: | --- |")
    assert [r['name'] for r in traffic] == list(PROFILES)
    for r in traffic:
        assert r["total"] == r["ok"] + r["unchanged"] + r["unavailable"]
        print("| {name} | {clients} | {total:,} | {ok} / {unchanged} / {unavailable} | {bytes:,} | "
              "{p50:.1f} / {p95:.1f} / {worst:.1f} |".format(**r))
    print("\n## Monthly scenarios\n")
    print("| Profile | Visits incl bots | Document opportunities | One load per visit | All changed | "
          "No cache, full reloads | Reloads plus retry margin |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for profile in PROFILES:
        w = workload(profile, snapshot_bytes=snapshot)
        cfg = w["inputs"]
        reads = w["reader_requests"]
        visits = reads // cfg["pages"]
        ops = (w["backups"] + 1) * 413696 + w["publications"] * snapshot
        cold = shell + snapshot + 4 * 1024
        once = visits * cold + ops
        changed = once + (reads - visits) * (snapshot + 1024)
        reloads = reads * cold + ops
        retries = reloads + ceil(reads * cfg["retry_pct"] / 100) * cold
        print(f"| {profile} | {visits:,} | {reads:,} | {once:,} | {changed:,} | {reloads:,} | {retries:,} |")


if __name__ == "__main__":
    report(*(json.loads(Path(p).read_text()) for p in sys.argv[1:]))
