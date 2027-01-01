# Phase 5C · Verification of the local website

**1 January 2027 update.** The [K1 correction at 5af1cc2](#k1-correction-and-verification) supersedes the 31 December candidate. The [personal-use retest](#personal-use-retest) at `7904d93` resolves the three additional [pre-merge findings](#pre-merge-review-at-2e87f2e). The original failure and the original measurements remain below. See the [register](05-acceptance.md#5c--integrated-evidence) for outstanding manual checks.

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

**Original manual gates before the [scope update](#personal-use-retest).** SafariDriver returned ready but refused a session with HTTP 500 because Allow remote automation was off. No settings changed. For a manual pass, use the [local preview](05B-review.md#try-the-local-preview) in Safari. Verify navigation, reflow, text zoom, keyboard and focus on the seven tasks with publication replacements from the harness. With VoiceOver, record actual speech for reading order, table headers, sort change, cutoff, signs, zero, disclosure, unavailable states and restored focus. Record device, OS, browser, route, exact result and any retest. No Safari, physical phone, manual screen-reader or full WCAG pass is claimed.

## C4 · Performance, privacy and transfer

[Raw local measurements and summary](05C-evidence/lab.md) use the preview executable from `84bda08`. Run these separately, without other CPU-heavy jobs. The long lab and traffic tests are opt-in. The second command captures three independent traffic runs. The table uses the first. Regenerate from web with PYTHONPATH set to the checkout's src.

```sh
IPO_PREVIEW_LAB=full npm run test:e2e -- lab.spec.ts --output=test-results/candidate-lab
IPO_PREVIEW_TRAFFIC=1 npm run test:e2e -- traffic.spec.ts --repeat-each=3 --output=test-results/traffic-rounds
python tests/report_lab.py test-results/candidate-lab/*/lab.json test-results/traffic-rounds/*-publication/traffic.json
```

The [lab](../../web/tests/browser/lab.spec.ts) uses five fresh Chrome browser contexts per route and form factor with one warm reload of each deep link. Browser cache benefits are excluded. Chrome applied 4× CPU slowdown, 200,000 bytes/s down, 93,750 bytes/s up and 150 ms latency at 390×844. Desktop ran unthrottled at 1440×900. Only Date.now was pinned. The first exploratory Playwright fake-clock run obscured resource timing and carried time across reloads, so it was discarded. Native observers measure LCP before input, CLS by maximum session window (one second gap or five seconds total), shell insertion and two animation frames after the first row or formula. Interaction proxies measure event dispatch through two frames. They omit physical input delay. Field LCP, CLS and INP remain unknown.

The unoptimized pilot at `bcf6fbc` used one cold and warm visit per route. Cold mobile Home painted the footer at 2240 ms while its first list arrived at 3237 ms. Results LCP reached 3284 ms. Mobile CLS was 0.202 from the footer and header moving. Preview now negotiates gzip once per static asset at startup. A stable header and reserved loading area keep the footer below the pending view. The first complete 60-visit run at `f9eb8e5` measured mobile Home cold p75 2060 ms LCP, 2044 ms usable and 0.0009 CLS. The final run below uses the updated server.

Cold bodies fit 500 KiB. The changed JSON body alone exceeds the 50 KiB repeat assumption by 101,201 bytes. Its gzip estimate is 4,615 bytes, below the 1 MiB partition threshold. Actual transfer uses unchanged JSON to preserve exact-byte ETags. Matching 304 responses carry zero body. Four requests occurred on every full load, zero additional requests for navigation, search and sorting. The browser transferSize includes a conventional 300 bytes per resource, not a packet capture.

The [J14 driver](../../web/tests/browser/traffic.spec.ts) uses independent HTTP connections and a real Chrome reader. A barrier holds an already validated reply during navigation and an atomic publication switch. In the viral case a simulated failed calendar keeps its dated data, one wave removes the file, then recovery restores the approved file. The [test process](../../web/tests/guarded_reader.py) terminates on outbound connect, SQLite, subprocess, model file, or business write attempts. No such event occurred. These guards are local test instrumentation. They are absent from the application.

Initial 25-client bursts twice reset connections with the default queue size of five. A 64-entry backlog removed the resets. A second failure coincided with an open descriptor whose link count had dropped to zero during replacement. The focused Python test reproduced HTTP 503. Reopen that path once with all link checks intact. A real withdrawal, symlink or a second interruption still returns 503. The nine raw HTTP cases passed. Three complete load rehearsals then passed with 3,855 protocol requests, 150 intentional 503s, no unexpected status and no mixed response. Timing includes held replies. One browser per rehearsal made one initial read and four revalidations in addition to protocol traffic. The local backlog offers no public denial-of-service guarantee.

The [worksheet](../../web/tests/report_lab.py) uses the unchanged [Phase 4 inputs](04-budget.md) for sessions, pages, bot multipliers, publication count and backup count. Monthly bytes include one KiB per response, one restore and 413,696 bytes per backup. One load per visit assumes only local routing. All changed assumes each later page needs the whole JSON. No-cache reloads charge all four responses every time. The last column adds 10%, 25%, 50% or 50% extra full attempts respectively, even if an attempt fails. Actual 503s were empty. These projections are sensitivity cases with constant sample size, uncertain traffic and no provider qualification. No hosting, account or service was activated. The ₹0 limit still requires hard spending controls before any hosting decision.

The final 60 visits at `84bda08` had cold mobile p75 LCP of 2.068 s on Home, 2.056 s on detail and 2.080 s on Results. The slowest p75 usable time was 2.069 s and worst layout shift was below 0.001. The largest p75 interaction proxy was 62.1 ms. One normal month estimates 344,467,820 bytes with internal navigation versus 1,337,701,745 with full reloads and extra attempts. The viral retry case reaches 3,658,702,129,112 bytes. A public free tier cannot be inferred from the local timing pass.

## C5 · Recovery and handoff

**Original candidate `fc7e203d1a66ffa794026fafe76cdd52cb29f393`** on `phase-5c-verification`. The last application and server change was `84bda08`. The lab summary, recovery test and pager test followed. Confirm `git diff --exit-code 84bda08..HEAD -- scripts web/src web/package.json web/package-lock.json` and `git diff --exit-code fc7e203..HEAD -- web scripts tests src design` when reproducing the original handoff at `dd6892c`. Use the [new checks](#candidate-commands) for the corrected candidate.

[Recovery test](../../web/tests/browser/rollback.spec.ts) · `npm run test:e2e -- rollback.spec.ts`. The first local site has no deployed predecessor. We served a known-good build with v1, switched atomically to v2, confirmed dated receipts and stopped the server. A second build with damaged metadata failed to start and returned a generic error. Restarting the known-good assets restored the v2 view without changing its inode, modification time or bytes. The final rehearsal took 251 ms including 1.3 ms to stop and 62.8 ms to reject the bad build. A synthetic loopback rehearsal excludes diagnosis time and any remote recovery.

For a real local fallback, stop the affected preview with Ctrl-C. Leave it stopped if no verified assets exist. Keep the same current publication path and permissions. Validate it again and run `python scripts/preview_phase5.py --dist "$reviewed/dist" --publication "$sample" --port 0` from the repository root with the [isolated preview environment](05B-review.md#try-the-local-preview). Open the printed URL and inspect activation and sources. A withdrawn or unavailable publication must remain unavailable. Do not restore an older document. No database, publication or model migration is needed. The ignored working dist now matches the clean build. Restart any old preview to load the new assets.

### Reproduction and checks

Run the C0 commands and the [C4 opt-in commands](#c4--performance-privacy-and-transfer) separately. Use `git archive fc7e203 | tar -x -C "$temp"` twice with separate empty directories and the approved offline cache. In each web directory run the pinned npm commands in [C0](05C-verification.md#c0--reproduce-from-a-known-revision), then compare the two dist directories with `diff -r`. Also run the repeated browser selection in C2. From the repository root check `git diff --check 0f030bc...HEAD`, `git diff --check 9e1f735...HEAD` and `git diff --exit-code 0f030bc..HEAD -- src design seed data tests/fixtures web/package.json web/package-lock.json`.

At `f0b3b93`, 217 CLI/private UI and tracking tests passed in 12.86 s, 236 Phase 4 in 34.82 s and the overlapping full 857 in 67.73 s. Strict guard zero open. Two existing browser cases failed among 54. The page text locator matched both the visible pager and the new live announcement. The revised test asserts both separately. Nine focused checks passed in three rounds before the final run. No product change followed the performance measurements.

Two clean builds of `fc7e203` match the timed build. Only index.html, one JS bundle and one stylesheet are served alongside the separate JSON. The generated manifest stays unserved. Inspection found no fixture names, personal paths, provider domains, ledger, storage APIs, source maps, secret markers or test controls. Bundled library strings reference React, JSON Schema and W3C namespaces. Browser tests reject off-origin page requests. Negative responses did not expose private markers or paths. [26 final captures](05C-evidence/README.md) include the corrected loading view.

| File | SHA-256 |
| --- | --- |
| package-lock.json | `b80e5a2f8e46e3061705dda92f64fc452525db9c6df176b2585c408aa2a6a2b4` |
| index.html | `cffdb92724f77df5c77ddd35a33553aabb5c51cd3aaa35a5770d70095cfe2b4a` |
| assets/index-CKIMjzRh.js | `4b7ea8817f52e56a523ed615ea38489b8e2b3ef2363ce4cc713416a4de23bf37` |
| assets/index-Dt75R7eV.css | `a906e79dd4b4251f2f7db8d08eda9d28e6bf43592e29cfcbee4206c2dfbe4685` |
| .vite/manifest.json | `bd6ca54d94500a97bf34983cf6b03cdd1941c33c1b24e09f9822f75abb9f4eff` |

## Decision

Initial local verification finished on 31 December 2026 at 22:19 IST. The tested candidate is `fc7e203`. Two offline restores of the locked 61 packages produced byte-identical builds. TypeScript passed, 30 unit tests passed in 0.908 s, all 54 Chrome journeys passed and 57 overlapping repeats passed in 30.5 s. The final full Conda run passed 857 tests in 66.72 s. The strict 3B guard reported zero open implementation criteria. Both publication versions passed the CLI and loopback smoke checks. The 60 timed visits and three traffic rounds are separate from the 54 journeys. The handoff changes only documentation and captures.

**11 of 15 local criteria pass.** See the [register](05-acceptance.md#5c--integrated-evidence). The transfer exception in C10 remains relevant for hosting estimates. There is no field performance, public capacity or redistribution approval.

1. C06 is blocked on Safari evidence. A manual pass is possible without a driver. For an automated pass Joy can enable Safari → Settings → Developer → Allow remote automation. If Developer is hidden, first use Settings → Advanced → Show features for web developers.
2. C07 still needs the [seven tasks](05A-design.md#a6--developer-walkthrough) using only a keyboard. C08 needs actual VoiceOver output. Record the [manual results](#c3--browser-and-accessibility) separately. Keep unresolved primary-task failures blocking and rerun affected journeys after any correction.
3. C15 remains blocked. Review the delta from `0f030bc` to `fc7e203` independently and record the reviewer's disposition and Joy's decision separately. No approval, remote work or release is implied. Stop here.

## Keyboard review follow-up

**1 January 2027 · B09 reopened and C07 failed.** Reviewed the built assets of `fc7e203` with the handoff at `dd6892c`. The local preview served only disposable, validated [fictional scenarios](../../web/tests/scenarios.py). The three asset digests and manifest matched the C5 table. The 31 December session continued on 1 January after a usage interruption. The in-app browser used its real clock, a 1280 × 720 desktop viewport and 320 × 568 phone emulation. The sample is from 10 April 2026. These were assistant-operated interactive checks with keyboard input, focus inspection, screenshots and browser history traversal. They do not establish a human keyboard study, physical phone, Safari or VoiceOver result.

| [Walkthrough](05A-design.md#a6--developer-walkthrough) | Observed on the built reader |
| --- | --- |
| 1 · Open to detail | The dated Home warned that current availability was unknown. Aruna opened with 8.42× and a scheduled 10 April close. Back focused its Home link. |
| 2 · Changes to openings | An empty open list with an old calendar made no claim about the next opening. Upcoming showed Neelora on 13 April. Refresh to amended changed the name to Neelora Mobility India and the date to 16 April at the same key. The fresh-clock next-opening and no-date checks remain in the earlier automated evidence. |
| 3 · Demand | Aakar's disclosure expanded by keyboard. A new page load of earlier followed by failed, partial and withheld showed QIB 12× → 0× → 0× → “Not available for publication”. Retail kept 5× at 10:00 IST and its carried flag. NII stayed −1×, FY2025 profit stayed −₹3.50 crore and the unknown unit was labelled. Meridian's session timing remained unknown. |
| 4 · Results | Flat gave 5 rows. Aerova showed +₹10 with an undefined percentage at ₹0. Reversing 10 and 9 April produced a warning and retained the last valid rows. Both dates set to 10 April gave Pavan and three pending rows. The summary stayed at 25 verified, 3 due, 24 percentages and +0.77% mean. Clear all restored 28 rows. Forecast and accuracy explanations remained visible. These counts come from the 43-issue sample, which differs from the prototype. |
| 5 · Opening benchmark | Pavan's formula link led to Methodology and browser Back restored that link. History and detail both changed from +₹22 (+22.45%) to +₹23 (+23.47%). Pending then removed the gain and waited for NSE. The totals moved to 24 verified, 4 due and 23 percentages. One daily plus final event and the gaps note were present. BSE-only Tara displayed −₹6 (−6%). |
| 6 · Filters and pagination | Search “a”, At cutoff and ascending issue size placed Prism first of two. Detail and Back returned to the same position with a visible outline. A ₹700 crore maximum left Prism. Skip to content retained the query. Results page two showed eight links, focused Sample Industries 17 and survived Back and reload. The separate slash-search path below failed. |
| 7 · Recovery | A failed check and partial coverage had different messages. Partial showed 9 April 07:05 IST as last complete. An older activation was rejected. Removing Aakar cleared its facts and yielded zero search matches. A missing publication cleared the cutoff, with focus still on Retry. Enter after reactivation recovered the same detail. Timed transport failure remains covered by J04–J06. |

### K1 · Back after slash search

1. On Listing results, tab to a company far enough down to put the masthead outside the viewport. Press `/`, type Tara, then Tab and Enter on the search result. Return using Back.
2. At 320 × 568 the original Sandstone link was visible at y=274.4 px. The in-page Back button restored scrollY=2342.5 px but focused the masthead search button at y=−2231.7 px. Tab jumped to the menu at scrollY=0. At 1280 × 720 the original Sample Industries 7 link was visible at y=560.7 px. Browser Back restored scrollY=1170 px and focused the same off-screen button at y=−1110 px.
3. [Navigation](../../web/src/main.tsx) assigns every search choice to the masthead search button regardless of the invoking element. The restore path suppresses native scrolling on focus and replays the old scroll without verifying the target is visible. The prior row, pager and formula-link tests did not combine deep scrolling with modal search.
4. Retest both return paths and widths. Preserve a stable reference to the actual opener before the dialog takes focus, including the keyboard shortcut, Change IPO, menu and header controls. Save only navigation coordinates. Restore a surviving visible opener with the old scroll position when possible. If the target disappeared, moved, became disabled or is hidden after reflow, keep focus reachable and visible. Check Escape, Forward, removal, resize, disclosure links, pagination and unchanged publication request counts.

SafariDriver 27.0.1 answered its status check but refused a test session on both days because Allow remote automation was off. Direct native Safari access also timed out. No setting was changed. Joy requested that VoiceOver remain pending. No audio was recorded. Both local services were stopped. Keep C06, C07, C08 and C15 open.

## K1 correction and verification

**1 January 2027.** Joy separately confirmed coding. Tests `fe2cc0d`, corrected application and additional tests `5af1cc2569cdd2bce05106ba5b4bd67f639e5980`. This section supersedes the initial candidate for keyboard review. All runs used the same approved tools and isolated fictional publications. No service activation, real data or model changes.

### Reproduction and repair

The fresh `e552805` build matched the original dist. The [search tests](../../web/tests/browser/search-focus.spec.ts) reproduced K1 at 320 and 1280 px and found missing focus on reflow, Change IPO, a removed pager and a hidden mobile menu. One early run clicked the header before initial data arrived. The fixture now waits for the issuer heading to test the loaded page. The header case passed and Change IPO still failed. The first correction passed all six cases. Two further checks exposed scrolling without tabbing to a control and a withdrawn detail without a surviving row. Both are now permanent cases.

Search and menu capture the initiating control and scroll before the dialog takes focus. History receives only navigation coordinates when a choice is followed. With focus on the page itself, slash search uses a visible control in the reading area. On return, restore the original target where possible, reopen a containing disclosure for a nested link, and adjust the old scroll only if it puts the control out of view. If a target disappears or is hidden, use an available result, equivalent navigation control or local action. Escape cancels the dialog without adding a history entry.

### Interactive retest

Repeated the original sequence in the in-app browser with the real clock and the old 43-issue fixture. Both returns had a visible solid outline. The first Tab after Back stayed in listing history.

| Layout and return | Focus before search and after Back | Scroll before and after | Top of focus before and after | Next Tab |
| --- | --- | ---: | ---: | --- |
| 320 × 568 emulated, in-page Back | Sandstone | 2342.5 px | 274.42 px | Pavan Solar Systems |
| 1280 × 720, browser Back | Sample Industries 7 | 1170 px | 560.72 px | Sample Industries 8 |

The preview was stopped and the viewport reset. This assistant-operated retest establishes the K1 behavior. It cannot establish a human walkthrough, physical-device result or Safari compatibility.

### Candidate commands

Use two independent `git archive 5af1cc2` extractions with the [C0 shell and approved offline cache](05C-verification.md#c0--reproduce-from-a-known-revision). Run `npm ci --offline --ignore-scripts --no-audit --no-fund` and `npm run build` from each web folder. Compare the two dist trees with `diff -r`. Run the C0 Python checks from the second archive root, then the following in the first web folder with PYTHONPATH pointing to that archive's src. Run the [C4 opt-in commands](#c4--performance-privacy-and-transfer) separately after the other suites exit.

```sh
npm run typecheck
npm test
npm run test:e2e -- --output=test-results/full
npm run test:e2e -- --repeat-each=3 -g 'K1 |J0[4-9]|J11|P[12] |visibility and persisted|late response|field withdrawal|deliberate rollback' --output=test-results/repeated
```

The focused pre-commit command `npm run test:e2e -- search-focus.spec.ts --repeat-each=3` passed 24/24 in 12.7 s. Both clean archives produced the same files as that build. The local ignored dist was refreshed after verifying and preserving the previous dist outside the checkout.

| Check at 5af1cc2 | Result |
| --- | --- |
| Strict TypeScript and Vitest | Passed, 30 unit tests in 0.979 s |
| Chrome | 62 passed in 41.6 s including all eight K1 cases, actual 200% zoom, 42 layouts and 20 axe scans |
| Three repetitions | 81 passed in 45.9 s, covering 24 K1 and the earlier 57 race and recovery executions |
| J16 recovery | 279.8 ms including 1.4 ms to stop and 78.0 ms to reject the broken build. Current publication inode, time and bytes unchanged |
| Conda | 217 CLI and tracking in 12.50 s, 236 Phase 4 in 36.03 s, overlapping full 857 in 76.96 s. Strict 3B guard zero open |
| Asset inspection | Four built files plus the unchanged lock. No fixture names, provider URLs, local paths, credentials, source maps, storage APIs or test controls detected by the marker checks. The existing ID validator includes the literal chittorgarh prefix. |
| Gallery | All 26 recaptured and compared with fc7e203. 23 byte matches. The other three have unchanged dimensions and at most six intensity levels of channel difference. Original captures retained. |

| File | SHA-256 |
| --- | --- |
| package-lock.json | `b80e5a2f8e46e3061705dda92f64fc452525db9c6df176b2585c408aa2a6a2b4` |
| index.html | `c04e832ec07921d458aac744ee4027f21a7f4570851a3833666c11a474a02e04` |
| assets/index-CfTf1KPJ.js | `93d3195d5b7974990ff1afecf6c4991b3ecf88c062bd87878077625c597ceebf` |
| assets/index-Dt75R7eV.css | `a906e79dd4b4251f2f7db8d08eda9d28e6bf43592e29cfcbee4206c2dfbe4685` |
| .vite/manifest.json | `4966266ccc28ee866c728c32036eed7b2ad0e3131535d1ba49a08f19a23256e9` |

### K1 handoff

Both unchanged fixture versions passed publication-check and publication-inspect at 10:00 IST on 10 April. The refreshed preview returned HTTP 200 and matched the 560-byte shell and the 3,819 and 8,994 byte document bodies. The two inspector results correctly distinguished unverified and verified activation. No data or schema migration is required.

The [new lab and traffic evidence](05C-evidence/k1-lab.md) covers 60 visits and three separate rounds of 1,285 protocol reads each. Cold mobile p75 LCP peaked at 2.096 s, usable content at 2.088 s, and CLS stayed below 0.001. The highest p75 interaction proxy was 63.8 ms. Initial bodies totalled 255,960 bytes, up 387 bytes. A changed 152,401-byte JSON still exceeds the 50 KiB repeat assumption. No field performance or free hosting capacity follows from these results. The traffic runs returned 2,487 complete responses, 1,218 unchanged and exactly 150 planned denials during withdrawal. All three rounds recovered without a mixed response or unexpected error. The protocol counts exclude each round's five browser reads.

For the documentation handoff, check `git diff --check 0f030bc...HEAD`, `git diff --check 9e1f735...HEAD` and `git diff --exit-code 5af1cc2..HEAD -- web scripts src tests design`. To regenerate the latest lab tables from the root, run `PYTHONPATH=src python web/tests/report_lab.py docs/roadmap/05C-evidence/k1-{lab,traffic}.json` in Bash or Zsh.

**B09 passes the corrective retest.** C07 returns to in progress. The interactive checks and the browser suite cover the reported defect. Leave the full human walkthrough open. C06 awaits Safari evidence. C08 stays pending at Joy's request. Independent review and Joy's decision under C15 are outstanding. No push, PR, merge, deployment or Phase 6.

## Pre-merge review at 2e87f2e

**1 January 2027 · Changes requested.** Compared `2e87f2efcd5de476c7ac3dd494b931a3f59bb13b` with GitHub main `0f030bc`. The executable files match `5af1cc2`. The original K1 reproduction now passes. The additional browser checks below reopen B09 and fail C07. Keep C15 blocked. No push, PR or merge.

### Additional Chrome checks

Used the built app on loopback with [fictional scenarios](../../web/tests/scenarios.py), a clock fixed at 11:00 IST on 10 April 2026 and Chrome viewports of 320 × 568 and 1280 × 720. Inspected focus and scroll after the route rendered and the dialog closed. Ran the same controls against a separate build of main. These were review probes. The repository test suite does not cover these combinations yet.

**K2 · High · Browser Back while the dialog is still open.** On busy Listing results, focus Sandstone on mobile or Sample Industries 7 on desktop. Press Enter, open the header Search button and use browser Back without selecting a result or dismissing the dialog. Repeat with the mobile menu and with `/`. Without a dialog the original row gets focus. With Search open the list returns to the same scroll position but the focused Search button is at y = −2,017 px on mobile and −1,221 px on desktop. Tab jumps to the top. The menu has the same problem. With `/` the main region gets focus and Tab also jumps to the top. The header case reproduces on main.

[History traversal](../../web/src/main.tsx#L73-L113) tries to focus the new page while the modal still makes the page inert. [Closing the dialog](../../web/src/main.tsx#L128-L139) then restores its own prior focus. Close the dialog before applying navigation focus. Test Back and Forward with each trigger, visible focus, subsequent Tab, scroll, disabled or removed openers and ordinary Escape. Preserve the working no-dialog path and the absence of additional publication requests.

**K3 · Medium · A changed calendar warning redirects focus.** Go directly to `#/ipo/fictional%3A1` with the busy fixture. Follow “Reading subscription times”. While on Methodology, switch to failed and use Check for updates. Use browser Back. The original link still exists, but focus lands on “How updates work” and opens the collapsed Calendar. Mobile scroll changes from 1,259 to 628 px. Reverse the fixture change and focus lands on “Back to Home”. With an unchanged publication the right link gets focus. Main focused the main region in both cases.

[Position capture and lookup](../../web/src/main.tsx#L17-L51) identify these links by ordinal among links with the same destination. [Warnings](../../web/src/shared.tsx#L44-L53) add or remove an earlier link to the same topic. Give the distinct controls stable identities. Restore a disclosure only for its own original link. Test both warning transitions, ordinary Back, slash search and a genuinely removed control. Store only navigation coordinates.

**K4 · Medium · Search during the initial read.** Hold the first current.json response as in [the loading check](../../web/tests/browser/states.spec.ts), then open Search with `/` or the header button. While the heading says “Loading publication…” the dialog says “Publication unavailable”. Release a valid response. Focus stays on Close and typing Tara leaves the input empty. Reproduced on both widths and on main.

[Dialog content](../../web/src/main.tsx#L197-L204) conflates loading and failure. [Initial focus](../../web/src/main.tsx#L151-L156) runs when the panel changes, before the input exists. Distinguish checking, ready and unavailable. Give the keyboard a usable path into search when data arrives, respecting deliberate focus changes. Exercise delayed success, denial, retry and dismissal before completion. Keep unapproved data out of results and avoid extra reads.

### Review verification

Rebuilt separate git archives of both revisions using a copy of the existing approved dependencies. No installations. On `2e87f2e`, `npm run build` passed including TypeScript. Output matched the K1 archive byte for byte. `npm test` passed 30 tests. `npm run test:e2e -- --output=test-results/review` passed 62 in 40.0 s. `python -m pytest -q tests/test_5_preview.py` passed 9. [C0](05C-verification.md#c0--reproduce-from-a-known-revision) full suite and guard passed with 857 tests in 62.63 s and zero open Phase 3B implementation criteria. Both lab tables regenerated identically, all five digests matched and `git diff --check 0f030bc...HEAD` passed. Earlier repeated, traffic and lab results remain historical evidence.

At that review the next step was to reproduce K2–K4 in permanent browser tests before correcting the underlying behavior. Rerun the [candidate checks](#candidate-commands) and reopen review on the tested revision. C06 still needs Safari, C07 also needs the human keyboard walkthrough and C08 remains pending at Joy's request. No owner acceptance or launch decision.

## Personal-use retest

**1 January 2027 · No remaining K1–K4 blocker for merging the local preview.** Joy requested a small fix for personal and small-group use. Keep basic search, navigation, contrast and automated checks. VoiceOver and a formal seven-task keyboard walkthrough are optional. C08 is deferred, with no claim of screen-reader compatibility. SafariDriver still returned HTTP 500 because Allow remote automation is disabled. No settings changed. C06 and C15 stay open. This is an implementer retest. Formal acceptance, hosting and release are separate.

[Regression tests](../../web/tests/browser/search-focus.spec.ts) at `4c0f6d1` failed all four new cases on the previous build. The corrected revision is `7904d935b212b1831c4dc3c7c6d2dac6d9146507`. The first K3 retest used a mouse click before checking a keyboard-only outline. Using Enter for that interaction exercises the expected focus style. A fifth case checks rejection and Retry.

| Path | Observed in Chrome at 320 × 568 and 1280 × 720 |
| --- | --- |
| K2 | Close the active modal before restoring the page. Back from Search or the mobile menu restored Sandstone at scroll 2,128 px or Sample Industries 7 at 1,281 px. Tab moved to the next issuer. |
| K3 | Stable IDs distinguish links sharing a destination. Adding or removing a calendar warning returned to Reading subscription times. Calendar stayed closed. |
| K4 | The input remains mounted during loading. Typing Tara works during and after the first read. No match appears before validation. The denial and retry regression also passed. |

Used the [candidate commands](#candidate-commands) with existing approved dependencies copied into isolated builds, no installation. Replaced `K1 ` with `K[1-4] ` in the repeat selection. Both builds matched byte for byte. Strict TypeScript, 30 unit tests, 67 Chrome journeys (42.2 s), 96 overlapping repetitions (52.0 s), 857 full Conda tests (83.56 s) and the strict Phase 3B guard passed. J16 recovered in 266 ms with the same publication. No schema or data migration. The distribution hashes for this revision follow.

| File | SHA-256 |
| --- | --- |
| package-lock.json | `b80e5a2f8e46e3061705dda92f64fc452525db9c6df176b2585c408aa2a6a2b4` |
| index.html | `791fd29fec04b12f30b3910798dd3b064d9f597ebd7e4b26234d10755e2f2102` |
| assets/index-Cu-or_-I.js | `192c62f7545b74ca799dda76a2be5466b95aef6cae45b281e761d17c83b294d2` |
| assets/index-Dt75R7eV.css | `a906e79dd4b4251f2f7db8d08eda9d28e6bf43592e29cfcbee4206c2dfbe4685` |
| .vite/manifest.json | `482a48b614935d4bd03f337937d5a7097a312fe904da54e3c6de82cbd531ff3e` |

The [C4 lab and traffic commands](#c4--performance-privacy-and-transfer) ran again on this build. Across 60 local visits the highest cold mobile p75 LCP was 2.096 s and time to usable content was 2.086 s. The initial body total was 256,012 bytes. The 152,401-byte changed document still exceeds the 50 KiB repeat assumption. Three rounds at up to 50 concurrent clients returned 2,486 complete responses, 1,219 unchanged and 150 expected denials during withdrawal. All 3,855 protocol reads were accounted for. No hosting cost or field performance is inferred.

## Owner acceptance

**1 January 2027 · Joy accepted Phase 5.** [PR #10](https://github.com/InfPenguin37/ipo-intelligence/pull/10) merged at `938d94a`. Its tree matches `1614be2`, with the implementation [tested at 7904d93](#personal-use-retest). The prior changes-requested review, implementer retest and this owner decision are distinct. There was no subsequent independent sign-off. Safari was unverified and VoiceOver was deferred at acceptance. Neither requires reopening the accepted preview. Keep basic navigation checks.

The accepted build uses fictional data. Joy wants the first real-data website to be the shared site, once hosting and redistribution are settled. Use the private CLI for the supervised real trial. No live request, scheduler, service setup, public release or ML work was authorized by this acceptance.
