# Phase 5B · Corrections and retest

**31 December 2026 · Local candidate for review**

Branch `phase-5b-website` · tested implementation `7d224262be7d6c930e55e695e06839e31db7f1e4`. The review of [a5d2c39](05B-review.md) at handoff `291987d` withheld approval. Joy assigned the five corrections. See the [merge review](#merge-review) for the subsequent decision. A separate assignment is required for 5C.

[Run the local preview](05B-review.md#try-the-local-preview) · [Acceptance](05-acceptance.md) · [Continuity](05-continuity.md) · [Browser regressions](../../web/tests/browser/corrections.spec.ts)

## Reproduction and changes

The existing 18 frontend unit tests and 12 browser journeys had passed on the earlier implementation. The new tests at `c1b849f` exercised the unchanged original build. Twelve assertions failed across five findings. The 29-minute background control passed. Five boundary probes were rerun after fixing a Playwright request handler that initially tried to continue the same request twice. The browser harness now serves Python-validated bytes without asking the frontend parser to accept a document before the browser can test it.

| Finding and commit | Original behavior | Correction and observed result |
| --- | --- | --- |
| P1 · `33b81d6` · B08, B11 | A 300 ms initial read crossing midnight left the previous day’s “Closing today” visible even an hour later and after HTTP 304. The same gap affected grace, opening, aging and closing. | Sample the clock before painting a read transition, including 304. Derive the next boundary from that instant and subtract elapsed render time. Delayed reads spanning midnight, 07:30, session open, exactly 45 minutes and session close all passed. Replaying the original probe preserved the correct as-of heading for the next hour and through 304. |
| P2 · `14517a9` · B07 | Starting hidden missed the first long absence. A subsequently withdrawn publication remained visible. | Start the interval on mount and persisted restore when hidden. Simulated returns after 30 and 90 minutes each made exactly one additional request despite duplicate visibility events. HTTP 503 removed the issuer and recovery showed only the corrected result. At 29 minutes there was no extra request. |
| P3 · `e79590e` · B05 | Python returned HTTP 200 for a valid optional refresh at `2026-04-10T11:30+05:30`, but the browser rejected the entire file. | One schema for all instants accepts offset-aware minutes, seconds and up to six fractional digits. The actual Python reader and Chrome agreed on this sample. The original string survived 304 and disappeared on omission. Both versions also passed UTC and negative-offset checks. Missing offsets, bad dates and unsupported precision remain rejected. |
| P4 · `2f57cb9` · B09, B10 | Page two opened near its last row. Back jumped to the page top. | Pager transitions remember scroll and control ID. The destination focuses the first issuer. At 390 × 844 the original unfiltered journey placed row one 16 px below the top, then Back restored the Next button and scroll position of 6,328 px. Filtered mobile and 1440 × 900 journeys also passed Forward and Previous. An additional regression verifies the first surviving row when publication replacement removes the selected issuer and shrinks the list. |
| P5 · `7d22426` · B13, B14, B16 | The formula displayed two identical ₹98.00 prices alongside a nonzero movement. | Format each quote with its supplied numeric precision, and the published gain at the finer precision of the two quotes with a minimum of two places. Observed ₹98.004 − ₹98.00 = +₹0.004 and ₹99.999 − ₹100.012 = −₹0.013. Home, history and detail use the same gain formatter. The browser does not calculate the gain or change the percentage denominator. |

## Candidate verification

| Check | Result |
| --- | --- |
| Isolated Conda Python 3.12.15 | 4 preview checks in 0.42 s, also included in the full 852 passed in 62.28 s |
| Strict Phase 3B guard | Zero open implementation criteria |
| Fresh source archive, offline npm 11.21.3, Node 24.22.3 | 61 packages from the existing lock and cache. Strict TypeScript passed. Vitest passed 30 in 0.906 s. Vite built in 241 ms. |
| Installed Chrome 159, local preview | 26 journeys passed in 20.0 s including 14 correction cases. The layout journey includes 42 viewport probes and 20 automated accessibility scans. |
| Repetition | All 14 correction cases and four recovery journeys repeated three times. 54 executions passed in 23.0 s. These overlap the main suite. |
| Build and repository | Recursive comparison with the working build matched exactly. The lock, CSS, approved prototype, Python implementation, Python fixtures and preview server are unchanged. Static asset inspection found no sample issuers, operator paths, prototype controls or persistent storage code. |

An attempted copy of the ignored local dependency directory stalled while reading cloud placeholders. That copy was stopped. Verification instead used a fresh archive and the approved offline npm cache. No manual cloud access, changes to sync settings, new dependencies or downloads were needed.

### Reproduce

Use the [isolated C0 environment](05C-verification.md#c0--reproduce-from-a-known-revision) with a temporary seeded IPO_HOME and the [approved local tooling](05B-tooling.md). Here `npm` denotes the verified temporary CLI and populated session cache. Use the existing Conda environment, installed Chrome, empty user and global npm configurations and no live services. Run from the repo root with the candidate build in web/dist for the comparison.

```sh
set -e
python -m pytest -q --tb=short -p no:cacheprovider tests/test_5_preview.py
python -m pytest -q --tb=short -p no:cacheprovider
python scripts/check_3b_acceptance.py --require-closure
git diff --check 9473003...HEAD
git diff --exit-code 291987d..HEAD -- scripts tests src design web/package.json web/package-lock.json
root="$PWD"
temp="$(mktemp -d)"
git archive 7d22426 | tar -x -C "$temp"
(
  cd "$temp/web"
  export PYTHONPATH="$temp/src" PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
  export NPM_CONFIG_ENGINE_STRICT=true NPM_CONFIG_STRICT_PEER_DEPS=true NPM_CONFIG_IGNORE_SCRIPTS=true
  npm ci --offline --ignore-scripts --no-audit --no-fund
  npm run typecheck
  npm test
  npm run build
  diff -r dist "$root/web/dist"
  shasum -a 256 package-lock.json dist/index.html dist/assets/* dist/.vite/manifest.json
  npm run test:e2e
  npm run test:e2e -- --repeat-each=3 -g 'P[1-5] |late response|field withdrawal|deliberate rollback|visibility and persisted' --output=test-results/repeated
)
```

| Artifact | SHA-256 |
| --- | --- |
| package-lock.json | `b80e5a2f8e46e3061705dda92f64fc452525db9c6df176b2585c408aa2a6a2b4` |
| index.html | `de28cf1f72021f6819f1c89497771085d12fa219ab1ff4729ce1d937e2f7570c` |
| assets/index-D8JCQHIS.css | `620d48c8dd28a28349561450c7be882358875ea1ef61bbf3ea0a211e8f83073b` |
| assets/index-ajgULro9.js | `1cd6d2e2e16370eeda6f0b51d9728dd3d0bd5338ed83fee12af38a43564e48cf` |
| .vite/manifest.json (unserved) | `27fc6cfbc9b7e5f27ba15de7db8f460245f90979dba29f16da65a9ec0d23c4e7` |

## Merge review

On 31 December Joy requested review and authorized a PR and merge if the checks passed. The implementer reviewed [PR #9](https://github.com/InfPenguin37/ipo-intelligence/pull/9) against `9473003` and found no remaining blocker for local 5B. This review does not claim a second reviewer, functional acceptance of 5C or release approval.

The rerun used `a063e49d8358da97938eaf7c09ab029ea13702e6`. Its executable files matched `7d22426`. The commands above used a fresh source archive and the existing locked dependencies from the offline build. No new install was needed. The full Conda suite passed 852 tests in 70.50 s. The strict guard reported zero open implementation criteria. Strict TypeScript, 30 unit tests, 26 Chrome journeys in 21.0 s and 54 overlapping repeats in 24.1 s passed. All build hashes matched.

- B01–B06 cover the approved baseline, lock, isolated preview and publication contract. Reviewed the allowlist, conditional reads, byte checks, v1/v2 and P3 timestamp handling. Design, operator code and fixtures were unchanged.
- B07–B12 cover replacement, cutoff labels, tab return, routing and discovery. The P1, P2 and P4 regressions passed across delayed reads, withdrawal, restoration and shrinking history.
- B13–B17 cover detail, financials, milestones, listing results and unavailable forecasts. P5 retained fractional gains across all three displays. The Python publisher still owns the benchmark, calculation and summary.
- B18–B19 cover the design and handoff. The layout test checked 42 viewport combinations and 20 automated accessibility scans. Thirteen captures matched the original gallery byte for byte. The 390 px Methodology capture differed by 18 pixels with no visible layout change.
- B20 remains blocked until Joy assigns 5C. Preserve the limits below.

### Limits and handoff

No database or publication migration. Rebuild and restart a prior local preview to use the changed JavaScript. The three served static assets total 342,585 bytes. The previous uncompressed transfer concern for changed documents remains for 5C. Browser checks use fictional records, simulated visibility and controlled clocks. Real-device, Safari, VoiceOver, true zoom, load, transfer and hosting verification remain pending. Offline readers cannot learn of a new withdrawal until they reconnect. No live data, remote operation, ML, launch or further phase was activated.
