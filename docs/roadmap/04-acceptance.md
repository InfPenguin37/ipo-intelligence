# Phase 4 acceptance register

Independent review requested corrections at 01dc862. Original evidence from db7189d is retained below. See [H15–H25](04-corrections.md). Owner acceptance pending.

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| A01 | Merged ancestry, isolated branch and preserved work | Historical | Verified clean branch from 98d5675 and exact tree at H0 |
| A02 | Separate planning commit and baseline | Historical | 4b6554d on verified merge, 612 baseline in 47.02s |
| A03 | Storage and caller inventory | Historical | hosting-inventory reports 88 objects plus 04-architecture caller and data map |
| A04 | Runtime, startup and disk measurements | Historical | 04-review observed RSS, startup, WAL and installed disks |
| A05 | Hosting candidates compared | Historical | 04-architecture compares seven candidates |
| A06 | Dated official documentation | Historical | 04-architecture dated primary documentation and known quotas |
| A07 | No card, expiring credit or automatic billing | Historical | 04-architecture hard filter and test_budget_shared_stale_reset_and_interruption for simulated hard stop |
| A08 | Architecture and local fallback | Historical | 04-architecture decision and hosting-rehearsal standalone fallback |
| A09 | Hosted assumptions separated | Historical | 04-review and pending X01–X07 |
| A10 | Migration and exit strategy | Historical | 04-architecture SQLite relocation and cross-engine exit assessment |
| B01 | Normal, busy, stress and viral profiles | REOPENED | test_workload_scenarios and 04-budget four fixtures |
| B02 | Wake-ups distinguished from requests | Historical | test_workload_scenarios reconciles checks, calendar and requests |
| B03 | Retry, robots and fallback costs | Historical | test_workload_scenarios and 04-budget source-call breakdown |
| B04 | Storage, WAL, indexes and recovery space | REOPENED | 04-budget storage horizons and 04-review measured backup/WAL/installed footprint |
| B05 | Traffic, cache and bots | REOPENED | 04-budget cached and uncached bytes and profile bot inputs |
| B06 | 69, 70, 84 and 85 percent boundaries | Historical | test_budget_thresholds |
| B07 | Projected exhaustion and shared allowance | REOPENED | test_budget_shared_stale_reset_and_interruption |
| B08 | Stale or missing meter and outage | REOPENED | test_stale_quota_and_viral_traffic_during_provider_outage |
| B09 | Concurrent reservations and interrupted usage | REOPENED | test_concurrent_quota_reservations and durable interruption test |
| B10 | Safe degradation and reset | REOPENED | test_budget_shared_stale_reset_and_interruption and test_backup_warning_preserved_after_important_failure |
| C01 | Consistent read-only snapshot | Historical | test_snapshot_excludes_wal_commit_made_after_capture |
| C02 | Versioned deterministic contract | REOPENED | test_identical_and_same_value_later and test_fictional_phase5_interface_example |
| C03 | Nested allowlists and rights | REOPENED | test_unknown_schema_optional_and_nested_field and test_private_fields_and_revoked_outcome_rights |
| C04 | No private markers | REOPENED | test_private_fields_and_revoked_outcome_rights |
| C05 | Identity and amendments | REOPENED | test_partial_delayed_renamed_and_alias and test_public_projection_and_open_current_history |
| C06 | Subscription and milestone retention | REOPENED | test_april_cli_lifecycle_publishes_and_restores and test_publication_retention_only_one_previous |
| C07 | Financial scope | Historical | test_partial_financial_statement_scope_preserved |
| C08 | Signed, missing and carried values | REOPENED | test_public_projection_and_open_current_history and test_outcome_numeric_boundaries |
| C09 | NSE and BSE-only benchmark | REOPENED | test_exchange_and_actual_date_amendments and test_outcome_numeric_boundaries |
| C10 | Pending, flat, corrected and undefined gains | REOPENED | test_outcome_numeric_boundaries and test_exchange_and_actual_date_amendments |
| C11 | Aggregate counts and denominators | REOPENED | test_public_projection_and_open_current_history and verified denominator cases |
| C12 | Withheld forecasts and accuracy | Historical | test_public_projection_and_open_current_history and April rehearsal |
| C13 | Crash-safe publication | REOPENED | test_crash_then_restart_publication |
| C14 | Concurrent readers | REOPENED | test_concurrent_publish_read_and_clock_skew |
| C15 | Older candidate fenced | REOPENED | test_concurrent_publish_read_and_clock_skew and test_newer_noop_advances_publication_cutoff_guard |
| C16 | Stale data during outage | REOPENED | test_ist_midnight_and_stale_source and test_stale_quota_and_viral_traffic_during_provider_outage |
| C17 | Rollback rights | REOPENED | test_private_fields_and_revoked_outcome_rights |
| C18 | No permanent intraday history | REOPENED | test_publication_retention_only_one_previous and April overwrite cutoff |
| C19 | Anonymous writes denied | Historical | test_http_read_only_and_private_inaccessible |
| C20 | Reader independent of source and ML | Historical | test_http_read_only_and_private_inaccessible independent import |
| D01 | WAL-aware backup | Historical | test_wal_backup_companion_restore_and_copy_only with pinned WAL reader |
| D02 | Manifest and integrity | REOPENED | test_wal_backup_companion_restore_and_copy_only and test_budget_and_backup_failure_isolate_business_commit |
| D03 | Independent restore | REOPENED | test_wal_backup_companion_restore_and_copy_only and test_budget_and_backup_cli |
| D04 | Legacy and decisions preserved | Historical | Six test_historical_schema_restore fixtures and April decisions verified |
| D05 | Controlled companion backup | REOPENED | test_wal_backup_companion_restore_and_copy_only controlled ledger bytes |
| D06 | Important backup and replay | REOPENED | test_budget_and_backup_failure_isolate_business_commit and test_backup_warning_preserved_after_important_failure |
| D07 | Backup failure isolates collection | REOPENED | test_budget_and_backup_failure_isolate_business_commit and separate backup status |
| D08 | Interrupted transfer | REOPENED | test_restore_process_dies_after_install_and_handoff_resumes and test_migration_interrupt_late_writer_and_resume |
| D09 | Old writer fenced | REOPENED | test_restore_expired_job_cannot_authorize_retired_writer |
| D10 | Rollback modes distinct | REOPENED | test_corrupt_candidate_current_and_expired_rollback and test_verified_recovery_after_simulated_host_loss |
| D11 | Reopen, replay and copy correction | REOPENED | test_wal_backup_companion_restore_and_copy_only plus stable identical generation |
| D12 | Recovery duration and possible loss | REOPENED | 04-review measured restore and ten-minute simulated loss |
| E01 | Lifecycle through publication | REOPENED | test_april_cli_lifecycle_publishes_and_restores, ₹22 then ₹23 and four private frozen records |
| E02 | F01–F36 evidence | REOPENED | 04-review scenario matrix F01–F36 |
| E03 | Ten combined failures | REOPENED | 04-review combination index plus 4 and 3C integration |
| E04 | Three concurrency rounds | REOPENED | 14 cases passed in each of three rounds |
| E05 | CLI examples executed | REOPENED | 04-operations fresh shell and tests test_operator_cli/test_budget_and_backup_cli |
| E06 | Complete Conda suite | Historical | 666 tests at db7189d in 42.87s |
| E07 | Phase 3B guard and earlier regressions | Historical | Strict 3B guard and Phase 3C and 3D regression suites, details in 04-review |
| E08 | Diff and artifact review | Historical | Working, staged and branch diff verified, only intended tracked fixtures and changes |
| E09 | Phase 5 fixtures and contract | Historical | 04-publication and tested fictional example |
| E10 | Review and continuity | Historical | 04-review and 04-continuity, external gates pending |

## External decisions

X01 hosting eligibility, X02 real spending controls, X03 scheduled reliability, X04 independent off-host restore, X05 upstream access and redistribution, X06 accepted real 3D.2 lifecycle and X07 activation and publication approval are all pending.

H16 · P29–P43 REPRODUCED. All 20 cases in test_4_review_corrections failed on unchanged source, 2.69s. Reopened rows remain pending.

H17 · P38/P41 · C02–04 C09–10. Strict nested decoding before ETag and shared venues. 19 focused cases passed in 2.98s. Remaining corrections H18–23.

H18 · P29/P39 · C13–17. Durable intent, byte identity and ordered policy epochs. 19 focused cases passed in 7.74s including os._exit across switches and withdrawal. P43 still reproduced as expected. Policy changes in tests now declare epochs.

H19 · P32 P33 P36 P37 · D02 D03 D05–07 D12. Manifest v2, sealed file and archive identity, monotonic generation and retention. 23 focused tests passed in 4.28s. Retry accounting P40 remains for H21.

H20 · P31 P35 · D08–11. Explicit authority and existing-only writer admission. 22 focused cases passed in 3.67s including independent reopen and four subprocess interruption points.

H21 · P30 P40 · B07–10 D07. UTC windows, atomic multi-resource tickets, monotone settlement, simulated dispatch and retry. 18 focused cases passed in 3.39s including competing subprocesses with one abrupt exit. Cancellation now uses ticket IDs.

H22 · P34 P42 · C02–11. Stored capture order, calendar and price provenance, v1/v2 fixtures. Initial run exposed 20 failures from a stored Calendar venue losing attribution. Matching its original receipt resolved these. 175 passed in 24.38s excluding P43. Unsupported-version probe uses 99.

H23 · P43 · C16 D12 E05. Historical publication, activation, warning and backup cutoffs. Twelve tests passed in 5.07s. CLI checks unavailability before corrected publication and count at activation.

H24 · K01–K20 and F01–F36 · E01–05. dcf48e8 added interaction and populated historical checks. Measured-traffic helper and recovery measurements land here. Sixteen integration/lifecycle cases passed in 3.63s. Loopback required sandbox exception and passed, restricted fallback uses HTTP parser. Next verify exact source SHA.
