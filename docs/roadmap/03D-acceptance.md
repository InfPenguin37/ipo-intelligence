# Phase 3D · Acceptance register

Use with [offline execution](03D-offline.md), [continuity](03D-continuity.md) and the separate [live gate](03D-live.md). These are prospective requirements. No new implementation is certified by this document.

## How to use this register

- Progress each offline row from PENDING to IN_PROGRESS, then PASS, FAIL or BLOCKED. For a failure record the reproduction, actual result and recovery before replacing status. Keep the old evidence in a dated log.
- Each PASS needs a reference to the exact pytest node(s) or command, tested SHA, expected and observed facts and any limitation. A shared reference to a numbered evidence block in the review packet is fine. Record the actual measurements once. A suite count, matching snapshot alone, placeholder reference or previous release result is insufficient.
- All D01–D36 must pass for a ready-for-review recommendation. The three decisions and real-world evidence below are separate. Never treat pending live validation as a failed offline test or claim launch readiness from an offline pass.

## Offline implementation evidence

| ID | Step | Acceptance test | Status | Evidence |
|---|---|---|---|---|
| D01 | D0 | Verified PR #4 ancestry, intended branch, separate planning commit, no unrelated edits lost. | PASS | ca46e84 and continuity |
| D02 | D0 | Baseline Conda results, seed isolation, network traps, explicit child environment, no writes outside disposable stores except intended project edits. | PENDING | — |
| D03 | D1 | Before-fix evidence for S1, S2, S3, T1 and T2. Distinguish an existing failure from a passing control. | PASS | Five expected red cases at ca46e84 |
| D04 | D2 | S1 BSE-only to dual without NSE goes pending for every reader. Earlier verified state preserved, later NSE recovers. | PENDING | — |
| D05 | D2 | S2 actual date changes. No earlier opening carried across days. Correct pending date, due work and date-filter behavior before and after recovery. | PENDING | — |
| D06 | D2 | S3 timing rule exercised around IST midnight. Keep early issue-price evidence, document explicit vs unavailable timing, preserve historical records. | PENDING | — |
| D07 | D2 | Dual NSE preference, BSE-only, unknown venue, wrong venue, later non-benchmark open and no band or closing-price substitution. | PENDING | — |
| D08 | D2 | Split receipts in both orders, partial updates, late older import, exact replay, equivalent offsets, later same value and tied captures with stable source times. | PENDING | — |
| D09 | D2 | Profit, loss, flat 0%, negative reading and zero denominator. Recompute from prices despite incorrect stored gains. Research policy unchanged. | PENDING | — |
| D10 | D2 | Dated aliases, same-name separation, missing legacy fields, invalid latest outcome, reopen, failed write rollback and no invented revision. | PENDING | — |
| D11 | D2 | Planner, settlement, coverage, evaluation inputs, cached and uncached synthetic results and operational history agree at the same cutoff. No stale verified gain. | PENDING | — |
| D12 | D3 | T1 delayed detail and T2 delayed calendar withheld through ingestion minus 1 µs. Visible once at ingestion with original time. | PENDING | — |
| D13 | D3 | Activity and quality boundaries agree across offsets, IST midnight, inclusive end, reversed range, later mappings and old as-of. Opportunity basis preserved. | PENDING | — |
| D14 | D3 | Retained fields keep source and original times. Displaced reading unavailable, no obsolete baseline revival. No private diagnostics disclosed. | PENDING | — |
| D15 | D4 | CLI syntax, process exit codes, controlled errors, versioned success JSON, stable order, units and nulls. Real child process included. | PENDING | — |
| D16 | D4 | ID-only lookup, effective alias, same-name IPO isolation, unknown/future ID, hidden offer, missing schedule and dated legacy authority. | PENDING | — |
| D17 | D4 | Scoped evidence and attempted/successful times. Financial period compatibility, subscription receipts and explicit milestone roles with provenance. | PENDING | — |
| D18 | D4 | Applicable event IDs, decision timing, withholding reasons, historical decision bytes, pending or settled venue and applicable per-price facts. | PENDING | — |
| D19 | D4 | Missing, empty, read-only, older, malformed and populated WAL stores. No source initialization, repairs or business writes. Snapshot consistency during correction. | PENDING | — |
| D20 | D4 | No HTTP, training, model loading, inference, private payload, raw path, token, personal ledger, new intraday archive or UI change. | PENDING | — |
| D21 | D5 | CLI discovery through April listing correction using synthetic HTTP and operator files. Four distinct decisions for target, zero predictions. | PENDING | — |
| D22 | D5 | Holiday, opening vs pre-open, raw vs confirmed, too early, too late, missed close and one/two/longer session cases. No invented checkpoint. | PENDING | — |
| D23 | D5 | Rename, hidden offer, revised session/listing, delayed listing, suspension, resumption, withdrawal and financial refresh policy on real paths. | PENDING | — |
| D24 | D5 | ₹100 frozen, ₹103 revision, ₹98 actual, NSE ₹120 and BSE ₹122 yield ₹22. Correction to ₹121 yields ₹23. Prior cutoffs and exact replay stable. | PENDING | — |
| D25 | D5 | Duplicate and restart variants preserve logical receipts, decisions and outcomes. CSV and JSON confirmation parity, rejection and rollback. | PENDING | — |
| D26 | D6 | Partial calendar plus independent issuer fault, 503/404 recovery and access denial. Physical calls and 0/1/2 exits reconciled. | PENDING | — |
| D27 | D6 | Earlier-clock and forced contenders, malformed response, other issue progress, no leaked claims. Three repeat passes. | PENDING | — |
| D28 | D6 | 429 survives restart and new slot. Unaffected host progresses. Disable paths and resumption with no catch-up. | PENDING | — |
| D29 | D6 | Real process exits before and after commit. Replacement after expiry, no duplicate effect, no late stale write. | PENDING | — |
| D30 | D6 | Overnight, ordinary day, year boundary and combined failures rerun. New issue reports on both sides of relevant cutoffs. | PENDING | — |
| D31 | D6 | WAL backup and independent restore, checksums, integrity, foreign keys and copy-only ₹123 correction. All prior migration checks preserved. | PENDING | — |
| D32 | D6 | Per-scenario physical requests, logical jobs, exits, elapsed vs simulated time, recovery, row counts, SQLite/WAL bytes and backup/restore costs recorded. | PENDING | — |
| D33 | D7 | Runbook examples exercised, safe isolated quick start, observed CLI behavior, flag semantics, errors, disable and rollback steps. | PENDING | — |
| D34 | D7 | Coverage matrix identifies sources, units, operator inputs and unverified publication/rights. No automatic exchange or live verification claims. | PENDING | — |
| D35 | D8 | Exact focused, integration and complete Conda runs, P1–P23 regression suites, 96 replay cases, strict 3B guard and diff checks on stated SHA. | PENDING | — |
| D36 | D8 | Reviewer replay packet, caller audit, extra adversarial cases, limitations, clean intended diff, continuity and correct next gates. | PENDING | — |

## Independent decisions

| Required decision | Who records it | State |
|---|---|---|
| Technical review of 3D.1 at a named revision | Independent reviewer | Pending |
| Accept or revise offline work and authorize any next milestone | Joy | Pending |
| Accept real lifecycle with identified evidence and operator interventions | Joy after [3D.2](03D-live.md) | Pending, blocks public launch |

Local development in Phase 4 and then Phase 5 has separate approvals. A private or public deployment, live data access, automation activation and ML restart are separate decisions.

## Evidence log

Append entries here or reference stable headings in the review packet. Keep the initial failure, fix commit and observed recovery linked together. Record exactly which rows each entry covers.

D01 evidence is planning commit ca46e84 on the PR #4 merge. D03 evidence is five red cases in the two new D1 files against ca46e84. See continuity.

D0 baseline at ca46e84 passed 568 tests in 44.57s and the strict 3B guard, using a temporary IPO_HOME and copied tracked seed. D2 focused command `python -m pytest -q --tb=short tests/test_3d_settlement.py tests/test_tracking.py tests/test_owner_collection.py` passed 212 tests. S1 and S2 return pending across settlement, coverage and planning and recover when the missing benchmark arrives. S3 preserves the issue price and withholds a premature opening. Expanded cross-cutoff and rollback evidence is tracked separately. Next D3.

D3 `python -m pytest -q --tb=short tests/test_3d_activity.py tests/test_tracking.py tests/test_3c_reliability_closure.py` passed 313 tests. Both receipt kinds appear once at ingestion and are absent one microsecond earlier. Activity and quality use the same IST end-date cutoff. D4 adds the read-only CLI.

D4 `python -m pytest -q --tb=short tests/test_3d_report.py` passed seven cases. A real child matched the in-process JSON and left the source DB checksum and file list intact. Controlled errors cover missing, empty, malformed and unavailable stores, blank ID and naive time. D5 will exercise the report through a populated lifecycle.

D5 core multi-day CLI rehearsal passed in 1.86s for `tests/test_3d_lifecycle.py`. It produced four immutable decisions, zero predictions, two completed outcome revisions and ₹22 then ₹23, with ₹25 on the restore only. It exercised holiday, opening vs pre-open, sparse zero and negative captures and CSV/JSON duplicate confirmation. D6 covers failure interactions and additional measured runs. Shorter schedule and amendment variants still need evidence.

D6 combined partial calendar and malformed detail, unchanged historic cutoffs, one/two/four sessions, WAL correction during a read, turnout rollback and return to a prior listing date have permanent cases. The measured rehearsal command passed eight cases, with 115/53 ordinary runs/requests, 10/17 year boundary and 3+1/12 combined. The contention selection passed 67 three times in 11.00s, 10.95s and 12.00s. Combined 3C timelines were reused as named controls. Remaining specific cross-surface variants are recorded in the review.

D7 operator guide examples are executable through `test_operator_guide_examples_match_cli`. A first full-suite run exposed an older history fixture with an undated issuer and a validated legacy outcome. The shared resolver now preserves its previously supported venue when dated evidence supplies none. `python -m pytest -q --tb=short tests/test_history_audit.py tests/test_3d_lifecycle.py` passed ten cases. Next run the fresh-shell quick start and D8 verification.

Additional D6 proof uses a real outcome writer subprocess exiting immediately before or after transaction commit and checks read-only state plus replay. The year-boundary fixture now invokes the lifecycle CLI at two cutoffs without changing its network counts. D4 also covers old read-only files, dated aliases and hidden same-name issues. D7 fresh-shell quick start ran all documented read commands and verified ₹22. Final verification follows.

D5 variant verifies suspension, resumption, rename, delayed listing and withdrawal through actual CLI/managed HTTP. D6 now prints job counts, page size, main and WAL bytes, per-table deltas and restore duration for the multi-day case. The final settlement/lifecycle focus passed 15 tests. Full verification follows.

D8 additional adversarial checks verify split prices in both orders, equal-time capture order, equivalent-offset replay and a genuinely later same-value receipt. The ordinary-day and combined rehearsals now inspect the lifecycle CLI at historical boundaries and report backup, storage and logical job metrics alongside physical request counts. The child-only import issue from instrumentation was fixed and the ordinary run returned to 53 requests.
