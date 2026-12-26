# Local observation operator runbook

Automation requires separate activation approval. These examples describe the interface and use a disposable data root for rehearsal. Keep the local database on one filesystem shared by collectors.

| Invocation | Live requests | Writes |
|---|---|---|
| `ipo observe --dry-run` | None | None to the source database or filesystem |
| `ipo observe` | Enabled by the existing live collection setting | Local eligible observations and evidence |
| `ipo observe --scheduled` | Requires both controls enabled | Disabled invocations return before opening the store |
| `IPO_ENABLE_SCRAPERS=0 ipo observe` | None | Local reconciliation may run |

## Schedule example

A future approved scheduler can invoke the command below every five minutes. Replace both paths with the local project and Conda interpreter locations. A wake-up checks current eligibility. Calendar stays daily from 07:00 IST and subscriptions remain half-hourly during eligible sessions. Financials are due at discovery, after a material revision or while incomplete. The process emits JSON and exits 0 for successful or skipped work, 1 for fatal or all failed, and 2 for mixed success.

```sh
cd /path/to/ipo-intelligence
PYTHONPATH=src IPO_HOME=/path/to/ipo-data IPO_ENABLE_AUTOMATION=1 IPO_ENABLE_SCRAPERS=1 \
  /path/to/conda/envs/ipo-intel/bin/python -m ipo_intel.cli observe --scheduled
```

## Stop and recover

Stop future scheduled invocations and remove `IPO_ENABLE_AUTOMATION=1` from the scheduler environment. Use `IPO_ENABLE_SCRAPERS=0` for new processes when manual live collection should also stop. The global switch also gates diagnostic probe and shared HTTP requests. Environment changes affect newly launched processes. Allow existing work to finish or stop its process. A crashed process releases its work after the lease expires. Leave the database and its history in place.

Run `ipo observe --dry-run` to inspect current jobs and `ipo observation-quality` for recorded activity. Offline gaps stay missing. Restart with the applicable controls only after authorization. Existing SQLite backups should use the backup API to include WAL data. Restore to a separate path and open the copy with the matching application version before considering a rollback.

## Read the collection report

The last attempted result and the last successful retrieval are reported separately. Prior values can remain available after failure. A partial calendar applies delivered facts without clearing membership for scopes that failed. A provider restriction can span several planned intervals. Check the provider deadline and current eligible interval before retrying. A completed retry window never generates catch-up work.

The managed client budgets 90 seconds from acquisition and holds a 120-second lease. Blocking DNS, socket I/O and SQLite commit work may take longer than an application check can interrupt. The collector rechecks the budget before publishing and fences a lost lease. A process that exits before commit can cause a later request within the same eligible window. Its uncommitted payload and report do not survive. Another process can proceed on independent work where provider restrictions permit.

Schema changes initialize in one SQLite transaction and preserve the original date and content of older records. Legacy attempt logs lack original-window and ingestion metadata and use their original timestamps. The current schema records those details for subsequent attempts. Validate backup copies before changing an operator's data location.

## Provider failures and historical quality

The managed collector treats unsupported encodings, unreadable required feeds and access challenges as controlled failures. It preserves previous successful values and records the latest attempted failure separately. A permitted HTML fallback can provide partial discovery. Its failure cannot turn a terminal primary response into an automatic retry. A temporary primary failure follows its bounded retry schedule and any longer host restriction. A deliberate manual refresh after provider repair remains eligible under the existing controls.

One unexpired lease protects the same logical job across CLI and app invocations, including small backwards clock differences and issue aliases. A separate attempt may acquire the job after expiry if the current work remains eligible.

Quality date filters use IST and include the end date. Historical evidence must have been observed and stored by the effective cutoff. A carried field must also have been available when the reported successful receipt was recorded. Older overwritten intraday values can be unavailable.

When a calendar response declares a row count, the collector compares it with the raw list before filtering or deduplication. A mismatch, unreadable count or error flag prevents replacement of membership. Usable rows still update the calendar. Without a count or error signal, a structurally valid list follows the existing complete-feed contract. A permanently missing optional HTML page is skipped on automatic retries in the same window while the primary JSON endpoint can recover. Access restrictions still apply.

When a receipt proves an earlier field was replaced and the replacement is no longer stored, historical quality omits that field. The collector never substitutes an even older snapshot for that missing value.
