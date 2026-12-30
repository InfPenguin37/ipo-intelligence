"""Scoped command handlers for the fictional Phase 4 reference."""
import argparse
import json
from pathlib import Path
import sqlite3

from .publication import PublicationError, cutoff, load, validate


def add_commands(sub):
    specs = {
        "hosting-budget": ("profile", "limits", "usage", "as-of"),
        "publication-build": ("output", "as-of", "policy"),
        "publication-check": ("input",),
        "publication-inspect": ("input", "as-of"),
        "publication-rollback": ("root", "revision", "policy", "as-of"),
        "hosting-backup": ("root", "as-of"),
        "hosting-restore": ("root", "generation", "destination"),
        "hosting-status": ("root", "as-of"),
        "hosting-inventory": ("root",),
        "hosting-rehearsal": ("root", "profile"),
    }
    for name, flags in specs.items():
        command = sub.add_parser(name)
        for flag in flags:
            options = {"choices": ("normal", "busy", "stress", "viral")} if flag == "profile" else {}
            command.add_argument("--" + flag, required=True, **options)
        if name == "hosting-backup":
            command.add_argument("--important")
            command.add_argument("--include", action="append", default=[])
        if name == "hosting-restore":
            group = command.add_mutually_exclusive_group()
            group.add_argument("--handoff", action="store_true")
            group.add_argument("--recover-lost", action="store_true")
        if name == "hosting-budget":
            command.add_argument("--measurements", type=Path)
            command.add_argument("--assumptions", type=Path)
        command.set_defaults(fn=run)


def status(root, at):
    from .hosting_files import checked, safe
    from .hosting_recovery import authority, db_path, generations, warnings
    from .publication_io import inspect
    root = checked(root)
    active = authority(root)
    publication = safe(root, "publication", "current.json")
    saved = [g for g in generations(root) if cutoff(g["completed_at"]) <= at]
    point = saved[-1]["cutoff_at"] if saved else None
    db = db_path(root, active["owner"])
    from .hosting_recovery import read_db
    from contextlib import closing
    freshness = {}
    if db.is_file():
        with closing(read_db(db)) as con:
            for job in ("calendar", "financials", "subscriptions"):
                from .operations import dated_attempts
                keys = [r[0] for r in con.execute("SELECT DISTINCT issue_id FROM refresh_log WHERE job=?", (job,))]
                values = [row[0] for key in keys for row in dated_attempts(con, job, key, at) if row[1]]
                if job != "calendar":
                    from .checkpoints import instant
                    values.extend(raw for raw, known in con.execute(
                        "SELECT observed_at,ingested_at FROM detail_receipts WHERE job=?", (job,))
                                  if instant(raw) and instant(known) and max(instant(raw), instant(known)) <= at)
                freshness[job] = max(values, key=cutoff, default=None)
    gap = (at - cutoff(point)).total_seconds() if point else None
    output = inspect(load(publication), at) if publication.exists() else None
    if output and output["availability"] != "available":
        output = None
    if output:
        output["age_seconds"] = (at - cutoff(output["published_at"])).total_seconds()
    alerts = [v for v in warnings(root).values() if cutoff(v["at"]) <= at]
    return dict(schema_version=1, operational_store=db.is_file(), operational_store_scope="present",
                last_success=freshness, backup_warnings=alerts,
                publication=output, last_verified_backup=point, protection_gap_seconds=gap,
                backup_overdue=gap is None or gap > 86400,
                backup_warning=max(alerts, key=lambda v: v["at"], default=None),
                budget="external_unverified", pending=["live_host", "off_host_backup", "source_rights"])


def dispatch(a):
    from .hosting_budget import evaluate, workload
    from .publication_io import inspect, publish, rollback

    if a.cmd == "publication-check":
        doc = validate(load(a.input))
        return dict(schema_version=1, status="valid", revision_id=doc["revision_id"])
    at = cutoff(a.as_of) if getattr(a, "as_of", None) else None
    if a.cmd == "publication-inspect":
        return inspect(load(a.input), at)
    if a.cmd == "publication-build":
        return publish(a.output, at, at, load(a.policy))
    if a.cmd == "publication-rollback":
        return rollback(a.root, a.revision, load(a.policy), at)
    if a.cmd == "hosting-budget":
        limits, meter = load(a.limits), load(a.usage)
        profile = load(a.assumptions) if a.assumptions else a.profile
        estimates = workload(profile, **(load(a.measurements) if a.measurements else {}))
        desired = dict(scheduler_checks=estimates["checks"], source_requests=estimates["source_requests"]["total"],
                       compute_minutes=estimates["collector_minutes"], storage_bytes=estimates["storage_bytes"]["1"],
                       egress_bytes=estimates["egress_bytes"], builds=estimates["publications"],
                       backups=estimates["backups"], reader_requests=estimates["reader_requests"])
        result = evaluate(limits, meter, desired, at)
        return dict(result, profile=a.profile, estimates=estimates, qualifies_for_hosted_zero_cost=False,
                    verification="synthetic_local_only")
    if a.cmd == "hosting-rehearsal":
        from .hosting_demo import rehearse
        return rehearse(a.root, a.profile)
    if a.cmd == "hosting-status":
        return status(a.root, at)
    if a.cmd == "hosting-inventory":
        from .hosting_files import checked
        from .hosting_recovery import authority, db_path, inventory, read_db
        from contextlib import closing
        root = checked(a.root)
        with closing(read_db(db_path(root, authority(root)["owner"]))) as db:
            return dict(schema_version=1, objects=inventory(db))
    from .hosting_recovery import backup, restore
    if a.cmd == "hosting-backup":
        return backup(a.root, at, kind="important" if a.important else "daily", trigger=a.important, include=a.include)
    if a.cmd == "hosting-restore":
        return restore(a.root, a.generation, a.destination, handoff=a.handoff, recover_lost=a.recover_lost)
    raise AssertionError(a.cmd)


def run(a):
    try:
        result = dispatch(a)
    except PublicationError as exc:
        result = {"error": {"code": str(exc)}}
    except (OSError, ValueError, TypeError, KeyError, AttributeError, sqlite3.Error, RecursionError, OverflowError):
        result = {"error": {"code": "operation_failed"}}
    print(json.dumps({"schema_version": 1, **result}, sort_keys=True, allow_nan=False))
    return int("error" in result)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ipo-hosting")
    add_commands(parser.add_subparsers(dest="cmd", required=True))
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
