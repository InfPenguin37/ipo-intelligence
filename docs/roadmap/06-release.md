# Phase 6 · Release readiness and operations

**Research-only readiness while [ML is deferred](02-ml-deferred.md).** Require accepted 5B–5C and authorization for this review. Test withheld forecast and empty accuracy states. Mark model-only checks inapplicable with reasons, preserve historical evidence privately and record disabled jobs. Reopen model gates before any forecast release. Readiness does not authorize launch. Obtain explicit research-only release approval and launch authorization.

Read the [working agreement](README.md#working-agreement), the accepted Phase 4 cost and recovery decisions and approved 5B–5C preview report. Local readiness checks may proceed with approval. Public launch requires Joy’s acceptance of [3D.2 real lifecycle evidence](03D-live.md), verified target hosting and recovery, resolved publication permissions, a release decision and explicit launch authorization. No simulation or waiver of a forecast requirement closes the real lifecycle gate.

## 6A · Release checklist

- [ ] Identify the exact candidate commit, model hashes, schema and public snapshot revision. Record configuration names without values. Verify clean build and dependency reproducibility. Check a fresh checkout using documented setup. Keep synthetic fixtures isolated.
- [ ] Run Python regressions, source parser fixtures, frontend unit and browser tests, schema compatibility checks, scheduler rehearsal and migration/restore tests. Make CI deterministic with recorded fixtures. Keep live checks separate and rate limited. Capture skipped tests and reasons.
- [ ] Recompute sample displayed results from source evidence including dual-listed profit, BSE-only loss, flat, delayed and corrected results. Check the transition from verified to pending after a partial amendment. Show withheld forecast and empty accuracy states. Defer model manifest, frozen prediction and aggregated error checks to a separately authorized forecast release.
- [ ] Confirm anonymous access is read-only. Check public payload allowlists, log redaction, safe rendering of issuer names and external links, CSV handling, secret separation and privileged job permissions. Review dependency alerts and resource limits. Exercise authorization tests on controlled local fixtures only.
- [ ] Check mobile layout, keyboard journey, contrast, meaningful page titles, canonical links, metadata, error pages and search indexing rules. Keep staging private. Validate cache invalidation after a source correction and navigation across a deployment.
- [ ] Review current source permissions, attribution, data freshness, privacy policy and applicable Indian financial publication requirements with the owner and qualified reviewer as needed. Document permitted fields, audience, retention, corrections contact and approval. Treat unresolved rights or required approvals as blockers for the affected publication.
- [ ] Repeat Phase 4 cost projections using actual build and traffic measurements. Confirm spending controls, backup retention and read-only degradation work. Rehearse a rollback with the prior schema, model and public revision. Record the duration.

## 6B · Monitoring and response

Assign an owner, threshold and recovery check to every signal. The following are suggested starting triggers. Tune from actual cadence and record agreed thresholds before launch.

| Signal | Trigger | Immediate action and recovery check |
| --- | --- | --- |
| Calendar | Daily deadline plus agreed grace missed | Keep dated cache, investigate source, confirm next valid full refresh |
| Subscriptions | Latest successful observation is stale during an evidenced open session | Show its actual receipt time, check provider status and resume current work only. No missed-slot scoring |
| Outcome | Opening or final price unresolved by next trading session | Leave pending, review identifiers and evidence |
| Model | Artifact mismatch, feature shift or unexpected missing predictions | Withhold affected tier and checkpoint, validate approved rollback |
| Metrics | Counts or revision disagree with ledger | Hide affected aggregate, replay from immutable records |
| Storage and budget | Approaching agreed free limits | Pause optional work, switch to safe reads, verify forecast spend |
| Data exposure | Unexpected private field in public response | Suspend affected route, restrict access, follow owner incident procedure |

- [ ] Include last success, last attempt, failure cause and next retry for each job. Verify synthetic failures reach the chosen no-cost monitoring surface. Obtain approval before sending external alerts. Keep private details out of public error messages.
- [ ] Define a daily check for failed jobs, a weekly source and backup review, and a monthly cost and accuracy review. Require adequate new verified outcomes before drawing conclusions. Track bias, absolute error, coverage, input missingness and prediction availability per model and horizon.

## Acceptance record

Run `python -m pytest -q --tb=short` and repeat the approved Phase 4 recovery and Phase 5 build, browser and accessibility commands against the candidate. Record each result with date, revision, owner, evidence link and open defects. Mark each gate pass, fail, pending or inapplicable with a reason.

| Gate | Required evidence for release |
| --- | --- |
| Data and model | All sampled financial calculations reconcile. Public outputs have explicit 2E approval for the displayed tier and checkpoint. |
| Research-only release | If forecasts are unavailable, obtain explicit owner approval for a research-only release. Hide unapproved estimates and show availability clearly. |
| Reliability | Accepted real 3D.2 lifecycle evidence, exercised alert and retry paths, and documented operator-assisted steps |
| Privacy and permissions | Zero private fields in public responses, denied anonymous writes, resolved rights and required publication approvals |
| Cost and recovery | ₹0 normal and peak estimates, tested 70% warning and 85% degradation, hard spending stop and successful restore and rollback |
| Website | Passing critical journeys, WCAG 2.2 AA review and documented Phase 5 performance measurements. Track unavailable field data after launch. |

Hold launch on any failed or pending required gate. A justified inapplicable gate requires an owner record. Prelaunch field data may remain pending with a monitoring owner and review date. Identify the candidate ID and obtain a separate launch instruction after readiness review.

## 6C · Release and rollback

1. Present a release record listing pass/fail/untested per check, blocking issues, owners, cost forecast, data age, restore evidence and candidate ID. Block on unverifiable financial outputs, inaccessible backups, unauthorized writes, unresolved publication rights or possible unbounded charges.
2. After explicit approval, snapshot current state, stage the compatible data revision, publish the candidate, run public read-only checks and verify the next scheduled cycle. If launch authorization is pending, finish the review packet and stop at this step.
3. On a critical regression suspend affected publishing, restore the previous reader and snapshot, reconcile any new writes, and verify the public result. Never erase live predictions to roll back an interface.
4. At first daily refresh and first applicable listing, record observed results separately from rehearsal evidence. Schedule follow-up with owner approval. Report the launch state accurately if a real listing is still pending.

Deliver a versioned runbook with commands for diagnosis, pausing jobs, restoring data, rolling back a build and verifying recovery. Include known limitations and a decision for each unresolved item.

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

> Resume Phase 6 only within the milestone authorized in the [roadmap](README.md#schedule-and-review-points). Verify the previous decision and checkout, then continue from the recorded next task. Prepare the readiness decision. Verify separate authorization before launch and record recovery evidence. Update the checklist, record evidence and commit IDs, and stop at the next owner review.
