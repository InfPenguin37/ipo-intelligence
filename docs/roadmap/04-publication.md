# Website publication contract v1

The static reader needs a single UTF-8 file, current.json. The document represents one operational snapshot. See [fictional example](../../tests/fixtures/hosting/publication-v1.json). The release writer and future website must consider each displayed field's sharing permission independently of whether the source allows collection.

| Section | Contract |
| --- | --- |
| Envelope | schema_version 1, kind synthetic, semantic revision_id, as_of and published_at in UTC, currency INR, timezone Asia/Kolkata. An optional next_refresh_at uses an offset-aware instant. |
| freshness | Most recent eligible complete calendar time, most recent eligible attempt and result. Complete, partial, failed or missing. Evaluate archive age against the visiting clock and daily grace ending at 07:30 IST. |
| issues | Canonical stable ID, effective name, visible, bounded lifecycle status, opening/closing/effective listing dates in IST, exchanges, price band INR/share, size INR crore, attribution, schedule and reason codes. Calendar values require a matching permitted dated receipt. |
| issue.financials | Total income, annual PAT and net worth. Each value carries a period, basis, declared unit when known, source, observation instant, availability and carried flag. Do not build cross-period ratios. |
| issue.subscriptions | Overall, QIB, NII and retail. Each field carries a numeric multiple or null, source, observed_at, availability and carried flag. A carried value is older than the latest recorded receipt for the job. During documented sessions consider observations at least 45 minutes old stale. |
| issue.schedule | Approved source, observation time, documented open or null per session and close. |
| issue.milestones | Ordered opening, daily close and final event groups. Latest permitted field revision and original observation, publication and ingestion times. Final and daily can share one event. |
| issue.outcome | Verified, pending or invalid latest, controlled reason, applicable date, benchmark, final issue price, opening, rupee gain and percent, current verification time, opaque revision and the two permissible price receipts. Partial authorized prices can appear while gains remain null. |
| results | Verified, due pending, positive, negative and flat counts. Mean and median gain percentage with separate denominator and verified date range. Compute from permitted applicable settlements. |
| forecasts, accuracy | Withheld, reason ml_deferred, values null. |
| attribution | Only configured controlled fictional labels during Phase 4. Source URL, private text, diagnostics, operator files, research and model details are excluded. |

No caller can add arbitrary nested fields. The reader accepts the explicitly documented optional field while rejecting undocumented keys and incompatible major versions. Treat text as text when rendering in Phase 5. Source policy admits explicit fictional issue IDs and sources with approved categories. Values derived from outcome evidence require permissions for both supplied prices and gain. The operator owns the exact source-to-label mapping and approval evidence for any later real use.

Publication takes a single WAL-consistent snapshot. Writes serialize on the staging filesystem with a private lock and publication watermark. One current file appears in the public directory. One compatible previous document may be stored privately and expires after 24 hours or replacement. Expired bytes become ineligible immediately and are cleaned during a subsequent publish. A stopped machine cannot physically remove its own files. A policy change invalidates prior rollback eligibility. The local reader uses no-store, controlled errors and optional ETag revalidation. Do not add an archive of published snapshots to the website.
