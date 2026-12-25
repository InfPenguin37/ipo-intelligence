# Phase 3B corrective pass 2 · Sol implementation guide

**Historical record.** Follow the [active structural closure plan](03B-closure.md) for execution.

**Implementation and review handoff.** The [acceptance record](03B-review-2.md) lists the tested corrections and open cases. The checklists below retain the original implementation criteria. Baseline [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3) at `d9dece9` on `review/phase-2-handoff`, upstream `origin/phase-3a-3b-observations`, main `4bf30b2`. See the [review findings and acceptance record](03B-review-2.md).

## 3B.9 · Handoff and operating rules

Read [master order and isolation commands](README.md), [active continuity](03-continuity.md), [original requirements](03-automation.md), [first corrections](03B-corrections.md), [first review](03B-review.md), [ML pause](02-ml-deferred.md), [source inventory](../SOURCE_COVERAGE.md) and [operator guide](../FORECAST_HISTORY.md). This pass governs the outstanding defects. Retain historical results and earlier commits.

- Verify `git status --short --branch`, `git branch -vv`, `git log -12 --oneline`, PR state and upstream revision. Preserve intervening work. Run the shared Conda baseline and diff checks. Expect 101 tests on the reviewed code. Isolate all manual experiments in a fresh temporary home with copied seed files, separate ledger and scrapers disabled. Never initialize or migrate the operational database during development.
- For every section reproduce each defect with a failing test first. Record the assertion and observed result. Implement and rerun focused tests, update this checklist, the review and continuity with exact commands, remaining failures and next task, then commit that section separately. Record its hash on the next update. Preserve partial work and recovery instructions on interruption.
- Keep SQLite, existing dependencies, ₹0 operating cost, private manual and offline workflows and historical data. Keep GMP excluded. Use deterministic inference stubs and isolated existing regression tests. Defer real-data cleaning, EDA, training, model replacement and publication to Joy’s joint ML session. No push, PR edits, merge, activation or Phase 3C without separate authorization.
- Suggested session boundaries are 3B.10, 3B.11, 3B.12, 3B.13, 3B.14–15, 3B.16 and 3B.17–18. Each section should be resumable from the local checkout.

## 3B.10 · Deterministic schedule reconciliation · P1

The reproduced four-slot case, rollback and later eligible reading passed. The persisted supersession provenance and disputed-window cases remain open.

Start with `reconcile_expectations`, `coverage_report`, the two window generators and `schedule_at`. Earlier projections can survive because the latest reconstruction never visits a future slot already removed by amendment.

- [ ] Build a pure generator taking issue identity, dated calendar and schedule revisions, applicable lifecycle events and an injected as-of instant. Return expected opportunities and unresolved reasons. No database writes, clock reads or network in this generator. Use parsed UTC instants, IST dates, stable tie-breaking, and half-open intervals. Never invent availability before discovery or ingestion.
- [ ] Split time at first reliable discovery, effective schedule revisions, suspensions, resumptions, postponement, withdrawal, identity decisions and listing updates. Retain provenance for equivalent revisions. Treat bidding opens, individual closes, session membership and relevant lifecycle changes as material. Ignore cosmetic names, repeat fetches, equivalent offsets and unrelated financial changes for opportunity identity. Ambiguous simultaneous schedules require review.
- [ ] Distinguish canonical issue ID, exact evidence revision, normalized schedule fingerprint, logical opportunity ID and opportunity revision ID. Subscription identity uses canonical issue, job, IST business date and aligned half-hour start. Checkpoint identity uses canonical issue, checkpoint and applicable opening or session close. A listing deadline amendment alone revises the interval while preserving its underlying event. Exclude insertion IDs, retry counts, report time and execution order from semantic keys.
- [ ] In one short transaction compare the complete derived set to **all** persisted expectations for the issue, including projections absent from the new generator. Preserve past valid windows, missed observations and immutable source records. Retire removed projections with effective time, reason and replacement link where available. Ensure at most one active revision per logical opportunity. Handle reversion to a prior schedule. Retrospectively disputed completed slots stay auditable and outside verified denominators pending review.
- [ ] Intersect each slot with applicable session, monitoring hours, discovery and revision intervals. Merge applicable parts of the same logical slot for counting. Match actual observation timestamps inside eligible portions. Preserve out-of-window raw readings. If the existing snapshot key blocks a later eligible reading, add append-only reading revisions and resolve one valid reading per logical slot. Roll back expectation and supersession changes together on failure.
- [ ] Reproduce the review fixture with initial final close at 11:30 IST, extension to 15:30 ingested at 11:31, shortening to 13:30 at 11:40, report at 16:30. Reconcile once between changes in one copy and only at the end in another. Both must yield four slots starting 11:30 through 13:00 and one applicable final checkpoint. Also test extensions, repeated equivalent revisions, changes mid-slot, suspension/resumption, withdrawal, prior valid misses, date-only changes, rollback, stale stored projections and restart.

## 3B.11 · Decision and forecast applicability · P1

The extended final checkpoint regression passed. Independent review should check the full matrix of amended sessions and existing aliases.

- [ ] Share an applicability resolver across planner, freezing, recording, research export, quality reporting and evaluation. Return status, reason, opportunity and revision IDs, decision ID and digest, applicability and review flag. Use pending, ready, frozen, superseded, review-required, expired and unavailable states consistently. Replace existence-only SQL checks for issue and checkpoint.
- [ ] Add versioned, append-only decision storage alongside the original one-row-per-issue/checkpoint table. Capture original and canonical IDs, checkpoint, logical opportunity and revision, applicable fingerprint, original cutoff, selected features, schedule, digest and creation time. Track supersession and review events separately. Read legacy payloads through a conservative adapter. Preserve original foreign keys, predictions and payload hashes.
- [ ] A change in one session should affect only dependent decisions. Check equivalent schedules and revised listing deadlines against the actual cutoff. Retain an invalidated decision historically. Require fresh applicable confirmation before freezing a replacement. Use a unique constraint and atomic insert/read-back to make retries idempotent.
- [ ] Count a forecast only with matching canonical identity, checkpoint, applicable decision and digest, schedule equivalence, prospective origin and eligible timestamp before listing. Keep the existing official forecast uniqueness rule. If an older forecast blocks reissuance, report review required and zero fulfillment for the revised opportunity. Leave reissuance policy for 2E.
- [ ] Test 17:00 final close, 17:15 decision on 8× and later extension to 18:00. Before a valid new confirmation the revised opportunity is pending or disputed, never done. After confirmation permit one replacement decision. Verify original bytes, zero reused forecasts, correct denominator, repeated attempts, amended day one, equivalent sessions, changed listing deadline and unresolved legacy records. Compare planner, coverage and research results.

## 3B.12 · Model timing and evidence versions · P1

Immediate future model and unknown contract regressions passed. Missing availability is withheld for official forecasts.

- [ ] Apply trusted artifact availability at every new official prediction, including immediate creation. Enforce availability ≤ decision cutoff ≤ actual forecast time < listing-day start, with forecast inside its evidenced window. Skip missing, invalid, naive, incompatible or later availability. Preserve existing immutable forecasts on replay. Never derive availability from filesystem dates, Git, filenames or current execution time. Current artifacts lacking trusted metadata remain withheld. Update synthetic successful fixtures with an explicit, eligible timestamp.
- [ ] Use separate validators for reviewed v1 imports, historical v1 evidence and strict v2 exports. Accept exact supported integer versions only. Reject unknown envelopes and unsupported or missing modern decision versions. A v1 envelope accepts only a recognized legacy shape. Reject modern fields disguised as legacy. Keep new linkage additive where compatible. If a new contract is necessary, introduce an explicit supported envelope/decision pair and retain old validators.
- [ ] Validate ID, issue and opportunity mapping, checkpoint, schedule, chronology, cutoff, complete selected features, applicable close, allowed basis, finite numeric values, digest and evidence parity. Reject duplicates for the same applicable opportunity. Distinguish multiple legitimate historical revisions. Emit reason counts. Export legacy records separately with their classifications. Reconstruct only recognized, unique legacy evidence with complete timely provenance. Keep ambiguous, damaged and unverified rows outside verified candidates.
- [ ] Stub tests must cover immediate and delayed attempts, future by two days, missing, naive, exactly-at-cutoff, eligible earlier, expired, already recorded and no model. Verify valid round-trip, corrupt digest, corrupt digest plus unsupported version, missing/boolean/string versions, envelope mismatch, late feature or schedule, invalid identity and genuine legacy compatibility.

## 3B.13 · Provider and fallback identities

Fallback-to-provider regression passed. The wider identity matrix remains an independent review focus.

- [ ] Keep existing canonical operational IDs. Add unique provider/alias mappings with evidence, basis and recorded time. Preserve review events with original observation, candidate IDs, reason, status and resolution timestamp. Resolve known canonical IDs, approved aliases, exact provider IDs and unique validated canonical detail URLs in order. Conflicting strong evidence goes to review. Never auto-merge on names, dates or issue size.
- [ ] Handle fallback → provider and provider → fallback. Preserve unresolved incoming observations and show an unresolved state while suppressing duplicate official opportunities. Distinct authoritative IDs with similar names remain independent absent contradictory identity evidence. Resolve historical joins through aliases without rewriting original references.
- [ ] Add read-only `ipo identity-review` and `ipo resolve-identity --candidate ID --canonical ID --source TEXT --reason TEXT`. Allow `--distinct` instead of `--canonical`. Check existence, mutually exclusive choices, nonempty evidence, conflicts and cycles. Identical retries succeed idempotently. Preserve resolution history. Reconcile affected opportunities transactionally after accepted resolution.
- [ ] Reproduce a date/name fallback followed by provider ID 567, then reverse the order. Test exact URL, rename, multiple candidates, independent same-name issues, accepted alias, distinct resolution, cyclic/conflicting retries, one calendar identity and one applicable settlement, preserved prior observations and immutable forecasts.

## 3B.14 · IST event attribution and historical reports

Opportunity and activity date regression and offset-aware CLI checks passed. Missing calendar vintages remain a limit.

- [ ] Preserve `ipo observation-quality --start YYYY-MM-DD --end YYYY-MM-DD`. Add `--date-basis opportunity|activity` (default opportunity) and `--as-of` (offset-aware instant, default current UTC). Reject reversed dates and invalid or naive timestamps. Apply inclusive IST business dates. Return evaluation time, opportunity date, eligibility bounds, actual observation, decision, forecast, listing and verification times where relevant.
- [ ] Calendar and financial activity use actual retrieval. Subscription opportunities use slot date. Pre-open uses the evidenced opening date. Bid-day and final opportunities use their applicable session dates. Outcomes use actual listing date. Activity reports group observations, decisions, forecasts, confirmations, verification and corrections by actual event date. A multi-day opportunity counts once.
- [ ] Filter input history before deriving state. Ignore later discoveries, schedules, supersessions, snapshots, decisions, confirmations, forecasts, settlements, corrections and identity resolutions. Use dated evidence for lifecycle fields. Missing history yields a reported limitation. Keep the date filter distinct from the as-of cutoff. Preserve read-only execution.
- [ ] Final close Dec 24 at 17:00, decision 17:15, listing Dec 30. Expect one Dec 24 opportunity and decision activity, none newly attributed Dec 25 or 29, one due outcome Dec 30. At 17:05 pending, at 17:20 recorded. Test later confirmation, prior-day pre-open activity, midnight, timezone offsets, year boundary, inclusive filters and evidence immediately before/after amendments, identity review and corrections.

## 3B.15 · One confirmation policy for CSV and JSON

Opposite-direction conflicts and explicit correction passed. Failed batches report the first conflict.

- [ ] Route both entry points through one normalization and acceptance service. Validate canonical issue, checkpoint, applicable close, source, revision, published/observed/ingested chronology, finite nonnegative multiples and at least one category. Distinguish missing from zero. Preserve raw polling separately. Retain superseded-session evidence for review.
- [ ] Accept first valid confirmation, identical retry and nonconflicting additions from the same source, revision and session. Omission never erases a value. Conflicting values or evidence enter review and stay out of feature selection pending explicit resolution.
- [ ] Support `ipo refresh-subscriptions --confirm confirmed.csv --correct --reason TEXT` and `ipo import-observation-evidence reviewed.json --correct --reason TEXT`. Require the flag and a nonblank reason together, an existing accepted confirmation, and a specific replacement revision. Apply correction semantics only to subscription evidence. Reject force flags on raw polling. Preserve ordinary schedule/term checks.
- [ ] Keep append-only history of accepted, pending and rejected records with preceding and replacement references, values, sources, issue, session, applicable checkpoint, timestamps and reason. Use stable input identities for repeated requests. Select only accepted evidence available at the cutoff. Late corrections cannot modify frozen features or forecasts.
- [ ] Validate the entire batch first. On conflict preserve deduplicated review evidence separately, return per-row results and a nonzero exit, and roll back all accepted changes from that batch. Permit explicit retry. Check transaction ownership so nested helpers cannot commit early.
- [ ] Test both directions with 1× followed by conflicting 9×. Retain 1× until explicit correction. Verify only later eligible selections receive 9×. Cover zero, blanks, additional categories, invalid combinations, correction without prior evidence, duplicates, conflicting batches and identical CLI outcomes.

## 3B.16 · Field-level quality

Fully missed subscription windows and category totals passed. The broader quality gaps are documented in the acceptance record.

- [ ] Share one calculation across runner, dry run and read-only reports. Group by IST date, provider from stored provenance, canonical issue, job, category, checkpoint and basis. Label unknown, legacy, operator and synthetic sources explicitly. Expose detailed rows and stable aggregates.
- [ ] For each expected field in completed verified windows count exactly one received, missing or invalid result. Include wholly missed windows. Count pending and unresolved separately. Stale is independent. Report last observed and successful times. Include complete, partial, failed and invalid requests, rejected matches, confirmation conflicts, decreases, retractions, pending outcomes and ambiguous schedules. Persist sanitized failure evidence when field attribution is known. Avoid inventing invalid fields from generic failures.
- [ ] Calendar freshness follows its daily full refresh deadline. Raw subscriptions use the latest completed applicable slot. Holidays and overnight gaps introduce no new misses. Financials use incomplete core fields or material revisions before listing. Flag disputed confirmations and due unresolved outcomes. Retain dated last good values.
- [ ] Report collection over completed verified slots, decision readiness and applicable forecast availability over eligible opportunities, verified outcomes over due outcomes and settled applicable forecasts over applicable forecasts. Keep artifacts and horizons distinct. Return null for undefined rates, zero for known zero successes. Discovery stays unknown without an independent universe. Separate withheld forecasts from unavailable accuracy.
- [ ] Test ten expected slots with eight snapshots and received counts 8/7/6/8 for total/QIB/NII/retail. Expect missing counts 2/3/4/2 with no invalid values. Repeat 6/10, pending slot, inferred hours, invalid field, zero, stale cache, holidays, multiple providers, partial refresh and daily/aggregate parity.

## 3B.17 · Integrated validation

Ten database variants, four historical schemas, WAL and the April simulation passed. The complete replay matrix remains open.

- [ ] Reuse the April 6, 8, 9 synthetic sessions and April 10 listing. Exercise pre-open, repeated and missed slots, outage/retry, holiday, confirmed closes, premature rejection, calendar expiry, ₹100 frozen band then ₹103 correction, ₹98 final price, NSE ₹120 and BSE ₹122. Expect NSE gain ₹22 or approximately 22.45%. Append a settlement correction, restart and verify immutable history. Run observation-only and stub variants.
- [ ] Replay shortened and extended schedules, identity transitions, opposite-direction CSV/JSON conflicts, unsupported contracts and historical views. Compare canonical IDs, active/superseded logical opportunities, frozen evidence, unresolved counts, coverage and outcomes under final-only, per-event, hourly, daily, restart, duplicate import, backup restore, failed-transaction retry and read-only replay. Ignore execution-specific metadata only.
- [ ] Use disposable fresh, Phase 1, Phase 2, original PR, first pass, stale projection, legacy incomplete, duplicate identity, immutable prediction, corrected outcome and conflicting confirmation fixtures. Prefer original SQL from Git. Record backup counts and hashes, initialize and reconcile twice, verify links, indexes, foreign keys, integrity and preserved payloads, restore independently and compare. For WAL fixtures compare logical snapshots as well as main-file bytes.
- [ ] Run focused and full checks from repository root with the shared Conda exports. Include all new test modules in the focused run. Test dry run, quality with date basis and historical cutoff, identity review, export and overwrite refusal against disposable populated databases. Log counts, skipped checks, failures and runtime.

```bash
python -m pytest -q tests/test_calendar.py tests/test_parsers.py tests/test_tracking.py tests/test_feature_availability.py tests/test_outcomes.py tests/test_observation_rehearsal.py --tb=short
python -m pytest -q --tb=short
git diff --check
git diff --check d9dece9..HEAD
git status --short --branch
git log -12 --oneline
```

## 3B.18 · Review handoff

Local documentation handoff is complete. Independent recommendation and owner decision are pending.

- [ ] Update the master order, continuity, both pass-2 documents, Phase 3 plan, source matrix, operating guide and root README. Document actual CLI contracts, migration and rollback, command examples, limitations and outstanding authorization. Keep historical evidence intact.
- [ ] Complete the implementation evidence in the review record. Leave independent recommendation and owner decision open. Stop before merge and 3C. Worker leases, production backoff and activation belong to 3C. Real lifecycle and production recovery belong to 3D. Hosting, website, research-only release and parked extensions retain their separate gates.

## Sol continuation prompt

> Start with the current [continuity record](03-continuity.md) and [review evidence](03B-review-2.md). Keep ML deferred and stop before Phase 3C.
