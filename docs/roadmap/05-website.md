# Phase 5 · IPO Intelligence website

**[Prototype approved at 8a63979](05A-review.md#design-decision) · 31 December 2026.** After [Phase 4 PR #6](https://github.com/InfPenguin37/ipo-intelligence/pull/6), Joy accepted the [local corrections](04-followup-review.md#local-acceptance) merged through PR #7. Joy authorized the [scoped tools](05B-tooling.md) for local 5B. The [5B merge review](05B-corrections-review.md#merge-review) found no local blocker. Joy assigned local 5C after PR #9 merged. External previews and deployment remain unapproved.

[Phase 5 accepted on 1 January 2027](05C-review.md#owner-acceptance). The preview specification below is historical. [Current roadmap](README.md).

## 1 · Execution order

| Order | Assignment | Exit and next decision |
| --- | --- | --- |
| R0 | [Review the merged foundation](05-continuity.md#r0--review-only) | Report findings and unresolved risks. Address blockers under a separate assignment. Joy must accept local Phase 4 and separately assign 5A. |
| 5A | [One clickable prototype](05A-prototype.md) | Show Joy phone and desktop journeys, scenario controls and evidence. Stop for design review. Preserve the exact approved SHA. |
| 5B | [React and TypeScript implementation](05B-website.md) | Begin only with approved 5A and a functional assignment. Present the tooling request before installing anything. Produce a reproducible local functional preview with focused tests. |
| 5C | [Verification and handoff](05C-verification.md) | Run after 5B within an explicit 5B–5C assignment, or wait for a separate 5C assignment. Deliver a review packet. Stop before release work. |

Always consult the [master roadmap](README.md), [acceptance register](05-acceptance.md) and [continuity and agent prompts](05-continuity.md). If another prompt says to start all of Phase 5 immediately, respect the current owner gate. Record changes in the same three places. Treat previous review packets as dated evidence.

## 2 · Product decisions

The eventual site is a public, anonymous, read-only guide to Indian mainboard IPOs. Design for a friend checking an offer quickly on a phone and a reader comparing numbers on a larger screen. The initial expectation is roughly ten readers, with 25 concurrent readers under stress and an adverse public traffic case. No account, paid service, payment card, expiring credit or automatic billing. The local product is a fictional rehearsal only.

| Joy's choice | Implementation consequence |
| --- | --- |
| Open offers first | Home leads with closing-today and other open issues, then next announced openings and recent verified gains. |
| Clean financial publication | Light surfaces, editorial hierarchy, understated blue, compact comparison rows and clearly signed gain/loss colours. |
| One polished prototype | Provide a clickable desktop and phone experience with realistic fictional and failure states. Stop for review before the real build. |
| Approved design, provisional mark | Preserve the IPO Intelligence name and approved layout. Keep the adjacent symbol replaceable without changing the wordmark, navigation or accessible name. Revisit it later. |
| Sortable comparison lists | Compare across rows. No selection tray, saved comparison or standalone comparison screen. |
| Current evidence plus searchable history | Past listings means different IPOs with their current public outcome. Keep superseded versions, alternative prices and correction logs private. |
| One Listing results destination | Combine history, search, sorting, inclusive date and outcome filters, an overall summary and a separate forecast accuracy section. |
| Visible withheld sections | Every issue detail reserves a forecast area. Results reserves an accuracy area. All numbers in these areas remain withheld. |
| Static React and TypeScript site | Compile static assets independently of the data. Keep Streamlit private and usable. Explicitly approve tools before installing. |
| Phase 4 merged, further review required | Joy accepted local Phase 4 after review and assigned 5A separately. |

### What stays private or parked

Keep Streamlit, collection commands, actual SQLite stores, operator evidence, personal predictions, credentials, research, manual controls, backups, raw errors, logs and model artifacts out of the public path. Never start Streamlit to serve a public page or expose an operator route. Read the [owner decisions](03B-owner-decisions.md) and [ML pause](02-ml-deferred.md). No forecast computations or mock scores, training, EDA, data cleaning, GMP, recommendations, longer-term holdings, SME expansion, watchlists, alerts, authentication, analytics, ads, payments or broker links. Do not add a new data source just to fill a UI gap.

The [real 3D.2 lifecycle](03D-live.md) can run only under separate authority. It remains mandatory before launch alongside confirmed redistribution rights, target-host affordability, independent backup and [Phase 6](06-release.md). External previews count as publication for this assignment and are excluded.

## 3 · Information architecture and screen contract

All screens use one currently accepted publication. Display sample status and an IST reference time on every data-bearing page, including screenshots. Stable offer ID is the key for links, selection, lists and focus restoration. Display names and dates can change. Do not infer an ID from a name. Use the actual public ID to disambiguate otherwise indistinguishable offers.

| Destination | Required first impression and facts | Interaction and fallback |
| --- | --- | --- |
| Home | “Open mainboard IPOs” with count, closing group first. Name, closes, price band, overall subscription and its time. Next three dated openings, then three most recent verified listings with signed ₹ and %. | First five active rows plus View all if needed. One issuer activation opens detail. Show next opening prominently when empty. Distinguish complete, partial, unavailable and stale. |
| Open IPOs | All eligible open offers. Dates, band, issue size, overall, retail, QIB and NII multiples. | Search, closing-today filter, size range, sort and paginate. Preserve units and as-of times when rows collapse. No ranking by attractiveness. |
| Upcoming | Next announced openings, with opening, closing, expected listing, price band and size when available. | Sort by opening by default. Separate sections for awaiting dates, bidding closed and awaiting listing, postponed, suspended and withdrawn offers. Never turn missing dates into today. |
| IPO detail | Name, status, timeline, source age, supported issue facts, latest demand and retained milestones, financials, outcome or pending reason, reserved forecast area and sources. | Show the most relevant fact first. For settled offers give the calculation before demand. For open offers lead with closing date and subscription. When navigating away clear the prior issuer immediately. Provide a route back to the filtered list. |
| Listing results | Overall verified count and period, due pending count at cutoff, positive/negative/flat counts, mean, median and valid percentage denominator. Then the searchable listing history with current exchange, date, issue price, open, gain and percent. Dedicated forecast accuracy section. | Global summary always labelled “All published results” with period and cutoff. Filtered row count separately labelled. A filtered subset never changes the global totals. Explain the percentage denominator and pending treatment. Avoid a second Listed page. |
| Methodology | Formula and worked example, exchange rule, session and cutoff definitions, source and operator attribution limits, terms, refresh expectations, corrections, gaps and forecast availability. | Explain QIB, NII, PAT, issue size, crore, final price, NSE and dual-listing benchmark, carried and stale. Distinguish an opening result from a forecast and a subscription multiple from a predicted gain. Link back to relevant screens. |

### Discovery, visibility and time

1. Take the lifecycle status and dates directly from the public issue at the publication cutoff. “Open” describes the offer's bidding dates. Only a documented session can establish an active session. No claim that a broker is accepting bids, that an offer can be applied for now, or that a listing happened solely because a date passed.
2. Current discovery uses `visible=true` and published “open” or “closing today” statuses. Group closing today first, then earliest close. Upcoming uses visible “upcoming” rows with announced opening dates. Place unknown or paused entries in the corresponding secondary section. Exclude verified and due results from secondary awaiting-listing rows. A withdrawn record never appears as actionable. An invisible non-result record is absent from active lists. A still-published record can be opened directly with its actual status, without suggesting current availability. A removed ID is unavailable.
3. The authoritative history includes every permitted verified outcome, including issues absent from current discovery. Match due pending to `publication.summarize` at the **snapshot's IST date**. Include non-verified records with an applicable listing date on or before the cutoff except suspended, withdrawn and postponed. Keep other unresolved issues out of due counts. A listing status by itself never proves a gain. The printed summary is the published object. Reconcile list membership to both counts in tests.
4. Separate reader time from publication time. If the reader's IST date is later, label the old list “Open as of [date]” with a conspicuous warning. Show “Closed on [date]” only with evidence of closure, otherwise “Scheduled close [date]”. Never present expired dates as “closing today” or silently promote an old upcoming issue. Keep old counts explicitly as-of. If an opening date has passed, it cannot be the next opening. A missing current calendar means the next opportunity cannot be confirmed. No invented market holidays.
5. A valid replacement is authoritative. An amended date or name changes the relevant row while the ID and URL stay stable. A newer permitted zero or decrease replaces a prior value. If a field is missing or withheld in the new document, never fill it from browser memory. Only the publisher can carry a provable field forward. A new result can revert to pending. No previous values or permanent revision history.
6. `visible` is a discovery property, not a security boundary. Permission filtering must already have happened before any bytes are served. Do not implement an alias lookup without an approved public mapping. A former ID missing from this snapshot gets a neutral unavailable state and a path to search.

### Field, unit and freshness rules

Use [the Phase 4 contract](04-publication.md) and both checked-in examples. Expose no speculative fields such as lot size, minimum investment, prospectus links, industry, direct source URLs, company logos or correction counts. Never manufacture a “revised” label from an opaque ID. Demonstrate amendments by replacing the fictional publication under test.

| Public evidence | Present it as |
| --- | --- |
| Envelope | Distinguish data as-of, publication, activation and actual observation. V1 has no verified activation or calendar field receipts. Show only available times. Never label the visitor's refresh time as a fetch time. |
| Calendar | Latest attempt result and time, last complete time and any overdue flag. Evaluate the daily 07:00 IST refresh with the 07:30 grace boundary. Match the existing inspector even across midnight. A failed attempt and a still-current earlier full fetch can coexist. |
| Issue terms | Separate opens, closes and expected listing. For a verified settlement use actual listing date. Render a one-sided band as its known bound only. Size in ₹ crore. Use controlled source labels and v2 receipt times for each available field. |
| Demand | Overall, retail, QIB and NII shown as multiples, each with its own source, observation and carried status. During a documented session only, 45 minutes old or more is stale. A carried and stale figure needs both labels. A missing session open is unknown. Display “Last reported” outside a session. |
| Milestones | Group by published event with all applicable roles, one row for a combined daily and final close. Distinguish event, source publication, observation and ingestion. Leave missing fields as gaps. No extrapolation, intraday chart, fabricated opening or reliability percentage. |
| Financials | Latest income, profit after tax and net worth with reported period, basis, units, source and observation on each row. Preserve signs. Show incomplete scope. If unit is unknown, do not assign crore or compare numerically. Do not impose the subscription clock or compute ratios across periods. |
| Opening results | Read the selected exchange and supplied verified results. List the actual issue price and opening price in ₹/share with receipt details. Display the verified time. The worked example is ₹120 − ₹98 = +₹22 per share and +22.45%. NSE for NSE or dual listings. BSE only when confirmed BSE-only. No closing price or band substitute. |
| Aggregate results | Positive, negative and flat use the published rupee result. Percentage statistics use percentage_count. With no applicable percentages, show unavailable. A zero issue price permits a ₹ gain with undefined percentage. An actual flat result is ₹0.00 and 0.00% when defined. |
| Source and rights | Show only published attribution, time and supplied scope. “Not reported” for missing evidence, “Not available for publication” for withheld evidence. An unavailable field must not expose the withheld number, evidence, private source or a hint via an accessible label. |

Format en-IN, INR, Indian digit grouping, explicit ₹/share and ₹ crore context, × multiples and % percentages. Use signed gain and loss with a word or accessible label. Round for display only, normally two decimals for prices, multiples and percentages. Suppress negative zero. A tiny nonzero change must remain visibly nonzero using a signed threshold or more precision. Sort by underlying numbers. Format day strings as Indian calendar dates without timezone shifts and instants in Asia/Kolkata with date, time and IST. Treat zero as a number at every layer.

### Proposed unavailable wording for the design review

- Detail heading **Listing gain forecast**. “Unavailable. Forecasts are paused while the method is evaluated. The figures above are reported observations.” Adjust the positional reference if needed.
- Results heading **Forecast accuracy**. “Unavailable. No forecasts are published for comparison. The results here measure actual listing gains.”
- A missing forecast has no number, range, skeleton after loading, chart, score, probability, countdown or estimate of zero. Do not create a forecast column of dashes.
- For pending outcomes translate the reason to reader language. Cover missing NSE or BSE open, final price missing, listing date unknown, listing not due, exchange unconfirmed, unavailable for publication, other pending and invalid latest. For invalid latest say “Verified opening result unavailable”. Show permitted partial facts only. Explain undefined percentage separately from missing result.

## 4 · Shared fictional scenario catalogue

Pin the normal review clock to **10 April 2026, 11:00 IST**. Give the baseline an eligible complete calendar at 07:05 and an example subscription session 10:00–17:00 IST. Use other explicit clocks for boundary tests. Keep all fictional scenarios isolated from production assets. 5A illustrates the reader-facing states. S14 transport, S16 races, S18 privacy probes and S20 load testing belong to 5B–5C. 5B produces valid test publications and 5C checks rendered output. For negative cases corrupt only a disposable copy or intercept the test response.

| ID | Arrange | Reader outcome |
| --- | --- | --- |
| S01 | Two closing today, four other open, four forthcoming including one later in April | Closing group first, total six, view-all works, next three announced openings |
| S02 | Complete calendar with no open offers, then no future announcements | No-open guidance, next known opening or explicit absence |
| S03 | Partial, failed with older full fetch, unavailable first load, complete but stale | Four distinguishable messages. No false claim that zero IPOs exist |
| S04 | Retail 5× at 10:00, QIB 12× replaced by 0× at 10:30, NII −1×, overall missing | Retail carried and stale at 11:00, QIB zero retained, signed NII and missing overall |
| S05 | Same-time later omission of one field, delayed ingestion, then withdrawal of latest field rights | Preserve supplied carry flags. No fallback to an older permitted value |
| S06 | Opening and daily close, missing day, last event both daily close and final | One row per event, dual role visible, gap identifiable |
| S07 | Income FY2026, PAT negative FY2025, net worth missing or unscoped | Dated per-field scope and incomplete state, no invented unit or ratio |
| S08 | NSE dual listing with final ₹98 and opening ₹120, later ₹121 | +₹22 and +22.45%, then +₹23 and +23.47%. Only the active version appears |
| S09 | Confirmed BSE-only ₹100 to ₹94, flat ₹100 to ₹100, zero denominator ₹0 to ₹10 | −₹6 and −6%, flat zero, +₹10 with percentage unavailable |
| S10 | Dual listing awaiting NSE, final price missing, future listing, unknown venue | Correct reasons, no substitute open, due-only pending count |
| S11 | Rename, amended dates, two identical names, a 150-character name, invisible settled offer | Stable links, no identity collision, correct active and historical membership |
| S12 | Awaiting dates, postponed, suspended and withdrawn items | Clear secondary states, no false action or pending count |
| S13 | Midnight IST, New Year, 07:30 calendar grace, session start/end and exact 45 minutes | No date shifts, truthful aging while page stays open |
| S14 | V1, v2, same semantic revision with later activation, valid rollback and revoked publication | Supported contracts, current activation respected, obsolete data removed |
| S15 | More than 20 published results across months, tied sort keys, zeros and missing values | Deterministic pagination, filters, stable navigation and labelled global summary |
| S16 | Malformed or unsupported publication, timeout, offline, response arriving out of order, recovery | Bounded waiting, safe fallback, selected issuer never contaminated |
| S17 | Unknown ID, deep link, reload, back, forward, removed ID, bad URL state | Clear unavailable states and recoverable navigation |
| S18 | Restricted source, private sentinel in forbidden nested data, attempted editor path | No private bytes, operator actions or upstream requests |
| S19 | Forecast and accuracy withheld beside real 0× and 0% | Clearly distinct unavailable panels with no invented model output |
| S20 | 10, 25 and 50 concurrent local clients with repeated navigation | Bounded document requests, no collector trigger, measured local costs |

## 5 · Acceptance

Use the [register](05-acceptance.md) as the single assessment of Phase 5 work. No item begins passed. Record the exact reviewed SHA, evidence and unresolved risks. A prototype is a design decision. A functional preview is a local implementation decision. Neither is public release approval.
