# Listing-open model improvement plan

**Deferred.** These experiments require a [joint ML restart with Joy](roadmap/02-ml-deferred.md). Follow the [roadmap](roadmap/README.md) for observation-only work.

These are proposed experiments. Current methods and results are in [ML techniques](ML_TECHNIQUES.md).

1. Record subscription and issue terms at a fixed, declared prediction cutoff. Verify and deduplicate opening labels and track feature timestamps, revisions, source coverage and missingness.
2. Freeze a dataset and a later holdout. Within development data, use expanding chronological windows with same-date groups. Compare identical rows against a rolling median, regularized regression and the current quantile models. Report cohort sizes, MAE, bias, sign accuracy, pinball loss, coverage and width by tier and time horizon.
3. Test whether subscription categories, available OFS share or market-regime features improve the baselines. Check complexity in the small large-issue cohort and evaluate a time-ordered interval calibration before claiming nominal coverage.
4. Set promotion criteria before inspecting the holdout and require adequate sample size and stable gains. Version data, cutoff and model together. Collect verified outcomes from the ledger to monitor missingness, error and coverage after release.
