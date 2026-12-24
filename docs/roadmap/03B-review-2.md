# Phase 3B corrective pass 2 · review and acceptance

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
