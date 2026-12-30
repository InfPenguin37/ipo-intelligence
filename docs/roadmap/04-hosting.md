# Phase 4 · Persistent storage and zero-cost hosting

**Merged via [PR #6](https://github.com/InfPenguin37/ipo-intelligence/pull/6) at 9e1f735.** Review [the closure evidence](04-closure-review.md) against P44–P51 and the [acceptance register](04-acceptance.md) using [R0](05-continuity.md#r0--review-only). Joy requires this further review before local acceptance. 5A, external operation, ML and Phase 3D.2 remain unassigned.

**Observation-only milestone.** Require accepted [3D.1 offline evidence](03D-acceptance.md) and separate authorization. [3D.2](03D-live.md) may remain pending during local work. Compare designs, simulate staging locally and rehearse recovery with synthetic data. External resources, credentials, real transfers, scheduled jobs and deployment require separate authorization. Keep remote claims unverified until measured. Forecast and accuracy fields must support unavailable states. Do not provision models or run ML jobs. [Restart rules](02-ml-deferred.md)

Read the [working agreement](README.md#working-agreement), [current deployment notes](../DEPLOYMENT.md) and accepted 3C and 3D.1 evidence. Bring measured calls, storage and runtime. Include real observations only if separately authorized and available. The goal is a recoverable local staging simulation with a hard ₹0 operating budget. Keep the current workflow available throughout.

The detailed [H0–H14 execution plan](04-execution.md) governs this local assignment. Track progress in the [acceptance register](04-acceptance.md) and [continuity](04-continuity.md).

## 4A · Make the hosting decision

- [ ] Confirm intended audience, geographic availability, expected traffic, privacy, ownership and whether an always-on personal device is acceptable. Treat paid domains and mandatory paid add-ons as outside the budget. Default to provider subdomains and anonymous reads.
- [ ] Compare at least the options below against the same workload. Verify official documentation on the decision date. Record URLs, plan names, quotas, overage behavior, eligibility, required payment details, suspension, inactivity, retention, egress and backup limits. Avoid relying on trial credits or promises of future pricing.

| Candidate | What to prove |
| --- | --- |
| Existing Streamlit plus persistent storage | Wake time, durability after restart, concurrent access and separate scheduler |
| Static frontend plus versioned public snapshots | Update latency, build limits, CDN caching, private writer and atomic publication |
| Static or server-rendered frontend plus database API | Read/write controls, query volume, regional latency, database size, backups and migrations |

Evaluate Cloudflare Pages or equivalent, D1, Supabase and GitHub Actions only as candidates. Keep Python collection and offline training unless the evidence supports a change. A scheduler with an ephemeral filesystem needs durable state between runs. Verify whether provider schedules can meet the actual 30-minute requirement.

- [ ] Build a monthly cost worksheet using normal and peak bidding months. Calculate collector runs × rounded runtime, retries, requests per issue, rows per window, retained bytes including indexes, build minutes, traffic × payload bytes, API reads, backup size and restore egress. Include dashboard refreshes and bots. Show measured inputs, assumptions and headroom.
- [ ] Warn at 70% of each free allowance. At 85% disable optional enrichment and excess builds, serve the dated last good snapshot and reserve capacity for required observations and recovery. Enforce a hard stop before a charge, allowing for in-flight work, reporting lag and retries. Only resume after verifying actual headroom. Test the limit locally. Reject any design that can automatically incur paid overages. Document the decision, fallback and trigger for reevaluation. If none qualifies, preserve the local workflow and deliver a staging simulation.

- [ ] Start with a private Python observation writer and versioned read-only snapshots as the simplest candidate. Justify added complexity with evidence. Diagram collection, persistent storage, recovery, permitted publication and read-only access. Keep future model work outside the running design.

## 4B · Define data boundaries

- [ ] Inventory `store.py`, `operations.py`, `tracking.py`, `forecast_ledger.py` and `app.py`. Find SQLite-specific assumptions, primary keys, foreign keys, uniqueness, triggers, timezone strings and transaction boundaries. Keep one authoritative writer per issue. Prefer a read-only publication layer if sufficient.
- [ ] Define a versioned public schema for calendar, issue detail, latest permitted observations, checkpoint forecasts, settled outcomes and aggregate performance. Include stable IDs, units, timestamps, as-of revision, availability and reason codes. Use explicit allowlists. Keep personal forecasts, uploaded files, raw responses, logs, unpublished models, credentials and manual overrides private.
- [ ] Publish one internally consistent revision. Upload and validate all objects before switching the pointer. Keep the last known good revision and verify compatibility with the previous reader. For a database, enforce equivalent transactional consistency, read restrictions and idempotent writes. Deny anonymous changes and privileged browser credentials.
- [ ] Distinguish development, staging and production configuration. Use least-privilege job identity, protected secrets and documented rotation. Keep test jobs isolated from live writes. Ensure untrusted PRs cannot invoke privileged jobs.

## 4C · Rehearse migration and recovery

1. Require a successful independent restore before moving authoritative records. Take a consistent local backup and manifest. Test restoration to a fresh directory. Include operational tables, legacy history and private archives in the backup, subject to retention rights.
2. Migrate a sanitized copy. Compare row counts, IDs, nullable fields, issue links, latest revision, forecast hashes and sample metrics. Repeat with duplicates and a stopped transfer. Compare to the SQLite reference.
3. Exercise a disposable staging environment when authorized. Publish two revisions, simulate a failure partway, restart the scheduler, confirm fresh and stale reads, then switch back to the prior version. Verify no duplicate jobs after resuming.
4. Demonstrate an independent restore and measure recovery time and potential data loss. Document backup cadence, retention budget and who can restore. Prevent split writes during rollback.
5. Run the Python suite, adapter contract tests and budget simulation. Check that no personal row or secret appears in public output. Record deployment commands, manual setup, shutdown procedure and evidence of ₹0 cost for both normal and peak estimates.

Run `python -m pytest -q tests/test_tracking.py tests/test_forecast_ledger.py` plus the shared suite. Include reproducible staging and budget test commands from the chosen implementation. Exercise 69%, 70%, 84%, 85% and projected exhaustion, including a stale meter and a provider outage.

**Review decision** — approve a specific local architecture, schema revision, operating limits, simulation evidence and recovery procedure before local website work. Record unknown live load, rights and provider behavior explicitly. Recheck against accepted 3D.2 observations and target hosting evidence before release. Keep production launch in Phase 6.

## Close the milestone

Run the [shared verification steps](README.md#working-agreement) and the checks for the authorized milestone. Write the following review in this file or the PR. Link durable evidence and redact private data. Leave unfinished items unchecked.

| Review item | Fill in at handoff |
| --- | --- |
| Status | Ready for review, partial or blocked |
| Planned and actual dates | Start, target, finish, reason for variance |
| Delivered | Commit IDs, files, visible changes, command to reproduce |
| Evidence | Commands, results, sample sizes, failures, skipped checks |
| Operations | Cost, storage, migration, backup and rollback tested |
| Decisions | Assumptions, deviations, risks, owner decisions needed |
| Remaining work | Next safe step, dependency and acceptance test |

Stop here for the owner's review. A passing test suite alone does not authorize the next phase.

## Continuation prompt

> Resume Phase 4 only within the milestone authorized in the [roadmap](README.md#schedule-and-review-points). Verify the previous decision and checkout, then continue from the recorded next task. Verify the dated budget worksheet and restore evidence before proposing hosting approval. Update the checklist, record evidence and commit IDs, and stop at the next owner review.
