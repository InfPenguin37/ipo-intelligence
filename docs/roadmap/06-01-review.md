# Stage T review packet

**1 January 2027 · Ready for Astra’s review.** Branch `phase-6-trial-tools`. The planning baseline is `54f21d0` and contains the accepted Phase 5 merge `938d94a`. The tested implementation and regression revision is `fc085ef4d97b4798ef19c0a3381354679546ec68`. The handoff commit only updates the operator card, documentation and register. See [continuity](06-continuity.md) and [T01–T12](06-acceptance.md#t--offline-trial-tools) for evidence and status. Independent review and owner acceptance remain pending.

## Changes and decisions

- `bde5aef` captures the baseline and failing regression. Managed mocked HTTP confirmed global fan-out at the CLI. Two scoped cases failed with argparse exit 2 because the option was missing. The unscoped control passed and recorded receipts for both issuers.
- `fc085ef` adds `observe --issue ID` and the read-only matching `--dry-run`. One explicit canonical numeric Chittorgarh ID, an explicit IPO_HOME matching the active DB configuration and `IPO_ENABLE_SCRAPERS=1` are required for manual collection. Unknown or remapped IDs and missing or unreadable stores return controlled failures. The scoped command opens an existing writable connection only after read-only selection. Scoped JSON includes scope, plan, results and summary. Wider inspection remains available through existing commands.
- Scoped runs skip the calendar and never schedule another issuer. Scope is applied before reservation and checked again at managed dispatch and commit. Chittorgarh requests use the selected detail route, the approved host's robots path and the same numeric ID on the existing subscription route when applicable. Shared parser, cooldown, route and lease checks remain active. A different link or same-host redirect is denied. The narrow path fails safely if a future provider uses a different URL shape.
- Checkpoint freezes use the selected identity. Whole-store expectation reconciliation still derives the set of valid signatures for every issue. An independent SQLite read verified that B’s existing receipts, claim, frozen decision and valid expectations survived A’s run. The new mode has no scheduler path. Unscoped calls keep their established defaults and report shape.
- No migration, schema change, dependency installation, runtime-data write or remote operation. All Stage T HTTP was intercepted in the test fixtures. Child CLI processes install their own HTTP, socket and model guards. The page and provider roles are fictional. The code does not establish any access or redistribution rights.

## Reproduce evidence

Use the isolated Conda commands in [continuity](06-continuity.md#verification-for-coding-assignments). Python 3.12.15 and SQLite 3.54.1. Baseline `54f21d0` passed 857 Python tests in 61.39 s and the strict guard. The two red cases at `bde5aef` stopped after calendar-only mock discovery and before the requested scoped operation. No red or skipped test remains in the tested scope.

| Suite on fc085ef | Command after isolated setup | Observed |
| --- | --- | --- |
| Stage T and 3D | `python -m pytest -q --tb=short tests/test_6_trial_scope.py tests/test_3d_*.py` | 72 passed in 11.98 s |
| Collection, settlement and reliability | `python -m pytest -q --tb=short tests/test_owner_collection.py tests/test_collection_reliability.py tests/test_3c_*.py tests/test_tracking.py` | 457 passed in 24.20 s |
| CLI and app | `python -m pytest -q --tb=short tests/test_pipeline_cli_app.py` | 24 passed in 4.40 s |
| Repeats | `python -m pytest -q --tb=short tests/test_6_trial_scope.py` in three independent runs | 29 passed each in 6.37 s, 6.42 s and 6.21 s |
| Full | `python -m pytest -q --tb=short -p no:cacheprovider` | 886 passed in 70.23 s |
| Strict guard | `python scripts/check_3b_acceptance.py --require-closure` | Zero implementation criteria open |
| Diff | `git diff --check 54f21d0..HEAD` | Clean |

The operator card’s offline command also passed all 29 Stage T cases with both live switches initially disabled. Python checks cover the app regressions. The accepted website and its toolchain were outside the T implementation scope.

### Cases to inspect

- `test_default_observe_runs_calendar_and_both_issuers` and the scoped execution control compare the observed request paths and database receipts. The calendar-only controls include adjacent-year partial January discovery and a names-only fallback that cannot be selected.
- `test_identity_change_between_plan_and_claim` and `test_alias_change_during_request_discards_receipt` drive a change from a separate connection. The former dispatches zero detail requests and the latter drops the obsolete response and closes the claim. The active-owner child returns a scoped skip and leaves the owner's token. A subsequent run acquires after expiry.
- Link, redirect, timeout, access-denial, delayed receipt and same-slot cases exercise managed HTTP and existing cooldowns. The late response produced no subscription receipt or milestone. The next eligible observation does not fill a missed slot.
- `test_multiday_scoped_trial` drives the real CLI handler with a controlled clock and intercepted transport. It produced 4 days and 4 h 55 min of fictional events in about 0.38 s of in-process rehearsal time. There were 14 outbound-path interceptions including 7 robots requests, 1 calendar response and 6 issuer data responses. It recorded 4 decisions, 2 outcome revisions, zero permanent subscription snapshots and zero predictions. The NSE split-receipt example progressed from pending to +₹22 (22.45%) and then +₹23 (23.47%). Historical inspection at the earlier cutoff retained ₹22. The 417,792-byte backup took about 4 ms to copy and check locally. Fresh child CLI processes on both stores returned identical lifecycle JSON, including the latest amount and provenance. Disk timings are rehearsal observations and do not estimate provider latency. A separate child crash/replay control is retained in the existing 3D suite.

## Limits and review disposition

- A read-only SQLite connection may initialize or maintain its SQLite-owned `-wal` and `-shm` files. The scoped dry run uses a read-only source connection and an in-memory initialized snapshot. Tests prove it reads committed WAL frames and does not create a new store, claim work, change business records or dispatch a request. The WAL sidecar limitation is explicit in the card. No file-copy workaround is used.
- As with the shared collector, a request already in flight cannot be recalled when a route or identity changes. The scope guard checks immediately before a request, at subsequent dispatches and before committing. The approved Q1 matrix still has to cover the real routes and operator use. A one-issue command can use more than one HTTP request.
- The [operator card](03D-trial-card.md) explains the simulated sequence and the future supervised commands. Check the selected issuer path against current permissions separately. Unattended operation, legacy data publication, actual source performance, external backup and the real 3D.2 trial are unverified.

Astra should review the named candidate against the T register. Re-run the changed-alias, linked subscription, busy-owner and two-issuer preservation tests first, then inspect the multiday receipts and restore proof. Keep other stages pending.
