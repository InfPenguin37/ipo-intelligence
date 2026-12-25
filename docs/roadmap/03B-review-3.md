# Phase 3B corrective pass 3 review

**Historical record.** Follow the [active structural closure plan](03B-closure.md) for execution.

Independent review at `ee2c24e` requested changes. The earlier full suite passed 115 tests in 5.97 seconds. The following were reproduced independently using disposable data.

| ID | Baseline behavior | Required behavior |
| --- | --- | --- |
| R01 | A partial refresh erased the listing date in historical coverage. Eligible final checkpoints fell from one to zero. | Preserve the accepted date and checkpoint. |
| R02 | Fallback → provider → fallback suppressed both identities. | Keep the established IPO operational. |
| R03 | Two provider IDs sharing a detail URL were merged. | Expose the conflict for explicit review. |
| R04 | A forecast without frozen decision evidence entered official accuracy. | Preserve it and exclude it from official metrics. |

Implementation evidence is tracked in [continuity](03-continuity.md). Independent recommendation and Joy's acceptance remain pending.

## Local evidence

| Section | Commit and evidence |
| --- | --- |
| 3B.19 | `e7e2e66`. Baseline 115 passed in 6.09 seconds. |
| 3B.20 | `02c68ad`. The final opportunity remains eligible after a partial withdrawal row with a blank listing date. |
| 3B.21 | `dd083e1`. Ten alternating refreshes retain one established tracked issue. Contradictory authoritative IDs enter the review queue. |
| 3B.22 | `68f74a4`. The legacy forecast is preserved and excluded from metrics. Recording and readers enforce artifact timing and frozen-decision evidence. |
| 3B.23 | `b93df21`. Clean and incremental shortening replays agree on slots, final checkpoint and transition history. |
| 3B.24 | `2d706b1`. Reports filter anomaly inputs by evidence cutoff, use provider provenance, and separate pending identity reviews. |
| 3B.25 | `6b420d0`. Batch failures report row statuses and preserve deduplicated conflict evidence. Accepted changes roll back atomically. |
| 3B.26 | `c64c558`. Added legacy identity conflict, replay variants, additive upgrade and read-only evaluation tests. |

The focused Conda suite covers calendar, parsers, tracking, feature availability, outcomes and the April rehearsal. The full suite covers observation-only operation and synthetic forecast fixtures. See continuity for exact commands. The April fixture uses the NSE opening of ₹120 and a ₹98 issue price, giving ₹22 per share or about 22.45%. All current evidence is simulated or local.

## Open acceptance items

- Calendar authority is inferred for some old rows from matching full refresh logs or stored calendar evidence. Earlier vintages with missing provenance remain unresolved. Full refresh visibility and accepted historical lifecycle still need parity checks across the planner and UI.
- Old automatic mappings between conflicting provider IDs enter review. Where the old code merged records under a single stored issue key, this pass does not reconstruct or reassign those records. Reciprocal legacy reviews and ambiguous prior alias outcomes still need explicit validation.
- Verified forecast metrics require contemporaneous provenance. Historical artifact issuance denominators remain undefined where eligible opportunities cannot be proven. The review should check all amended horizon and alias combinations and active export parity.
- The supersession history includes effective and recorded times, prior and replacement revisions, and reason. Disputed completed-window classification and explicit source-record references remain open.
- Subscription field fixtures exercise expected and missing categories. Financial freshness, the broader field-quality matrix and resolved confirmation diagnostics remain incomplete.
- Import failure reporting has a multi-error CSV regression and existing bidirectional CSV/JSON conflict regressions. Full mixed-bundle and failure-injection coverage remains open.
- The expanded replay fixture covers the shortened schedule across incremental, hourly, duplicate and restore scenarios. The complete replay matrix for every lifecycle event and an independent restore followed by an additional amendment remain open. Upgrade tests exercise synthetic versions of earlier schemas.
- The full live lifecycle, source rights, and approved automatic exchange verification remain gated. ML remains deferred.

**Independent decision pending.** The four reproductions have passing regressions. Review the outstanding acceptance items before any merge or Phase 3C.

## Verification commands

From the repository root with the existing `ipo-intel` interpreter and `PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`:

```bash
python -m pytest -q tests/test_calendar.py tests/test_parsers.py tests/test_tracking.py tests/test_feature_availability.py tests/test_outcomes.py tests/test_observation_rehearsal.py --tb=short
python -m pytest -q --tb=short
git diff --check ee2c24e..HEAD
git diff --check d9dece9..HEAD
```

The full suite at `c64c558` passed 124 tests in 6.15 seconds. The focused run passed 83 tests. Whitespace checks passed. The review handoff is local.
