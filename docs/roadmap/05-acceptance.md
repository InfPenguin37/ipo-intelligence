# Phase 5 · Acceptance register

**1 January 2027.** Joy accepted local Phase 4 following the corrective retest and [approved the prototype](05A-review.md#design-decision) at `8a63979`. The mark can change later. B01–B19 retain evidence from [a5d2c39](05B-review.md). The [merge review at a063e49](05B-corrections-review.md#merge-review) rechecked the P1–P5 fixes at `7d22426`. Joy assigned local 5C after PR #9. [Local checks on 5af1cc2](05C-review.md#k1-correction-and-verification) passed 11 of 15. B09 has passed its K1 retest. C06–C08 and C15 remain open. [Execution order](05-continuity.md) · [Scenarios S01–S20](05-website.md#4--shared-fictional-scenario-catalogue) · [Journeys J01–J16](05C-verification.md#c2--end-to-end-failure-and-recovery-combinations).

Each row has one primary proof. Add a link to the command, screenshot, decision or review entry and identify the tested SHA, scenario and observed result. Record failures before fixes. Use PENDING, IN PROGRESS, BLOCKED, PASS or FAIL. Only the owner may mark a decision ACCEPTED or DEFERRED. A partial result stays open. A passing suite cannot substitute for visual, assistive technology or approval evidence. Preserve prior findings when a row is reopened.

## Entry decisions

| ID | Evidence required | State | Evidence |
| --- | --- | --- | --- |
| R01 | Further review of merged Phase 4 including 62 rows, P44–P51 and website dependencies | PASS | Review performed at 9e1f735. [P52–P56](04-postmerge.md) require changes under R02 |
| R02 | Blocking findings resolved and independently retested or explicitly dispositioned | PASS | [Owner disposition of P52–P58](04-followup-review.md#local-acceptance) after the implementer retested `46eaca0`. No separate reviewer sign-off. |
| R03 | Joy accepts local Phase 4 with residual external boundaries recorded | ACCEPTED | 31 December 2026 · Joy accepted the local rehearsal with [X01–X07](04-acceptance.md#external-decisions) pending. |
| R04 | Joy specifically assigns local 5A | ACCEPTED | 31 December 2026 · Joy confirmed local 5A and Astra coding separately after PR #7. Verified `56a50a1` contains `46eaca0` and matches `fc3dd01`. |

## 5A · Prototype

| ID | Evidence required | State | Evidence |
| --- | --- | --- | --- |
| A01 | A0 branch, approved base, isolated baseline, no real data or packages | PASS | [Baseline and branch](05A-design.md#a0--inventory-before-styling) · 56a50a1, 848 passed |
| A02 | Field, source, timing, unit, availability and action inventory | PASS | [Field and action inventory](05A-design.md#a0--inventory-before-styling) |
| A03 | Annotated desktop and phone flows with a single visual direction | PASS | [Desktop, phone and return paths](05A-design.md#a1--layouts-and-journeys) |
| A04 | Visual tokens, visible focus, measured contrast, components and long-name example | PASS | [Tokens and components](../../design/phase-5/sheet.html), [focus and contrast checks](../../design/checks/phase5.mjs) and [long name](05A-evidence/long-detail-320x740.png) |
| A05 | Separate local prototype and dated fictional scenarios, no production or external dependencies | PASS | [18 isolated states](../../design/phase-5/examples.js) · headless browser requests confined to 127.0.0.1, no production imports |
| A06 | Home prioritizes closing-today and open issues. One action to detail. S01–S03 | PASS | [S01–03 · Home, closing priority and empty view](05A-design.md#a6--developer-walkthrough) |
| A07 | Sortable Open and chronological Upcoming with exceptions, duplicate names and reset. S11–S12 | PASS | [S11–12 · Sort, exceptions, rename and reset](05A-design.md#a6--developer-walkthrough) |
| A08 | Detail shows freshness, demand, retained milestones and dated financial scope. S04–S07 | PASS | [S04–07 · Aakar, Aruna and Pavan receipts](05A-design.md#a6--developer-walkthrough) |
| A09 | Correct benchmark, pending, flat, signed and undefined states. S08–S10 | PASS | [S08–10 · Pavan, Tara, Maya and Aerova](05A-design.md#a6--developer-walkthrough) |
| A10 | Combined Listing results including history filters and separate overall totals. S15 | PASS | [S15 · 24 verified, six pending, inclusive range](05A-design.md#a6--developer-walkthrough) |
| A11 | Reserved unavailable forecast and accuracy areas plus methodology. S19 | PASS | [S19 · Visible unavailable sections and formula](05A-design.md#a6--developer-walkthrough) |
| A12 | Empty, stale, invalid, offline and recovery interactions with real navigation paths | PASS | [S03, S16–17 · Clear, fail and recover](05A-design.md#a6--developer-walkthrough) |
| A13 | Seven walkthroughs with observed revisions, checks and usability limitations | PASS | [Seven developer journeys passed after corrections](05A-design.md#a6--developer-walkthrough) |
| A14 | Desktop and phone galleries, 320 px and tablet evidence, keyboard and zoom | PASS | [30 screenshots](05A-evidence/README.md) · 110 viewport checks, keyboard focus and 200% root text. [Driver](../../design/checks/phase5.mjs) |
| A15 | Reproducible prototype SHA, preview command, review packet and regression checks | PASS | [Review packet, exact SHA and commands](05A-review.md) · 8a63979, Chrome walkthrough and 848 Conda tests passed. |
| A16 | Joy approves specified design revision, identity, hierarchy, navigation, mobile and unavailable sections | ACCEPTED | 31 December 2026 · [Joy approved 8a63979](05A-review.md#design-decision). The symbol beside the name can be revisited later. |

## 5B · Functional preview

| ID | Evidence required | State | Evidence |
| --- | --- | --- | --- |
| B01 | Explicit 5B assignment, approved design and baseline ancestry | PASS | Local 5B assigned. PR #8 merge 9473003 contains 8a63979 and approved gallery unchanged. [B0](05-continuity.md). |
| B02 | Explicit package/tooling decision, exact versions, allowed installation and script scope | PASS | Joy continued after the scoped request. [Exact scope and lock review](05B-tooling.md). |
| B03 | Standalone React and strict TypeScript project, locked dependencies, clean static build | PASS | [Clean build and lock hashes](05B-review.md#reproduction-and-measurements) · 61 packages installed offline, strict TypeScript, matching builds. [Corrected build 7d22426](05B-corrections-review.md) reproduced offline. |
| B04 | Allowlisted loopback server with no private paths, writes, upstream calls or directory listing | PASS | `tests/test_5_preview.py` exercises the exact allowlist, symlinks, host and method handling. Loopback journeys follow in B5. |
| B05 | Strict v1/v2 mapping, missing activation and optional field handling. S14 | PASS | `web/tests/unit/contract.test.ts` covers both formats, optional refresh, strict nested fields, future times and nulls. Reopened after review of a5d2c39 for P3 minute timestamp. P3 · Both contracts and real GET, 304 and removal of optional time passed. |
| B06 | Reader-backed malformed input, ETag integrity, conditional responses and fail-closed errors. S16/S18 | PASS | `contract.test.ts`, `test_5_preview.py` and `failures.spec.ts` reject damaged, conditional, mismatched, redirected and unauthorized responses. |
| B07 | One active document, request generation and memory-only recovery. J04–J08 | PASS | `reader.test.ts` and `failures.spec.ts` cover transport loss, cold start, old responses, concealment, revalidation and rollback. Reopened after review of a5d2c39 for P2 initially hidden. P2 · Initially hidden at 29, 30 and 90 minutes, denial and recovery, and persisted restore all passed. |
| B08 | Calendar grace, session cutoff, carried fields and IST rollover parity. S13 | PASS | `reader.test.ts` covers exact inspector cutoffs. `failures.spec.ts` advances time without requests. `read.spec.ts` shows carried plus stale. Reopened after review of a5d2c39 for P1 delayed clock. P1 · Five delayed loads, 304 and clock-only checks passed. |
| B09 | Six route families, stable IDs, direct links, refresh, Back and focus restoration. S11/S17 | PASS | `read.spec.ts` and `failures.spec.ts` cover filtered Back focus, reload, direct IDs, search, invalid navigation and replacement. Reopened after review of a5d2c39 for P4 Back focus. P4 · 390 and 1440 px Back and Forward focus and scroll verified. Reopened 1 Jan after the [K1 slash-search failure](05C-review.md#k1--back-after-slash-search). First K1 retest passed 24 runs including reflow and a removed opener. [5af1cc2 retest](05C-review.md#interactive-retest) recovered both original rows and scroll positions. All eight K1 tests passed. |
| B10 | URL filters, null-last numeric sort, range validation, tie order and pagination. J03 | PASS | `navigation.test.ts` and `read.spec.ts` cover range errors, nulls, sorting, page two and a shrinking history. Reopened after review of a5d2c39 for P4 pagination. P4 · Both directions and a shrinking publication passed. |
| B11 | Responsive open-first Home, next opening, recent results and missing-feed treatment | PASS | `read.spec.ts` covers six offers, five shown, two closing, three openings, recent listings, missing and failed calendars. Reopened after review of a5d2c39 for P1 stale closing. P1 · Midnight removes expired labels immediately and through a later 304. |
| B12 | Open and Upcoming discovery respect visible membership, amendments and paused states | PASS | `navigation.test.ts` checks visibility and groups. `read.spec.ts` verifies a renamed issuer and duplicate names. |
| B13 | Detail clears prior issuer, preserves source/time and displays actual or pending result | PASS | `read.spec.ts` replaces prices and pending states. `failures.spec.ts` switches issuer during timeout and verifies v1/v2 disclosure. Reopened after review of a5d2c39 for P5 price equation. P5 · Both sides of the equation retain quote precision. |
| B14 | Signed values, Indian formatting, category and financial scope parity. S04–S07 | PASS | `format.test.ts` and `read.spec.ts` verify signs, grouped amounts, sub-cent values, zeros, category aging and unscoped statements. Reopened after review of a5d2c39 for P5 sub-paise display. P5 · Tiny, signed, zero and grouped prices passed. |
| B15 | Milestone grouping, gaps and no intraday archive. J10 | PASS | `read.spec.ts` verifies three events with a combined daily and final close, delayed receipt and no intervening rows. |
| B16 | Searchable results reconcile verified and due counts, dates, denominator and unfiltered summary. S08–S10/S15 | PASS | `read.spec.ts` reconciles 4 verified, 2 due and 3 percentages with a one-loss filter, inclusive dates and 28-row separate sample. Reopened after review of a5d2c39 for P5 results precision. P5 · Fractional prices and changes agree between history, Home and detail. |
| B17 | Accessible methodology, forecast and accuracy areas without output or operator instructions | PASS | `layout.spec.ts` checks accessible routes. `read.spec.ts` checks both unavailable areas. Methodology also opens after denial. |
| B18 | Approved prototype comparison, no demo controls in build and no unauthorized changes | PASS | [Screen comparison](05B-evidence/README.md) and [asset inspection](05B-review.md) · 14 captures, 42 layout probes, no 5A changes or scenario launcher. Layout and automated accessibility checks repeated on 7d22426. Gallery retained from a5d2c39. |
| B19 | Local commands verified, operator runbook, candidate SHA and continuation recorded | PASS | [Runbook and evidence](05B-review.md#try-the-local-preview) · a5d2c39. Both original inspections and fictional loopback smoke passed. B20 was pending at the 5B handoff. [Corrected candidate and limits](05B-corrections-review.md). |
| B20 | Assignment covers 5C or Joy separately assigns verification | PASS | Joy separately assigned local C0–C5 from the verified 0f030bc merge. |

## 5C · Integrated evidence

| ID | Evidence required | State | Evidence |
| --- | --- | --- | --- |
| C01 | Reproducible package setup and two clean builds with reviewed manifests | PASS | Lock b80e5a2f checked. First clean build matched. In C5 both fresh archives matched the measured dist, including the manifest. |
| C02 | Python inspector, CLI, validated bytes and rendered truth table match at fixed clocks | PASS | CLI smoke v1 and v2 passed. [10 truth journeys](05C-review.md#c1--independent-answers) passed. J02, J07, J11 and J13 complete the truth comparisons. |
| C03 | All S01–S20 and J01–J16 addressed individually with evidence, limitations recorded | PASS | J09–J10 in truth.spec.ts. [J01–13](05C-review.md#c2--combined-journeys) passed. J15 passed at 320px. J14 passed all four profiles. J16 passed. All J01–16 and S01–20 mapped including the limits of keyboard automation. |
| C04 | Three repeated race, withdrawal, revalidation and rollback rounds | PASS | 57/57 in three rounds, 19 cases each. |
| C05 | All required widths, mobile landscape, long data and 200% actual zoom | PASS | Native Chrome 200% passed all seven views. [Widths and native zoom](05C-evidence/README.md) including landscape. |
| C06 | Matched design review, Chrome and Safari results with emulation labels | BLOCKED | Matched 5A comparison and Chrome passed. Safari refused automation. [Safari and manual steps](05C-review.md#decision). |
| C07 | Accessibility scan and manual contrast, focus, keyboard and reduced motion checks | IN PROGRESS | Before fixes, input borders 1.75:1 and unchanged sort announcements. [Retest](05C-review.md#c3--browser-and-accessibility) passed keyboard automation, contrast, focus and reduced motion. [Interactive checks](05C-review.md#keyboard-review-follow-up) found off-screen focus after slash search on both layouts. [K1 fixed at 5af1cc2](05C-review.md#interactive-retest). [Eight cases](../../web/tests/browser/search-focus.spec.ts) passed in each of three Chrome rounds. The human [seven-task check](05A-design.md#a6--developer-walkthrough) remains open. |
| C08 | Real screen-reader journey with observed announcements and corrections | PENDING | Joy requested that VoiceOver remain pending. [Record observed speech](05C-review.md#c3--browser-and-accessibility) when authorized. |
| C09 | Controlled network inspection, privacy sentinel, error handling and no reader-triggered business activity | PASS | J11 and J12 passed disclosure checks. Read-only guard stayed clear for 3855 client requests plus browser traffic. [Asset scan and final checks](05C-review.md#reproduction-and-checks) clean. |
| C10 | Performance sample sizes, lab results, transfer budgets and explicit field-data limitations | PASS | Initial mobile pilot reached 0.202 CLS and 3284 ms Results LCP. Both focused regressions passed. Corrected build measured in [60 visits, timing and transfer exceptions](05C-evidence/lab.md). No field evidence. [Updated 60 visits](05C-evidence/k1-lab.md) at 5af1cc2. |
| C11 | 10/25/25/50-client runs with observed request counts and ₹0 assumptions revisited | PASS | 10 clients completed. 25-client burst reset twice. Three J14 rounds passed. No dropped connections or unexpected status. [J14 and scenario bytes](05C-review.md#c4--performance-privacy-and-transfer). Retry and no-cache assumptions explicit. [Three new rounds](05C-review.md#k1-handoff) passed at 5af1cc2. |
| C12 | Static rollback or first-release fallback exercised without data or permission rollback | PASS | [J16 rollback](../../web/tests/browser/rollback.spec.ts) in 252 ms initially and [251 ms on the final build](05C-review.md#c5--recovery-and-handoff), no data or permission rollback. |
| C13 | Full isolated Conda suite, Phase 4 and private UI regressions, strict 3B guard, build and diff checks | PASS | Baseline dbf1be7 passed all suites. [Final verification](05C-review.md#decision) at fc7e203 passed 857 full, strict guard zero open. Build and diff checks clean. [Rechecked at 5af1cc2](05C-review.md#candidate-commands) including 62 Chrome journeys and 81 repeats. |
| C14 | Review packet includes tested SHAs, exact commands, screenshots, blockers and next safe action | PASS | Packet and measurements assembled. Recorded test-only pager locator adjustment and retest. [Review and limits](05C-review.md#decision) on fc7e203. [K1 packet](05C-review.md#k1-correction-and-verification). |
| C15 | Independent review disposition and Joy's explicit decision on local functional preview | BLOCKED | C06–C08, independent review and Joy's decision pending. |

## Explicit exclusions

Keep Phase 4 X01–X07 visible in the [prior register](04-acceptance.md#external-decisions). Real provider limits, field performance, off-host recovery, actual source rights, the accepted 3D.2 cycle and go-live are separate work. An unavailable field metric can be reported honestly with lab evidence. Missing required local checks remain pending. Phase 6 is a separate assignment, and forecast-specific metrics remain deferred even after Phase 5 acceptance.
