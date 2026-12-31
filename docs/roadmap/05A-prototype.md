# Phase 5A · Design the IPO website and stop for Joy

**A0–A8 complete. [A16 accepted at 8a63979](05A-review.md#design-decision).** Original assignment follows. After the further Phase 4 review, local acceptance and Joy's separate assignment, deliver one clickable, polished, fictional prototype. Read the [phase brief](05-website.md), [continuity](05-continuity.md) and [acceptance register](05-acceptance.md) first. Complete A0–A8 in order. Do not build the functional site, connect the publisher or start 5B.

## A0 · Confirm the starting point

1. Follow the branch and isolation instructions in continuity. Read the owner rules and v1/v2 contracts. Inspect the fixtures and the current Python selectors. Read the Streamlit interface as a private workflow reference without launching it against a real home.
2. Record baseline SHA, OS, browser, available tools and test result. Check the actual tested merge ancestry. Save any as-yet-uncommitted plan changes separately from prototype work.
3. Use a dedicated prototype folder under `design/phase-5/`. Write dependency-free HTML, CSS and browser JavaScript with an index.html entry. Keep all files self-contained, with only local assets and no external requests. Serve only that folder on loopback. Its scripts, scenario controls, clock and sample content must never be a dependency of the eventual public build.
4. Write a short design inventory before styling. For each displayed item list the public property, visible label, format, time basis, no-value treatment, source detail, responsive treatment and user action. Mark anything the contract cannot prove as unavailable. Include every control and its destination or effect. Link the [screen and data rules](05-website.md).

**Exit** — A reviewer can locate a clean baseline, isolated preview directory and complete inventory. No production source, fixtures or operational commands changed.

## A1 · Structure the experience

Create simple annotated mobile and desktop layouts before polishing. Preserve these as a design note. Build one final direction. The low-fidelity step does not require another round of approval.

- Keep the name **IPO Intelligence**. Add a small original geometric mark or use the wordmark by itself. No third-party branding. Use plain English and identify Indian mainboard coverage.
- Primary destinations are Home, Open IPOs, Upcoming and Listing results. Methodology is reachable from the navigation or an accessible menu, the footer and relevant explanations. Issue detail is reached by its name. Show the current destination.
- Desktop uses a horizontal header and constrained page. Phone uses a compact header, an accessible menu and a full-width content column. Keep the visible page title and primary controls available without opening the menu. Do not shrink a desktop table into a phone viewport.
- The first phone screen at 390 × 844 shows the wordmark, sample disclosure, freshness, the main heading and at least one readable open issue on the busy day. A closed menu, promotional banner, hero graphic or oversized summary must not push all IPOs below the fold.
- Map each journey from home to a fact and back. Include returning to the same filtered row, changing issuer, reaching a pending result and finding the benchmark explanation. List actions that must never appear, including apply links, investment recommendations, sign-in, admin refresh, exports and training instructions.

## A2 · Establish a coherent visual system

Use a light financial-publication style with restrained blue navigation, precise alignment and strong typographic hierarchy. Start from these tokens. Adjust only to improve contrast, legibility or hierarchy and record the final values.

| Element | Starting specification |
| --- | --- |
| Page and surface | Warm off-white #F7F8FA and white. Thin rules and whitespace separate sections. Reserve bordered surfaces for important groups. |
| Text | Ink #142236, secondary #48586A. System sans-serif with tabular lining figures. A restrained system serif may be used for the wordmark. Keep issuer names readable without all caps. |
| Controls | Blue #174EA6 on white. Visible underline on text links. Focus outline at least 2 px with offset and contrast against both backgrounds. |
| Numbers | Gain #12643B, loss #AB2936, flat neutral ink, pending or stale #805000. Use text and signs with colour. No unlabeled trend arrows or green treatment for high demand. |
| Scale | Body 16 px, supporting labels at least 14 px, headings roughly 26–36 px. Use relative units, line height near 1.5, no disabled text enlargement. |
| Layout | 4 px spacing base. Start with 16 px phone gutters, 24 px on tablet, 32 px desktop, maximum content width around 1200 px. Adapt near 640 and 1024 px according to content. |
| Interaction | Aim for 44 × 44 CSS px touch areas. Keyboard-visible focus, persistent labels, active sort direction and clear reset. No hover-only facts or distracting motion. |

Build a small component sheet covering navigation, compact issue row, financial facts, outcome calculation, source disclosure, status and freshness labels, sort control, search, pagination, unavailable panels and messages. Check long names and narrow screens before filling out every view. Avoid decorative charts, invented statistics, placeholder paragraphs and repetitive grids of cards.

## A3 · Construct a consistent fictional review day

Use the pinned review clock and scenario catalogue in the [phase brief](05-website.md). Keep an unobtrusive but persistent “Fictional preview” indicator and an exact IST reference time. Store the scenario selector in a clearly separate review toolbar or launcher. Do not make readers switch to a second prototype for mobile.

- Give each fictional company a stable ID, plausible original name, dated events and source labels taken from the approved fictional vocabulary. Keep records and displayed totals consistent across pages. Do not copy current IPOs.
- Drive the screens from a shared small set of example records so changing scenarios affects every page. Do not maintain different values for the same issue in separate screens.
- Prototype the visible effects of interactions using local state. The prototype does not need a transport, operational database, package build system, private credentials, upstream requests or production routing.
- Provide one-click ways for Joy to reach the busy day, empty, delayed, failed and corrected examples. The corrected scenario replaces the current example. No public correction archive, previous price comparison or invented correction badge.
- Use a bounded simulated loading state with an escape route. All visible links, menus, filter, sort and disclosure controls in the review tasks must function. Hide unfinished controls.

## A4 · Make the essential screens clickable

| Screen | Phone treatment | Desktop treatment | Required interaction |
| --- | --- | --- | --- |
| Home | Closing-today rows first, then other open offers, next opening and recent verified gains. Compact dates and last reported demand. | Lead with the open table. Place the next openings and recent gains below it. Show source state in context. | One tap on the first issuer opens the correct detail. View-all links and a no-open path work. |
| Open IPOs | Compact labelled rows, prominent closing date, band, multiple and a sort selector. Other categories accessible without a horizontal page scroll. | Comparable columns, right-aligned numeric values and sortable headings. | Search, change order, inspect missing versus zero and reset. No separate comparison page. |
| Upcoming | Ordered dates with date-pending and paused offers separated. | Dated rows and a separate exception group. | Open an issuer and see an amended date with the same stable identity. |
| Issue detail | Name, status, dates and key current fact first. Show the formula ahead of secondary facts for a settled IPO. Use inline disclosures for evidence. | Spacious summary with a compact timeline, demand and financial tables. Put important result facts before explanatory detail. | Open a source, distinguish carried data from new data, inspect the unavailable forecast panel and switch issuer without retaining old values. |
| Listing results | Compact history, visible gain or reason, easy filter controls and a separate accuracy area. | Align issue price, exchange open, signed ₹ and percentage. Label the summary population and periods. | Find a historical issuer, inspect a pending result, distinguish flat from missing and open the calculation. |
| Methodology | Short anchored explanations, common abbreviations expanded and a worked example. | Same content with a local contents list. | Follow the formula link and return to the originating detail or list. |

Use the same sample facts and labels on both form factors. Do not rely on an animation or tooltip to communicate an outcome. Offer a readable table for milestones even if a visual timeline accompanies it.

## A5 · Design for incomplete and changing information

- A complete empty calendar says what is known. An unavailable calendar explains that the list cannot be confirmed. A partial calendar may show some issues, but cannot claim complete coverage. A filter with no matches offers a reset.
- A dated, stale publication shows its actual time, what might be outdated and the last reported facts. Never put a live dot next to stale or synthetic information. If the date has passed, remove relative references to “today” that imply a current confirmation.
- Show missing subscription, true zero, decrease, carried value, stale value, unknown session and documented final close. A day with no captured close is a gap. Never interpolate it.
- Display an issue whose reported financial figures span periods and a missing unit. Explain the periods. Do not manufacture ratios, trends or a common reporting period.
- Show positive, negative, flat, undefined percentage and pending outcomes. Keep the NSE open pending in the dual-exchange example even when there is a BSE price privately. Never display a private price.
- Reserve “Listing gain forecast” on every detail and “Forecast accuracy” on results. Use the approved unavailable wording. Do not show sample projections, empty score graphics, a zero estimate, a probability, a rating, a call to train a model or a countdown.
- Include the narrowest layout, a long name, two similarly named offers, unavailable issuer, search reset, interrupted navigation and recovery to the right issuer.

## A6 · Perform a design walkthrough

Record starting scenario, actions, expected end state, actual result, defect, revision and retest for each task. Developer walkthroughs are useful evidence. Only describe an observation as a user test if a person actually completed it.

| Task | Success evidence |
| --- | --- |
| Find an open issue | A closing-today issue can be found immediately on the busy home screen. One issuer activation reaches its detail. |
| Find the next opportunity | From the no-open state a reader can identify the next announced opening without confusing it with a listing. |
| Assess freshness | A reader can find the original time of a carried subscription, its source and the reporting period and retrieval time of a financial figure. |
| Understand missing forecasts | A reader can see why the forecast and accuracy are unavailable and point to a genuine zero subscription and flat opening elsewhere. |
| Verify a listing gain | A reader can explain ₹120 − ₹98 = +₹22 per share on NSE and why a different issuer is still pending. |
| Compare from the list | A reader can sort two issuers, open one and return to the same search and order. |
| Recover from an outage | A reader can distinguish stale from unavailable and can return to a valid view without any upstream action. |

## A7 · Evidence and regression checks

Capture the same approved fictional day at **390 × 844 and 1440 × 900** for Home, Open, Upcoming, open detail, verified detail, Listing results and Methodology. At minimum preserve the six required Home, Detail and Results phone/desktop images. Also capture stale, pending, no-open, long-name and corrected-result states, plus representative 320 px and tablet layouts. Use consistent filenames with scenario, screen and viewport. Inspect the screenshots visually. Fix clipping, focus loss, unreadable spacing and misleading visual emphasis.

Verify keyboard-only navigation, focus return after opening menus, text scaling, contrast, reduced motion, portrait and landscape layouts. Test that the prototype cannot reach any non-loopback address. Keep screenshots free of desktop chrome, credentials and real facts. Include a small review gallery or indexed evidence directory with reproducible capture instructions. Store bulky artifacts outside the site bundle.

Use the [verification guide](05C-verification.md) for the available browser setup and shared Python guard. Functional integration tests belong to 5B and 5C. Mark those as pending.

## A8 · Stop for the design decision

Write the 5A review with the exact prototype SHA, start command, scenario links, screenshots, final tokens, task observations, limitations and required changes. Provide a short two-minute walkthrough for Joy. Update A rows and continuity. Check the diff contains design artifacts, prototype-only tests and roadmap documentation. A checkout of the reviewed SHA must reproduce the prototype.

Request an explicit decision on identity, navigation, open-first hierarchy, issue detail, results and withheld sections, and mobile experience. Record accepted, revise or deferred with date and exact revision. **Stop.** No inference of approval from a successful test, positive comment, branch push or merge. Only the approved design and separate functional assignment unlock 5B.
