# Phase 3 · Automated collection and outcome tracking

Read the [working agreement](README.md#working-agreement) and [current job guide](../FORECAST_HISTORY.md). Begin after the Phase 2 review, including an explicit decision to gather data while forecasts are withheld. Goal: demonstrate a repeatable unattended local cycle and a scheduler interface portable to Phase 4.

## 3A · Trace and define the job schedule

Start in `src/ipo_intel/operations.py`, `calendar.py`, `tracking.py`, `cli.py`, `config.py` and `fetchers/`. Reuse the five existing refresh, prediction and evaluation commands. Keep the two confirmation CSV routes and `migrate-ledger`. Treat the following as IST operating rules.

| Job | Due rule | Completion evidence |
| --- | --- | --- |
| Calendar | Daily from 07:00, manual retry with current cooldown | Validated full feed, or explicit partial/stale state |
| Financials | On discovery, then if incomplete or source revised before listing | Dated version with source and changed fields |
| Subscriptions | Once per 30-minute window on actual bidding sessions | Observed values and source time |
| Checkpoint | Before opening or upon confirmed applicable bid-day close | Forecast ID or reason skipped |
| Outcomes | On actual listing date after opening evidence is published, then retry pending | Sourced final price and benchmark open |
| Performance | When a prediction, opportunity or relevant outcome changes | Consistent revision and cohort counts |

- [ ] Build a deterministic due-job function with an injectable clock. Use actual exchange holidays, special sessions, revised bidding dates, shortened issues, suspensions, withdrawals and postponements. Keep monitoring hours configurable. A clock alone cannot establish close or final subscription.
- [ ] Expose a one-shot dry run listing due, skipped and overdue work and reasons. Use the same planner for a scheduler and operator reruns. Persist success and retry state independently of the UI. Document the host-awake and network requirements of local scheduling.

## 3B · Validate sources and preserve observations

- [ ] Inventory source URLs, supplied fields, units, publication lag, access and redistribution terms. Verify one legitimate live sample per enabled path if allowed. Keep sanitized fixtures for offline tests. Disable unproven fallbacks. An HTML challenge or a changed schema is a failed refresh.
- [ ] Keep one stable issue ID through name changes, revised dates and calendar expiry. Preserve inactive and closed issues awaiting outcomes. Retain the last successful schedule on outage and partial refresh, and show its true age. Ensure legitimate empty schedules clear current items without losing prior records.
- [ ] Separate subscription retrieval from expensive financial parsing where the source permits. Deduplicate network requests, preserve immutable data vintages, and retain distinct observed, published and ingested times. Never turn missing categories into zeros. Detect retractions and decreasing counts as review events.
- [ ] Confirm checkpoints only from explicitly labeled source snapshots or sourced operator input. Preserve the original checkpoint and record revisions separately. Require terms, model and inputs available at prediction time. A missing compatible model records a skipped opportunity while collection continues. Track total eligible issues even when a job never ran.
- [ ] Validate an official exchange or authorized feed for both actual open and final issue price. Match stable identifiers and actual listing date. Check the benchmark rules in `outcomes.py`. Resolve disagreements through a review queue. Missing NSE for a dual issue remains pending. Retain manual CSV verification if automated evidence is insufficient and mark that route as operator-assisted.

## 3C · Make retries safe

- [ ] Use a unique issue/job/window key, short transaction or lease, bounded network timeouts, rate limits, retry backoff and recovery after a crashed worker. Avoid transactions held across network calls. Reject stale responses that would overwrite newer data. Keep jobs resumable after partial batch failures.
- [ ] Distinguish successful empty, partial, source unavailable, rate limited, invalid, stale, pending, disabled and terminal states in structured output. Record job ID, attempt number, source, duration, rows changed and next retry. Redact messages. Make failure visible to the scheduler through exit status.
- [ ] Compute a revision from all contributing records for each evaluation. Confirm corrected outcomes update scores, while page views and unrelated changes do not rerun evaluation. Preserve prior evidence. Document coverage denominators for missed jobs and model unavailability.
- [ ] Prepare a local schedule example and an explicit disable procedure. Keep actual job activation subject to owner approval. Plan catch-up on restart for observable data only. Never create an earlier forecast from later snapshots.

## 3D · Acceptance rehearsal

Use a temporary database and deterministic fake clock. Replay discovery → pre-open → two confirmed bidding days → final subscription → listing → correction. Run with a compatible synthetic model and again without a model. Assert one scheduled row per issue/checkpoint/artifact, immutable payloads, recomputed actuals and zero duplicate side effects. Show a source outage on one issue leaves other issues processing.

Test overlapping runners, restart after snapshot write, rate limits, holiday between day one and day two, year boundary, delayed listing, suspended issue, missing venue and true zero returns. Run targeted calendar, parser, tracking and UI tests, then the full suite. For live observations record the time range and gaps. Label a simulated overnight cycle as a simulation.

Deliver job commands and example outputs, source coverage matrix, measured calls per bidding day, failure/retry log, unresolved manual actions, disable instructions and resource estimates for Phase 4. Review whether observed data can now satisfy Phase 2.

## Close the phase

Run the [shared verification steps](README.md#working-agreement) and the phase-specific checks above. Write the following review in this file or the PR. Link durable evidence and redact private data. Leave unfinished items unchecked.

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
