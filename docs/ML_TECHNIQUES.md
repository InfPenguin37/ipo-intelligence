# Listing-open model

The target is `listing_open_gain_pct`, the percentage change between the offer price and the verified opening price. Closing and ambiguous gain fields are retained separately. Training requires a finite opening label and positive issue size and offer price.

Each size tier fits three histogram gradient boosting regressors for q10, q50 and q90. The default boundary is ₹5,000 crore. Training requires 60 eligible small IPOs or 25 eligible large IPOs. Inputs are log10 issue size and offer price, OFS share, and log1p overall, QIB, NII and retail subscription. Missing features remain NaN and entirely missing columns are excluded from the fit. The RidgeCV comparison uses median imputation, missingness indicators and scaling.

The dashboard and CLI show q50 and estimated q10–q90 when the tier has a compatible model and issue size and offer price are known. The deployment can continue collecting data and scoring fundamentals without a model. The loader reads only the model at `data/models/models_gmp_free.joblib` and checks the feature contract, ordered features and target. Use trusted local joblib files.

## Local retrospective evaluation

The local SQLite snapshot had 746 historical rows and 745 eligible opening labels, from January 2010 through October 2026. Inputs came from the merged Kaggle workbook, InvestorGain tracker and Chittorgarh. Among 698 small and 47 large training rows, 697 and 47 had overall subscription, 606 and 42 had each category subscription, and neither tier had OFS share. Training can take advantage of OFS share only when it is available historically.

The expanding-window evaluation trains on earlier listing dates and groups same-day listings. It compares the model with each training window's historical median and RidgeCV.

| Tier | Test IPOs | q50 MAE | Historical median MAE | Ridge MAE | q10–q90 coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Small | 636 | 14.55 pp | 20.05 pp | 16.32 pp | 63.1% |
| Large | 22 | 13.15 pp | 15.37 pp | 11.39 pp | 77.3% |

The large result rests on 22 test IPOs and its Ridge comparison had lower error. The small-tier range materially undercovered. Historical subscriptions lack a consistent observation cutoff, which limits what the results say about forecasts made during bidding. There is no independent final holdout or live accuracy measurement in this evaluation.

The retired model's documented October 2026 results used different inputs and a different cohort. They are historical context only. See [ML plan](ML_PLAN.md) for proposed validation.
