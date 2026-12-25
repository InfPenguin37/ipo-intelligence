# Forecast history

**Operating reference.** The [3B corrections](roadmap/03B-corrections.md) are implemented locally and pending independent review. Existing prediction commands below describe private capabilities. Keep inference outside observation jobs and forecasts withheld under the [ML pause](roadmap/02-ml-deferred.md).

The local jobs use `data/ipo.db`. Opening the store adds tables and missing columns to older databases. Back up the database and CSV before migration. Set `IPO_HOME` for an isolated data root. No scheduler is installed.

## Discover issues

Run `ipo refresh-calendar` daily after 07:00 IST. Save each `issue_id` from the output for subsequent CSVs. The command checks pre-listing financials on discovery, when core fields remain incomplete or when material offer terms change. Use `--skip-details` to skip that work. Use `--force` to request a refresh after five minutes. The app also checks calendar freshness on load.

The calendar reads Chittorgarh's structured mainboard report with a limited HTML fallback. Partial responses carry a warning. Failed refreshes retain the last successful calendar and display its age. A valid empty response can clear the active list. Closing today describes a date and does not certify that bids are still accepted.

Run `ipo refresh-subscriptions` every 30 minutes during the applicable bidding sessions. When the session is unverified, eligible weekday readings are raw observations only. The default monitoring window is 09:00–18:00 IST, configurable with `IPO_MONITOR_FROM` and `IPO_MONITOR_UNTIL`. This stores observations. The clock alone cannot establish final subscriptions.

## Inspect observation quality

```bash
ipo observe --dry-run
ipo observation-quality --start 2026-04-06 --end 2026-04-10
ipo observation-quality --date-basis activity --as-of 2026-04-10T18:00:00+05:30
ipo identity-review
```

Dates are inclusive in IST. The opportunity view uses the session event date. Activity uses the actual time of the decision, retrieval, import or verification. Historical reports depend on available local calendar evidence. The report reads a temporary in-memory copy. It reconciles opportunities from the calendar and documented schedules, reports received and missed windows, separates inferred timing from verified denominators, and includes pending outcomes and source quality. It preserves the database checksum. Discovery coverage is unavailable without an independent issue universe. Confirmations and settlement remain operator-assisted. See [source coverage](SOURCE_COVERAGE.md).

Review suspected duplicate IPOs with `ipo identity-review`. Resolve a reviewed candidate with `ipo resolve-identity --candidate ID --canonical ID --source TEXT --reason TEXT`, or use `--distinct` for a separate IPO. Prior records keep their original IDs.

A conflicting subscription confirmation requires operator review. Use `--correct --reason TEXT` with either `ipo refresh-subscriptions --confirm confirmed.csv` or `ipo import-observation-evidence reviewed.json`. Supply a new documented revision. An unresolved conflict exits with an error and preserves a review record while rolling back accepted writes in that batch.

The evidence import format remains v1. `ipo export-observation-evidence output.json` writes a new v2 file with frozen feature provenance. Evidence must satisfy publication, observation, ingestion and cutoff chronology. The export keeps superseded decision history in `historical_decisions`. Old research rows lacking ingestion proof stay separately labeled. Back up SQLite before upgrading using a consistent SQLite backup, including committed WAL data. The new tables are additive. Roll back by restoring a verified pre-upgrade backup to a fresh data root with the matching older checkout. Preserve the updated database as an archive of any later observations.

## Record a forecast

Before bidding begins, use `ipo record-predictions --checkpoint pre_open`. For other checkpoints, confirm the published figures in a CSV like this fictional example.

```csv
issue_id,checkpoint,source,revision,published_at,sub_overall,sub_qib,sub_nii,sub_retail
chittorgarh:42,final_subscription,Example exchange final bulletin,bulletin-1,2026-12-24T17:10:00+05:30,4.1,6.2,3.4,2.0
```

```bash
ipo refresh-subscriptions --confirm confirmed.csv
ipo record-predictions --checkpoint final_subscription
```

Use subscription multiples. Leave unavailable categories blank. Supply at least one value, an offset-aware `published_at`, a traceable `source` and a `revision`. Import the evidenced bidding sessions and offer terms first using `ipo import-observation-evidence`. Run both commands after the documented close on the applicable bidding day for `day_1_close` or `day_2_close`. Use `final_subscription` after the last confirmed close and before the listing date. Missed checkpoints cannot be backdated. See the [Phase 3 continuity log](roadmap/03-continuity.md) for the evidence shape and a local workflow.

A checkpoint first freezes an immutable decision. A scheduled forecast uses its selected feature revisions, references its digest, and preserves its actual generation time, quantiles and model hash. If a model’s availability at the original cutoff cannot be established, recording is skipped. Repeating the same issue, checkpoint and model leaves the first forecast intact. Missing compatible models, dates or required inputs can prevent recording. Inspect the command output for skipped issues.

## Verify outcomes

Obtain the actual opening and final issue prices from a verified source. Use the actual listing date. The example below is fictional.

```csv
issue_id,listing_date,exchanges,final_issue_price,nse_open,bse_open,outcome_source
chittorgarh:42,2026-12-30,"NSE,BSE",98,120,119,Example exchange listing bulletin
```

```bash
ipo refresh-outcomes data/verified_opens.csv
ipo evaluate-predictions --checkpoint final_subscription
```

The example yields ₹22 per share or 22.45%. A missing NSE opening stays pending for dual listings. Use a BSE opening only for a BSE-only issue. Never substitute a closing price or price band. The importer trusts operator-supplied source evidence. There is no automatic exchange feed. Review per-row results and rerun when evidence arrives. A reviewed correction with `--correct` appends a revision and keeps the forecast and prior outcomes.

Evaluation groups scheduled forecasts by model hash and tier. Optional filters include `--artifact`, `--tier`, `--start` and `--end` (inclusive ISO listing dates). Error and bias use q50 minus actual in percentage points. Only verified outcomes contribute to accuracy and interval coverage. Forecast coverage counts monitored opportunities with a model and known size. It cannot measure jobs that never ran. Operational outcomes and the training history are separate.

## Personal and legacy forecasts

Streamlit analyses with estimates use the personal CSV ledger and a separate SQLite archive. Download and update the CSV in Prediction history. Include `final_issue_price`, `exchanges`, `listing_open_exchange`, `actual_listing_open_price`, source and timestamp. Keep the original file to retain retired fields.

Run `ipo migrate-ledger` once to archive the default `research/forecast_ledger.csv`, or pass another CSV path. Repeated imports skip known forecast IDs. Set `IPO_FORECAST_LEDGER_PATH` to move the working ledger. Personal and migrated rows never enter scheduled performance. Hosted local storage may reset, so keep backups.

## Eligibility and upgrades

Official evaluation uses scheduled forecasts with applicable frozen decision IDs and digests, documented artifact availability, and valid prediction timing. Older forecasts remain stored and appear in exclusion totals when provenance is incomplete. An empty eligible cohort has no accuracy summary. Artifact issuance coverage stays undefined when the eligible denominator cannot be proven.

The evaluation command reads an in-memory copy. An operational application upgrade adds SQLite tables for accepted calendar history, dated opportunity transitions and reviewed identity corrections. Back up the SQLite database with the SQLite backup API before upgrading so the backup includes committed WAL data. To roll back, stop the application, preserve the upgraded database for audit, restore the backup to a separate path, and point the corresponding earlier application revision at that restored copy. Inspect pending mappings with `ipo identity-review`.

## Calendar conflict review

Use `ipo calendar-review` to list conflicting revisions and their stable revision references. To retain the last trusted revision after reviewing the source, use `ipo resolve-calendar --issue ISSUE_ID --revision retain --source TEXT --reason TEXT`. To adopt alternate stored evidence, pass its revision reference. A conflicting provider URL remains ineligible until the source identity agrees. Earlier reports retain the original pending status.

A dated pre-upgrade listing is available for continuity. Verified checkpoints require an accepted calendar vintage or contemporaneous reviewed schedule evidence that corroborates the listing date. A later full refresh can establish future eligibility. It cannot establish what was known before that refresh. A reviewed schedule correction can supply `corrects_revision` and `effective_at` to distinguish a retrospective correction from a prospective amendment.

For proven dated artifact cohorts, the issuance rate uses independently recorded artifact availability by tier and the applicable frozen decision. Incomplete historical artifact evidence leaves the rate undefined. The observation runner remains inference-free.

## Eligibility and accounting in Section 2

The observation runner remains inference-free. This work supplies no production model or availability inventory. The local checks use synthetic evidence. Their coverage figures do not measure real model performance.

- The evaluation report’s `opportunities` counts distinct applicable IPO checkpoints, valid frozen decisions, covered checkpoints and settled checkpoints. Decision coverage divides decisions by applicable checkpoints. Forecast coverage divides covered checkpoints by applicable checkpoints. Two models for one issue count once here.
- Each artifact and tier summary counts eligible decisions established by independent dated inventory. `eligible_opportunities` links them to their decision, event and opportunity revision. Forecast coverage here divides issued forecasts by proven eligible decisions. Settlement coverage divides verified settlements by issued forecasts. Rates are null if the denominator is zero or unknown. No inventory means that artifact issuance coverage is unknown even if an individual forecast has valid historical provenance.
- Both recording and evaluation check that the model was available by the frozen cutoff and that the forecast belongs to an eligible portion. Affected historical forecasts remain stored. The original uniqueness constraint still prevents automatic reissuance after amendments.
- Research links approved aliases to the canonical listing while retaining original decision and outcome issue IDs. Later identity mappings cannot supply previously unavailable decision inputs. Accuracy uses the verified opening and final issue prices and recomputes the return. An invalid or conflicting outcome remains unresolved.

Normal SQLite initialization adds `opportunity_transition_evidence`. Each transition identifies the prior and replacement events and revisions where applicable, the reason, time known, time recorded and source evidence. Reconciliation derives links from dated source records. Missing historical source records limit reconstruction. A retrospective correction uses `corrects_revision` and `effective_at`. A subsequent reviewed correction must identify the revision it supersedes. Affected completed windows stay outside verified counts until the documented evidence restores them. Preserve the original database and follow the backup and rollback instructions above.

## Observation quality and reviewed imports

The runner, dry run and observation-quality command use the same field counts. Completed verified subscription slots contribute to expected counts even when every field is missing. Invalid fields have a separate count. An accepted zero counts as received. Field timestamps identify when that category was observed. Activity mode changes the main report to receipt and verification dates. Its quality section still uses the session dates for opportunity counts.

Calendar freshness uses the daily deadline at 07:00 IST and the last complete refresh. A partial refresh records its attempt while preserving that successful time. The report includes financial work due at the selected cutoff even when an attempt has yet to occur. Past financial and calendar activity comes from stored attempts and readings. Historical periods without a recorded demand or attempt cannot provide a complete count of missed financial or calendar work.

On success, the JSON import reports each array section, original row number and status. CSV reports original row numbers as well. A failed mixed batch reports conflicts, invalid rows and rolled-back proposals. A duplicate of an already committed value stays unchanged. A duplicate that depended on another proposal in the failed batch rolls back with it.

A conflicting proposal can remain in observation-quality review after the import fails. A reviewed correction that confirms its proposed values on the same checkpoint, session close and prior revision records the replacement revision and reason. Other proposals remain pending. The report preserves both events and their original dates. A separate correction may be required for each unrelated proposal.
