# Phase 5 · Continuity and execution prompts

**1 January 2027 · Phase 5C corrections verified locally.** Joy accepted the [local Phase 4 corrections](04-followup-review.md#local-acceptance) merged through PR #7 at `56a50a1` and [approved the design at 8a63979](05A-review.md#design-decision). Keep the symbol beside the name provisional. Joy assigned local 5B and authorized the scoped tools. Joy assigned local 5C and separately confirmed coding with Astra. This document grants no execution authority by itself.

Start at [the master order](README.md). Then read [owner decisions](03B-owner-decisions.md), [ML deferral](02-ml-deferred.md), [real lifecycle limits](03D-live.md), [Phase 4 evidence](04-closure-review.md), [publication](04-publication.md), [operations](04-operations.md), [Phase 5 brief](05-website.md), [register](05-acceptance.md) and the assigned milestone guide. Respect repository instructions and Joy's standing separate confirmation for Astra before starting or resuming coding. These prompts are for future assignments. Do not use plan approval as coding approval.

Current step · **Closed.** [Joy accepted Phase 5](05C-review.md#owner-acceptance) on 1 January 2027 after [PR #10](https://github.com/InfPenguin37/ipo-intelligence/pull/10) merged at `938d94a`. See [the master order](README.md#prompt-for-the-next-agent) for the next assignment. The remaining prompts here are historical.

## R0 · Review only

**Historical review instructions.** The [entry decisions](05-acceptance.md#entry-decisions) record the outcome. The following merged-baseline checks and prompt are retained for reference.

```sh
git status --short --branch
git show --no-patch --format='%H %P %T' 9e1f735
git diff --stat 98d5675..9e1f735
git diff --exit-code 34c1815..9e1f735
git diff --exit-code bed39b1..9e1f735 -- src tests scripts
git diff --stat 9e1f735..HEAD
```

During planning local main was stale at 8e1d2f4. The verified local origin/main was 9e1f735. The merged tree matched PR head 34c1815. The implementation was bed39b1. Report any newer changes separately and verify the tested code. Do not replace a working branch or silently review a stale local main.

1. Read the [register](04-acceptance.md), [original corrections](04-corrections.md), [earlier packet](04-corrections-review.md) and [closure evidence](04-closure-review.md). Check the 62 local claims individually. Reproduce the relevant commands in isolated temporary roots. Historical 780 passes are comparison evidence only.
2. Challenge P44–P51 through application entry points with additional variants. Include interruption plus missing current file and permission withdrawal, rollback plus stale activation, replacement of an active DB, repeated handoff, backdated first backup, delayed ingress, multi-resource reset during contention, tied live and milestone revisions, an explicit venue between calendar records, and a pre-listing opening at the IST day boundary.
3. Check the consumer boundary. Verify which field labels, dates, statuses, visibility, milestone roles, unknown sessions and unavailable reasons the public JSON can actually prove. Check v1/v2, due pending counts, same revision with a later activation, partial calendar grace, clock drift, field-level rights and privacy on malformed payloads. Ask whether a consumer could display an incorrect gain, falsely claim fresh coverage or expose revoked evidence.
4. Recheck interactions using fresh fixtures and independent connections where relevant. No live IPO providers, hidden data, external services, credentials, package downloads, deployment, model work or repository edits. No prototype. Report findings by severity with exact revision, source location, reproducible steps, expected and observed behavior, affected acceptance rows and proposed remedy. Document limitations even if no blocking findings arise.
5. Stop for Joy. If there is a blocker, keep 5A blocked and request a separate correction assignment. Once fixes are reviewed or findings resolved, record the actual review outcome and owner decision in the next authorized documentation update. Local Phase 4 acceptance and a separate 5A assignment are both needed. Never equate PR merge with either one.

### Copyable prompt for the immediate review

> Review Phase 4 as merged through PR #6 at 9e1f735, following R0 in docs/roadmap/05-continuity.md. Review the earlier findings and closure packet, validate the 62 local criteria, independently challenge P44–P51 and assess the data boundary for Phase 5. Run the relevant isolated checks. Give me the findings, evidence, outstanding risks and a recommendation on accepting local Phase 4. Keep this read-only. Do not fix code, start 5A, contact live providers, touch runtime data, install anything or make remote changes.

## Future branch and checkpoint procedure

- The original `phase-5-website` branch at `1cf5f2a` predates the corrections. After R04, verify the merged base includes the acceptance entry and run `git merge-base --is-ancestor 46eaca0 origin/main`. Use a fresh local prototype branch from the verified merge. Preserve all commits and unrelated changes. Avoid resets, forced updates or branch deletion.
- Keep planning documents in their own commit. Follow the [shared working agreement](README.md#working-agreement) and [test commands](05C-verification.md#c0--reproduce-from-a-known-revision). Use fresh fictional roots. Never install tools implicitly. No external preview, push, PR, merge, production data, live network collection or activation without specific authorization.
- Work in the numbered order within the assigned milestone. Before each section update the current step. After each section update this log and the affected acceptance rows, commit a small logical unit if authorized, and record the SHA in the next entry or milestone handoff. Keep earlier evidence. Do not mark unexercised criteria as passed.
- If interrupted, preserve the working tree and write the exact next action and command. Include staged and unstaged files, last successful check, unresolved failure and gates. Resume the same step. No guessing that a background run succeeded. Finish unrelated authorized checks when one dependency is missing.
- At each handoff identify the exact tested implementation SHA and any later documentation-only changes. Verify the diff. Evidence belongs in reproducible reports, not in a served directory. Do not misrepresent implementer checks as an independent review.

| Step | Revision / state | Evidence and exact next action |
| --- | --- | --- |
| Planning | 1cf5f2a | Phase 5 documents only. This branch predates the corrective pass. |
| R0 | Locally accepted 31 December 2026 | [H33–H39](04-postmerge-review.md) tested at c5e703e. [H40–H44](04-followup-review.md#local-acceptance) tested at 1d1b9c9 and retested at 46eaca0. Joy accepted the local result. R04 subsequently assigned. |
| R04 | Assigned 31 Dec 2026 | Fresh branch `phase-5a-prototype` from `56a50a1`. Only [A0–A8](05A-prototype.md). Stop for design review. |
| A0 · 31 Dec 2026 | From 56a50a1 | Verified base, full pytest 848 passed, strict guard passed. [Inventory](05A-design.md). A01–02. Next annotate layouts. |
| A1 · 31 Dec 2026 | From 643fa38 | [Annotated layouts and paths](05A-design.md#a1--layouts-and-journeys) for A03. Next build tokens and components. |
| A2 · 31 Dec 2026 | From 4c3744f | [Component sheet](../../design/phase-5/sheet.html) and local CSS. A04 awaits measured visual checks. Next create shared examples. |
| A3 · 31 Dec 2026 | From 9d6f2b5 | Shared [examples](../../design/phase-5/examples.js), 18 scenario states with stable IDs. Node syntax and uniqueness checks passed. A05 awaits network evidence. Next build screens. |
| A4 · 31 Dec 2026 | From bf83f83 | Home, Open, Upcoming, detail, results and methodology routes assembled. node --check design/phase-5/app.js passed. A06–11 await interaction checks. |
| A5 · 31 Dec 2026 | From dafcc29 | Added partial, overdue, calendar failure, unavailable, invalid and bounded loading states. Confirmed JavaScript syntax. A12 awaits browser exercises. |
| A6 · 31 Dec 2026 | From e68e1ea | Chrome developer walkthrough starting at e68e1ea. Fixed menu glyph, cell widths and scenario transition. node design/checks/phase5.mjs passed all seven. A06–13. Next capture and check layouts. |
| A7 · 31 Dec 2026 | From 25a87de | Fixed narrow result cells, enlarged navigation, stale wording and pending return. Seven walkthroughs, 110 layout checks and 30 screenshots passed. [Evidence](05A-evidence/README.md) · A04, A05, A14. Next run C0 guard and prepare review. |
| A8 · 31 Dec 2026 | From 8a63979 | [Review and reproduction](05A-review.md) for 8a63979. C0 passed 217 CLI and tracking, 236 Phase 4, full 848, strict guard zero open. A15 complete. Wait for A16 before any further work. |
| A16 · 31 Dec 2026 | Accepted · 8a63979 | Joy approved the phone and desktop design. Symbol reconsideration deferred. Verified `git diff --exit-code 8a63979..bc28ef0 -- design docs/roadmap/05A-evidence`. |
| B0 · 31 Dec 2026 | Preparation from bc28ef0 | [Version and permissions proposal](05B-tooling.md). Node 24.24.0 present. npm, tsc and Vite absent from PATH. No installation. Next check B01 and B02 before starting B1. |
| 31 Dec · B0 | c5cffa2 from 9473003 | 5B and named tools approved separately. Design matches 8a63979. C0 isolated Conda passed 217 CLI/tracking (11.78 s), 236 Phase 4 (28.50 s), 848 full (61.66 s), strict guard zero open. [Lock review](05B-tooling.md). |
| 31 Dec · B1 | 7ededfc from c5cffa2 | Reviewed lock installed 62 packages with scripts disabled. App Node 24.24.0 rejected Rolldown signing. Existing local Node 24.22.3 built the shell. Four raw HTTP tests passed, including replacement and conditional failures. |
| 31 Dec · B2 | c9059b5 from 7ededfc | Both untouched fixtures passed byte verification. Four contract tests passed plus 13 Python-validated fictional variants including revisions, delayed receipts and absent fields. |
| 31 Dec · B3 | 3410b95 from c9059b5 | Seven unit tests passed. History matches Python 25 verified and 3 due across two pages. Covered exact IDs, non-unique names, exception groups, range errors, zero and both sort directions. |
| 31 Dec · B4 | 0480c0d from 3410b95 | 17 unit tests passed. Inspector parity on multi-day sessions and calendar cutoff, exact 45 minute and New Year boundaries, bounded loads, old completions, rollback and denial. |
| 31 Dec · B5a | d9f6b42 from 0480c0d | Playwright and axe selected different core types. Reused the locked runner core 1.65.2 for both. Only the duplicate 1.66.1 disappeared. Keep original Python JSON bytes. Full browser matrix passed on working tree, candidate retest due B6. |
| 31 Dec · B5b | a5d2c39 from d9f6b42 | Built all six route families. Fixed double Back focus handling, Escape with search text, search naming and narrow table spacing. npm run build, npm test (18) and npm run test:e2e (12 in 14.2 s) passed. 42 viewport checks plus 20 automated accessibility scans. See B06–B17. |
| B6 | From a5d2c39 | 31 Dec 2026 · [Candidate evidence, commands and limits](05B-review.md) · [Gallery](05B-evidence/README.md). B01–B19. C0 passed 217 CLI/tracking, 236 Phase 4, 852 full, strict guard 0 open. Offline clean build identical, 18 unit, 12 browser and 12 repeated browser executions passed. B20 awaits a separate assignment. |
| 31 Dec · 5B review retest | From 291987d | Original a5d2c39 assets matched hashes. New corrections.spec.ts checks reproduced 12 failures across P1–P5. The 29-minute control passed. Five clock probes reran with a single request handler to exclude a Playwright fallback error. No source changes in this checkpoint. |
| 31 Dec · P1 | From c1b849f | npm run build and Playwright selection P1 plus clock-only boundaries passed 7/7. Both 200 and matching 304 now refresh the display clock before paint. |
| 31 Dec · P2 | From 33b81d6 | npm run build and Playwright P2 plus visibility and persisted restoration passed 4/4. Hidden at load and restore now starts a timed interval. |
| 31 Dec · P3 | From 14517a9 | Both formats accept offset-aware minutes throughout, including the optional next refresh. Validated the same minute sample in Python and Chrome. 20 unit and 2 focused browser cases passed. |
| 31 Dec · P4 | From e79590e | Five browser checks passed across explicit Next, Previous, Back, Forward, filtered return and a disappearing issuer. Pager focus and scroll use the same navigation path as row links. |
| 31 Dec · P5 | From 2f57cb9 | 30 unit cases and 3 focused browser journeys passed. The original price pair renders ₹98.004 − ₹98.00 = +₹0.004. Detail, Home and history share the formatting rule. |
| 31 Dec · 5B corrections retest | From 7d22426 | [Retest and reproduction](05B-corrections-review.md) · 852 Python tests, 30 frontend unit tests, 26 Chrome journeys and 54 repeated checks passed. Strict 3B guard zero open. Byte-identical static build. |
| 31 Dec · 5B merge review | a063e49 | [Reviewed P1–P5 and B01–B19](05B-corrections-review.md#merge-review). All 852 Python, 30 unit, 26 browser and 54 repeated checks passed. Joy authorized PR and merge after review. |
| C0–C5 | Assigned | [Verification guide](05C-verification.md). Only local checks, using the existing toolchain. Stop for review before any remote action. |
| 31 Dec · 5C assignment | From 0f030bc | Verified PR #9 merge, clean tree and unchanged executable diff from a063e49. Started 21:52 IST on phase-5c-verification. |
| 31 Dec · C0 | From dbf1be7 | [Baseline](05C-review.md#baseline) passed. 217 targeted, 236 Phase 4, 852 full, guard 0 open, unit 30, browser 26. Both fixture smoke checks passed. |
| 31 Dec · C1 | From fe3fce0 | Truth cases 10 and unit 30 passed. Added independent results, later return, missing final and boundary fixtures. |
| 31 Dec · C2 | From 8e07779 | [Combined checks](05C-review.md#c2--combined-journeys) passed 11 plus 57 repeats. No product failures. |
| 31 Dec · C3 findings | From 2d2a838 | npm run test:e2e -- access.spec.ts on 2d2a838. Native zoom and keyboard passed. Field edges measured 1.75:1. Sorting left the live summary unchanged. |
| 31 Dec · C3 | From eedcebf | [Chrome and keyboard evidence](05C-review.md#c3--browser-and-accessibility). Fixed contrast, announcement, duplicate close and Back focus. 7/7 including zoom. SafariDriver permission and human review pending. |
| 31 Dec · C4 pilot | From bcf6fbc | Pilot at bcf6fbc. Mobile cold Home LCP measured footer at 2240 ms, useful list 3237 ms. CLS 0.202. Compression and loading stability tests failed as expected. |
| 31 Dec · C4 remedy | From f9e554d | Preview now compresses the static shell once per start and reserves space while loading. JSON bytes and tag unchanged. Five HTTP checks and the loading regression passed. |
| 31 Dec · C4 load reproduction | From f9eb8e5 | Native lab passed on f9eb8e5. J14 failed twice with ECONNRESET during the 25-client burst. Python accept backlog was 5. |
| 31 Dec · C4 concurrency fix | From a9236f1 | 25 clients then exposed an unlinked descriptor during replacement. Deterministic test failed 503 before remedy. Raised accept backlog, bounded reopening and tested denial. 9 Python and three 1285-read J14 runs passed. |
| 31 Dec · C4 | From 84bda08 | [Measured performance](05C-evidence/lab.md) from 84bda08. 60 lab visits passed. Highest mobile p75 LCP 2.080 s. Cold bodies 255573 bytes. Changed JSON exceeds the repeat assumption. |
| 31 Dec · C5 recovery | From e1fb2f9 | J16 passed through real CLI. Stop 1.69 ms, rejected candidate 63.23 ms, v2 redisplayed in 251.60 ms total. Document inode, modification time and bytes unchanged. |
| 31 Dec · C5 pager retest | From f0b3b93 | Two clean builds matched. Browser 52/54 on f0b3b93. Page text matched visible and hidden versions. Explicit pager and announcement assertions passed 9/9 across three rounds. |
| 31 Dec · C5 local handoff | From fc7e203 | [Final verification](05C-review.md#decision) passed 857 Python tests, 30 unit tests, 54 Chrome journeys and 57 overlapping repeats. Strict guard zero open. C09, C13 and C14 passed. C06–C08 and C15 remain open. |
| 1 Jan 2027 · Keyboard review | dd6892c, assets fc7e203 | [Walkthrough and K1 reproduction](05C-review.md#keyboard-review-follow-up). B09 reopened and C07 failed on both widths. Safari session refused. VoiceOver remains pending. Next use the isolated local preview to retest Back after slash search. |
| 1 Jan 2027 · K1 regression | From e552805 | Joy separately confirmed coding. On e552805, offline build identical to fc7e203. Chrome reproduced both deep row failures, reflow, Change IPO, missing pager and hidden menu target in search-focus.spec.ts. |
| 1 Jan 2027 · K1 correction | From fe2cc0d | Capture dialog origin before focus moves. Verify return scroll, reveal a moved target and recover to available controls. Two more failures for unfocused scrolling and missing detail reproduced and fixed. TypeScript and three rounds of eight browser cases passed (24 in 12.7 s). |
| 1 Jan 2027 · K1 verification | From 5af1cc2 | [5af1cc2 evidence](05C-review.md#k1-handoff). B09 passes. TypeScript, 30 unit, 62 browser, 81 repeats, Conda 857 and strict guard passed. Two builds matched. Interactive phone and desktop Back restored identical row positions. Full lab and three traffic rounds passed. |
| 1 Jan 2027 · Pre-merge review | From 2e87f2e | [K2–K4](05C-review.md#pre-merge-review-at-2e87f2e) reproduced on two widths. Reopened B09 and failed C07. Build matched, 30 unit, 62 browser, 857 Conda and strict guard passed. Hold PR and merge. |
| 1 Jan 2027 · Personal-use retest | From 7904d93 | [K2–K4 retest](05C-review.md#personal-use-retest). Four failures before the fix. Build, 30 unit, 67 browser, 96 repeated and 857 Python checks passed. B09 and C07 pass. C08 optional. C06 and C15 still open. |
| 1 Jan 2027 · Owner decision | PR #10 · 938d94a | [Accepted by Joy](05C-review.md#owner-acceptance) with unverified Safari and optional VoiceOver. No real-data release. |

Add one row per executed section. Use the format “date · section · SHA · actual changes · command and result · acceptance IDs · remaining blocker · next command”. Never include credentials, raw responses or personal paths.

## Prompt for Sol · 5A only after R0, acceptance and assignment

Historical prompt for the completed prototype. Do not restart 5A from this instruction.

> Implement only Phase 5A from docs/roadmap/05A-prototype.md, A0 through A8. Read the master roadmap, 05-continuity, 05-website, 05-acceptance, final owner decisions, ML deferral and Phase 4 contract first. Verify the further Phase 4 review, Joy's local acceptance and this 5A assignment before coding. Start from the verified corrective merge using the branch procedure above. Preserve earlier history.
>
> Produce one polished, locally clickable mobile and desktop prototype with fictional data, a fixed IST review day and realistic missing, stale, partial and corrected examples. Use the light financial-publication direction. Prioritize closing-today and open IPOs, then the next openings and latest verified gains. Use sortable lists, one searchable Listing results page, a reserved unavailable forecast section on every detail and a separate unavailable accuracy section on results. Demonstrate all seven walkthroughs. Preserve exact screenshot evidence, the design revision, a preview command and a short walkthrough in 05A-review.md.
>
> Work only on isolated prototype assets, design checks and planning evidence. No production frontend, package installs, live sources, activation, ML, user runtime data, Streamlit changes, external hosting, push, PR or merge. Use separate logical commits and update continuity and acceptance after every section. Finish all authorized checks, record blockers exactly and stop for Joy's explicit design review before 5B.

## Prompt for Sol · 5B and 5C after design approval

Historical prompt. 5B merged and local C0–C5 ran. Follow the current step above for the remaining checks.

> Implement Phase 5B and 5C in the order B0–B6 then C0–C5 from docs/roadmap/05B-website.md and 05C-verification.md. Read the master roadmap, continuity, product contract, acceptance register, Phase 4 publication contract and the approved 5A review first. Verify the exact approved prototype SHA and authorization for these milestones. Complete the package inventory and get separate named approval before downloading or installing anything. If permission is missing, complete independent planning work and pause before installation.
>
> Build the approved static React and TypeScript site. Use only the validated fictional current.json through the independent same-origin reader. Preserve private Streamlit, historical data, rights controls, the ₹0 constraint and ML deferral. Keep the public bundle free of prototype fixtures, credentials and operator logic. Verify the observed behavior against Python at the same cutoff. Exercise S01–S20 and J01–J16 with browser evidence and root-cause regressions. Run the clean build, focused tests, full Conda suite and strict guard. Update continuity and acceptance after every section, maintain separate commits, and document tested SHAs, screenshots, measured performance, accessibility, limitations and rollback.
>
> Do not contact IPO providers, change user runtime data, publish, activate automation, push, raise a PR, merge or proceed to Phase 6. Stop for independent review once all authorized work is evidenced or a genuine blocker remains. Do not claim independent or owner approval.

If Joy assigns only 5B, remove 5C from the assignment and stop at B6. If only 5C is authorized, verify the existing 5B candidate before running C0. A partial handoff never authorizes the next stage.
