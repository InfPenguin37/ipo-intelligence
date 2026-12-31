# Phase 5 · Acceptance register

**31 December 2026.** Joy accepted local Phase 4 following the corrective retest and [approved the prototype](05A-review.md#design-decision) at `8a63979`. The mark can change later. Local 5B tracking follows the PR #8 merge. 5C remains separate. [Execution order](05-continuity.md) · [Scenarios S01–S20](05-website.md#4--shared-fictional-scenario-catalogue) · [Journeys J01–J16](05C-verification.md#c2--end-to-end-failure-and-recovery-combinations).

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
| B03 | Standalone React and strict TypeScript project, locked dependencies, clean static build | IN PROGRESS | Offline strict install and build passed with 61 packages after deduplication. Reproduce from archive in B6. |
| B04 | Allowlisted loopback server with no private paths, writes, upstream calls or directory listing | PASS | `tests/test_5_preview.py` exercises the exact allowlist, symlinks, host and method handling. Loopback journeys follow in B5. |
| B05 | Strict v1/v2 mapping, missing activation and optional field handling. S14 | PASS | `web/tests/unit/contract.test.ts` covers both formats, optional refresh, strict nested fields, future times and nulls. |
| B06 | Reader-backed malformed input, ETag integrity, conditional responses and fail-closed errors. S16/S18 | IN PROGRESS | B1 reader tests and B2 byte checks passed. Browser failure paths due B5. |
| B07 | One active document, request generation and memory-only recovery. J04–J08 | IN PROGRESS | `reader.test.ts` covers timeout, retry, old requests, denial, rollback and concealment. Browser checks due B5. |
| B08 | Calendar grace, session cutoff, carried fields and IST rollover parity. S13 | IN PROGRESS | `reader.test.ts` compares Python times and exact thresholds. Verify on-screen changes in B5. |
| B09 | Six route families, stable IDs, direct links, refresh, Back and focus restoration. S11/S17 | IN PROGRESS | Fragment parsing covered in `navigation.test.ts`. Browser history and focus follow in B5. |
| B10 | URL filters, null-last numeric sort, range validation, tie order and pagination. J03 | IN PROGRESS | Selector and range tests pass. DOM behavior due B5. |
| B11 | Responsive open-first Home, next opening, recent results and missing-feed treatment | PENDING | — |
| B12 | Open and Upcoming discovery respect visible membership, amendments and paused states | PENDING | — |
| B13 | Detail clears prior issuer, preserves source/time and displays actual or pending result | PENDING | — |
| B14 | Signed values, Indian formatting, category and financial scope parity. S04–S07 | PENDING | — |
| B15 | Milestone grouping, gaps and no intraday archive. J10 | PENDING | — |
| B16 | Searchable results reconcile verified and due counts, dates, denominator and unfiltered summary. S08–S10/S15 | PENDING | — |
| B17 | Accessible methodology, forecast and accuracy areas without output or operator instructions | PENDING | — |
| B18 | Approved prototype comparison, no demo controls in build and no unauthorized changes | PENDING | — |
| B19 | Local commands verified, operator runbook, candidate SHA and continuation recorded | PENDING | — |
| B20 | Assignment covers 5C or Joy separately assigns verification | BLOCKED | B01–B19 |

## 5C · Integrated evidence

| ID | Evidence required | State | Evidence |
| --- | --- | --- | --- |
| C01 | Reproducible package setup and two clean builds with reviewed manifests | PENDING | — |
| C02 | Python inspector, CLI, validated bytes and rendered truth table match at fixed clocks | PENDING | — |
| C03 | All S01–S20 and J01–J16 addressed individually with evidence, limitations recorded | PENDING | — |
| C04 | Three repeated race, withdrawal, revalidation and rollback rounds | PENDING | — |
| C05 | All required widths, mobile landscape, long data and 200% actual zoom | PENDING | — |
| C06 | Matched design review, Chrome and Safari results with emulation labels | PENDING | — |
| C07 | Accessibility scan and manual contrast, focus, keyboard and reduced motion checks | PENDING | — |
| C08 | Real screen-reader journey with observed announcements and corrections | PENDING | — |
| C09 | Controlled network inspection, privacy sentinel, error handling and no reader-triggered business activity | PENDING | — |
| C10 | Performance sample sizes, lab results, transfer budgets and explicit field-data limitations | PENDING | — |
| C11 | 10/25/25/50-client runs with observed request counts and ₹0 assumptions revisited | PENDING | — |
| C12 | Static rollback or first-release fallback exercised without data or permission rollback | PENDING | — |
| C13 | Full isolated Conda suite, Phase 4 and private UI regressions, strict 3B guard, build and diff checks | PENDING | — |
| C14 | Review packet includes tested SHAs, exact commands, screenshots, blockers and next safe action | PENDING | — |
| C15 | Independent review disposition and Joy's explicit decision on local functional preview | BLOCKED | C01–C14 |

## Explicit exclusions

Keep Phase 4 X01–X07 visible in the [prior register](04-acceptance.md#external-decisions). Real provider limits, field performance, off-host recovery, actual source rights, the accepted 3D.2 cycle and go-live are separate work. An unavailable field metric can be reported honestly with lab evidence. Missing required local checks remain pending. Phase 6 is a separate assignment, and forecast-specific metrics remain deferred even after Phase 5 acceptance.
