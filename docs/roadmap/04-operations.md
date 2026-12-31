# Local Phase 4 operations

Use the existing Conda environment. The commands operate on synthetic disposable data and explicit paths. The ordinary IPO CLI also exposes these commands. The lightweight hosting_cli module is useful for publication reads without importing collector modules.

```sh
conda activate ipo-intel
export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export IPO_ENABLE_SCRAPERS=0 IPO_ENABLE_AUTOMATION=0
trial=$(mktemp -d)
export IPO_HOME="$trial/isolated"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/research/forecast_ledger.csv"
root="$trial/rehearsal"
at=2026-04-10T11:00:00+05:30
python -m ipo_intel.hosting_cli hosting-rehearsal --root "$root" --profile normal
python -m ipo_intel.hosting_cli publication-check --input "$root/publication/current.json"
python -m ipo_intel.hosting_cli publication-inspect --input "$root/publication/current.json" --as-of "$at"
python -m ipo_intel.hosting_cli hosting-status --root "$root" --as-of "$at"
python -m ipo_intel.hosting_cli hosting-inventory --root "$root"
python -m ipo_intel.hosting_cli publication-build --output "$root" --as-of "$at" --policy "$root/private/policy.json"
```

Expected initial and corrected gains are ₹22 and ₹23. The restore-only check returns ₹25. Rebuilding identical evidence returns unchanged. Generate a fresh root for each of busy, stress and viral profiles. The viral profile estimates unexpected usage and simulates blocking one operation at the hard limit. Each busy profile also runs 25 independent local static reads. Publication serves a single prebuilt document, with no collection on page views.

## Budget input

Limits and usage JSON are maps keyed by resource. Model scheduler_checks, source_requests, compute_minutes, storage_bytes, egress_bytes, builds, backups and reader_requests. Each limit has allowance, hard_free_stop and optional increment, lag, recovery and max_age_seconds. Each meter has used, optional shared, period_start, measured_at and reset_at. The simulation adds reserved local use, worst-case operation units, lag and recovery reserve before dispatch. Make sure the base meter does not count the local journal twice. A stale, missing or future meter blocks a risk-bearing operation.

```sh
printf '{}' > "$trial/limits.json"
printf '{}' > "$trial/usage.json"
python -m ipo_intel.hosting_cli hosting-budget --profile busy --limits "$trial/limits.json" --usage "$trial/usage.json" --as-of "$at"
```

The absent limits yield UNKNOWN. Use a separate per-resource evidence set for real qualification. A tested local journal cannot impose a provider-side quota on public traffic.

## Backup and restore

```sh
python -m ipo_intel.hosting_cli hosting-backup --root "$root" --as-of "$at" > "$trial/daily.json"
generation=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["generation"])' "$trial/daily.json")
python -m ipo_intel.hosting_cli hosting-restore --root "$root" --generation "$generation" --destination daily-copy
```

Run a daily backup and another after an important committed confirmation or outcome correction. For an important backup use --important with a stable SHA-256 event identifier. Repeating the identifier before rotation reuses the verified generation. Select ledger.csv or manual.json with --include only when appropriate and inside the private root. The SQLite backup contains the authoritative tables, and never requires adding a personal ledger to a future hosted collector.

Validate the manifest, schema, hashes, foreign keys and result parity before moving write authority. A normal restore opens a comparison copy. Add --handoff for a verified quiescent move from the reference writer. It checks the authoritative store against the saved logical data and advances its epoch. Use --recover-lost only in a synthetic host-loss exercise after the original path is absent. It explicitly permits loss of changes after the verified point. Measure the potential loss from the backup boundary and retain any surviving newer database for reconciliation. Neither mode coordinates unmodified external programs. Disable those writers before any future move.

Retain seven verified daily and two verified important copies. Use a separate failure domain for actual hosting. A backup failure leaves the previous good copy and successful business transaction intact. Inspect hosting-status for the protection gap and verify a current backup when eligible. Check corruption against an independent copy and preserve the source for diagnosis.

## Publication incidents

- Source offline or quota uncertain. Keep the dated current document if its rights are still valid. Use its original observation times and the reader's clock. Stop only operations that risk spending or lack permission. Resume only current collection windows.
- Candidate corrupt or publisher stopped before switch. The old file is still active. Validate it and retry with current evidence. A crash after switch can leave finalization pending. Verify the complete current file and replay.
- Need to revert display. Use publication-rollback with --root, --revision, --policy and --as-of to select the one compatible previous revision. The source database remains intact. Reader failure on a corrupt current file returns unavailable until verified rollback or a rebuild.
- Rights withdrawn. Apply the revised policy before any rebuild or rollback. Current local serving eligibility is removed if the policy changes. A future provider must separately demonstrate cache invalidation and version URL controls.
- Need to stop the collector. Follow the existing 3C stop switches, allow active work to finish or fence it, and retain its database. The local hosting commands require no scheduler.

Before any future trial verify permitted account use, no-card access, host-enforced budget, authentication for administrative writes, shared filesystem semantics, bounded scheduling, source terms, backup independence and incident controls. Keep private files outside the website directory. GitHub PR jobs have no access to writer credentials or production data. Concrete remote provisioning depends on those checks and a separate assignment.

## H15–H25 corrected procedures

Use a fresh fictional root for every rehearsal. Existing operational SQLite files require no schema conversion. Preserve pre-correction roots for comparison. Do not place old databases into the running writer or copy new authority records over old ones. Prior control files and quota journals lack evidence needed by the new protocol. Nonempty legacy journals deny simulated dispatch. A new rehearsal starts independently and confers no authority to reset actual usage.

### Policy and publication

Unversioned synthetic permissions initialize epoch 1. Supply a strictly greater positive integer epoch on each changed policy. Reordering categories and issue IDs alone is harmless. A queued older policy fails. Conflicting permissions at one epoch block serving. Supply an unambiguous higher epoch to rebuild. Never reuse a withdrawn grant. Rollback accepts restrictions only. The local withdrawal guarantee begins when the incompatible serving file is removed durably. No public endpoint may read the private directory.

After interruption, rerun the current build with current rights. The publisher checks installed bytes against its pending operation. If private control metadata is missing or invalid, keep serving disabled, preserve the root for diagnosis and recreate only the disposable rehearsal. Inspect the document at or after activation. Historical status with no eligible document returns null for publication. The operational_store field describes present file existence only. Check the independent backup warning list even when a newer daily copy is present.

### Data recovery

Use the explicit generation printed by hosting-backup. Version 2 binds recovery clocks, trigger, sequence, exclusions and contents. A verified legacy v1 comparison copy has an unknown recovery point. It cannot authorize a handoff, satisfy protection freshness or qualify for pruning. Corrupt generations remain private and excluded. Repeating the trigger creates a separately identified verified generation. If retention warns, verify the newest generation and retry cleanup. A backdated new request is rejected. Daily and important warnings clear separately.

Verify a comparison copy before a transfer. Use a fresh lowercase destination such as recovered-1. Internal names, including operational, are reserved. An interrupted handoff may leave an installed copy while the former writer retains authority. Repeat the same generation and destination after checking that the original has not changed. Inspect hosting-status and hosting-inventory in a new process. A missing active database or invalid authority requires investigation. Never open a new empty store in its place. To return authority, use a fresh verified generation of the current live data and a new destination. A display rollback does not move authority.

The lost-host exercise requires the original path to be absent. Preserve the displaced copy outside the active path. Compare the last verified cutoff to the simulated incident time, retain evidence of missing changes and resume current work only. Real recovery requires another failure domain and a separately approved operator procedure.

## H26–H32 recovery and upgrade notes

Use fresh isolated fictional roots. Keep existing roots and archives for comparison. This pass adds one operational table, outcome_calendar_order, on normal schema initialization. It records the latest calendar receipt ID visible when a new explicit exchange receipt arrives. No historical sequence is invented. Old outcomes, model decisions, calendars and subscription values are left intact. No live database migration was run.

- **Interrupted publication.** If neither installed digest matches the pending transition, the publisher removes eligibility for both current and previous files. Rebuild with current policy and a data cutoff at least as recent as the pending cutoff. The activation clock must reach the last activation, including rollback. After a stale command returns newer_revision_exists, correct the command clock. Never edit control files to force success.
- **Backups.** Supply an accurate current operation time. The tool refuses a backdated first copy or an attempt to reuse a generation completed later. It checks dated evidence in the actual SQLite copy including WAL commits. A missing historical clock stays unknown. Schedule dates and lease expiries can legitimately be in the future. The command cannot reconstruct an old database. Clockless legacy records and opaque companions have no independently established observation time.
- **Handoffs.** A promoted copy has private hosting_binding metadata. Sealed backups clear its live token. The token identifies the writer alongside its generation, owner and epoch. An interruption during binding fences both owners. Retry the same handoff command with the same verified generation and destination. A mismatched active database, including an older promoted root without this binding, fails with unverified_store_identity. Preserve it for diagnosis. Never substitute an archive at the live path or edit writer.json. Rehearse from a fresh fictional root. Recovery after simulated total loss still requires a genuinely absent active path and a new destination.
- **Quota.** A prepared ticket requires a valid grant for every allocation at dispatch. Expired, replaced or unverifiable grants cannot dispatch. Only cancel a definitely undispatched ticket. Prepare a fresh attempt with current simulated meters. Already dispatched work remains chargeable through settlement, including after reset. Old journals lack grant evidence for previously prepared work.
- **Public contract.** Keep v1 and v2 fixtures. An opening receipt predating the actual listing day in India is ineligible. The final issue price can be earlier. A retained value may share its timestamp with a later partial response and still display as carried.

## H33–H39 · Operating after the R0 corrections

- **Fresh roots only.** Run the rehearsal command above against a new directory. The first managed database now receives a private identity before admission, just like a promoted writer. The inventory includes one extra table, hosting_binding. Existing unbound rehearsal roots, an interrupted first initialization or a substituted file cannot be adopted. Preserve them for inspection. Start an independent rehearsal in another directory. Do not recreate a lost active file, edit controls or inject a token into a copy. The managed backup strips the live token. For explicit total loss of a bound store the original path must be absent. Retain the displaced disk. Follow the existing handoff procedure using a fresh destination.
- **Identity scope.** This guards managed archives, unrelated databases and retired writer epochs. It cannot detect a byte-for-byte copy made privately from a live database in that same epoch with its token intact, or replacement of all trusted controls. Keep raw database copies private. An external writer must be stopped before transfer.
- **Snapshot time.** Both creation and v2 verification examine the committed SQLite copy. Known snapshot, refresh and historical evidence clocks count, including snapshots.ts. Future sessions and lease deadlines are permitted. If backup reports backdated_backup, use the actual current time. A previously accepted archive that fails the stricter check no longer counts toward coverage. Preserve it and make a fresh backup when possible. V1 remains comparison-only. Missing or unreadable historical clocks and arbitrary companion contents cannot establish a recovery point.
- **Quota.** An unsafe or unknown resource can suspend already prepared work. The journal retains that suspension across processes. Obtain fresh, consistent meter evidence at or after the stop before admitting a new attempt. Expired grants never become valid again. Continue accounting for dispatched operations. Another resource's failure cannot hide a valid period reset. The CLI budget report is a simulation and does not reserve capacity.
- **Publication.** When a stricter reader refuses an inconsistent file, check publication-check and rebuild from current permitted evidence. Never edit the semantic revision manually. Keep valid partial observations and their own dates. See the [reader rules](04-publication.md#r0-consistency-checks).

## H42 comparison restore

For a comparison, run the ordinary `hosting-restore` command in [Backup and restore](#backup-and-restore) with a verified generation and a new private destination name. Leave both transfer flags off. Inspection works when the live SQLite file is missing or an older rehearsal lacks the live binding. The writer control must still identify the active destination. Neither that name nor a pending handoff destination can be used for comparison. Invalid archives, damaged copies and unreadable control files remain ineligible. No active file is created and the recorded writer does not change.

Inspect the comparison separately. A legacy v1 archive remains comparison-only, with an unknown cutoff. For a v2 archive, any subsequent transfer still requires the existing handoff checks. In particular, a pre-binding root cannot become authoritative by inspecting it. Preserve it for comparison and use a fresh root for a new rehearsal. When an authorized transfer reuses a verified comparison, `unchanged` refers to the installed copy. Check the writer after the transfer. No transfer is authorized by these instructions.
