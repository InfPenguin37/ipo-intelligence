# Phase 3C · Acceptance register

[Correction order](03C-corrections.md) · [Resume here](03C-continuity.md) · [Owner rules](03B-owner-decisions.md)

**Astra requested changes at `b623bb7`.** Of 36 criteria, 11 need corrections and 10 need additional evidence. Both categories remain OPEN. A fix designation includes related requirements affected by a shared defect. It does not imply every subcase failed. The 15 earlier PASS entries are historical and require E2 revalidation.

Use the step in each open row to find the full test matrix in the [correction plan](03C-corrections.md). Keep the step when updating the status. Add a dated evidence reference with tested SHA, exact test or command, expected and observed results and any remaining gap. Use FAIL for a reproduced failure during implementation and BLOCKED for an unresolved dependency. Only mark PASS when the whole row is proven. Preserve original evidence. The total suite count alone cannot close a row.

| ID | Exercise | Required evidence | Status |
|---|---|---|---|
| R01 | Inspect branch, baseline and isolated environment | Base contains 203afe6, clean baseline test result recorded, disposable data root and no external calls | PASS · Baseline and execution map at 82f365f |
| R02 | Trace observe, Streamlit, manual refresh, force, imports and dry run | Document each entry point and common gate. Local imports stay independent | PASS · Baseline and execution map at 82f365f |
| R03 | Plan at 06:59, 07:00, a half-hour edge, session amendment, suspension and post-listing | Expected IST keys and eligibility. No duplicate prior-day work or cross-session carry | OPEN · A1 · fix |
| R04 | Plan an incomplete statement, completed statement and material revision | One eligible discovery or revision, no unchanged completed financial pull, no new post-listing job | OPEN · A1 · verify |
| R05 | Release two processes at the same calendar claim, then repeat for both detail jobs | One request path, one accepted effect, loser reports contention. Distinct IPOs progress | OPEN · A2 · verify |
| R06 | Overlap Streamlit refresh, CLI, force and alias paths | Same logical reservation, force cannot bypass ownership or cooldown, manual re-fetch later remains possible | OPEN · A2 · verify |
| R07 | Pause worker during HTTP and attempt an unrelated write. Hold an external database lock separately | Unrelated write succeeds while network waits. Lock contention bounded, no leaked transaction or damaged data | PASS · test_locked_database_has_no_leaked_transaction and test_calendar_forced_overlap_uses_same_reservation |
| R08 | Kill process after claim and again after fetch before commit | No false success or partial business writes. Recovery after expiry only while eligible | OPEN · A3 · fix |
| R09 | Kill immediately after commit, reopen and re-run | No duplicate effect, refresh log, milestone or decision. Completion survives missing CLI output | PASS · test_worker_process_exits_before_or_after_commit[True] |
| R10 | Expire A, let B replace and complete, then release A with success and error in separate trials | A cannot alter B’s reservation, operation log or business state. Legitimate late independent receipts retain 3B ordering | OPEN · A3 · fix |
| R11 | Change URL, identity mapping, status or eligible interval mid-request. Run two reconciliations | Obsolete response cannot overwrite current issue. Replan eligible work safely. Frozen decisions stay unique | OPEN · A1 · fix |
| R12 | Simulate timeout, transient 5xx and prolonged response. Restart between retries | Count physical calls and logical attempts, enforce elapsed budget and 5/10 minute delays. No nested hidden retries | OPEN · A3 · fix |
| R13 | Share one host across workers and return 429 with seconds, HTTP date and malformed delay | Respect valid lower bounds through restart, fallback for malformed delay, other hosts proceed | OPEN · B1 · verify |
| R14 | Simulate robots denial, 403, challenge and unreadable schema | No forbidden fetch, bypass or automatic retry loop. Previous good data remains available | OPEN · B1 · fix |
| R15 | Return full empty calendar, partial calendar, invalid calendar and valid sparse details | Only full empty clears membership. Supplied fields applied, omitted fields retain provenance. No unnecessary sparse-detail retries | OPEN · B2 · fix |
| R16 | Fetch inline page at 10:29 and reuse at 10:31. Repeat within one interval and with a linked subscription page | Cross-window inline cache cannot count as new. Same-window reuse preserves time. Linked response gets its own timestamp | PASS · test_subscription_http_cache_uses_eligible_receipt (four cases) |
| R17 | Inject equal timestamps, delayed parsing, unchanged new fetch, negative, zero and omitted fields | Stable persisted ties, real receipt time, per-field provenance and correct historical cutoff. No data adjudication | OPEN · B2 · verify |
| R18 | Lose connectivity across three hours and closing time, then restart with an old retry pending | Current eligible work only. No backfill, synthetic close, missed-slot penalties or reliability percentages | PASS · test_bidding_day_only_fetches_current_half_hours |
| R19 | Fail one of ten eligible issues, then rerun after cooldown | Nine complete, one failure, exit 2. Retry only unresolved eligible job and preserve prior commits | PASS · test_mixed_batch_continues_and_retries_only_failed_job |
| R20 | Run complete, empty, disabled, pending, already busy, all failed, mixed, fatal and partial cases through CLI | Parse stdout JSON and assert exact 0/1/2 contract, including usable partial with and without failed components | OPEN · C1 · fix |
| R21 | Compare run report, actual requests, refresh log and daily quality after cache hit, missing field, stale fallback and contention | Accurate attempt and request counts, received/carried/missing names, true last success, no duplicate activity | OPEN · C1 · fix |
| R22 | Inject URL tokens, private paths and payload markers into failures. Inspect logs, exports, raw files and new tables | No leaked secrets, bodies or accumulated intraday values. Existing historical records preserved | OPEN · C1 · fix |
| R23 | Interrupt final write and simulate inability to record failure | Rollback consistent, nonzero result, earlier issues preserved and expired work recoverable | OPEN · C1 · verify |
| R24 | Instrument evaluation calls across repeat renders, failed attempts, unrelated details and calendar refresh with equivalent inputs | No extra evaluation for unchanged effective data. No operational log scan solely for invalidation | PASS · test_performance_cache_tracks_semantic_changes and test_checkpoint_and_corrected_outcome |
| R25 | Add or correct price, forecast fixture, cohort eligibility and relevant decision evidence | Each effective change invalidates affected view, cached output equals fresh evaluation | OPEN · D1 · verify |
| R26 | Change database, filters, explicit as-of and time-dependent eligibility | No cross-view leakage. Historical result reproducible. New effective evidence appears when eligible | OPEN · D1 · verify |
| R27 | Replay ₹98 final price and ₹120 NSE opening with a differing BSE price, BSE-only, missing NSE and zero denominator | ₹22 gain and about 22.44898% for dual. BSE-only uses BSE. Missing benchmark pending. Undefined percentage for zero issue price. Frozen inputs unchanged | PASS · test_checkpoint_and_corrected_outcome and existing benchmark and zero-price tests |
| R28 | Exercise all live/scheduled flag combinations with manual and scheduled invocations | Scheduled requires both enabled. Manual collection requires live only. Disabled scheduled run makes no writes | PASS · test_scheduled_requires_both_switches and existing manual CLI workflow tests |
| R29 | Disable live collection across supported entry points including forced refresh and UI | Zero external calls including robots. Existing local reports and manual confirmation still work | OPEN · C2 · fix |
| R30 | Dry run with populated, missing and read-only database | No data, schema, lease, cache or network side effects. Reason for unavailable state explicit | PASS · test_dry_run_with_missing_store and test_quality_cli_and_export_leave_database_intact |
| R31 | Simulate repeated five-minute invocations, stop and restart | Only eligible fetches, no real installed schedule. Demonstrate disable procedure and safe lease recovery | PASS · test_bidding_day_only_fetches_current_half_hours, test_scheduled_requires_both_switches and operator runbook |
| R32 | Back up WAL database, upgrade supported older schemas twice, concurrent open and restore copy | Integrity check passes, prior data equivalent, restored copy readable by baseline, old success prevents duplicate refresh | OPEN · D2 · verify |
| R33 | Simulate a full bidding day with faults, repeated no-ops and restarts | Measured calls, attempts, duration, recovery and storage delta. Separate fake time from wall time | OPEN · E1 · verify |
| R34 | Run collector without a compatible model through settlement correction | Observations and immutable decisions preserved, no training, inference, new predictions or fabricated results | PASS · test_april_observation_lifecycle |
| R35 | Run focused cases, existing 3B guard, full Conda suite and diff checks | Commands, SHA, counts, failures, skips and recovery instructions recorded. No silent weakening of legacy coverage | PASS · Final local verification at 8644e05, 352 tests |
| R36 | Inspect final handoff, boundaries, links and tracked files | Updated continuity, review report, operator runbook, outstanding limits. No runtime files, deployment or activation | PASS · Final local verification and 3C milestone review |

## Independent decisions

- Astra reviewed `b623bb7` against `203afe6` on 26 December 2026. **Changes requested.** 352 tests passed in 22.27 seconds. The 3B guard and committed diff check passed. [P1 through P7](03C-corrections.md#a0--reproduce-the-review) capture the independent findings. The current OPEN rows identify the unresolved criteria.
- Corrective implementation and independent re-review pending. Append the new review decision, tested revision and outstanding IDs here.
- Joy’s decision pending. Record the actual decision and date. A merge, scheduler activation and 3D start each require explicit authority.
