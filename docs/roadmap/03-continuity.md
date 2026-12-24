# Phase 3 continuity

## Active handoff · corrective pass 2 · 2026-12-25

Joy reserved implementation for GPT-6.2 Sol. Planning and review through 3B.9 are complete. Last verified PR #3 head was `d9dece9`, main `4bf30b2`. Local `review/phase-2-handoff` tracks `origin/phase-3a-3b-observations`. Recheck upstream before implementation. The pre-pass suite passed 101 tests in 6.02 seconds. [ML](02-ml-deferred.md) and Phase 3C remain paused.

**First unfinished action for Sol.** Read [pass 2](03B-corrections-2.md) and [review findings](03B-review-2.md). Start 3B.10 with a failing incremental versus clean reconciliation test. The target is four subscription slots and one final checkpoint in both copies. Follow the shared isolation commands and record each section, changed files, commit, tests, failures and exact next action here. Stop for independent review after 3B.18.

- 3B.10 — Reproduced inconsistent counts before the fix. Both replays now return four slots and one final. Full suite 102 passed. Next 3B.11, reproduce coverage that reuses an invalidated decision.

- 3B.11 — Extension failed the planner regression before the fix. Replacement decision preserves original forecast and coverage excludes it. Next 3B.12, verify immediate model timing and schema rejection.

- 3B.12 — Immediate future artifact regression failed before fix. Strict version validation added. Next 3B.13, exercise fallback and provider transitions.

- 3B.13 — Fallback then provider ID now queues review with one operational issue. Resolution preserves old observations. Next 3B.14, check date attribution and as-of cutoffs.

- 3B.14 — Dec 24 close was missing before the fix. Date and historical cutoff regression passes. Next 3B.15, reproduce conflicting JSON and CSV confirmations.

- 3B.15 — Opposite-direction conflicts reproduced before fix. Both routes now quarantine conflict and accept an explicit reasoned revision. Full suite 108 passed. Next 3B.16, count entirely missed windows per field.

- 3B.16 — Missing-window field regression failed before fix. Full suite 109 passed. Next 3B.17, run replay and migration rehearsals.

- 3B.17 — Tested April lifecycle, stale projections, atomic rollback, revised-slot readings, historical CLI, WAL read-only checks, and ten synthetic database variants. Four historical schemas upgraded twice. Next 3B.18, record review evidence and gaps.

## Historical pass 1

| Section | Progress | Commit and evidence |
| --- | --- | --- |
| 3B.1 | Frozen inputs and forecast provenance | `7657c2b`, 15 focused tests |
| 3B.2 | Chronology and v2 evidence | `c9d1ca0`, 89 full-suite tests |
| 3B.3 | Inactive issue lifecycle | `b517501`, 90 full-suite tests |
| 3B.4 | Applicable windows and financial refresh | `25e5208`, 14 tracking tests |
| 3B.5 | Opportunity coverage and read-only CLI | `6c9c762`, 15 tracking tests |
| 3B.6 | Source quality and cross-day anomalies | `2e7fa74`, 92 full-suite tests |
| 3B.7 | Simulation and migrations | `212be52`, 101 full-suite tests and 60 focused tests |
| 3B.8 | Documentation and handoff | `d9dece9`, [review record](03B-review.md) |

## Historical PR #3 implementation before corrections

| Work | State |
| --- | --- |
| Shared checkpoint rules and dated evidence | Implemented and checked on the four parity cases |
| Due-job planner, replay and quality report | Local runner tested with an outage, retry and disable switch |
| Collection-to-research export and source validation | Synthetic lifecycle passed. Live calendar, financials and raw subscriptions probed |
| Full regression and owner review | 87 tests passed. Live verified outcome cycle and independent source checks remain open |

## Current reference cycle for isolated use

Use a disposable database with a known synthetic issue, a matching reviewed bundle and unique output paths. Live collection requires separate authorization. With scrapers disabled the runner does no collection.

```bash
conda activate ipo-intel
export PYTHONPATH="$PWD/src"
python -m ipo_intel.cli observe --dry-run
python -m ipo_intel.cli observation-quality
python -m ipo_intel.cli import-observation-evidence reviewed-evidence.json
python -m ipo_intel.cli observe
python -m ipo_intel.cli export-observation-evidence phase3-evidence.json
python -m ipo_intel.feature_availability --evidence phase3-evidence.json --output phase3-candidates.json
python -m pytest -q --tb=short
```

The dry run and export take a read-only SQLite backup into memory. The normal runner writes only to the configured database and requests calendar, financials and subscription observations when due. It runs once and needs an awake host and network for live requests. Set `IPO_ENABLE_SCRAPERS=0` to stop live work. Existing observations remain readable. Keep evidence and exports local. The exporter refuses to overwrite an existing output file.

Evidence exports use schema version 2. Legacy research data without ingestion time is reported separately. The optional reviewed evidence import bundle has `schema_version: 1`, a `schedules` array and an `observations` array. Use the actual stored `issue_id`, a traceable source and revision, and offset-aware publication and observation times on every row. A schedule also needs `bid_open` and an ordered `session_closes` array. Use amended dates and exchange notices to establish the actual sessions. For offer observations use `feature`, `value` and `basis`; size in crore uses `offer_terms`, an independent band high in rupees uses `published_upper_band`, and OFS fraction uses `offer_terms`. The [forecast guide](../FORECAST_HISTORY.md#record-a-forecast) shows CSV confirmation columns. Reviewed subscription observations can also use `confirmed_subscription` with a matching `checkpoint` and offset-aware `session_close` in the bundle. A future publication or observation timestamp is rejected. Ingestion time is recorded automatically. A revision ingested after a frozen decision cannot change that decision's feature inputs.

## Source status and remaining work

| Source or path | Data and units | Evidence and run status |
| --- | --- | --- |
| Chittorgarh structured calendar and issuer details | Mainboard dates, issue size in crore, reported band in rupees, supported financial and valuation fields | Read-only probe returned six calendar issues and 12 financial fields for Krishna Buildspace. Fetches honor source controls. Retain raw source observations for local use. Automated redistribution and publication timestamps are unverified. |
| Chittorgarh linked subscription page | Total, QIB, NII and retail in multiples | All four fields parsed for Krishna Buildspace. No verified publication time or close flag. Keep these as raw readings and confirm separately. |
| Exchange notices and offer filings | Actual session schedule and independent offer terms | Operator supplies dated records and checks their applicability. [SEBI public issues](https://www.sebi.gov.in/filings/public-issues.html) |
| Exchange open and final issue price | Rupees per share, NSE unless BSE-only | Use the existing manual CSV with exchange evidence. The official NSE samples in the Phase 2 review passed. BSE daily evidence for the sampled issue remains unresolved. No automatic outcome path is enabled. |
| Market indicators | Dated level or return | Planner reports this job skipped. A timestamped feed and redistribution basis still need validation. |

The synthetic replay verifies a missed window, a failed refresh and a retry, a post-close confirmation, the settled opening gain and a subsequent feature correction. It produces one final-subscription candidate and zero predictions. A partial calendar retains the previous full issue and its freshness while preserving the newer raw observation. The dry run against the existing database left its checksum unchanged. The live probe verifies access and parsing only. A full live cycle, exact publish lag, source rights for publication, complete historical corroboration and production recovery testing remain open. Keep Phase 3C–3D pending.
