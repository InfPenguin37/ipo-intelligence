# Phase 5B · Local tooling decision

**31 December 2026 · Approved local scope.** Joy approved the [fictional prototype](05A-review.md#design-decision) at `8a63979`. The symbol beside IPO Intelligence can change later. Keep it independent of the accessible wordmark. Keep the design branch intact. PR #8 merged the design and A16 at 9473003. Local phase-5b-website starts at that merge.

Joy confirmed Astra coding separately, then replied “Please continue” to the specific installation request. Scope covers the exact versions below, their dependencies, temporary npm and local checks. No global install, lifecycle scripts, browser downloads, extra packages or deployment. Verified the temporary npm tarball against the registry SHA-512. The strict engine and peer lock-only resolution found 88 registry entries with SHA-512, including 29 optional entries. All direct integrities matched the version metadata. Licences reported were MIT (64), MPL-2.0 (14), Apache-2.0 (7), ISC (2) and BSD-3-Clause (1). Only optional fsevents declared an installation script. Leave scripts disabled. The lock includes Mac arm64 Rolldown and Lightning CSS.

**Final resolution.** See [tested environment and lock](05B-review.md#reproduction-and-measurements). Used existing Node 24.22.3 for native binding compatibility. The final graph has 87 entries, 29 optional, with 6 Apache-2.0 packages. The only removal was a duplicate playwright-core. The remaining 1.65.2 satisfies both the runner and axe. No direct version changed.

## Scope for the decision

Build a local static React site and its tests in `web/`. Use a separate loopback preview backed by the existing Phase 4 Python reader and fictional files only. Keep the public bundle independent of the prototype. There is no running Node service, paid account, real data, cloud deployment or recurring cost in this work.

The local check found Node 24.24.0 LTS on macOS arm64, Chrome 159 and Conda Python 3.12.15. The Node executable is application-provided. Recheck it before beginning. No npm, tsc or Vite was on PATH and no frontend package or lockfile was tracked. Reuse Node and Chrome. Do not add a Node installation, download browser binaries, change the Conda environment or install a global package.

The fresh [C0 baseline](05C-verification.md#c0--reproduce-from-a-known-revision) at `bc28ef0fad7d1987c43db2733df24d0980328959` used a temporary home and copied seed. CLI and tracking passed 217 tests in 11.41 s, Phase 4 passed 236 in 27.86 s and the full suite passed 848 in 61.82 s. These selections overlap. The strict 3B guard found zero open implementation criteria. The approved design and gallery matched `8a63979`. No 5B build or package resolution was tested.

## Approved pins

These are exact direct versions. The linked upstream manifests and package pages inform this selection. See the execution log for local verification. Use the public npm registry for approved artifacts only.

| Package and version | Purpose | Compatibility and licence |
| --- | --- | --- |
| [npm 11.21.3](https://raw.githubusercontent.com/npm/cli/v11.21.3/package.json) | Temporary local package manager run with the existing Node binary | Node ^20.17.0 or ≥22.9.0 · Artistic-2.0 |
| [react 19.2.9](https://github.com/react/react/releases/tag/v19.2.9), [react-dom 19.2.9](https://raw.githubusercontent.com/react/react/v19.2.9/packages/react-dom/package.json) | Browser UI | Matched versions. React DOM requires React ^19.2.9 · MIT |
| [zod 4.6.7](https://raw.githubusercontent.com/colinhacks/zod/v4.6.7/packages/zod/package.json) | Runtime validation for both document versions | Browser bundle, strict TypeScript · MIT |
| [typescript 6.0.3](https://raw.githubusercontent.com/microsoft/TypeScript/v6.0.3/package.json) | Strict type checking | Node ≥14.17 · Apache-2.0 |
| [@types/react 19.2.14](https://www.npmjs.com/package/%40types/react?activeTab=versions), [@types/react-dom 19.2.3](https://www.npmjs.com/package/%40types/react-dom?activeTab=versions), [@types/node 24.12.0](https://www.npmjs.com/package/%40types/node?activeTab=versions) | Development declarations only | Match React and Node majors. Confirm exact peer ranges at resolution · MIT |
| [vite 8.4.6](https://raw.githubusercontent.com/vitejs/vite/v8.4.6/packages/vite/package.json), [@vitejs/plugin-react 6.4.0](https://raw.githubusercontent.com/vitejs/vite-plugin-react/plugin-react%406.4.0/packages/plugin-react/package.json) | Static build with JSX | Node ^20.19.0 or ≥22.12.0. Plugin requires Vite ^8 · MIT |
| [vitest 4.1.12](https://raw.githubusercontent.com/vitest-dev/vitest/v4.1.12/packages/vitest/package.json) | Unit and contract tests | Node 20, 22 or ≥24. Supports Vite 8 · MIT |
| [@playwright/test 1.65.2](https://raw.githubusercontent.com/microsoft/playwright/v1.65.2/packages/playwright-test/package.json) | Browser tests using installed Chrome | Node ≥20 · Apache-2.0 |
| [@axe-core/playwright 4.14.1](https://www.npmjs.com/package/%40axe-core/playwright?activeTab=dependencies) | Automated accessibility checks | [Adapter manifest](https://raw.githubusercontent.com/dequelabs/axe-core-npm/develop/packages/playwright/package.json) declares Node ≥22.12.0 and playwright-core ≥1.0.0. Recheck the published pin · MPL-2.0 |

## Installation boundaries

1. Recheck the Node runtime and executable path. If npm is still missing, use an isolated temporary directory to verify the npm tarball against its published SHA-512 integrity before extracting it. Run that exact npm CLI with Node. Use a session-local cache, no credential-bearing configuration and no permanent PATH or shell changes.
2. Permit metadata and tarball requests for these pins and their required dependencies, including appropriate native macOS arm64 build bindings. Disable funding and audit requests, automatic browser downloads and installation lifecycle scripts. Use exact direct pins, strict peers and a lockfile-only resolution first. Check engine ranges, licences, registry URLs, lockfile integrity, optional platform packages and any declared install scripts before unpacking project dependencies. No extra direct packages, third-party registries, Git dependencies or forced peer resolutions.
3. Commit the reviewed manifest and [npm lockfile](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json/). Keep packages, cache, builds and test profiles outside Git. Verify a [clean install](https://docs.npmjs.com/cli/v11/commands/npm-ci/) in an isolated checkout with `--ignore-scripts --no-audit --no-fund`. No replacement of an unrelated dependency tree.
4. Run only the reviewed project scripts for `typecheck`, `test`, `build` and `test:e2e`, plus the existing local Python and browser checks. They execute locally installed build and test tools. Keep network access off during tests except for the loopback preview. No npx scaffolding, external previews, collection or model work.
5. If a pin is unavailable, the graph is incompatible or another download or lifecycle script is necessary, document the exact mismatch. Seek a specific amendment before changing the approved scope. Keep working on independent approved checks.

## Handoff for implementation

Use the [field and action inventory](05A-design.md#a0--inventory-before-styling), [approved screenshots](05A-evidence/README.md) and [B1–B6](05B-website.md) in order. Check both [v1](../../tests/fixtures/hosting/publication-v1.json) and [v2](../../tests/fixtures/hosting/publication-v2.json) through the actual Python reader. The first keeps activation unknown. The second supplies activation and field receipts. Keep display fields, expiry times and route state separate.

Reuse the approved design and exclude its local records and simulation controls. The functional lists use 20 rows per page. Introduce only a publication check against the same origin. Exercise the [scenario catalogue](05-website.md#4--shared-fictional-scenario-catalogue) with temporary documents. Include the 07:30 IST boundary, 45-minute stale threshold, dual-listing pending case, correction from +₹22 to +₹23, withdrawn fields and a rejected replacement that clears the active view. The [5C matrix](05C-verification.md) remains a separate milestone.
