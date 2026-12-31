# Phase 4 · P57 and P58 review handoff

**31 December 2026 · Local Phase 4 accepted.** See the [final disposition](#local-acceptance) for the retest and owner decision. The original H44 handoff follows. The tested implementation is `1d1b9c9dc534dba887c981d7c3eb96f9bea63aba`. Compare with `7d90602` for this pass and `1cf5f2a` for all post-merge work. [H39 evidence](04-postmerge-review.md) and its 824 passes are historical.

## Changes and evidence

- **H40–H41** · cf33e75 recorded the [assignment](04-postmerge.md#follow-up-after-review-of-7d90602). All seven initial [regression cases](../../tests/test_4_followup.py) failed on unchanged production code in 1.80 s, committed as c986935.
- **H42 · 7f8ef8f · D03, D10** · [Comparison restore](../../src/ipo_intel/hosting_recovery.py) previously failed with missing_store for absent original and promoted databases and unverified_store_identity for an unbound one. The comparison path now checks the sealed archive and protected destinations without requiring a healthy writer. It leaves the active database, writer control and publication alone. One installation routine verifies staging and reopens the copy for both comparison and transfer. Only explicit transfer modes can change authority. All 55 focused recovery checks passed, including interrupted handoff, replay, corrupt inputs and v1 restrictions.
- **H43 · 1d1b9c9 · C02, C09, C10** · [Reader validation](../../src/ipo_intel/publication.py) now requires a confirmed NSE benchmark for both contracts. Four missing-benchmark cases with recomputed revisions previously returned 200, 200 and 304. GET, HEAD and conditional GET now return 503. Valid pending, withheld, BSE-only and ambiguous BSE cases pass. The focused exchange and reader selection passed 58 tests.
- **H44** · [The register](04-acceptance.md) retains earlier evidence and adds fresh results for the five reopened criteria. All 62 have local evidence. X01–X07 and the [Phase 5 entry decisions](05-acceptance.md#entry-decisions) remain separate.

## Reproduce the checks

Use the existing Conda environment and [H39 isolation setup](04-postmerge-review.md#reproduction), including its run_phase4_checks function. Use separate temporary roots for full and focused suites. No installs or live provider access.

```sh
git diff --stat 7d90602..HEAD
git diff --exit-code 1d1b9c9..HEAD -- src tests scripts
run_phase4_checks tests/test_4_followup.py
run_phase4_checks tests/test_4_*.py -k 'historical or legacy or migration or schema'
for round in 1 2 3; do
  run_phase4_checks tests/test_4_*.py tests/test_collection_reliability.py tests/test_3c_reliability_closure.py -k 'concurrent or crash or interrupt or restart or contention or snapshot or handoff or quota or rollback or withdrawal or recovery or p30 or p40 or k20 or p44 or p45 or p47 or p52 or p56 or p57'
done
run_phase4_checks tests/test_4_*.py
python -c 'import socket; socket.socket().bind(("127.0.0.1",0))'
run_phase4_checks tests/test_4_integrated_corrections.py -k loopback
run_phase4_checks
python scripts/check_3b_acceptance.py --require-closure
git diff --check
git diff --cached --check
git diff --check 9e1f735...HEAD
```

| Selection | Observed |
|---|---|
| P57 and P58 | 24 passed in 3.46 s |
| Historical, legacy, migration and schema | 11 passed in 2.11 s |
| Concurrent recovery | 91 passed per round in 16.66, 15.89 and 15.83 s |
| Phase 4 | 236 passed in 28.66 s |
| Local HTTP with loopback bind available | 1 passed in 1.66 s |
| Full suite | 848 passed in 65.40 s |
| Phase 3B strict guard and Git checks | Zero open 3B implementation criteria, clean diffs |

Selections overlap. The full suite includes the 24 new cases.

## Upgrade and recovery rehearsal

No database or JSON schema changes. The following compatibility check used a local archive of earlier code in a temporary directory. Both comparison copies matched the source archive byte-for-byte. Ordinary handoff before loss and explicit recovery after loss both refused this old unbound writer with unverified_store_identity. A current bound root separately passed explicit recovery after inspection. See [operating limits](04-operations.md#h42-comparison-restore) and [benchmark rules](04-publication.md#h43-benchmark-requirement).

```sh
export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
work=$(mktemp -d)
git archive 1cf5f2a src | tar -xf - -C "$work"
dest="$work/fictional"
PYTHONPATH="$work/src" python -m ipo_intel.hosting_cli hosting-rehearsal --root "$dest" --profile normal > "$work/profile.json"
gen=$(python -c 'import os,sys; print(next(x for x in os.listdir(sys.argv[1]) if len(x)==64))' "$dest/backup")
python -m ipo_intel.hosting_cli hosting-restore --root "$dest" --generation "$gen" --destination today
cmp "$dest/backup/$gen/ipo.db" "$dest/restore/today/ipo.db"
mv "$dest/operational/ipo.db" "$work/displaced.db"
python -m ipo_intel.hosting_cli hosting-restore --root "$dest" --generation "$gen" --destination lost-after
cmp "$dest/backup/$gen/ipo.db" "$dest/restore/lost-after/ipo.db"
test ! -e "$dest/operational/ipo.db"
```

Repeated [the four local profiles](04-postmerge-review.md#offline-operating-evidence) with new disposable roots.

| Profile | Clients | Reads | Failures | Backup ms | Restore including reopen ms |
|---|---:|---:|---:|---:|---:|
| Normal | 10 | 10 | 0 | 34.06 | 24.72 |
| Busy | 25 | 25 | 0 | 33.48 | 31.07 |
| Stress | 25 | 250 | 0 | 35.98 | 37.84 |
| Viral | 50 | 1,000 | 0 | 37.30 | 37.24 |

All four returned ₹22, corrected ₹23 and ₹25 on a separate copy, with zero healthy protection gap, zero reader writes, zero live requests and a simulated spending stop. Local checks also verified the publication, repeated the unchanged build, reported 90 inventory objects, returned UNKNOWN for absent meters and restored a daily copy. Real-world capacity, off-host recovery, source permissions, provider spending guarantees and a real 3D.2 lifecycle remain unverified.

## Original reviewer request

Use fresh synthetic roots. Verify both original failures and their boundaries. Try a comparison while a transfer is interrupted, a corrupted archive, a missing promoted writer, a legacy comparison and subsequent explicitly authorized recovery in the isolated tests. Challenge both contract versions with NSE-only and dual venues, missing and withheld prices, and ambiguous BSE evidence. Check that incorrect benchmarks are rejected before cache reuse. Report findings and stop for Joy's decision. No push, merge, automation, deployment, ML or prototype.

## Local acceptance

On 31 December 2026 Joy accepted local Phase 4 and authorized the corrective PR and merge after the implementer reported no remaining local blockers. The review covered `46eaca0e5e27177c10b1ce07bdc6b377a000d437`. Its source, tests and scripts match `1d1b9c9`. This closes P52–P58 by owner disposition after a fresh implementer retest. No separate reviewer approval was obtained.

The retest used the commands above with disposable fictional roots. The full Conda suite passed 848 tests in 65.41 s. Overlapping selections passed 236 Phase 4 cases, 24 P57–P58 cases, 11 migration cases and 91 concurrent recovery cases in each of three rounds. The loopback check passed with a real local socket. The strict 3B guard and Git diff checks passed.

- **Recovery.** Six subprocess exits covered both sides of copy installation, authority change and database binding. Each permitted a separate verified comparison without disturbing the protected paths. Replaying the transfer and then recovering a missing promoted store advanced the writer to epoch 3 and retained the ₹6 loss per share. A substituted archive could be inspected but could not publish. A corrupt source failed verification on retry. Pre-binding comparisons matched their original bytes before and after simulated loss.
- **Reader.** Both contract versions passed 252 additional response checks across 84 documents using GET, HEAD and a matching conditional GET. For 32 valid documents the responses were 200, 200 and 304. All 52 invalid benchmark variants returned 503 on each request. A dual listing waited for NSE despite an available BSE price. Confirmed BSE-only listings used BSE and ambiguous evidence stayed pending.
- **Rehearsals.** Four profiles completed 1,285 local reads with no failures, reader business writes or live requests. Backup took 33.93–37.17 ms and restore including reopen took 25.66–38.97 ms. The simulated spending stop held in all four profiles.

All 62 criteria have local evidence. [X01–X07](04-acceptance.md#external-decisions) remain open. This decision covers the local rehearsal only. There is no public release, live access, automation, provider commitment, ML authorization or Phase 5A assignment.
