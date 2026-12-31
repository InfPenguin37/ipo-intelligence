# Phase 4 continuity

**Accepted locally · 31 December 2026.** [PR #6](https://github.com/InfPenguin37/ipo-intelligence/pull/6) preserved 29 commits at `9e1f735` on 30 December. The merged tree matched the tested PR head `34c1815` with 780 tests passed locally. R0 requested [P52–P56 corrections](04-postmerge.md). The [H39 handoff](04-postmerge-review.md) led to P57 and P58. Joy accepted the [H44 retest](04-followup-review.md#local-acceptance) and authorized the corrective PR and merge. No separate reviewer approval is claimed. See the [Phase 5 entry decisions](05-acceptance.md#entry-decisions) before any prototype work. Earlier handoff instructions below describe historical stages.

**Historical checkpoint** H0–H14 implemented on phase-4-hosting. Final code and tests at db7189d. Stop for Astra's independent review. The first review command is `git diff --stat 98d5675...HEAD`. Then read the [review packet](04-review.md) and rerun the focused tests in the existing Conda environment.

Joy accepted Phase 3D.1 and assigned H0–H14 to Sol. Phase 3D.2 remains pending. Branch phase-4-hosting starts at merge 98d5675. Use the existing ipo-intel Conda environment.

| Section | State | Evidence and next action |
| --- | --- | --- |
| H0 | Complete | 4b6554d. Baseline 612 in 47.02s and strict 3B guard green. |
| H1 | Complete locally | Architecture inventory and cold process baseline. Lazy package exports remove estimator import for observation modules. |
| H2 | Complete locally | Official provider comparison dated 28 December. Safe fallback selected. Hosted limits require separate evidence. |
| H3 | Complete | Offline models, verified thresholds and atomic quota journal. |
| H4 | Implemented | Explicit fictional policy, safe source labels and dedicated roots. |
| H5 | Implemented | Validated version 1 contract and projection. |
| H6 | Implemented | Serial publication, read-only HTTP and rollback. First end-to-end dry rehearsal passed. |
| H7 | Implemented | WAL-aware verified copy and manifest. |
| H8 | Implemented | Local handoff, interruption and retired-writer fencing verified. |
| H9 | Exercised | April CLI timeline through six publication boundaries, restore and withheld ML; failure and privacy matrix in Phase 4 tests. |
| H10 | Exercised | Operations guide, lightweight hosting entry point, status and fictional website sample. |
| H11 | Complete locally | All 62 rows have evidence, with X01–X07 pending. |
| H12 | Complete | Tested db7189d with 666 passing tests, four focused matrices and three passing contention runs. Strict Phase 3B and diff checks passed. |
| H13 | Complete | Separate plan, implementation, fixture and evidence commits. |
| H14 | Ready for independent review | Review packet with measured workloads, F01–F36 and ten combinations. All external gates pending. |

## Correction log

H15 · 01dc862 on phase-4-hosting from 98d5675. Isolated ipo-intel Conda baseline with copied seed, python -m pytest -q --tb=short -p no:cacheprovider passed 666 in 45.67s. Strict 3B guard passed. Next H16, run python -m pytest -q tests/test_4_*corrections.py.

H16 · After b629d2d · P29–P43 REPRODUCED. All 20 cases in test_4_review_corrections failed on unchanged source, 2.69s. Reopened rows remain pending. Next H17 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H17 · After a877c1a · P38/P41 · C02–04 C09–10. Strict nested decoding before ETag and shared venues. 19 focused cases passed in 2.98s. Remaining corrections H18–23. Next H18 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H18 · After 581c500 · P29/P39 · C13–17. Durable intent, byte identity and ordered policy epochs. 19 focused cases passed in 7.74s including os._exit across switches and withdrawal. P43 still reproduced as expected. Policy changes in tests now declare epochs. Next H19 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H19 · After b0c72f4 · P32 P33 P36 P37 · D02 D03 D05–07 D12. Manifest v2, sealed file and archive identity, monotonic generation and retention. 23 focused tests passed in 4.28s. Retry accounting P40 remains for H21. Next H20 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H20 · After 2c2a1a0 · P31 P35 · D08–11. Explicit authority and existing-only writer admission. 22 focused cases passed in 3.67s including independent reopen and four subprocess interruption points. Next H21 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H21 · After 5f1031b · P30 P40 · B07–10 D07. UTC windows, atomic multi-resource tickets, monotone settlement, simulated dispatch and retry. 18 focused cases passed in 3.39s including competing subprocesses with one abrupt exit. Cancellation now uses ticket IDs. Next H22 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H22 · After 5d0df0d · P34 P42 · C02–11. Stored capture order, calendar and price provenance, v1/v2 fixtures. Initial run exposed 20 failures from a stored Calendar venue losing attribution. Matching its original receipt resolved these. 175 passed in 24.38s excluding P43. Unsupported-version probe uses 99. Next H23 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H23 · After affc12a · P43 · C16 D12 E05. Historical publication, activation, warning and backup cutoffs. Twelve tests passed in 5.07s. CLI checks unavailability before corrected publication and count at activation. Next H24 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py

H24 · After dcf48e8 · K01–K20 and F01–F36 · E01–05. dcf48e8 added interaction and populated historical checks. Measured-traffic helper and recovery measurements land here. Sixteen integration/lifecycle cases passed in 3.63s. Loopback required sandbox exception and passed, restricted fallback uses HTTP parser. Next verify exact source SHA. Next H25 · python -m pytest -q -p no:cacheprovider tests/test_4_*.py


## H25 · Review handoff

Joy separately confirmed implementation with Astra. Independent approval and owner acceptance remain outstanding. No external activation, PR or merge is authorized. The original H0–H14 checkpoint and the intermediate next-section notes above are historical.

| Section | Implementation commit | Result |
|---|---|---|
| H15 | b629d2d | Baseline and reopened register |
| H16 | a877c1a | 20 expected failures |
| H17 | 581c500 | P38, P41 |
| H18 | b0c72f4 | P29, P39 |
| H19 | 2c2a1a0 | P32, P33, P36, P37 |
| H20 | 5f1031b | P31, P35 |
| H21 | 5d0df0d | P30, P40 |
| H22 | affc12a | P34, P42 |
| H23 | b3a2b0a | P43 |
| H24 | dcf48e8 and 731bd15 | Combined rehearsals and measured profiles |
| H25 | Tested 731bd15, documentation from 375f28a | 747 passed in 53.45s, strict guard passed. Five rounds of 45. All 62 local rows evidenced. |

Next command for an independent reviewer is `git diff --stat 01dc862...HEAD`. Read [the packet](04-corrections-review.md) and use its isolated commands. No known local failing tests. Keep the seven external gates pending.

## Second correction pass

The bbf9ac1 review reproduced eight defects despite 747 passing tests. Keep the existing branch, use temporary fictional roots and the existing ipo-intel Conda Python. No deployment or user data changes.

1. H26 reproduce every defect and reopen affected rows.
2. H27 fix P48 tied subscription revisions, P49 venue amendments and P50 same-instant carry flags using persistent capture order.
3. H28 fix P44 ambiguous crash recovery and stale activation after rollback.
4. H29 bind the promoted database to its restore (P45) and reject snapshots containing later evidence (P46).
5. H30 revalidate all resources when dispatching a prepared ticket (P47).
6. H31 enforce IST opening eligibility in the independent reader (P51).
7. H32 repeat interactions, migration, Phase 4, full suite and strict guard. Reassess the register and stop for review.

Historical first command on unchanged product code with python -m pytest -q tests/test_4_closure.py.

H26 · On cb713ad all 17 new tests failed in 3.65 s as expected across P44–P51. Baseline review passed 747 tests on bbf9ac1. Next run tests/test_4_closure.py -k 'p48 or p49 or p50'.

H27 · P48–P50 C06–C10. Sourced revision identity, calendar order at explicit venue capture, tied partial field flags. First run exposed a legacy alias tie. Rerun of closure, review corrections, owner collection and tracking excluding pending findings passed 283 with 13 deselected in 17.36 s. Next test P44.

H28 · P44 C13 C15–C17. Ambiguous switch and rollback retain cutoff and activation fences, require a fresh build and cannot claim installation success. Phase 4 crash, rollback, withdrawal, concurrency, newer and P43–44 selection passed 36 in 11.15 s. Next test P45–46.

H29 · P45–46 D02–03 D06 D08–09 D11–12. Bound promoted copies, interrupted binding recovery, archive token removal, WAL and receipt cutoff checks. Recovery, historical and lifecycle selection passed 56 in 9.87 s. Next test P47 and quota transitions.

H30 · P47 B07–B10. Every prepared allocation needs a current grant inside the dispatch transaction. Covered mixed resources, reset, corrected or superseded readings, expiry, repeat dispatch and in-flight settlement. Budget and quota selection passed 29 in 3.80 s. Next test P51.

H31 · P51 C02 C09–10. The operational and public paths now share the IST listing-day rule. Verified NSE and BSE-only midnight, earlier final issue price, negative gain, conditional GET and HEAD. Reader and opening selection passed 25 in 2.01 s. Next run H32 full verification.

H32 · Stop for review. Code and tests at bed39b1fc644875eeb33863d3e118aedfbe081d8. Planning cb713ad, reproductions 19085f6, H27 073c52b, H28 833b092, H29 42abd7d, H30 35d664d and H31 bed39b1. Conda suite 780 passed, Phase 4 selection 168 passed, historical matrix 10 passed, concurrency and recovery 66 passed three times. The strict Phase 3B guard and all diff checks passed. See the [closure packet](04-closure-review.md) for exact commands, timings, four rehearsals and limitations.

Next reviewer command is `git diff --stat bbf9ac1..HEAD`. Read the closure packet and owner decisions before running the verification matrix. Use only fresh synthetic roots. Do not proceed to another phase.

H33 · 1cf5f2a on phase-4-postmerge-corrections. Full isolated baseline passed 780 in 57.14 s. See [corrective assignment](04-postmerge.md) for findings and order. Next run python -m pytest -q tests/test_4_postmerge.py before production edits.

H33 reproduction · All 24 new cases failed at bab15d3 with unchanged production code in 2.26 s. Four grants dispatched, one CLI backup succeeded too early, five archive substitutions escaped detection, two carry checks disagreed and twelve reader cases returned 200/200/304. Next H34, run the Phase 4 selection for p52, quota, budget and p47.

H34 · P52, B07–B10. Phase 4 selection 'p52 or quota or budget or p47' passed 32 in 4.29 s. Two independent connections stopped the paused publisher in all four cases. Mixed requests update valid periods without partial allocations. Reopening preserves the stop, unrelated resources and in-flight settlement. Next H35, test p53 and p46.

H35 · P53, D02 and D12. P53/P46 plus archive, historical and manifest tests passed 30 in 4.62 s. P56 backup substitution failed as expected in the first overlapping selection. A pinned WAL snapshot now fails early, succeeds at equality and reopens unchanged. Verification rejects a recomputed backdated manifest. Next H36, run P45/P56 and handoff, migration, lifecycle and archival checks.

H36 · P56, D03 and D09. First broad run exposed the April rehearsal's old scratch-directory dependency. Kept a separate 3D restore path and reran the identity, restore, backup, lifecycle and historical matrix. All 50 passed in 8.15 s. Sealed token is null. Foreign, substituted and interrupted stores are fenced. Explicit loss and two transfers reach epoch 3. Next H37, test p54 and confirmation, carry, milestone and venue cases.

H37 · P54, C06 and C08. Confirmation, milestone, venue, carry, receipt, P42, P48–50 and lifecycle selection passed 46 in 3.47 s. Exact receipt identities unite joint fields while preserving separate partial imports with identical clocks and revision. 12→0→12 and retries agree across projections. Explicit BSE retained on price-only change now carries its original time. Next H38, check both publication versions and all reader methods.

H38 · P55, C02, C03, C10, C16 and E09. Initial Phase 4 run passed 199 in 25.81 s. After adjacent cases, 56 focused checks passed in 7.55 s. Both versions reject recomputed contradictions before GET/HEAD/ETag. Valid partial evidence, withheld scope, null session open and exact 07:30 boundary survive. Next H39, run the combined recovery case, full suite and H32 matrices.

H39 combined · All 44 post-merge cases passed in 2.79 s including a stopped backup, invalidated publication grant, backdated copy refusal, corrected ₹23 on a promoted database, preserved joint evidence and rights withdrawal during another spending stop. Next run the full H39 matrix on this test revision.

H39 · [Independent review packet](04-postmerge-review.md). Tested c5e703e91be72ad69388c76b33c851d688833fd4. Full Conda 824 passed, Phase 4 212, migrations 10, concurrent recovery 81 × 3, loopback 1, strict guard and diff clean. All 62 locally evidenced. Four local profiles completed 1,285 reads without failures or reader writes. X01–X07 remain open. Start independent review with git diff --stat 1cf5f2a..HEAD. Stop for Joy before 5A or any external operation.

H40 · Review at 7d90602 reproduced a comparison restore failure with missing and pre-upgrade databases and accepted an absent benchmark despite explicit NSE. Joy assigned [H40–H44](04-postmerge.md#follow-up-after-review-of-7d90602). Next run tests/test_4_followup.py on unchanged source.

H41 · Seven regression cases failed on cf33e75 before production changes. Two absent databases returned missing_store and one pre-binding writer returned unverified_store_identity for comparison. Both v1 and v2 served NSE and dual cases with no benchmark through GET, HEAD and ETag. Next H42, run the P57 restore and handoff matrix.

H42 · P57, D03 and D10. Phase 4 selection 'p57 or p56 or p45 or handoff or restore or legacy or historical or migration or backup' passed 55 in 9.59 s. A real temporary archive generated with 1cf5f2a restored for comparison before and after simulated loss. Active and pending targets remain protected. Explicit loss and normal handoffs retain their identity requirements. Next H43, test P58 in both public contracts.

H43 · P58, C02, C09 and C10. Corrected a missing test-only import, then 58 focused publication and exchange tests passed in 2.70 s. Explicit NSE requires NSE in v1 and v2 even with missing or withheld results. Confirmed BSE and BSE with an unknown venue remain distinct. Next H44, run both suites, repeated recovery, loopback and strict checks.

H44 · 31 December 2026. [Review packet](04-followup-review.md) for 1d1b9c9dc534dba887c981d7c3eb96f9bea63aba. Full Conda 848, Phase 4 236, follow-up 24, migration selection 11, recovery 91 × 3 and loopback 1 passed. Strict guard and diffs clean. All 62 criteria locally evidenced. Earlier archive byte comparison passed before and after simulated loss. Four profiles completed 1,285 reads without failures. Next independent review starts with git diff --stat 7d90602..HEAD. No owner acceptance or 5A.

R0 disposition · 31 December 2026. The implementer retested `46eaca0` against `1d1b9c9`. All 848 tests passed. [Additional probes](04-followup-review.md#local-acceptance) covered six interrupted handoffs and 252 reader checks. Joy accepted local Phase 4 with X01–X07 open. After the corrective merge, verify the approved base includes `46eaca0` before starting any separately assigned work. Wait for R04.
