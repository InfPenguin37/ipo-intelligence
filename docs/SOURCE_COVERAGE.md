# Local observation sources

This inventory records collection and verification limits. Public redistribution remains unresolved for upstream material. The Phase 3B tests use synthetic fixtures. Prior live checks are documented in the [continuity log](roadmap/03-continuity.md#source-status-and-remaining-work).

| Source | Data and units | Clock and cadence | Failure handling and limitations |
| --- | --- | --- | --- |
| Chittorgarh structured mainboard report, `webnodejs.chittorgarh.com/cloud/report/data-read/82/…/mainboard/0` | Mainboard issue identity, dates, issue size in crore, price band in rupees | Retrieval time, daily after 07:00 IST. Publication lag unverified | Fail closed on malformed responses. Cached full results survive failures. The existing names-only HTML report at `www.chittorgarh.com/report/ipo-in-india-list-main-board-sme/82/mainboard/` can supply a partial cold start. |
| Chittorgarh issuer detail, `www.chittorgarh.com/ipo/<slug>/<id>/` | Reported income, PAT and net worth in crore, ratios in their normalized units | Retrieval time, discovery and eligible pre-listing refreshes. Publication lag unverified | Previous probe parsed 12 fields for Krishna Buildspace. Missing core fields are retryable. |
| Validated Chittorgarh subscription link from issuer detail | Total, QIB, NII and retail multiples | Retrieval time, 30-minute slots in applicable sessions. Source publication timing unverified | Previous probe parsed all four categories. Raw readings never confirm a close. Missing and zero are distinct. Changes can be corrections. |
| Operator-reviewed exchange notices and [SEBI offer filings](https://www.sebi.gov.in/filings/public-issues.html) | Bidding sessions, upper band in rupees, issue size in crore, optional OFS fraction | Evidence publication and observation timestamps plus local ingestion | Manual import. Missing or conflicting schedules leave decisions unresolved. |
| Operator-reviewed exchange listing evidence | Actual listing date, official opening in rupees and final issue price in rupees | Import when available from listing day onward | Prior NSE sample checks passed. A BSE archive sample was unavailable. No automatic retrieval. Use NSE for dual listings. Use BSE for confirmed BSE-only issues. |
| Market indicators | No approved data feed | Skipped | Keep disabled until source, timestamps and rights are verified. |

Requests use the existing source controls and rate limits. A previously successful probe establishes access and parsing at that time. Full lifecycle validation, current rights and exact publication lag are still open.

The quality report separates completed verified slots from current pending slots and inferred sessions. For supported subscription categories it counts valid, missing and invalid fields. A fully missed slot contributes to every expected category. Last successful readings and the latest completed slot determine freshness. Source grouping uses recorded provenance when available. Historical revisions require dated local evidence. See the [review limitations](roadmap/03B-review-2.md).

A partial calendar response is retained as raw evidence. Historical opportunity reporting uses accepted calendar revisions and keeps a previously accepted listing date through partial refreshes. Proven provider ID contradictions require identity review. Some older observations lack enough metadata to reconstruct accepted calendar history.

Materially different calendar rows survive parsing and cross-period aggregation. Reviewed calendar conflicts are dated. The application displays the last trusted listing with a review warning and pauses dependent work. Check pending cases with `ipo calendar-review` and `ipo identity-review`.

A missing listing date keeps the last known date and its existing evidence status. A disputed listing remains visible during its active schedule even if the next calendar omits it. An IPO with no trusted revision appears after an operator accepts a revision. For duplicate names, select the individual issue in the app. Live collection then uses only its validated Chittorgarh detail URL. A name alone cannot start a live search for those issues. Manual inputs remain available.

## Section 1 calendar and identity changes

The normal store initialization adds two tables. `calendar_sources` records each feed scope, receipt time, completion status, warning and parsed rows. It distinguishes failed scopes from complete empty years. `alias_calendar_holds` keeps disputed source calendar history out of a newly approved canonical identity. The original observations remain intact. These tables start empty on upgrade. Past responses or unsupported dates cannot be reconstructed from missing records. The annual response history consumes additional local disk space.

An identity decision only confirms which IPO the source describes. If the candidate carries a contradictory date, inspect `ipo calendar-review` after `ipo resolve-identity`. Use `ipo resolve-calendar --issue ID --revision retain --source SOURCE --reason REASON` to keep the established date, or supply the evidenced revision hash to accept the new one. Recheck the queue. An unresolved first discovery has no trusted date to retain. The identity review output includes the original and override mappings with timestamps.

At refresh time, provisional names are shown separately and remain ineligible for live retrieval. A direct subscription request also observes any documented bidding close. A conflicting response, a changed source or an expired window during retrieval prevents the reading from being accepted. Finish outstanding writes before starting live retrieval. Tests use simulated responses and SQLite connections. They establish local behavior only.

Before upgrading a working database, keep an independent SQLite backup including committed WAL content through SQLite's backup facility. Rehearse on the copy first. For rollback, stop writers, retain the newer database for reconciliation and open a separate pre-upgrade backup with the matching prior version. Earlier binaries do not enforce the new holds. Never drop the evidence tables to roll back.
