# Phase 3C · Continuity and resume instructions

**Phase 3C merged in [PR #4](https://github.com/InfPenguin37/ipo-intelligence/pull/4) at `db5b5ca`.** See the [verification record](03C-acceptance.md#review-corrections-p20p23) for the seven reopened criteria at `e600241`. Use [3D continuity](03D-continuity.md) for the next assignment. The remainder of this file is historical.


## Current checkpoint

Astra reviewed `b863336` and reproduced four failures despite the 549 passing tests. Joy authorized Astra to implement the corrections, review the PR and merge. The [verification record](03C-acceptance.md#review-corrections-p20p23) lists the four commits and commands. Check the GitHub PR for merge status. No automation, deployment, model work or 3D execution is authorized.

Read the [master](README.md), [owner decisions](03B-owner-decisions.md), [ML pause](02-ml-deferred.md), [correction plan](03C-corrections.md) and [register](03C-acceptance.md). The [original plan](03C-reliability.md) supplies background requirements. Earlier implementation entries below are retained for traceability.

## Corrections queue

| Step | Primary rows | Work | State |
|---|---|---|---|
| A0 | R01–R02 regression | Verify base and reproduce P1–P7 | Reproduced |
| A1 | R03, R04, R11 | Shared decision, eligibility and amendment handling | Evidence recorded |
| A2 | R05, R06 | Cross-process contention and entry points | Evidence recorded |
| A3 | R08, R10, R12 | Lease expiry, takeover and bounded retries | Evidence recorded |
| B1 | R13, R14 | Host controls and real parser classification | Evidence recorded |
| B2 | R15, R17 | Partial components and per-field timing | Evidence recorded |
| C1 | R20–R23 | Reporting, redaction and failure rollback | Evidence recorded |
| C2 | R29 | Outbound disable controls | Evidence recorded |
| D1 | R25, R26 | Historical cache parity | Evidence recorded |
| D2 | R32 | Concurrent migration and independent restore | Evidence recorded |
| E1 | R33 | Integrated simulated trading day | Evidence recorded |
| E2 | All 36 | Regressions, evidence audit and independent review handoff | Evidence recorded |

## Safe start after authorization

1. Record Joy’s instruction. Check `git status --short --branch`, `git log -1 --oneline`, `git merge-base --is-ancestor 203afe6 HEAD` and `git merge-base --is-ancestor b623bb7 HEAD`. Preserve local edits and the ten original commits. If authorized, commit the planning documents separately. Avoid resetting, cleaning or recreating the branch.
2. Repeat the baseline below. Astra independently ran 352 passing tests in 22.27 seconds at `b623bb7`, plus the 3B guard and diff check. Reproduce P1–P7 with synthetic input. Record the first failure for each before implementation. Keep each future correction and its evidence traceable. Resume the first unfinished step, never the historical queue.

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
python -m pytest -q --tb=short tests/test_collection_reliability.py tests/test_calendar.py tests/test_parsers.py tests/test_owner_collection.py tests/test_observation_rehearsal.py tests/test_tracking.py tests/test_pipeline_cli_app.py tests/test_outcomes.py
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

## Historical initial implementation queue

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

At handoff rerun the full suite, previous guard, `git diff --check`, `git diff --cached --check` `git diff --check b623bb7...HEAD` and `git diff --check 203afe6...HEAD`. Inspect untracked files separately. Complete the [review template](03-automation.md#close-the-milestone). Stop for independent review. No new activation, ML, push, merge or 3D authorization follows from completing this document.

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

## Historical local verification · 26 December 2026

- Code revision `8644e05`, against merged base `203afe6`.
- Full existing Conda suite `PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 /Users/joy/miniconda3/envs/ipo-intel/bin/python -m pytest -q --tb=short` passed **352 tests in 20.87 seconds**. The focused reliability file passed 31 tests in 4.35 seconds.
- Recovery and simulation evidence is entirely local. Live provider behavior remains unverified. The client’s 90-second budget is cooperative between requests and while streaming. DNS and a read already in progress can outlast the remaining budget. An expired lease still fences database writes.
- Review remaining register rows in order. Some have partial coverage only, including cross-process overlap on every refresh path, structured report and redaction parity through every failure, evaluation time and filter combinations, and concurrent migration of older databases. All collector financials and subscriptions use the shared claim path. The per-host limit and leases coordinate users of the same SQLite store.
- Use the [operator runbook](03C-operations.md) for backup, disable and recovery. Review against `git diff 203afe6...8644e05`. No schedule was installed and no external services or production data participated. Owner acceptance, activation and 3D remain separately gated.

### A0 · Corrective baseline

Joy authorized A0 through E2 on the current local branch. Planning commit 0678c6a. The Conda baseline passed 352 tests in 25.78s. The seven permanent probes in tests/test_3c_corrections.py all failed on the original implementation as expected. Next is A1. Run individual probe nodes while developing until the owning sections are complete.

### A1 · Eligibility

Planner and dispatch now share applicable receipt, window, route and reservation checks. P3 and P4 passed and 249 tracking, reliability and rehearsal tests passed before the additive context check. Route and session changes reset a superseded retry budget while preserving a live lease and host restrictions. Additional boundary and amendment evidence remains open. Next is A2.

### A2 · Concurrent collection

Three file-backed subprocess cases passed for calendar, subscriptions and financials, plus P3/P4. The losing worker reports busy while the winner waits in transport and an unrelated write commits. Equivalent canonical and aliased claims share the live reservation check. The real Streamlit/CLI overlap and reverse winning-order matrix remain open. Next is A3.

### A3 · Deadline and lease recovery

P5 now passes. A worker returning after its lease reports failure, records abandonment only while its token still owns the row, and reaches explicit exhaustion after three expired attempts. Replaced workers cannot change the new owner's data or attempt log. Managed requests recheck time immediately before dispatch, on body completion and after parsing. All 31 existing reliability tests passed. Remaining evidence includes distinct process-exit stages and timed transport tests. Next is B1.

### B1 · Response classification

Strict subscription retrieval distinguishes unrecognized pages from recognized tables with missing values. P1, parser and reliability checks passed (56 tests). Managed same-host redirects honor destination robots rules, and expired Retry-After dates use a fallback delay. The extended concurrent host/provider matrix is still open. Next is B2.

### B2 · Calendar components and receipt timing

P2 now passes with the first scope retained and a mixed result when the second scope is rate-limited. Calendar rows use individual component receipt times, and additive ingestion metadata fences them from historical readers before commit. Calendar, tracking and correction checks passed (208 tests, with P6/P7 reserved for their own steps). The larger scope/failure cross-product remains open. Next is C1.

### C1 · Run reports and rollback

Operational quality now emits safe historical error codes while keeping the original SQLite text. Calendar run entries report per-scope results and count changed IPO projections rather than staging writes. The real CLI returned 0 for complete work and 2 for mixed work. A trigger during subscription persistence produced fatal JSON with exit 1, preserved a prior financial commit and allowed recovery after expiry. Nine focused cases passed. The wider reporting and redaction matrix stays open. Next is C2.

### C2 · Global switch

The diagnostic command now gates before constructing a client. Both HTTP paths check the live switch at dispatch, including a test that disables it after robots evaluation. P6, the flag-transition check and existing CLI/app and reliability coverage passed (57 tests). The absolute all-entry-point and raw-file matrix remains open. Next is D1.

### D1 · Evaluation cache

The existing recorded-forecast fixture now alternates stores, checkpoint, artifact, tier, date ranges and explicit cutoffs using one cache, comparing each result to fresh evaluation. The clock crossing into an effective result without a write also passed. The equivalent-refresh scoring and correction case is still covered. Two targeted tests passed. Concurrent mutation during a cached read and the remaining independent dependency cases stay open. Next is D2.

### D2 · Concurrent upgrade and restore

Two independent processes opened and initialized the same disposable WAL backup of the 4bf30b2 schema. Both integrity checks passed, the IPO rows survived repeated reopen and a separately restored copy retained the original layout. The focused concurrent-upgrade test and previous rehearsal suite passed 27 tests. A restore using an earlier executable and all legacy variants under contention remain open. Next is E1.

### E1 · Integrated calendar and bidding recovery

The year-boundary CLI timeline used the real runner, parsers and managed HTTP adapter with a fake transport. Ten scheduled checks sent 17 physical requests in 0.235 seconds, with zero additional SQLite pages in that run. It covered two offers, partial calendar with 429, after-cooldown recovery, one issue timing out, retry, no-op, disabled then enabled, and offline through close. No subscription history or predictions were fabricated. Crash and competing-worker cases are separate tests. The integrated fixture does not yet combine all E1 fault modes, so R33 stays open. Next is E2.

### E2 · Targeted follow-up checks

Added explicit subprocess exits immediately after claim and fetch, plus the existing in-transaction and after-commit exits. Added return-success and return-error races against a completed replacement, a provider pause across a half-hour boundary, direct disabled CLI transport traps and a failed error-log transaction with recovery. Calendar ancillary failures now preserve the first scope for 429, 403, timeout and invalid JSON, and permanent failures skip automatic retries. Stored source labels are sanitized on operational output. Full suite rerun follows this commit.

### Corrective handoff

- Tested code revision `9679da2` on `phase-3c-reliability`. Planning was committed separately in `0678c6a`. The original baseline remains `b623bb7`, with merged base `203afe6`.
- The full existing Conda suite passed **385 tests in 34.57 seconds**. See **Safe start** for the command. The strict Phase 3B acceptance guard and committed diff checks against both bases passed.
- Independently reopened a disposable WAL backup from the 4bf30b2 fixture using the merged 3B executable from `203afe6`. The historical IPO row and SQLite integrity check passed. Concurrent initialization used current code in a separate test.
- All seven review probes pass. R08, R10 and R23 are newly evidenced. **18 rows remain open**, with exact residual cases listed in the [register](03C-acceptance.md). Examples include the actual Streamlit/CLI contention pairing, a stalled managed response, concurrent mutation during evaluation, and one integrated rehearsal combining a worker exit with provider failures. These rows still require verified evidence before recommending acceptance.
- HTTP deadlines remain cooperative. In-progress DNS or a blocking read can overrun the budget. The lease fences late results. Latest successful retrieval and last complete calendar retrieval still have distinct meanings.
- Review diff `git diff b623bb7...9679da2`. Stop for Astra. The scope remains local observation at ₹0. ML, automation activation, remote actions and Phase 3D remain gated.

### S0 · Final correction baseline

Joy authorized S0–S11 on the local branch. Baseline `eb8f7e2` contains `203afe6` and `b623bb7`. The full existing Conda suite passed **385 tests in 38.11 seconds**. Test setup in `tests/conftest.py` isolates storage and forbids real HTTP. The plan is in `30d5b66`. R01–R02 retain baseline evidence. Start S1 with P9 and P10 in `tests/test_3c_corrections.py`.

### S1 · Shared eligibility and attempt scope

Implementation `863de18`. Both P9/P10 failed at baseline and now pass. The timing matrix, financial discovery/completion/material revision and both probes passed (7 focused cases). The broader correction, reliability, owner collection and tracking run passed 279 tests before the additional financial matrix case. Shared decisions now drive dispatch and previews. The additive refresh-log context preserves legacy log rows and links new attempts to windows with separate ingestion time. R03/R04/R11 have additional evidence. Verified-session and in-flight identity subcases still need dedicated evidence. Continue with S2 concurrency.

### S2 · Shared ownership

Implementation `2b96709`. The focused contention run passed eight cases across all three jobs, both CLI/AppTest winning orders, unrelated offer progress and expired-owner replacement. The forced alias probe passed separately. R05 has same-job process and distinct-offer progress evidence. R06 has paired CLI/Streamlit and forced alias evidence. The alias-remap race and a lock-wait completion race still need separate proof. Continue with S3 and P11.

### S3 · Shared deadline

Implementation `2a58c49`. P11 failed before implementation (95-second parse committed), then passed. The seven-case deadline/retry/lease/year-boundary selection passed. Managed 408, 503, synthetic blocking timeout and stalled stream each dispatch at 0/5/15 minutes over reopened stores and exhaust once. A single monotonic budget now starts at claim and is checked after parsing and before commit. DNS and socket calls already in progress are still cooperative. Begin S4 with P8/P13.

### S4 · Provider deadlines and decoding

Implementation `45a0d3d`. At baseline all five P8/P13 inputs failed. Afterward the correction, reliability and parser suites passed 109 cases, and the expanded structural check passed eight targeted cases. Recognized sparse categories retain omissions; structural financial evidence is required. A cross-slot Retry-After is displayed independently of local backoff. R13/R14 retain partial evidence pending the shared-host and denial matrix. Proceed to S5 and verify P12 across history and quality.

### S5 · Calendar membership and history

Implementation `dda743f`. P12 still failed in daily quality after the S1 planner correction. With committed ingestion filtering it now passes across visibility, plan and quality. The January/December matrix exercises a valid empty first scope, each secondary failure and complete recovery. The focused calendar, owner and migration rehearsal run passed 117 cases. Calendar visibility events retain same-time ordering without overwriting legacy rows. A deliberate refresh after success starts a fresh retry budget. Continue with S6 and P15.

### S6 · Committed results

Implementation `c715531`. P15 reproduced before the fix and passed afterward. The targeted CLI tests passed for busy/pending, new error capture and equal-time attempts, alongside JSON/CSV receipt parity. An intermediate 118-case run found an import regression in grouping per-field receipts. The fix preserves grouped manual-import receipts and uses separately committed field names for managed attempts. R20/R21/R22 gained evidence. Broader UI and export redaction remains for final audit. Continue with S7 and P14.

### S7 · Outbound live switch

Implementation `f14f013`. P14 reproduced in the ordinary client's automatic redirect handling; the CLI/transport/switch selection now passes 13 cases. Redirects and ordinary retries check the switch before each dispatch and managed requests keep their separate attempt budget. The disabled watch and actual Streamlit shell exercise uses a lowest-layer trap and creates no raw files. R29 gains those cases. Continue with the read-only evaluation checks in S8.

### S8 · Historical evaluation snapshot

Test commit `c95fbc0`. The focused stored-forecast fixture passed. It verifies cache parity during a WAL commit between input reads, then detects the new final price on the next read. Separate stored forecast and inventory changes invalidate the view. Earlier tests preserve the NSE benchmark, cutoff and view isolation. No model artifact was loaded. R25/R26 gain this evidence. Continue with S9 backup and migration.

### S9 · SQLite upgrade and restore

Implementation `604e45a`. Twenty-three migration/restore tests passed, including competing processes on the six checked-in historical SQL schemas and rollback of deliberately interrupted DDL. Upgrades now commit schema and history changes together. Separate disposable WAL copies generated and restored with archived code at `203afe6` and `eb8f7e2` both retained the exact IPO row and passed integrity checks. Current code opened the candidate copies successfully. No live database used. Next is S10.

### S10 · Bidding-day rehearsal

Test commit `817182c`. The ordinary-day and year-boundary CLI rehearsals passed. The ordinary simulation covered 10h10m in 4.134s, with 114 completed invocations (111 exit 0, two exit 2, one exit 1), 50 HTTP calls plus two by the crashed worker, cross-slot cooldown to 11:01, and recovery five minutes after the in-transaction worker exit. The second IPO progressed while that lease was active. Main/WAL sizes were 380,928/8,272 bytes initially and 380,928/1,610,952 at the final checkpoint, with page count 93 → 99. Earlier successful values survived outages. A missed close remained unavailable. The year-boundary simulation made 17 requests in ten checks. Both runs were offline. Proceed to S11 acceptance audit.

### S11 · Final local verification

- Joy authorized the final correction pass on `phase-3c-reliability`. Plan commit `30d5b66`. Implementation and test history remains separated. Reviewed baseline `eb8f7e2`, first 3C submission `b623bb7`, and merged 3B base `203afe6`.
- Commit `21f6e9c` adds the alias-remap and lifecycle transitions, both host branches, direct and redirected denial, stable completion order, verified endpoints, weekend and midnight parity, real CLI empty and safe diagnostics, zero-request cache provenance, and stored decision mapping. The first full recheck found one test still expected raw exception text. That assertion now checks the documented controlled error code. The next full run passed 448 cases.
- Final tested revision `d14f415`. The full Conda command in **Safe start** passed **449 tests in 44.56 seconds**, with no skips or failures. The repeated concurrency selection passed **9 tests twice** with both winning orders. Strict 3B guard, staged/working/committed diff checks and the 36-row 3C register audit passed. The 3B guard only checks 3B. P1–P15 have permanent regression coverage. All 36 rows have implementation evidence; Astra’s disposition is pending.
- On the final ordinary-day rehearsal, 115 invocations completed (112 exit 0, one exit 1, two exit 2). They generated 51 HTTP calls plus two from the worker killed during a transaction. One live CLI contender ran while another held the same half-hour subscription lease. The independent offer completed, and abandoned work recovered five minutes after the exit. A missed close stayed missing. Simulated duration 10h10m, elapsed 3.711s. SQLite changed from 93 to 99 pages, 380,928 main bytes throughout, and 8,272 to 1,610,952 WAL bytes. The year-boundary scenario ran ten checks with 17 mocked requests and 0.296s elapsed.
- SQLite upgrade and restore were rehearsed with copies only. The live provider and production database were outside this scope. A blocking DNS/socket operation can outlast the cooperative deadline. Lease and deadline checks prevent committing expired work. Legacy records without new metadata keep their original time semantics.
- Stop for Astra’s independent review, then Joy’s acceptance decision. No scheduler activated, remote change, deployment, package installation, Phase 3D or ML work. Forecasts remain withheld and recorded history is retained.

### F0 · Baseline and reproductions

Plan commit `0d82b85`. Conda pytest passed 449 tests in 42.53 seconds before the new probes. `pytest -q --tb=short tests/test_3c_reliability_closure.py` then failed all four probes at the expected assertions or unsupported-codec exception. Next run the same file with `-k p16` after F1.

### F1 · Decode managed responses

`pytest -q --tb=short tests/test_3c_reliability_closure.py -k 'p16 or decoding or robots'` passed ten cases. Unsupported metadata, non-text codecs and invalid bytes are terminal. Supported explicit encodings and UTF BOMs decode successfully. Real CLI emits terminal job JSON. Mixed independent work is exercised in F5. Next protect claims with the P17 matrix.

### F2 · Protect ownership

The `p17 or live_claim or historical_preview or guarded_claim or compete or processes_share or expired_worker or p12` selection across the closure and earlier correction tests passed 65 cases. Real CLI/AppTest and separate process races retained. The guarded upsert preserves the active token even with a stale advisory result. No schema change. Next exercise calendar failure classification in F3.

### F3 · Keep calendar failure classifications

The `p18 or calendar_component_retry_matrix or timeline or bidding_day or p2` selection passed 18 tests. It covers terminal primary and fallback combinations, valid partial results, no-fallback access failures, restart and skipping an optional HTML path already found structurally unusable. Total failures now report component outcomes. Next add receipt cutoffs for F4.

### F4 · Bound historical reporting

The `p19 or carry or quality` selection in the closure and owner tests passed 15 cases. Both detail types use receipt observation, ingestion and capture order. IST midnight excludes late ingestion through the real CLI. Overwritten live values are omitted without retaining older intraday values. Next verify combined behaviour in F5.

### F5 · Combined behaviour

The closure file passed 96 tests before the added tie and recovery cases. A five-offer real CLI run used 12 mocked requests over 29 simulated minutes. A subprocess contended with a 1 ms earlier clock and sent no request. The terminal response left four independent successes, then a no-op and next-slot recovery. Historical output excluded the recovered field. Separate same-timestamp managed and imported captures retain their own field sets. A scheduled next-window and a deliberate manual refresh both recovered a repaired calendar. Proceed to F6.

### F6 · Verification and API compatibility

The first broad Conda run exposed one direct parser contract regression. The existing discovery method keeps its human-readable error while the managed calendar classifies it at the fallback boundary. The shared decoder also detects a challenge on robots responses before data dispatch. Targeted parser, retry and robots checks passed 17 cases. The 66-case contention selection passed three rounds. Rerun the full Conda suite on this revision before completing F7.

### F6/F7 · Final verification and review handoff

On tested revision `6824fa1`, full Conda pytest passed 549 tests in 43.98s, and the affected consumer and migration suites passed 296 in 13.79s. The strict 3B guard and diff checks passed. The register audit confirmed 36 unique evidenced criteria and resolved test names and roadmap links. Rehearsal counters, commit history and limitations are in `03C-reliability-closure-review.md`. No schema change. Next action is Astra’s independent review, with Phase 3D and automation still gated.
