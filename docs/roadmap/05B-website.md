# Phase 5B · Build the local React website

**B0 preparation · 31 December 2026.** Joy accepted Phase 4 and [approved the 5A design at 8a63979](05A-review.md#design-decision). Preserve the IPO Intelligence wordmark and keep the adjacent mark replaceable. The [tooling proposal](05B-tooling.md) is awaiting a decision. Confirm implementation scope before coding. An implementation assignment alone does not approve downloading tools or installing packages. Keep the [product contract and scenario catalogue](05-website.md), [verification matrix](05C-verification.md), [continuity](05-continuity.md) and [register](05-acceptance.md) together.

## B0 · Freeze the baseline and request the tooling decision

- Record the approved prototype revision, screenshots, any accepted deviations and branch ancestry. Verify the Phase 4 contracts and rerun the shared baseline. List any changed assumptions before modifying application code.
- Use a standalone `web/` package. Compile React and strict TypeScript to static HTML, CSS and JavaScript using Vite. No server rendering, runtime Node service, database client, router package, UI framework, CDN, chart library or external font. Keep the prototype independent. Reuse approved visual tokens and layouts without importing its data, toolbar or scripts.
- On this machine the planning check found Node 24, Chrome, Safari and a tool-provided Playwright module. npm, tsc and a project frontend toolchain were absent from PATH or the repository. A bundled automation runtime is not a portable project dependency. Recheck at assignment time.
- Before installation prepare a small decision table with exact proposed versions, official package sources, React peer compatibility, Node engine, licence, integrity/lockfile procedure, intended scripts and download or lifecycle side effects. Choose a mutually compatible stable release set on an available supported Node LTS. Pin exact versions and package manager once approved. No unpinned scaffolding.
- Request the following set together. Runtime bundles contain `react`, `react-dom` and `zod` for strict runtime shape checking. Development tools are `typescript`, `@types/react`, `@types/react-dom`, `@types/node`, `vite`, `@vitejs/plugin-react`, `vitest`, `@playwright/test` and `@axe-core/playwright`. Include npm and a supported Node provision only if missing. Use installed Chrome where compatible. Additional browser binaries require explicit approval too.
- **Pause before the first install, download or registry operation requiring permission.** No npx, global changes, automatic browser downloads, external services, package installation, credentials or environment edits without specific authority. Record the approval scope. Finish independent design inventory, test vectors and interface mapping if tooling is blocked. Do not silently change stacks or claim a successful build.

**Exit** — The accepted design and environment decision are recorded. The stack is static and recoverable. Use the existing Python Conda environment separately.

## B1 · Define repository boundaries and local preview

Set up `web/src/` for application code, separate test and scenario directories outside the served tree, and ignored output `web/dist/`. Commit the approved manifest and npm lockfile. Exclude node_modules, browser profiles, screenshots with private paths, traces and build output. Review ignore rules carefully because Python already ignores some build directories. Public assets must be intentional, local and licensed.

| Boundary | Responsibility |
| --- | --- |
| Phase 4 publisher | Produce one permitted current.json from a consistent snapshot. It owns evidence selection, source rights, venue, arithmetic, revisions and summaries. No browser access to the writer. |
| Same-origin preview | Serve only `/`, `/index.html`, the approved assets in the build manifest and `/current.json`. Delegate the data response to the existing Phase 4 reader. Do not expose a general filesystem tree. |
| Browser transport | Retrieve one validated document and its byte identity, handle loading and failures, and replace the entire active revision atomically. |
| Domain adapter | Normalize v1 and v2 into immutable view data, distinguish nullability and time semantics, and provide tested pure selectors and formatters. |
| React | Render accessible screens, navigation and ephemeral user controls. Display the published values and provenance without exposing raw data or recomputing financial outcomes. |

Implement a test and operator preview command under `scripts/preview_phase5.py` for the later functional pass. Use the standard library and existing Python reader. Bind loopback only. Accept explicit `--dist`, `--publication` and `--port` arguments. No environment fallback to a real IPO home. Resolve and verify paths and reject symlinks, traversal, private roots, directory listing, unapproved files and unsupported methods. Do not blindly serve Vite's development root. Do not publish source maps, logs, test assets, a fixture directory or Vite's manifest. Derive the asset allowlist from the clean build. Ensure the single data filename remains outside dist and is selected by the operator only. Never use a visitor-provided path.

Use GET and HEAD, including existing no-store and ETag behavior on data. The reader must invoke strict Python validation before any body or 304. Keep JSON errors generic. No CORS wildcard or proxy to upstream hosts. Use self-only scripts, styles and connections, no framing, no objects, no external forms, no referrer, nosniff and local preview noindex. Keep all navigation inside the hash. Verify that requests for private or encoded paths and POST cannot access files or start a job.

Provide package scripts for `typecheck`, `test` (non-watch unit suite), `build` (strict typecheck plus real static build) and `test:e2e` (browser journeys against the built files and isolated preview, including accessibility). No prebuild step may run a collector. Changing current.json must not require a UI rebuild. A static application can eventually use a different approved delivery platform. Re-certify that platform separately in Phase 6.

## B2 · Implement and test the publication boundary before pages

1. Treat network input as unknown. Support exactly schema versions 1 and 2 with their [declared fields](04-publication.md). Create strict nested schemas and infer TypeScript types from them. Normalize supported versions only after validation. Preserve the optional next refresh field. V1 must not acquire invented activation or per-field calendar receipts.
2. Require the synthetic marker, INR, Asia/Kolkata, controlled attribution, unique canonical IDs, finite values, supported units, valid ISO dates and offset-bearing instants. Require the exact withheld forecast and accuracy state. Test unknown keys at depth, unsupported versions, inconsistent nulls, future activation, invalid state, empty and malformed responses. Never cast a response to a trusted type.
3. Keep Python as the authoritative duplicate-key, semantic digest, benchmark, chronology, arithmetic and aggregate validator. JavaScript JSON parsing alone cannot detect duplicate keys. Send all integrated negative cases through the real reader including conditional requests. At the browser boundary require a same-origin JSON response, strict UTF-8 decoding and the reader's matching quoted SHA-256 ETag over the exact bytes using Web Crypto on localhost. Reject mismatches before display. Do not reserialize JavaScript numbers to reproduce the Python digest. An ETag alone cannot establish authenticity. Future static delivery must prove equivalent validation and byte identity before use.
4. Reject unverified paths, raw input URLs and redirects. Render approved strings as text. Never interpolate provider text as HTML, CSS, links, file paths, code, log output or metadata. A malformed document is unavailable in full. Do not display a plausible subset from a broken response.
5. Keep one active document, one request generation and one immutable index by issue ID. Store controls separately. Resolve a page against the active ID at render time. Memoized data must account for publication replacement even when revision_id stays the same. Never retain prior issuer fields in component state.
6. Use both repository fixtures unchanged. Generate larger functional test documents in temporary roots using existing fictional helpers and the validated Phase 4 projection. Generate comparison outputs from the Python inspector and summary on that same file and clock. If a state requires a handcrafted valid fixture, pass it through the same Python validator and label it. Invalid examples are test-only mutations.

**Exit** — Both contracts and malformed inputs have permanent tests. A same-ID replacement can remove a field. A new snapshot cannot inherit a previous issuer's values.

## B3 · Navigation and list state

Use one hash-based router built on browser URL APIs so static hosts need no deep-link rewrite. Support these routes on a single entry document.

| URL fragment | Behavior |
| --- | --- |
| `#/` | Home. Empty fragment resolves here. |
| `#/open` | Open offers with optional closing, size, search, sort and page state |
| `#/upcoming` | Upcoming and schedule exceptions with optional search, group, size, sort and page |
| `#/ipo/fictional%3A1` | One exact encoded canonical ID. Decode once, validate and resolve against this document. |
| `#/results` | Overall results plus filtered history. Example `#/results?outcome=loss&from=2026-01-01&sort=date&dir=desc&page=2` |
| `#/methodology` | Methods and glossary. Allow `?topic=benchmark`, `freshness`, `coverage` or `forecasts`. |

- Use fragment query keys only. Parse with an allowlist per route. Drop unknown or duplicate keys consistently, normalize invalid enum values and omit defaults from canonical links. Treat malformed escapes as unavailable navigation. Never accept an external redirect. Unknown screen or ID gets a recovery page, with Home and Search links.
- `q` is plain text, trimmed and bounded to 100 characters, matched case-insensitively against name and exact public ID after whitespace normalization. No regex or remote suggestions. Provide native search labels, clear action and results count. Use replacement history for intermediate edits, push explicit navigation and restore filters, page, focus and scroll on Back. Keep search private to the fragment.
- Open filters use `closing=today` and optional `minCr` and `maxCr` in ₹ crore. No model tier filter, since tiers are unpublished. Upcoming uses `group=dated|awaiting|closed|paused|withdrawn`, with all sections shown by default. Apply size filters to known sizes only when active. Show an inline explanation for reversed bounds and keep the last valid results.
- Results use inclusive ISO `from` and `to` IST listing dates, and `outcome=verified|gain|loss|flat|pending`, default all applicable. Gain, loss and flat filter verified rows by signed rupees. Neither undefined percentage nor absent opening is zero. Use the published denominator and coverage period for the whole-file summary. Show a separate filtered count. Do not calculate filtered aggregate returns.
- Default ordering follows the screen contract. Allow name, opens, closes, issue size, overall, retail, QIB and NII sorts where present. Results additionally support listing date descending by default, name, issue price, opening price, ₹ gain and gain %. One sort key and `dir=asc|desc`. Null always last in either direction. Break ties deterministically by canonical ID. Sort numbers before formatting. Keep secondary schedule groups separate.
- Use 20 rows per page per primary list. Keep exception groups reachable when the dated list is empty. Reset to page one on filter or sort changes and clamp on snapshot changes. Invalid deep-linked ranges explain the reset. Keep a clear-all control and matching count. Show only one interactive version of each responsive control.

**Exit** — Refresh, forward, back, bookmark, duplicate names, amendment, expired ID, search returning zero and filter reset all work against one snapshot without new network activity.

## B4 · Time, freshness and replacement

Keep UTC instants and date-only business dates distinct. Use an injectable clock and the Asia/Kolkata zone. Compare at the precision supplied, including sub-millisecond cutoff boundaries where relevant. Preserve exact timestamp text for details. Never parse naive instants as local time. Match `publication_io.inspect` using shared test vectors. Do not use an ML, collector or database import to calculate browser freshness.

- On initial load request same-origin `/current.json` with no-store, no credentials, no redirect and a 10-second timeout. Provide a clearly labelled “Check for updates” button that only requests the already-published file. Coalesce concurrent clicks. Revalidate once when restoring a page from the back-forward cache or returning to a hidden tab after at least 30 minutes. No network polling, timers that wake a collector or implicit refresh on navigation.
- Update relative descriptions at clock boundaries and on visibility return using local time only. Recompute at the next relevant midnight, 07:30 grace, documented open, close or staleness threshold. Before 07:30 evaluate the previous day's 07:00 complete-fetch boundary. At and after 07:30 use today's 07:00. Partial and overdue may both apply. A documented session includes its opening instant and excludes its close. Unknown start never authorizes an active-session claim.
- Abort obsolete loads or ignore their completion by request generation, including old errors after a successful retry. Show the active route only against one accepted document. Allow a deliberate rollback with an older data cutoff and newer activation. V2 activation cannot move backwards within the session. Do not order opaque hashes or infer recency from the as-of clock alone. Use the trusted reader for v1 and label activation unverified.
- An ordinary issuer or filter change uses the in-memory snapshot. Clear any selected detail immediately when the ID changes. Never send the query, issuer, filters or navigation to the server. Re-evaluate membership after replacement and preserve a still-valid selection.

| Condition | Required behavior |
| --- | --- |
| First load, no snapshot | Stable layout with status text, bounded wait, no invented empty market or zero results |
| Confirmed 200 | Validate before an atomic swap. Clear stale warnings only where evidence supports it. Announce the change without stealing focus. |
| Matching 304 | Reuse only the already validated matching in-memory bytes. Keep original observation and publication times. Unknown or mismatched tag means unavailable. |
| Network offline or timeout, no response | Keep the last accepted in-memory snapshot in that tab, visibly dated and marked offline. On cold load show unavailable. Offer one manual retry. |
| Explicit denial, 404, 503, malformed payload, unsupported schema, invalid identity, future activation or any other untrusted HTTP response | Clear the document and issuer references, do not display even previously valid fields, and show unavailable with retry. A 503 can mean rights were withdrawn. Never treat it as proof of an ordinary network outage. |
| Valid snapshot omitting an issuer or field | Remove old content immediately including hidden panels and accessible descriptions. Do not revive older values on Back. |

Keep only the current snapshot in memory. No localStorage, IndexedDB, persistent JSON cache, service worker, downloaded archive, embedded sample fallback or body logging. Do not retain snapshots in history.state. Revalidation of a restored browser page must happen before re-exposing a potentially withdrawn snapshot. Record the residual limit that a disconnected visitor cannot learn about a later withdrawal until reconnecting. A real-host rights and cache review is mandatory before launch.

## B5 · Build and verify one reader journey at a time

1. Shared shell, skip link, titles, focus management, menu, disclosure patterns, snapshot timestamp, warning and retry. Render Home from a valid publication before building dense tables. Verify busy, empty, partial and unavailable cases.
2. Open and Upcoming lists, responsive comparison rows, sorting, filtering, pagination and named issuer links. Test with keyboard and narrow widths. Closing-today priority is the initial order, explicit sorting can change it.
3. Detail with key dates, actual result or pending explanation, demand, milestones, financial context, explicit forecast panel and permitted sources. Implement the same unavailable and carried labels in every layout. Test switching companies and a published correction.
4. Listing results with the immutable overall summary, searchable and filterable history, per-share arithmetic explanation and dedicated forecast accuracy area. Test all signs, nulls, eligibility and date boundaries. Ensure a detail link returns to the right result row.
5. Methodology with real explanations for every label including the limits of available history. Add links from relevant states and confirm an understandable path back to Home. A failed JSON request must still allow methodology and navigation.

For each slice compare to the approved prototype at matched clock and width. Record intentional differences. Fix accidental deviations. Never solve a missing public field by reaching into private storage or expanding the contract unilaterally.

## B6 · Review the build and hand off

Run the [5C command set](05C-verification.md) for all available checks. Inspect the built asset list and strings, including lazy chunks. Confirm no prototype launcher, synthetic issuer dataset, real personal data, private source, fixture URLs or approval toggles are embedded. The permanent sample disclosure belongs to the approved synthetic mode. The document stays external.

Commit logical steps with updated register and continuity. Record exact dependency versions, runtime, clean build hash list, browser launch instructions, known differences and unresolved evidence. If the assignment covers 5B only, stop at this checkpoint. Otherwise proceed to 5C without waiting for a routine confirmation. Never deploy or start Phase 6.
