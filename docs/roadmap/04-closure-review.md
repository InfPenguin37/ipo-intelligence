# Phase 4 local closure review · 30 December 2026

Request independent review of **bed39b1fc644875eeb33863d3e118aedfbe081d8** on phase-4-hosting. This is implementer evidence. Independent sign-off, Joy's acceptance and X01–X07 are pending. The next step is review only. Phase 3D.2, external operation, ML and Phase 5 remain outside this pass.

The review of bbf9ac1 found P44–P51 beyond the previous 747 tests. cb713ad recorded H26–H32 and reopened 31 register rows. All 17 initial cases in 19085f6 failed against unchanged product code in 3.65 s. The final closure module contains 33 cases. The [prior packet](04-corrections-review.md) preserves H15–H25, F01–F36 and K01–K20. Those suites ran again in the Phase 4 selection. Historical provider research remains dated evidence only.

## Reproduction and recovery

| ID | Failure on reviewed implementation | Corrected behavior and permanent evidence in tests/test_4_closure.py | Commit |
|---|---|---|---|
| P44 | Damaged or absent file after a killed ₹23 switch allowed a ₹22 build. An earlier request could undo a later rollback. | test_p44_* kills real publish and rollback subprocesses. Repeated stale builds fail even on restart. A current rebuild succeeds. Damage during finalization cannot report success. | 833b092 |
| P45 | A healthy ₹22 SQLite file under the ₹23 manifest passed replay. | test_p45_* denies replay, writes, publication, backup and status after substitution. Killing the handoff on each side of the identity commit fences access until replay. Later business edits survive. Even a backup of the same active epoch has no live token. | 42abd7d |
| P46 | A 10:00 backup included evidence ingested at 10:05 and reported no gap. | test_p46_* rejects later calendar, outcome and detail evidence. A real CLI backup with a pinned WAL reader fails at the earlier cutoff, succeeds at equality and remains invisible to earlier status. | 42abd7d |
| P47 | A prepared prior-period ticket could dispatch after a new period had spent the remaining capacity. | test_p47_* checks disjoint windows, one stale resource, missing or early clocks, same-time corrections, dispatch replay and terminal settlement after reset. A prepared ticket requires the same valid meter grant on all resources. | 35d664d |
| P48 | Three distinct revisions 12×, 0×, 12× left live at 0× and final at 12×. | test_p48_* retains 12× in both. Replaying the middle event is a no-op. No intraday value archive was introduced. | 073c52b |
| P49 | A BSE-only settlement masked a tied dual-listing amendment. | test_p49_* preserves the earlier view until ingestion, then selects NSE, suspends the superseded gain and verifies ₹23 when settled. A separate operator venue between two calendar receipts uses persisted ordering. | 073c52b |
| P50 | A later partial fetch at the same instant made omitted values look new. | test_p50_* keeps source and observation time, flags the omitted figure as carried and displays the new zero in both financial and live subscription cases. | 073c52b |
| P51 | The reader accepted an opening before listing even with a recomputed digest. | test_p51_* rejects GET, HEAD and conditional GET one microsecond before IST midnight. At midnight both exchanges pass the same rule as settlement. Earlier issue price, negative gain and conditional 304 remain valid. | bed39b1 |

## Reproducible verification

Use the existing Conda environment and a fresh temporary IPO_HOME for each independent shell. No installs or provider calls. The focused rounds and full suite used separate roots. No skipped tests were reported.

```sh
conda activate ipo-intel
export PYTHONPATH="$PWD/src" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export IPO_HOME="$(mktemp -d)"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
cp -R seed "$IPO_HOME/"
unset IPO_ENABLE_SCRAPERS IPO_ENABLE_AUTOMATION
run_matrix() {
  python -m pytest -q --tb=short -p no:cacheprovider "$@"
}
run_matrix tests/test_4_*.py -k 'historical or legacy or migration or schema'
for round in 1 2 3; do
  run_matrix tests/test_4_*.py tests/test_collection_reliability.py tests/test_3c_reliability_closure.py -k 'concurrent or crash or interrupt or restart or contention or snapshot or handoff or quota or rollback or withdrawal or recovery or p30 or p40 or k20 or p44 or p45 or p47'
done
run_matrix tests/test_4_*.py
run_matrix tests/test_4_integrated_corrections.py -k loopback
run_matrix
python scripts/check_3b_acceptance.py --require-closure
git diff --check
git diff --cached --check
git diff --check 98d5675...HEAD
git diff bed39b1..HEAD -- src tests scripts
```

| Verification | Observed |
|---|---|
| Historical, migration, legacy and schema | 10 passed in 1.99 s |
| Concurrency and recovery | 66 passed each round in 12.78, 12.78 and 12.88 s |
| Phase 4 | 168 passed in 23.24 s |
| Actual loopback HTTP | 1 passed in 2.26 s with local socket binding available. The sandboxed suite also supports a parser fallback. |
| Full suite | 780 passed in 59.75 s |
| Strict Phase 3B guard | Passed, zero open implementation criteria |
| Diff checks | Working, staged and branch checks clean. No runtime data, model artifacts or fixture replacements in this pass. |

## Rehearsal

Executed the [operator commands](04-operations.md) with scrapers and automation disabled and a fresh temporary root for each profile. Each call used python -m ipo_intel.hosting_cli hosting-rehearsal --root "$trial/$profile" --profile "$profile". The normal run also exercised check, inspect, status, inventory, unchanged build, busy budget with empty inputs, daily backup and comparison restore. Inventory returned 89 objects. The missing meter returned UNKNOWN. The stale calendar was labelled stale.

| Profile | Simultaneous readers | Responses | Failures | Backup ms | Restore including reopen ms | Reopen ms |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 10 | 10 | 0 | 31.28 | 25.24 | 8.29 |
| Busy | 25 | 25 | 0 | 33.28 | 30.07 | 12.96 |
| Stress | 25 | 250 | 0 | 35.59 | 38.51 | 19.49 |
| Viral | 50 | 1,000 | 0 | 36.29 | 38.11 | 19.51 |

These are local adapter timings under concurrent test load. The 1,285 reads caused zero business writes. All four profiles produced ₹22, corrected ₹23, separate copy ₹25, zero healthy protection gap, no live requests and a simulated hard stop. The separate lost-host scenario retained its 600-second simulated gap. The April lifecycle preserved four private frozen decisions. Real traffic capacity, remote restore time, provider spending controls and source rights remain unverified.

## Upgrade scope and residual limits

See [H26–H32 operating notes](04-operations.md#h26h32-recovery-and-upgrade-notes). The new outcome_calendar_order table contains order metadata for new explicit venue captures. No old tie order, overwritten live value or unknown clock is reconstructed. No migration was performed on user data. The active binding is for managed promoted copies. It does not authenticate an arbitrary external writer or protect against replacement of all trusted controls together. Sealed snapshot checks cover known dated evidence, not arbitrary text inside personal companion files. Dispatch uses an explicit simulated time. A future real adapter must use a current clock and separately prove provider-side stops. No UI, live service, forecast or automation was activated.
