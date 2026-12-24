# Phase 2 · Verify data and evaluate listing-gain models

**Proposed next phase.** Read the [working agreement](README.md#working-agreement), [benchmark history](../ML_TECHNIQUES.md) and [operating guide](../FORECAST_HISTORY.md). Goal: determine which forecasts have enough evidence to display. A documented decision to withhold a model is valid. Avoid spending time tuning an unverified target.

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

- [ ] Start with `final_subscription` using a confirmed close observed before listing day. Construct separate datasets for `pre_open`, `day_1_close` and `day_2_close` only when available. Follow the exact windows in `tracking.in_window`. Define each decision instant before evaluation. Label the final forecast as post-bidding.
- [ ] Construct as-of joins on both publication and collection time. Preserve timestamps, source revisions, units and missingness. Require every predictive observation to be knowable at the cutoff. Exclude later corrections from the historical input view. Never push a final snapshot into an earlier checkpoint. Keep unknown historical observation timing in an explicitly retrospective cohort with separate metrics.
- [ ] Verify that historical issue size and upper band reflect information available before listing. Require positive finite values. Keep subscription multiples nonnegative and distinguish blank from zero. Check OFS as a fraction in [0,1]. Use final issue price only for target calculation unless a separate, proven as-of feature is approved.
- [ ] Freeze a sorted dataset, split IDs, exclusion log, source hashes and schema version. Include per-feature availability by date, tier and checkpoint. Estimate how many more confirmed observations are needed. If fixed-cutoff data is scarce, prepare Phase 3 collection requirements for review while continuing feasible retrospective experiments.

## 2C · Lock the experiment before scoring

- [ ] Predeclare a dated development/holdout boundary using counts only. Suggested starting policy: reserve the latest 20% of distinct listing dates across tiers and checkpoints. Keep all observations of an IPO together. Leave a future holdout untouched if the available window is too small. Record the policy and hashes before reading holdout performance.
- [ ] In development, use expanding time windows and whole listing-date groups. At each simulated forecast include only training labels available before its decision timestamp. Purge overlapping outcomes. Fit preprocessing, feature selection and calibration inside each training window. Freeze seeds and dependency versions.
- [ ] Start with a trailing median of the last 60 eligible observations, expanding median, existing RidgeCV pipeline and existing q10/q50/q90 boosting. Record which inputs each baseline sees. Compare on identical issues and report missing predictions separately. Keep a pooled model with size as an input as a challenger to the two-tier split. Check both tiers independently.
- [ ] Test feature groups incrementally. Begin with size and upper band, then overall subscriptions, category subscriptions and changes between confirmed checkpoints. Evaluate OFS, published financials, sector, valuation, anchor participation, lagged index returns, volatility and preceding IPO outcomes only with dated source coverage. Drop unavailable groups and log why. Restrict tuning to development and record rejected variants.
- [ ] Fit interval adjustments on earlier out-of-fold residuals only. Measure both width and coverage. If testing probability of a positive gain, define success as strictly above zero, use a calibrated probability model and compare Brier score and reliability against trailing prevalence. A median alone cannot supply a probability.

## 2D · Evaluate and decide

- [ ] For each model, horizon and tier report eligible, attempted, predicted, settled and missing counts, time range, mean and median absolute error in percentage points, bias (predicted minus actual), three-way sign accuracy, pinball losses, interval coverage and mean width. Reconcile existing positive-versus-nonpositive evaluation with three-way live scoring. Report paired uncertainty using date-block resampling and time-window stability.
- [ ] Record promotion criteria before holdout access. Suggested conservative defaults pending review: at least 50 distinct holdout issues per displayed tier and checkpoint, three development windows, lower MAE than both rolling median and Ridge in a majority of windows and on the holdout, and a paired 95% uncertainty interval favoring the candidate over the strongest baseline. Require measured 75–85% coverage for an advertised 80% interval and width competitive with a predeclared historical interval. Withhold any unsupported output independently. These proposals may leave large issues pending for an extended period.
- [ ] Freeze one candidate and compare once on the holdout. Record the result even on failure. Once examined, that period is development evidence for future iterations. Require new unseen dates for the next confirmatory test. Keep retrospective, prospective and synthetic results separate. Report a withheld decision for missing cutoff evidence regardless of apparent accuracy.

## 2E · Integrate safely

- [ ] Add candidate training and evaluation paths that cannot replace the active file during experiments. Version data hash, source revision, split boundaries, latest training date, checkpoint, features and order, label contract, tier, algorithm, dependencies and calibration. Hash the serialized artifact. Load only trusted local artifacts. Keep the existing compatibility checks and add checkpoint-specific validation.
- [ ] Test promotion and rollback on a copy. Replace an approved artifact atomically after reloading and smoke-testing it. Preserve valid independent tiers when a candidate covers only one. Prevent stale or mismatched checkpoints from being served. A failed candidate must leave the active configuration recoverable.
- [ ] Verify CLI, Streamlit and scheduled jobs agree on the same inputs. Explain unavailable tier, unverified history, missing inputs and incompatible model separately. Show median gain and supported interval with timestamp, cohort and horizon. If showing implied rupees before allotment, name the price assumption. Preserve personal analyses and immutable scheduled records.
- [ ] Update ML techniques with real results, limitations, retraining command and rollback. Keep the previous evaluation clearly dated. Document a monitoring trigger based on new verified observations. Re-evaluate before each replacement.

## Verification and handoff

Run `python -m pytest -q tests/test_outcomes.py tests/test_ml.py tests/test_tracking.py tests/test_pipeline_cli_app.py` and the shared suite. Add targeted regressions for mismatched venue, reused symbol, duplicate issuer, changed price, missing timestamp, late subscription, overlapping listing date, cutoff leakage, malformed artifact and partial tier promotion. Repeat the frozen experiment twice. Compare split IDs, feature values and metrics within documented tolerance.

Deliver a cohort table, candidate-versus-baseline report, reproducible commands, manifest, withheld/promoted decision per output and outstanding collection needs. Ask the owner to review whether Phase 3 should start with observation-only jobs.

## Close the phase

Run the [shared verification steps](README.md#working-agreement) and the phase-specific checks above. Write the following review in this file or the PR. Link durable evidence and redact private data. Leave unfinished items unchecked.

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
