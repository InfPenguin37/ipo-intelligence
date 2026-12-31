# IPO Intelligence · Prototype design notes

## A0 · Inventory before styling

31 December 2026. Fresh local branch phase-5a-prototype from PR #7 merge `56a50a1`. Verified ancestry of `46eaca0` and identical tree to `fc3dd01`. Clean starting tree. macOS 27.0.1 arm64, Conda ipo-intel Python 3.12.15, bundled Node 24.24.0 and Chrome 159.0.8154.113. No package install or production connection. [C0 isolation](05C-verification.md#c0--reproduce-from-a-known-revision) full pytest baseline passed 848 tests in 61.46 s. Strict 3B guard passed.

Read the [screen rules](05-website.md#3--information-architecture-and-screen-contract), [v1 and v2 contract](04-publication.md), both publication fixtures, publication.summarize, publication_io.inspect and the private app.py layout. The prototype uses fictional display records. It does not read the fixtures or run private commands. Use the published status, selection and receipts in the later functional build.

| Public property | Display and time basis | Absence or scope | Compact layout and action |
| --- | --- | --- | --- |
| kind, as_of, published_at, activated_at | Fictional preview, fixed reader clock, snapshot, publication and activation in IST | v1 has no verified activation | Toolbar stays in each view. Expand calendar information for distinct clocks |
| freshness.calendar_attempt_result, calendar_attempt_at, calendar_full_at | Calendar result and last complete retrieval, 07:30 IST grace | Show partial, failed, overdue or unavailable explicitly | Compact disclosure and persistent warning for exceptions |
| issue_id, name, visible, status | Published name and lifecycle at cutoff. Two letters derived from name serve as a reading aid | Stable ID disambiguates duplicates. Hide non-visible offers from discovery. Missing ID gets recovery | Select name for detail. ID keeps a link stable. Wrap long names |
| opening_date, closing_date, listing_date, exchanges | Opens, closes, expected listing or actual verified date, venues. IST calendar days | Unknown dates stay unknown. No inference of settlement | Timeline on detail, compact dates on phone, source disclosure via calendar_receipts or v1 calendar_source |
| price_band_low, price_band_high, issue_size_cr | ₹ per share range, ₹ crore, Indian grouping | Known bound only or Not reported | Compare columns become labelled pairs. Terms source times in detail |
| schedule.sessions, subscriptions.sub_overall, sub_retail, sub_qib, sub_nii | Overall, retail, QIB, NII multiples with source, observed_at and carried. Stale at 45 minutes only in a documented session | Last reported outside a session. Zero stays numeric, missing and withheld use separate words | Overall on Home, all groups in Open and detail. Observation clock on each figure |
| milestones.event_at, roles, fields | Opening, daily close and final. Per-field source, published_at, observed_at, ingested_at | Leave gaps. Combine final and daily at same event | Expand event for all four figures and clocks |
| financials.latest_total_income_cr, latest_annual_pat_cr, latest_net_worth_cr, data_quality | Income, profit after tax, net worth. Each has a period, basis, unit, source and observed_at | Unknown unit stays unknown. Flag incomplete scope | Stack each row on phone, no cross-period calculations |
| outcome.status, reason, listing_open_exchange, final_issue_price, listing_open_price, field_receipts | Benchmark and prices in ₹/share, observed time and source | Show pending explanation and permitted facts. Never switch venues | Calculation before demand for verified issues. Open methodology from the formula |
| listing_open_gain_rupees, listing_open_gain_pct, verified_at | Signed change per share and %, verification time | Flat is zero. Undefined percentage explained independently | Stack signed values on phone. No prior version |
| results.verified, pending, positive, negative, flat, mean_pct, median_pct, percentage_count, start_date, end_date | All published results, period and snapshot cutoff, mean and median with denominator | No applicable percentages means unavailable | Wrap summary on phone. History filters never change overall figures |
| forecasts, accuracy | Separate unavailable sections | No values or estimates | Explanation and methodology only |

Controls use local state. The preview launcher changes scenarios across screens. Brand, primary links, mobile menu and footer navigate. Global search opens matching issues. View all goes to the relevant list. Search, closing filter, size or inclusive listing date range, outcome, sort, previous, next and reset operate on the current list. Name goes to detail. Back restores row, position and filters. Changing issuer replaces the detail. Disclosures reveal evidence. Topic links and return navigation connect methodology. Recovery replaces a failed simulation with a usable fictional view. No apply, advice, login, private refresh, export, training or investment controls.

## A1 · Layouts and journeys

One light financial publication. A dark wordmark and original blue geometric mark anchor a quiet white masthead. A pale separate strip identifies the sample and its fixed time. Use weight, spacing and aligned numbers to guide scanning. Name-derived initials help track a row across views.

```text
Desktop · constrained page                  Phone · one column
Preview · clock         scenario v          Preview + clock        scenario v
Mark / name   destinations   search         Mark / name      search    menu
Open mainboard IPOs (6)   View all          Open mainboard IPOs (6)
Calendar check v                            Calendar check v      View all
Name   Closes   Band   Size   Demand        Initials · Name             >
1–2 closing today              time         Closes     Band       Demand
3–5 by date                                 2–5 · same labels and clocks
Next openings    | Recent results           Next openings
3 dated rows     | 3 signed rows            Recent results
Methodology · scope                         Methodology · scope
```

- Home → first closing offer → overall, terms and reported demand → financials and milestone evidence → forecast availability → Back. Phone stacks the timeline and dates above the tables. In a wide detail, use adjacent terms and demand sections where space permits.
- Home → Open IPOs → search and sort → select a row → Back to its position. Use the same controls above a labelled list on phones. Search in the masthead to switch issuers without carrying over facts.
- No open issues → next opening → Upcoming → announced dates before exceptions. No future dates means an explicit absence. A renamed issuer retains its link.
- Home → Listing results → global population → history controls → pending reason or calculation → benchmark explanation → return. Use compact grouped rows on phones and numerical columns on desktop. Keep accuracy separate below history.
- From any destination the review launcher can change conditions. Failed navigation clears the previous issuer. Retry on a valid fictional day or use Home. The phone menu collapses after selection and returns focus on Escape.

## A6 · Developer walkthrough

From `e68e1ea` with the walkthrough corrections. Used Chrome's headless mode through [the local test driver](../../design/checks/phase5.mjs). The first visual check found wrapped masthead labels, an invisible phone menu glyph and compressed demand cells. The first scenario transition stayed on Busy day. Narrowed style selectors, fixed compact widths and let explicit scenario selection replace the current mode in the link. The driver treats Chrome's embedded data-URL calendar glyph as an in-memory image. All network requests are still confined to loopback. The final [review](05A-review.md) identifies the exact retested tree.

| Task and start | Action | Expected and observed in the passing run |
| --- | --- | --- |
| 1 · S01 Home | Open first issuer, return | Aruna visible in the first phone screen, 8.42× and 10 Apr close on detail, focus back on row. Menu glyph corrected in this pass |
| 2 · S02 No open | Follow next opening, switch to amended then no dates | Neelora opens 13 Apr, same ID becomes 16 Apr. No dates explicitly says none. Initial scenario selection defect corrected and retested |
| 3 · S04–07 | Inspect Aakar, replace demand, revoke, inspect Aruna and switch to Meridian | Carried stale 5× at 10:00, QIB 12× then 0×, NII −1×, hidden retail absent, dated negative PAT, unknown unit and session. Corrected compact cells |
| 4 · S19, S15 | Read forecast, filter flat and undefined, restrict to 10 Apr, search and reset | No projections. Three flat and one undefined. Three rows due or settled on 10 Apr. All-published totals unchanged |
| 5 · S08–10 | Open Pavan, follow formula, return, correct, switch to pending, check Tara | +₹22.00 and +22.45%, then only +₹23.00 and +23.47%, then no gain. Dual listing waits for NSE. BSE-only loss ₹6. One dual-role final close, one gap |
| 6 · S01, S17 | Search a, restrict closing date, sort by size, open Prism, return and paginate | Two results, Prism first. Focus, query and order survive. Range reduces to one. Page two survives reload and history traversal |
| 7 · S03, S16, S17 | Change stale to failed and partial, remove Aruna, invalidate, wait and restore | Older date shown without closing-today language. Partial and failed messages differ. Missing ID clears facts. Loading exits after three seconds. Local recovery reopens Aruna |

No human usability study was conducted. These are developer observations of simulated states.
