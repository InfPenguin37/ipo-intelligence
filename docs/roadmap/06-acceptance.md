# Shared website and real trial acceptance register

**2 January 2027 · Stage T offline merge review complete.** [Final corrections and evidence](06-01-corrections-review.md#merge-review) at tested revision `7a2dceb`. Prior evidence and the [independent findings](06-01-review.md#independent-review) are retained. Later stages remain pending.

Each owner-assigned section moves from PENDING to IN PROGRESS, PASS, FAIL or BLOCKED. Use DEFERRED only for an explicit scope decision. When an issue is fixed keep the failure and new evidence. An implementation pass needs named test or command, tested SHA, expected and observed outcome, date and limitation. A research row needs primary-source links, date, allowed uses and a disposition. A correct negative research conclusion can complete the investigation while leaving the affected route **blocked**. Never use research completion as a grant. Distinguish implementer, reviewer and Joy. Use safe references to private material only.

## T · Offline trial tools

See [T0–T5](06-01-trial-tools.md) and [TC0–TC8](06-01-corrections.md). Trial verification used isolated data and intercepted provider requests. The independent review failed T05, T06, T08, T09 and T11. This table records the implementation dispositions after correction. T04 uses the proposed qualification below. No row grants independent or owner approval.

| ID | Proof required | Status | Evidence |
| --- | --- | --- | --- |
| T01 | Verified plan branch, clean baseline, isolated paths, reproducible Conda commands and child network trap | PASS | 54f21d0 baseline passed 857; fc085ef final passed 886. Disposable data, intercepted transport and independent child guards documented in the review. **Corrective evidence at `b5e992b`.** Candidate parents and plan commit recorded. Full isolated baseline and candidate run with disposable paths and guarded child CLI. See TC0 and TC7. |
| T02 | Two active issuers, same-name control and provisional row. Original unscoped requests and missing scoped behavior demonstrated before edits | PASS | tests/test_6_trial_scope.py reproduced two expected parser failures after calendar-only discovery. Unscoped control reached both distinct issuers and stored matching receipts. **Corrective evidence at `b5e992b`.** Retained the unscoped fan-out regression and red scoped-parser evidence. `test_default_observe_runs_calendar_and_both_issuers` passed with distinct IDs. The discovery fixture retains same-name control. |
| T03 | Calendar-only discovery issues no details, preserves full versus partial state, returns stable candidates and handles adjacent-year partials | PASS | Calendar-only same-name discovery, January adjacent-year partial and names-only fallback tests. **Corrective evidence at `b5e992b`.** `test_january_calendar_partial_supplies_current_year_without_details`, `test_names_only_fallback_is_unselectable` and the complete calendar discovery fixture passed. **Reopened and fixed at `7a2dceb`.** Calendar-only redirect matrix blocked primary, fallback, robots and query changes before dispatch. Stale records survived and next-day discovery recovered. |
| T04 | Single-ID dry run reflects the scoped plan. No network, new store, claim, metadata writes or application filesystem initialization. Test disabled and enabled settings. See proposed SQLite qualification below | PASS | Tests assert identical business data and zero requests. A read-only connection sees committed WAL frames. SQLite manages its WAL and shared-memory sidecars. TC6 must confirm both closed and active WAL cases. **Corrective evidence at `b5e992b`.** Evidence under proposed wording. `test_trial_dry_run_on_closed_wal_allows_only_sqlite_sidecars` and `test_scoped_dry_run_sees_committed_wal_content` pass. Main bytes and records unchanged, no job or network. SQLite sidecar allowance awaits Joy’s acceptance. |
| T05 | Blank, duplicate, wildcard, name, provisional, missing ID, inactive membership, alias change, missing DB and scheduled combination cannot broaden scope, initialize a writer or leak inputs | PASS | Initial pass covered syntax, unknown and ambiguous/superseded IDs, no home, missing store, corrupt store and disabled settings before collection. F2 and F3 exposed inactive and superseded selections. Verify TC2. **Corrective evidence at `b5e992b`.** F2 and F3 now reject before writer for stale selections. Tests cover removal with and without a schedule, remapping with skew and cycle. Original input and isolation tests pass. |
| T06 | A and B due together. Only approved A calls occur even with global calendar overdue. Same-window repeat, next eligible slot, incomplete financials and post-listing skip match existing policy | PASS | Initial scope excluded calendar and B, respected repeated eligible windows, linked subscription route and after-listing skip. F1, F2 and F5 exposed extra requests. Verify TC2–TC4. **Corrective evidence at `b5e992b`.** F1, F2 and F5 now block dependent requests, inactive targets and wrong-purpose routes. X1–X3 and existing same-slot, next-slot, financial, linked and post-listing cases passed. **Reopened and fixed at `7a2dceb`.** One-shot 451 and payment or authentication denials now stop dependent jobs. No second page request or receipt. |
| T07 | A-only decisions. B retains receipts, claims, frozen decisions and valid opportunities. No accidental bulk supersession. Unscoped operation and disabled scheduler still pass | PASS | Independent SQLite comparison preserves B’s receipts, claim, expectation and checkpoint bytes. Legacy fan-out control passes. **Corrective evidence at `b5e992b`.** `test_scoped_reconciliation_preserves_other_issuer` and X4/X7 confirm B’s records and ownership. Legacy fan-out and disabled scheduled controls pass. |
| T08 | Real SQLite connections and separate processes. Duplicate claim, changed mapping or route, expiry, delayed response and restart cannot produce unauthorized calls or writes | PASS | Initial pass covered child busy reservation, expiry recovery, ordinary alias changes, late response and cross-issuer redirects. F2–F5 revealed gaps during membership change, clock skew, write contention and robots redirects. Verify TC2–TC6. **Corrective evidence at `b5e992b`.** F2–F5 pass. Race matrix and X4/X5/X7 cover current membership, changed route and alias, guarded restart and contention. The replacement-owner test preserves the newer token. The late response case passes. |
| T09 | Mixed, fatal, provider-denied, timeout, partial, no-work and success paths return intelligible exit status and scoped JSON. Cooldowns honored. No active claim stranded | PASS | Initial mixed timeout and denied cases, single terminal/fatal cases, partial success and no-work paths preserved structured summaries and ended claims. F1 and F5 require stopping dependent requests and truthful counts. Verify TC3–TC4. **Corrective evidence at `b5e992b`.** F1 and F5 pass with one failed event each. X1/X2/X6 plus timeout, challenge, 429 and independent parse controls verify counts, cooldown, provenance, mixed results and recovery. **Reopened and fixed at `7a2dceb`.** Denial plus remap retains one failed attempt, exit 1 or mixed exit 2. A pre-claim veto reports zero attempts and exit 1. |
| T10 | Zero, negative, decrease, omission, carry, identical replay, failed attempt and historical cutoff retain correct provenance. No permanent live-value history | PASS | Scoped rehearsal checked QIB 12 to 0 to −1, omitted retail retaining 5 at the original time, replay and previous cutoff. No subscription snapshots were added. **Corrective evidence at `b5e992b`.** `test_multiday_scoped_trial` observes QIB 12, 0 and −1 in sequence, verifies the original retail timestamp and preserves replay and historical cutoff behavior. No permanent intraday snapshots. |
| T11 | Supervised mocked lifecycle, documented closes, gap, pending to verified, correction, earlier cutoff, restore parity and zero new forecasts with terminal outputs checked | PASS | Initial multiday rehearsal verified pending, ₹22 then ₹23, four decisions, no new forecast, WAL backup, integrity and independent restored lifecycle parity. F4 allowed an expired pre-open freeze. Verify TC5–TC6. **Corrective evidence at `b5e992b`.** F4 passes at all three opening cutoffs, both close boundaries and expiry during evaluation. Multiday rehearsal restores four decisions, two verified opening revisions and zero new forecasts. |
| T12 | Tested operator card, full Conda, focused and repeated cases, strict guard, clean diff and review document. No real writes, services or evidence claims | PASS | Operator card and review packet. Full 886 passed, focused 72/457/24, three scoped repeat runs of 29, strict guard clean. **Corrective evidence at `b5e992b`.** Candidate full 938, focused 124/457/24, scoped 81 each in three repeats, strict guard and clean diffs. Operator card covers corrected behavior and reuses the repeated command. **Final `7a2dceb`** passed 950, scoped 93 three times, focused 28 and 96, strict guard and clean diffs. |

### Corrective evidence

**T04 proposal for Joy’s decision.** The original requirement said “no filesystem initialization”. The independent closed-WAL check created only SQLite-owned `-wal` and `-shm` files. Retain read-only source access and permit only SQLite's own sidecar management on an existing store. No application setup or business writes. Keep the limitation visible through re-review. No owner exception has been assumed.

Append each result with revision, command or test name, observed state and remaining risk. Keep review failures visible when updating row dispositions. These are work steps within T, not additional acceptance IDs.

| Step | Proof to append | Status | Evidence |
| --- | --- | --- | --- |
| TC0 | Branch, isolated baseline, planning commit and guard | PASS | Plan commit `946c706`. Verified ancestry and docs-only handoff. Python 3.12.15 and SQLite 3.54.1. Isolated full pytest passed 886 in 67.86 s, strict 3B guard passed. Next TC1. |
| TC1 | Five failing tests, original requests, exit and state deltas | PASS | Focused `pytest -k` for `trial_f1` through `trial_f5` reproduced six expected failures (F1 twice) in 1.82 s. F1 made two issuer GETs, with exit 2 and one subscription receipt on transient denial. F2 gave exit 0 twice and created two A receipts. F3 reached issuer after robots and wrote two A receipts. F4 recorded 09:59:59.950 after release at 10:00:00.010. F5 fetched robots, issuer as rules, then issuer as data and wrote two receipts. Next TC2. |
| TC2 | Current membership, identity under skew, history and recovery | PASS | Focused `pytest tests/test_6_trial*.py -k` for F2, F3, current authority, cycle and ownership passed 15 in 4.27 s. Current committed membership, route and mapping veto scoped reads and writes. Nine race cases cover admission, robots and receipt. Remaining combined recovery and freeze checks are TC5–TC6. Next TC3. |
| TC3 | Robots and data request purpose checks at every hop | PASS | Purpose, redirect, linked and January selection passed 15 controls in 2.64 s. The integrated F5 case now contacts only robots, twice because both jobs were due. No data redirect was dispatched or stored. TC4 must stop the second job to close F5. Next TC4. |
| TC4 | Denial, mixed outcomes, independent jobs and recovery | PASS | Scoped suite excluding pending F4 passed 64 in 8.18 s. F1 stops after one issuer 403 and F5 after one robots GET, with one actual failed job each. Challenge, 401, 429, blocked redirect, robots denial, timeout and encoding controls pass. Permitted subscriptions still survive a financial parse error. Linked denial retains prior retail and a later eligible slot recovers. Next TC5. |
| TC5 | Actual lock-boundary cutoffs, replay and no stale writes | PASS | Focused freeze, reconciliation, multiday and checkpoint selection passed 15 in 5.26 s. Real write lock released at 09:59:59.990 records one fresh cutoff. Releases at 10:00:00.000 and 10:00:00.010 record none. Both daily and final midnight boundaries and expiry during evaluation pass. Final plan and whole-store reconciliation use fresh time. Next TC6. |
| TC6 | T04 qualification, X1–X7 and lifecycle restore | PASS | Operator-style suite with both switches initially off passed 80 in 12.74 s. Then added a replacement-owner control and verified it and the membership rehearsal, 2 passed in 1.22 s. X1–X7 evidence and WAL limits are detailed in the corrective review packet. Rehearsal: 14 intercepted paths, four decisions, two outcomes and 417,792-byte verified copy in about 4 ms. Next TC7. |
| TC7 | Focused, repeated, full suite, strict guard and diff | PASS | Executable candidate `b5e992b`. Focused trial and 3D 124 passed in 20.68 s, collection and tracking 457 in 26.25 s, app and CLI 24 in 4.55 s. Three scoped repeats with both switches initially off passed 81 each in 14.67, 15.02 and 14.87 s. Full suite 938 passed in 77.83 s, strict 3B guard and both historical-base diffs clean. Next TC8. |
| TC8 | Operator card, 12-row evidence, tested SHA and review handoff | PASS | Updated operator card and all twelve dispositions. Review packet contains F1–F5 effects, X1–X7 recovery and test commands at `b5e992b`. T04 is evidenced under the proposed wording. Stop for independent re-review. |

## Q · Documentary qualification

See [Q0–Q3](06-02-qualification.md). Report the three decisions individually.

| ID | Proof required | Status | Evidence |
| --- | --- | --- | --- |
| Q01 | Route inventory, primary documents, review date, rate and access constraints, private storage, retention and source-specific objections | PENDING | — |
| Q02 | Exact allowed command paths, robots and fallback branches, manual evidence requirements, exclusions and request ceiling. Record the private trial recommendation | PENDING | — |
| Q03 | Per-source and field rights, derivative and aggregate use, provenance, attribution, direct JSON, cache, retention and withdrawal mapped. Unknown uses denied | PENDING | — |
| Q04 | Minimum publishable content, withheld examples, reduced-scope decisions and missing grants recorded separately from Q1 | PENDING | — |
| Q05 | Documented host comparison for writer, reader, backup and local fallback. No-card/no-charge proof or explicit disqualification. Installation, peak memory, durability and quotas covered | PENDING | — |
| Q06 | Four measured-size projections, cold and changed traffic, retry overhead, cost stops, public abuse, chosen architecture or precise blocker with fallback | PENDING | — |

## L · Supervised Phase 3D.2

Use [L01–L07](03D-live.md#l2--review-decision) as the single source of truth for the real timeline. Record evidence references below. Keep private data outside this document.

| ID | Required disposition | Status | Evidence |
| --- | --- | --- | --- |
| L01 | Approved private trial, permitted sources, controls, limits and stop procedure | PENDING | — |
| L02 | One actual offer observed and ingested before opening | PENDING | — |
| L03 | Sourced sessions, actual bidding, applicable daily and final evidence and honest gaps | PENDING | — |
| L04 | Contemporaneous decisions or supported absence reasons and no new forecasts | PENDING | — |
| L05 | Verified actual venue, day, price receipts and independent opening arithmetic | PENDING | — |
| L06 | Real interventions, cost deltas, private recovery, limitations and review packet | PENDING | — |
| L07 | Separate real-cycle review and Joy’s decision | PENDING | — |

## P · Shared site

See [P0–P5](06-03-shared-site.md). All development and test inputs invented.

| ID | Proof required | Status | Evidence |
| --- | --- | --- | --- |
| P01 | Current boundary failures demonstrated. Demo v1/v2 unchanged, shared schema explicit, cross-mode inputs and unsupported versions rejected in both languages | PENDING | — |
| P02 | Private writer binding, missing/wrong store rejection, consistent WAL cutoff, one owner and no adoption of demo or legacy root | PENDING | — |
| P03 | Newly enrolled stable offers only. Legacy backdated listing imported today, simulated rows, aliases, duplicate names, unrelated and revoked IDs excluded as applicable from all public surfaces | PENDING | — |
| P04 | Exact source, issue, category, field, time and derived-use grants applied. Unknown labels, expired grants and restricted latest facts cannot revive old ones | PENDING | — |
| P05 | Partial calendar, failed attempt, unavailable coverage, stale field, real zero, carried receipt, signed decrease, different accounting periods and documented milestones show truthfully | PENDING | — |
| P06 | Dual, NSE, BSE-only, unknown venue, partial price, changed actual day, zero denominator, loss and correction agree across DB, document, rendered view and independent arithmetic | PENDING | — |
| P07 | Verified-only result history and totals after filters, old bookmarks, withdrawal and verified-to-pending change. Zero eligible rows have no fabricated performance | PENDING | — |
| P08 | No private markers in assets, error bodies, direct URLs, search, DOM, storage, logs or stale responses. No writer, model or upstream request reachable from a reader | PENDING | — |
| P09 | Duplicate keys, malformed content, invalid digest, time and activation regression, mismatched 304, denial and retry exercised at the actual HTTP and browser boundaries | PENDING | — |
| P10 | Competing builds, interruption, atomic read, rollback and withdrawal during outage repeated three times. Measure expiry and old-tab behavior | PENDING | — |
| P11 | End-to-end fictional CLI-to-browser journey, accurate mode copy, labelled time and attribution, mobile and desktop, K1–K4 and withheld states | PENDING | — |
| P12 | Build parity, full suites, readings and cost recalculation, size growth, diff, recovery and review packet. No real publication | PENDING | — |

## H · Operations

See [H1–H3](06-04-operations.md). Record separate authority before H2 and any H3 work.

| ID | Proof required | Status | Evidence |
| --- | --- | --- | --- |
| H01 | Named architecture, single authoritative store, writer fencing, private administration and target-specific failure boundaries | PENDING | — |
| H02 | Bounded atomic transfer, stale or interrupted writer, permission change, cache expiry, shell rollback and stale service rehearsed locally | PENDING | — |
| H03 | Quota accounting before dispatch, 70% and 85% transitions, hard or uncertain stop and recovery. Demonstrate no reader-triggered paid exposure | PENDING | — |
| H04 | WAL backup, failed extra copy, corrupt latest, restore, promotion and inactive writer tested. Measure age, time and data parity | PENDING | — |
| H05 | H2 authority, live account limits, independent free-only stops and target verification with fake payloads. No public test or accidental resource left running | PENDING | — |
| H06 | Target HTTPS, revalidation, denial and withdrawal, retained URLs and logs, actual resource usage and independent off-host restore verified | PENDING | — |
| H07 | Supervised operator runbook, measured cost and recovery, alert ownership, emergency steps, explicit review of Phase 4 X01–X07 | PENDING | — |
| H08 | Optional scheduling. Separate authorization, tested scoped commands, lease and stop controls and actual timing evidence required before an unattended claim | DEFERRED | Joy chose supervised refreshes first |

## R · Readiness and launch

See [R1 and R2](06-release.md). Only a separate release instruction can move from R02 to R03.

| ID | Proof required | Status | Evidence |
| --- | --- | --- | --- |
| R01 | L07 accepted, Q2/Q3 valid, P and H accepted, first cohort and field scope, exact build and all required release evidence reconciled | PENDING | — |
| R02 | Readiness review and recorded recommendation with open risks, accountable operator and tested withdrawal and rollback procedures | PENDING | — |
| R03 | Joy explicitly authorizes the build, host, audience, real scope, mode, launch window and incident authority. Recheck current permissions | PENDING | — |
| R04 | Actual authorized release and anonymous read verification. Record measured deployment and rollback status | PENDING | — |
| R05 | Real subsequent refresh and first applicable listing observed. Record interruptions and interventions separately | PENDING | — |

## Decision ledger

Record new decisions below without erasing previous evidence. Link each to its stage, date, revision, review, limitations and next permitted action. Update [continuity](06-continuity.md#progress) and the [master](README.md) together.

| Date | Decision | Next permitted action |
| --- | --- | --- |
| 1 Jan 2027 | Joy accepted Phase 5, chose the shared site first, supervised trial with manual confirmations and new verified openings only | Planning. No execution or live activation implied |
| 2 Jan 2027 | Astra requested changes at `5bcbda3`. Reopen T05, T06, T08, T09 and T11. T04 wording proposed | [Corrective plan](06-01-corrections.md) ready for separate Sol assignment. Independent re-review and Joy's acceptance pending |
| 2 Jan 2027 | Sol completed TC0–TC8 at tested `b5e992b`. All twelve implementation rows have evidence, with T04 conditional on its proposed wording | Astra re-review. Joy's acceptance and later assignments remain pending |
| 2 Jan 2027 | Astra re-reviewed `8db7811`, reopened T03, T06 and T09, then fixed and retested at `7a2dceb` | [Merge review](06-01-corrections-review.md#merge-review) complete. Joy authorized merge subject to review. T04 wording, formal acceptance and later assignments remain separate. |
