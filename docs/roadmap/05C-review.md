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
