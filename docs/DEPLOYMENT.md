# Streamlit deployment

For a Streamlit Community Cloud deployment, select `src/ipo_intel/app.py` as the entry point and use the root `requirements.txt`. The local environment uses Python 3.12. Set `IPO_ENABLE_SCRAPERS = "0"` in Streamlit secrets to disable live data requests, or leave it unset to allow IPOWatch and Chittorgarh requests. Review upstream terms and request volume for a public app.

A checkout includes the seed data. To enable listing forecasts in a deployment, provision a compatible local model trained in a matching Python and library environment. A deployment without that artifact can still fetch data and assess fundamentals.

Community Cloud runtime storage can reset. Keep external copies of the SQLite history, manual overrides, compatible model and forecast ledger as appropriate. Download and restore forecast records through the app. See [forecast history](FORECAST_HISTORY.md) for outcome updates.
