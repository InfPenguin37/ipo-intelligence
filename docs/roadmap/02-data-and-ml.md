# Phase 2 · Verify data and evaluate listing-gain models

**Two separate milestones.** Start 2A–2B from the merged Phase 1 baseline. Resume 2C–2E after the [3A–3B review](03-automation.md). Read the [working agreement](README.md#working-agreement), [benchmark history](../ML_TECHNIQUES.md) and [operating guide](../FORECAST_HISTORY.md). The goal is to determine which forecasts have enough evidence to display. A documented decision to withhold a model is valid. Avoid spending time tuning an unverified target.

## Starting points

Work under `src/ipo_intel/`. Trace `cli.py` → `store.py` and `history_import.py` → `outcomes.verified_history` → `ml/train.py`, `features.py`, `estimators.py`, `evaluate.py`. Inspect inference through `pipeline.py`, `tracking.py`, `app.py` and `report.py`. The history table uses company name as its primary key. Operational tables use issue IDs. Training and operational outcomes currently live separately.

Last audit found 0 fully verified rows among 746. Recount before modifying anything. Training currently needs 60 eligible rows below ₹5,000 crore or 25 at or above it. These are fitting minimums. Set separate validation requirements. Existing models may rely on obsolete feature or outcome definitions.

## 2A · Inventory, match and verify

- [ ] Produce a read-only audit that works against an older schema and an empty database. Record source, date span, rows, duplicate groups, tier, missing evidence, missing features, ambiguous dates and unusable prices. Separate valid labels from training-eligible rows. Keep sensitive data local.
- [ ] Inventory SQLite history, operational issues and latest verified outcomes, local workbook, tracker export and source evidence. Parse only permitted fields. Resolve workbook date formats and prices explicitly. Do not promote a generic offer field, a previous close, a price-band high or an unlabeled listing price on its own.
- [ ] Evaluate the [public verification dataset](https://github.com/bebhuvan/ipo-performance-verification) as a candidate. Recheck availability, license, provenance and suitability before use. Pin revision and checksum. Avoid depending on a temporary download or executing third-party scripts. Filter Main Board. Inspect venue, price_exchange, issue_price_inr and listing_open_inr. Its published return fields use closing prices. Recompute the target. Independently check a stratified sample across years, exchanges, tier boundaries and outliers against official exchange daily reports and final issue documentation. Resolve disputed records individually. If evidence cannot establish an opening price or final price, quarantine the row.
- [ ] Prefer ISIN plus actual listing date, then a dated exchange symbol or scrip code with matching issuer evidence. Where only names exist, normalize legal suffixes and punctuation for candidate generation, require corroborating terms and a unique date match, and send ambiguous matches to review. Keep a source-ID crosswalk and reason codes. Handle renamed companies, symbol reuse, simultaneous listings and repeat issuers. Retain the raw identifiers.
- [ ] For dual listings require the NSE opening. BSE is eligible only with proven BSE-only status. Verify exchange, actual listing day, final issue price, unadjusted exchange open, evidence URL or file digest, retrieval and verification times together. Round only for presentation. Use test vectors from [Phase 1](01-local-foundation.md).
- [ ] Build a dry-run reconciliation command. Classify each input once as accepted, unchanged, duplicate, conflicting or incomplete. Export a review file and counts that reconcile to inputs. Keep existing evidence together on partial updates. Make reviewed corrections append-only. Repeat the same run and compare hashes and counts. Exercise a failed mid-import transaction. Use a copied database before an authorized write.
- [ ] Build one versioned training view joining verified history and operational outcomes by canonical issue. A forecast is never required for inclusion. Preserve all original tables and archive fields. Resolve duplicate overlap before feature construction. Record which outcome revision supplied each label.

**Exit evidence** — matching report, rejection examples, sample verification log, coverage by tier and year, immutable source manifest and replay test. With zero usable rows, test the pipeline on synthetic fixtures and report the real data blocker.

## 2B · Define what was knowable

- [ ] Start with `final_subscription` using a confirmed close observed before listing day. Construct separate datasets for `pre_open`, `day_1_close` and `day_2_close` only when available. Audit `tracking.in_window` against the actual bidding calendar. Record weekend-only approximations and reconcile them with the approved 3B session rules before simulation. Define each decision instant before evaluation. Label the final forecast as post-bidding.
- [ ] Construct as-of joins on both publication and collection time. Preserve timestamps, source revisions, units and missingness. Require every predictive observation to be knowable at the cutoff. Exclude later corrections from the historical input view. Never push a final snapshot into an earlier checkpoint. Keep unknown historical observation timing in an explicitly retrospective cohort with separate metrics.
- [ ] Verify that historical issue size and upper band reflect information available before listing. Require positive finite values. Keep subscription multiples nonnegative and distinguish blank from zero. Check OFS as a fraction in [0,1]. Use final issue price only for target calculation unless a separate, proven as-of feature is approved.
- [ ] Snapshot a sorted candidate dataset, issue IDs, exclusion log, source hashes and schema version. Include per-feature availability by date, tier and checkpoint. Estimate how many more confirmed observations are needed. If fixed-cutoff data is scarce, prepare Phase 3 collection requirements for review and defer scoring to 2C–2D.

- [ ] Audit historical mappings that populate `price_band_high` from an offer or tracker price, then reuse it as a final price. Preserve original values and require independent band evidence for the pre-listing feature. Include a regression where the final price differs from the upper band. Reject ambiguous features even when the outcome is verified.
- [ ] Build a feature inventory covering size, band, fresh issue and OFS, category and total subscriptions, momentum, revenue growth, margins, profitability, debt, P/E, P/B, relative valuation, sector and industry returns, anchor participation, Nifty returns, volatility, concurrent issues and recent IPO outcomes. Require source, unit, availability rule, missingness by tier and checkpoint, and exclusion reason. Research each group's feasibility. Implement only supported features.
- [ ] Label cohorts explicitly. Retrospective rows have uncertain observation timing. Timestamp-verified historical rows have demonstrable as-of availability. Prospective rows require a frozen forecast recorded before the outcome. Exclude personal estimates from prospective scoring. Report each cohort independently.

## Stop after 2B

Run `python -m pytest -q tests/test_outcomes.py tests/test_ml.py tests/test_tracking.py` and the shared checks. Reconcile input counts, reproduce dataset hashes and prove the original database is intact. Provide the feature inventory, data audit, missing observations by checkpoint and a sample of accepted and rejected matches. Complete a separate review below. Stop for owner review before [3A–3B](03-automation.md).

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
