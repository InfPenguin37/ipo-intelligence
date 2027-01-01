# Supervised IPO trial operator card

Use the [offline rehearsal](#offline-rehearsal) to practice. Real use requires accepted T, applicable [Q1 checks](06-02-qualification.md#q1--private-collection-routes) and a separate [Phase 3D.2 instruction](03D-live.md#authorization-record). This card covers one selected mainboard issue. Record the actual observed time and the next event. Follow India Standard Time.

## Offline rehearsal

Run from the repository root with the existing Conda environment. The test starts with two fictional companies in an empty temporary store, intercepts HTTP, exercises the CLI and compares a restored copy in an independent process. It uses a fixed April 2026 clock. Do not supply a live data directory or hand the fixture files to an actual writer.

```sh
conda activate ipo-intel
(
  set -e
  export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
  export IPO_HOME="$(mktemp -d)"
  export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
  export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
  python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial*.py
)
```

The fixtures enable scrape eligibility inside the intercepted test process. They cover calendar-only discovery, dry runs, linked subscriptions, access denial, changes to the selected IPO, busy claims, checkpoint timing and the complete simulated lifecycle. The restore check is private and local.

## Future live use after authorization

Start in a fresh shell from the reviewed checkout. The original store stays private. Choose a dedicated directory outside the repository and any website, synchronization folder or old research store. Keep the same directory for each intervention. Before a one-shot command confirm the approved provider branches, current time, named operator and remaining request allowance. Check the time boundary again after any interruption.

```sh
conda activate ipo-intel
umask 077
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
export IPO_HOME="/approved/private/trial-root"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
```

Replace the example path with the approved root. Check `python -m ipo_intel.cli observe --help` for the issue option. Compare the resolved DB path with the approved location before every session. Observe a missing store before calendar discovery as a setup state. Only the authorized calendar writer creates it.

### 1. Discover

Within the approved calendar window, with primary, possible adjacent year, robots and fallback routes covered, run:

```sh
IPO_ENABLE_SCRAPERS=1 python -m ipo_intel.cli refresh-calendar --skip-details
```

Calendar redirects must stay on the same endpoint with the original query. Only a trailing slash may change. Robots redirects must stay on the original robots URL. Stop on a refused destination or access denial, including HTTP 451. Do not try a different route.

Check `state`, `error`, `deferred`, `last_fetched_at`, `as_of`, `items` and any `provisional` entries. A full success makes current membership usable. A partial result can carry an earlier complete calendar. A names-only row may appear in `items` with an inferred ID and no detail URL. Treat it as provisional. Require fresh attributable discovery and an established numeric provider ID before the real bidding opens. If nothing qualifies, record the reason and next permitted check. Skip the force flag.

Set `issue_id` to the exact canonical ID from that approved calendar entry. Use the same ID for scoped refreshes and evidence. If an alias or route changes, inspect the current record and confirm that the selection remains covered by the approved trial. Respect changed opening dates. Preserve actual gaps.

### 2. Inspect and collect one issue

The scope uses one Chittorgarh ID and a matching issuer path. With scrapers off the dry run explains disabled work. For a view of live eligibility during the authorized time, set the flag on the **dry-run command alone**. This reads a snapshot and creates no claims or observations.

```sh
IPO_ENABLE_SCRAPERS=1 python -m ipo_intel.cli observe --issue "$issue_id" --dry-run
python -m ipo_intel.cli observation-lifecycle --issue "$issue_id"
```

Check `scope` and `plan`. Review due jobs during the current window. Only after confirming the routes, run the one-shot command.

```sh
IPO_ENABLE_SCRAPERS=1 python -m ipo_intel.cli observe --issue "$issue_id"
```

This command can perform both financial and subscription jobs. A linked subscription request may follow the issuer page. The trial guard permits only the selected issuer route, its matching numeric subscription path and the provider's robots file. Wait if the scope is narrower than what the command could do. Keep calendar checks separate. Scope limits collection and new checkpoint freezes. Routine derived expectation maintenance can still reconcile the whole store.

| Report | Operator action |
| --- | --- |
| Exit 0, complete or partial | Inspect supplied fields, their times, omissions and prior carried fields. A partial response is usable only for the supplied fields. |
| Exit 0, disabled or no detail attempts | Inspect `summary.reason` and `plan`. A lease, cooldown, completed window or no eligible job can explain an empty attempt list. An eligible checkpoint can still be recorded when no details are due. |
| Exit 1 or 2 | Read `summary.jobs`, `reason` and `next_retry`. Exit 1 includes fatal errors or all attempts failed. Exit 2 means usable work preceded or accompanied a failure or stop. The failure count covers recorded jobs only. A scope change before a claim can mean exit 1 with zero attempts. If scope changes during a refusal, read the job reason for the refusal and the summary reason for the scope change. Apply the applicable stop condition and window before deciding whether to resume. |
| `trial_issue_inactive` | Check the latest calendar-only result. A complete refresh removing the IPO ends collection for that selection. Its history and supported opening evidence remain available. Resume a visible selection only within the authorized scope and current window. |
| Identity or route changed | Inspect current discovery and reselect within the approved trial scope. Keep the original issue's history and preserve gaps. |
| Denial, challenge, robots failure or destination rejected | Check the failed job and summary reason. Dependent jobs stop for that invocation. A denial on a linked subscription page leaves any successful financials and prior subscription values available. Confirm permission and the next eligible window before any further request. |
| Checkpoint window passed while waiting | Inspect the lifecycle for an existing decision. Leave any missed checkpoint as a gap and resume only current eligible work. |
| Exit 2 with argparse usage | Check syntax. Use one numeric provider ID and manual mode. Keep the issue flag on the retry. |

SQLite can manage its own WAL and shared-memory sidecars even during read-only inspection. The scoped dry run opens the source read-only and initializes only an in-memory snapshot. A working store with committed WAL frames must retain its SQLite sidecars. Never delete or copy them separately as a recovery technique.

### 3. Record the evidence

Keep network and automation switches off for these operations. Use the vetted file formats in the [3D operator guide](03D-operations.md#evidence-entry-points). Record timing from actual evidence. Make clear when an operator assisted.

```sh
python -m ipo_intel.cli import-observation-evidence "$reviewed_schedule_file"
python -m ipo_intel.cli refresh-subscriptions --confirm "$confirmed_close_file"
python -m ipo_intel.cli refresh-outcomes "$verified_open_file"
python -m ipo_intel.cli observation-lifecycle --issue "$issue_id"
python -m ipo_intel.cli observation-quality --date-basis activity
```

Run each import when the evidence exists. Use the actual schedule and closing windows in the [live plan](03D-live.md#operator-sequence). A live multiple is not a confirmed milestone. Use the official NSE opening for NSE and dual listings. Use BSE for confirmed BSE-only listings. Subtract the final price per allotted share. Leave missing venue, date or price pending. Check the per-ID outcome even after exit 0. Keep earlier revisions, and use an explicit aware cutoff with `observation-lifecycle --as-of` to inspect a prior state. Do not issue a forecast.

### 4. Stop, back up and resume

Stop launching observation commands. Keep both switches off in new shells. If a command is still active, allow it to complete within its grant or stop the process and inspect the stored lease. Use read-only status and lifecycle to check what committed. Preserve true gaps and resume only the current eligible work. Do not restart a missed job by forcing it.

Use the approved private backup location. Take a daily copy and a copy after important confirmations or corrections when available. Use SQLite's backup API. Restore to a separate empty destination and compare integrity, foreign keys and the lifecycle at the same cutoff. The offline test demonstrates the copy and comparison. Missing extra backup is an operational gap. Preserve the working source and later writes.

Keep records and the bounded review index private. Return the actual result, stop reason or next eligible event. The real trial ends at the review decision in the [live plan](03D-live.md#l2--review-decision).
