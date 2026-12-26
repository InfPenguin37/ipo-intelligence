# IPO Intelligence

A local research tool for Indian IPOs. It combines issue terms, reported subscriptions and financial data with seed values and manual overrides. The CLI and Streamlit dashboard show sources and retrieval timestamps, a listing-open forecast when a compatible model is available, and a separate fundamentals assessment over 1–3 years.

See the [phase-by-phase roadmap](docs/roadmap/README.md) for implementation checklists, review criteria and the agent handoff prompt.

## Setup

```bash
make setup
conda activate ipo-intel
make test
```

The Conda environment uses Python 3.12. A compatible Python environment can also install from `requirements.txt`.

## Run an analysis

```bash
ipo run jio --no-scrape
ipo run jio --set sub_retail=2.4 --save
ipo watch "Jio Platforms" --every 120
ipo app
```

The CLI and dashboard fetch public IPO data by default. Use `--no-scrape`, uncheck **Fetch live data**, or set `IPO_ENABLE_SCRAPERS=0` to disable it. Chittorgarh provides the schedule, terms, subscriptions and financials. IPOWatch overview pages provide additional debt-repayment and peer context. An explicit `--screener-url` pointing at a company page adds Screener fundamentals to CLI runs. Fetch failures become warnings. Conflicting debt-repayment figures are excluded from scoring pending verification.

Live values take precedence over seed values. Saved manual overrides supersede both, and explicit overrides take highest priority. `ipo probe <url>` helps inspect an HTML source. Fetchers respect robots.txt and cache raw responses under `data/raw/`. Check upstream terms before enabling public use.

## Track mainboard IPOs locally

Run `ipo refresh-calendar` daily and `ipo refresh-subscriptions` every 30 minutes during bidding. Streamlit shows the schedule source and freshness and keeps a manual search option during outages. These commands use local SQLite. No scheduler or cloud service is provisioned.

Use `ipo observation-quality` for local collection coverage and `ipo identity-review` for unresolved calendar matches. The [operating guide](docs/FORECAST_HISTORY.md) covers dated reports, reviewed corrections and backup.

Listing gain per share equals the NSE listing open minus the final issue price. Use BSE only for BSE-only listings. Percentage gain divides the difference by the final issue price and multiplies by 100. The upper bid price is a forecast input only. See [forecast history](docs/FORECAST_HISTORY.md) for checkpoint confirmation, verified outcomes and evaluation.

## Train a local listing-open model

**Deferred reference only.** Leave the following history and training commands for the [joint ML workstream](docs/roadmap/02-ml-deferred.md). The [current handoff](docs/roadmap/03-continuity.md) covers observation collection.

```bash
ipo collect-history --from-year 2015
ipo import-csv my_history.csv
ipo import-excel my_history.xlsx
ipo import-investorgain-csv my_tracker_export.csv
ipo train
```

The Chittorgarh tracker supplies historical outcomes, including some with an ambiguous definition. Training recomputes opening gains from verified prices and requires positive issue size and upper bid price. See [required evidence](docs/ML_TECHNIQUES.md). The Kaggle workbook and InvestorGain tracker importers retain opening and closing outcomes separately and merge matching issues while filling missing values. Untyped `listing_gain_pct` is retained as history. For CSV import, supply `name` and at least one of those two gain fields.

When at least one tier qualifies, training saves `data/models/models_gmp_free.joblib` and prints tier coverage and walk-forward results. Fresh clones can collect data and assess fundamentals immediately. Listing forecasts require local training data or a compatible, trusted local model. See [ML techniques](docs/ML_TECHNIQUES.md) for validation and limitations and [forecast history](docs/FORECAST_HISTORY.md) for outcome tracking.

## Migration

GMP collection, overrides, forecast features and the old heuristic and backtest were retired. Old local model files are ignored and the bundled model was removed. Existing SQLite tables and values, snapshots, cached responses and manual files remain on disk. Retired fields are ignored during collection and training. Existing forecast rows and their original data remain in local ledgers. New forecasts and active CSV exports use the current fields.

See [deployment notes](docs/DEPLOYMENT.md) for hosting and [the ML plan](docs/ML_PLAN.md) for future evaluation work.

For the current rollout order, review gates and evidence limitations, see the [project roadmap](docs/roadmap/README.md). The [forecast history guide](docs/FORECAST_HISTORY.md) describes official evaluation eligibility and SQLite rollback.
