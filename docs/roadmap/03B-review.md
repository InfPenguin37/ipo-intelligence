# Phase 3B corrective review · open

**Historical record.** Follow the [active structural closure plan](03B-closure.md) for execution.

**Disposition at handoff — changes requested.** [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3) was reviewed at `6d2f6cd` against `4bf30b2`. Local branch `review/phase-2-handoff` tracks `origin/phase-3a-3b-observations`. Recheck both revisions before coding. No corrective implementation or acceptance has been recorded.

## Evidence before corrections

The Conda baseline command `python -m pytest -q --tb=short` passed 87 tests in 5.54 seconds at handoff. This result predates the fixes. The prior review used isolated in-memory synthetic probes. The late schedule case edited an exported decision to test validation of external evidence.

| Finding | Before correction | Fix commit | Regression test and result |
| --- | --- | --- | --- |
| 3B.1 | ₹100 frozen band, ₹103 forecast after revision, ₹100 research | Pending | Pending |
| 3B.2 | Importing a decision with schedule ingestion after cutoff produced one candidate | Pending | Pending |
| 3B.3 | Inactive issue rejected confirmation and vanished from eligibility | Pending | Pending |
| 3B.4 | 11:30 success followed by 12:00 marked overdue | Pending | Pending |
| 3B.5 | Current planner cannot account for an entirely missed historical window | Pending | Pending |
| 3B.6 | Review gaps in anomaly handling and source reporting | Pending | Pending |

See [prior live probe and synthetic results](03-continuity.md#source-status-and-remaining-work). These do not demonstrate a verified live lifecycle.

## Fill in after implementation

| Gate | Evidence to record | Status |
| --- | --- | --- |
| Revision | Dates, environment, base and tested head, logical commits | Pending |
| Integrity | Frozen feature parity, schedule chronology, legacy exclusions | Pending |
| Collection | Calendar, session boundaries, expiry, financial policy, retries and anomalies | Pending |
| Coverage | Eligible, received, missing, withheld, unresolved and verified counts | Pending |
| Compatibility | Fixture schemas, counts, hashes, foreign keys, integrity and restore results | Pending |
| Tests | Focused and full commands, counts, failures, skipped checks, CLI and diff checks | Pending |
| Rehearsal | Simulated timeline, observed gains and correction history, zero duplicate side effects | Pending |
| Operations | Real data untouched, costs, storage, remaining interventions and source permissions | Pending |
| Independent review | Reviewer, revision, findings and recommendation | Pending |
| Owner | Decision, date, merge authorization and next separately authorized milestone | Pending |

Record unresolved live lifecycle, source rights, automated exchange and market feeds separately. ML stays deferred. Stop before merging or starting 3C.

## Local correction results · 2026-12-24

The implementation was tested through `212be52`. PR #3 remains at the original remote revision. Independent review and owner acceptance are pending.

| Finding | Fix | Regression evidence |
| --- | --- | --- |
| 3B.1 input mismatch | `7657c2b` | Frozen ₹100 survives later ₹103. Stub forecast provenance and digest match. Late model with unproven availability is skipped. |
| 3B.2 late schedule | `c9d1ca0` | Schedule ingested one microsecond after cutoff is rejected. Operational exports carry v2 frozen inputs. Legacy unverified research is separate. |
| 3B.3 inactive issue | `b517501` | Valid empty calendar clears visibility. Final confirmation and NSE settlement still work. |
| 3B.4 false overdue | `25e5208`, `212be52` | Normal next slot is due. Explicit sessions distinguish missed windows and holiday gaps. Financials stop routine refresh after complete evidence. |
| 3B.5 coverage gaps | `6c9c762` | Offline restart reports six of ten windows, four missed and zero forecasts from an eligible final checkpoint. Reconciliation is repeatable. |
| 3B.6 anomalies | `2e7fa74` | Cross-day decrease and disappearing category have distinct reasons. Real zero remains available. Conflicts are preserved for review. |
| 3B.7 validation | `212be52` | Four checkpoints, ₹22 opening gain (about 22.45%), correction, repeated run and zero real forecasts in the April simulation. |

**Commands and results**

- Focused calendar, parser, tracking, feature availability, outcome and rehearsal suites passed **60 tests**. Full Conda suite passed **101 tests**.
- Six synthetic database variants opened twice and restored, with preserved payload hashes, SQLite integrity and foreign key checks. SQL from `8d30ecb`, `4bf30b2` and `6d2f6cd` was also instantiated on temporary fixtures and upgraded twice.
- Isolated dry run, dated quality report, export with overwrite refusal and prediction evaluation ran successfully. A test checks read-only database byte equality. Operator database and artifacts were outside the test data root.

**Follow-up for independent review**

- Treat inferred session openings, unknown discovery universe, missing historic schedule vintages and unresolved identity matches as evidence gaps. Identity review records preserve candidates. A general-purpose alias resolution workflow and independently verified provider-wide discovery denominator remain open.
- The current quality output combines per-field observed/missing counts with job-level expected, stale and missed counts. Verify whether a more granular per-field expected/stale breakdown is needed before accepting 3B.
- Coverage derives opportunities from available local schedule and calendar history. Review overlapping amendments, missing calendar vintages, conflicting schedules and conversions between old and new timestamp precision. The tests cover the ordinary restart and migration paths. They do not exercise every simultaneous writer or outage boundary.
- Full live lifecycle, access and redistribution rights, automatic exchange verification and market indicators remain outstanding. No new live source validation or real training was run. Forecast-specific work stays deferred.

**Disposition.** Submit the local changes for independent review before considering a merge. Phase 3C remains pending.

## Independent review · 25 December 2026

Reviewed PR #3 at `d9dece9`. All 101 tests passed. Separate in-memory probes exposed divergent replay counts, obsolete forecast attribution, a model timing bypass, an unsupported decision version accepted as legacy, duplicate fallback identities, incorrect daily attribution and divergent correction routes. Recommendation is to hold merge for [pass 2](03B-corrections-2.md). See the [reproduction and acceptance record](03B-review-2.md).
