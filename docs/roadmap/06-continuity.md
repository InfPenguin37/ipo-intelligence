# From the accepted preview to the shared website

**1 January 2027 · Stage T implemented and verified offline.** [Joy accepted Phase 5](05C-review.md#owner-acceptance) at PR #10 merge `938d94a`. [Stage T review](06-01-review.md) is ready for Astra at tested SHA `fc085ef`. No other stage is assigned.

## What Joy decided

- The first website with real data will be the shared, read-only site. It should open without sign-in. A link for a few friends is publicly accessible. Plan for about ten readers, test 25 and an uncontrolled burst. No second personal website, exposed Streamlit desk, tunnelling or public trial URL.
- Use the existing **private CLI** for a supervised, prospective mainboard trial. Start with manual runs and sourced confirmations. Unattended scheduling is optional and separately decided after working live checks. A working site can show an honestly dated manual update.
- Verified opening results from **new collection only**. No import of old CSVs, historical cleaning, inferred outcomes or historical accuracy. Show unavailable inputs and due-but-unsettled issues separately. Keep forecasts and accuracy withheld until a dedicated joint ML decision.
- Preserve basic navigation and the accepted design. The logo is provisional. Do not start another design pass or require VoiceOver and a formal keyboard walkthrough. Safari was unverified at acceptance.
- ₹0 means no card, expiring credits, automatic charge risk or paid fallback. Prefer an independent hosted collector if it qualifies. A private local collector feeding a qualified public reader is acceptable. If the public side cannot qualify, keep the CLI private and leave public launch pending.

## Assignments and order

| Stage | What Sol may do when that stage is assigned | Required before starting | End point |
| --- | --- | --- | --- |
| [T · Trial tools](06-01-trial-tools.md) | Implement a scoped one-issue observation path and rehearse the operator sequence on invented data | Joy assigns T | T01–T12, tested command card and review packet. Stop offline |
| [Q · Qualification](06-02-qualification.md) | Review official documentation for use, attribution, redistribution, retention, hosting and hard cost limits | Separate research assignment. Can overlap T | Separate Q1 collection, Q2 publication and Q3 hosting decisions. No data requests or provisioning |
| [L · Phase 3D.2](03D-live.md) | One supervised real lifecycle using the private CLI | T reviewed and accepted, permitted Q1 routes, explicit time-bounded live instruction | L01–L07. Hand off between actual events. No deployment |
| [P · Shared site](06-03-shared-site.md) | Build the publication path for the existing site locally, on invented fixtures | T accepted, documented Q2 and Q3 design inputs, separate implementation assignment | P01–P12 and review. Can overlap L. No real website or remote service |
| [H · Operations](06-04-operations.md) | H1 local integration rehearsal, then H2 authorized target checks with synthetic data. H3 scheduling is optional | P accepted and Q3 candidate. H2 needs separate account and target authorization. H3 has its own decision | H01–H08, measured recommendation and recovery runbook |
| [R · Readiness and launch](06-release.md) | Review the named build, rights, host, operating mode and lifecycle. Launch only on a subsequent go decision | L accepted, current Q2/Q3 and target evidence, P and H accepted, readiness assignment | R01–R05. Distinguish the decision, actual cutover and observed operation |

**Fast path.** Assign T first. Q1 can be researched separately while T is in review. Do not wait for public sharing rights to start a permitted private trial. Once Q2 and Q3 identify the allowed fields and delivery constraints, P can proceed with fake data while the real IPO moves through bidding. A missing permission remains denied. If no viable minimum publication scope or host exists, deliver Q’s reasons and continue the independent private work. Never turn a stalled public track into a private live website.

**Scope of approvals.** Plans, old approvals, local passing tests, a Git merge and the presence of a credential do not activate a later stage. Honor the precise assignment. A review may authorize one named next stage. Record who authorized what, the date, and any expiry. A change of data audience, provider, route, issue, storage location, cost exposure or automation needs matching authority. Never infer sign-off. Respect Joy's separate Astra coding confirmation. Sol should work through all authorized sections without asking for routine decisions.

## Shared execution rules

1. Read the [master](README.md), [owner decisions](03B-owner-decisions.md), [ML deferral](02-ml-deferred.md), [register](06-acceptance.md), assigned file and its named dependencies. Only these current stage instructions drive execution. Earlier reproduction and prompts are evidence.
2. Inspect `git status --short --branch`, `git log -5 --oneline`, `git rev-parse HEAD` and `git merge-base --is-ancestor 938d94a HEAD`. Start T from the **tip containing this full plan**, even if local main has only PR #10. Preserve uncommitted plans and unrelated changes. If the planning commit is already present, branch from it without re-committing the plan. Resume the working branch if it already contains progress. No fetch, push, PR, merge or remote changes without applicable authority. The planning branch is `plan/shared-site-and-live-trial`. For a fresh T branch verify it contains this file and the register, then use `git switch -c phase-6-trial-tools plan/shared-site-and-live-trial`. If the plan has since merged, use the verified merged tip instead. Never reset an existing branch.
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

### Before accepting each handoff

Review the actual diff against its base, rerun the smallest independent counterexample for each changed rule and one combined failure. Record code SHA, review SHA, evidence, severity, unresolved risks and whether the named next step is safe. Verify that a docs-only follow-up did not change tested code. Return fixable failures to the same stage with a permanent regression. A successful review is a recommendation to Joy. If a trial is waiting for an event, continue only separately assigned independent work.

For the first T review, deliberately change an alias while the job is admitted, replay a pre-open decision after another issuer becomes due, and compare both issuers in a fresh connection. Q review should try to disprove the proposed permissions and cost assumptions. P review should revoke one field while a browser revalidates, H should recover after a transfer interruption with the old writer still present, and R should verify the exact target against current restrictions.

## Copy to Sol for the first assignment

> Sol, implement **T only** from docs/roadmap/06-01-trial-tools.md, T0 through T5 in order. Read docs/roadmap/README.md, 06-continuity.md, 06-acceptance.md, 03B-owner-decisions.md, 02-ml-deferred.md, 03D-operations.md and 03D-live.md first. Follow the scope and checks in those documents. The live runbook is context only.
>
> I authorize local offline development and separate logical local commits on a new phase-6-trial-tools branch from the tip containing the complete planning documents, or safe resumption of that branch. Preserve the planning commits and unrelated work. Verify the ancestry of PR #10 at 938d94a. Do not switch to a stale main or lose these plans.
>
> Start with the isolated Conda baseline. Demonstrate the existing fan-out and missing scoped operation with mocked transport. Add failing regression tests before changing production behavior. Implement the smallest shared-path fix for a single explicitly selected IPO. Rehearse a complete two-issuer fixture using the real CLI with one target, including operator evidence, safe failure, restart and restore. Keep the default collector unchanged. Provide an operator card usable without reading code, update continuity and T01–T12 after each section, run focused, repeated and full checks, and deliver the T review packet with exact tested SHA and remaining risks.
>
> Continue through every authorized T section. No provider requests, live data, personal files, website work, ML, scheduling, installs, credential use, account changes, hosting, push, PR or merge. Do not execute Q, L, P, H or R. Stop for review after T or when a concrete blocker remains after finishing all independent work. Never claim acceptance for me.
