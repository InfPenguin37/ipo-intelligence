# Phase 7 · Optional extensions

**Parked.** No extensions, including long-term holdings, are in the observation roadmap. Require a separate named request after Phase 6. The [ML pause](02-ml-deferred.md) still applies.

**Parked.** Read the [working agreement](README.md#working-agreement) and Phase 6 review. This file is a menu. Obtain the owner's choice of one experiment before implementing anything. Long-term holding analysis remains explicitly deferred. The default is to keep operating the mainboard listing-gain product.

## 7A · Select a small, measurable experiment

- [ ] Collect the user problem, current workaround, intended audience, usage evidence and measurable benefit. Define a success threshold and observation period before building.
- [ ] Estimate data requirements, rights, engineering effort, sponsor, maintenance burden, privacy and peak free-tier capacity. Reject unbounded operating cost. Identify the smallest reversible test, an off switch and what data must survive disabling it.
- [ ] Record a decision for each candidate as selected, deferred or rejected with a reason. Validate interest with a private prototype before a public release.

- [ ] Create a dated entry for the selected feature. Record owner approval, feasibility and cost estimate, success metric, test audience, data rights, migration and rollback procedure. Turn the selected brief into a numbered implementation checklist with a test and acceptance criterion for each step. Leave all other briefs parked.

## 7B · Candidate implementation briefs

### Watchlists

1. Start with local-device storage of canonical issue IDs and a schema version. Explain device scope and provide explicit remove and clear actions.
2. Resolve saved IDs against the published calendar. Preserve renamed, postponed and listed entries. Handle expired IDs and unavailable browser storage.
3. Test refresh, duplicate saves, multiple tabs, keyboard interaction and malformed storage. Measure successful return visits only with approved privacy controls. Require an account decision for sync.

### Subscription and listing alerts

1. Define one opted-in event and permitted channel. Start with an in-app event log. Model delivery state by issue, user, event and revision.
2. Require an observed threshold crossing, prevent repeated notices, honor preferences and quiet hours, and suppress stale inputs.
3. Test retry after partial delivery, corrections, cancellation, duplicate snapshots and unsubscribe. Use a fake transport until external delivery is authorized. Verify quotas and recipient privacy before any send.

### SME IPOs

1. Validate board identifiers, source terms, exchange rules, lot sizes, liquidity and applicable historical price constraints. Require separate eligibility, market calendar, labeling and coverage reports.
2. Implement read-only discovery behind a disabled-by-default setting. Separate board filters, IDs and metrics. Use Phase 2 evaluation for an independent model decision.
3. Test similar company names on different boards, classification changes, venue-specific outcomes and thin trading. Confirm the entire mainboard benchmark is unchanged.

### Advanced market analytics

1. Select a dated signal such as lagged market returns, recent IPO performance or sector breadth. Define a publication lag, historical availability, benchmark and missing-value rule.
2. Evaluate incremental value in development windows against the current approved model. Include stale or absent signal cases and marginal source cost.
3. Provide a descriptive chart first. Apply the Phase 2 promotion rules before using a signal in forecasts. Preserve an independent comparison cohort.

### Accounts and cross-device use

1. Document why local-only preferences are insufficient. Specify minimum personal data, authentication provider, account recovery, retention, export and deletion. Validate free limits and owner approval.
2. Separate private user records from public IPO data. Implement authorization at the server boundary, with synthetic users and least-privilege access.
3. Test account isolation, revoked sessions, failed recovery, deletion workflows and backup handling. Repeat Phase 6 privacy and release checks before enabling public signup.

### Portfolio tracking

1. Start with a private, manual, local-only allotment journal if requested. Define units, fees, partial allotments, multiple applications, corrections and data export.
2. Show individual outcomes separately from the public benchmark and model performance. Keep user holdings out of training and public analytics.
3. Test no allotment, partial fills, loss, flat price, fees, duplicate import and export round-trip. Broker connections require a separate decision.

### Long-term holding analysis

1. Obtain a new mandate specifying time horizon, target, investable entry price and comparison index. Keep the listing-open objective intact.
2. Plan independent datasets covering dividends, splits, delistings, survivorship, censored outcomes and point-in-time financial reports. Define pre-listing and post-listing information separately.
3. Repeat the Phase 2 experiment process for this objective. Verify historical adjustments and out-of-time performance. Keep results in a separate interface and review publication requirements before release.

## 7C · Decide whether to retain it

Run `python -m pytest -q tests/test_tracking.py tests/test_pipeline_cli_app.py` and document commands for the chosen feature. Run the shared suite, selected feature tests and a regression comparison on frozen mainboard data. Disable the experiment and demonstrate the previous experience still works. Compare measured benefit, support cost and privacy consequences against the predeclared criteria. Present retain, revise or retire options and document any data migration. Return to owner review before choosing another feature.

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

> Resume Phase 7 only within the milestone authorized in the [roadmap](README.md#schedule-and-review-points). Verify the previous decision and checkout, then continue from the recorded next task. Verify the named extension has approval. Evaluate only its checklist and report retain, revise or retire. Update the checklist, record evidence and commit IDs, and stop at the next owner review.
