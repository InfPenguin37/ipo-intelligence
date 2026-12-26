# Phase 3C · Reliability closure

Astra independently reviewed `fc8b8e7` (code and tests `d14f415`) and ran 449 passing tests in 38.90 seconds. Four probes still failed. Joy authorized Sol to complete F0–F7 on `phase-3c-reliability`.

Read the [master roadmap](README.md), [owner decisions](03B-owner-decisions.md), [ML deferral](02-ml-deferred.md), [specification](03C-reliability.md), [first corrections](03C-corrections.md), [S0–S11](03C-final-corrections.md), [register](03C-acceptance.md), [continuity](03C-continuity.md) and [runbook](03C-operations.md). Preserve owner decisions, history, field provenance, financial period compatibility, existing collection cadence and NSE opening benchmark with the BSE-only exception. Keep forecasts withheld, operating costs at ₹0 and automation inactive. Use disposable stores, fake HTTP and the existing Conda environment. Keep commits local. Exclude installations, live providers, runtime data changes, PRs, push, merge, deployment and 3D.

| Probe | Failure | Owning criteria |
|---|---|---|
| P16 | Unsupported encoding aborts the batch and leaves an active claim | R14, R19, R20 |
| P17 | An earlier clock can replace a live owner | R05, R06 |
| P18 | Failed HTML fallback changes a terminal calendar failure into a retry | R14, R19, R20 |
| P19 | Historical quality includes later carried fields | R17, R21 |

## F0 · Plan and reproduce

Verify ancestry `203afe6`, `b623bb7`, `eb8f7e2`, `fc8b8e7`. Preserve earlier evidence, reopen the seven rows, update the roadmap and continuity, and commit planning separately. Establish the 449-test Conda baseline and the strict 3B guard. Add four initially failing probes to `tests/test_3c_reliability_closure.py`. Use temporary SQLite files with WAL for concurrency, controlled UTC/IST and elapsed clocks, counting HTTP mocks and bounded synchronization. Record exact failures before editing production code.

## F1 · Managed decoding

At the shared managed HTTP boundary, strictly decode supported text codecs. Respect a recognized Unicode BOM with missing encoding and otherwise default to UTF-8. Translate invalid metadata, unknown or non-text codec and undecodable bytes to terminal `invalid_response_encoding`. Preserve malformed JSON and transient network distinctions. Sanitize diagnostics. Contain provider errors within a job, finish its claim, preserve old data and continue other offers. Run tests for robots, calendar, financial, linked and inline subscription, BOM/default and valid alternate encoding, invalid bytes, unknown metadata and non-text codecs, stream errors, prior success, recovery, synthetic secret markers and real CLI mixed/all-failed JSON outcomes. Storage and programming errors retain fatal semantics.

## F2 · Exclusive ownership

Explicitly distinguish historical inspection, current planning and live acquisition. Keep alias and canonical checks, context and applicable restrictions inside the existing short write transaction. Any unexpired equivalent owner blocks acquisition even with an earlier clock, force, route amendment or different slot. Guard the database upsert itself and check affected rows. Preserve genuine takeover, late-token fencing, overlapping completion and deliberate later refresh. Retain the 90-second monotonic budget and 120-second lease. Prefer the existing persisted shape. Exercise separate connections and processes, all job types, earlier clock offsets from microseconds through 30 seconds, same time, near/on/after expiry, aliases, amendments, force and both CLI/Streamlit winning orders. Assert zero loser requests and unchanged winner state. Repeat concurrency three times.

## F3 · Calendar classification

Classify each known provider or structural parsing failure explicitly. Preserve terminal primary failure through fallback and record safe components on total failure. Genuine transient primary failures may retry within budget despite a permanent failure of optional HTML. Skip a known terminal optional fallback on subsequent automatic attempts in the same scope/window. Forbid bypass after access denial, challenge, undecodable content, active host restriction, disable or budget exhaustion. Unreadable JSON or schema may use the existing authorized HTML discovery fallback. A valid partial result preserves unseen membership and old full-completion time. Valid complete empty can clear visibility. Verify primary/fallback classification pairs, primary and downstream denial, January/December scopes, restart, next window and manual recovery. Check planner, claim state, request counts, diagnostics and CLI agree.

## F4 · Historical quality

Keep inclusive IST activity dates and bound report visibility by the earlier of as-of and exclusive following midnight when an end date is provided. Apply the cutoff to receipt, ingestion and identity evidence. Carried values must have existed by the successful receipt being described. Apply stable capture order to equal-time receipts, preserving manual CSV/JSON grouping. Show last successful receipt separately from last failed attempt. Where a live value was overwritten or sequence or provenance is missing, omit the unprovable value. Store no new intraday values. Exercise earlier legitimate carry, later same-day and next-day values, delayed ingestion, overwritten values, equal-time captures, source aliases, financial dates and compatibility, offsets, IST midnight ±1 microsecond, as-of, absent or reversed date ranges, reopen and read-only CLI/report parity. Preserve forecast evaluation semantics.

## F5 · Combined invariants

During an earlier-clock contention, fail the original worker's decoding and verify independent work and same-window terminal status. Verify partial calendar plus permanent failure and restart, historical quality after failure and later receipt, clock skew during source amendment, and crash followed by historical inspection and current-only recovery. Test ownership, time, retry, isolation, persistence and read-only invariants. Preserve P1–P15.

## F6 · Verification

Run the closure, prior correction, collection reliability, bidding-day, calendar, parser, owner collection, tracking, CLI/AppTest, outcomes and migration suites. Repeat concurrency with deterministic order. Rerun ordinary and year-boundary integrated rehearsals and the combined failure variant with an expected timeline. Record requests, outcomes, elapsed and simulated time, recovery, page count and main/WAL usage. Reference 115 completed invocations and 53 requests for the prior ordinary day, with five-minute recovery and pages 93 → 99. Audit all 36 criteria and retest the seven reopened ones with exact nodes. Run full Conda pytest, strict 3B checker and working, staged and committed diff checks against the four baselines. Keep all six legacy schema and restore checks. If metadata is added, exercise additive initialization, interruption and WAL restoration on copies.

## F7 · Handoff

Sync the roadmap, acceptance register, continuity and operating guide. Create `03C-reliability-closure-review.md` with reproduction and fix SHAs, commands, actual test and rehearsal results, storage and remaining limits. Preserve earlier evidence and separate commits. Stop for Astra review and Joy's decision after accurate local evidence for all criteria, or document a specific genuine blocker after completing independent work.

After every section record exact tests, expected and observed results, affected IDs, tested SHA, remaining work and next command in continuity and the register. Record interrupted edits and known failures before pausing. Passing counts alone do not close a row.
