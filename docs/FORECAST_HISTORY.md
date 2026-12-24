# Forecast history

The Streamlit app adds one ledger row per analysis that produces a listing-open estimate. Each row contains the model estimates, forecast timing and the forecast inputs with provenance. CLI analyses continue to save snapshots in SQLite.

In **Prediction history**, download the CSV after running an analysis. Once the IPO lists, fill in the actual opening price and, if available, the actual closing price, along with the outcome source and timestamp. Upload the CSV under **Import and update history**. The app matches forecast IDs, updates nonempty outcome fields and calculates gains using the recorded offer price. The ledger is for evaluating forecasts. `ipo train` reads SQLite history separately.

The default path is `research/forecast_ledger.csv`. Set `IPO_FORECAST_LEDGER_PATH` to keep the working ledger elsewhere. Older files can still be restored. Retired columns and original provenance remain on disk for archival use, while downloads expose the active schema. Keep the original CSV if you need to archive all legacy fields. Hosted storage can reset, so download updated forecasts and outcomes regularly.
