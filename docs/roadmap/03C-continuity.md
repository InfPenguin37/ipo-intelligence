# Phase 3C · Continuity and resume instructions

## Current checkpoint

**Phase 3C handoff for Astra’s independent review.** Branch `phase-3c-reliability`. Tested code at `8644e05`. Joy authorized implementation through 3C.7 and asked Sol to stop here for Astra. The [acceptance register](03C-acceptance.md) still has open cases. Approval is pending. Do not resume an old 3B correction checklist.

- Approved baseline is [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3), merged at `203afe6`. The previous independent result was 321 passing tests at `b80aa2e`. That is historical 3B evidence. Establish a fresh baseline before changes.
- Planning checkout was `review/phase-2-handoff` at `94409ef`. It had the same tracked tree as local `origin/main` at `203afe6` before planning. Local `main` was behind. Recheck all references. Preserve local planning files and unrelated edits.
- Read [master](README.md), [owner decisions](03B-owner-decisions.md), [ML deferral](02-ml-deferred.md), [plan](03C-reliability.md) and [register](03C-acceptance.md). The register supplies expected results. This log supplies actual results. Keep the accepted 3B record intact.

## Safe start after authorization

1. Record Joy’s instruction, scope, target date if supplied and current branch. Use `git status --short --branch`, `git log -1 --oneline`, `git log -1 --oneline origin/main` and `git merge-base --is-ancestor 203afe6 origin/main`. No network is needed if the verified base is already local. Do not reset, clean, delete, stash or overwrite user work.
2. On the first implementation session create a fresh local feature branch from the approved base, for example `git switch -c phase-3c-reliability origin/main`, only if changes carry safely. If the plan has since been committed, use a descendant containing the plan and merged baseline. If already on a 3C branch, resume it. Verify all three 3C files and links survived. Where authorized, save the planning changes separately before application edits. Stage named files only.
3. Use the existing Conda environment. Run from the repository root in a clean shell. Verify tests use temporary storage and mocked transports. Do not point experiments at user data. Record the baseline commands and actual output.

```bash
conda activate ipo-intel
export PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pytest -q --tb=short
python scripts/check_3b_acceptance.py --require-closure
git diff --check
```

If Conda shell activation is unavailable, use the existing `/Users/joy/miniconda3/envs/ipo-intel/bin/python` in place of `python` with the same exports. Never install dependencies. The 3B checker guards the previous register only.

4. Focused regression command, supplemented with the new reliability test paths and targeted node IDs as they are created.

```bash
python -m pytest -q --tb=short tests/test_calendar.py tests/test_parsers.py tests/test_owner_collection.py tests/test_observation_rehearsal.py tests/test_tracking.py tests/test_pipeline_cli_app.py tests/test_outcomes.py
```

5. For isolated CLI checks use a separate shell with the same Conda and Python exports. Keep live access off. Use injected mock transport in tests for enabled paths. Do not run a live probe or install a scheduler.

```bash
export IPO_HOME="$(mktemp -d)"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/research/forecast_ledger.csv"
export IPO_ENABLE_SCRAPERS=0
cp -R seed "$IPO_HOME/"
python -m ipo_intel.cli observe --dry-run
```

6. After each section record its implementation/test commit, mark only evidenced rows in the register and save continuity before moving on. If interrupted mid-section, update the active checkpoint with unfinished files, last failure and next exact command. Resume by inspecting status and diffs, rerunning that case and verifying earlier evidence. Never assume an unchecked section is complete.

## Execution queue

| Section | Register | State | Evidence or next action |
|---|---|---|---|
| 3C.1 Contracts | R01–R04 | Baseline recorded | `82f365f`, 321 passing tests |
| 3C.2 Reservations | R05–R11 | Implemented, evidence partial | `a91e85f`, `721925c` |
| 3C.3 Transport | R12–R18 | Implemented, evidence partial | `4297e2a`, `8644e05` |
| 3C.4 Results | R19–R23 | Implemented, evidence partial | `c6c8727`, `721925c` |
| 3C.5 Evaluation | R24–R27 | Implemented, evidence partial | `aaf69d9` |
| 3C.6 Controls | R28–R31 | Implemented, evidence partial | `0cd40c8` |
| 3C.7 Handoff | R32–R36 | Handoff | `721925c`, `8644e05` |

## Entry template

Copy for each section or interruption. Keep prior results dated. Use a follow-up documentation commit to reference an implementation SHA without amending it.

- Date, owner authorization, active section, branch and tested SHA
- Changed files and completed register IDs
- Reproduction command, expected versus actual result, failures and skips
- Network calls simulated, database fixture, time and storage measurements if relevant
- Outstanding risk or blocker, uncommitted work and next exact command

At handoff rerun the full suite, previous guard, `git diff --check`, `git diff --cached --check` and `git diff --check 203afe6...HEAD`. Inspect untracked files separately. Complete the [review template](03-automation.md#close-the-milestone). Stop for independent review. No new activation, ML, push, merge or 3D authorization follows from completing this document.

## 3C.1 · Baseline and execution map

Planning commit 09854b3 on PR #3 merge 203afe6. The full Conda baseline passed 321 tests in 19.60 seconds. tests/conftest.py isolates runtime paths. The observer plans in observation_jobs and dispatches through operations.refresh_calendar and refresh_details. Manual CLI uses those same shared functions, including force, and Streamlit uses refresh_calendar. CSV/JSON imports are local writes. Dry run uses a read-only source backup into memory. PoliteSession retries and raw cache need managed behavior. Evaluation is in tracking and Streamlit. Reuse plan_jobs, calendar_refresh_deadline, detail_window and financial_refresh_window for business eligibility. A lease claim is a job attempt. Individual HTTP dispatches are request counts. Use UTC receipt and expiry timestamps, plus monotonic duration. Next: reservations and recovery tests.

## 3C.2 · SQLite reservations

Shared operations claim by job and canonical issue, with one active lease across windows and the normalized window on its row. The completion transaction fences the worker and commits business writes with lease state. Focused suite including tests/test_collection_reliability.py passed 237 tests in 12.75 seconds. A second connection could read during the first refresh and did not fetch. An expired token could not change its replacement. Existing timing fixtures now model amendments inside a lease and interrupted transaction recovery after expiry. Process-kill and lock-wait cases still need their own evidence. Next: managed HTTP transport.

## 3C.3 · Managed HTTP

Managed observations use zero adapter retries, bounded streaming, host slots and persisted Retry-After. Calendar and cached detail receipts carry retrieval times. Managed traffic avoids the raw writer. Parser/tracking/reliability suite passed 218 tests before the added HTTP test. tests/test_collection_reliability.py verifies a 429 defers a second job after database reopen without a second HTTP request. Connect and idle-read timeouts are enforced by requests. DNS and a blocking read already in progress cannot be reliably cancelled at the application deadline. Next: structured job results.

## 3C.4 · Structured results

Observe retains its previous result fields and adds a versioned summary with job timestamps, real attempts, reason and retry metadata. Provider failures continue through the batch. SQLite errors abort with a sanitized JSON reason. The focused CLI, owner collection, rehearsal and reliability suite passed 70 tests in 8.12 seconds before the separate CLI exit-code cases. Those cases verify 0/1/2 through cli.main. The full per-field reporting and redaction matrix still needs execution. Next: evaluation caching.

## 3C.5 · Historical evaluation cache

The Streamlit session cache now uses resolved evaluation inputs from one read transaction with filters and cutoff. It avoids rescoring when only unrelated rows change. tests/test_pipeline_cli_app.py instruments scorer calls across unchanged renders and irrelevant table mutations. tests/test_tracking.py compares cached and fresh output before and after an NSE price correction and verifies the frozen forecast is unchanged. Both targeted cases passed. Broader cutoff and dependency combinations remain for handoff. Next: scheduled invocation controls and runbook.

## 3C.6 · Invocation controls

Scheduled collection requires IPO_ENABLE_AUTOMATION=1 and IPO_ENABLE_SCRAPERS=1. A disabled scheduled command returns before opening the store. Managed HTTP checks controls before each request. The reliability tests cover all four flag combinations and a dry run against a missing database. The separate operator runbook covers local commands, a proposed schedule and stop/recovery. No schedule was installed. Next: migration and recovery evidence, full suite and independent review handoff.

## 3C.7 · Recovery rehearsal and handoff

Added process-exit tests around the write commit, an external SQLite lock test, WAL backup/reopen, mixed ten-issue retry, cached-page boundaries with linked and inline responses, and a simulated seven-hour bidding day with a three-hour outage. The replay made ten fake fetch calls (one calendar, one financial, eight subscriptions), completed in 0.198 seconds and grew the already allocated database file by zero bytes in that run. The focused test_collection_reliability.py run passed 22 tests. Existing original-schema restore and interrupted migration cases remain in test_observation_rehearsal.py. Receipt ingestion and managed error redaction are covered by the final suite command below. Open rows remain explicit and need additional evidence before sign-off.

## 3C.7 · Follow-up cases

Added concurrent detail claims for financials and subscriptions, a 07:00 IST key test, a fatal CLI error test, a calendar retry budget across reopen, all three Retry-After formats, and robots denial before a data request. The 31-test reliability file passed in 4.35 seconds. Fixed financial receipt visibility during the gap between fetching and ingestion by storing the statement payload against its receipt when the times differ. The historical 3B lifecycle also verifies unchanged frozen decisions and zero new predictions after outcome correction.

## Final local verification · 26 December 2026

- Code revision `8644e05`, against merged base `203afe6`.
- Full existing Conda suite `PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 /Users/joy/miniconda3/envs/ipo-intel/bin/python -m pytest -q --tb=short` passed **352 tests in 20.87 seconds**. The focused reliability file passed 31 tests in 4.35 seconds.
- Recovery and simulation evidence is entirely local. Live provider behavior remains unverified. The client’s 90-second budget is cooperative between requests and while streaming. DNS and a read already in progress can outlast the remaining budget. An expired lease still fences database writes.
- Review remaining register rows in order. Some have partial coverage only, including cross-process overlap on every refresh path, structured report and redaction parity through every failure, evaluation time and filter combinations, and concurrent migration of older databases. All collector financials and subscriptions use the shared claim path. The per-host limit and leases coordinate users of the same SQLite store.
- Use the [operator runbook](03C-operations.md) for backup, disable and recovery. Review against `git diff 203afe6...8644e05`. No schedule was installed and no external services or production data participated. Owner acceptance, activation and 3D remain separately gated.
