# Phase 4 correction review packet · 30 December 2026

Independent review and Joy's acceptance are pending. Joy separately authorized Astra to implement H15–H25. This is the implementer's local verification. Start a fresh independent review before a merge decision. The [original findings and assignment](04-corrections.md), [register](04-acceptance.md) and [operating procedure](04-operations.md) remain available.

The starting HEAD was 01dc862 with code db7189d, on phase-4-hosting descended from 98d5675. Tested implementation **731bd152048d7c2e58500a3c319bc058c3773a41**. Later commits change documentation only.

## Changes

| Commit | Scope |
|---|---|
| b629d2d | H15 plan, baseline and 37 reopened rows |
| a877c1a | H16 permanent reproductions before source changes |
| 581c500 | H17 decode and benchmark consistency |
| b0c72f4 | H18 transition recovery and permissions |
| 2c2a1a0 | H19 manifest and retention |
| 5f1031b | H20 authority and handoff |
| 5d0df0d | H21 quota windows and attempt accounting |
| affc12a | H22 capture order and v2 provenance |
| b3a2b0a | H23 reporting cutoff |
| dcf48e8, 731bd15 | H24 combined cases, recovery and traffic. Run the pair together because the traffic exercise imports the helper added in the second commit. |
| 375f28a | Contract, budget, procedures and architecture |

## Before and after

All 20 original parametrized probes failed in 2.69 s on the original implementation after b629d2d. Use test names containing each P number in test_4_review_corrections.py. The P29 fixture now explicitly orders the grant and withdrawal with epochs 2 and 3. The earlier unsupported-version fixture uses 99 because 2 is now supported. Cancellation uses the issued ticket and historical CLI inspection checks both sides of activation.

| Defect | Reviewed failure | Corrected local observation |
|---|---|---|
| P29 | Crash left a revoked ₹22 response readable | Reconciliation binds installed bytes to the right rules. Revocation removes current and prior eligibility before rollback fails. GET, HEAD and conditional GET return 503. |
| P30 | Offset spellings admitted both reservations | Two processes in one UTC window produce a single winning ticket. The loser projects 100. |
| P31 | Reserved name restored to an unreachable directory | Internal name rejected before transfer. |
| P32 | A ₹22 generation substituted for a ₹23 request | Directory, expected identity and manifest must agree. Authority stays at epoch 1. |
| P33 | Modified clocks reported zero exposure | Full manifest digest invalidates the altered point. Lost recovery is refused. |
| P34 | Lexical revision order selected 12× | Persistent evidence order selects 0× for both live and final. |
| P35 | Missing active database reported unchanged or recreated | Replay and writer admission fail. No replacement file. |
| P36 | Out-of-order generation reported success after deletion | Reject a new backdated request. Retain seven daily and two important generations with deterministic ties. |
| P37 | Same-trigger corrupt archive blocked retry | Invalid archive excluded. A separate verified generation survives retry. |
| P38 | Duplicate keys or inconsistent venue served with HTTP 200 | Strict decoding and semantic checks before ETag or body. Controlled error. |
| P39 | Rollback lost high-water cutoff, order-only rule change removed valid data | Intermediate cutoff refused following crash and rollback. Canonical policy preserves compatible bytes. |
| P40 | Settlement reached other windows, failed trigger could not retry | Exact ticket settlement. Uncertain exposure retained and a distinct attempt can retry under remaining capacity. |
| P41 | Slash or lowercase exchange strings yielded empty lists | Shared parsing yields BSE and NSE with NSE selected. |
| P42 | Retained price labelled new, identical calendar refetch invisible | Receipt origin preserved at equal and different times. A later band receipt changes the revision. |
| P43 | Historical status surfaced a future correction | Current information unavailable before publication or activation. No synthetic history. |

During development a new provenance test exposed a missing venue in prior settlements. Twenty related cases failed. A frozen Calendar reference now requires its matching original timestamp and permitted receipt. The rerun passed 175 tests with P43 then outstanding. The sandbox also denied loopback binding. An authorized loopback run passed and the restricted default exercises the HTTP parser over an in-memory stream.

## Failure and recovery checks

The following names refer to pytest functions in the Phase 4 test modules, with the common test_ prefix omitted. Each combined scenario uses one shared fixture or timeline.

| F | Test | Observed boundary and recovery |
|---|---|---|
| 01 | ist_midnight_and_stale_source | Failed source preserves readable, aged evidence |
| 02 | partial_calendar_and_detail_failure_publishes_unchanged_membership | Both issues retained on partial calendar |
| 03 | Same test, timeout and encoding variants | Affected reading unavailable, later 0× appears |
| 04 | crash_publication_boundary | Before validation retains original |
| 05 | crash_publication_boundary | Before switch retains old document, replay installs new |
| 06 | crash_publication_boundary | After switch reconciles complete bytes and permits compatible rollback |
| 07 | concurrent_publish_read_and_clock_skew | Older contender fenced |
| 08 | Same concurrent test | Complete prior read while replacement paused |
| 09 | corrupt_candidate_current_and_expired_rollback | Invalid candidate preserves current |
| 10 | Same corruption test | Damaged current gives 503, eligible rollback succeeds |
| 11 | Same corruption test | Expired previous unavailable |
| 12 | unknown_schema_optional_and_nested_field | Version 99 rejected |
| 13 | Same contract test | Documented optional refresh accepted |
| 14 | p29_k11_withdrawal_after_crash | Withdrawal survives failed rollback |
| 15 | p38_nested_duplicate_rejected_before_etag | Private marker never returned |
| 16 | loopback_independent_static_reader | POST 405, private path 404 |
| 17 | budget_shared_stale_reset_and_interruption | Absent meter unknown |
| 18 | concurrent_quota_subprocess_interruption | One admission including interrupted exposure |
| 19 | k07_viral_traffic_during_provider_outage | Denied new dispatch retains dated file |
| 20 | interrupted_backup_replay | Before install retry creates a copy, after install reuses it |
| 21 | p37_corrupt_daily_retry | New verified copy after damage |
| 22 | crash_handoff_and_updated_replay | Four process exits, repeat reaches one owner |
| 23 | Same handoff test | Legitimate live update survives replay |
| 24 | k20_concurrent_backup_handoff_correction_publication | Late old writer denied |
| 25 | restore_expired_job_cannot_authorize_retired_writer | Reopened owner resumes only eligible work |
| 26 | identical_and_same_value_later | No-op avoids rotation |
| 27 | p42_calendar_same_value_and_omission | New receipt advances semantic revision |
| 28 | publication_retention_only_one_previous and partial lifecycle | Bounded private rotation and overwritten reading unavailable |
| 29 | exchange_and_actual_date_amendments | Dual listing pending until NSE open |
| 30 | Same amendment test | New actual date does not inherit prior opening |
| 31 | ist_and_subscription_cutoffs | Pending count changes on IST day boundary |
| 32 | year_boundary_and_daily_calendar_grace | Partial on January 1, complete refresh restores freshness |
| 33 | verified_recovery_after_simulated_host_loss | Verified ₹22 restored, displaced ₹23 preserved |
| 34 | k07_viral_traffic_during_provider_outage | 1,000 requests with network and SQLite connections forbidden |
| 35 | missing_store_empty_and_unsafe_paths | Initialized empty database publishes zero issues |
| 36 | Same empty-store test | Missing database gives missing_store, no publication |

| K | Test | Joint result |
|---|---|---|
| 01 | partial_calendar_and_detail_failure_publishes_unchanged_membership | Mocked partial feed, timeout and publication preserve identities |
| 02 | concurrent_publish_read_and_clock_skew | Reader sees complete ₹22 before correction to ₹23 |
| 03 | k03_budget_boundary_before_and_after_important_backup | Denied important backup leaves ₹23 committed |
| 04 | k04_crash_quota_replay | Interrupted switch and replay leave one uncertain debit, verified backup replay adds none |
| 05 | restore_expired_job_cannot_authorize_retired_writer | Interrupted handoff, expired job and retired owner stay fenced |
| 06 | k06_withdrawal_rollback_and_quota | Even a failed rebuild cannot restore withdrawn data |
| 07 | k07_viral_traffic_during_provider_outage | Stale usage blocks dispatch. All public adapter reads complete. |
| 08 | k08_delayed_identity_and_receipt_boundary | Rename becomes eligible exactly at ingestion |
| 09 | k09_concurrent_failure_skew | Failure after switch leaves complete newer revision and blocks older contender |
| 10 | april_cli_lifecycle_publishes_and_restores | ₹25 correction on restored copy, original ₹23, frozen rows identical |
| 11 | p29_k11_withdrawal_after_crash | Killed after grant and switch. Withdrawal blocks conditional reads too. |
| 12 | p39_k12_rollback_watermark_after_crash | 10:02 refused after 10:05 install and later rollback |
| 13 | concurrent_quota_subprocess_interruption | UTC and IST contenders admit one |
| 14 | p40_k14_retry_budgeted_backup | New ticket succeeds with independent remaining capacity |
| 15 | p33_k15_timestamp_corruption | Unverified recovery clock excluded during loss |
| 16 | p32_k16_wrong_generation_handoff | Swapped manifest refuses ownership change |
| 17 | p35_k17_missing_active_db | Replay and writer both refuse absent file |
| 18 | p34_k18_restricted_milestone | Later restricted correction displaces previous public value |
| 19 | k19_restored_history_and_correction | 600-second gap, later amendment excluded at previous cutoff |
| 20 | k20_concurrent_backup_handoff_correction_publication | Transfer, backup and publication finish. Retired correction refused without deadlock. |

## Verification commands and results

Run from the repository root with the existing ipo-intel Conda interpreter first on PATH. Each independent shell used a fresh root.

```bash
conda activate ipo-intel
export PYTHONPATH="$PWD/src" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export IPO_HOME="$(mktemp -d)"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
cp -R seed "$IPO_HOME/"
unset IPO_ENABLE_SCRAPERS IPO_ENABLE_AUTOMATION
set -e
run_matrix() {
  python -m pytest -q --tb=short -p no:cacheprovider "$@"
}
run_matrix tests/test_4_*corrections.py
run_matrix tests/test_4_*.py
run_matrix tests/test_3d_*.py
run_matrix tests/test_{tracking,forecast_ledger,owner_collection,pipeline_cli_app}.py
run_matrix tests/test_collection_reliability.py tests/test_3c_*.py
run_matrix tests/test_4_*.py -k 'historical or legacy or migration or schema'
for round in 1 2 3 4 5; do
  run_matrix tests/test_4_*.py tests/test_collection_reliability.py tests/test_3c_reliability_closure.py -k 'concurrent or crash or interrupt or restart or contention or snapshot or handoff or quota or rollback or withdrawal or recovery or p30 or p40 or k20'
done
run_matrix tests/test_4_integrated_corrections.py -k loopback
run_matrix
python scripts/check_3b_acceptance.py --require-closure
git diff --check
git diff --cached --check
git diff --check 98d5675...HEAD
git diff --stat 01dc862...HEAD
git diff 731bd15..HEAD -- src tests scripts
```

| Selection | Passed | Seconds |
|---|---:|---:|
| Starting baseline | 666 | 45.67 |
| Corrective modules | 81 | 11.21 |
| Phase 4 all | 135 | 21.04 |
| 3D | 43 | 6.69 |
| Tracking, ledger, owner decisions, AppTest | 240 | 11.84 |
| Collection and 3C | 247 | 15.62 |
| Historical, migration, schema and legacy | 10 | 1.89 |
| Five contention rounds | 45 each | 10.02 / 10.70 / 10.17 / 10.00 / 9.99 |
| Loopback selected separately with local bind permission | 1 | 1.82 |
| Full available suite | 747 | 53.45 |

No skipped tests reported. The strict 3B guard passed with zero open implementation criteria. Working, staged and branch whitespace checks passed. Artifact review found only the fictional v2 fixture added to tracked data. Existing v1 bytes and all six historical SQL fixtures are unchanged. The six migration tests now populate a nullable historical record, issue identity and private artificial record, compare database evidence before and after, and reopen each copy in another process.

## Measured rehearsal evidence

```bash
export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
for profile in normal busy stress viral; do
  python -m ipo_intel.hosting_cli hosting-rehearsal --root "$IPO_HOME/$profile" --profile "$profile" > "$IPO_HOME/$profile.json"
done
```

Each profile ran in a new process. The [operator examples](04-operations.md) also returned valid, stale, three issues, 88 inventory objects, unchanged rebuild, UNKNOWN for empty meters, and restored daily-copy. The April mocked lifecycle executed 41 CLI invocations, 26 intercepted requests and four frozen decision rows with zero predictions. The separate local profile simulation spans 359,700 seconds of fictional time and makes no live requests.

| Profile | Clients / reads | 200 / 304 | Body bytes returned | Adapter seconds | Median / p95 ms | Process peak bytes |
|---|---|---|---:|---:|---|---:|
| Normal | 10 / 10 | 7 / 3 | 51,236 | 0.0064 | 3.70 / 5.51 | 204,963,840 |
| Busy | 25 / 25 | 17 / 8 | 287,181 | 0.0318 | 24.32 / 30.31 | 208,207,872 |
| Stress | 25 / 250 | 167 / 83 | 4,927,104 | 0.5531 | 44.42 / 65.96 | 209,076,224 |
| Viral | 50 / 1,000 | 667 / 333 | 19,591,104 | 2.1903 | 83.25 / 114.06 | 217,366,528 |

All profiles had zero unexpected failures, zero unavailable responses during load and no reader-induced business commits. GET, HEAD and conditional GET ran in synchronized local adapter waves. K07 forbids upstream and database connections. A separate local HTTP test verifies routing. Latency excludes external network and browser time. Peak process memory includes the synthetic writer. The concurrent test suites and profiling were run in separate isolated roots on a shared machine.

| Profile | JSON / gzip bytes | DB before / after bytes | Sampled WAL bytes | Backup DB / complete archive bytes | Backup / restore including reopen / final reopen ms |
|---|---|---|---:|---|---|
| Normal | 12,809 / 1,312 | 380,928 / 380,928 | 65,952 | 380,928 / 386,601 | 25.78 / 22.18 / 8.82 |
| Busy | 31,909 / 1,479 | 413,696 / 413,696 | 65,952 | 413,696 / 419,371 | 27.86 / 28.14 / 14.05 |
| Stress | 58,656 / 1,697 | 458,752 / 462,848 | 86,552 | 462,848 / 468,529 | 29.66 / 35.16 / 19.49 |
| Viral | 58,656 / 1,697 | 458,752 / 462,848 | 86,552 | 462,848 / 468,529 | 32.88 / 40.60 / 21.77 |

Local transfer and installation including archive checks took approximately 13.36, 14.10, 15.67 and 18.83 ms respectively, calculated as total restore less the separately measured final reopen. Every healthy copy matched the source at 2026-04-10T05:30:00Z with a measured zero-second simulated gap. No partition recommendation. In the separate lost-host rehearsal the incident followed the last verified ₹22 by 600 seconds. The displaced authority retained ₹23. No intervening observation was fabricated. Detection, machine replacement and remote transfer remain unmeasured.

## Migration, limitations and independent challenges

Use new disposable roots. No changes to the production database schema, preserved historical fixtures, UI or ML behavior. See [v1 and v2](04-publication.md), [accounting](04-budget.md), [architecture](04-architecture.md) and [incident procedures](04-operations.md). Only strict v1 comparison evidence survives where its integrity can be established. Legacy backup times are unverified. Existing quota exposure cannot be silently reset. Operators must quiesce processes outside the local writer protocol.

All 62 [local criteria](04-acceptance.md) have implementation evidence. X01–X07 remain pending. No card, accounts, hosted service, provider enforcement, independent disk, unattended collection, live source rights, 3D.2 lifecycle or production launch were exercised. The fictional simulator is local and incurs no new service charge. Preserved damaged or interrupted private material can consume extra space. Check it during recovery. The 24-hour rollback allowance limits eligibility and cleanup runs during subsequent publication activity.

For independent review, kill a publisher while changing permission epochs. Attempt stale and same-epoch policy replay. Substitute a valid archive after staging. Remove the active store while retaining writer metadata. Race equivalent billing windows, settle a ticket after reset and repeat a denied backup. Compare tied-source milestone corrections with direct operational reads. Check the exact activation boundary after display rollback. Reconfirm all external gates remain closed.
