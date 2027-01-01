# Stage T corrective pass for independent review

**2 January 2027 · Implementation evidence.** Branch `phase-6-trial-tools`. The reviewed starting point was `5bcbda3`, with code and tests identical to `fc085ef`. The tested corrective revision is `b5e992bd36b27d1b90a98a245d73f3ab1f4b68a0`. See the [merge review](#merge-review) for subsequent findings and final tested code. Joy’s formal acceptance remains pending. [Original review](06-01-review.md#independent-review) · [Corrective plan](06-01-corrections.md) · [Acceptance register](06-acceptance.md#t--offline-trial-tools).

## Commits

| Revision | Work |
| --- | --- |
| `946c706` | Preserve plans and independent findings as a separate documentation commit |
| `a4d325b` | Add permanent failing regressions for F1–F5 |
| `43f4a64` | Require current calendar membership and fence newer committed identity and route changes |
| `4482d3e` | Keep the purpose and route of scoped requests through redirects |
| `a3c0bb9` | Stop dependent jobs on access failures while retaining valid independent work |
| `59098f8` | Check checkpoint timing after acquiring write authority and immediately before insertion |
| `b5e992b` | Rehearse recovery, WAL inspection and lease replacement under denial |

## Before and after

All times are synthetic IST. A and B are separate invented issuers. HTTP was intercepted at the managed session boundary, with adapter guards. Restart and restore comparisons use child interpreters with their own HTTP, socket and model guards. Lock cases use a competing SQLite connection and a trace barrier at the real `BEGIN IMMEDIATE`. Queries from separate connections check committed state.

| Finding | Starting behavior | Corrected behavior and regression |
| --- | --- | --- |
| F1 | Robots, A 403, A again. One-shot 403 followed by 200 stored a subscription receipt and exited 2. Persistent 403 sent both issuer requests. | Robots and one A 403, exit 1. Financial attempt terminal, zero subscription claims or receipts. `test_trial_f1_denial_stops_shared_page` checks both cases and the absence of a retry. |
| F2 | A absent after a complete calendar update. Scoped dry run and execution each exited 0. The retained schedule admitted both jobs and two receipts. | Both commands exit 1 with `trial_issue_inactive`, no issuer requests or new jobs. History remains readable. `test_trial_f2_complete_calendar_removal_rejects_selection` and the no-schedule control. |
| F3 | A mapping installed during robots at worker time +10 ms was ignored. A was requested and both receipts committed under the superseded key. | Only robots contacted, exit 1 with `trial_identity_changed`. The owned claim closes and no receipt or decision is inserted. `test_trial_f3_committed_alias_vetoes_skewed_reader` and nine admission, dispatch and receipt race cases. |
| F4 | A lock was attempted at 09:59:59.950 and released at 10:00:00.010. The collector froze a decision at 09:59:59.950 after opening. | Release at 09:59:59.990 freezes once at that actual cutoff. Release at 10:00:00.000 or 10:00:00.010 leaves both decision tables empty. Both closed-window cases exit 0 with no new decision or HTTP. `test_trial_f4_pre_open_freeze_waits_for_write_authority` also checks the final plan. Daily close, final close and expiry during evaluation have adjacent tests. |
| F5 | Robots → A, A again as data, two receipts, exit 0. | One robots GET, exit 1, zero issuer pages and zero receipts. The next eligible mock invocation fetches valid rules before data. `test_trial_f5_robots_redirect_cannot_fetch_issuer` and the redirect matrix. |

The live scope checks use the dated calendar view for business inputs and the installed identity and calendar projection as vetoes. A missing row in a partial refresh keeps its prior membership. An access failure preserves the actual attempt reason, retry or terminal classification and any prior usable result. It suppresses dependent work only for that invocation. The tested malformed financial table still permits the subscription job when access was valid. The normal unscoped and fixed-clock paths are covered in the full suite.

## Combined rehearsal and recovery

| Case | Permanent evidence | Observed result |
| --- | --- | --- |
| X1 | `test_trial_access_stop_preserves_cause`, `test_trial_f1_denial_stops_shared_page`, `test_trial_denial_after_lease_replacement_preserves_new_owner` | Refusal and redirect toward B issue no follow-up. An expired worker leaves the newer token running and reports one failed attempt. A 429 retains the actual 15-minute provider limit. |
| X2 | `test_trial_f5_robots_redirect_cannot_fetch_issuer` | One blocked robots redirect, then a separate eligible run fetches valid robots and A. |
| X3 | `test_trial_partial_removal_reappearance_and_hidden_settlement` | Day-seven partial omission preserves scope. Day-eight full omission blocks it. Day-nine reappearance resumes only then-current work. Original receipts survive and a hidden A still settles from sourced input. |
| X4 | `test_trial_skewed_remapping_preserves_other_issuer`, `test_trial_rechecks_current_authority` | During robots or the issuer response, ahead-of-clock remapping stops A. B’s token, receipts, decisions and expectations compare equal in independent readers. Dated inspection still sees earlier A. |
| X5 | `test_trial_contention_and_scope_loss_do_not_replay` | A lock release at opening with a concurrent alias or membership change produces no freeze. A guarded child confirms the rejection after restart. |
| X6 | `test_trial_link_denial_preserves_prior_subscription_and_recovers` | Financial receipt remains usable after linked denial, exit 2. Prior retail zero and its prior timestamp survive. An eligible slot at 10:30 recovers with valid mock responses. |
| X7 | `test_trial_replay_preserves_independent_owner_and_recovers`, `test_scoped_reconciliation_preserves_other_issuer` | A’s frozen payload is identical after replay. A guarded child observes B’s busy ownership. A leaves B’s evidence and token intact. B resumes after expiry in its own invocation. |

The multiday scoped CLI simulated **4 days 4 h 55 min**. It intercepted 14 requests, comprising 7 robots, 1 calendar and 6 issuer pages. It wrote four checkpoint decisions and two verified opening revisions. No B detail activity, new forecasts or permanent intraday snapshots were recorded. Retail carried its original time when omitted. The pending dual listing settled at **+₹22 and +22.45%**, then corrected to **+₹23 and +23.47%**. The earlier cutoff still showed ₹22. A SQLite backup of **417,792 bytes** was copied and checked in about **4–5 ms** in focused runs. Independent lifecycle reads at the same cutoff matched on original and restore. Local test timing describes the fixture only.

## Verification

Python 3.12.15, SQLite 3.54.1, existing `ipo-intel` Conda. Disposable, separate data and ledger roots. The isolated suite setup and the scoped operator command are in the [continuity guide](06-continuity.md#verification-for-coding-assignments) and [operator card](03D-trial-card.md#offline-rehearsal).

- Baseline `946c706` ran `python -m pytest -q --tb=short -p no:cacheprovider` with **886 passed in 67.86 s** and a passing strict guard. Executable files matched `5bcbda3`.
- Red revision `a4d325b` selected `trial_f1 or trial_f2 or trial_f3 or trial_f4 or trial_f5` across `tests/test_6_trial*.py`. All **six expected failures** were reproduced in 1.82 s. F1 had two variants. Before/after effects appear above.

| Candidate command on `b5e992b` | Result |
| --- | --- |
| `python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial*.py tests/test_3d_*.py` | 124 passed in 20.68 s |
| `python -m pytest -q --tb=short -p no:cacheprovider tests/test_owner_collection.py tests/test_collection_reliability.py tests/test_3c_*.py tests/test_tracking.py` | 457 passed in 26.25 s |
| `python -m pytest -q --tb=short -p no:cacheprovider tests/test_pipeline_cli_app.py` | 24 passed in 4.55 s |
| `python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial*.py` | Three fresh operator-card runs of 81 passed in 14.67, 15.02 and 14.87 s |
| `python -m pytest -q --tb=short -p no:cacheprovider` | 938 passed in 77.83 s, with no skips or warnings reported |
| `python scripts/check_3b_acceptance.py --require-closure` | Pass, zero implementation criteria open |
| `git diff --check`, `git diff --cached --check`, `git diff --check 5bcbda3...HEAD`, `git diff --check 54f21d0...HEAD` | Clean |

The full count increased from 886 to 938 through 52 permanent regression and control cases. The tests include the original 29 scoped cases. That handoff changed documentation only. Verify with `git diff --exit-code b5e992b 8db7811 -- src tests`.

## Migration and limits

Existing initialized databases require no schema migration. Restore and inspection still use the established SQLite snapshot and backup workflow. Cold and active WAL tests prove that read-only inspection preserves source records, uses committed WAL data and may create only SQLite-owned `-wal` and `-shm` files. The proposed T04 wording is awaiting Joy’s decision. The initial file inventory requirement remains visible in the register.

An in-flight HTTP request cannot be recalled. A scope change stops later requests and disqualifies the obsolete receipt. The clock is checked under write authority and immediately before the decision insert. Physical completion of a SQLite commit has its own latency. The access stop is per invocation and existing durable cooldowns still apply. Live route shapes, access rights, provider latency and external recovery are unverified. Stage T covers offline verification only.

## Merge review

**2 January 2027 · Offline changes recommended for merge.** Astra re-reviewed Sol's handoff `8db7811` against `938d94a`. The executable tree matched `b5e992b`. All five independent reproductions from the initial review now behaved correctly. The baseline passed 938 tests in 73.09 s and the strict 3B guard. Additional checks reopened three areas. Joy requested direct fixes, review and a merge if clean. Astra implemented and checked these last changes. This is a self-review of those changes, with no second reviewer or formal owner acceptance claimed.

| Risk on the reviewed baseline | Correction and observed outcome |
| --- | --- |
| High · T03. Discovery with `--skip-details` could reach an issuer via the fallback page or its robots redirect. | `2323fb5` checks each managed robots redirect against the original robots URL and each calendar hop against the initial endpoint, including its query. A single slash normalization remains allowed. A fallback access refusal is visible even after invalid primary JSON. `test_calendar_only_stops_unapproved_hops` confirms no escaped request, stale prior candidates, one terminal calendar claim, zero details and successful next-day recovery. `test_calendar_slash_redirect_keeps_query_and_recovers` verifies the allowed case. |
| High · T06. One-shot HTTP 451 could be followed by another issuer request and a subscription receipt, or a calendar fallback. | `2323fb5` shares refusal handling between calendar discovery and supervised detail jobs. `test_trial_access_stop_preserves_cause` covers 401, 402, 407, 451, 511, challenge, robots, redirects and 429. The new refusal cases stop after robots and the first denied page. The financial parse control still allows a permitted subscription. Existing 403 and cooldown checks pass. |
| Medium · T09. A 403 during remapping counted twice, and a pre-claim rejection counted a job that never started. | `7a2dceb` counts failed jobs from recorded events. The invocation can separately report a fatal scope change. `test_trial_denial_and_remap_count_only_attempts` keeps the job's 403 and the summary's identity change. One failed attempt gives exit 1, or exit 2 with one prior usable receipt. The three before-claim cases in `test_trial_rechecks_current_authority` report zero jobs and exit 1. |

### Final verification

Tested `7a2dceb7bfbe1088f1dfd9fbe163a5d13270b8d6` on the existing Conda environment using the [isolated setup](06-continuity.md#verification-for-coding-assignments). The last handoff updates documentation only. Compare `git diff --exit-code 7a2dceb HEAD -- src tests` on the PR branch.

| Command | Result |
| --- | --- |
| `python -m pytest -q --tb=line -p no:cacheprovider tests/test_6_trial_corrections.py -k 'calendar_only or slash_redirect or denial_and_remap or access_stop_preserves_cause or rechecks_current_authority'` | Tests committed as `c13a3c5` on the old implementation gave 14 failed and 14 passed. All 28 passed in 2.43 s after both fixes. |
| `python -m pytest -q --tb=short -p no:cacheprovider tests/test_6_trial_corrections.py tests/test_3c_reliability_closure.py tests/test_3c_corrections.py -k 'calendar or redirect or access_stop or robots or fallback'` | 96 passed in 5.68 s on the transport fix committed as `2323fb5`. |
| [Operator card](03D-trial-card.md#offline-rehearsal) in three disposable roots | 93 passed each in 14.55, 14.36 and 14.34 s. The scoped rehearsal again recorded four decisions, two verified outcomes, a 417,792-byte copy and about 4 ms for restore and verification. |
| `python -m pytest -q --tb=short -p no:cacheprovider` | 950 passed in 75.85 s. |
| `python scripts/check_3b_acceptance.py --require-closure` | Passed with zero open implementation criteria in the Phase 3B guard. |
| `git diff --check origin/main...HEAD`, `git diff --check` and `git diff --cached --check` | Clean against base `938d94a`, working tree and index. |

Additional independent inputs to the real CLI used the rehearsal fixture in temporary roots. A 301 normalized the calendar slash and a subsequent 308 targeted the other issuer's subscription page. Only robots and two calendar URLs were requested. The CLI returned stale data and `unsupported_destination`. In a separate probe a competing SQLite writer held the lock across the 451 response and committed an alias dated one second ahead when the collector attempted its write. The run reported one terminal financial job, two HTTP requests including robots, no receipt, no decision and exit 1. The next invocation rejected the old identity.

The branch review covered the read-only preflight, job selection, shared transport, request and receipt checks, checkpoint timing, whole-store reconciliation, original CLI modes, migration implications and the T01–T12 register. No remaining code blocker was found for the offline merge. T04 is technically satisfied under the SQLite qualification above. Joy still decides that wording and T acceptance. Keep qualification, live work, the shared website, automation and launch separately gated.
