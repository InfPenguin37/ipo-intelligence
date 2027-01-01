# Stage T corrective pass for Sol

**2 January 2027 · Implemented, awaiting independent re-review.** See the [Corrective review packet](06-01-corrections-review.md). The following was the implementation assignment. Resume `phase-6-trial-tools` at or after `5bcbda3`. This is the only remaining implementation work in T. Read the [master](README.md), [continuity and assignment](06-continuity.md#sol-corrective-pass), [register](06-acceptance.md#t--offline-trial-tools), [initial specification](06-01-trial-tools.md), [review findings](06-01-review.md#independent-review), [owner decisions](03B-owner-decisions.md), [ML hold](02-ml-deferred.md), [collection runbook](03C-operations.md), [operator card](03D-trial-card.md) and [live boundaries](03D-live.md). Follow TC0 through TC8 in order. Keep the original T0–T5 work and evidence.

## Outcome and scope

A supervised operator selects one currently visible, established IPO. Every new request and write must still be permitted when it happens. Denial stops further affected requests in that invocation. A delayed decision uses the actual eligible time inside the write transaction. Recover only work that is still eligible. No catch-up.

| Review ID | Reproduced failure on `5bcbda3` | Root cause to remove | Work | Reopen |
| --- | --- | --- | --- | --- |
| F1 · high | HTTP 403 on issuer page, then same page requested again for subscriptions | Separate job outcomes lose the shared access decision | TC4 | T06, T09 |
| F2 · high | Complete calendar removes A, retained schedule still admits both jobs | A historical tracked record is treated as a current selection | TC2 | T05, T06, T08 |
| F3 · high | Committed A → B mapping 10 ms ahead of reader, two A receipts accepted | A historical cutoff controls live authority | TC2 | T05, T08 |
| F4 · high | First pre-open freeze occurs after opening with an earlier cutoff | Clock sampled before waiting for SQLite | TC5 | T08, T11 |
| F5 · medium | Robots redirects to issuer page, HTML parsed as rules and page fetched twice | One set of allowed URLs is shared by requests with different purposes | TC3, TC4 | T06, T08, T09 |

F1–F5 here refer solely to this review. T04 needs the explicit SQLite qualification in TC6. T01–T03, T07, T10 and T12 retain their original evidence and need confirmation on the final candidate. All twelve rows require a final disposition.

### Constraints throughout

- Local, offline, ₹0. Only invented data, disposable roots, intercepted requests and existing dependencies. No live provider or robots calls, remote Git operations, installations, credentials, user runtime files, website work, automation, deployment or later stages. Keep forecasts and accuracy withheld. No ML, scoring or historical cleanup.
- Preserve daily calendar, eligible half-hour subscription slots, financial refresh rules, verified opening gain calculation and the confirmed BSE-only exception. Keep zeroes, decreases, negatives, omission with prior provenance, and retrieval plus ingestion cutoffs. No new review queue, validation of supplied business values, fabricated observations, permanent intraday history or deletion.
- Reuse the shared planner, managed HTTP, leases, cache, checkpoint selectors and whole-store reconciliation. No DB schema change, new service, persistent denial list, second collector or new CLI mode. Avoid a broad rewrite. Keep default commands, historical lookups, scheduler controls and independent issuer processing intact. Explain any shared safety correction and prove its effect on existing callers.
- After each section record actual commands, result, limitations and next action in [continuity](06-continuity.md#progress) and the [register](06-acceptance.md#corrective-evidence). Keep failing evidence. Commit logically when assigned. A later docs commit can name the preceding tested SHA. If interrupted, name the exact next command, branch, HEAD, dirty files, temporary processes and outstanding cases.

## TC0 · Protect the starting point

1. Check `git status --short --branch`, `git log -6 --oneline`, `git rev-parse HEAD`, `git merge-base --is-ancestor 5bcbda3 HEAD` and `git diff --exit-code fc085ef 5bcbda3 -- src tests`. Confirm the latter two exit 0. Review staged, unstaged and untracked work. Preserve unrelated edits. Resume the existing branch, never reset it or start again from main. Inspect any later code delta before relying on the reproduction.
2. If this planning packet is uncommitted, review and commit just its documents first. Include the new guide and the related changes to README, continuity, register, initial specification and review under `docs/roadmap/`. Avoid duplicate commits and broad staging. Preserve any later progress when resuming.
3. Run the [isolated Conda baseline](06-continuity.md#verification-for-coding-assignments) with fresh paths. Record Python and SQLite versions, full results and strict guard. Astra's 886 passes, 29 focused passes and 66.08 s full run are historical comparisons. Investigate discrepancies. Never count them as a new run.
4. Trace the actual paths before modifying them. [CLI](../../src/ipo_intel/cli.py) selects from a read-only snapshot and opens the existing file for writes. [Jobs](../../src/ipo_intel/observation_jobs.py) re-plan between jobs, then freeze and reconcile. [Operations](../../src/ipo_intel/operations.py) resolves aliases, admits and commits. [Control](../../src/ipo_intel/collection_control.py) owns leases, limits, event finalization and safe codes. [HTTP](../../src/ipo_intel/fetchers/http.py) performs robots, destination and redirect checks. [Chittorgarh](../../src/ipo_intel/fetchers/chittorgarh.py) can reuse a page or follow a link. [Evidence](../../src/ipo_intel/collection_evidence.py) and [checkpoints](../../src/ipo_intel/checkpoints.py) decide window eligibility and preserve decisions.

## TC1 · Five permanent reproductions before production changes

Add `tests/test_6_trial_corrections.py` or extend the existing [scope tests](../../tests/test_6_trial_scope.py). Use stable test names containing `trial_f1` through `trial_f5`. Reuse [rehearsal](../../tests/test_3d_lifecycle.py), its real CLI, [response fixtures](../../tests/test_3c_bidding_day.py), scoped child guards and independent SQLite readers. Each test starts fresh. A and B are invented numeric IDs 50 and 51. Use aware IST on 6–10 April 2026. Make both jobs due where specified and assert this first. Keep the calendar separate via `refresh-calendar --skip-details`. Set IPO_HOME before package import in children and align fixture config in the parent. Mock at the outbound session, guard the underlying adapter and block unintended connections in each child. Never rely on parent patches across exec.

Record the ordered path list **including duplicates**, HTTP result per intercepted request, exit code, parsed summary, jobs, plan, affected claim states, receipt counts, stored decisions and B's state from a new connection. A set of paths hides F1 and F5. Capture the actual failure before the first failing assertion or use a diagnostic helper. Reproduce each defect through the relevant entry point.

| ID | Minimum failing experiment | Correct result to assert permanently |
| --- | --- | --- |
| F1 | At 10:00, allow robots. Return 403 for the first issuer GET and valid HTML if called again. Repeat with persistent 403. Previously the first variant wrote a subscription receipt, exit 2. | Exactly robots and one issuer GET. One failed financial attempt, exit 1. No subscription request, claim, receipt or invented retry. |
| F2 | Discover both on day 6. Import supported schedules covering days 6 and 7. On day 7 at 07:05 return a **complete** calendar containing only B. Confirm A inactive and absent from items. Dry-run and execute A at 10:00. | Both reject before opening a writer. No A jobs offered, HTTP, claim, detail receipt or new decision. Earlier history still readable. |
| F3 | With clock fixed at 10:00, commit A → B on a separate connection during robots response with recorded time 10:00:00.010. Confirm latest installed mapping is B while dated lookup still gives A. | Only robots contacted. No issuer page, receipt or freeze for either key. A's acquired claim ends safely. Controlled identity failure. |
| F4 | Complete A's financial job before importing terms. Supply valid terms and schedule with bid open at 10:00. Confirm pre-open due, no existing freeze or other due detail work. Block the freeze transaction at 09:59:59.950 and grant it at 10:00:00.010 using TC5. | No pre-open entry in either decision table, no expired due/done plan row for a new decision, no retrospective job. |
| F5 | At 10:00 redirect robots with 302 to A's otherwise valid detail URL. Return valid issuer HTML if reached. Previously the sequence was robots, issuer, issuer with exit 0. | Exactly one robots GET, exit 1, controlled failure. No destination GET, cached rules, business receipts or second job request. |

For a failing run use the isolated setup and `python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial*.py -k 'trial_f1 or trial_f2 or trial_f3 or trial_f4 or trial_f5'`. Ensure the shell glob selects both modules if split. Demonstrate real failures caused by the expected behavior, not parser errors, broken fixtures, missing schedules or guard failures. Record results for all five and commit the failing tests separately. No permanent skips, xfail, weakened controls or altered old expectations to hide a regression.

## TC2 · Enforce one current selection for F2 and F3

**Keep live authorization separate from the historical view.** `tracked_issue` can return retired offers, and `detail_window` deliberately supports schedule-backed history. Existing lifecycle, settlement and as-of lookup must keep working. Restrict the manual trial path at `TrialScope.select` and `verify` using one shared predicate. Review all invocation points including the no-due-jobs path.

1. Require the exact requested ID, an established dated record, current visible calendar membership and its validated matching numeric detail route. Use the existing canonical visibility projection. An omitted issue on a partial or failed refresh retains its established membership. A complete refresh removing it ends eligibility. A prior schedule cannot restore permission. Explicit status and listing cutoffs still use the ordinary planner. Don't require a new calendar fetch per invocation.
2. Reject changed, cyclic or unresolved identity. Compare both the dated resolver and the **latest installed** `follow_identity(db, requested_id)` without a cutoff against the pinned ID. A newer committed mapping must veto work even when the worker's clock is behind. Check the originally selected key before following a resolved candidate. Do not substitute B or reveal its ID. Use the existing live-versus-historical distinction in `reservation_status` as a model. Never make a future fact available to business calculations. Check current committed membership and route changes as vetoes too, including an update obscured by clock skew. Do not manufacture a far-future reporting cutoff.
3. Pin the approved route for the invocation. Check selection on read-only preflight, during admission inside the transaction before reservation, before each outbound request after any wait, on receipt inside the transaction, and before any scoped freeze. Include redirects, cached page reuse and a linked subscription. If a guard fails after a claim, finish only that token via existing handling. No network under a SQLite writer lock. An in-flight request cannot be recalled. Drop the obsolete response, prevent additional dispatch and record only truthful attempt metadata.
4. Return safe reasons such as `trial_issue_inactive`, existing `trial_identity_changed` or `trial_route_changed` consistently. Preflight rejection exits 1 with no writer. Preserve exact counts and prior success on mid-run failure. Avoid counting a single error twice. Never print raw URLs, local paths, provider content or other IDs. A later explicit invocation can use a restored visible selection when eligible.

**Prove the boundaries.** Test complete removal with and without schedule, partial omission, full reappearance, historical access and hidden settlement. Change membership between selection and claim and when a response is in flight. Exercise A → B before selection, during robots, during a detail response and before a freeze, with ordinary and ahead-of-reader timestamps. Include a route change with unchanged ID, a cycle, busy lease and no-due-job case. Verify old as-of reports still use old identity, B gains no scoped activity and no unauthorized A data flows into B. Compare an independently acquired newer token before and after stale-worker completion.

## TC3 · Keep robots and data requests separate for F5

Use the existing managed session. `redirect_check=False` currently avoids recursive robots lookup. It cannot grant access to a business page. Carry the original request purpose through every hop. Validate the resolved destination before any request or nested lookup. A redirect cannot change the purpose. Preserve HTTPS, approved host, port, credentials, scope, budget, rate limit and ownership checks. Do not infer purpose from the redirected path.

| Purpose | Permitted in the scoped invocation | Must stop before dispatch |
| --- | --- | --- |
| Robots for the selected origin | Only that origin's exact `/robots.txt`. Use a controlled rejection for redirects outside this route. Bound same-route loops. | Issuer or subscription pages, alternate origin, query, fragment or malformed target |
| Issuer data | Only the pinned validated detail path, with the existing optional trailing slash | Robots, another slug or ID, unrelated route, query or unapproved redirect |
| Linked subscription data | Existing validated link for the matching numeric ID during a subscription job, after rules permit it | Robots, another issuer, unrelated path or a link that broadens scope |

Preserve robots 404 handling, disallow rules, supported response decoding, bounded redirects and cached valid rules. A rejected redirect cannot populate the robots cache or detail cache. Do not broaden the existing source allowlist. Keep the managed calendar and default client behaviors covered. If changing shared HTTP behavior, test existing permitted routes and denials for unscoped callers. No unrelated client refactor.

Test robots → A, robots → same-ID subscription, robots → B, data → robots, redirect loop, cross-host and malformed destinations, valid allow, 404 and disallow. Verify actual intercepted sequences and errors with only one job due as well as both. TC4 should complete the both-due stop condition.

## TC4 · Stop repeated access after denial for F1 and F5

The shared page can be requested by two jobs. A terminal reservation for financials alone leaves subscriptions eligible. At the scoped run boundary classify the **actual managed outcome** once, using safe reason codes. Inspect how `refresh_details`, `Reservation.finish`, `observation_summary` and `trial_report` transmit it. Keep reason propagation consistent across direct exceptions and finalized events. Avoid relying on arbitrary provider text.

| Condition | Remaining work in this invocation | Required evidence |
| --- | --- | --- |
| Access refused, e.g. 401/403, robots denial or failed rules acquisition, access challenge, forbidden destination, unsupported or prohibited redirect | Stop requests depending on that access, including via the next job. Never use cached bytes to bypass denial. No request to a substitute path. | One real attempt per started job, terminal or retry classification as appropriate to its cause. Show why the dependent job did not run. |
| Scope lost under TC2 | End that scope, skip its new freezes, retain already committed valid work | Safe reason, no reassignment and no additional claim |
| 429 or existing host cooldown | Respect the shared provider block, original deadline and next retry | No extra HTTP while blocked. Preserve the actual retry metadata. |
| Financial parse failure on an otherwise permitted page, ordinary transient job failure, partial fields | Retain existing independent job handling and retry rules where access is still permitted | Verify a valid subscription can still succeed after an invalid financial table. No blanket abort on any failure. |
| Successful financials followed by denied linked subscription | Keep financial receipt and prior subscription values with original provenance | Mixed exit 2, one usable and one failed event. No retry of denied link. |

The access stop applies to the current scoped invocation. Reuse existing durable cooldowns and lease rules. Do not invent a permanent ban or silently reset a terminal job. The operator must check permission before a fresh invocation. A provider failure alone does not invalidate an independent eligible checkpoint supported by already held evidence. Revalidate scope and time under TC5.

Keep scoped JSON truthful. Use summary reason or explicit scoped skip information to distinguish a skipped dependent job from a failed attempt. A plan of future eligibility must not imply the blocked job ran or can be retried immediately in this run. Avoid phantom counts, duplicated failures or a second reservation for a stopped job. Exit 0 for normal success or valid no-work, 1 for fatal or all failed, 2 for mixed success. Preserve argparse exit 2 for syntax errors.

Test one-shot and persistent denial, challenge HTML, robots refusal, prohibited redirect followed by otherwise valid HTML, 429, linked denial, independent parser failure, normal cache reuse, and fresh permitted recovery. Verify successful unscoped A/B fan-out and isolation of unrelated work. Never retry a denied path just to prove the provider recovered.

## TC5 · Use actual decision time for F4

In `observe_once` the wall clock is currently read before `write_transaction` waits for `BEGIN IMMEDIATE`. Revalidate after acquiring write authority. Use a fresh live clock for the item, scope, schedule, applicable checkpoint and recorded cutoff. Do not pass a pre-lock timestamp to the selectors. A later boundary crossed during evaluation must not produce an expired new freeze. Check as close to insertion as practical and discard or re-evaluate an obsolete candidate. Keep intentional fixed-time injection deterministic. Test the live CLI with a controlled `calendar.now`, not the fixed `at=` shortcut.

Preserve the exclusive upper bound. At the opening instant the pre-open window has ended. For early daily closes test the following IST midnight, and for final subscription test listing-day midnight. Respect actual session and amendment rules. No grace, backdating or derived opening milestone. Preserve earlier frozen payloads byte-for-byte. Reconcile the whole store using current time and produce a fresh final plan. Never feed a target-only signature set to global supersession. Do not launch a second collection cycle to recover a newly due job.

**Deterministic lock experiment**

1. Use the TC1 F4 setup with a second eligible issuer. Confirm no new detail call is needed, so the first contested transaction is the freeze. Establish valid pre-open inputs and compare a separate positive control.
2. Open a separate SQLite connection owned by a helper thread or process. Acquire `BEGIN IMMEDIATE`, signal ready and wait for the collector to attempt its real transaction. Use an event and a SQLite trace callback or equivalent barrier for the attempt. Keep the transaction implementation real. The read-only preflight must still complete.
3. Advance the shared aware clock across the boundary **before** releasing the competing writer. Join with bounded timeouts and propagate helper failures. Do not depend on sleeps, mocked success or wall-clock luck. Confirm the expected contention point was reached.
4. Query `collection_decisions` and `checkpoint_decision_revisions` on a fresh connection. Inspect final plan and lifecycle after restart. Verify no backdated row, no late replay and no changes to B's valid evidence. Repeat with release immediately before, exactly at and just after opening. The before case freezes once using the post-wait time. Replay preserves that original cutoff.
5. Combine a wait with a committed mapping or visibility change. The scope check must see it even if no HTTP was due. Include at least one release across a close-window cutoff and exercise the other boundary with controlled clock tests. Verify global and injected-clock controls.

## TC6 · Clarify T04 and rehearse combined failures

**Proposed T04 clarification for review.** No application initialization on disk, new database, network, claims, source business or metadata writes. SQLite itself may manage `-wal` and `-shm` beside an existing WAL database. Keep the read-only connection and consistent backup into memory. Do not delete sidecars, use immutable reads that miss committed WAL frames, copy only the main file or change the journal mode in the production read path. This exception remains explicit for Joy's acceptance.

- Test a closed WAL store with no remaining sidecars and a separate open WAL writer with committed uncheckpointed changes. Compare source records, main file, committed WAL content where stable, and file inventory. Permit only SQLite-owned sidecar housekeeping. Missing or invalid roots must remain uninitialized. Verify enabled, disabled, unset and invalid selection paths.
- Run all interactions below using actual CLI, SQLite and intercepted HTTP. Combine existing fixtures where they directly cover the case. Record which test proves each, including recovery from a new command or child process.

| Case | Combined setup | Observe and recover |
| --- | --- | --- |
| X1 | Both jobs due, access denied or redirect toward B, later response would succeed | No second GET to A or first GET to B. No active orphan. Fresh approved simulated work respects existing limits. |
| X2 | Robots redirected to A with both jobs due | One robots request only. No data cached as rules. A separate later permitted run fetches proper rules. |
| X3 | Partial omission then complete removal with retained schedule, followed by reappearance | Retain, reject, then resume current eligibility. Preserve prior history, no catch-up. |
| X4 | Ahead-of-clock alias while robots or issuer is in flight, with B already populated | Stop further dispatch, reject obsolete data, preserve B's receipts, token and original frozen decisions. Dated lookup remains reproducible. |
| X5 | Writer contention crosses opening while membership or mapping changes | No freeze for A or B. Reopen in a new process, no retrospective pre-open work. |
| X6 | Successful financials then linked access denial with prior subscription evidence | Honest mixed exit, prior fields and times survive. Later permitted eligible slot uses current facts. |
| X7 | Replay a valid pre-open freeze while B becomes due and an independent owner holds a job | No duplicate decision, no stolen lease, no bulk retirement. Recovery after expiry respects current scope. |

Rerun the multiday CLI rehearsal and original/restore comparison. Verify documented milestones only, gap preservation, NSE dual listing pending until opening receipt, ₹98 → ₹120 giving +₹22 and +22.45%, later ₹121 giving +₹23 and +23.47%, prior cutoff unchanged, zero new forecasts and no intraday snapshots. Report new observed counts and explain any change.

## TC7 · Verify the candidate

Use [isolated setup](06-continuity.md#verification-for-coding-assignments) from the repository root for each group. Keep external traffic blocked. Use a fresh disposable IPO_HOME and pytest fixtures for every repeat. Run full suite switches as documented. Also test the operator's offline sequence with both switches initially off.

```sh
python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial*.py tests/test_3d_*.py
python -m pytest -q --tb=short -p no:cacheprovider tests/test_owner_collection.py tests/test_collection_reliability.py tests/test_3c_*.py tests/test_tracking.py
python -m pytest -q --tb=short -p no:cacheprovider tests/test_pipeline_cli_app.py
python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial*.py
python -m pytest -q --tb=short -p no:cacheprovider
python scripts/check_3b_acceptance.py --require-closure
git diff --check
git diff --cached --check
git diff --check 5bcbda3...HEAD
git diff --check 54f21d0...HEAD
```

Run the scoped-only command three independent times, including all lock, alias, redirect, ownership and restart cases. Verify collected modules and counts, warnings, skips and subprocess exits. Include the original 29 cases. Investigate any change to the original 886-test coverage. Repeat affected checks and the full suite after the last executable change. Do not call an unrun or partially executed command a pass.

## TC8 · Evidence and stop

1. Update the [operator card](03D-trial-card.md) for inactive selection, changed identity, access stop, linked failure, lost window, safe resumption and WAL behavior. Verify its offline command runs the new cases too. Keep live instructions conditional. Neither scripted retries nor permission checks against real sources belong here.
2. Prepare `docs/roadmap/06-01-corrections-review.md`. Include base, branch, commits, exact tested SHA, environment, commands, results, simulation boundary, F1–F5 before/after request sequences and state deltas, X1–X7 results, actual lock times, restore measurements, migration implications, known limits and operator recovery. Link T01–T12 to concrete tests and each reopened row to the original failure and new proof.
3. Update register, continuity and master to request an independent re-review only when supported. Retain the original review. If the handoff is docs-only, run `git diff --exit-code TESTED_SHA HEAD -- src tests` with the actual SHA and inspect the complete delta. Give the handoff SHA in the final message. Verify clean diff and account for unrelated changes.
4. Continue through fixable failures. If genuinely blocked, complete unaffected work, give the exact blocker, reproducible command and remaining failed rows. Never mark Astra approval, Joy acceptance or live readiness. Stop after T. No push, PR, merge, Q, L, P, H or R.
