# Phase 4 · R0 corrections through H39

**Historical handoff.** Review at 7d90602 found P57 and P58. Use [H44](04-followup-review.md) for the current revision and reviewer instructions.

**30 December 2026 · Local implementation evidence only.** Tested on phase-4-postmerge-corrections at `c5e703e91be72ad69388c76b33c851d688833fd4`. Production changes end at dee77e5. Base 1cf5f2a contains planning documents above PR #6 merge 9e1f735. Start with `git diff --stat 1cf5f2a..HEAD` and `git diff --exit-code c5e703e..HEAD -- src tests scripts`. Review the [assignment](04-postmerge.md), [register](04-acceptance.md), [prior evidence](04-closure-review.md) and [operating limits](04-operations.md#h33h39--operating-after-the-r0-corrections).

## Findings and implementation evidence

The isolated baseline passed 780 tests in 57.14 s. Planning commit bab15d3 recorded 13 reopened and two extended criteria. Test commit 6ba2de3 reproduced all 24 original cases before source changes. They failed in 2.26 s. [The permanent regression module](../../tests/test_4_postmerge.py) now has 44 cases including adjacent boundaries and recovery. The remaining 47 local claims retain their previous evidence.

| Finding / criteria | Observed before | Correction and observed result |
|---|---|---|
| P52 · B07–B10 | A paused publisher could dispatch after spending protection disappeared or a multi-resource update failed. | 7def804 commits invalidation, stops and valid meter changes in the same transaction even after refused admission. Four two-connection variants cancelled the earlier attempt before installation. New metering recovered, with no partial allocations. Unrelated and already dispatched work survived. |
| P53 · D02, D12 | The CLI certified a 10:00 IST cutoff and zero gap despite a 10:05 saved snapshot. | 46dae31 covers common evidence columns and qualified clocks. With a pinned WAL reader the first command now fails, status has no verified point, the exact cutoff succeeds and the copy reopens. A manifest dated one microsecond too early fails verification even with its identity recomputed. |
| P56 · D03, D09 | A sealed ₹22 backup replaced the first live writer after its ₹23 correction. | f6601ea binds the first database before admission and seals all managed copies. Write, status, publish, backup and transfer refused the replacement. Inventory refused a partially initialized root. Explicit loss and a subsequent handoff reached epoch 3 and fenced retired writers. Six historical schema cases compare all original schema objects and rows in an inspection copy without the hosting-only table. |
| P54 · C06, C08 | Three of four newly confirmed fields looked carried. A retained explicit venue looked new. | 88aef7c matches stored confirmation receipts and shares the outcome capture decision. All four flags are fresh together. Separate partial imports with tied source, revision and clocks stay separate. 12× → 0× → 12× and exact replay agree in both projections. Earlier BSE receipt retained its source and timestamp after a price correction. |
| P55 · C02, C03, C10, C16, E09 | Six contradictory examples in each version gave 200, 200 and 304 after semantic revision recomputation. | dee77e5 checks related facts before serving. GET, HEAD and conditional GET now give 503 for all twelve. Covered unknown opens, valid withheld values, partial coverage, 07:30 IST grace, missing attempts, equivalent instants, session order and pending reasons. Original v1/v2 fixtures are unchanged. |
| H39 · E01–E10 | Prior evidence is retained. | c5e703e combines a blocked backup, cancelled publication, later evidence, restored correction, joint milestone and permission withdrawal. A denied rebuild cannot leave restricted bytes available. A permitted retry publishes a valid empty issue list with zero verified outcomes. |

The first identity run exposed a test dependency on an implicitly created scratch directory. The mocked collector now writes to the managed database throughout the April timeline. Its separate 3D restore exercise retains its own scratch directory. All six stages and frozen decision comparisons passed. No user database or model migration was performed.

## Reproduction

Use the existing ipo-intel Conda environment. The runs below selected its Python via PATH. Start the full and focused runs in separate fresh temporary roots. All network-facing IPO transports in the lifecycle tests are mocked. The loopback run requires a permitted local socket.

```sh
conda activate ipo-intel
export PYTHONPATH="$PWD/src" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export IPO_HOME="$(mktemp -d)"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
cp -R seed "$IPO_HOME/"
unset IPO_ENABLE_SCRAPERS IPO_ENABLE_AUTOMATION
run_phase4_checks() {
  python -m pytest -q --tb=short -p no:cacheprovider "$@"
}
run_phase4_checks tests/test_4_postmerge.py
run_phase4_checks tests/test_4_*.py -k 'historical or legacy or migration or schema'
for round in 1 2 3; do
  run_phase4_checks tests/test_4_*.py tests/test_collection_reliability.py tests/test_3c_reliability_closure.py -k 'concurrent or crash or interrupt or restart or contention or snapshot or handoff or quota or rollback or withdrawal or recovery or p30 or p40 or k20 or p44 or p45 or p47 or p52 or p56'
done
run_phase4_checks tests/test_4_*.py
python -c 'import socket; socket.socket().bind(("127.0.0.1",0))'
run_phase4_checks tests/test_4_integrated_corrections.py -k loopback
run_phase4_checks
python scripts/check_3b_acceptance.py --require-closure
git diff --check
git diff --cached --check
git diff --check 9e1f735...HEAD
```

| Run | Result |
|---|---|
| Post-merge cases on the tree committed as c5e703e | 44 passed in 2.79 s, included again in the suites below |
| Historical, migration, legacy and schema | 10 passed in 2.35 s |
| Repeated concurrency and recovery | 81 passed each round in 14.40, 14.85 and 14.08 s |
| Phase 4 | 212 passed in 26.70 s |
| Actual local loopback | 1 passed in 1.70 s, bind verified separately |
| Full suite | 824 passed in 63.09 s |
| Strict 3B guard and diff | Zero open 3B implementation criteria and clean working, staged and branch checks |

## Offline operating evidence

Ran the [operator commands](04-operations.md) in temporary roots, with both IPO_ENABLE_SCRAPERS and IPO_ENABLE_AUTOMATION set to 0.

```sh
export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
trial=$(mktemp -d)
for profile in normal busy stress viral; do
  python -m ipo_intel.hosting_cli hosting-rehearsal --root "$trial/$profile" --profile "$profile" > "$trial/$profile.json"
done
root="$trial/normal"
at=2026-04-10T11:00:00+05:30
```

| Profile | Clients | Reads | Failures | Backup ms | Restore including reopen ms | Reopen ms |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 10 | 10 | 0 | 32.43 | 24.97 | 7.59 |
| Busy | 25 | 25 | 0 | 35.24 | 31.19 | 12.64 |
| Stress | 25 | 250 | 0 | 37.31 | 38.37 | 17.93 |
| Viral | 50 | 1,000 | 0 | 34.73 | 38.83 | 18.08 |

All four local simulations yielded ₹22 initially, ₹23 corrected and ₹25 in an independent copy. All reported zero healthy protection gap, zero reader business writes, zero live requests and STOPPED at the spending limit. The separate normal-profile CLI checks validated the document, reported the expired calendar as stale, counted 90 inventory objects including the binding, returned unchanged on rebuild, reported UNKNOWN for missing meters and restored a daily copy. These timings measure the local adapter only.

## Remaining boundaries and review request

The register has local evidence for all 62 criteria. X01–X07 remain open. Prior provider research was not refreshed. No provider-side guarantee, off-host backup, real data permission, real IPO trial, live operation or website is claimed. Existing unbound fictional roots are ineligible. Preserve them for comparison. A raw live clone with the same token or a replaced set of trusted controls is outside the managed-archive guarantee. Undated records cannot prove age. Missing receipt history cannot prove a joint capture. No inferred history was added.

**Next action is independent review.** Challenge each finding on the tested code using fresh synthetic roots, including denial during concurrent work, initial and promoted store substitution, archival clocks, partial imports with tied provenance, and valid versus malformed v1 and v2 documents. Compare the actual diff and test evidence. Report remaining blockers before asking Joy to decide local acceptance. No push, PR, merge, 5A, external actions or ML work is authorized by this handoff.
