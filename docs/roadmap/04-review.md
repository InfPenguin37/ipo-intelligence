# Phase 4 review packet

**Status:** Local implementation and evidence ready for Astra's independent review. Tested tree db7189de67f0ddf5bba64c0eb2e9759a0d4b2660, starting from merged 98d5675. All 62 local rows have evidence in the [register](04-acceptance.md). Owner acceptance of Phase 4, real collection, hosting and Phase 5 remain pending.

## Changes and design decisions

- A private Python collector and SQLite database remain the authoritative architecture. The local demonstration writes no production state. The static reader uses validated current.json and operates independently of the database, collection stack and estimator imports.
- The projector reuses dated operational identity, settlement, statement, subscription, schedule and milestone selectors. It applies a separate fictional, per-source/category permission policy to returned fields and derivatives. The sample contains approved fictional values and labels. Phase 4 grants no real source sharing rights.
- Publishing uses a writer barrier, private staging, validation, fsync and atomic replacement. It retains one previous compatible private document, advances a monotonic cutoff watermark even for an unchanged revision, and rechecks policy on rollback. Readers of a corrupt current document receive an unavailable response until verified rollback or rebuild.
- SQLite remains on the same filesystem for actual collectors. The rehearsal uses private SQLite backup, logical row hashes, verified manifests, explicitly allowed companion files, a restore copy and a simulated writer epoch. Legacy tables and revisions remain intact. No production schema conversion or migration is required for the local tools.
- A future single-host Python implementation is the first hosted path to validate. None of the investigated complete hosted stacks proved all no-card, hard-spending-stop, storage and schedule conditions. The working fallback is local collection with a separately authorized future static destination. See [the provider decision](04-architecture.md) and [capacity estimates](04-budget.md).
- Budget increments, shared usage, reporting lag, future reservation costs and recovery headroom are counted in the local simulation. A future provider must enforce the hard stop on uncontrolled public requests. The journal does not impose provider throttling. Existing collection cadences, UI, ML logic and scheduler settings remain independent of the reference tooling.

## Commits

| Revision | Scope |
| --- | --- |
| 4b6554d | Separate H0 plan and register |
| d4c4e6c | Official provider comparison and lazy estimator exports |
| c84e6e9 | Offline budget estimates and concurrent quota reservations |
| 9c41b4a | Publication contract, permission projection and atomic reader |
| a5dab9e | Snapshot backup, restoration, writer authority and command interface |
| 9a292a8 | Isolated clock reader, fault regressions and lifecycle integration |
| db7189d | Rehearsal guide, cost worksheet and fictional website fixture |

## Reproduction and results

Use the existing ipo-intel Conda environment. Set PYTHONPATH to src and OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1. Set a temporary IPO_HOME, a temporary IPO_FORECAST_LEDGER_PATH and copy seed into the temporary root. Leave scraper and automation overrides unset for the full test suite, which controls mocked collection internally. Use both switches off for manual hosting commands. The [runbook](04-operations.md) was exercised from a fresh isolated directory. Its commands reported valid publication, stale calendar, reproducible inventory with 88 objects, unchanged build, explicit unknown quota and verified independent restore.

```sh
python -m pytest -q --tb=short tests/test_4_*.py
python -m pytest -q --tb=short tests/test_3d_{review,lifecycle,settlement,activity,report}.py
python -m pytest -q --tb=short tests/test_{tracking,forecast_ledger,owner_collection,pipeline_cli_app}.py
python -m pytest -q --tb=short tests/test_{collection_reliability,3c_corrections,3c_reliability_closure,3c_bidding_day}.py
for round in 1 2 3; do
  python -m pytest -q --tb=short tests/test_4_hosting.py tests/test_collection_reliability.py tests/test_3c_reliability_closure.py -k 'concurrent or crash or interrupt or restart or contention or snapshot or handoff' || break
done
python -m pytest -q --tb=short -p no:cacheprovider
python scripts/check_3b_acceptance.py --require-closure
git diff --check
git diff --cached --check
git diff --check 98d5675...HEAD
```

| Result | Observed |
| --- | --- |
| Clean baseline at 4b6554d | 612 passed in 47.02s |
| Phase 4 | 54 passed in 9.76s |
| Phase 3D.1 | 43 passed in 6.71s |
| Tracking, ledger, collection owner rules and app | 240 passed in 10.81s |
| Collection reliability and 3C rehearsals | 247 passed in 16.12s |
| Concurrency and recovery | 14 passed on each of three rounds in 2.61s, 2.80s and 2.73s |
| Full available suite | 666 passed in 42.87s, no skips reported |
| Strict Phase 3B and working, staged and base diffs | Passed |

The initial focused cases caught a static reader dependency path through the calendar module and a WAL test whose connection had not pinned a read transaction. Both now have permanent checks. A later partial-calendar test initially expected a historical intraday value after it was overwritten. The corrected assertion checks absence at that earlier cutoff and the actual retained 0× after recovery. An initial full run passed 665 tests but the base diff found trailing blank lines introduced by file creation. The tested commit corrects those lines and contains the additional mocked timeout combination.

## Rehearsal measurements

Measured by running hosting-rehearsal with each profile in a fresh process and temporary output directory. All four span 4 days, 3 hours and 55 minutes of synthetic time. Each runs three outcome imports, two successful publications, one unchanged replay, a budget stop, a backup and restore, and a correction on the copy. The profile command uses zero physical source requests and zero scheduler wakes. Monthly resource workloads are estimates in the [worksheet](04-budget.md). The separate April collection rehearsal runs real CLI entry points against 26 intercepted requests, keeps all four decision rows frozen and adds zero predictions.

| Profile | Issues / static reads | Local wall / reads, seconds | Peak process RSS MiB | JSON / gzip bytes | Backup / sampled WAL bytes | Backup / restore seconds |
| --- | --- | --- | ---: | --- | --- | --- |
| Normal | 3 / 10 | 0.0709 / 0.0036 | 194.72 | 8,845 / 1,202 | 380,928 / 65,952 | 0.0114 / 0.0099 |
| Busy | 8 / 25 | 0.1059 / 0.0167 | 194.97 | 21,420 / 1,319 | 413,696 / 65,952 | 0.0114 / 0.0097 |
| Stress | 15 / 25 | 0.1518 / 0.0285 | 196.03 | 39,032 / 1,480 | 462,848 / 86,552 | 0.0134 / 0.0107 |
| Viral | 15 / 25 | 0.1493 / 0.0279 | 197.16 | 39,032 / 1,480 | 462,848 / 86,552 | 0.0133 / 0.0112 |

Cold imports on macOS in Python 3.12.15 took approximately 1.19 s and 191–192 MiB for observation and lifecycle before import isolation. After the lazy export change those commands imported in 0.36 s using approximately 114 MiB and 110 MiB respectively, with scikit-learn absent. The compatibility CLI still eagerly imports broader tools and measured approximately 197 MiB on import. The rehearsal imports tracking for synthetic operator transactions, which explains its higher process peak. The installed full Conda environment occupied 663 MiB. The package distribution measurement and environment disk total are different accounting scopes. No absolute hosted memory or CPU claim follows from this benchmark.

April settlement yielded ₹22, then ₹23. The verified restore reproduced ₹23. Applying the subsequent synthetic opening at ₹123 to a separate copy yielded ₹25, leaving the original at ₹23. The local disaster simulation deliberately removed authority from a source ahead of its last verification by ten minutes. It identified the possible loss of the correction and recovered the ₹22 point, keeping the displaced source separately. All recovery times exclude lost-host detection, network transfer and remote provisioning. A healthy daily backup has a 24-hour target and the status command reports overdue or failed protection. Loss can exceed 24 hours if backups fail.

## Failure matrix

All named tests are in test_4_hosting.py or test_4_lifecycle.py unless indicated.

| Cases | Evidence |
| --- | --- |
| F01, F19 | test_ist_midnight_and_stale_source and test_stale_quota_and_viral_traffic_during_provider_outage keep a dated readable publication while affected work is unavailable. |
| F02–F03 | test_partial_calendar_and_detail_failure_publishes_unchanged_membership runs encoding and timeout cases with an unaffected issuer. |
| F04–F06 | test_crash_then_restart_publication stops child process before validation, before switch and after switch, then replays. |
| F07–F08 | test_concurrent_publish_read_and_clock_skew verifies the older contender loses and the reader sees one complete revision. |
| F09–F11 | test_corrupt_candidate_current_and_expired_rollback verifies last-good, unavailable on corruption and expiry restriction. |
| F12–F13 | test_unknown_schema_optional_and_nested_field verifies incompatible version and documented optional field. |
| F14–F15 | test_private_fields_and_revoked_outcome_rights exercises policy withdrawal, fallback rejection and hidden private text. |
| F16 | test_http_read_only_and_private_inaccessible tests HTTP adapter paths, denied methods, representation ETag and process isolation. |
| F17–F18 | test_budget_shared_stale_reset_and_interruption and test_concurrent_quota_reservations guard dispatch and shared resources. |
| F20–F21 | test_budget_and_backup_failure_isolate_business_commit and test_backup_warning_preserved_after_important_failure check withheld generation, verified old backup and corruption refusal. |
| F22–F24 | test_migration_interrupt_late_writer_and_resume, test_wal_backup_companion_restore_and_copy_only and test_restore_process_dies_after_install_and_handoff_resumes exercise interrupted handoff, exact replay and writer fencing. |
| F25 | test_restore_expired_job_cannot_authorize_retired_writer and existing 3C worker restart cases exercise only current eligible work. |
| F26–F28 | test_identical_and_same_value_later, test_newer_noop_advances_publication_cutoff_guard, test_publication_retention_only_one_previous and the Phase 4 partial scenario checks in test_4_lifecycle prevent needless revision and retrospective intraday revival. |
| F29–F30 | test_exchange_and_actual_date_amendments gives explicit pending NSE and new date without prior opening. |
| F31–F32 | test_ist_midnight_and_stale_source, test_year_boundary_and_daily_calendar_grace and the existing 3C year-scopes rehearsal verify boundary behavior. |
| F33–F34 | test_verified_recovery_after_simulated_host_loss and test_stale_quota_and_viral_traffic_during_provider_outage. |
| F35–F36 | test_missing_store_empty_and_unsafe_paths distinguishes empty, missing and unsafe directories. |

The ten combinations use the Phase 4 partial and timeout test, corrected price under concurrent publication and reader, budget plus important backup interruption, publisher child restart and exact replay, expired lease plus interrupted writer handoff, withdrawn rights during rollback, stale quota plus viral estimate and provider failure, corrected alias and delayed ingestion, clock skew plus competing publication and copy-only corrected settlement. The local quota crossing is deterministic. Actual provider timing and spending remain external gates.

## Independent review suggestions

1. Race two quota reservations with one safe allowance and repay only a definitely undispatched reservation. Then reset the meter with a current new-period report.
2. Add a private string to a nested figure and a credential-shaped string to source metadata. Inspect raw bytes, CLI output and the GET/HEAD adapter.
3. Pause a publisher just before replacement, then terminate it after replacement. Confirm complete reads, same-evidence replay and no older writer overtaking.
4. Revoke a price category after publishing two revisions and attempt rollback. Check current.json and nonpublic previous revision reachability.
5. Change BSE-only to dual after an explicit BSE opening. Confirm pending until NSE supplies evidence. Inspect the older cutoff and a verified copy.
6. Stop migration after filesystem installation and before writer authority advances. Restart with the same generation, then attempt the retired owner.
7. Compare the busy traffic model in zero-cache and favorable-cache modes against actual future service allowances before revisiting qualification.

## Remaining limits

The Phase 4 commands are an offline reference for authorized fictional roots. Future production requires actual persistent host resources, access and redistribution rights, provider-side spend enforcement, private administration, off-host backup, recovery and a service adapter accepted by Joy. Existing standalone operator processes require a quiescent cutover. No cross-engine migration, production scheduler or remote publishing is configured. The publication schema includes opt-in fields for the next website phase. No real lifecycle, live SLA, public UI or accuracy claim has been established. Phase 3D.2, Phase 5 and hosted activation remain separately gated.
