# Local observation sources

This inventory records collection and verification limits. Public redistribution remains unresolved for upstream material. The Phase 3B tests use synthetic fixtures. Prior live checks are documented in the [continuity log](roadmap/03-continuity.md#source-status-and-remaining-work).

| Source | Data and units | Clock and cadence | Failure handling and limitations |
| --- | --- | --- | --- |
| Chittorgarh structured mainboard report, `webnodejs.chittorgarh.com/cloud/report/data-read/82/…/mainboard/0` | Mainboard issue identity, dates, issue size in crore, price band in rupees | Retrieval time, daily after 07:00 IST. Publication lag unverified | Fail closed on malformed responses. Cached full results survive failures. The existing names-only HTML report at `www.chittorgarh.com/report/ipo-in-india-list-main-board-sme/82/mainboard/` can supply a partial cold start. |
| Chittorgarh issuer detail, `www.chittorgarh.com/ipo/<slug>/<id>/` | Reported income, PAT and net worth in crore, ratios in their normalized units | Retrieval time, discovery and eligible pre-listing refreshes. Publication lag unverified | Previous probe parsed 12 fields for Krishna Buildspace. Missing core fields are retryable. |
| Validated Chittorgarh subscription link from issuer detail | Total, QIB, NII and retail multiples | Retrieval time, 30-minute slots in applicable sessions. Source publication timing unverified | Previous probe parsed all four categories. Raw readings never confirm a close. Missing and zero are distinct. Changes can be corrections. |
| Operator-reviewed exchange notices and [SEBI offer filings](https://www.sebi.gov.in/filings/public-issues.html) | Bidding sessions, upper band in rupees, issue size in crore, optional OFS fraction | Evidence publication and observation timestamps plus local ingestion | Manual import. The latest documented schedule controls current collection eligibility. |
| Operator-reviewed exchange listing evidence | Actual listing date, official opening in rupees and final issue price in rupees | Import when available from listing day onward | Prior NSE sample checks passed. A BSE archive sample was unavailable. No automatic retrieval. Use NSE for dual listings. Use BSE for confirmed BSE-only issues. |
| Market indicators | No approved data feed | Skipped | Keep disabled until source, timestamps and rights are verified. |

Requests use the existing source controls and rate limits. A previously successful probe establishes access and parsing at that time. Full lifecycle validation, current rights and exact publication lag are still open.

The [owner decisions](roadmap/03B-owner-decisions.md) govern collection. The latest fetched field wins across sources. Missing fields retain their original source and receipt time. Supplied dates apply immediately on the same offer. A complete calendar can hide absent offers from the active list. A partial calendar retains other offers and applies available fields. A names-only feed can populate the calendar without supplying enough detail for a scheduled issuer request.

The operational report shows actual attempts, successes, errors and supplied fields. Offline gaps remain unobserved. On restart, collection resumes the current eligible work. Subscription values are held in a current field projection plus dated milestones when the publication explicitly supports them. Ordinary source tables do not attest to opening or final figures. Those milestones can be imported from a sourced notice. Older stored observations survive.

The app shows actual field receipt time and source when a value was carried forward. It lists sourced financial periods. Unknown periods remain unknown. Source positions can be different through changes to names and URLs. Distinct same-name offers keep distinct IDs. A selected issuer's detail URL must still meet the approved network format.

Before upgrading a working database, keep an independent SQLite backup including committed WAL content through SQLite's backup facility. Rehearse on the copy first. For rollback, stop writers, retain the newer database for reconciliation and open a separate pre-upgrade backup with the matching prior version. Never drop the evidence tables to roll back.

The [3D operator guide](roadmap/03D-operations.md) describes the offline lifecycle rehearsal and its source limits.
