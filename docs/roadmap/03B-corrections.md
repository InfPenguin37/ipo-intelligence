# Phase 3B corrections · implementation checklist

**Historical record.** Follow the [active structural closure plan](03B-closure.md) for execution.

**Historical pass 1.** The 25 December review requested [corrective pass 2](03B-corrections-2.md). Follow the [active handoff](03-continuity.md) for implementation.

**Scope for the next coding session:** repair [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3) and stop for review. Implementation and validation are recorded in [continuity](03-continuity.md) and the [corrective review](03B-review.md). These are the original implementation criteria. Read the [roadmap](README.md), [continuity log](03-continuity.md), this checklist, the [original Phase 3 requirements](03-automation.md) and [operating guide](../FORECAST_HISTORY.md) in order. This checklist governs corrections. The roadmap governs authorization.

## Before editing

- Verify branch, upstream and PR status with `git status --short --branch`, `git branch -vv`, `git log -5 --oneline` and a read-only PR check. At review, local `review/phase-2-handoff` tracked `origin/phase-3a-3b-observations`, head `6d2f6cd`, base `4bf30b2`. Continue the existing open PR branch. Reconcile intervening work. If already merged, reassess the remaining fixes against main before creating a new branch. Preserve unrelated edits.
- Run the [shared checks](README.md#working-agreement) in the existing Conda environment. Baseline was 87 passing tests. Use its separate temporary home for CLI experiments, deterministic clocks, in-memory or temporary SQLite and synthetic responses. Never run store initialization, migrations, training or collection against user data during development.
- Keep ₹0 recurring cost. No dependencies, paid infrastructure, unattended activation, model changes, external publication, push or merge without separate authorization. Follow the [ML pause](02-ml-deferred.md). Exercise existing synthetic test models only in isolated tests.
- For each section reproduce the defect first, add a failing regression where applicable, implement the smallest coherent change, run focused tests, update continuity and commit separately. Record each commit in the following update. If interrupted, leave exact failing commands, modified files and first unfinished assertion. Never mark a skipped check passed.

## 3B.1 · Freeze complete decisions

Start in `collection_evidence.py`, `tracking.py` and `feature_availability.py`. The existing writer freezes a schedule while later forecasts resolve live features again.

- [ ] Retain uniqueness by canonical issue and checkpoint. Store a versioned decision containing stable ID, issue, checkpoint, original UTC cutoff, selected schedule, full selected features and deterministic SHA-256 digest. Hash canonical sorted UTF-8 JSON with compact separators, finite values only, excluding the digest itself. Preserve value, basis, source, revision, publication, observation and ingestion for every selected input, plus subscription checkpoint and session close. Retain issue size and independently published upper band as mandatory terms. Require at least one applicable confirmed category after close.
- [ ] Share a frozen lookup, readiness resolver and atomic freeze-or-load operation across observation and scheduled prediction writers. Validate current eligibility before acting. Return pending reasons without freezing incomplete inputs. Insert the first ready decision even with no model. Read back the stored winner on duplicate insert. Keep network work outside transactions. Never change frozen inputs when a correction arrives.
- [ ] New predictions must reference the decision ID and digest, use its exact features, retain actual generation time and pass current lifecycle, session, compatibility and model availability checks. If availability at the original cutoff cannot be demonstrated, skip with a reason. No forecasts after expiry, settlement or invalidating session amendments. Preserve old payloads and uniqueness per issue, checkpoint and artifact. Use a stub with known availability to test this path.
- [ ] Export the same frozen selection. Validate its digest, feature evidence, schedule and cutoff before admitting a research row. Keep later revisions reviewable. Reconstruct legacy schedule-only records at the original cutoff only when evidence is unique and sufficient. Mark reconstructed or unresolved explicitly, preserve original payloads and exclude unresolved records from verified candidates.
- [ ] Test ₹100 followed by ₹103, equal provenance across paths, no model, late model, pending terms, expired window, repeated observations and predictions, competing inserts, transaction rollback, digest mismatch and incomplete legacy rows.

## 3B.2 · Enforce point-in-time availability

- [ ] Centralize checks in the shared checkpoint utilities. Require nonempty source and revision, offset-aware times and `published_at <= observed_at <= ingested_at <= cutoff_at` for both schedules and observations. Use actual ingestion time for new imports. Reject future, invalid and reversed times. Compare parsed instants, preserve microseconds for new records and handle existing second-resolution data. Keep IST business dates and UTC storage.
- [ ] Apply to schedule selection, CSV and JSON input, live eligibility, decision freezing, legacy reconstruction and research validation. Select latest available publication. Resolve equal, equivalent revisions deterministically and flag conflicting schedules or values for review. Never silently fall back to a superseded schedule on conflict.
- [ ] Retain v1 reviewed bundle input. Validate explicit ingestion when supplied to research. Isolate legacy research rows without ingestion as unverified with reasons. Never invent previous ingestion. Write v2 operational exports with complete frozen decisions, ingestion and referenced observations. Update producer and reader together. Reject unsupported versions clearly. Preserve all original evidence.
- [ ] Validate confirmed subscription basis, checkpoint, matching documented session close and publication at or after close before operational use. Distinguish missing from zero. Reject negative or non-finite values. Quarantine unmatched evidence with a reason. Confirm CSV and JSON paths agree.
- [ ] Test late schedule and late feature ingestion independently, exact cutoff, same-second later correction, IST/UTC equivalence, naive and reversed timestamps, schedule conflicts, later amendments, premature confirmations, valid zero, v1 limitations, v2 round-trip and unsupported versions.

## 3B.3 · Separate visibility from tracking

- [ ] Keep `active` and existing visible list semantics for the dashboard. Introduce separate lookup by stored ID, tracked issue enumeration and pending outcome enumeration. Use these for confirmation, planning, decisions, scheduled writers, coverage and settlement. Remove active-only filters throughout the call chain, including detail retrieval for eligible tracked issues.
- [ ] A validated complete empty calendar clears visibility. A partial or failed refresh preserves the last complete data and true freshness. Keep raw revisions. Missing from feed alone never means cancelled. For missing issues continue collection only with independent valid evidence. Preserve final confirmations before listing and outstanding settlement after expiry.
- [ ] Upcoming permits only pre-open decisions. During bidding use documented windows. After bidding stop routine polling. Pause postponed or suspended issues pending valid updates. Stop withdrawn issues and retain history. Listed but unverified issues await verification only. Latest verified settlement overrides stale calendars. Corrections append revisions.
- [ ] Prefer provider IDs and validated canonical detail URLs. Keep existing fallback IDs. For ambiguous mappings retain source records and queue reviewed aliases without rewriting historic IDs. Never merge by name alone or count unresolved duplicates as two official opportunities. Keep dates and names revision-aware. Flag invalidated frozen checkpoints for review rather than automatically replacing them.
- [ ] Test complete empty, partial, outage, timely inactive confirmation, pending and corrected settlement, suspended, withdrawn, postponed and resumed states, stale reopening, stable rename/date changes, ambiguous fallback IDs and exchange eligibility.

## 3B.4 · Calculate applicable collection windows

- [ ] Replace elapsed-time overdue logic in `observation_jobs.py` with job-specific windows shared with manual CLI refreshes and actual execution. Preserve existing fields and expose window start/end, last attempt/success, missed count, next due time, issue, job, state and reason. Recheck eligibility immediately before retrieval.
- [ ] Current success means done even with historical gaps. A fresh required window is due. Overdue requires a previous missed applicable window and current work still due. Keep skipped cooldown, pending evidence, disabled and review-required states distinct. A failed attempt is not a successful observation.
- [ ] Daily calendar windows start at 07:00 IST. Before then use the preceding day. Keep five-minute retry cooldown. A partial response remains retryable after cooldown even when a prior full response exists. Complete empty succeeds. Preserve last complete timestamp on partial and failure.
- [ ] Align raw subscription observations to half-hour IST slots intersecting actual sessions and monitoring hours. Count each eligible slot once, excluding overnight, holidays, pre-discovery and unobservable gaps. Do not start a new raw slot at session close. Never backfill using later values. Explicit weekend sessions override weekday defaults.
- [ ] Support optional ordered `session_opens` aligned with `session_closes`, first open matching `bid_open`. Validate each pair on the same IST date with open before close. Keep old schedules readable. With only later close dates use configured monitoring hours for raw polling on those dates, label openings inferred and exclude uncertain windows from verified misses. Undocumented weekday fallback remains raw only. Clock time cannot confirm a close.
- [ ] Financials run on discovery, then once daily if incomplete, once per material revision or controlled pre-listing manual refresh. Retry failed requests after cooldown. Treat latest annual income, annual PAT and net worth as minimum core evidence. Accept negative PAT and zero. Track optional unsupported fields separately. Use material source changes, excluding retrieval timestamps. No automatic post-listing retrieval. Reuse issuer responses within one cycle where permitted. Keep parsing independent and source controls intact.
- [ ] Test 11:30 success then 11:45 done, 12:00 and 12:15 due, 12:30 one missed and 13:00 two missed if no intervening success. Include exact boundaries, holiday, overnight, weekend, year change, partial retry, cooldown, complete versus incomplete financials, material revision, listing stop, disabled network and duplicate request counts.

## 3B.5 · Preserve coverage independently of forecasts

- [ ] Keep artifact-specific forecast opportunities. Add separate additive observation expectations with canonical issue, job, deterministic window key, nullable checkpoint, window bounds, schedule revision, first known time, creation time and eligibility basis. Uniqueness includes issue, job, window and revision. Record supersession and outcome events separately. Count each applicable opportunity once.
- [ ] Generate expectations on discovery, schedule import and amendment. Reconcile on restart from the historical evidence available at each instant, including entire days when the runner never started. Do not retroactively presume earlier discovery. Report unresolved histories separately. Never synthesize readings, decisions or predictions.
- [ ] Add read-only `ipo observation-quality [--start YYYY-MM-DD] [--end YYYY-MM-DD]` with inclusive IST dates, deterministic JSON and daily summary in observation output. Reject reversed ranges. Keep existing evaluation fields and distinguish legacy artifact coverage. No writes on report or dry run, including old databases.
- [ ] Report counts and denominators separately for discovery against an independently known universe, received versus expected subscription windows, supported checkpoint opportunities, timely complete inputs, scheduled forecasts per eligible opportunity, verified outcomes per due issue and settled forecasts per forecast. Group like checkpoints and avoid double-counting artifacts. Use null for unknown or empty denominators and unavailable accuracy. Zero successes from ten known opportunities is 0/10.
- [ ] Record reasons including missing or ambiguous schedule, terms or confirmation, unavailable or withheld model, outside window, failed source, disabled collection, missed window, unresolved identity, suspension, withdrawal and pending outcome. Keep opportunity records when a model is missing.
- [ ] Test 6/10 received, 0/10 forecasts, missing day after restart, successful retry preserving gaps, schedule replacement, late discovery, inactive issue, unknown schedule, IST filters, empty denominators, repeated reconciliation and unchanged database checksum.

## 3B.6 · Report source quality and anomalies

- [ ] Create `docs/SOURCE_COVERAGE.md` during implementation. Inventory each provider and validated URL pattern, fields, units, retrieval method, publication lag, observation time, cadence, fallback, access restrictions, redistribution status, dated sample and failure modes. Distinguish fixture, live parsing and verified settlement. Keep unverified fallbacks off.
- [ ] Group reports by IST day, provider, issue and field. Include expected, received, missing and stale values, partial responses, last attempt and success, failed attempts, rejected identities, schedule conflicts, anomalies and pending outcomes. Provide aggregate counts and detailed records without sensitive request information.
- [ ] Compare adjacent applicable readings across days. Flag decreases and disappearing categories separately. Preserve raw corrections, unchanged readings and genuine zero. Reject invalid negatives. Do not infer confirmation. Retain conflicting confirmed revisions for review without modifying the original. Repeated reports must not duplicate events.
- [ ] Treat HTML challenges, changed schemas and malformed responses as failures. Keep prior values and timestamps. Continue independent issues safely. Keep exchange settlement operator-assisted and market jobs skipped until approved evidence exists.
- [ ] Use official NSE opening for NSE and dual listings, BSE only for confirmed BSE-only listings. Missing NSE or unknown venue stays pending. Gain per share equals open minus final issue price. Divide gain by final issue price and multiply by 100 for percentage. Never substitute close, adjusted price or band.
- [ ] Test 5.2× to 4.9×, 5.2× to missing, missing to zero, zero to missing, unchanged, negative, cross-day decrease, conflicting finals, challenge responses, isolated outages, prior freshness, aggregate reconciliation and exchange rules.

## 3B.7 · Integrated rehearsal

- [ ] Use a fictional ₹400 crore dual-listed issue. Import terms and sessions for April 6, 8 and 9, 2026, each 10:00–17:00 IST. April 7 is a documented holiday. Listing is April 10. Through the operational writer and research reader verify April 6 at 08:30 allows pre-open, 10:30 rejects day-one close, April 8 at 17:30 accepts timely confirmed day two and April 9 at 11:30 rejects final.
- [ ] Exercise repeated and missed slots, outage and retry, confirmed day one, holiday gap, confirmed day two and timely final. Remove from calendar and test a separate run with removal before final confirmation. Freeze ₹100, append ₹103 and confirm original export parity. Settle final price ₹98, NSE ₹120, BSE ₹122. Expect ₹22 or approximately 22.45%. Append a reviewed correction. Verify earlier revisions remain, recompute coverage, restart and check duplicates. Run without a model and separately with deterministic stub inference.
- [ ] Rehearse upgrades on synthetic Phase 1, Phase 2, current PR, fresh, incomplete legacy decision and immutable prediction/corrected outcome databases. Save backups, row counts and payload hashes. Open twice. Check additive schema and indexes, identity links, unchanged originals, SQLite foreign key and integrity checks, restore to a fresh directory and compare. Never rehearse on the operational database.
- [ ] Run focused tests below plus all new modules, then full suite and CLI checks under the shared isolation instructions. Use temporary fixture paths for import/export, verify refusal to overwrite, read-only checksums and consistent evidence round-trip. Preserve Streamlit, offline/seed/manual analysis, scoring, existing CLI, ledger, historical import and read-only audit behaviour.

```bash
python -m pytest -q tests/test_calendar.py tests/test_parsers.py tests/test_tracking.py tests/test_feature_availability.py tests/test_outcomes.py --tb=short
python -m pytest -q --tb=short
git diff --check
git status --short --branch
```

In the separate temporary home after implementing the new command, run `python -m ipo_intel.cli` with each of `observe --dry-run`, `observation-quality` and `evaluate-predictions`. Record actual results and skipped checks.

## 3B.8 · Stop for independent review

- [ ] Synchronize original checklist, operating guide, CLI examples, troubleshooting, source matrix, continuity and [corrective review](03B-review.md). Record tested revisions, separate logical commits, test counts, migrations, limitations and next action. Keep original review history.
- [ ] Require all above offline checks, unchanged user data, ML deferral and independent review before recommending merge. Leave the real lifecycle for 3D. Explicitly track unresolved permissions, automatic exchange evidence, market feeds, historical verification, ML and hosting. Do not check off pending work.
- [ ] Stop. Do not merge, push, activate jobs or start 3C without the corresponding authorization.

## Next agent prompt

> This handoff is historical. Use the [structural closure plan](03B-closure.md) and [continuity](03-continuity.md).
