# Phase 3B corrective pass 2 · review and acceptance

**Historical record.** Follow the [active structural closure plan](03B-closure.md) for execution.

**25 December 2026.** Independent review of [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3) at `d9dece9` against `4bf30b2` requested changes. The original suite passed 101 tests in 5.78 seconds and the planning handoff rerun passed 101 in 6.02 seconds. These are pre-fix results. Additional probes used isolated SQLite and synthetic evidence. See the [implementation guide](03B-corrections-2.md) and [continuity](03-continuity.md).

| Section | Reproduction at reviewed revision | Required result | Fix commit and regression |
| --- | --- | --- | --- |
| 3B.10 | Reconcile before shortening an extension and get 11 slots and two finals. Replay at the end and get four and one. | Four slots, one final for both | Pending |
| 3B.11 | Extension after freezing yields review required in validator, done in planner and 100% coverage. | Revised event pending, old forecast excluded | Pending |
| 3B.12 | Stub available two days later records an immediate forecast. | Reject every unavailable artifact | Pending |
| 3B.12 | Corrupt digest rejected in v2, accepted after declaring version 3. | Reject unsupported versions and damaged modern evidence | Pending |
| 3B.13 | Fallback followed by provider 567 produces two outcome opportunities, empty review queue. | Resolve or queue, one official opportunity | Pending |
| 3B.14 | Dec 24 decision for Dec 30 listing appears Dec 29. | Dec 24 event, no duplicate on Dec 29 | Pending |
| 3B.15 | CSV rejects 1× to 9× conflict, JSON accepts and selects 9×. | Require explicit reviewed correction on both paths | Pending |
| 3B.16 | Missing whole windows can be absent from individual field counts. | Reconcile all fields and distinguish stale, invalid and pending | Pending |

## Implementation evidence to complete

- [ ] A01–A04. Record incremental, clean, duplicate, restart, restore and failure-retry counts for shortened, extended and overlapping sessions. Include normalized comparison results.
- [ ] A05–A07. Verify preservation of superseded decisions, rejection of stale forecasts and agreement across planner, reader and coverage.
- [ ] A08–A11. Check future and missing availability, unsupported versions and damaged modern records.
- [ ] A12–A13. Record bidirectional fallback resolution and auditable identity history.
- [ ] A14–A16. Record opportunity and activity dates and historical evidence boundaries.
- [ ] A17–A18. Compare both correction routes and immutable correction history.
- [ ] A19–A20. Reconcile field-level missing counts and null denominators.
- [ ] A21–A23. Record schema fixtures, preserved payload hashes, foreign keys, integrity, restored backups and read-only checks.
- [ ] A24–A27. Record branch, tested HEAD, dates, environment, commands, counts, failures, skipped checks, source restrictions and ML deferral. Distinguish actual live evidence from simulations.
- [ ] A28. Independent reviewer records recommendation on the completed pass.
- [ ] A29. Joy records acceptance and any separate merge authorization.

**Outstanding decisions.** Corrective pass 2 implementation, independent recommendation and owner acceptance are pending. Keep the real lifecycle for 3D and ML for a dedicated joint session.

## Local implementation handoff

Code through `5694514` was tested using the existing `ipo-intel` Conda environment. The documentation commit records the independent review boundary. See [continuity](03-continuity.md) for each local commit. The reviewed remote head still points to `d9dece9`.

| Finding | Implementation | Main regression evidence |
| --- | --- | --- |
| Replay disagrees | `469c90e`, `5694514` | `test_shortened_schedule_replays_identically`, `test_expectation_insert_and_supersession_roll_back_together`, revised-slot reading and stale projection tests |
| Revised checkpoint reuses old forecast | `7f6386c` | `test_extended_final_cannot_reuse_original_decision` checks planner, coverage and preserved forecast bytes |
| Future model or unsupported contract accepted | `418a7ff`, `5694514` | `test_immediate_forecast_rejects_future_model_and_unknown_decision` and frozen provenance test |
| Fallback identity duplicates | `8427d1a` | `test_fallback_to_provider_identity_is_reviewed_and_resolved` |
| Final opportunity lands on wrong date | `2c28f65` | `test_final_opportunity_and_activity_use_close_and_actual_dates` |
| CSV and JSON conflict policy differs | `5ffe207` | Parameterized `test_subscription_conflict_policy_agrees_between_csv_and_json` |
| Missing slots omitted per field | `715df43` | `test_quality_counts_field_missing_even_in_absent_windows` |

### Verification

- The focused calendar, parser, tracking, feature-availability, outcome and rehearsal suite passed **74 tests**. The full suite passed **115 tests in 5.84 seconds**. `git diff --check` passed.
- Ten temporary database variants exercised two opens, additive schema checks, preserved payload hashes, integrity, foreign keys and restore. A separate rehearsal ran original SQL from `8d30ecb`, `4bf30b2`, `6d2f6cd` and `d9dece9` and opened each twice with the new store.
- The April synthetic lifecycle retained four evidence checkpoints and verified the ₹22 NSE opening gain. A later outcome correction appended a second revision. Stub prediction scenarios exercised frozen provenance and late artifact rejection. The WAL fixture checked the dry run, date filters, historical activity, identity review and evidence export including overwrite refusal.
- The incremental and clean examples agree on four subscription slots and one final checkpoint. A forced database constraint error rolls back the opportunity update. A reading outside a revised interval does not satisfy the slot and a later eligible zero reading remains valid.

### Open acceptance items

- The semantic report reconstructs opportunities as of the requested time. The persisted supersession table still records reconciliation time and lacks an explicit reason and replacement link. Retrospective disputes over an already completed window lack a dedicated dispute state. The hourly, daily and duplicate-import replay matrix and amendment-after-restore combinations were not exhaustively exercised.
- The identity mechanism preserves record IDs and supports reviewed mappings. Alias chains and ambiguous preexisting decisions or outcomes require independent review. Legacy records without a dated calendar vintage can remain unresolved. Verify historical output around same-time revisions, conflicting raw calendar changes and manual identity resolution before relying on those edge cases.
- Subscription category metrics are implemented. The broader per-field stale and unresolved metrics for financials and superseded confirmations remain partial. Generic source errors cannot identify which individual fields were invalid. Batch failures retain review evidence for the first conflict and roll back the batch. The CLI does not enumerate every rejected row in a failed batch.
- Full live lifecycle, current redistribution rights, automatic exchange verification and approved market indicators remain outstanding. Model training and promotion stay deferred.

**Independent recommendation and owner decision are pending.** Review the local commits before any PR update or merge. Phase 3C stays pending.

**Independent review update.** The review at `ee2c24e` requested changes. The four reproduced findings and current disposition are recorded in the [corrective pass 3 review](03B-review-3.md).
