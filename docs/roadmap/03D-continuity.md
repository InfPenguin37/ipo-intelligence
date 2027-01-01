# Phase 3D · Continuity and Sol handoff

## Current checkpoint

**1 January 2027.** Joy accepted the offline rehearsal, merged through PR #5 at `98d5675`. Phase 5 is also accepted. The next real lifecycle belongs to [L](03D-live.md) under [the active order](06-continuity.md). No live authorization yet.

## Historical offline checkpoint

Astra reviewed ce95ca2 and requested corrections. Joy authorized Astra to fix, review, open a PR and merge. P24–P28 and the D24/D32 evidence revisions are complete at 8244dc8. The full Conda suite passed 612 tests. See the [recheck](03D-review.md#review-corrections-at-8244dc8). No next phase is authorized. Earlier implementation instructions below are historical. The [review packet](03D-review.md) and [register](03D-acceptance.md) record the implemented behavior and remaining limitations. Original planning decisions follow. Joy chose an offline implementation, local single-issue CLI report, deterministic tests, tested guide and review document. Keep the current UI. Offline acceptance can unlock separately approved local 4 and 5 in their existing order. [Live validation](03D-live.md) remains pending and blocks public launch.

[PR #4](https://github.com/InfPenguin37/ipo-intelligence/pull/4) merged at `db5b5ca`. Its tree matches `0595d19`. Last tested code `e600241` had 568 passing tests. The implementing agent reviewed those last fixes. Preserve [the record](03C-acceptance.md#review-corrections-p20p23). The number 568 is historical, not a result from the new milestone.

At planning time the checkout was still on `phase-3c-reliability`, working tree identical to `origin/main` before documentation edits. Local `main` was 133 commits behind. Branch from the verified merge, never from stale local main. Preserve planning changes during the switch. No implementation commits or 3D tests exist yet.

## Historical prompt for 3D.1

> Sol, implement **Phase 3D.1 only**, D0–D8, in this local IPO Intelligence workspace. Read docs/roadmap/README.md, 03B-owner-decisions.md, 02-ml-deferred.md, 03D-continuity.md, 03D-offline.md and 03D-acceptance.md end to end. Read 03D-live.md for future evidence needs only. Follow the offline plan and its exact acceptance scenarios. I authorize local implementation and separate logical commits for this assignment. Preserve unrelated edits. Start from the PR #4 merge, preserve and commit the planning documents separately if still uncommitted, then establish the Conda baseline. Never reset, clean or overwrite user work.
>
> Reproduce the review findings before changing production code. Fix the common readers and writers, then implement the single-IPO read-only CLI. Run deterministic offline lifecycle and failure rehearsals with real SQLite, entry points, independent processes and mocked transport. Test the operator instructions. Keep 3B/3C regression coverage. Preserve historical evidence, owner decisions, listing-opening benchmark and ₹0 operation. Do not change Streamlit, train, run inference, publish forecasts, install packages, contact providers, touch user data, activate a scheduler, push, open a PR, merge, deploy or proceed to live validation or Phase 4.
>
> After each step update continuity and acceptance evidence. Work through D8 without stopping for routine decisions. Fix reproducible failures within scope and rerun the affected matrices. If interrupted, leave the exact state, failing command and next action. If truly blocked, finish independent work and identify the specific blocker. Produce docs/roadmap/03D-review.md with test counts, exact tested SHA, before/after evidence, limitations and a reviewer replay guide. Stop for independent review. Do not mark Joy’s acceptance, reviewer approval or live validation complete.

## Resume protocol

Run these inspection commands first. Do not switch away from an in-progress D branch.

```sh
git status --short --branch
git log -1 --oneline --decorate
git branch -vv
git log -1 --oneline origin/main
git diff --stat
git diff --cached --stat
```

Next action is independent review at the tested revision named in [the review packet](03D-review.md). Check off work in [the register](03D-acceptance.md). Keep the plan as the specification. Use this file for dated progress, including unexpected findings and explicit scope decisions.

| Step | Required outcome | State |
|---|---|---|
| D0 | Branch, planning commit, baseline and isolation | Evidence recorded |
| D1 | Independently specified failing examples and control cases | Evidence recorded |
| D2 | Settlement state and corrected outcomes agree across readers | Evidence recorded |
| D3 | Activity and receipt chronology agree at historical cutoffs | Evidence recorded |
| D4 | Read-only single-issue command and contract tests | Evidence recorded |
| D5 | Multi-day simulated lifecycle through real entry points | Evidence recorded |
| D6 | Combined failure, restart, restore and resource evidence | Evidence recorded |
| D7 | Tested operator instructions and future live handoff | Evidence recorded |
| D8 | Full verification, review packet and stop | Evidence recorded |

### Progress entry template

- Date, branch, step, acceptance IDs, status and tested commit.
- Expected behavior and actual evidence, including initial failures, exact commands, counts and elapsed time.
- New decisions, observed limits or defects. Note whether a database upgrade was needed.
- Uncommitted paths, remaining work, next exact command and expected result.
- Record a commit SHA in the following checkpoint or final evidence commit. Never amend history simply to put a commit’s own SHA inside itself.

### Required decisions after the handoff

- Independent reviewer finding and tested revision — pending.
- Joy’s 3D.1 decision, date and evidence — pending.
- Live source authorization and any unattended activation — pending separately.
- Phase 4 local implementation approval — pending separately. Do not infer any of these from a green test suite.

## D0 and D1 execution

Branch phase-3d-offline from db5b5ca. Planning commit ca46e84. The five D1 cases failed against untouched production code as expected. S1/S2 retained the old settlement, S3 accepted an early opening, and T1/T2 each exposed one future-ingested activity. Reproduce with `python -m pytest -q --tb=short tests/test_3d_settlement.py tests/test_3d_activity.py`. Next resolve settlement in D2.
D0 baseline at ca46e84 passed 568 tests in 44.57s and the strict 3B guard, using a temporary IPO_HOME and copied tracked seed. D2 focused command `python -m pytest -q --tb=short tests/test_3d_settlement.py tests/test_tracking.py tests/test_owner_collection.py` passed 212 tests. S1 and S2 return pending across settlement, coverage and planning and recover when the missing benchmark arrives. S3 preserves the issue price and withholds a premature opening. Expanded cross-cutoff and rollback evidence is tracked separately. Next D3.
D3 `python -m pytest -q --tb=short tests/test_3d_activity.py tests/test_tracking.py tests/test_3c_reliability_closure.py` passed 313 tests. Both receipt kinds appear once at ingestion and are absent one microsecond earlier. Activity and quality use the same IST end-date cutoff. D4 adds the read-only CLI.
D4 `python -m pytest -q --tb=short tests/test_3d_report.py` passed seven cases. A real child matched the in-process JSON and left the source DB checksum and file list intact. Controlled errors cover missing, empty, malformed and unavailable stores, blank ID and naive time. D5 will exercise the report through a populated lifecycle.
D5 core multi-day CLI rehearsal passed in 1.86s for `tests/test_3d_lifecycle.py`. It produced four immutable decisions, zero predictions, two completed outcome revisions and ₹22 then ₹23, with ₹25 on the restore only. It exercised holiday, opening vs pre-open, sparse zero and negative captures and CSV/JSON duplicate confirmation. D6 covers failure interactions and additional measured runs. Shorter schedule and amendment variants still need evidence.
D6 combined partial calendar and malformed detail, unchanged historic cutoffs, one/two/four sessions, WAL correction during a read, turnout rollback and return to a prior listing date have permanent cases. The measured rehearsal command passed eight cases, with 115/53 ordinary runs/requests, 10/17 year boundary and 3+1/12 combined. The contention selection passed 67 three times in 11.00s, 10.95s and 12.00s. Combined 3C timelines were reused as named controls. Remaining specific cross-surface variants are recorded in the review.
D7 operator guide examples are executable through `test_operator_guide_examples_match_cli`. A first full-suite run exposed an older history fixture with an undated issuer and a validated legacy outcome. The shared resolver now preserves its previously supported venue when dated evidence supplies none. `python -m pytest -q --tb=short tests/test_history_audit.py tests/test_3d_lifecycle.py` passed ten cases. Next run the fresh-shell quick start and D8 verification.
Additional D6 proof uses a real outcome writer subprocess exiting immediately before or after transaction commit and checks read-only state plus replay. The year-boundary fixture now invokes the lifecycle CLI at two cutoffs without changing its network counts. D4 also covers old read-only files, dated aliases and hidden same-name issues. D7 fresh-shell quick start ran all documented read commands and verified ₹22. Final verification follows.
D5 variant verifies suspension, resumption, rename, delayed listing and withdrawal through actual CLI/managed HTTP. D6 now prints job counts, page size, main and WAL bytes, per-table deltas and restore duration for the multi-day case. The final settlement/lifecycle focus passed 15 tests. Full verification follows.
D8 additional adversarial checks verify split prices in both orders, equal-time capture order, equivalent-offset replay and a genuinely later same-value receipt. The ordinary-day and combined rehearsals now inspect the lifecycle CLI at historical boundaries and report backup, storage and logical job metrics alongside physical request counts. The child-only import issue from instrumentation was fixed and the ordinary run returned to 53 requests.

## D8 handoff

Submitted for independent review on `phase-3d-offline`. Code and tests at `7788735` passed 599 Conda tests in 47.19s, the strict 3B guard and committed diff checks. Measured integration passed 12 cases, and repeated contention passed 69 in each of three runs on `884acba`. The [review packet](03D-review.md) lists exact commands, measured results, earlier failures and reviewer probes. Check `git diff 7788735 HEAD -- src tests scripts` before reviewing. No work on 3D.2 or Phase 4 is authorized by this handoff.
