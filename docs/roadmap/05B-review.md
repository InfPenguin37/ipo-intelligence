# Phase 5B · Local website review

**Historical packet.** The [P1–P5 retest at 7d22426](05B-corrections-review.md) identifies the current local candidate. The original gallery and measurements below describe a5d2c39.

**31 December 2026 · Implementer evidence only.** Candidate `a5d2c397d1a901f3be2a970bd2fc70842a7fb5a0` on `phase-5b-website`. [Phone and desktop gallery](05B-evidence/README.md) · [Register](05-acceptance.md) · [Continuity](05-continuity.md) · [Tool decision](05B-tooling.md).

PR #8 merged at `9473003bc22ca60a662b7d8c7dba174116fa1e8a`. The design and 5A evidence match Joy’s approved `8a63979`. Commits in order were `c5cffa2` (plan), `7ededfc` (build and loopback), `c9059b5` (publication), `3410b95` (routes), `0480c0d` (time and replacement), `d9f6b42` (test harness) and `a5d2c39` (reader screens and browser checks). The handoff adds documents and screenshots only. B01–B19 have local evidence. **B20 is blocked** pending separate 5C assignment. No independent approval, owner acceptance, hosting qualification or launch decision is recorded.

## Try the local preview

Use the already built `web/dist` on this checkout or reproduce the build below first. From the repository root in a shell with the existing Conda environment available, create a new disposable sample. No package manager is needed to serve a completed build.

```sh
conda activate ipo-intel
(
  set -e
  export PYTHONDONTWRITEBYTECODE=1 IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
  export IPO_HOME="$(mktemp -d)"
  export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
  export PYTHONPATH="$PWD/src:$PWD/web/tests"
  sample="$IPO_HOME/current.json"
  python -c 'from scenarios import scenario, encode; import sys; sys.stdout.buffer.write(encode(scenario("busy")))' > "$sample"
  python -m ipo_intel.hosting_cli publication-check --input "$sample"
  python -m ipo_intel.hosting_cli publication-inspect --input "$sample" --as-of 2026-04-10T11:00:00+05:30
  python scripts/preview_phase5.py --dist web/dist --publication "$sample" --port 4173
)
```

Open [Home](http://127.0.0.1:4173/#/), [demand](http://127.0.0.1:4173/#/ipo/fictional%3A6), [verified result](http://127.0.0.1:4173/#/ipo/fictional%3A20) or [listing history](http://127.0.0.1:4173/#/results). Use the printed 127.0.0.1 address. For a port conflict pass `--port 0` and use the chosen port. Ctrl-C stops the preview. For the unmodified Phase 4 samples, substitute `cp tests/fixtures/hosting/publication-v1.json "$sample"` or v2 for the generator, and inspect at `2026-04-10T10:00:00+05:30`.

The sample is fictional and dated **10 April 2026**. The browser uses its actual clock, so expect overdue and as-of labels today. The gallery uses Playwright clock control. No simulation switch ships. The busy sample passed the validator and inspector with 43 issuers, fresh calendar and one stale retail reading at 11:00 IST. Both original fixture inspections reported an overdue calendar. V1 reported unverified activation, v2 verified. Loopback smoke with port 0 returned 200 on Home and data GET/HEAD, 404 on traversal, build manifest and source, and 405 on POST. The test stopped the server and verified unchanged publication bytes.

Serve only the reviewed build and approved fictional file. Assets are loaded once from a single-entry manifest. Restart after rebuilding. A new current.json can replace the old file atomically, outside dist, without a rebuild. Use **Check for updates** to read it. On a bad build stop the preview. There is no earlier functional release. Restore a tested build in a separate clean directory before restarting. Never restore a previous data file to bypass a withdrawal. No database migration, writer change, account, service or scheduled process is needed. Streamlit, models, history and the operator store are unchanged.

## What was exercised

| Area | Evidence at the candidate |
| --- | --- |
| B01–B04 | Exact pins and lock under web. One loopback reader, explicit paths, no directory tree, source maps or wildcard CORS. Four Python tests run without Node. Static paths are exact. Data is opened without following links on each read. |
| B05–B08 | Strict nested Zod schemas for v1/v2 and a frozen read model. Conditional reads go through Phase 4 Python checks before HTTP 304. The browser checks exact response identity, UTF-8, SHA-256 tag, schema and activation. Seven clocks compared with the Python inspector. Covered microseconds at 45 minutes, 07:30, session end, a missing start and New Year. |
| B09–B12 | Fragment-only routes, search and comparison controls. The busy sample showed two closing, six open, first five on Home, three next openings and three recent results. Covered empty, partial, failed, expired, ambiguous name, rename, long name, direct URL, Back focus and page clamping. No new requests during ordinary browsing. |
| B13–B15 | Tested 12× to 0× to withheld, carried stale retail, −1×, unknown financial unit, negative PAT, three milestone events including a combined daily and final close and delayed receipt. Tested change of issuer during timeout. Removed fields and denied documents disappear from the rendered page including disclosures. |
| B16–B17 | 25 verified and 3 pending on two pages. A separate four-result case returned two positive, one negative, one flat, two due pending, three percentages, +5.48% mean and 0.00% median. Filtering to one loss preserved the whole-file totals. ₹98 to ₹120 gave +₹22 and +22.45%. A correction to ₹121 gave +₹23 and +23.47%, followed by pending and a later activation with older cutoff. Accuracy and forecasts remained unavailable. |
| B18–B19 | [Comparison by screen](05B-evidence/README.md). Tested 320×568, 390×844, 768×1024, 844×390, 1024×768 and 1440×900 CSS pixels. No horizontal document overflow in 42 combinations. Twenty axe scans covered seven views at two widths, navigation, search, expanded long-name detail, filtered history, expired and unavailable. No violations under the configured WCAG A and AA tags in that pass. |

The browser tests use ISO clocks with the viewer timezone set to America/Los_Angeles. Local browser profiles and server ports are temporary. The fictional generator derives test-only examples from the checked-in v2 file and validates them with Phase 4. Python owns source policy, duplicate-key rejection, semantic digest, venue eligibility, arithmetic and summary. The browser never fills an omission from an older snapshot. It keeps one in-memory snapshot when no response arrives. HTTP denial, malformed responses, redirected requests, mismatched conditional tags and activation regression clear the view. A disconnected tab cannot learn about a later withdrawal until it reconnects.

## Reproduction and measurements

macOS 27.0.1 arm64, Python 3.12.15 in ipo-intel, Node 24.22.3, temporary npm 11.21.3, installed Chrome 159.0.8154.113. No global installs or browser downloads. Exact pins are in [package.json](../../web/package.json). Only registry resolution and approved dependency acquisition used the network. Tests use the isolated local reader, mocked failures and fictional roots. The browser harness rejects off-origin page requests.

Run the [C0 Python commands](05C-verification.md#c0--reproduce-from-a-known-revision) with the temporary seeded IPO_HOME. Results overlap.

| Revision | CLI and tracking | Phase 4 | Full pytest | Strict 3B guard |
| --- | --- | --- | --- | --- |
| 9473003 | 217 in 11.78 s | 236 in 28.50 s | 848 in 61.66 s | 0 open |
| a5d2c39 | 217 in 11.76 s | 236 in 33.00 s | 852 in 64.66 s | 0 open |

The following uses `npm` to denote the verified temporary CLI run with Node. The check used empty user and global npm config, a session-only cache with all artifacts already present and strict peers and engines. Use the same isolated settings and the approved cache. A cache miss is not permission for another download. Use `CHROME_PATH` to select an approved existing executable if necessary.

```sh
git diff --exit-code 8a63979..HEAD -- design docs/roadmap/05A-evidence
git diff --check 9e1f735...HEAD
git diff --check 9473003...HEAD
root="$PWD"
temp="$(mktemp -d)"
git archive a5d2c39 | tar -x -C "$temp"
(
  set -e
  cd "$temp/web"
  export PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 NPM_CONFIG_IGNORE_SCRIPTS=true
  export NPM_CONFIG_ENGINE_STRICT=true NPM_CONFIG_STRICT_PEER_DEPS=true
  npm ci --offline --ignore-scripts --no-audit --no-fund
  npm run typecheck
  npm test
  npm run build
  diff -r dist "$root/web/dist"
  shasum -a 256 package-lock.json dist/index.html dist/assets/* dist/.vite/manifest.json
  npm run test:e2e
  npm run test:e2e -- --repeat-each=3 -g 'late response|field withdrawal|deliberate rollback|visibility and persisted' --output=test-results/repeated
)
```

The fresh archive installed 61 packages offline. Strict TypeScript passed. Vitest passed 18 in 0.884 s, Vite built in 194 ms, Playwright passed 12 in 15.3 s. Four targeted tests each repeated three times passed 12/12 in 9.4 s. These repeats are extra executions of existing tests. Both builds were byte-identical.

| File | SHA-256 |
| --- | --- |
| package-lock.json | `b80e5a2f8e46e3061705dda92f64fc452525db9c6df176b2585c408aa2a6a2b4` |
| index.html | `54c4205a5f5c5a824c76138e3b7854484f8ba3022571a72809ffb04eb690822d` |
| assets/index-D8JCQHIS.css | `620d48c8dd28a28349561450c7be882358875ea1ef61bbf3ea0a211e8f83073b` |
| assets/index-hb24rWL2.js | `59b87e5d8d4066ebe9cf05cdfb7738871e9abb888365ff9facb927176a07212f` |
| .vite/manifest.json (unserved) | `9becae6536168a4edac11344df8ebe0ddcaa1ef04ce8182f62ee9da5541f5f4d` |

Only three static files are served, totaling 341,585 bytes. The busy document adds 152,401 bytes for 493,986 bytes before HTTP headers on a cold read. A matching 304 carries no body. A changed document by itself exceeds the earlier 50 KiB repeat estimate on this uncompressed preview. Python gzip estimates are 102,569 bytes for the shell and 4,615 for the busy document. The server does not compress. Capacity, traffic budgets and lab timing remain 5C work. Asset inspection found no example issuers, fixture paths, private markers, scenario chooser, source maps or persistent browser storage code.

## Findings and gates

- The application-provided Node 24.24.0 rejected the native build binding under macOS library validation. An existing separate 24.22.3 runtime worked. No signing changes. The initial graph contained an extra playwright-core 1.66.1 through axe’s open peer range. The override reuses the runner’s compatible 1.65.2. The offline graph dropped only that duplicate.
- Re-encoding the sample in JavaScript lost Python number representation and correctly triggered validation failure. The harness now preserves Python bytes. A paused timer stalled axe, so layout scans freeze the date while allowing timers. Time-travel cases separately control timers. The timeout test waits for initial readiness before blocking a request.
- Browser tests exposed duplicated focus handling on Back, a search label mismatch, Escape clearing text before dismissing search, and narrow desktop cells. Fixed and reran. A resized Chrome capture included a repeated strip in one phone image. The gallery uses a fresh complete run of `npm run test:e2e -- layout.spec.ts --output=test-results/confirm-layout` on the same build. Recheck physical devices during 5C.
- No real screen-reader or Safari certification, physical device, true 200% zoom, full C1–C5 matrix, traffic rehearsal, hosting or deployment is claimed. Synthetic page-transition tests cannot establish every browser’s native cache behavior. The future host must preserve strict validation, withdrawal, transport and cache semantics. Byte identity alone cannot authorize redistribution.
- Stop here. Independent review and separate 5C authority remain outstanding. Real lifecycle 3D.2, redistribution rights, any external operations and release remain gated. ML and accuracy publication remain deferred. No push, PR or merge.
