# Listing-open model

Training recomputes `listing_open_gain_pct` from the final issue price and the exchange opening price. Supply `exchanges`, `listing_open_exchange`, `final_issue_price`, `listing_open_price`, `outcome_source` and an ISO timestamp in `outcome_verified_at` together. NSE takes priority for dual listings. BSE qualifies only for BSE-only issues. Both prices, `issue_size_cr` and `price_band_high` must be finite and positive. The upper band is the price feature available before listing. Closing and ambiguous outcomes remain separate.

Each size tier fits three histogram gradient boosting regressors for q10, q50 and q90. The default boundary is ₹5,000 crore. Training requires 60 eligible small IPOs or 25 eligible large IPOs. Inputs are log10 issue size and upper bid price, OFS share, and log1p overall, QIB, NII and retail subscription. Missing features remain NaN and entirely missing columns are excluded from the fit. The RidgeCV comparison uses median imputation, missingness indicators and scaling.

The dashboard and CLI show q50 and estimated q10–q90 when the tier has a compatible model and issue size and upper bid price are known. The deployment can continue collecting data and scoring fundamentals without a model. The loader reads only the model at `data/models/models_gmp_free.joblib` and checks the feature contract, ordered features, target and verified outcome contract. Older artifacts without the outcome contract are excluded. If both tiers lack sufficient verified examples, training leaves the existing file untouched. Use trusted local joblib files.

## Benchmark migration on 24 December 2026

The local audit found 745 opening labels across 746 records. None had the complete evidence needed to verify the new benchmark. Historical prices need source and venue reconciliation before retraining. Synthetic tests check code behavior only. There is no measured performance yet for this benchmark.

## Earlier retrospective evaluation before benchmark verification

The local SQLite snapshot had 746 historical rows and 745 eligible opening labels, from January 2010 through October 2026. Inputs came from the merged Kaggle workbook, InvestorGain tracker and Chittorgarh. Among 698 small and 47 large training rows, 697 and 47 had overall subscription, 606 and 42 had each category subscription, and neither tier had OFS share. Training can take advantage of OFS share only when it is available historically.

The expanding-window evaluation trains on earlier listing dates and groups same-day listings. It compares the model with each training window's historical median and RidgeCV.

| Tier | Test IPOs | q50 MAE | Historical median MAE | Ridge MAE | q10–q90 coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Small | 636 | 14.55 pp | 20.05 pp | 16.32 pp | 63.1% |
| Large | 22 | 13.15 pp | 15.37 pp | 11.39 pp | 77.3% |

The large result rests on 22 test IPOs and its Ridge comparison had lower error. The small-tier range materially undercovered. Historical subscriptions lack a consistent observation cutoff, which limits what the results say about forecasts made during bidding. There is no independent final holdout or live accuracy measurement in this evaluation.

The retired model's documented October 2026 results used different inputs and a different cohort. They are historical context only. See [ML plan](ML_PLAN.md) for proposed validation.
