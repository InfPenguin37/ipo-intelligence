# Phase 3 · Automated collection and outcome tracking

Apply the [final collection decisions](03B-owner-decisions.md) throughout. The original 3A–3B notes are background wherever superseded.

Follow the [master order](README.md#schedule-and-review-points). [3B structural closure](03B-closure.md) merged in PR #3 at `203afe6`. [3C reliability](03C-acceptance.md) merged in PR #4 at `db5b5ca`. The earlier checklists, stop points and submission notes below are history. Start only the separately authorized [3D.1 offline plan](03D-offline.md). Keep the [ML pause](02-ml-deferred.md).

## 3A · Trace and define the job schedule

Start in `src/ipo_intel/operations.py`, `calendar.py`, `tracking.py`, `cli.py`, `config.py` and `fetchers/`. Preserve existing commands. Keep prediction, retraining and forecast evaluation jobs outside the observation schedule. Keep the two confirmation CSV routes and `migrate-ledger`. Treat the following as IST operating rules.

| Job | Due rule | Completion evidence |
| --- | --- | --- |
| Calendar | Daily from 07:00, manual retry with current cooldown | Validated full feed, or explicit partial/stale state |
| Financials | On discovery, then if incomplete or source revised before listing | Dated version with source and changed fields |
| Subscriptions | Once per 30-minute window on actual bidding sessions | Observed values and source time |
| Market indicators | Daily after publication on applicable trading days | Dated close and source availability for approved features |
| Retraining review | Deferred to the joint ML workstream | No scheduled job |
| Checkpoint | Before opening or upon confirmed applicable bid-day close | Forecast ID or reason skipped |
| Outcomes | On actual listing date after opening evidence is published, then retry pending | Sourced final price and benchmark open |
| Performance | When a prediction, opportunity or relevant outcome changes | Consistent revision and cohort counts |

- [x] Build a deterministic due-job function with an injectable clock. Use documented issue sessions for holiday gaps, special sessions and revisions. Untimed calendar dates support raw observation only. A clock alone cannot establish close or final subscription.
- [x] Expose a one-shot dry run listing due, skipped and overdue work and reasons. Use the same planner for a scheduler and operator reruns. Persist successes and attempts independently of the UI.

### Checkpoint parity

First reproduce the [post-merge findings](02-data-and-ml.md#post-merge-review). Use the synthetic schedule in `tests/test_feature_availability.py` with sessions on April 6, 8 and 9, 2026, a 10:00 IST open, 17:00 IST closes and April 10 listing. Require equal decisions in the CLI, scheduled writer and research export.

| IST decision | Current operational / research result | Required behavior |
| --- | --- | --- |
| April 6, 08:30 | Reject / allow | Allow pre-open with dated terms |
| April 6, 10:30 | Allow / reject | Reject day-one close until confirmed after the session |
| April 8, 17:30 | Reject / allow | Accept day-two close with timely confirmation |
| April 9, 11:30 | Allow / reject | Reject final subscription before the actual close |

Use one evidenced session rule for all paths, including manual confirmations. If session evidence is missing, continue raw collection and mark the checkpoint unresolved. Retain accurate publication, observation and ingestion times.

## 3B · Validate sources and preserve observations

- [x] Connect stored observations to the Phase 2B evidence format. A complete synthetic issue produces one final-subscription candidate. A late correction leaves earlier inputs unchanged. Replays preserve the original decision and issue ID. See the continuity log for the live evidence gap.

- [ ] Inventory source URLs, supplied fields, units, publication lag, access and redistribution terms. Verify one legitimate live sample per enabled path if allowed. Keep sanitized fixtures for offline tests. Disable unproven fallbacks. An HTML challenge or a changed schema is a failed refresh.
- [ ] Keep one stable issue ID through name changes, revised dates and calendar expiry. Preserve inactive and closed issues awaiting outcomes. Retain the last successful schedule on outage and partial refresh, and show its true age. Ensure legitimate empty schedules clear current items without losing prior records.
- [ ] Separate subscription retrieval from expensive financial parsing where the source permits. Deduplicate network requests, preserve immutable data vintages, and retain distinct observed, published and ingested times. Never turn missing categories into zeros. Apply decreases directly. Retain the live state and selected milestones only for new subscription readings.
- [ ] Confirm checkpoints only from explicitly labeled source snapshots or sourced operator input. Preserve the original checkpoint and record revisions separately. Require terms, model and inputs available at prediction time. A missing compatible model records a skipped opportunity while collection continues. Track total eligible issues even when a job never ran.
- [ ] Validate an official exchange or authorized feed for both actual open and final issue price. Match stable identifiers and actual listing date. Check the benchmark rules in `outcomes.py`. Apply the latest received value for each benchmark field automatically. Missing NSE for a dual issue remains pending. Retain manual CSV verification if automated evidence is insufficient and mark that route as operator-assisted.

- [ ] Produce a daily quality report per source and field. Report actual attempts, successes, missing categories, carried fields and source errors. Derive eligible issues independently of forecast attempts. Preserve the denominator even if model availability is zero.
- [ ] Provide a local observation-only runner with idempotent window keys. Exercise calendar, financials, permitted market observations and subscriptions against isolated storage. A missing model must allow all observation jobs to run. Unattended activation requires separate approval.

## Stop after 3B

Run `python -m pytest -q tests/test_calendar.py tests/test_parsers.py tests/test_tracking.py` and shared checks. Demonstrate two runs in one window, the next window, a missed window and an outage. Show that disabling the runner stops future work and earlier observations remain available. Hand off example records, field coverage, source restrictions, cutoff rules and any missing live evidence. Complete [the acceptance register](03B-acceptance.md) before requesting acceptance. Stop before 3C.

## 3C · Make retries safe

Completed through P23. See the [acceptance register](03C-acceptance.md) and [continuity](03C-continuity.md) for the progression of reviews, evidence and limits. Reuse the concurrency, crash recovery, rate limit and timestamp tests in 3D.

## Stop after 3C

Demonstrate observation-only defaults, safety during retries, recovery, status output and the disable switch. Record measured timings, failures and remaining interventions. No unattended activation without separate approval. Request owner acceptance and specific authorization for 3D.

## 3D · Acceptance rehearsal

Joy split this milestone on 27 December 2026. These are the two active specifications.

1. [3D.1 offline rehearsal](03D-offline.md) covers correction-safe listing outcomes, read-only issue inspection, deterministic CLI lifecycle and failure tests, resource measurements and a rehearsed operator guide. Use the [register](03D-acceptance.md) and [continuity](03D-continuity.md). Stop after local evidence for independent review. No live trial, scheduler, UI development or forecast work.
2. [3D.2 live validation](03D-live.md) requires separate authorization after offline acceptance. Observe a real mainboard IPO prospectively through verified settlement. Document operator intervention. Leave gaps visible. Simulation and one-off provider probes cannot close this gate.

After 3D.1 acceptance, separately approved local 4 and then 5 can proceed alongside the live track. Public launch requires accepted 3D.2 evidence. Forecast-specific rehearsal remains deferred until the joint ML workstream permits it.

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

### 3C local implementation review · 26 December 2026

| Review item | Recorded result |
|---|---|
| Status | Astra requested changes at `b623bb7`. See the [correction plan](03C-corrections.md) |
| Delivered | Local commits through `8644e05` on `phase-3c-reliability`, based on `203afe6` |
| Evidence | 352 Conda tests passed. See the [continuity log](03C-continuity.md) for the commands and simulated measurements |
| Operations | Additive SQLite coordination tables, WAL backup and reopening exercised locally. ₹0 recurring cost |
| Decisions | Scheduled execution defaults off. Cache scoped to one Streamlit session. HTTP deadline is cooperative and writes are fenced after lease expiry |
| Remaining work | Review [open acceptance cases](03C-acceptance.md) and close remaining evidence before sign-off. Live lifecycle remains a separate milestone |

### 3C corrective handoff

Sol submitted the local corrective revision `9679da2`. All seven independent probes now pass and the full Conda suite passed 385 tests. Eighteen criteria retain open verification cases. See the [register](03C-acceptance.md) and [handoff](03C-continuity.md#corrective-handoff). Astra’s review is next.

## Continuation prompt

> Use the [master order](README.md#schedule-and-review-points) and [current handoff](03D-continuity.md). The 3C handoff entries are preserved as historical submissions.

### Phase 3C final local review handoff

The final correction pass addressed P8–P15 and the 18 open acceptance rows. The full Conda suite passed 449 tests at `d14f415`. The [register](03C-acceptance.md) records 36 criteria with local evidence. The [verification report](03C-continuity.md#s11--final-local-verification) includes the WAL rehearsal, process recovery, mocked request counts and remaining runtime limits. Request Astra’s independent review and then record Joy’s decision. Automation is inactive and Phase 3D remains gated.

### Phase 3C reliability closure handoff

The [F0–F7 closure](03C-reliability-closure.md) is complete locally. See the [independent review handoff](03C-reliability-closure-review.md) and [acceptance register](03C-acceptance.md) for the four corrections and 36 evidenced criteria. Await Astra’s review and Joy’s decision before Phase 3D.
