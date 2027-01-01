# T · Prepare the supervised trial offline

**Initial specification · T0–T5 implemented, changes requested.** Resume at [TC0–TC8](06-01-corrections.md) using the [corrective prompt](06-continuity.md#sol-corrective-pass) and [T01–T12](06-acceptance.md#t--offline-trial-tools). The original goal remains an operator who can discover the mainboard calendar, select one ID and run only that issue's eligible detail jobs. Everything in this milestone uses fictional records and intercepted requests.

## T0 · Protect the baseline

- Start with the [working agreement](README.md#working-agreement), [collection decisions](03B-owner-decisions.md), [ML hold](02-ml-deferred.md), [3C limits](03C-operations.md), [3D.1 runbook](03D-operations.md) and [prospective trial](03D-live.md). The old multiday example is an offline fixture. Keep its ID, timestamps and storage out of a real trial.
- Follow the branch, Conda and log steps in [continuity](06-continuity.md). Record starting SHA, staged and unstaged state, Python and SQLite versions, available test tools and full baseline. Add `docs/roadmap/06-01-review.md` at handoff. Never alter the original 3D.1 review numbers.
- Inspect the call chain below before choosing files. Demonstrate current behavior first. No UI changes, dependencies, scheduler, migrations, issuer allowlist database, new service, account or generalized workflow engine. Target a small extension of the existing CLI and one shared job path.

| Existing path | What to use and what can go wrong |
| --- | --- |
| [Configuration](../../src/ipo_intel/config.py) and [Store](../../src/ipo_intel/store.py) | Paths bind at import. Without IPO_HOME the project can become the data root. Scrapers default on. Store initialization may write. read_snapshot can initialize an empty in-memory store when the file is missing. Test existence first where the new scoped operation requires a store. |
| [CLI](../../src/ipo_intel/cli.py) | refresh-calendar --skip-details exists. Omitting the switch may refresh multiple issuers. _cmd_observe handles dry run, scheduled guard and the manual writer. _cmd_observation_read uses a snapshot. Preserve existing commands and JSON shapes. |
| [Planner](../../src/ipo_intel/observation_jobs.py) | observe_once may run the calendar, re-plan, collect every due issuer, freeze applicable decisions and reconcile expectations. plan_jobs has different historical and live ownership semantics. Filtering printed output cannot restrict requests. |
| [Operations](../../src/ipo_intel/operations.py) | Use tracked_issues, tracked_issue, canonical_issue, collection_decision and refresh_details(issue_ids=…). The detail loop resolves aliases, claims a lease and verifies scope before commit. None means all. An empty selection must never become None. |
| [Transport](../../src/ipo_intel/fetchers/http.py) and [parser](../../src/ipo_intel/fetchers/chittorgarh.py) | Keep ObservationSession, robots, destination checks, timeout, rate limits and the existing detail cache. Mock at transport, including robots, issuer page, validated subscription link and failure responses. A local HTTP server may be used for existing isolated tests. No outbound traffic. |
| [Evidence](../../src/ipo_intel/collection_evidence.py), [tracking](../../src/ipo_intel/tracking.py) and [lifecycle](../../src/ipo_intel/lifecycle.py) | Use original receipt order, schedule, decision, settlement and report functions. Preserve operator confirmation and correction rules. Never generate predictions or promote an ordinary reading to a milestone. |

## T1 · Write the failing cases first

Add a focused module such as `tests/test_6_trial_scope.py`. Extend existing fixtures where that keeps the real parser and CLI in play. Reuse the [3D multiday fixture](../../tests/test_3d_lifecycle.py), [bidding day tests](../../tests/test_3c_bidding_day.py) and [lease tests](../../tests/test_3c_reliability_closure.py). Prefer a single shared fixture to a second fake collector.

1. In a disposable root at a fixed aware time, produce two issuers A and B with different stable numeric provider IDs and approved-looking **invented** URLs. Include same-name variants and a provisional name-only record. Give A and B due jobs and supported sessions. In a separate run make the calendar itself due.
2. Count actual outgoing requests at the intercepted session and inspect committed rows from another connection. Demonstrate that ordinary observe can contact both and the calendar, and that calendar-only discovery does not fetch details. These are controls, not defects. Count shared robots requests separately.
3. Add scoped dry-run and execution tests against the proposed syntax below. Record the original parser failure or observed functional gap. A test that fails before the fixture is prepared proves nothing. Check B's existing opportunity records, claim and frozen decision state before and after the scoped call. Commit tests separately.
4. Before the fix capture exit code, parsed JSON or parser error, request sequence, state delta and test IDs. Retain the default-path controls permanently.

## T2 · One explicit scope

The following is **proposed syntax** for Sol to implement offline. At `938d94a` the CLI help confirms that observe only supports --dry-run and --scheduled. The issue flag belongs to observation-lifecycle today. Never drop the selection and retry broad observe after an unrecognized argument. These examples grant no source access.

| Invocation | Contract |
| --- | --- |
| `observe`, `observe --dry-run`, `observe --scheduled` | Keep current behavior when no issue was supplied, including existing disable gates and response format. |
| `refresh-calendar --skip-details` | Existing global calendar-only operation. Keep its partial/full and year-boundary behavior. Use the returned items and their IDs, last full time, fresh attempt and provisional entries. |
| `observe --issue ID --dry-run` | Existing DB required. Return the target's current plan and reasons, no calendar or unrelated work offered as executable. No writer, claims, source calls, setup directories or future jobs queued. Respect disabled state. |
| `observe --issue ID` | Manual, single invocation. Never run calendar discovery or unrelated detail jobs. Only today's eligible financial and subscription work for the target, within the existing planner's rules. Freeze its eligible checkpoints through the existing path only. Report skipped and partial work truthfully. |
| `observe --issue ID --scheduled` | Reject the combination before I/O. Scheduler design is separate. Do not change existing scheduled invocations. |

- Add a single optional argument to the existing observe parser. Require exactly one nonblank canonical ID from the current calendar, e.g. `chittorgarh:50` **only in tests**. Do not accept an issuer name, URL, wildcard, raw SQL, list, empty or repeated argument. Reject an unknown, provisional, ambiguous or superseded identity. Report a safe reason for changed identity and require fresh selection. Do not silently transfer operator scope to a different key. Existing automatic field and identity updates continue unchanged.
- Fail before the writable Store for invalid input, missing/unreadable DB or a disabled scoped invocation. Use an explicit isolated IPO_HOME for the new path. No automatic creation when a selected issue cannot exist. Syntax errors use argparse exit 2. Unknown IDs and missing store use a controlled JSON failure and exit 1. A valid disabled or ineligible invocation can skip with exit 0 and a specific reason. Do not echo inputs, raw errors, full URLs or local paths.
- Require explicit `IPO_ENABLE_SCRAPERS=1` for new scoped writes. Do not rely on the permissive legacy default. Keep `IPO_ENABLE_AUTOMATION=0` in trial shells. The dry run may inspect eligibility with the switch enabled but must never fetch or mutate. In tests exercise unset, disabled and enabled separately. Leave legacy behavior outside the new mode unchanged.
- Preserve the successful observe summary contract. Add a small scoped descriptor only to the new invocation, with canonical issue, manual mode, calendar excluded and any skip reason. Report the selected jobs and their results. Keep event counts, full/partial distinctions, deferred reasons and existing error semantics. Existing read-only quality and lifecycle commands remain available to inspect wider history. Do not include other issuers in the scoped plan or result. No copy of the CLI report enters the website.
- Use one shared scope predicate for dry-run and actual execution. Decide based on actual time and eligibility each time. A dry run confers no lease or guarantee. Do not invent an as-of option for writes. Keep historical reports as they are.

## T3 · Apply scope before side effects

1. Reuse observe_once with an optional keyword scope or a comparably small shared path. Keep default calls source-compatible. In scoped mode skip calendar even if overdue. At each re-plan intersect the due set with the selected ID **before** HTTP, claim or detail cache work. Use an explicit singleton set or skip entirely. Preserve each job's window and retry budget.
2. Recheck the canonical mapping, issue availability and approved route when admitting work, at the existing request guard and before committing. Guard against an alias changing between selection and refresh_details resolving its input. An alias to B must not trigger B's request or commit A's data to B. Stop the affected operation using existing safe claim handling. Keep leases, source restrictions and failure isolation shared with default runs. Never hold the SQLite write lock over network I/O. Keep the original provider clock, cutoffs and retry deadlines. If the current monitor can accept a raw reading without session proof, keep its unverified label and exclude it from documented events. Test that case.
3. Limit new freezes to A. Existing global reconciliation calculates a complete set of applicable signatures then supersedes missing signatures. **Do not pass a filtered list into that global sweep.** Preserve whole-store derived maintenance and explain its scope in the runbook. If scoping reconciliation is essential, constrain both creation and retirement, including aliases, and prove parity. Do not delete or revise B's evidence because B was outside scope.
4. Do not bypass managed provider controls to make a run pass. A permitted subscription job may need the issuer page and the validated link. Do not assume one job equals one HTTP request. Reuse detail bytes only within the existing run lifetime. Check a delayed response beyond the session and a second process holding the same job.
5. Reuse source facts as supplied. Test QIB 12 to 0, a decrease and a negative value, with retail omitted. Retail keeps its prior value, source and receipt time. A failed request changes attempt metadata only. No permanent intraday series in reports, request logs, backups or repeated exports.

## T4 · Run the complete operator sequence

Use the real CLI with a controlled clock, isolated SQLite files and mocked transport. Use a subprocess for argument parsing, environment isolation, perspective after restart and real file operations. In-process testing is sufficient for low-level fault injection. Record the precise boundary. Never rely on a parent monkeypatch to protect a child process.

- Discover A and B before bidding using calendar-only mode. Include a separate January test with current and prior year components and partial fallback. Verify actual request counts and IDs in both report and store.
- Inspect the plan, import a sourced fictional schedule and terms, run A before opening, exercise applicable bidding windows, omit one optional reading, confirm documented daily and final values, and inspect the frozen evidence. Exercise a delay, shutdown, retry and a second independent connection. Do not run catch-up work.
- Import a split outcome. Use ₹98, an NSE opening of ₹120 and a different BSE price on a dual listing. Expect pending before the NSE receipt, then +₹22 and +22.45% displayed. Test a later correction to ₹121 producing +₹23 and +23.47%. Earlier cutoff remains +₹22. Confirm BSE-only, loss, zero and unavailable examples with the shared tests.
- Reopen in a new process. Compare lifecycle, opportunity and decision evidence, selected field source/times, no B detail activity and no new forecast records. Make a WAL-aware SQLite backup, restore separately and compare again at one cutoff. Never point restore at the working DB.
- Write an operator card at `docs/roadmap/03D-trial-card.md`. Give the exact tested command sequence, location checks, meaning of exit codes and result fields, what to provide manually, when to wait, how to stop and how to resume. Split simulation and future live instructions. No real paths, evidence, secrets, new launcher or scheduler. Link it from the [live plan](03D-live.md) only once tested.

## T5 · Verification and handoff

Run the [isolated full verification](06-continuity.md#verification-for-coding-assignments) before and after. In the same disposable test environment add the following. Adjust the new module name if necessary and record actual commands. Repeat the new scope, ownership and restart cases three times with fresh paths and event barriers.

```sh
python -m pytest -q --tb=short tests/test_6_trial_scope.py tests/test_3d_*.py
python -m pytest -q --tb=short tests/test_owner_collection.py tests/test_collection_reliability.py tests/test_3c_*.py tests/test_tracking.py
python -m pytest -q --tb=short tests/test_pipeline_cli_app.py
python scripts/check_3b_acceptance.py --require-closure
git diff --check
```

The review packet must link each T row to evidence, identify tested and handoff SHA, request and write boundaries, command samples, unexpected failures, migration implications and recovery steps. Explain precisely what was simulated. Verify that no provider was contacted. No website, hosted infrastructure or source rights work under T. Stop for review. A green T run cannot start L.
