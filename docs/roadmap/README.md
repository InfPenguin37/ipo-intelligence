# IPO Intelligence roadmap

Start here when handing the repository to a new coding agent. Phase 1 merged in [PR #1](https://github.com/InfPenguin37/ipo-intelligence/pull/1) at `8d30ecb`. Development is paused pending a phase selection. These files describe future work and the evidence needed to accept it. The owner controls each transition.

## Schedule and review points

The schedule uses milestones. No calendar deadlines or team capacity were supplied. Set the target date when starting each phase. Record actual dates and any change to the next milestone at review. A blocked live experiment can take weeks of new listings even after its code is ready.

| Phase | Starting status | Review outcome | Target / actual |
| --- | --- | --- | --- |
| [1 · Local foundation](01-local-foundation.md) | Merged | Confirm baseline and remaining gaps | Merged / PR #1 |
| [2 · Data and ML](02-data-and-ml.md) | Proposed next | Decide which forecasts can be shown, with evidence | TBD / — |
| [3 · Automation](03-automation.md) | Planned | Demonstrate unattended collection and recovery | TBD / — |
| [4 · Hosting](04-hosting.md) | Planned | Choose a zero-cost design and prove it in staging | TBD / — |
| [5 · Website](05-website.md) | Planned | Review a functional, mobile-friendly preview | TBD / — |
| [6 · Release](06-release.md) | Planned | Decide whether to launch publicly | TBD / — |
| [7 · Extensions](07-extensions.md) | Parked | Select and review one optional experiment at a time | Unscheduled |

## Prompt for the next agent

> Execute only the phase in the attached Markdown file. Read its linked working agreement and inspect the current checkout first. Follow the checklist in dependency order, use the existing Conda environment, preserve historical data and keep operating cost at zero. Work through all authorized steps and test normal entry points. Record evidence, blockers and deviations in the phase review. Stop for my review before starting another phase.

## Keeping progress across sessions

At the start of each session, find the first unchecked item in the selected phase and verify any prerequisite evidence. After each completed section, tick only verified items, add the relevant commit or evidence link and record the next unchecked task. If interrupted, leave the reproduction command, active branch and remaining blocker beside that task. For a review stored in a PR, add its URL to the phase file. After owner review, update the schedule above and record the decision below.

| Phase | Decision and date | Evidence or PR | Changes required before continuing |
| --- | --- | --- | --- |
| 1 | Merged | [PR #1](https://github.com/InfPenguin37/ipo-intelligence/pull/1) | See the baseline limitations |
| 2 | Pending | — | — |
| 3 | Pending | — | — |
| 4 | Pending | — | — |
| 5 | Pending | — | — |
| 6 | Pending | — | — |
| 7 | Parked | — | Select one extension |

## Working agreement

1. Read the selected file end to end. Inspect current code, repository instructions and `git status --short --branch`. Confirm the base includes the last approved phase. Preserve unrelated edits. Use a fresh feature branch from the approved base. Keep logical commits separate. Follow current authorization for installs, commits, pushing, PRs, merging and remote changes. A plan file alone gives no permission to provision services, use credentials, publish or spend money.
2. Use the existing `ipo-intel` Conda environment. Run from the repository root. Record baseline failures first. Run focused checks after each change and the complete available suite at handoff. Use a new temporary data root for experiments, migrations and training. The app can write SQLite tables on startup and training can replace a model. Seed-dependent manual tests need a copy of `seed/` in the temporary root.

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
cp -R seed "$IPO_HOME/"
python -m ipo_intel.cli evaluate-predictions
```

3. For real-data audits use read-only access or a consistent SQLite backup. Use a separate candidate output directory, check row counts and hashes, and rehearse rollback on a copy. Before any approved migration, preserve the original database, personal CSV, manual data and model files. Keep runtime data, proprietary responses, tokens and trained artifacts out of Git. Commit small synthetic fixtures and reproducible manifests where permitted.
4. Preserve CLI and Streamlit workflows including offline/manual analysis. Avoid reintroducing retired GMP inputs, proxies derived from them or legacy artifacts. Keep long-term investment work parked. Reuse existing logic before adding dependencies. Use legitimate public or authorized sources and observe access terms, rate limits and redistribution rights.
5. Use India-local business dates and timezone-aware UTC instants. The per-share outcome is exchange listing open minus final issue price. Percentage gain divides that difference by the final issue price and multiplies by 100. Require NSE for NSE or dual listings. Require confirmed BSE-only status to use BSE. Unknown evidence stays pending. Ignore closing prices, adjusted prices and band endpoints as substitutes for outcome evidence.
6. Distinguish scheduled forecasts, manual estimates, historical simulations and prospective results. Preserve source identity, issue identity, timestamps and revisions. Every user-facing number needs a unit and an as-of time or evaluation period. Show missing data explicitly.
7. Keep recurring operating cost at ₹0. Verify current provider terms at decision time. If a limit or permission blocks one piece, implement and test independent pieces locally. Document the exact blocker and recovery path. Never invent success, accuracy, live observations or free capacity.

## Decisions for the owner

Use these defaults to plan reversible work. Record any changes here and in the affected phase before execution.

- Start with mainboard IPOs and a local research user. Public anonymous read access is a proposal for later review. Avoid accounts and personal investment recommendations by default.
- Evaluate final confirmed subscription first. Keep pre-open and both bid-day closes separate. Prioritize median percentage gain and an uncertainty interval. Probability and implied rupee prices need independent validation and clear assumptions.
- When historical timestamps are insufficient, finish the Phase 2 audit and tooling, record a withheld model decision, then bring forward Phase 3 collection at review. Revisit Phase 2 with fresh data. Avoid a circular dependency between collection and model readiness.
- Keep Streamlit usable until a replacement earns approval. Select hosting and frontend technologies using measured requirements. No provider is preselected.
- A phase can be reviewed with documented limitations. Record the owner's decision as accepted, revise, or deferred, with a date and any prerequisites for resuming.

The [operating guide](../FORECAST_HISTORY.md), [ML evidence](../ML_TECHNIQUES.md), [experiment outline](../ML_PLAN.md) and [deployment notes](../DEPLOYMENT.md) describe the starting system. Resolve discrepancies against current code and test evidence.
