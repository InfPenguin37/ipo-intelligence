# Phase 5 · Website and user experience

**Observation-only contract while [ML is deferred](02-ml-deferred.md).** Require Phase 4 acceptance and approval to start 5A, then separate design approval before 5B–5C. Prioritize discovery, dates, evidence, financials, subscription freshness and realized opening gains. For all tasks below, prototype forecast comparisons only with clearly fictional fixtures. In public views withhold forecasts, intervals and accuracy claims. Explain unavailability, show coverage and verified listing results, and leave unavailable metrics empty. Never display zero as a substitute or expose personal research. Revisit forecast-specific checks after 2E.

Read the [working agreement](README.md#working-agreement) and the accepted local Phase 4 architecture. Use its allowlisted schema and synthetic fixtures for local previews while [3D.2](03D-live.md) is pending. Visitors should find an IPO, inspect dated evidence and understand its realized opening gain or what is still missing. Keep the Streamlit research workflow usable. External previews and deployment need separate approval. All forecast-specific tasks below are deferred, except tests of withholding, empty states and explicitly fictional design examples.

## 5A · Establish the product contract

- [ ] Confirm audience, supported devices, terminology, visual identity and whether a new frontend is approved. Reuse `src/ipo_intel/app.py`, `report.py`, `tracking.evaluate` and [forecast history](../FORECAST_HISTORY.md) as behavior references. Keep calculations in the tested Python or publication layer.
- [ ] Inventory each field, source, freshness limit, unit, nullable state and navigation action. Make a low-fidelity mobile and desktop flow before implementation. Use the chosen Phase 4 runtime. Keep dependencies and hosting within budget.
- [ ] Build fixtures for a busy bidding day, no open IPOs, unavailable feed, partial subscriptions, missing model, changed date, verified profit, loss, flat result and pending outcome. Use a deterministic clock and clearly fictional sample data. Keep fixtures out of production.

- [ ] Produce six reviewable views at minimum. Show the homepage, IPO details and listing results at phone and desktop sizes. Include withheld forecasts, stale data, a pending open and a corrected settled result. Provide a click-through or annotated navigation flow. Keep any future accuracy designs clearly fictional and separate.
- [ ] Demonstrate five tasks. Find an open issue, identify the next bidding date, check subscription and financial freshness, distinguish an unavailable estimate from zero and verify a listing gain against the exchange open. Record usability issues, revisions and screenshots. Keep prototypes separate from production routing.

## Stop after 5A

Record the prototype location and preview instructions. Check all six views and five tasks. Obtain explicit approval of visual identity, navigation, homepage, issue detail, withheld state, results and mobile experience. Copy the review template below. Stop before frontend implementation. Preserve the accepted design revision so changes can be compared or rolled back.

## 5B · Implement in usable slices

Begin 5B only with recorded 5A approval. Show a conditional mean only when independently approved, with a label distinct from the median. Keep operator actions in Streamlit. For the public frontend use versioned, permitted data from Phase 4.

| Screen | Required behavior | Acceptance example |
| --- | --- | --- |
| Home | Open and closing-today issues first, upcoming dates, latest settled outcomes, source status | Visitor reaches an issue in one action |
| Open IPOs | Search and compare dates, band, size, category subscriptions and eligible forecast | Missing values remain distinct from 0× and 0% |
| Upcoming | Chronological dates with unknown, revised and postponed states | Moving an issue updates its state without breaking its URL |
| IPO detail | Issue facts, timeline, subscriptions by checkpoint, prediction and sources, permitted financial context | Selecting another issuer clears the prior issuer's values |
| Listed | Actual exchange, issue price, open, ₹ gain per share, gain %, matched forecast and error | Dual listing uses NSE and a pending open stays pending |
| Listing results | Realized outcomes, pending counts, benchmark and effective dates. Accuracy withheld | A visitor can identify a flat listing, distinguish a pending result and see why forecast accuracy is unavailable |
| Methodology | Benchmark formula, cutoff definitions, evidence, limitations, corrections and data age | Reader can distinguish retrospective evidence from live results |

- [ ] Establish stable URLs using canonical IDs. Support direct links, refresh, browser back, filters in URL state, pagination and renamed issuers. Validate an unknown ID and a superseded date. Keep pages navigable with zero data.
- [ ] Implement a small shared set of controls for status, source timestamps, rupees, crore, multiples, percentages and percentage points. Use consistent Indian formatting and IST dates. Render signed changes, text labels and symbols alongside color.
- [ ] On detail pages lead with issue status, evidence freshness and key dates. Prioritize supported listing gains, source times and revisions. Only after forecast-specific approvals may the interface surface estimates, uncertainty or probability. Never treat a band endpoint as the final issue price.
- [ ] Show latest subscription values and retained sourced milestones with times, visible gaps and an accessible table. Never build a permanent intraday series. Show revised opening results and source attribution. Forecast comparisons remain deferred.
- [ ] Derive realized results from one published revision. Keep pending issues separate. Forecast error, interval and cohort reporting remain deferred. Exclude personal or experimental forecasts.
- [ ] On missing forecasts explain the reason in visitor language and show available facts. Keep operator-only training instructions, personal CSV uploads and database controls out of public views. Handle stale data with actual time and source state. Page loads must avoid triggering upstream scraping.

## 5C · Verify and hand off

- [ ] Test the full journey at phone, tablet and desktop widths, including 320 px and 200% zoom. Inspect long company names, narrow date columns, negative values, missing fields, touch targets and overflow. Check keyboard focus, labels, contrast, reduced motion, chart alternatives and screen-reader order.
- [ ] Exercise loading, aborted requests, wrong schema, timeout, empty, partial and offline states. Confirm a slow prior response cannot replace the selected issuer. Inspect public network responses for private data.
- [ ] Compare rendered numbers against the Phase 4 payload and the CLI on the same revision. Test cross-year issues, late corrections, tier filters, duplicate names and timezone boundaries. Run frontend tests, type checks, production build, browser journeys and the shared Python suite. Record exact commands for the approved stack.
- [ ] Target WCAG 2.2 AA. Test all primary journeys with a keyboard and screen reader in addition to automated checks. Record issues by page and severity. Test at 320 px minimum width.
- [ ] Target LCP ≤ 2.5 s, INP ≤ 200 ms and CLS ≤ 0.1. Record route, revision, device, network conditions and sample size. Report lab runs separately from field results. Evaluate field metrics at the 75th percentile by form factor when available. Label unavailable field data pending. Never infer field INP from a lab proxy.
- [ ] Run `python -m pytest -q tests/test_pipeline_cli_app.py tests/test_tracking.py` and the shared suite. Include exact preview, build and browser test commands in the review.
- [ ] Deliver an authorized preview or local preview command, screenshots across widths, accessibility results, measured load performance, known gaps and a rollback to the previous frontend. Keep the public launch decision for Phase 6.

## Close the milestone

Run the [shared verification steps](README.md#working-agreement) and the checks for the authorized milestone. Write the following review in this file or the PR. Link durable evidence and redact private data. Leave unfinished items unchecked.

| Review item | Fill in at handoff |
| --- | --- |
| Status | Ready for review, partial or blocked |
| Planned and actual dates | Start, target, finish, reason for variance |
| Delivered | Commit IDs, files, visible changes, command to reproduce |
| Evidence | Commands, results, sample sizes, failures, skipped checks |
| Operations | Cost, storage, migration, backup and rollback tested |
| Decisions | Assumptions, deviations, risks, owner decisions needed |
| Remaining work | Next safe step, dependency and acceptance test |

Stop here for the owner's review. A passing test suite alone does not authorize the next phase.

## Continuation prompt

> Resume Phase 5 only within the milestone authorized in the [roadmap](README.md#schedule-and-review-points). Verify the previous decision and checkout, then continue from the recorded next task. For 5A stop at prototype approval. For 5B–5C compare the working preview to the accepted designs and evidence. Update the checklist, record evidence and commit IDs, and stop at the next owner review.
