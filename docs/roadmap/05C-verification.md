# Phase 5C · Verify the local preview and prepare the decision

Joy assigned local 5C after PR #9 merged. Run C0–C5 on a fresh local branch from `0f030bc`. Use fictional publications, offline tooling and disposable profiles only. Keep missing manual evidence open. Read [5B](05B-website.md) and the [scenario catalogue](05-website.md#4--shared-fictional-scenario-catalogue).

**Verification record.** See the [corrected candidate at 5af1cc2](05C-review.md#k1-correction-and-verification), [updated repeat selection](05C-review.md#candidate-commands), [original handoff](05C-review.md#decision) and [manual checks](05C-review.md#c3--browser-and-accessibility). When reproducing, add the [C2 repeats](05C-review.md#c2--combined-journeys) and [C4 lab and traffic commands](05C-review.md#c4--performance-privacy-and-transfer) to the standard browser run.

## C0 · Reproduce from a known revision

Record code SHA, prototype approval SHA, branch, uncommitted changes, interpreter, OS, browser versions, node and package manager versions, dependency lockfile hash, display size, clock and network conditions. Distinguish the previous 780 passing tests from new results. Use the existing Conda environment. Never point a process at a personal database.

Run from the repository root. For the full suite use a fresh scoped shell so manual switches do not affect the tests.

```sh
conda activate ipo-intel
git status --short --branch
git log -1 --oneline
git merge-base --is-ancestor 9e1f735 HEAD
(
  set -e
  export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
  export IPO_HOME="$(mktemp -d)"
  export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
  cp -R seed "$IPO_HOME/"
  unset IPO_ENABLE_SCRAPERS IPO_ENABLE_AUTOMATION
  python -m pytest -q --tb=short -p no:cacheprovider tests/test_pipeline_cli_app.py tests/test_tracking.py
  python -m pytest -q --tb=short -p no:cacheprovider tests/test_4_*.py
  python -m pytest -q --tb=short -p no:cacheprovider
  python scripts/check_3b_acceptance.py --require-closure
)
git diff --check
git diff --cached --check
git diff --check 9e1f735...HEAD
```

These are local tests with controlled transport. Do not enable a real network adapter. Phase 5B added a dedicated `tests/test_5_preview.py` covering isolation, publication parity, routing boundaries and negative responses. Ensure new tests run under the default Python suite without requiring an npm installation or a built dist. Supply a temporary minimal asset tree for Python-only tests. Reserve integrated build checks for the browser suite.

### 5A only · review the isolated prototype

```sh
python -m http.server 4172 --bind 127.0.0.1 --directory design/phase-5
```

Use a dedicated prototype folder containing only shareable sample files, no links to other directories. Check http://127.0.0.1:4172/ with a fresh local browser profile. The planning environment included Chrome and Safari. Use available local browser tooling or browser inspection. Record manual results if automation is unavailable. Do not assume an editor-bundled tool will exist on another machine. No downloads or npm work in 5A. Stop the preview after testing and give Joy the restart command.

### 5B–5C only · verify an approved toolchain

After named dependency approval, from a clean disposable checkout use the approved lockfile and package manager. The first approved installation creates the lockfile under 5B. Do not silently regenerate it during verification. A clean install must use an isolated checkout because npm ci replaces its node_modules.

```sh
cd web
node --version
npm --version
npm ci --offline --ignore-scripts --no-audit --no-fund
npm run typecheck
npm test
npm run build
npm run test:e2e
cd ..
```

Use approved installation settings, including the reviewed lifecycle-script policy. The browser command owns an isolated loopback server, a temporary fixture location, clock controls and cleanup. It must not use an existing user's server or browser profile. No browser binary download during tests. A local browser executable is configurable via the test runner. Document any unapproved dependency, incompatible toolchain or unavailable browser as blocked with alternatives attempted.

Example manual functional smoke test after 5B. Use a separately scoped shell, a new root and the approved fixtures. An old fixture on the real clock may legitimately show stale status. For deterministic fresh cases freeze the clock in the test harness before navigation. Do not ship a visitor-selectable clock.

```sh
conda activate ipo-intel
(
  set -e
  export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
  export IPO_HOME="$(mktemp -d)"
  export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
  export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
  sample="$IPO_HOME/current.json"
  cp tests/fixtures/hosting/publication-v2.json "$sample"
  python -m ipo_intel.hosting_cli publication-check --input "$sample"
  python -m ipo_intel.hosting_cli publication-inspect --input "$sample" --as-of 2026-04-10T10:00:00+05:30
  python scripts/preview_phase5.py --dist web/dist --publication "$sample" --port 4173
)
```

The preview server is restricted to loopback and one explicit publication. Test the oldest supported file in a separate temporary root. Verify each command as written. If a command changes during implementation, update both the guide and the evidence.

## C1 · Build a truth table outside React

Generate immutable expected results from the Python publication validator, inspector and controlled fictional records in a temporary directory. Fix source time, receipt time, publication cutoff, activation time and visitor time separately. Compare UI text and accessible labels against known answers before and after replacements. Do not use the component's formatting function to calculate its expected answer.

| Check | Required observation |
| --- | --- |
| Identity | Same name twice, updated issuer name, identical name with different dates, amended dates, absent ID, invisible settled offer. Deep links keep the exact published key and never select a neighbour. |
| Pricing | Dual pending, NSE-only, confirmed BSE-only, ambiguous venue. No close or band substitute. Browser uses verified fields only. |
| Arithmetic | ₹98 to ₹120 gives +₹22 and +22.45%. ₹98 to ₹121 gives +₹23 and +23.47%. ₹100 to ₹94 gives −₹6 and −6%. Flat, zero denominator, negative inputs and tiny nonzero values remain distinct. |
| Summary | Use the controlled four verified examples with the original ₹22 example, ₹100 to ₹94, flat ₹100 and ₹0 to ₹10. Expect 4 verified, 2 positive, 1 negative, 1 flat, 3 percentages, mean +5.48%, median 0%. Add two due pending and one future unresolved. Expect exactly 2 due. Filtering losses shows 1 row with the 4-result summary still labelled overall. |
| Freshness | At 07:29:59 IST the prior daily boundary still applies. At 07:30:00 today's 07:00 boundary applies. During an evidenced session 44:59 is below threshold and 45:00 is stale. At session close stale-in-session indicators stop. Keep receipt times visible. Check a documented open missing from one session. |
| Versions | Use v1 unverified activation, v2 calendar receipts, unsupported major, bad optional property, unknown nested property, duplicate key, invalid time, future activation and same-semantic-revision reactivation. No invented calendar timestamps. |
| Demand and statements | 12× → 0× → 12× distinct revisions, retry of the middle event, simultaneous omitted field, zero, loss, unknown unit, different reporting periods and missing final. No chart interpolation or erased sign. |

## C2 · End-to-end failure and recovery combinations

Each row uses one shared timeline with an explicit before, failure and recovered assertion. Use deterministic event barriers or an intercepted request resolved by the test. No arbitrary sleeps. Test both the browser's state and what it requested. Include all S01–S20. Keep test transport and clock controls outside the shipped build.

| ID | Simulate | Expected outcome |
| --- | --- | --- |
| J01 | Busy home → detail → Back → empty calendar → later partial | Correct row and scroll restored. No-open and incomplete are different. |
| J02 | Dated upcoming offer moves, offer renamed, same-name issuer added | Bookmark stays on correct ID. Dates and group change together. |
| J03 | Reversed date filters, tied sort keys, page 2 and a shrinking snapshot | Accessible validation, null last, stable ID order, clamped page and separate overall summary. |
| J04 | Navigate to B while A was selected. Finish an obsolete slow success or timeout after the new result. | No stale A flash, lost selection, old error or stale summary. |
| J05 | Healthy → timeout → day rollover → retry → corrected publication | Age and outage remain visible. No fake “today”. New values and times replace old ones together. |
| J06 | Initial offline load, missing file, permission withdrawal after success, Back and re-entry | No fabricated zero. No old body, cached disclosure, hidden issuer or previous-source value after explicit denial. Valid recovery restores only authorized fields. |
| J07 | Valid 200 → matching 304 → mismatched 304 → same semantic revision at a newer activation | Conditional reuse only with validated matching bytes. New activation is respected. |
| J08 | Dual pending → ₹22 → ₹23 → pending after amendment → explicit rollback with newer activation | One revision per screen. No alternate-exchange substitution or browser-side calculation. No old history available to readers. |
| J09 | Two subscriptions share a timestamp, financials are partial, permission withdrawn for one field | Correct carried flags, original provenance and unit scope. Withheld field fully removed. |
| J10 | Same final and daily milestone, missing earlier observation, absent session start, session ends | Single combined event, missing remains missing, precise age semantics and readable table. |
| J11 | Wrong schema, nested personal marker, malformed UTF-8, damaged JSON, duplicate key and conditional GET | Python reader refuses invalid bytes before ETag or body. Client cannot render invalid allowed-shape data as a current result. |
| J12 | Reload deep URL, invalid ID, query containing markup, private file path, encoded traversal and POST | Text remains inert. No private file, directory listing, privileged action or server-side exception detail. |
| J13 | Calendar rollover across New Year with client outside India and a second clock in IST | Matching published dates, pending membership and grace boundaries. |
| J14 | Twenty-five clients browse during atomic replacement, then 50 under simulated upstream failure | Every response is a coherent approved revision or a controlled unavailable response. No new collection or business write. |
| J15 | Forecast and accuracy withheld, signed and zero observations, keyboard-only navigation, 320 px width | Both explanations discoverable. No numerical forecast placeholders. Every action reachable and labelled. |
| J16 | Load v1, switch to v2, simulate failure of the new static build and restore the previous tested asset directory | No data rewrite, collection request or unsupported browser cache. Document first-release fallback if there is no previous site. |

Repeat race, withdrawal, revalidation and rollback selections at least three times. A flaky failure counts as unresolved until reproduced, explained, fixed and rerun. Retain a permanent regression for every product defect discovered. Avoid changing expected results just to match the UI.

## C3 · Browser, visual and accessibility evidence

- Test actual built routes at 320 × 568, 390 × 844, 768 × 1024, 1024 × 768 and 1440 × 900 CSS px. Include mobile landscape and true browser zoom at 200%. Test narrow reflow at 320 CSS px. Emulation alone cannot certify a real phone. Name the browser, OS and whether each run was emulated.
- Compare Home, Open, Upcoming, both open and settled detail, Results and Methodology to the approved prototype at the same clock and widths. Review loading, empty, long issuer, large Indian-grouped amounts, loss, pending, stale, missing, unavailable and error screenshots. Confirm no horizontal document scroll, clipping, layout jump, hidden source detail or inaccessible mobile-only action.
- Exercise real Chrome and Safari where available. Run automated checks with the approved accessibility tool on every primary route plus menus, expired data, disclosures, unavailable states and filtered results. Review reported violations individually. No unresolved WCAG 2.2 AA failures for a full pass.
- Manually use keyboard alone through all seven 5A tasks. Test skip link, logical heading hierarchy, native table captions, sort announcements, labelled search and ranges, Escape, focus restoration, mobile navigation, browser Back and error recovery. Use real VoiceOver with Safari where available. Verify screen-reader reading order, sources, negative and zero values, IST and unavailable panels. A DOM tree or automated scan cannot establish a screen-reader pass. Do not change a user's system settings without authority. If manual assistive technology evidence is missing, leave that row pending.
- Minimum contrast targets are 4.5:1 for normal text and 3:1 for large text and essential non-text UI. Test focus visibility and obscuration, distinguish states without colour, support reduced motion, no hover-only interactions and readable alternatives to graphics. Announce material updates once without announcing a ticking clock.
- Use explicit severity. Block on incorrect values, leaked data, inaccessible primary tasks, unstable routes, stale/current confusion or a broken release build. Record smaller visual issues with owner and retest step. No visual or production approval by inference.

## C4 · Performance, cost and separation

Measure the built site on loopback. Establish one repeatable mobile lab profile (390 × 844, 4× CPU slowdown, 1.6 Mbps down, 750 kbps up and 150 ms latency) and one unthrottled desktop profile. Use five cold and five warm runs per profile for direct entry to Home, a detail and Results. Record actual applied settings, route, revision, sample size, medians, p75 and worst case. Use supported browser performance observers or a trace for LCP and layout shift with appropriate session windows. Record unavailable instrumentation explicitly. Use repeatable search, sort and navigation tasks for interaction latency. Treat lab interactions as proxies. Field LCP, INP and CLS remain pending without actual field data. Do not add tracking to collect them.

Target LCP ≤ 2.5 s, CLS ≤ 0.1 and eventual INP ≤ 200 ms at p75 per form factor. Separate shell timing from useful data appearing. Flag empty-shell successes and investigate regressions before claiming readiness. Distinguish compressed file size from measured transferred bytes. Report initial requests, warm requests, shell assets, JSON body, time to first usable list and interaction latency. Compare measured assets to the Phase 4 500 KiB cold and 50 KiB repeat assumptions. Explain deviations and optimize before proposing more capacity. Keep the snapshot separate and flag a compressed snapshot above 1 MiB for a later partition decision.

Replay the Phase 4 local traffic shapes with 10/25/25/50 concurrent clients and 10/25/250/1,000 document reads. Distinguish protocol clients from actual browser journeys. Report status counts, byte totals, p50/p95 and failures. Use at least one browser for navigation while concurrent clients revalidate. Block all non-loopback browser and server requests. Verify zero upstream calls, zero business writes, no direct browser database use and no models. Confirm no extra network request for ordinary filter, sort, page or route changes. Recalculate all four transfer scenarios using actual measured asset sizes and document reads, including failed attempts and no-cache assumptions. Show uncertainty. Hosting qualification and provider quotas remain outside local acceptance.

## C5 · Final packet and rollback

1. Rebuild in a clean disposable checkout with the approved lockfile. Compare asset manifests. Investigate differences. Inspect browser requests, response headers, rendered markup, generated assets and error output for private markers, fixtures, paths, source URLs and tokens. Keep traces and reports out of the public root.
2. Test reverting to a prior known-good static build with the same permitted document. If this is the first build, rehearse reverting to a local unavailable page or stopped preview without touching Streamlit, the writer or publication. Never roll back source permissions to recover a display. Record the procedure and time.
3. Rerun the entire verification command set on the candidate revision. Record every suite separately, including skipped checks. Confirm no unverified source change between tested code SHA and handoff. Check each acceptance row individually and attach evidence. Do not describe the local frontend as deployed or approved.
4. Deliver `05C-review.md` with actual start/finish, candidate and design SHAs, commands, environment, scenario matrix, annotated screenshot index, network and accessibility findings, lab data, costs, false starts, outstanding risks, rollback and the next decision. Update the master roadmap and continuity. Stop for independent review and the owner's decision. No PR, push, release, deployment or Phase 6 without separate authority.
