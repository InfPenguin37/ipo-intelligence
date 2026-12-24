# Streamlit deployment

**Planning reference only.** Follow the [Phase 4 approval gate](roadmap/04-hosting.md). Keep deployments observation-only and public forecasts withheld until the [joint ML review](roadmap/02-ml-deferred.md) and separate publication approval.

For a Streamlit Community Cloud deployment, select `src/ipo_intel/app.py` as the entry point and use the root `requirements.txt`. The local environment uses Python 3.12. Set `IPO_ENABLE_SCRAPERS = "0"` in Streamlit secrets to disable live data requests, or leave it unset to allow IPOWatch and Chittorgarh requests. Review upstream terms and request volume for a public app.

A checkout includes the seed data. Leave model provisioning deferred. A deployment without that artifact can still fetch data and assess fundamentals.

Community Cloud runtime storage can reset. Keep external copies of the SQLite history, manual overrides, compatible model and forecast ledger as appropriate. Download and restore forecast records through the app. See [forecast history](FORECAST_HISTORY.md) for outcome updates.
