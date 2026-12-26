# Phase 3C reliability closure · Independent review handoff

Astra reviewed `fc8b8e7` and the implementation at `d14f415`. Sol reproduced all four failures before changing production code. The tested closure revision is `6824fa1`. Review the local diff against `fc8b8e7` for this pass and `203afe6` for all of Phase 3C.

| Area | Commit | Evidence |
|---|---|---|
| Plan | `0d82b85` | F0–F7, roadmap and reopened acceptance criteria |
| F0 · Red regressions | `cbca386` | Four original failures reproduced. Existing baseline passed 449 tests in 42.53s |
| F1 · Managed decoding | `b81b389` | Strict codec handling, sanitized terminal outcome, continued independent jobs |
| F2 · Ownership | `12f89e0` | Live checks across clock skew and alias changes, guarded SQLite upsert, takeover at expiry |
| F3 · Calendar fallback | `5101384` | Required failures keep their classification, all-failed results include safe components, optional broken HTML is skipped on automatic retry |
| F4 · Quality | `93aabec` | IST end-date and receipt bounds, ingestion and sequence checks, no fabricated history |
| F5 · Interactions | `b23e970` | Real CLI mixed batch with separate-process contender, preserved prior evidence and current-slot recovery |
| F6 · Compatibility | `6824fa1` | Access challenge check includes robots and direct discovery preserves its original readable error |

## Verification commands

Use the existing `ipo-intel` Conda interpreter. From repository root:

```sh
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
/Users/joy/miniconda3/envs/ipo-intel/bin/python -m pytest -q --tb=short
/Users/joy/miniconda3/envs/ipo-intel/bin/python scripts/check_3b_acceptance.py --require-closure
```

The full suite passed **549 tests in 43.98 seconds**. The affected parser, CLI/AppTest, owner, outcome, tracking and migration suites passed **296 tests in 13.79 seconds**. The strict Phase 3B guard passed. An earlier run exposed a changed direct-discovery error message, which was restored while managed fallback retained the controlled error code.

Use `tests/test_3c_reliability_closure.py` for the new regressions and `tests/test_3c_corrections.py` for the earlier correction suite. The repeated contention command selected `live_claim or p17 or compete or processes_share or expired_worker or same_clock_overlapping or inflight_lifecycle` across those files. It passed 66 tests in each of three rounds, including both CLI/AppTest winning orders. The Phase 3B checker covers the previously accepted phase.

Verify the working, staged and committed diffs using `git diff --check`, `git diff --cached --check` and `git diff --check BASE...HEAD` for bases `fc8b8e7`, `eb8f7e2`, `b623bb7` and `203afe6`.

## Acceptance audit

The [register](03C-acceptance.md) retains all 36 criteria. New evidence complements previous checks.

| Criteria | Evidence checked |
|---|---|
| R01–R04 | Ancestry, isolated baseline, entry points, 07:00 IST and half-hour transitions, financial discovery and material revisions |
| R05–R11 | Protected equivalent claims with skew and force, crash recovery, same-clock completion, takeover fencing, lifecycle and route changes |
| R12–R18 | Bounded retries, host restrictions, response decoding and denial, partial and complete calendars, cached receipts, temporal provenance and missed milestones |
| R19–R23 | Independent scheduling, real CLI exit contracts, source quality, diagnostic safety and rollback |
| R24–R27 | Semantic evaluation caching, consistent snapshots and exchange-specific opening benchmark |
| R28–R34 | Disabled and read-only paths, integrated recovery, supported legacy schemas and immutable forecast evidence |
| R35–R36 | Final test commands, source-control checks and local review handoff |

Reopened rows are R05, R06, R14, R17, R19, R20 and R21. Their named tests record the observed behaviour. Independent sign-off remains pending.

## Offline rehearsal measurements

| Scenario | Simulated time | Invocations and mocked HTTP | Recovery and storage |
|---|---:|---|---|
| Ordinary bidding day | 10h10m | 115 completed invocations. 112 exit 0, two exit 2 and one exit 1. 53 requests including two from the crashed worker | Five-minute lease recovery with earlier data preserved. 93 to 99 pages, main 380,928 bytes and WAL 8,272 to 1,610,952 bytes. 3.683s elapsed |
| Year boundary | See the fixed timeline test | 10 invocations and 17 HTTP requests | 0 extra pages. 0.359s elapsed |
| Combined P16/P17/P19 | 29m | Three CLI calls with exits 2/0/0 plus a subprocess contender. 12 HTTP requests, zero from the contender | Four independent successes. Terminal job recovered next slot. Historical receipt excluded the recovered field. 93 pages and 380,928 main bytes throughout, WAL 0 to 547,992 bytes. 1.466s elapsed |

The new calendar matrix separately covers P18 with real refresh orchestration, already known optional HTML failures across restart, and next-window and manual recovery.

## Compatibility and remaining limits

This pass uses the existing schema and keeps historical rows. The full suite includes additive initialization, all six legacy variants under concurrent open, staged failure recovery and WAL restoration on disposable SQLite files.

Historical subscription reports may omit older values when current live storage has replaced them. The earlier value is unavailable unless retained by existing evidence. This pass does not reconstruct it. Legacy evidence without capture or ingestion metadata keeps its existing limits. The network deadline is cooperative, and a blocking DNS or socket operation can outlast its application budget. Token and deadline checks fence stale writes.

All provider tests used mocks and test databases. Live provider availability remains unverified. This pass incurred ₹0 in operating costs. Automation is inactive, forecasts remain withheld, and Phase 3D and any remote action require a separate decision.
