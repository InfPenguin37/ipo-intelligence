# Phase 5C · Verification of the local website

Started 31 December 2026 at 21:52 IST on `phase-5c-verification` from [PR #9](https://github.com/InfPenguin37/ipo-intelligence/pull/9) at `0f030bc`. Joy assigned this phase separately. [Register](05-acceptance.md) · [Execution log](05-continuity.md) · [Matrix and commands](05C-verification.md). This packet covers fictional local data only.

## Environment and isolation

macOS 27.0.1 arm64, Conda `ipo-intel` Python 3.12.15, Node 24.22.3, temporary npm 11.21.3, installed Chrome 159.0.8154.113 and Safari 27.0.1. The approved prototype `8a63979` and its gallery were unchanged. The merged executable tree matched the tested 5B handoff `a063e49`. No live provider, account, hosted deployment, paid capacity, personal data root, automation or model activity. The local reader accepts only fictional publications.

Use the [C0 scoped Python commands](05C-verification.md#c0--reproduce-from-a-known-revision) and [tooling scope](05B-tooling.md). Run the frontend commands in a fresh `git archive` of the named revision. Set PYTHONPATH to that archive's src directory, IPO_HOME to a new temporary folder, the ledger inside it and both manual collection switches to 0. Use a session-only approved cache, empty user and global npm config, PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1, strict peer and engine checks, and disabled install scripts. A cache miss requires a separate decision. The browser sees loopback only. Keep all generated output outside the public directory.

## Baseline

At `dbf1be7` the approved lock hash began `b80e5a2f`. Offline npm ci restored 61 packages. Strict TypeScript, 30 unit tests and 26 Chrome journeys passed. First clean build matched all [5B hashes](05B-corrections-review.md#reproduce) and the existing dist byte for byte. For each unchanged v1 and v2 fixture in a separate new folder, publication-check was valid and publication-inspect at 10:00 IST on 10 April reported overdue, with activation unverified then verified. Explicit preview on 127.0.0.1 port 4173 returned HTTP 200 for the 560-byte shell and exact 3,819 or 8,994 byte documents. Each server stopped before the next run.

The Python baseline passed 217 CLI and tracking checks (12.05 s), 236 Phase 4 checks (31.09 s) and the overlapping full 852 (60.12 s). The strict guard reported zero open implementation criteria. The 780-test count in early planning predates the merged changes.

## C1 · Independent answers

[Scenario generator](../../web/tests/scenarios.py) returns the original Python-validated bytes, inspector result and a separate expected projection. [Truth checks](../../web/tests/browser/truth.spec.ts) compare fixed literal answers with that projection and the built browser output. Run `npm run test:e2e -- truth.spec.ts`. Initial 9/10 traced to an exact label-text lookup that included select options. Targeting the combobox by accessible name gave 10/10 alongside 30 unit tests. The controlled summary matched 4 verified, 2 due, 2 positive, 1 negative, 1 flat and 3 percentages, +5.48% mean and 0.00% median. Loss filtering preserved those totals. NSE-only ₹5 to −₹1 showed −₹6 and −120%. A later 12× reading after 0× kept its new time. Withdrawal removed it. V1/v2 omissions and amendments are also checked in C2.

## C2 · Combined journeys

`npm run test:e2e -- journeys.spec.ts` passed 11 journeys. The new [combined cases](../../web/tests/browser/journeys.spec.ts) and [truth checks](../../web/tests/browser/truth.spec.ts) use barriers, explicit clocks and atomic fixture switches. Matching checks in [read](../../web/tests/browser/read.spec.ts), [failures](../../web/tests/browser/failures.spec.ts), [corrections](../../web/tests/browser/corrections.spec.ts) and the Python preview tests remain part of the full run.

| Journey | Scenarios | What the assertions established |
| --- | --- | --- |
| J01 | S01, S02, S03 | A phone Back traversal restored focus and scroll. The complete empty calendar showed a next offer. A partial one retained its warning. The original no-announcement and failed cases also ran. |
| J02 | S11, S12, S17 | Moved 13 to 16 April, added a namesake opening 14 April and revisited the original exact key. Paused, suspended, withdrawn, awaiting and closed groups remained distinct. |
| J03 | S15 | Date error retained valid rows. Ties used ID order. Nulls remained last. Page 2 clamped to 1 after replacement. |
| J04 | S16, S17 | Held a real earlier response across an issuer switch and timeout. After a successful retry the obsolete response could not replace the corrected +₹23 on detail or history. |
| J05 | S03, S13, S16 | Timeout before IST midnight kept the snapshot dated. Midnight removed today's claims, then the new activation cleared the outage. |
| J06 | S05, S14, S16 | Disconnected cold start and missing file, success, explicit withdrawal, Back and narrower recovery. No stale issuer, old QIB or hidden source after denial. |
| J07 | S14 | A matching 304 reused the file. A mismatched one cleared data and the next request's conditional tag. New activation of unchanged semantic content was accepted. |
| J08 | S08, S09, S10, S14 | NSE pending, +₹22, +₹23, pending again and an older cutoff reactivated at 11:00. C1 also checks BSE-only, flat, undefined and unknown venue. |
| J09 | S04, S05, S07 | Same-time QIB and NII, carried retail at its earlier time, 12 → 0 → retry → 12 → withdrawn. Partial financials kept periods, losses and unknown units. |
| J10 | S06, S13 | Compared with the inspector at 44:59, 45:00 and 17:00. Unknown start stayed unknown. One combined close, no missing-day interpolation and a delayed receipt. |
| J11 | S14, S16, S18 | Seven damaged or restricted replacements under a valid conditional tag returned 503 without body or tag. Each recovered. Existing checks cover future activation and invalid response identity. |
| J12 | S17, S18 | Reloaded a detail, rejected an unknown key and kept markup inert. Editor, private, encoded path and POST checks returned empty errors. The unchanged document revalidated. |
| J13 | S13 | Both Los Angeles and Kolkata browser timezones retained one pending listing across New Year and flipped grace at exactly 07:30 IST. |
| J14 | S20 | Concurrent access and replacement are exercised in C4. |
| J15 | S19 | Keyboard and withheld states are exercised in C3. |
| J16 | S14, S16 | Build failure and recovery are exercised in C5. |

Repeat command `npm run test:e2e -- --repeat-each=3 -g 'J0[4-9]|J11|P[12] |visibility and persisted|late response|field withdrawal|deliberate rollback' --output=test-results/repeated` passed 57 executions in 28.4 s. These are 19 existing selections repeated three times.

## C3 · Browser and accessibility

Run `npm run test:e2e -- access.spec.ts layout.spec.ts states.spec.ts`. [Gallery and comparison](05C-evidence/README.md). All seven views passed at 320×568, 390×844, 768×1024, 844×390, 1024×768 and 1440×900. Chrome additionally reported 1280 outer, 640 inner, device pixel ratio 2 and visual viewport scale 1 on all seven under actual 200% browser zoom. A headless screenshot option failed and the initial Playwright screenshot cropped the zoomed page. The final capture uses the default Chrome surface and shows both edges. No document overflow in the 42 size checks or additional states. No violations found by 20 configured axe scans.

The first [keyboard and contrast checks](../../web/tests/browser/access.spec.ts) reproduced weak input borders and no change to the live count on reorder. The same tests measured field edges rising from 1.75 to 3.48 against white, sampled text at 6.77 or higher, and the sort live region now exposes column, direction and page. Using relative luminance on the CSS colours gave focus 6.11 against white and 5.59 against cream, and amber text 6.27 against cream. State labels supplement colour. Review of the narrow captures found duplicate “Closes Scheduled close” and keyboard traversal found Back lost focus on the formula link. Fixed the shared cell label and restored internal links by destination and position. Both regressions are tested.

J15 covers keyboard-only browser actions including skip, Tab, Enter, /, menu, source disclosure, real zero and negative values, forecast and accuracy explanations, reduced motion, invalidation and retry. The additional keyboard paths exercise no-open to renamed offer, sorting, filtered results, formula to benchmark and return, correction, pending, loss and missing ID. All seven focused checks passed after fixes. Automated keystrokes and inspected focus are partial evidence for the [seven manual tasks](05A-design.md#a6--developer-walkthrough).

**Manual gates.** SafariDriver returned ready but refused a session with HTTP 500 because Allow remote automation was off. No settings changed. For a manual pass, use the [local preview](05B-review.md#try-the-local-preview) in Safari. Verify navigation, reflow, text zoom, keyboard and focus on the seven tasks with publication replacements from the harness. With VoiceOver, record actual speech for reading order, table headers, sort change, cutoff, signs, zero, disclosure, unavailable states and restored focus. Record device, OS, browser, route, exact result and any retest. No Safari, physical phone, manual screen-reader or full WCAG pass is claimed.
