# Phase 3D.1 independent review packet

Branch `phase-3d-offline` starts from PR #4 merge `db5b5ca`. Planning was committed separately at `ca46e84`. Tested code and test revision `7788735`. The source, tests and scripts are unchanged by this evidence packet.

| Commit | Scope |
|---|---|
| `ca46e84` | Preserve planning and approval boundaries |
| `a8e59e8` | Five permanent failing cases on the untouched production revision |
| `a30f6ed` | Shared settlement evidence and pending transitions |
| `12132c3` | One cutoff for actual activity and source quality |
| `ebac79b` | Read-only single-IPO CLI |
| `337b194` | Multi-day CLI and managed HTTP rehearsal |
| `fed157e` | Amendments, isolation, restore and failure cases |
| `1356d74` | Operator guide, executable examples and legacy venue compatibility |
| `73c66bb` | Process termination, read-only legacy files and year-boundary inspection |
| `884acba` | Calendar amendment scenario, milestone roles and measurements |
| `3c350e2` | Corrected pending outcomes across evaluation cache and operational history |
| `7788735` | Split price order, equivalent-offset replay and measured recovery |

## Evidence by subsystem

### Settlement

S1 and S2 showed the import pending while coverage and planning served the old BSE outcome. The importer and `operations.settlement_at` now use dated outcome facts and current benchmark evidence. Prices are specific to the actual listing event. A partial correction can reopen the current result and leave the prior verified revision accessible at its historical cutoff. The chosen S3 default excludes an explicitly pre-listing opening in IST while retaining its receipt and the usable issue price. There is no exact exchange-opening-hour filter.

- `test_partial_amendment_invalidates_old_settlement` proves both transitions and later recovery. `test_return_to_prior_actual_date_requires_new_opening` checks event reversion and a true flat return. `test_later_calendar_venue_amendment_disqualifies_old_bse` extends the venue case to the calendar writer. `test_failed_amendment_write_keeps_prior_verified_and_original_bytes` asserts rollback.
- `test_partial_actual_date_correction_invalidates_cached_settlement` compares planning, coverage date filters, operational history, cached and uncached evaluation, and earlier cutoff. The independent price controls include `test_canonical_settlement_validates_open_and_recomputes_gain`, `test_zero_outcome_price_leaves_percentage_undefined`, `test_outcome_fields_arrive_separately_and_late_csv_cannot_rewind`, and `test_same_name_same_day_labels_remain_independent`.
- The first full run found a legacy history case with an undated issuer. A previously validated legacy outcome still resolves its old benchmark when no effective dated venue is available. The fix preserved `test_history_view_uses_latest_operational_revision_and_quarantines_dispute`. No database schema or research eligibility changes.

### Cutoff and retention

T1 and T2 both returned one activity before ingestion. `test_activity_requires_ingestion_and_preserves_receipt_time` now proves no event one microsecond before ingestion and one event with the original observation time at ingestion. Calendar receipts take their ingestion time from their own ID and replace the mirrored older representation. `test_bounded_date_does_not_admit_next_day_ingestion_or_mapping` combines period cutoff and a later mapping. Opportunity date filters remain separate. P12, P19 and P23 remain covered by the 3C tests.

### Read-only contract

`observation-lifecycle --issue ID [--as-of ISO]` emits versioned JSON. It uses one in-memory snapshot, bounded by observation and ingestion evidence. `test_report_real_child_and_read_only` compares output with a new interpreter, hashes the database, compares file inventory, exercises private URL omission and traps unexpected side effects. Error, old read-only store, alias and hidden offer cases are in `test_3d_report.py`. `test_snapshot_remains_consistent_during_wal_correction` inserts a concurrent correction after snapshot acquisition and proves a subsequent report sees the change. Milestone roles identify when a previously recorded daily close remains relevant after a later session is added.

### Lifecycle and recovery

- `test_multiday_lifecycle_restart_and_copy_only_correction` exercises actual CLI calls, managed HTTP, day-one CSV and day-two JSON confirmation, a holiday, missed evidence, an evidenced opening, final confirmation, fresh and exact-repeat observations, frozen decisions and settlement. The frozen ₹100 band stays unchanged after a ₹103 revision. ₹98 allotment and ₹120 NSE yield ₹22. ₹122 BSE does not contribute. A ₹121 correction yields ₹23. A ₹123 amendment on an independent backup yields ₹25 and leaves the original intact. Four unique frozen decisions and zero new forecasts.
- `test_lifecycle_short_and_long_schedules` checks one, two and four sessions with missing terms and no invented checkpoints. `test_amended_calendar_preserves_issuer_and_defers_settlement` checks suspension, resumption, withdrawal, rename and a future corrected listing date with past as-of parity.
- `test_partial_calendar_and_malformed_detail_allow_independent_work` returns exit 2, keeps the unseen IPO active, validates its zero multiple and proves the failed issuer recovers next slot. The 3C P22 matrix covers 503 and missing HTML across reopen. The denial matrix, shared host limits, disabled scheduling, CLI and AppTest overlap, retry and orphan-token checks run on this branch.
- `test_outcome_child_crash_and_restart` terminates independent writers immediately before and after commit. Only the committed case exposes a verified outcome. The same CSV after restart creates one revision total in either case. Calendar and subscription leases are exercised by the existing worker-exit and bidding-day scenarios.
- `test_operator_guide_examples_match_cli` loads the exact Markdown examples. The fresh-shell quick start ran the rehearsal in a disposable root and then executed all five read-only commands against that fictional store. Export creates only its explicit new destination.

## Measured offline rehearsals

| Rehearsal | Simulated duration | Invocations and HTTP | Wall duration and storage |
|---|---|---|---|
| Multi-day | 4 days 4h55m | 39 CLI calls. 37 exit 0 and two rejected early confirmations exit 1. 16 observation jobs. 26 mocked requests, including 10 robots. | 0.482s in the measured integration run. SQLite 93→101 pages at 4,096 bytes, main 380,928→397,312 bytes, WAL 0→156,592 bytes. Backup 413,696 bytes, restore/check/copy correction 0.004s. |
| Ordinary bidding day | 10h10m | 115 completed invocations, exits 112/1/2 for 0/1/2. 53 HTTP calls including two from a crashed worker. | 2.983s, recovery after five simulated minutes. 93→99 pages, main 380,928 bytes, WAL 8,272→1,610,952 bytes. 405,504-byte backup reopened and checked in 0.0028s. |
| Year boundary | 10h10m fixture with adjacent year scopes | 10 scheduled calls and two report reads. 17 HTTP calls. | 0.276s, 93 pages unchanged, 380,928-byte main, zero WAL. 380,928-byte backup reopened and checked in 0.0020s. |
| Combined clock, decoding and history | 29 minutes | Three CLI calls plus contender, exits 2/0/0, 12 HTTP calls and zero from contender. | 1.510s. 93 pages, main 380,928 bytes, WAL 0→547,992 bytes. 380,928-byte backup reopened and checked in 0.0025s. |

Multi-day row deltas were two stable issuers, 2→16 detail receipts, 0→4 live values, 0→4 checkpoint revisions and 0→2 outcomes. Its 26 calls comprised 4 schedule-host robots, 4 schedule-host data, 6 issuer-host robots and 12 issuer-host data. Multi-day invocation counts include read-only commands. Additional boundary inspections added two CLI reads each to the ordinary, year-boundary and combined runs. They dispatched zero requests. Ordinary, year-boundary and combined cases recorded 31, 9 and 10 logical job events respectively, excluding the aborted worker and separately stated contender. Their detail receipts went 0→26, 2→8 and 0→15. The ordinary day used 5-minute calendar and detail retries and respected the shared HTTP 429 until 11:01 IST. The year-boundary scope retried after 10 minutes and the current detail job recovered after five. The combined terminal job resumed at the next 30-minute slot. Measurements are synthetic. WAL size depends on connection lifetime and checkpoints. It is not daily permanent growth or a hosting capacity estimate.

## Reproduce

Use the existing ipo-intel Conda interpreter, temporary IPO_HOME with the tracked seed copied, a private temporary ledger path, and `PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. See D8 in [the offline plan](03D-offline.md) for the full command list.

```sh
python -m pytest -q --tb=short tests/test_3d_settlement.py tests/test_3d_activity.py
python -m pytest -q --tb=short tests/test_3d_report.py tests/test_3d_lifecycle.py
python -m pytest -q -s --tb=short tests/test_3d_lifecycle.py tests/test_3c_bidding_day.py \
  tests/test_3c_corrections.py::test_year_boundary_cli_recovery_timeline \
  tests/test_3c_reliability_closure.py::test_combined_clock_skew_decoding_isolation_and_historical_quality
python -m pytest -q --tb=short
python scripts/check_3b_acceptance.py --require-closure
git diff --check db5b5ca...HEAD
```

Reviewer challenges:

1. Amend a recent BSE-only settlement to a dual listing with no NSE price, then import the NSE open. Compare the old, pending and settled views, valuation, date filters and original rows.
2. Move a receipt's ingestion by a microsecond across IST midnight. Query both date bases before and after the boundary and after a later identity mapping.
3. Commit an opening-price correction after the snapshot is acquired. Compare the revision and all fields of each output.
4. Overwrite an older live value that had already superseded a legacy value. Neither displaced value should be recovered from receipt metadata.
5. Crash the writer before commit and immediately after commit. Retry the identical CSV after reopen. Compare persisted receipts, output and revisions.

## Boundaries and open evidence

All activity here used mocked transport, isolated stores and the existing environment at ₹0. No live lifecycle has been demonstrated. Earlier overwritten intraday values may be unavailable. Older data can lack ingestion or publication times. The source label in the new report is intentionally limited, and local stored evidence is required to trace an opaque revision. No activation, deployment or 3D.2 work is part of the submission. The register records evidence gaps independently from reviewer and owner decisions.

## Verification results

The Conda baseline at `ca46e84` passed 568 tests in 44.57s. The five D1 probes failed in the expected assertions in 1.29s. During D8 the promptly corrected legacy-venue regression was the only failing test in an earlier full run. A later rehearsal-only import issue in the crashed subprocess was corrected by keeping pytest measurement imports inside the test. The final full suite at `7788735` passed **599 tests in 47.19s** with no reported skips. The strict Phase 3B guard and working, staged and committed diff checks passed. The measured four-scenario command passed 12 tests in 9.91s. Focused 3C and historical coverage passed 272 tests and parser, owner, tracking, outcomes and AppTest coverage passed 270 on the earlier focused revision. The three process and contention selections on `884acba` each passed 69 tests in 13.88s, 13.63s and 13.97s. The final changes after that selection added test assertions and measurements only. The final full run includes those contention nodes and the unchanged 96 replay cases.

All 36 offline rows have implementation evidence. This is the implementation submission for Astra. The independent review, Joy’s offline acceptance and authorization for a real-world trial remain separate.

## Review corrections at 8244dc8

The independent review of ce95ca2 requested changes. Joy authorized Astra to correct, review and merge the work. The same agent implemented and rechecked the corrections. No second independent approval is claimed. Results here supersede the earlier submission where they differ.

- P24 · The importer calculated −₹10 after an explicit BSE receipt and a subsequent dual calendar notice, but readers rejected its stale BSE evidence. dff59ff persists the selected venue separately from price timing. 8244dc8 also displays the effective venue on manual amendment. Both directions now pass through +₹20, pending and −₹10 with the earlier cutoff intact and two revisions after replay.
- P25 · Settlement used to add a calendar event to an earlier activity report. b8533ce excludes internal baseline copies at the shared activity reader, retaining the dated issue.
- P26 · Free text and arbitrary hosts exposed private markers. b8533ce restricts quality, activity and lifecycle sources to known hostnames or opaque stable references and masks schedule revisions in coverage. Private storage and explicit research exports remain private. Consumers must no longer match arbitrary source text in these reports.
- P27 · bb1ced9 shares opportunity IDs and reason precedence. A legacy unsupported date now yields the same unverified reason in both reports. Absent terms at an eligible cutoff produce a missing_terms limitation. Coverage alone retains its forecast-specific reporting.
- P28 · 53b87ac validates field receipt containers and required nested fields and catches unrepresentable UTC or IST cutoffs. The CLI returns exit 1 with unreadable_evidence or invalid_as_of. No source mutation, migration or automatic repair.
- D24 · 75b6132 imports ₹103 and 7× retail together, confirms both revisions and exact replay, and compares all four frozen rows before and after. The initial 0× final milestone is retained. The new inspection and replay add two CLI calls without adding HTTP.

At 6887d9 the dedicated review file reproduced ten failures with two passing controls. The final file has 13 passing tests including the additional header check. During development a revision digest received the wrong input type and a test expected private source text. Both were corrected before final verification.

### Measured rerun at 8244dc8

Run the commands above with the existing Conda interpreter, fresh temporary IPO_HOME and copied seed, temporary ledger and no inherited scraper or automation overrides. Also run `python -m pytest -q tests/test_3d_review.py --tb=short` and the three-round D8 selection in [the offline plan](03D-offline.md). The full run passed 612 in 49.52s with no skips. The integration command passed 12 in 10.39s. Contention passed 69 per round in 13.28s, 14.10s and 12.96s. Strict 3B guard and diff checks passed. No live or ML jobs ran.

| Fixture | Simulated / wall seconds | Exit counts 0 / 1 / 2 | Jobs | Schedule host robots / data | www host robots / data | Backup bytes / restore seconds |
|---|---|---|---:|---|---|---|
| Multi-day | 4d 4h55m / 0.536 | 39 / 2 / 0 | 16 | 4 / 4 | 6 / 12 | 413696 / 0.0040 |
| Ordinary | 10h10m / 3.168 | 112 / 1 / 2 | 31 | 2 / 2 | 19 / 30 | 405504 / 0.0024 |
| Year scopes | 10h10m / 0.283 | 8 / 0 / 2 | 9 | 2 / 4 | 4 / 7 | 380928 / 0.0019 |
| Combined | 29m / 1.514 | 2 / 0 / 1 | 10 | 0 / 0 | 2 / 10 | 380928 / 0.0022 |

Hosts are webnodejs.chittorgarh.com and www.chittorgarh.com, entirely mocked with no simulated network delay. Ordinary includes one www fallback and the crashed worker's one robots and one detail request. The worker exited 23. Combined had a separate successful contender with zero requests. Multi-day includes all CLI reads. Each other row excludes two additional successful lifecycle reads. The ordinary calendar and detail retries ran at 07:05 and 10:05 IST, with host limits through 11:01. Year scopes retried at 07:10 and 10:05. Combined recovered in the next slot. No multi-day retry was needed.

| Fixture | Issues | Refresh log | Detail receipts | Live fields | Decisions / outcomes added | Pages | Main bytes | WAL bytes |
|---|---|---|---|---|---|---|---|---|
| Multi-day | 2→2 | 3→21 | 2→17 | 0→4 | 4 / 2 | 93→101 | 380928→397312 | 0→173072 |
| Ordinary | 0→3 | 1→31 | 0→26 | 0→2 | 0 / 0 | 93→99 | 380928 | 8272→1610952 |
| Year scopes | 2→2 | 1→10 | 2→8 | 0→2 | 0 / 0 | 93 | 380928 | 0 |
| Combined | 1→5 | 1→11 | 0→15 | 0→6 | 0 / 0 | 93 | 380928 | 0→547992 |

All pages are 4096 bytes. Multi-day starts measuring storage just after discovery. Other fixtures include their indicated setup state. Refresh logs include manual work and exclude rolled-back writes. Deferred jobs can issue no request. These are local observations with concurrent test processes and connection-dependent WAL sizes. No cost, capacity or availability estimate follows from them.
