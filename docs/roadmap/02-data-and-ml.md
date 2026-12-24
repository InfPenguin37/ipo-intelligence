# Phase 2 · Verify data and evaluate listing-gain models

**Two separate milestones.** Start 2A–2B from the merged Phase 1 baseline. Resume 2C–2E after the [3A–3B review](03-automation.md). Read the [working agreement](README.md#working-agreement), [benchmark history](../ML_TECHNIQUES.md) and [operating guide](../FORECAST_HISTORY.md). The goal is to determine which forecasts have enough evidence to display. A documented decision to withhold a model is valid. Avoid spending time tuning an unverified target.

## Starting points

Work under `src/ipo_intel/`. Trace `cli.py` → `store.py` and `history_import.py` → `outcomes.verified_history` → `ml/train.py`, `features.py`, `estimators.py`, `evaluate.py`. Inspect inference through `pipeline.py`, `tracking.py`, `app.py` and `report.py`. The history table uses company name as its primary key. Operational tables use issue IDs. Training and operational outcomes currently live separately.

Last audit found 0 fully verified rows among 746. Recount before modifying anything. Training currently needs 60 eligible rows below ₹5,000 crore or 25 at or above it. These are fitting minimums. Set separate validation requirements. Existing models may rely on obsolete feature or outcome definitions.

## 2A · Inventory, match and verify

- [x] Produce a read-only audit that works against an older schema and an empty database. Record source, date span, rows, duplicate groups, tier, missing evidence, missing features, ambiguous dates and unusable prices. Separate valid labels from numerically eligible rows. Document that feature availability still requires 2B evidence. Keep sensitive data local.
- [x] Inventory SQLite history, operational issues and latest verified outcomes, local workbook, tracker export and source evidence. Parse only permitted fields. Resolve workbook date formats and prices explicitly. Do not promote a generic offer field, a previous close, a price-band high or an unlabeled listing price on its own.
- [ ] Evaluate the [public verification dataset](https://github.com/bebhuvan/ipo-performance-verification) as a candidate. Recheck availability, license, provenance and suitability before use. Pin revision and checksum. Avoid depending on a temporary download or executing third-party scripts. Filter Main Board. Inspect venue, price_exchange, issue_price_inr and listing_open_inr. Its published return fields use closing prices. Recompute the target. Independently check a stratified sample across years, exchanges, tier boundaries and outliers against official exchange daily reports and final issue documentation. Resolve disputed records individually. If evidence cannot establish an opening price or final price, quarantine the row.
- [ ] Prefer ISIN plus actual listing date, then a dated exchange symbol or scrip code with matching issuer evidence. Where only names exist, normalize legal suffixes and punctuation for candidate generation, require corroborating terms and a unique date match, and send ambiguous matches to review. Keep a source-ID crosswalk and reason codes. Handle renamed companies, symbol reuse, simultaneous listings and repeat issuers. Retain the raw identifiers.
- [ ] For dual listings require the NSE opening. BSE is eligible only with proven BSE-only status. Verify exchange, actual listing day, final issue price, unadjusted exchange open, evidence URL or file digest, retrieval and verification times together. Round only for presentation. Use test vectors from [Phase 1](01-local-foundation.md).
- [ ] Build a dry-run reconciliation command. Classify each input once as accepted, unchanged, duplicate, conflicting or incomplete. Export a review file and counts that reconcile to inputs. Keep existing evidence together on partial updates. Make reviewed corrections append-only. Repeat the same run and compare hashes and counts. Exercise a failed mid-import transaction. Use a copied database before an authorized write.
- [ ] Build one versioned training view joining verified history and operational outcomes by canonical issue. A forecast is never required for inclusion. Preserve all original tables and archive fields. Resolve duplicate overlap before feature construction. Record which outcome revision supplied each label.

**Exit evidence** — matching report, rejection examples, sample verification log, coverage by tier and year, immutable source manifest and replay test. With zero usable rows, test the pipeline on synthetic fixtures and report the real data blocker.

### Phase 2A progress

**2026-12-24 · In progress on `ml-listing-open-validation`.** Run `PYTHONPATH=src python -m ipo_intel.history_audit` in `ipo-intel`. The reader opens SQLite in read-only mode without invoking store migrations. The initial audit found 746 history rows (699 small and 47 large), 745 legacy opening labels and zero verified labels. The operational database had 141 issues, no subscription snapshots and no verified outcomes. The workbook and tracker schemas have reported prices, but neither source alone establishes venue and final-price evidence. An initial date audit found 77 non-date-only values, including ISO timestamps. The reader now normalizes timestamps with explicit offsets to IST while leaving ambiguous dates for review.

The public verification CSV contains 463 Main Board and 1,052 SME rows. Its published returns are close-based. The repository documents exchange evidence but displays no license. Use it only as a local lead for independent evidence. Keep the source file and row-level output out of Git.

The candidate is pinned at [2a22f69](https://github.com/bebhuvan/ipo-performance-verification/tree/2a22f69cfce2efa65973d8bedbe46fb95883cd69). The CSV path is `data/verified/ipo_cohort_verified.csv` and its SHA-256 is `5bb43f90eb6aafb5eb630c0024b1f0c6753787564f6ab16c58534ce0335f2d73`. Pass a local copy to the command below. Confirm this digest before use.

```bash
PYTHONPATH=src python -m ipo_intel.history_reconciliation path/to/candidate.csv --review path/to/new-review.csv
```

The audited date span after IST normalization is 2010-01-04 through 2026-10-08. No dates remain ambiguous and two issuer/date groups need review. Of 463 Main Board leads, 367 entered the verification queue, two hit ambiguous local matches and 94 lacked an exact issuer/date match. The review's `accepted` status means accepted for manual verification. Two reruns produced identical review CSVs (SHA-256 `ef18c2d5022a80b0832a76a1a2ef6d7af820caf1ef609ab35315f4df68fc8e9c`). The database hash was unchanged. The full suite passed 79 tests in the existing Conda environment.

| Sample | Listing date | Official NSE open | Final price evidence |
| --- | --- | --- | --- |
| Hyundai Motor India | 2024-10-22 | ₹1,934 from the NSE UDiFF daily report | [NSE allotment notice, ₹1,960](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/BOA_HUYNDAI.pdf) |
| Tata Technologies | 2023-11-30 | ₹1,200 from the NSE historical cash-market daily report | [SEBI final prospectus, ₹500](https://www.sebi.gov.in/sebi_data/attachdocs/dec-2023/1702461985848.pdf) |
| LIC | 2022-05-17 | ₹872 from the NSE historical cash-market daily report | [SEBI prospectus](https://www.sebi.gov.in/filings/public-issues/may-2022/life-insurance-corporation-of-india-prospectus_58904.html). Verify the standard price and identify class discounts separately before accepting. |
| CAMS | 2020-10-01 | ₹1,518 reported by the issuer, which records its NSE listing as later in May 2021. The BSE daily archive returned HTTP 403. [BSE-hosted annual report](https://www.bseindia.com/bseplus/AnnualReport/543232/68748543232.pdf#page=6) | [SEBI final prospectus, ₹1,230](https://www.sebi.gov.in/sebi_data/attachdocs/sep-2020/1601269967066.pdf) |

The NSE archive confirms that the legacy opens for Hyundai, Tata Technologies and LIC differ from the required NSE open. Preserve the old values when staging verified evidence. The CAMS open has issuer corroboration. It still needs an exchange daily record or other approved exchange evidence for the independent exchange check.

**2026-12-24 · Verified-label export.** Run `PYTHONPATH=src python -m ipo_intel.history_view --output path/to/new-view.json`. The research view groups verified history and latest operational outcomes by normalized issuer/date, retains the operational outcome revision for an exact benchmark agreement and excludes ambiguous or disputed overlaps. Legacy features carry unverified availability. Read-only export of the real database returned zero verified rows. The synthetic test exercised a revised operational outcome and an overlapping history label without a forecast. The full suite passed 80 tests. Earlier audit and dry-run commit: `1751958`.

**2026-12-24 · Reviewed crosswalk and replay.** The dry run accepts an optional `--crosswalk path/to/reviewed-identities.csv`. Required columns are `issue_id,listing_date,history_name,identity_kind,identity_value,evidence`. Give the exact stored history name and the actual listing date. Use `isin`, `nse_symbol` or `bse_symbol` only after an operator verifies the source linkage. When the lead file lacks an ISIN, the crosswalk reference is the identity evidence. A crosswalk never verifies an opening price. Tests exercised issuer renames and mismatched dates and symbols. Schema 2 replay without a crosswalk produced identical CSV and summary outputs across runs. CSV SHA-256 is `be6b490df7372f6bd0419633cd66cbb604e25e280324570de97abccc0d8b85cf`. The full suite passed **81 tests**.

On a consistent database copy, a synthetic trigger aborted the issue update after an attempted outcome insertion. The original number of outcomes was restored. Rerun succeeded, a duplicate was unchanged, and a correction left both opening-price revisions available. SHA-256 of the user database was unchanged. The verification path used the existing operational outcome writer. The history audit and both new commands use read-only database connections.

**Resume here** — collect official identity and opening evidence for the review queue, starting with the disputed NSE examples and BSE-only and tier-boundary samples. Populate an operator-reviewed crosswalk with dated evidence. The candidate dataset and issuer/date matches alone cannot support a backfill. Use revisioned operational outcomes or a verified staging dataset on a copy so the legacy values stay intact. Rerun the verified-label export and update the counts before closing 2A. No production data changes or model runs were made.

## 2B · Define what was knowable

- [ ] Start with `final_subscription` using a confirmed close observed before listing day. Construct separate datasets for `pre_open`, `day_1_close` and `day_2_close` only when available. Audit `tracking.in_window` against the actual bidding calendar. Record weekend-only approximations and reconcile them with the approved 3B session rules before simulation. Define each decision instant before evaluation. Label the final forecast as post-bidding.
- [ ] Construct as-of joins on both publication and collection time. Preserve timestamps, source revisions, units and missingness. Require every predictive observation to be knowable at the cutoff. Exclude later corrections from the historical input view. Never push a final snapshot into an earlier checkpoint. Keep unknown historical observation timing in an explicitly retrospective cohort with separate metrics.
- [ ] Verify that historical issue size and upper band reflect information available before listing. Require positive finite values. Keep subscription multiples nonnegative and distinguish blank from zero. Check OFS as a fraction in [0,1]. Use final issue price only for target calculation unless a separate, proven as-of feature is approved.
- [ ] Snapshot a sorted candidate dataset, issue IDs, exclusion log, source hashes and schema version. Include per-feature availability by date, tier and checkpoint. Estimate how many more confirmed observations are needed. If fixed-cutoff data is scarce, prepare Phase 3 collection requirements for review and defer scoring to 2C–2D.

- [ ] Audit historical mappings that populate `price_band_high` from an offer or tracker price, then reuse it as a final price. Preserve original values and require independent band evidence for the pre-listing feature. Include a regression where the final price differs from the upper band. Reject ambiguous features even when the outcome is verified.
- [ ] Build a feature inventory covering size, band, fresh issue and OFS, category and total subscriptions, momentum, revenue growth, margins, profitability, debt, P/E, P/B, relative valuation, sector and industry returns, anchor participation, Nifty returns, volatility, concurrent issues and recent IPO outcomes. Require source, unit, availability rule, missingness by tier and checkpoint, and exclusion reason. Research each group's feasibility. Implement only supported features.
- [ ] Label cohorts explicitly. Retrospective rows have uncertain observation timing. Timestamp-verified historical rows have demonstrable as-of availability. Prospective rows require a frozen forecast recorded before the outcome. Exclude personal estimates from prospective scoring. Report each cohort independently.

## Stop after 2B

Run `python -m pytest -q tests/test_feature_availability.py tests/test_outcomes.py tests/test_ml.py tests/test_tracking.py` and the shared checks. Reconcile input counts, reproduce dataset hashes and prove the original database is intact. Provide the feature inventory, data audit, missing observations by checkpoint and a sample of accepted and rejected matches. Complete a separate review below. Stop for owner review before [3A–3B](03-automation.md).

### Phase 2B review and restart notes

**2026-12-24 · Tooling ready for review. Real candidate dataset blocked on evidence.** Run the commands below in the existing `ipo-intel` environment. The module opens SQLite read-only and writes to a new file. Evidence and exports can contain row-level data. Keep both out of Git.

```bash
phase2b_output=$(mktemp -d)
PYTHONPATH=src python -m ipo_intel.feature_availability --output "$phase2b_output/audit.json"
PYTHONPATH=src python -m ipo_intel.feature_availability --evidence path/to/reviewed-evidence.json --output "$phase2b_output/candidates.json"
```

Omit the evidence argument to inventory the database. The optional JSON has `schema_version: 1` and arrays `decisions` and `observations`. Use the canonical `issue_id` from the verified label export. Each decision supplies one `checkpoint` and explicit `cutoff_at` per issue, a `bid_open` timestamp and ordered `session_closes` from the relevant published bidding schedule. Attach `source`, `revision`, `published_at` and `observed_at` to the schedule decision and to each observation. Each observation supplies `feature`, `value` and `basis`. For size and OFS use `offer_terms`. For the independently sourced upper band use `published_upper_band`. For category or total subscription multiples use `confirmed_subscription` and include the matching `checkpoint` and `session_close`. All times need a UTC offset. The exporter checks temporal and structural consistency. The operator still verifies actual source contents and schedule revisions before preparing evidence.

The decision instant is the time the forecast would have been made using available evidence. Pre-open is before actual bidding starts. Day 1 and Day 2 are the same IST day as their respective documented nonfinal session close. Final subscription is after the last documented close, upon confirmation, and before the actual listing date in IST. The current `tracking.in_window` uses date checks and skips weekends for Day 2. It can admit a same-day observation before bidding closes and cannot represent holidays, special sessions or revised sessions on its own. The exporter requires an evidenced session list and excludes publication or collection after the decision. Reconcile operational rules in 3A–3B before using simulations to evaluate prospective accuracy.

The Kaggle mapper stores `Offer Price` as `price_band_high` and can reuse it as a historical final price. The InvestorGain mapper stores its generic `Price` in the same field. Preserve those values in the retrospective inventory. Independently documented upper-band values are the only eligible band input here. Tests use a ₹98 final price, a ₹100 documented upper band and a ₹120 open. They also exercise a zero subscription, missing categories, a later correction, a midweek session gap, and exclusion of manual forecasts from prospective counts.

| Feature group | Source and units to capture | Availability and current gap |
| --- | --- | --- |
| Size, band, fresh issue and OFS | Dated offer terms, price-band notice or prospectus. Crore, ₹/share, and OFS as a fraction. [SEBI public issues](https://www.sebi.gov.in/filings/public-issues.html) | Capture the exact terms revision and availability. Size, positive band placeholder and OFS fraction have exporter support. Legacy size and price lack provenance. Fresh issue has no cutoff-safe series. |
| Overall, QIB, NII and retail subscriptions | Confirmed exchange or collected source close, in multiples | Preserve timestamped category snapshots. Current database has zero snapshots. Legacy totals and categories lack observation time. |
| Bidding momentum | Change in multiples between separately confirmed sessions | Require both checkpoints for the same issue and stable category definitions. No observed pairs are available. |
| Revenue growth, profitability, margins and debt | Issuer prospectus and financial filing, crore or percent as appropriate | Preserve period, release time, consolidated basis and revisions. A later restatement is ineligible at an earlier cutoff. No audited vintage coverage. |
| P/E, P/B and peer comparisons | Dated issuer financials, offer terms and contemporaneous peer prices. Ratios in multiples. | Require point-in-time comparables and defined denominators. No admissible panel. |
| Sector, industry and market conditions | Prior published Nifty, sector and volatility index levels. Compute returns or volatility in percent from dated observations. [Nifty historical data](https://www.niftyindices.com/reports/historical-data) | Use only released levels as of the decision. No joined index vintage or availability history. |
| Anchor interest | Dated issuer allocation notice. Capital in crore or share of offer with stated denominator. | Capture publication and collection before the decision. No reviewed archive in the database. |
| Concurrent offers and recent opening gains | Versioned calendar counts and verified earlier listing outcomes in percentage points | Require the schedule as known at decision and the outcome's verification time. No historical calendar vintages or verified labels. |

**Measured coverage.** The database contained 141 operational issues, zero confirmed subscription snapshots, zero verified labels and zero scheduled prospective forecasts. The retrospective data had 699 small and 47 large rows by reported size. Overall subscription was present in 697 small and 47 large rows. Each category was present in 606 small and 42 large rows. OFS was present in neither tier. The JSON gives retrospective values by year/tier, verified feature availability by listing date/tier/checkpoint, prospective counts and rejection reasons. The end-to-end dataset is empty for all four checkpoints and both tiers. This is a measured gap across the inventory, with no basis to assign tier or forecast availability to an individual future issue. The two exports matched byte-for-byte. SHA-256 `ca563348acc3f6510bb4579c65c2a914e0474a66c4d4adb970c99a0a5256e346`. The source database digest was unchanged.

**Recommended owner decision.** Accept the audit and tooling with the evidence gap recorded. Keep public forecasts withheld. Before 2C–2E, collect official verified labels, dated size and upper-band evidence, actual bidding sessions, publication and observation timestamps, stable issue IDs, revisions, and final confirmed subscription values. Record eligible opportunities even if there is no model. The current shortfall is all 60 small or 25 large fitting observations and all 50 independent holdout issues per proposed displayed tier/checkpoint. Actual collection needs are higher under the chronological-window and split rules. Focus first on final subscription. Continue the unresolved 2A exchange-evidence and identity review in parallel with authorized collection. No model was trained and no database backfill was performed.

**Resume here.** Review the Phase 2A samples and 2B export contract, approve the 3A–3B observation milestone, and use these fields as its collection requirements. Keep the observed and synthetic results separate when populating the next review.

### Post-merge review

Reviewed the tree merged in [PR #2](https://github.com/InfPenguin37/ipo-intelligence/pull/2) at `4bf30b2`. Reran the suite with 84 passes. Read-only checks reproduced 746 history rows, 745 legacy opening labels, zero verified labels, 141 operational issues, zero subscription snapshots and zero cutoff-ready rows. The implementation covers audit and export. The remaining 2A verification tasks and 2B real-data checks stay open.

1. **Before relying on live checkpoints**, unify scheduling and research eligibility in 3A. A synthetic schedule with Monday, Wednesday and Thursday sessions reproduced four disagreements between `tracking.in_window` and `feature_availability.session_window`. See the [3A acceptance cases](03-automation.md#checkpoint-parity).
2. **Before accepting a backfill**, enforce one-to-one reviewed identity mapping. A synthetic pair of distinct source IDs with separate symbols mapped to the same history name and listing day. Both received `accepted` for review. Quarantine all collisions, record both source IDs and require a documented resolution. Cover renamed issuers and overlapping history and operational IDs in the export. Continue official checks for disputed NSE opens, BSE-only evidence and issues around the size boundary.
3. **Before experiments**, demonstrate one complete observed issue from capture through the Phase 2B exporter. Its default input has no decision or observation records. The collector must supply evidence explicitly. Keep unverified opening prices and ambiguous band inputs excluded.
4. **Before any model replacement**, isolate candidate training. The current `ipo train` reads history directly and writes to the active model path when a tier qualifies. It bypasses the cutoff audit. In 2C use isolated candidates and vetted checkpoint datasets, and in 2E require explicit promotion. Test that both rejected and partial candidates preserve active artifacts.

## 2C · Lock the experiment before scoring

- [ ] After the 3B review, reconcile any new observations, freeze the dataset and predeclare a dated development/holdout boundary using counts only. By default reserve the latest 20% of distinct listing dates across tiers and checkpoints. Keep all observations of an IPO together. Leave a future holdout untouched if the available window is too small. Record the policy and hashes before reading holdout performance.
- [ ] In development, use expanding time windows and whole listing-date groups. At each simulated forecast include only training labels available before its decision timestamp. Purge overlapping outcomes. Fit preprocessing, feature selection and calibration inside each training window. Freeze seeds and dependency versions.
- [ ] Start with a trailing median of the last 60 eligible observations, expanding median, existing RidgeCV pipeline and existing q10/q50/q90 boosting. Record which inputs each baseline sees. Compare on identical issues and report missing predictions separately. Include Random Forest as a nonlinear comparison. Check the ₹5,000 crore threshold against a pooled fit and report differences by tier. Give the pooled fit size as an input. Check both tiers independently.
- [ ] Test feature groups incrementally. Begin with size and upper band, then overall subscriptions, category subscriptions and changes between confirmed checkpoints. Evaluate OFS, published financials, sector, valuation, anchor participation, lagged index returns, volatility and preceding IPO outcomes only with dated source coverage. Drop unavailable groups and log why. Restrict tuning to development and record rejected variants.
- [ ] Fit interval adjustments on earlier out-of-fold residuals only. Measure both width and coverage. If testing probability of a positive gain, define success as strictly above zero, use a calibrated probability model and compare Brier score and reliability against trailing prevalence. A median alone cannot supply a probability.

- [ ] Define separate outputs. Use q50 for the median, a conditional mean estimator for expected gain, lower and upper quantiles for the interval, and a calibrated classifier for probability of a strictly positive opening gain. Keep the price basis explicit when converting a percentage to an implied opening price. For a stated ₹500 assumption, a +14.2% median implies ₹571.
- [ ] Optional challengers include XGBoost, LightGBM, CatBoost and ensembles. Require prior approval for additional installations. Test ensembles only where development predictions show complementary errors. Log feature ablations, retained groups, seeds, parameters, versions, split IDs and paired differences per run.

## 2D · Evaluate and decide

- [ ] For each model, horizon and tier report eligible, attempted, predicted, settled and missing counts, time range, mean and median absolute error and root mean squared error in percentage points, bias (predicted minus actual), three-way sign accuracy, pinball losses, interval coverage and mean width. Reconcile existing positive-versus-nonpositive evaluation with three-way live scoring. Break out results by market conditions defined from lagged indicators before evaluation, with unknown conditions separate. Report paired uncertainty using date-block resampling and time-window stability.
- [ ] Record promotion criteria before holdout access. Use these initial public prediction criteria. Obtain approval for any revision before accessing holdout outcomes. Require at least 50 distinct holdout issues per displayed tier and checkpoint, three development windows, lower MAE than both rolling median and Ridge in a majority of windows and on the holdout, and a paired 95% interval for candidate error minus strongest baseline error entirely below zero (10,000 bootstrap resamples of listing dates, seed 0, keeping all issues on each sampled date together). Require measured 75–85% coverage for an advertised 80% interval and mean width no greater than the historical 10th–90th percentile interval on identical windows. Withhold any unsupported output independently. Any known leakage or failed reproducibility check blocks promotion. These requirements may leave large issues pending for an extended period.

- [ ] Apply the MAE gate to the median. For the conditional mean require improvement in RMSE over trailing mean and Ridge using the same window and paired-confidence rules. For probability require lower Brier score than trailing prevalence under those rules, plus a reliability table. Require the sample, leakage and reproducibility gates for every public output. Keep unapproved estimates confined to clearly labeled internal research reports.

- [ ] Freeze one candidate per output, tier and checkpoint and compare once on the holdout. Record the result even on failure. Once examined, that period is development evidence for future iterations. Require new unseen dates for the next confirmatory test. Keep retrospective, prospective and synthetic results separate. Report a withheld decision for missing cutoff evidence regardless of apparent accuracy.

## 2E · Integrate safely

- [ ] Separate training, evaluation and explicit owner-approved promotion. Ensure the normal training command and candidate evaluation use isolated output paths that cannot replace the active file during experiments. Version data hash, source revision, split boundaries, latest training date, checkpoint, features and order, label contract, tier, algorithm, dependencies and calibration. Hash the serialized artifact. Load only trusted local artifacts. Keep the existing compatibility checks and add checkpoint-specific validation.
- [ ] Test promotion and rollback on a copy. Replace an approved artifact atomically after reloading and smoke-testing it. Preserve valid independent tiers when a candidate covers only one. Prevent stale or mismatched checkpoints from being served. A failed candidate must leave the active configuration recoverable.
- [ ] Verify CLI, Streamlit and scheduled jobs agree on the same inputs. Explain unavailable tier, unverified history, missing inputs and incompatible model separately. Show median gain and supported interval with timestamp, cohort and horizon. If showing implied rupees before allotment, name the price assumption. Check the ordinary analysis path as well as scheduled jobs. Without an eligible checkpoint, withhold the public prediction. A final-subscription model must never serve an earlier checkpoint. Preserve personal analyses and immutable scheduled records.
- [ ] Update ML techniques with real results, limitations, retraining command and rollback. Keep the previous evaluation clearly dated. Document a monitoring trigger based on new verified observations. Re-evaluate before each replacement.

## Verification and handoff

Run `python -m pytest -q tests/test_outcomes.py tests/test_ml.py tests/test_tracking.py tests/test_pipeline_cli_app.py` and the shared suite. Add targeted regressions for mismatched venue, reused symbol, duplicate issuer, changed price, missing timestamp, late subscription, overlapping listing date, cutoff leakage, malformed artifact and partial tier promotion. Repeat the frozen experiment twice. Compare split IDs, feature values and metrics within documented tolerance.

Deliver a cohort table, candidate-versus-baseline report, reproducible commands, manifest, withheld/promoted decision per output and outstanding collection needs. Present the recommendation before any active model replacement. Record the owner decision per output, tier and checkpoint. Stop before [3C–3D](03-automation.md), including when all outputs are withheld.

## Close the milestone

Run the [shared verification steps](README.md#working-agreement) and the checks for the authorized milestone. Write the following review in this file or the PR. Link durable evidence and redact private data. Leave unfinished items unchecked.

| Review item | Fill in at handoff |
| --- | --- |
| Status | Ready for review, partial or blocked |
| Planned and actual dates | Start, target, finish, reason for variance |
| Delivered | Commit IDs, files, visible changes, command to reproduce |
| Evidence | Commands, results, sample sizes, failures, skipped checks |
| Operations | Cost, storage, migration, backup and rollback tested |
| Decisions | Assumptions, deviations, risks, owner decisions needed |
| Remaining work | Next safe step, dependency and acceptance test |

Stop here for the owner's review. A passing test suite alone does not authorize the next phase.

## Continuation prompt

> Resume Phase 2 only within the milestone authorized in the [roadmap](README.md#schedule-and-review-points). Verify the previous decision and checkout, then continue from the recorded next task. For 2A–2B deliver the audit and collection requirements. For 2C–2E verify the 3B review first and deliver the experiment report and promotion decisions. Update the checklist, record evidence and commit IDs, and stop at the next owner review.
