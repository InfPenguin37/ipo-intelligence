# Phase 3 continuity

## Active scope

Implement Phase 3A–3B from `f743b9c`. Stop for review after the local observation runner and evidence export. The 2E review still precedes 3C–3D. Keep the production database and trained artifacts out of test runs.

| Work | State |
| --- | --- |
| Shared checkpoint rules and dated evidence | Implemented and checked on the four parity cases |
| Due-job planner, replay and quality report | Local runner tested with an outage, retry and disable switch |
| Collection-to-research export and source validation | Synthetic lifecycle passed. Live calendar, financials and raw subscriptions probed |
| Full regression and owner review | 87 tests passed. Live verified outcome cycle and independent source checks remain open |

## Resume

Read [the Phase 3 checklist](03-automation.md) and verify `git status --short --branch`. Use the existing `ipo-intel` Conda Python. Start with a sandbox database. The owner review should decide when to activate observation collection with reviewed evidence and resume the Phase 2 verification work. The 2E review still precedes activation of unattended production scheduling.

## Run a local cycle

```bash
conda activate ipo-intel
export PYTHONPATH="$PWD/src"
python -m ipo_intel.cli observe --dry-run
python -m ipo_intel.cli import-observation-evidence reviewed-evidence.json
python -m ipo_intel.cli observe
python -m ipo_intel.cli export-observation-evidence phase3-evidence.json
python -m ipo_intel.feature_availability --evidence phase3-evidence.json --output phase3-candidates.json
python -m pytest -q --tb=short
```

The dry run and export take a read-only SQLite backup into memory. The normal runner writes only to the configured database and requests calendar, financials and subscription observations when due. It runs once and needs an awake host and network for live requests. Set `IPO_ENABLE_SCRAPERS=0` to stop live work. Existing observations remain readable. Keep evidence and exports local. The exporter refuses to overwrite an existing output file.

The optional reviewed evidence bundle has `schema_version: 1`, a `schedules` array and an `observations` array. Use the actual stored `issue_id`, a traceable source and revision, and offset-aware publication and observation times on every row. A schedule also needs `bid_open` and an ordered `session_closes` array. Use amended dates and exchange notices to establish the actual sessions. For offer observations use `feature`, `value` and `basis`; size in crore uses `offer_terms`, an independent band high in rupees uses `published_upper_band`, and OFS fraction uses `offer_terms`. The [forecast guide](../FORECAST_HISTORY.md#record-a-forecast) shows CSV confirmation columns. Reviewed subscription observations can also use `confirmed_subscription` with a matching `checkpoint` and offset-aware `session_close` in the bundle. A future publication or observation timestamp is rejected. Ingestion time is recorded automatically. A revision ingested after a frozen decision cannot change that decision's feature inputs.

## Source status and remaining work

| Source or path | Data and units | Evidence and run status |
| --- | --- | --- |
| Chittorgarh structured calendar and issuer details | Mainboard dates, issue size in crore, reported band in rupees, supported financial and valuation fields | Read-only probe returned six calendar issues and 12 financial fields for Krishna Buildspace. Fetches honor source controls. Retain raw source observations for local use. Automated redistribution and publication timestamps are unverified. |
| Chittorgarh linked subscription page | Total, QIB, NII and retail in multiples | All four fields parsed for Krishna Buildspace. No verified publication time or close flag. Keep these as raw readings and confirm separately. |
| Exchange notices and offer filings | Actual session schedule and independent offer terms | Operator supplies dated records and checks their applicability. [SEBI public issues](https://www.sebi.gov.in/filings/public-issues.html) |
| Exchange open and final issue price | Rupees per share, NSE unless BSE-only | Use the existing manual CSV with exchange evidence. The official NSE samples in the Phase 2 review passed. BSE daily evidence for the sampled issue remains unresolved. No automatic outcome path is enabled. |
| Market indicators | Dated level or return | Planner reports this job skipped. A timestamped feed and redistribution basis still need validation. |

The synthetic replay verifies a missed window, a failed refresh and a retry, a post-close confirmation, the settled opening gain and a subsequent feature correction. It produces one final-subscription candidate and zero predictions. A partial calendar retains the previous full issue and its freshness while preserving the newer raw observation. The dry run against the existing database left its checksum unchanged. The live probe verifies access and parsing only. A full live cycle, exact publish lag, source rights for publication, complete historical corroboration and production recovery testing remain open. Keep Phase 3C–3D pending.
