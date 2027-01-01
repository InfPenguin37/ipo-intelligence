"""Command line: `ipo run "Jio Platforms"`, `ipo watch`, `ipo train`, ..."""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path
from datetime import date

import pandas as pd

from . import calendar, config, pipeline, report, tracking
from .collection_evidence import EvidenceBatchError, export_evidence, import_evidence, validate_correction
from .checkpoints import instant
from .observation_jobs import (coverage_report, daily_source_quality, observe_once, plan_jobs, quality_report,
                               reconcile_expectations, trial_report)
from .operations import TrialScope, TrialScopeError, calendar_review, identity_review, refresh_calendar, refresh_details
from .outcomes import verified_history
from .fetchers import ChittorgarhFetcher, FetchError, PoliteSession
from .fetchers.tables import read_tables
from .history_import import prepare_investorgain_import, prepare_kaggle_import
from .ml import train_all
from .store import HISTORY_COLUMNS, Store


def _cmd_run(a) -> int:
    if a.screener_url and not a.scrape:
        print("error: --screener-url requires live fetching; remove --no-scrape.", file=sys.stderr)
        return 2
    try:
        overrides = pipeline.parse_overrides(a.set)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    rep = pipeline.run(a.name, scrape=a.scrape, screener_url=a.screener_url, overrides=overrides, save=a.save)
    print(json.dumps(rep, indent=2, default=str) if a.json else report.to_text(rep))
    return 0


def _cmd_watch(a) -> int:
    print(f"Refreshing '{a.name}' every {a.every} minutes. Ctrl-C to stop.")
    try:
        while True:
            rep = pipeline.run(a.name, scrape=True)
            stamp = time.strftime("%H:%M:%S")
            if rep["missing_short_term"]:
                print(f"[{stamp}] missing {rep['missing_short_term']}; {rep['warnings']}")
            elif rep.get("headline_gain") is None:
                print(f"[{stamp}] {rep.get('ml_status') or 'no compatible listing model is available'}")
            else:
                print(f"[{stamp}] headline {rep['headline_gain']:+.1f}%  {rep['short_verdict']}")
            time.sleep(a.every * 60)
    except KeyboardInterrupt:
        return 0


def _cmd_collect_history(a) -> int:
    if not config.scrapers_enabled():
        print("Live fetching is disabled; unset IPO_ENABLE_SCRAPERS or set it to 1 (see README on scraping).", file=sys.stderr)
        return 2
    try:
        n = ChittorgarhFetcher().collect_history(Store(), limit=a.limit, from_year=a.from_year)
    except FetchError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(f"Added {n} IPOs to the history table.")
    return 0


def _cmd_import_csv(a) -> int:
    df = pd.read_csv(a.path)
    if "name" not in df or not {"listing_gain_pct", "listing_open_gain_pct"}.intersection(df.columns):
        print(
            "error: CSV needs 'name' and an opening or reported gain column. "
            f"Known columns: {', '.join(HISTORY_COLUMNS)}",
            file=sys.stderr,
        )
        return 2
    df["source"] = df.get("source", f"csv:{Path(a.path).name}")
    print(f"Imported {Store().upsert_history(df)} rows.")
    return 0


def _cmd_import_excel(a) -> int:
    store = Store()
    imported = prepare_kaggle_import(a.path, store.load_history())
    store.upsert_history(imported.rows)
    print(
        f"Added {imported.added} IPOs, updated {imported.updated} matches, "
        f"skipped {imported.skipped} incomplete rows."
    )
    return 0


def _cmd_import_investorgain(a) -> int:
    store = Store()
    imported = prepare_investorgain_import(a.path, store.load_history())
    store.upsert_history(imported.rows)
    print(
        f"Added {imported.added} IPOs, updated {imported.updated} matches, "
        f"skipped {imported.skipped} incomplete rows."
    )
    return 0


def _cmd_train(a) -> int:
    hist = Store().load_history()
    if hist.empty:
        print("History table is empty. Run `ipo collect-history` or `ipo import-csv <file>` first.", file=sys.stderr)
        return 1
    print(json.dumps(train_all(hist), indent=2, default=str))
    return 0


def _cmd_probe(a) -> int:
    if not config.scrapers_enabled():
        print("Live collection disabled", file=sys.stderr)
        return 1
    http = PoliteSession(respect_robots=not a.ignore_robots)
    try:
        body = http.get(a.url)
    except FetchError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    tables = read_tables(body)
    print(f"{len(tables)} table(s) found. Raw response saved under {config.RAW_DIR}")
    for i, t in enumerate(tables):
        print(f"\n--- table {i}: shape {t.shape}\ncolumns: {list(t.columns)}\n{t.head(3).to_string()}")
    return 0


def _cmd_app(a) -> int:
    app = Path(__file__).with_name("app.py")
    return subprocess.call([sys.executable, "-m", "streamlit", "run", str(app)])


def _cmd_local(a):
    db = None
    try:
        store = Store()
        db = store.con
        if a.cmd == "refresh-calendar":
            result = refresh_calendar(db, force=a.force)
            if result["state"] in ("live", "cached", "partial") and not a.skip_details:
                result["financials"] = refresh_details(db, force=a.force)
        elif a.cmd == "refresh-subscriptions":
            validate_correction(a.correct, a.reason)
            if a.correct and not a.confirm:
                raise ValueError("--correct requires --confirm")
            if a.confirm:
                rows = pd.read_csv(a.confirm, dtype=str, keep_default_na=False).to_dict("records")
                results = tracking.confirm_subscriptions(
                    db, rows, calendar.now(), correct=a.correct, reason=a.reason,
                    reconcile=reconcile_expectations,
                )
                result = {"confirmed": sum(row["accepted"] for row in results), "rows": results}
            else:
                jobs = plan_jobs(db, calendar.now(), historical=False)
                keys = {row["issue_id"] for row in jobs
                        if row["job"] == "subscriptions" and row["status"] in ("due", "overdue")}
                result = refresh_details(db, subscriptions=True, issue_ids=keys)
        elif a.cmd == "import-observation-evidence":
            at = calendar.now()
            result = import_evidence(
                db, json.loads(a.path.read_text()), at, correct=a.correct, reason=a.reason,
                reconcile=reconcile_expectations, report=True,
            )
        elif a.cmd == "observe":
            result = observe_once(db)
        elif a.cmd == "refresh-outcomes":
            path = a.path or config.DATA / "verified_opens.csv"
            result = tracking.import_outcomes(db, path, a.correct)
        elif a.cmd == "record-predictions":
            result = tracking.record_predictions(db, a.checkpoint)
        elif a.cmd == "migrate-ledger":
            result = {"imported": tracking.migrate_ledger(db, a.path or config.FORECAST_LEDGER_PATH)}
        print(json.dumps(result, indent=2, default=str))
        return result["summary"]["exit_code"] if a.cmd == "observe" else 0
    except EvidenceBatchError as exc:
        print(json.dumps(exc.report(), indent=2))
        return 1
    except (OSError, ValueError, KeyError, FetchError, sqlite3.Error) as exc:
        if a.cmd == "observe":
            print(json.dumps({"summary": {"version": 1, "exit_code": 1, "reason": "observation_run_failed"}}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        if db is not None:
            db.close()


def _cmd_observe(a):
    if a.issue is not None:
        return _cmd_trial_observe(a)
    if a.dry_run:
        return _cmd_observation_read(a)
    context = config.SCHEDULED_COLLECTION.set(a.scheduled)
    try:
        if a.scheduled and not config.scrapers_enabled():
            from .observation_jobs import observation_summary
            print(json.dumps({"summary": observation_summary([], disabled=True)}))
            return 0
        return _cmd_local(a)
    finally:
        config.SCHEDULED_COLLECTION.reset(context)


def _cmd_trial_observe(a):
    try:
        configured_home = os.environ.get("IPO_HOME")
        if not configured_home or Path(configured_home).resolve() != config.DB_PATH.parent.parent.resolve():
            raise TrialScopeError("trial_home_required")
        if not config.DB_PATH.is_file():
            raise TrialScopeError("trial_store_missing")
        enabled = os.environ.get("IPO_ENABLE_SCRAPERS") == "1" and config.scrapers_enabled()
        with closing(Store.read_snapshot(config.DB_PATH, require_existing=True).con) as snapshot:
            at = calendar.now()
            scope = TrialScope.select(snapshot, a.issue, at)
            if a.dry_run or not enabled:
                plan = plan_jobs(snapshot, at, historical=False, issue_id=a.issue)
                if not enabled:
                    plan = [dict(row, status="disabled", reason="Live trial disabled")
                            if row["job"] in ("financials", "subscriptions") or row["status"] == "due"
                            else row for row in plan]
                result = trial_report(scope, plan, {}, [], disabled=not enabled, dry_run=a.dry_run)
        if not a.dry_run and enabled:
            uri = config.DB_PATH.resolve().as_uri() + "?mode=rw"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                db.execute("PRAGMA foreign_keys=ON")
                result = observe_once(db, trial_scope=scope)
    except (OSError, ValueError, KeyError, sqlite3.Error) as exc:
        reason = str(exc) if isinstance(exc, TrialScopeError) else "observation_run_failed"
        result = dict(summary=dict(version=1, exit_code=1, reason=reason))
    print(json.dumps(result, indent=2))
    return result["summary"]["exit_code"]


def _cmd_lifecycle(a):
    from .lifecycle import LifecycleError, lifecycle_report

    try:
        if not a.issue.strip():
            raise LifecycleError("invalid_issue")
        try:
            at = instant(a.as_of) if a.as_of is not None else calendar.now()
            if at is None:
                raise LifecycleError("invalid_as_of")
            at.astimezone(calendar.IST)
        except OverflowError:
            raise LifecycleError("invalid_as_of") from None
        if not config.DB_PATH.exists():
            raise LifecycleError("store_missing")
        db = Store.read_snapshot(config.DB_PATH).con
        try:
            result = lifecycle_report(db, a.issue, at)
            encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
        finally:
            db.close()
    except LifecycleError as exc:
        code = str(exc)
    except (OSError, sqlite3.Error):
        code = "store_unavailable"
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        code = "unreadable_evidence"
    else:
        print(encoded)
        return 0
    print(json.dumps(dict(schema_version=1, error=dict(code=code))))
    return 1


def _cmd_observation_read(a):
    db = None
    try:
        store = Store.read_snapshot(config.DB_PATH)
        db = store.con
        if a.cmd == "identity-review":
            at = instant(a.as_of) if a.as_of else calendar.now()
            if at is None:
                raise ValueError("--as-of requires an offset-aware timestamp")
            rows = [row for row in identity_review(db, at)
                    if (not a.status or row["status"] == a.status)
                    and (not a.issue or row["issue_id"] == a.issue)]
            print(json.dumps(rows, indent=2, sort_keys=True))
        elif a.cmd == "calendar-review":
            at = instant(a.as_of) if a.as_of else calendar.now()
            if at is None:
                raise ValueError("--as-of requires an offset-aware timestamp")
            print(json.dumps(calendar_review(db, at), indent=2))
        elif a.cmd == "evaluate-predictions":
            result = tracking.evaluate(db, a.checkpoint, a.artifact, a.tier, a.start, a.end)
            history = store.load_history()
            result["history_audit"] = {
                "rows": len(history), "legacy_open_labels": int(history.listing_open_gain_pct.notna().sum()),
                "verified": len(verified_history(history)),
            }
            print(json.dumps(result, indent=2, default=str))
        elif a.cmd == "export-observation-evidence":
            with a.path.open("x", encoding="utf-8") as output:
                json.dump(export_evidence(db), output, indent=2, sort_keys=True)
                output.write("\n")
        elif a.cmd == "observation-quality":
            if a.start and a.end and a.start > a.end:
                raise ValueError("--start must be on or before --end")
            at = instant(a.as_of) if a.as_of else calendar.now()
            if at is None:
                raise ValueError("--as-of requires an offset-aware timestamp")
            report = coverage_report(db, at, a.start, a.end, date_basis=a.date_basis)
            report["quality"] = daily_source_quality(db, a.start, a.end, at=at)
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            at = calendar.now()
            plan = plan_jobs(db, at)
            print(json.dumps(dict(plan=plan, quality=quality_report(db, plan, at)), indent=2))
        return 0
    except (OSError, ValueError, sqlite3.Error) as exc:
        if a.cmd == "observe":
            print(json.dumps({"summary": {"version": 1, "exit_code": 1, "reason": "observation_run_failed"}}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        if db is not None:
            db.close()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ipo", description="IPO Intelligence")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="analyse one IPO")
    r.add_argument("name")
    r.add_argument("--scrape", action="store_true", help=argparse.SUPPRESS)
    r.add_argument("--no-scrape", action="store_false", dest="scrape", help="skip live data fetching")
    r.set_defaults(scrape=True)
    r.add_argument("--screener-url", help="direct Screener company URL; requires live fetching")
    r.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override a field, repeatable")
    r.add_argument("--save", action="store_true", help="persist --set values for this IPO")
    r.add_argument("--json", action="store_true")
    r.set_defaults(fn=_cmd_run)

    w = sub.add_parser("watch", help="refresh live IPO data and re-analyse on a timer")
    w.add_argument("name")
    w.add_argument("--every", type=float, default=60, help="minutes between refreshes")
    w.set_defaults(fn=_cmd_watch)

    c = sub.add_parser("collect-history", help="build the training table from listing history")
    c.add_argument("--limit", type=int, default=None)
    c.add_argument("--from-year", type=int, default=2004, help="oldest calendar year to import (default: 2004)")
    c.set_defaults(fn=_cmd_collect_history)

    i = sub.add_parser("import-csv", help="load historical IPOs from a CSV")
    i.add_argument("path")
    i.set_defaults(fn=_cmd_import_csv)

    x = sub.add_parser("import-excel", help="merge the Kaggle IPO history workbook")
    x.add_argument("path")
    x.set_defaults(fn=_cmd_import_excel)

    tracker = sub.add_parser("import-investorgain-csv", help="merge InvestorGain listing outcomes")
    tracker.add_argument("path")
    tracker.set_defaults(fn=_cmd_import_investorgain)

    sub.add_parser("train", help="train ML models and print walk-forward results").set_defaults(fn=_cmd_train)

    pr = sub.add_parser("probe", help="show the tables found at a URL (to debug scrapers)")
    pr.add_argument("url")
    pr.add_argument("--ignore-robots", action="store_true")
    pr.set_defaults(fn=_cmd_probe)

    sub.add_parser("app", help="launch the web UI").set_defaults(fn=_cmd_app)

    observations = sub.add_parser("observe", help="run a single local observation cycle")
    observations.add_argument("--dry-run", action="store_true", help="show due work without writes or network")
    observations.add_argument("--scheduled", action="store_true", help="require IPO_ENABLE_AUTOMATION=1")
    observations.add_argument("--issue", action="append", metavar="ID", help="observe one canonical IPO manually")
    observations.set_defaults(fn=_cmd_observe)
    lifecycle = sub.add_parser("observation-lifecycle", help="inspect one retained IPO lifecycle without writes")
    lifecycle.add_argument("--issue", required=True, help="stable issue ID")
    lifecycle.add_argument("--as-of", help="offset-aware ISO cutoff")
    lifecycle.set_defaults(fn=_cmd_lifecycle)
    identity_cases = sub.add_parser("identity-review")
    identity_cases.add_argument("--as-of")
    identity_cases.add_argument("--status", choices=["pending", "resolved"])
    identity_cases.add_argument("--issue")
    identity_cases.set_defaults(fn=_cmd_observation_read)
    calendar_cases = sub.add_parser("calendar-review")
    calendar_cases.add_argument("--as-of")
    calendar_cases.set_defaults(fn=_cmd_observation_read)
    quality = sub.add_parser("observation-quality", help="report actual retrieval activity and forecast evidence without writes")
    quality.add_argument("--start", type=date.fromisoformat)
    quality.add_argument("--end", type=date.fromisoformat)
    quality.add_argument("--date-basis", choices=["opportunity", "activity"], default="opportunity")
    quality.add_argument("--as-of")
    quality.set_defaults(fn=_cmd_observation_read)
    evidence_import = sub.add_parser("import-observation-evidence", help="append dated source evidence")
    evidence_import.add_argument("path", type=Path)
    evidence_import.add_argument("--correct", action="store_true")
    evidence_import.add_argument("--reason")
    evidence_import.set_defaults(fn=_cmd_local)
    evidence_export = sub.add_parser("export-observation-evidence", help="export Phase 2B input JSON")
    evidence_export.add_argument("path", type=Path)
    evidence_export.set_defaults(fn=_cmd_observation_read)

    schedule = sub.add_parser("refresh-calendar", help="refresh the local mainboard calendar")
    schedule.add_argument("--force", action="store_true")
    schedule.add_argument("--skip-details", action="store_true")
    subscriptions = sub.add_parser("refresh-subscriptions", help="record a bidding snapshot")
    subscriptions.add_argument("--correct", action="store_true")
    subscriptions.add_argument("--reason")
    subscriptions.add_argument("--confirm", type=Path, help="CSV of sourced checkpoint confirmations")
    outcomes = sub.add_parser("refresh-outcomes", help="ingest verified opening prices")
    outcomes.add_argument("path", type=Path, nargs="?")
    outcomes.add_argument("--correct", action="store_true")
    migration = sub.add_parser("migrate-ledger", help="archive existing CSV records in SQLite")
    migration.add_argument("path", type=Path, nargs="?")
    predictions = sub.add_parser("record-predictions", help="record a prospective checkpoint")
    evaluation = sub.add_parser("evaluate-predictions", help="report opening-gain errors by model")
    for command in (predictions, evaluation):
        command.add_argument("--checkpoint", choices=tracking.CHECKPOINTS, default="final_subscription")
    evaluation.add_argument("--tier", choices=("small", "large"))
    evaluation.add_argument("--artifact")
    evaluation.add_argument("--start", help="first listing date (YYYY-MM-DD)")
    evaluation.add_argument("--end", help="last listing date (YYYY-MM-DD)")
    evaluation.set_defaults(fn=_cmd_observation_read)
    for command in (schedule, subscriptions, outcomes, migration, predictions):
        command.set_defaults(fn=_cmd_local)

    from .hosting_cli import add_commands

    add_commands(sub)
    args = p.parse_args(argv)
    if args.cmd == "observe" and args.issue is not None:
        if args.scheduled or len(args.issue) != 1 or not re.fullmatch(r"chittorgarh:[0-9]+", args.issue[0]):
            observations.error("--issue requires one canonical Chittorgarh ID and manual mode")
        args.issue = args.issue[0]
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
