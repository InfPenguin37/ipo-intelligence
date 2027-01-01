# From the accepted preview to the shared website

**2 January 2027 · Stage T offline merge review complete.** [Final corrective evidence](06-01-corrections-review.md#merge-review) at `7a2dceb`. Phase 5 remains accepted at PR #10 merge `938d94a`. The [initial review](06-01-review.md#independent-review) and corrective evidence are retained. Joy authorized a PR and merge after technical review. T04 wording and formal T acceptance remain separate decisions.

## What Joy decided

- The first website with real data will be the shared, read-only site. It should open without sign-in. A link for a few friends is publicly accessible. Plan for about ten readers, test 25 and an uncontrolled burst. No second personal website, exposed Streamlit desk, tunnelling or public trial URL.
- Use the existing **private CLI** for a supervised, prospective mainboard trial. Start with manual runs and sourced confirmations. Unattended scheduling is optional and separately decided after working live checks. A working site can show an honestly dated manual update.
- Verified opening results from **new collection only**. No import of old CSVs, historical cleaning, inferred outcomes or historical accuracy. Show unavailable inputs and due-but-unsettled issues separately. Keep forecasts and accuracy withheld until a dedicated joint ML decision.
- Preserve basic navigation and the accepted design. The logo is provisional. Do not start another design pass or require VoiceOver and a formal keyboard walkthrough. Safari was unverified at acceptance.
- ₹0 means no card, expiring credits, automatic charge risk or paid fallback. Prefer an independent hosted collector if it qualifies. A private local collector feeding a qualified public reader is acceptable. If the public side cannot qualify, keep the CLI private and leave public launch pending.

## Assignments and order

| Stage | What Sol may do when that stage is assigned | Required before starting | End point |
| --- | --- | --- | --- |
| [T · Trial tools](06-01-trial-tools.md) | T0–T5 and [TC0–TC8](06-01-corrections.md) complete, including final review fixes | Assigned and reviewed | Offline only. Await Joy’s T decision including T04 |
| [Q · Qualification](06-02-qualification.md) | Review official documentation for use, attribution, redistribution, retention, hosting and hard cost limits | Separate research assignment. Can overlap T | Separate Q1 collection, Q2 publication and Q3 hosting decisions. No data requests or provisioning |
| [L · Phase 3D.2](03D-live.md) | One supervised real lifecycle using the private CLI | T reviewed and accepted, permitted Q1 routes, explicit time-bounded live instruction | L01–L07. Hand off between actual events. No deployment |
| [P · Shared site](06-03-shared-site.md) | Build the publication path for the existing site locally, on invented fixtures | T accepted, documented Q2 and Q3 design inputs, separate implementation assignment | P01–P12 and review. Can overlap L. No real website or remote service |
| [H · Operations](06-04-operations.md) | H1 local integration rehearsal, then H2 authorized target checks with synthetic data. H3 scheduling is optional | P accepted and Q3 candidate. H2 needs separate account and target authorization. H3 has its own decision | H01–H08, measured recommendation and recovery runbook |
| [R · Readiness and launch](06-release.md) | Review the named build, rights, host, operating mode and lifecycle. Launch only on a subsequent go decision | L accepted, current Q2/Q3 and target evidence, P and H accepted, readiness assignment | R01–R05. Distinguish the decision, actual cutover and observed operation |

**Fast path.** Q1 can be researched separately if assigned while T awaits owner acceptance. After T acceptance, a permitted private trial can start under its own authority before public sharing rights are settled. Once Q2 and Q3 identify the allowed fields and delivery constraints, P can proceed with fake data under its own assignment while the real IPO moves through bidding. A missing permission remains denied. If no viable minimum publication scope or host exists, deliver Q’s reasons and continue the independent private work. Never turn a stalled public track into a private live website.

**Scope of approvals.** Plans, old approvals, local passing tests, a Git merge and the presence of a credential do not activate a later stage. Honor the precise assignment. A review may authorize one named next stage. Record who authorized what, the date, and any expiry. A change of data audience, provider, route, issue, storage location, cost exposure or automation needs matching authority. Never infer sign-off. Respect Joy's separate Astra coding confirmation. Sol should work through all authorized sections without asking for routine decisions.

## Shared execution rules

1. Read the [master](README.md), [owner decisions](03B-owner-decisions.md), [ML deferral](02-ml-deferred.md), [register](06-acceptance.md), assigned file and its named dependencies. Only these current stage instructions drive execution. Earlier reproduction and prompts are evidence.
2. Inspect `git status --short --branch`, `git log -5 --oneline`, `git rev-parse HEAD` and `git merge-base --is-ancestor 938d94a HEAD`. For T corrections resume the existing `phase-6-trial-tools` branch containing `5bcbda3`. Follow TC0 for the planning commit and baseline. Preserve uncommitted plans and unrelated work. No fetch, push, PR, merge or remote changes without applicable authority. Never reset an existing branch.
3. Use a separate branch per implementation assignment. Commit tests and fixes logically when authorized. Work within the existing Python and web stacks. No dependency installation, credentials, personal data, external service, automation or paid capacity for offline work. No model, scoring, long-term holding or forecast work. Keep existing history and private workflows.
4. Use the [master verification rules](README.md#working-agreement) with the isolated commands below. After each section update this log and the [register](06-acceptance.md) with the actual revision, command, observation, limitation and next action. A later evidence commit can cite the executable SHA. Reconcile changes between the tested revision and handoff. Never count old measurements as fresh.
5. Store only non-sensitive procedures and aggregates in Git. This repository is public. Keep live IDs, approvals containing private details, data, correspondence, inputs, command output, screenshots, paths, tokens and evidence indexes outside it. Use neutral references such as Trial A. Never publish an old disclosure for debugging.
6. If interrupted, record last clean SHA, branch, files still dirty, last good and failing command, scope still valid, next exact safe step and any temporary process left. Resume from that point. For a live step, recheck the actual clock, lease, permissions and last committed work before resuming. Do not repeat a request or import on faith.

## Verification for coding assignments

Use the existing `ipo-intel` Conda environment. Read [C0](05C-verification.md#c0--reproduce-from-a-known-revision) for details. One fresh disposable experiment from the project root follows. Never use an existing data root or point pytest temporary cleanup at one.

```sh
conda activate ipo-intel
(
  set -e
  export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
  export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
  export IPO_HOME="$(mktemp -d)"
  export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"
  cp -R seed "$IPO_HOME/"
  unset IPO_ENABLE_SCRAPERS IPO_ENABLE_AUTOMATION
  python -m pytest -q --tb=short -p no:cacheprovider
  python scripts/check_3b_acceptance.py --require-closure
)
git diff --check
git diff --cached --check
```

The unset switches above are for the isolated **existing test suite only**. Use mocked transports and no external network. Set both switches to 0 in other offline processes. A test may enable a switch only inside an isolated harness with network interception installed for every relevant process. Set paths before importing the package. For web or publication changes repeat the applicable [web checks](05C-verification.md#5b5c-only--verify-an-approved-toolchain) using the existing approved tools and installed dependencies in disposable worktrees. Skip package installation. Use `npm run typecheck`, `npm test`, `npm run build` and `npm run test:e2e`. Exercise the built files. If a tool is unavailable, give the exact blocker, continue unaffected work and claim only actual results. Compare against the recorded base using `git diff --check BASE...HEAD` with the actual base SHA.

For context, PR #10 recorded 857 Python tests, 30 unit tests, 67 Chrome journeys and 96 overlapping repetitions. These are historical results. A smaller count needs explanation. For a documentation-only stage verify cross-links, sample commands against the parser, gate consistency and the Git diff. Do not manufacture a test run.

## Progress

| Date | Stage and revision | Evidence and next safe action |
| --- | --- | --- |
| 1 Jan 2027 | Planning from 938d94a · acceptance 74729d0 | Phase 5 accepted. T is unassigned. Read the T plan and verify the branch containing it. Q, L, P, H and R remain unassigned. |
| 1 Jan 2027 | T0–T1 · 54f21d0 | Conda Python 3.12.15 and SQLite 3.54.1. Full baseline 857 passed, 61.39 s, strict guard clean. Focused red run gave two argparse exit-2 failures after discovery and one passing unscoped control. Next implement the scoped parser and read-only preflight. |
| 1 Jan 2027 | T2 · CLI preflight | Single option, explicit IPO_HOME and live switch, existing-store read-only snapshot. Initial focused execution and 3D lifecycle checks passed 12 cases. T3 will add race and transport checks. |
| 1 Jan 2027 | T3 · Shared scoped runner | Scoped planner, pinned detail route, managed HTTP destination check and pre-commit identity check. Scoped execution preserves the global reconciliation sweep. Added child ownership, two-issuer isolation and provider failure coverage. Next run the full operator sequence and test suite. |
| 1 Jan 2027 | T4 · fc085ef | Scoped rehearsal covered four days and 4 h 55 min. Four decisions, two verified opening revisions, no B receipt or new prediction. Backup read parity in a separate CLI process. Operator card linked. Next complete T5. |
| 1 Jan 2027 | T5 · fc085ef | 886 Conda tests passed. Focused matrices 72, 457 and 24. All 29 passed in three repeats. Strict guard and diff checks passed. [Stage T review](06-01-review.md) ready for Astra. |
| 2 Jan 2027 | Astra review · 5bcbda3 | 886 full tests passed in 66.08 s, 29 focused passed and strict guard clean. [Five additional probes failed](06-01-review.md#independent-review). T05, T06, T08, T09 and T11 reopened. T04 clarification proposed. |
| 2 Jan 2027 | Planning only · TC0–TC8 | [Corrective guide](06-01-corrections.md) ready. Await Joy's assignment to Sol. First command after assignment is `git status --short --branch`. Preserve the planning changes and commit them separately if needed. |
| 2 Jan 2027 | TC0 | Plan commit `946c706`. Verified ancestry and docs-only handoff. Python 3.12.15 and SQLite 3.54.1. Isolated full pytest passed 886 in 67.86 s, strict 3B guard passed. Next TC1. |
| 2 Jan 2027 | TC1 | Focused `pytest -k` for `trial_f1` through `trial_f5` reproduced six expected failures (F1 twice) in 1.82 s. F1 made two issuer GETs, with exit 2 and one subscription receipt on transient denial. F2 gave exit 0 twice and created two A receipts. F3 reached issuer after robots and wrote two A receipts. F4 recorded 09:59:59.950 after release at 10:00:00.010. F5 fetched robots, issuer as rules, then issuer as data and wrote two receipts. Next TC2. |
| 2 Jan 2027 | TC2 | Focused `pytest tests/test_6_trial*.py -k` for F2, F3, current authority, cycle and ownership passed 15 in 4.27 s. Current committed membership, route and mapping veto scoped reads and writes. Nine race cases cover admission, robots and receipt. Remaining combined recovery and freeze checks are TC5–TC6. Next TC3. |
| 2 Jan 2027 | TC3 | Purpose, redirect, linked and January selection passed 15 controls in 2.64 s. The integrated F5 case now contacts only robots, twice because both jobs were due. No data redirect was dispatched or stored. TC4 must stop the second job to close F5. Next TC4. |
| 2 Jan 2027 | TC4 | Scoped suite excluding pending F4 passed 64 in 8.18 s. F1 stops after one issuer 403 and F5 after one robots GET, with one actual failed job each. Challenge, 401, 429, blocked redirect, robots denial, timeout and encoding controls pass. Permitted subscriptions still survive a financial parse error. Linked denial retains prior retail and a later eligible slot recovers. Next TC5. |
| 2 Jan 2027 | TC5 | Focused freeze, reconciliation, multiday and checkpoint selection passed 15 in 5.26 s. Real write lock released at 09:59:59.990 records one fresh cutoff. Releases at 10:00:00.000 and 10:00:00.010 record none. Both daily and final midnight boundaries and expiry during evaluation pass. Final plan and whole-store reconciliation use fresh time. Next TC6. |
| 2 Jan 2027 | TC6 | Operator-style suite with both switches initially off passed 80 in 12.74 s. Then added a replacement-owner control and verified it and the membership rehearsal, 2 passed in 1.22 s. X1–X7 evidence and WAL limits are detailed in the corrective review packet. Rehearsal: 14 intercepted paths, four decisions, two outcomes and 417,792-byte verified copy in about 4 ms. Next TC7. |
| 2 Jan 2027 | TC7 | Executable candidate `b5e992b`. Focused trial and 3D 124 passed in 20.68 s, collection and tracking 457 in 26.25 s, app and CLI 24 in 4.55 s. Three scoped repeats with both switches initially off passed 81 each in 14.67, 15.02 and 14.87 s. Full suite 938 passed in 77.83 s, strict 3B guard and both historical-base diffs clean. Next TC8. |
| 2 Jan 2027 | TC8 | Updated operator card and all twelve dispositions. Review packet contains F1–F5 effects, X1–X7 recovery and test commands at `b5e992b`. T04 is evidenced under the proposed wording. Stop for independent re-review. |
| 2 Jan 2027 | Re-review · `8db7811` | Original five probes passed. Reopened T03, T06 and T09 for calendar redirects, HTTP 451 and failure counts during concurrent changes. See [merge review](06-01-corrections-review.md#merge-review). |
| 2 Jan 2027 | Final fixes · `c13a3c5`, `2323fb5`, `7a2dceb` | Reproduced 14 failures. All 28 focused checks passed after the fixes. Operator card passed 93 three times, full isolated Conda suite passed 950 and strict 3B guard passed. Joy requested review and merge. Stop before later stages. T04 and owner acceptance remain open. |

### Before accepting each handoff

Review the actual diff against its base, rerun the smallest independent counterexample for each changed rule and one combined failure. Record code SHA, review SHA, evidence, severity, unresolved risks and whether the named next step is safe. Verify that a docs-only follow-up did not change tested code. Return fixable failures to the same stage with a permanent regression. A successful review is a recommendation to Joy. If a trial is waiting for an event, continue only separately assigned independent work.

For T re-review, inspect the actual candidate delta and retry F1–F5 independently, including a fresh combination of denial, changed mapping or membership, and write contention. Check the original two-issuer replay, cold and active WAL stores, actual request order, truthful summaries and recovery after restart. Q review should try to disprove the proposed permissions and cost assumptions. P review should revoke one field while a browser revalidates, H should recover after a transfer interruption with the old writer still present, and R should verify the exact target against current restrictions.

## Sol corrective pass

**Archived corrective assignment.** Joy assigned Sol TC0–TC8 on this branch. Review and subsequent fixes are recorded above.

> Sol, implement the Stage T corrective pass only, following docs/roadmap/06-01-corrections.md from TC0 through TC8 in order. Read the master roadmap, continuity, acceptance register, initial T specification, independent review and the named owner and operating documents first. Resume phase-6-trial-tools containing 5bcbda3. Preserve all earlier commits and unrelated work. I authorize local offline implementation and separate logical local commits. Commit any uncommitted planning documents separately before development.
>
> Start with the isolated Conda baseline. Add permanent failing regressions for all five independently reproduced defects before production edits. Record each failure and commit those tests separately. Correct current membership and live identity under clock skew, robots versus data redirects, repeated requests after denial and checkpoint timing under SQLite write contention. Fix the shared cause at each boundary. Keep historical selectors, ordinary independent job behavior, owner decisions and evidence intact.
>
> Run the real CLI with fictional data, intercepted HTTP, real SQLite locks, deterministic barriers, independent connections and guarded subprocesses. Complete X1–X7, the T04 WAL checks and the multiday restore rehearsal. Update continuity and corrective evidence after each section. Re-evaluate T01–T12, including reopened T05, T06, T08, T09 and T11, without erasing original failures. Run focused checks, three scoped repeats, the full Conda suite, strict Phase 3B guard and diff checks. Record actual commands, tested revision, counts, limitations and recovery. Prepare docs/roadmap/06-01-corrections-review.md and update the operator card.
>
> Continue through all fixable work. If genuinely blocked, complete unaffected work and document the exact remaining command and blocker. Keep costs at ₹0 and ML deferred. No live requests, real data, personal files, website changes, automation, installs, credentials, remote Git operations, PR, merge, deployment or later stages. Stop for Astra's independent re-review. Do not grant review approval or owner acceptance.

## Copy to Sol for the first assignment

**Archived T0–T5 prompt.** This assignment has already run. The [corrective prompt](#sol-corrective-pass) has also run.

> Sol, implement **T only** from docs/roadmap/06-01-trial-tools.md, T0 through T5 in order. Read docs/roadmap/README.md, 06-continuity.md, 06-acceptance.md, 03B-owner-decisions.md, 02-ml-deferred.md, 03D-operations.md and 03D-live.md first. Follow the scope and checks in those documents. The live runbook is context only.
>
> I authorize local offline development and separate logical local commits on a new phase-6-trial-tools branch from the tip containing the complete planning documents, or safe resumption of that branch. Preserve the planning commits and unrelated work. Verify the ancestry of PR #10 at 938d94a. Do not switch to a stale main or lose these plans.
>
> Start with the isolated Conda baseline. Demonstrate the existing fan-out and missing scoped operation with mocked transport. Add failing regression tests before changing production behavior. Implement the smallest shared-path fix for a single explicitly selected IPO. Rehearse a complete two-issuer fixture using the real CLI with one target, including operator evidence, safe failure, restart and restore. Keep the default collector unchanged. Provide an operator card usable without reading code, update continuity and T01–T12 after each section, run focused, repeated and full checks, and deliver the T review packet with exact tested SHA and remaining risks.
>
> Continue through every authorized T section. No provider requests, live data, personal files, website work, ML, scheduling, installs, credential use, account changes, hosting, push, PR or merge. Do not execute Q, L, P, H or R. Stop for review after T or when a concrete blocker remains after finishing all independent work. Never claim acceptance for me.
