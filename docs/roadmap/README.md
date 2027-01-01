# IPO Intelligence roadmap

**1 January 2027 · Phase 5 accepted.** Joy accepted [local Phase 4](04-followup-review.md#local-acceptance), [the design](05A-review.md#design-decision) and [the local website](05C-review.md#owner-acceptance). [PR #10](https://github.com/InfPenguin37/ipo-intelligence/pull/10) merged at `938d94a`. Safari remains unverified. VoiceOver and a formal keyboard walkthrough are optional. Keep basic navigation usable.

**2 January 2027 · Stage T offline merge review complete.** [Review and final fixes](06-01-corrections-review.md#merge-review) at tested `7a2dceb`. See the [register](06-acceptance.md#t--offline-trial-tools) and [continuity](06-continuity.md#progress). T04 wording and Stage T acceptance remain for Joy’s decision.

**Joy’s decisions · 1 January 2027.** The first website with real data will be shared and anonymously readable after hosting and sharing rights are settled. Use the private CLI for the supervised mainboard trial and sourced manual confirmations. Consider scheduling separately only after working live checks. Show verified opening results from the new collection only. Leave historical cleanup and ML deferred.

Joy accepted [3D.1 offline rehearsal](03D-review.md), merged at `98d5675`. [PR #4](https://github.com/InfPenguin37/ipo-intelligence/pull/4) merged at `db5b5ca`. The 3B, 3C and 3D.1 handoffs are historical. The real 3D.2 trial is pending.

**Owner decision · 27 December 2026.** Separate the offline rehearsal from [3D.2 live validation](03D-live.md). After independent review and Joy’s acceptance of 3D.1, local Phase 4 and then local Phase 5 may advance with their own approvals while 3D.2 is pending. Real lifecycle evidence remains mandatory for public launch. Live access, unattended operation, external hosting and publication each require separate authority.

**[Phase 3B structural closure](03B-closure.md) is approved.** See the [acceptance register](03B-acceptance.md) and [continuity](03-continuity.md).

**[ML development is deferred by Joy](02-ml-deferred.md).** Keep forecasts withheld. No historical cleaning, EDA, feature engineering, training, tuning, replacement or publication. Only Joy can restart this work in a dedicated joint session. The approved order allows observation-only automation, hosting and website work with separate approval at every milestone.

## Schedule and review points

The schedule uses milestones. No calendar deadlines or team capacity were supplied. Set the target date when starting each phase. Record actual dates and any change to the next milestone at review. A blocked live experiment can take weeks of new listings even after its code is ready.

Read the table as dependencies, not permission to execute the next row. Phases 1–5 are historical except the explicitly pending real trial. The offline T corrections have passed merge review. Q is separately assignable documentary research. After T acceptance and Q1, L can start within its live scope. P can proceed with invented data alongside L once T is accepted and the Q2/Q3 design prerequisites are met. The paths meet before readiness. See [exact dependencies](06-continuity.md#assignments-and-order).

| Milestone | Entry requirement | Required owner decision | Target / actual | Decision and evidence |
| --- | --- | --- | --- | --- |
| [1 · Local foundation](01-local-foundation.md) | Existing app | Accept local tracking | Merged | [PR #1](https://github.com/InfPenguin37/ipo-intelligence/pull/1) |
| [2A–2B · Data audit and features](02-data-and-ml.md) | 1 merged | Review outstanding evidence gaps | — / 2026-12-24 | [PR #2 merged](https://github.com/InfPenguin37/ipo-intelligence/pull/2), zero eligible rows |
| [3A–3B · Initial collection](03-automation.md) | 2A–2B reviewed | Resolve review findings | Approved | [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3) |
| [3B corrections, pass 1](03B-corrections.md) | Initial review | Revise | Reviewed 2026-12-25 | [First pass](03B-review.md), PR head `d9dece9` |
| [3B corrections, pass 2](03B-corrections-2.md) | First pass reviewed | Independent review requested changes | Reviewed locally | [Acceptance record](03B-review-2.md) |
| [3B corrections, pass 3](03B-corrections-3.md) | Pass 2 review requested changes | Independent review of fixes and open criteria | Local review handoff | [Review evidence](03B-review-3.md) |
| [3B structural closure](03B-closure.md) | Pass 3 review requested changes | Verify mandatory acceptance criteria | Verified | [Register](03B-acceptance.md) |
| 3B acceptance | Closure evidence ready | Independent review, then owner approval to merge PR #3 | Merged 2026-12-26 | [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3) |
| [3C · Initial reliability implementation](03C-reliability.md) | PR #3 merged | Independent review | Changes requested at `b623bb7` | [Review disposition](03C-acceptance.md) |
| [3C corrections · A0 through E2](03C-corrections.md) | Joy authorizes the corrective pass | Astra rechecks all 36 criteria, then Joy decides acceptance | Changes requested | P1–P7 pass. Astra reproduced P8–P15 at `eb8f7e2`. |
| [3C final corrections · S0–S11](03C-final-corrections.md) | Joy authorized Sol | Astra rechecks all 36 criteria, then Joy decides acceptance | Changes requested at `fc8b8e7` | P16–P19 reproduced independently despite 449 passing tests. See [continuity](03C-continuity.md). |
| [3C reliability closure · F0–F7](03C-reliability-closure.md) | Joy authorized Sol | Astra review, then Joy decides acceptance | Changes requested at `b863336` | 549 Conda tests and 36 criteria with local evidence. [Handoff](03C-reliability-closure-review.md) |
| 3C review corrections · P20–P23 | Joy authorized Astra | Implementer reviewed before merge | Merged at `db5b5ca` | [PR #4](https://github.com/InfPenguin37/ipo-intelligence/pull/4) · [568 tests](03C-acceptance.md#review-corrections-p20p23) |
| [3D.1 · Offline lifecycle](03D-offline.md) | PR #4 merged and Joy assigns 3D.1 | Independent review, then Joy accepts offline work | Reviewed with corrections, merge authorized | [Register](03D-acceptance.md) · CLI, tests and runbook only, including shared correctness fixes |
| [4 · Local hosting design and rehearsal](04-hosting.md) | 3D.1 accepted and separate approval | Further review before local acceptance | Accepted locally 2026-12-31 | [PR #6](https://github.com/InfPenguin37/ipo-intelligence/pull/6) · [Review evidence](04-closure-review.md) · [Register](04-acceptance.md) |
| [R0 · Review merged Phase 4](05-continuity.md#r0--review-only) | PR #6 merged | Resolve review findings and record Joy's local acceptance | Completed 2026-12-31 | [Retest and owner disposition](04-followup-review.md#local-acceptance) · [Entry decisions](05-acceptance.md#entry-decisions) |
| [5A · Clickable prototype](05A-prototype.md) | R0 complete, Phase 4 accepted and 5A separately assigned | Joy reviews the mobile and desktop design SHA | Accepted 31 December 2026 | [Decision on 8a63979](05A-review.md#design-decision) · [Gallery](05A-evidence/README.md) · [Register](05-acceptance.md) |
| [5B · Static website](05B-website.md) | Design approved and functional assignment | Scoped tooling approved, merge authorized after review | Reviewed · 31 Dec | [PR #9](https://github.com/InfPenguin37/ipo-intelligence/pull/9) · [Review](05B-corrections-review.md#merge-review) · [Original gallery](05B-evidence/README.md) |
| [5C · Integrated verification](05C-verification.md) | 5B delivered | Local website decision | Accepted · 1 Jan 2027 | [PR #10](https://github.com/InfPenguin37/ipo-intelligence/pull/10) · [Joy's decision and limitations](05C-review.md#owner-acceptance) |
| [T · Initial supervised trial tools](06-01-trial-tools.md) | Phase 5 accepted, T assigned | Review scope, isolation and rehearsal | Changes requested at `5bcbda3` | [Review findings F1–F5](06-01-review.md#independent-review) despite 886 passing tests |
| [T · Corrective pass TC0–TC8](06-01-corrections.md) | Joy separately assigns Sol | Astra re-reviews, then Joy decides T acceptance including T04 wording | Reviewed for merge · 2 Jan 2027 | [Review packet](06-01-corrections-review.md) · [T01–T12](06-acceptance.md#t--offline-trial-tools) and [corrective evidence](06-acceptance.md#corrective-evidence). Offline only |
| [Q · Qualification](06-02-qualification.md) | Separate research assignment | Q1 private use, Q2 sharing and Q3 ₹0 design evaluated individually | Pending | [Evidence matrix](06-acceptance.md#q--documentary-qualification) · no provider tests |
| [L · Phase 3D.2 real lifecycle](03D-live.md) | Accepted T, permitted Q1 routes and named live scope | Joy accepts a prospective mainboard cycle and interventions | Pending | Private CLI only. May overlap P. Required before readiness |
| [P · Shared publication](06-03-shared-site.md) | Accepted T and agreed Q2/Q3 scope, P assigned | Approve shared contract and reader | Pending | Local invented fixtures only. L can run in parallel |
| [H · Operations](06-04-operations.md) | Accepted P and Q3 candidate | H1 local first, H2 target separately authorized, H3 optional | Pending | No live website. Keep costs at ₹0 |
| [R · Release](06-release.md) | Accepted L, P and H, current grants and R1 assigned | R1 readiness review, then separate R2 launch decision | Pending | [R01–R05](06-acceptance.md#r--readiness-and-launch) · no ML |
| [7 · Extensions](07-extensions.md) | 6 reviewed | Approve a single experiment | Unscheduled | Parked |

[2C–2E](02-ml-deferred.md) is a separate deferred workstream. Observation-only work can proceed through its own approval gates. Serving forecasts still requires joint review, per-output 2E approval, forecast-specific rehearsal and explicit publication approval.

## Prompt for the next agent

> Read the [Stage T merge review](06-01-corrections-review.md#merge-review) and [T04 qualification](06-acceptance.md#corrective-evidence). Record Joy’s decision when provided. The next separately assignable work is [Q documentary qualification](06-02-qualification.md). Wait for that assignment. No live collection, provisioning or launch follows from a merge.

## Keeping progress across sessions

- Start with the first unfinished step in the authorized plan. Historical checklists and earlier continuation prompts do not reopen merged phases. Validate earlier evidence against the checkout.
- Treat checklists as required unless marked optional or conditional. Record the reason for any skipped test or unavailable source. Separate simulated results from live evidence.
- After each section update progress with the completed work, commit ID, last passing command and first remaining task. For interrupted work include the branch, blocker and recovery command. Keep sensitive inputs local.
- Copy the review template for each milestone into a dated entry or PR. Preserve earlier entries. At review, update the corresponding row above with dates, decision (accepted, revise or deferred), evidence link and any prerequisites. Record the owner's actual decision separately from the agent's recommendation.
- If evidence is insufficient, document a withheld or partial outcome. Continue the next milestone only after owner review. A withheld forecast allows collection and website work to proceed once approved.

## Working agreement

1. Read the selected file end to end. Inspect current code, repository instructions and `git status --short --branch`. Confirm the base includes the last approved phase. Preserve unrelated edits. Use a fresh feature branch from the approved base. Commit logical changes separately when authorized. Keep the roadmap revision accessible on each branch and carry forward accepted progress entries. Follow current authorization for installs, commits, pushing, PRs, merging and remote changes. A plan file alone gives no permission to provision services, use credentials, publish or spend money.
2. Use the existing `ipo-intel` Conda environment. Run from the repository root. Record baseline failures first. Run focused checks after each change and the complete available suite at handoff. Run the suite before exporting sandbox settings or use a separate clean terminal. Use a new temporary data root for experiments, migrations and training. The app can write SQLite tables on startup and training can replace a model. Seed-dependent manual tests need a copy of `seed/` in the temporary root.

```bash
conda activate ipo-intel
git status --short --branch
git log -1 --oneline
export PYTHONPATH="$PWD/src"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python -m pytest -q --tb=short
git diff --check
```

For isolated CLI experiments use a separate terminal with the same environment. Keep all exports scoped to that terminal.

```bash
export IPO_HOME="$(mktemp -d)"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/research/forecast_ledger.csv"
export IPO_ENABLE_SCRAPERS=0
export IPO_ENABLE_AUTOMATION=0
cp -R seed "$IPO_HOME/"
python -m ipo_intel.cli observe --dry-run
```

3. For real-data audits use read-only access or a consistent SQLite backup. Use a separate candidate output directory, check row counts and hashes, and rehearse rollback on a copy. Before any approved migration, preserve the original database, personal CSV, manual data and model files. Keep runtime data, proprietary responses, tokens and trained artifacts out of Git. Commit small synthetic fixtures and reproducible manifests where permitted.
4. Preserve CLI and Streamlit workflows including offline/manual analysis. Avoid reintroducing retired GMP inputs, proxies derived from them or legacy artifacts. Keep long-term investment work parked. Reuse existing logic before adding dependencies. Use legitimate public or authorized sources and observe access terms, rate limits and redistribution rights.
5. Use India-local business dates and timezone-aware UTC instants. The per-share outcome is exchange listing open minus final issue price. Percentage gain divides that difference by the final issue price and multiplies by 100. Require NSE for NSE or dual listings. Require confirmed BSE-only status to use BSE. Unknown evidence stays pending. Ignore closing prices, adjusted prices and band endpoints as substitutes for outcome evidence.
6. Distinguish scheduled forecasts, manual estimates, historical simulations and prospective results. Preserve source identity, issue identity, timestamps and revisions. Every user-facing number needs a unit and an as-of time or evaluation period. Show missing data explicitly.
7. Keep recurring operating cost at ₹0. Verify current provider terms at decision time. If a limit or permission blocks one piece, implement and test independent pieces locally. Document the exact blocker and recovery path. Never invent success, accuracy, live observations or free capacity.

## Decisions for the owner

Use these defaults to plan reversible work. Record any changes here and in the affected phase before execution.

- Design for anonymous readers of Indian mainboard IPOs. Administration and personal research remain private. No accounts or investment recommendations. Public launch needs separate approval.
- Only after the separate [joint ML restart](02-ml-deferred.md), evaluate final confirmed subscription first and keep pre-open and both bid-day closes separate. Prioritize median percentage gain and an uncertainty interval. Probability and implied rupee prices need independent validation and clear assumptions.
- Supervise real observations only within [the approved live window](03D-live.md). New verified listings form the initial results. Keep historical data intact and excluded from this cohort.
- Keep Streamlit usable as a private research desk. Joy selected a static React and TypeScript website for 5B. See the [Phase 5 decisions](05-website.md#2--product-decisions). Only the scoped local tools are approved. No hosted provider is approved.
- A milestone can be reviewed with documented limitations. Record the owner's decision as accepted, revise, or deferred, with a date and any prerequisites for resuming.

The [operating guide](../FORECAST_HISTORY.md), [ML evidence](../ML_TECHNIQUES.md), [experiment outline](../ML_PLAN.md) and [deployment notes](../DEPLOYMENT.md) describe the starting system. Resolve discrepancies against current code and test evidence.

The [3D operator guide](03D-operations.md) describes the local lifecycle command and offline rehearsal.
