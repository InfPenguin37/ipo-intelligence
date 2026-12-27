# Inspect an IPO lifecycle locally

Use the stable issue ID from the calendar. The lifecycle command reads one consistent SQLite snapshot. It reports current retained state at the requested cutoff, documented subscription milestones, decisions and listing prices. Scheduled dates, actual listing dates, and observation and ingestion times have different meanings.

## Offline quick start

From the repository root, run the multiday rehearsal in the existing Conda environment. It uses a fictional IPO and fixed April 2026 dates. Its transport is intercepted by the test. Keep this shell isolated from any other operator session.

```sh
conda activate ipo-intel
export PYTHONPATH="$PWD/src"
export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
trial=$(mktemp -d)
export IPO_HOME="$trial/root"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
mkdir -p "$IPO_HOME"
cp -R seed "$IPO_HOME/"
python -m pytest -q -s tests/test_3d_lifecycle.py::test_multiday_lifecycle_restart_and_copy_only_correction --basetemp "$trial/pytest"
```

Use a fresh temporary directory each time. Pytest may clear the path supplied to `--basetemp`. The rehearsal keeps a fictional store under a per-test directory. Find and inspect it with the following commands, after the test succeeds.

```sh
db=$(find "$trial/pytest" -type f -path '*/stage/data/ipo.db' -print -quit)
test -f "$db" && export IPO_HOME="${db%/data/ipo.db}"
python -m ipo_intel.cli observation-lifecycle --issue chittorgarh:50 --as-of 2026-04-10T10:00:00+05:30
python -m ipo_intel.cli observation-quality --start 2026-04-06 --end 2026-04-10
python -m ipo_intel.cli observation-quality --date-basis activity --as-of 2026-04-10T11:00:00+05:30
python -m ipo_intel.cli observe --dry-run
python -m ipo_intel.cli export-observation-evidence "$trial/evidence.json"
```

The dry run uses the current clock. The learning evidence and export contain private research details and belong in a private local directory. Export refuses an existing destination. An absent or unsupported value is null. The CLI shows per-field provenance and can omit an older subscription value when the applicable reading was overwritten. The report has no historical reconstruction job.

A success response for the example includes the following exact fields. Other sections are omitted from this excerpt.

```json
{
  "schema_version": 1,
  "as_of": "2026-04-10T04:30:00.000000+00:00",
  "outcome": {
    "listing_open_exchange": "NSE",
    "final_issue_price": 98.0,
    "listing_open_price": 120.0,
    "listing_open_gain_rupees": 22.0,
    "status": "verified"
  }
}
```

An unknown issue in an existing store returns exit 1 and `{"schema_version":1,"error":{"code":"issue_not_found"}}`. Bad syntax returns exit 2. Pending settlement is a successful inspection with null gains. Across the example's later correction, the newest report shows ₹23 and the 10:00 IST report still shows ₹22.

## Evidence entry points

These fictional files follow the rehearsal. The time-sensitive writer commands run under the fixed test clock in the rehearsal. Executing these inputs with today's clock cannot reproduce the original decision cutoffs.

```json
{
  "schema_version": 1,
  "schedules": [{
    "issue_id": "chittorgarh:50",
    "source": "Synthetic notice",
    "revision": "schedule",
    "published_at": "2026-04-06T07:10:00+05:30",
    "observed_at": "2026-04-06T07:10:00+05:30",
    "listing_date": "2026-04-10",
    "bid_open": "2026-04-06T10:00:00+05:30",
    "session_opens": ["2026-04-06T10:00:00+05:30", "2026-04-08T10:00:00+05:30", "2026-04-09T10:00:00+05:30"],
    "session_closes": ["2026-04-06T17:00:00+05:30", "2026-04-08T17:00:00+05:30", "2026-04-09T17:00:00+05:30"]
  }],
  "observations": [{
    "issue_id": "chittorgarh:50",
    "source": "Synthetic notice",
    "revision": "terms",
    "published_at": "2026-04-06T07:10:00+05:30",
    "observed_at": "2026-04-06T07:10:00+05:30",
    "feature": "price_band_high",
    "value": 100,
    "basis": "published_upper_band"
  }]
}
```

Add the separately sourced `issue_size_cr` observation with basis `offer_terms` to support pre-open. An independently documented opening milestone can be imported as a separate bundle at its actual receipt time.

```json
{
  "schema_version": 1,
  "subscription_milestones": [{
    "issue_id": "chittorgarh:50",
    "source": "Synthetic notice",
    "revision": "opening",
    "published_at": "2026-04-06T10:10:00+05:30",
    "observed_at": "2026-04-06T10:10:00+05:30",
    "event_at": "2026-04-06T10:00:00+05:30",
    "milestone": "opening",
    "values": {"sub_qib": 12}
  }]
}
```

```csv
issue_id,checkpoint,source,revision,published_at,observed_at,session_close,sub_retail
chittorgarh:50,day_1_close,Synthetic notice,day_1_close,2026-04-06T17:30:00+05:30,2026-04-06T17:30:00+05:30,2026-04-06T17:00:00+05:30,0
```

```csv
issue_id,listing_date,exchanges,final_issue_price,nse_open,bse_open,outcome_source,observed_at
chittorgarh:50,2026-04-10,"NSE,BSE",98,,,Synthetic exchange,2026-04-10T09:00:00+05:30
chittorgarh:50,2026-04-10,"NSE,BSE",,120,,Synthetic exchange,2026-04-10T10:00:00+05:30
```

Use file paths with `import-observation-evidence reviewed.json`, `refresh-subscriptions --confirm confirmed.csv` and `refresh-outcomes prices.csv`. Use v1 for evidence input. The v2 export is an inspection format. Keep the timestamps and values fixed on exact replay. Blank categories remain omitted and zero is a supplied value. The two price rows apply independently and the summary shows the last result for that ID. Outcome import can exit 0 with pending or rejected per-issue rows. Inspect the JSON and stored evidence. Invalid confirmation batches roll back. Run an eligible `observe` to freeze supported decisions in the normal collection workflow.

## Collection, recovery and source limits

| Route | Evidence | Limitation |
|---|---|---|
| Chittorgarh calendar | Mainboard identities, dates, size in crore and prices in rupees | Daily from 07:00 IST. Partial results retain unseen membership. Silent truncation can escape detection. |
| Chittorgarh detail and linked subscriptions | Statement amounts in reported units and bid multiples | Financials on discovery or material change and while incomplete before listing. Subscriptions once per eligible half-hour. Raw multiples do not establish a sourced close. |
| Documented session and terms import | Opening and closes, fee-free local JSON/CSV import, dated revisions | Operator supplies trustworthy times and source references. Missing evidence leaves a gap. |
| Listing outcome import | Actual listing date, allotment price and benchmark open in rupees | Sourced operator entry. NSE for NSE or dual listings. BSE only with confirmed BSE-only status. No automatic exchange feed. |
| Market indicators | No approved feed | Skipped. |

The rehearsal verifies parser and control behavior with mocks. Permission, redistribution, actual access and publication lag need independent evidence at live authorization. No live trial or cron is part of this guide. See [the future trial](03D-live.md).

- `observe` exits 0 for success or a skip, 1 for all failed or fatal work, and 2 for mixed success. Use the structured summary, last successful times and reason codes. Retry only when eligible. Honor a longer provider deadline.
- Stop future invocations and set `IPO_ENABLE_AUTOMATION=0` for scheduled commands and `IPO_ENABLE_SCRAPERS=0` to disable requests from new processes. The disabled scheduled command returns before opening a store. A disabled manual observation may still reconcile local metadata. Allow an active invocation to finish or stop it and wait for the persisted lease to expire. Inspect through `observe --dry-run` before resuming. Do not fill historical gaps.
- Back up with the SQLite backup API so the copy includes committed WAL records. Restore to a separate path, run `PRAGMA integrity_check` and `PRAGMA foreign_key_check`, compare lifecycle and decisions at the same cutoff and verify an amendment on the copy only. Keep the original and newer stores. Restore the appropriate version and database together if rolling back. See [the collection runbook](03C-operations.md).

### Reading corrected reports

Match an opportunity to coverage by its opportunity_id and revision ID. A dated legacy listing without corroboration is unverified_legacy. Missing offer terms may appear as missing_terms in limitations. Source fields display a known provider hostname or a stable opaque reference. Treat the reference as a comparison key only. Keep private inputs and research exports local. Stored calendar copies preserve earlier dates without adding activity. Inspect the effective venue after a change and supply the applicable opening when missing. No migration, reconstruction or reimport is required for normal stores.
