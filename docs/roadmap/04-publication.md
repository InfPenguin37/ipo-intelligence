# Website publication contracts

## v1 compatibility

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


## v2 publishing contract

New builds use [fictional v2](../../tests/fixtures/hosting/publication-v2.json). Strict readers retain [v1](../../tests/fixtures/hosting/publication-v1.json). The version in a CLI response describes its command envelope. Inspect the file itself for the publication schema.

| v1 | v2 | Rule |
|---|---|---|
| as_of, published_at | Same plus activated_at | UTC instants in chronological order. Rollback preserves original evidence and records a new activation. A v1 activation is unverified. |
| calendar_source | Retained plus calendar_receipts | Key by name, opening_date, closing_date, listing_date, exchanges, price_band_low, price_band_high, issue_size_cr and source_status when supplied and permitted. Each receipt gives controlled source, observed_at, ingested_at when known and carried. |
| outcome.field_receipts | Same price keys | Carried reflects original evidence including tied retrieval times. Actual listing context takes precedence over prospective dates. |
| milestones | Same event grouping | Resolve eligible values by observed time and persistent capture order before checking rights. Recompute roles from remaining applicable evidence. |
| revision_id | Semantic digest for v2 | Receipt changes count even for identical numbers. Activation, publication time and cutoff alone are excluded. HTTP ETags identify the exact bytes. |
| Other fields | Preserved | Same withholding, units, aggregates and explicitly optional next_refresh_at. |

Example sequence with fictional evidence at 10:00 and 10:05 IST. The final issue price stays ₹98 with its original time and carried flag when only the NSE opening changes from ₹120 to ₹121. The resulting gain changes from ₹22 to ₹23. A restricted latest supplier displaces its older permitted value. A zero final price leaves percentage unavailable.

Use strict UTF-8, unique keys, finite numeric values and the declared shape. Validate before conditional responses. Older readers rejecting v2 must be upgraded before switching formats. A current file newer than a reporting cutoff is unavailable. The reader cannot reconstruct earlier intraday states. Publications over 1,048,576 compressed bytes trigger a partition recommendation in the local rehearsal.

## R0 consistency checks

Both versions retain their existing fields. Validate the entire document before GET, HEAD or an ETag response. An inconsistent document is unavailable, including when its semantic checksum is correct. Previously valid bytes in the reader cannot establish permission to serve an invalid replacement.

- The latest attempt and its result must occur together. Complete coverage must have an attempt at or after that coverage. A latest complete result must match the coverage time. Distinct attempts may share a clock. A later partial response does not extend coverage.
- A verified opening requires listed status. With no verified opening, use the snapshot's IST day for date-derived status. A published source status can explicitly suspend, postpone, withdraw or mark a listing. A v2 override needs a receipt. Visibility remains independent. Check pending explanations against the published listing date, exchange and available prices. Only the publisher can evaluate omitted permissions.
- Session closes must be ordered on distinct IST days. An unknown session start stays unknown. A milestone must match a documented opening, session close or final close, in increasing event order. No field can have been published before the event it purports to describe. A withheld or absent financial value has no period, basis or unit.
- For confirmed subscriptions, fields from one receipt share a capture order even when the database holds separate evidence rows. Match the receipt using the stored event and content digest. A tied observation clock or revision alone cannot establish shared membership. Preserve individual order where receipt evidence is absent. For a price-only correction, a retained explicit exchange keeps its own time and carried flag.

## H43 benchmark requirement

In both versions an exchange list containing NSE requires `listing_open_exchange` to be NSE, including when the opening is pending or the gain is withheld. A missing price does not make an explicitly supplied NSE venue unknown. The reader rejects missing and conflicting selections before serving data or responding to an ETag. A public list containing only BSE can represent confirmed BSE-only evidence or BSE alongside an unrecognized venue omitted from the public list. Retain the publisher's selection in that case. Do not infer a BSE benchmark from the array alone.
