# Phase 6 · Release readiness and operations

**R · Last stage only.** Start at [the active order](06-continuity.md#assignments-and-order). Phase 5 is accepted for the fictional build. The first real-data website is the shared one. Use only the verified results of the new collection. Keep [ML deferred](02-ml-deferred.md). R1 is a readiness review. R2 preparation and public cutover require Joy’s separate go decision.

**Entry.** Confirm the accepted [real cycle](03D-live.md), [permissions and cost review](06-02-qualification.md), [publication contract and implementation](06-03-shared-site.md), [target and recovery evidence](06-04-operations.md) and [the register](06-acceptance.md). Require current Q2/Q3 scope, accepted P and H, and authorization to review the named release. Map the [Phase 4 external decisions](04-acceptance.md#external-decisions) individually. In a supervised release X03 stays pending for unattended use. X07 is the go decision. There is no release authority implicit in a Git merge.

## R1 · Readiness checklist

Write `06-readiness-review.md` with one row per gate, exact candidate SHA and asset hashes, policy and source grant references, operator, target, evidence date, observed limitations, restore time and explicit recommendation. Use a restricted synthetic staging site. Keep the private trial evidence separate. Check real arithmetic privately where authorized. Do not put real data in a preview link to demonstrate readiness.

- [ ] Identify the exact candidate commit, schema, private policy revision, release mode and rehearsal snapshot digest. Record configuration names without values. Verify clean build and reproducibility. Account for each difference from the accepted P build. No model artifacts or legacy data in the release.
- [ ] Run [isolated checks](06-continuity.md#verification-for-coding-assignments), including parser fixtures, frontend, publication, migration and restore tests. Test the operating mode actually selected. Use the prior authorized trial record for live evidence. Report skipped checks and reasons. No CI or scheduler activation.
- [ ] Independently recompute all of the initial permitted results from actual final issue prices and venue-specific opening evidence. For unavailable real edge cases use clearly separated offline fixtures covering dual listings, BSE-only, loss, flat, zero denominator, postponed, missing and corrected data. Verify removal of numeric gains on an amendment that invalidates the benchmark. Confirm emptiness before the first eligible result. No forecasts, ratings or accuracy figures.
- [ ] Confirm anonymous access is read-only. Check public payload allowlists, log redaction, safe rendering of issuer names and external links, CSV handling, secret separation and privileged job permissions. Review dependency alerts and resource limits. Exercise authorization tests on controlled local fixtures only.
- [ ] Check mobile layout, search, Back, contrast, meaningful page titles, canonical links, metadata, error pages and search indexing rules. Keep staging private. Validate cache invalidation after a source correction and navigation across a deployment.
- [ ] Review current source permissions, attribution, data freshness, privacy policy and applicable Indian financial publication requirements with the owner and qualified reviewer as needed. Document permitted fields, audience, retention, corrections contact and approval. Treat unresolved rights or required approvals as blockers for the affected publication.
- [ ] Repeat cost projections using the actual build and changed file size. Recheck hard stops, backup retention, off-host recovery, read-only degradation and emergency withdrawal. Time the compatible asset-only rollback without reverting data or permissions.

### Operating checklist

Assign an owner, threshold and recovery check to every signal. The following are suggested starting triggers. Tune from actual cadence and record agreed thresholds before launch.

| Signal | Trigger | Immediate action and recovery check |
| --- | --- | --- |
| Calendar | Daily deadline plus agreed grace missed | Keep dated cache, investigate source, confirm next valid full refresh |
| Subscriptions | Latest successful observation is stale during an evidenced open session | Show its actual receipt time, check provider status and resume current work only. No missed-slot scoring |
| Outcome | Opening or final price unresolved by next trading session | Leave pending, review identifiers and evidence |
| Forecast or accuracy appears | Any numerical prediction, rating or accuracy statistic | Withdraw the affected view and investigate. Keep ML disabled |
| Results | Published counts differ from the eligible verified cohort | Withhold the summary, check cutoff and grants, rebuild from canonical receipts |
| Storage and budget | Approaching agreed free limits | Pause optional work, switch to safe reads, verify remaining free quota |
| Data exposure | Unexpected private field in public response | Suspend affected route, restrict access, follow owner incident procedure |

- [ ] Include last success, last attempt, failure cause and next retry for each job. Verify synthetic failures reach the chosen no-cost monitoring surface. Obtain approval before sending external alerts. Keep private details out of public error messages.
- [ ] In supervised mode name the operator, expected check windows and manual runbook. Review data age when operating, backup and source status weekly and budget monthly. A schedule requires its own authority. Allow explicit loss of off-hours readings.

## Acceptance record

Run `python -m pytest -q --tb=short` and repeat the approved Phase 4 recovery and Phase 5 build, browser and accessibility commands against the candidate. Record each result with date, revision, owner, evidence link and open defects. Mark each gate pass, fail, pending or inapplicable with a reason.

| Gate | Required evidence for release |
| --- | --- |
| Data and scope | Verified newly tracked openings only. Evidence, timestamps, source labels, rupee results, percentages and denominators reconcile. No public forecast functionality. Reopen 2E only for a separately approved forecast release |
| Observation-only release | Obtain explicit authorization for the stated website, scope and operator. Keep estimates and accuracy unavailable |
| Reliability | Accepted real 3D.2 lifecycle evidence, exercised alert and retry paths, and documented operator-assisted steps |
| Privacy and permissions | Zero private fields in public responses, denied anonymous writes, resolved rights and required publication approvals |
| Cost and recovery | ₹0 normal and peak estimates, tested 70% warning and 85% degradation, hard spending stop and successful restore and rollback |
| Website | Critical journeys and basic navigation, clarity, labels, contrast and measured performance reviewed. Record browser limits and optional checks honestly. No formal accessibility certification implied |

Hold launch on any failed or pending required gate. A justified inapplicable gate requires an owner record. Prelaunch field data may remain pending with a monitoring owner and review date. Identify the candidate ID and obtain a separate launch instruction after readiness review.

## R2 · Release and rollback

1. Present a release record listing pass/fail/untested per check, blocking issues, owners, cost forecast, data age, restore evidence and candidate ID. Block on unverifiable financial outputs, inaccessible backups, unauthorized writes, unresolved publication rights or possible unbounded charges.
2. **Stop at R1 until Joy gives an explicit launch instruction.** It must identify the named build, authorized host, public audience and fields, active policy epoch, release time window, manual or separately approved scheduled mode, operator and emergency withdrawal authority. Recheck rights, cost and target immediately before use. If anything material has changed, return to review.
3. Once authorized, verify an independent private backup and safe unavailable fallback. Generate the first real candidate from the approved store into restricted staging. Check the active cohort, newest evidence, allowed labels, all rendered figures and byte digest before exposure. Bind the approved UI and compatible document, switch atomically and inspect the anonymous shell, deep links, direct JSON, cache headers, timestamp, approved totals and withheld panels. Use only permitted read-only checks on the real site. No private probe payloads. Record the exact first public result, revision and cutover time privately.
4. On a wrong value, private disclosure or lost permission, suspend publication and withdraw compromised bytes, including caches and superseded URLs. On a shell defect, use a compatible previous reader against the latest authorized data. If none works, return unavailable. Do not revert permissions, the active database, decisions or unverified outcomes. Preserve the private incident record, confirm the actual public response and get clearance before resuming.
5. At the next supervised update and first applicable listing, record the actual service outcome separately from rehearsal evidence. Do not promise follow-up jobs, send messages or enable alerts without authorization. If no new listing has occurred, R05 remains pending.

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

> Sol, perform R1 only after Joy assigns readiness. Read the master, continuity, register, accepted L evidence and Q, P and H decisions. Deliver an evidence-linked go or hold recommendation and rollback plan for the named candidate. Stop before publishing real data. Execute R2 only with a separate bounded launch instruction and stop when that authority ends.
