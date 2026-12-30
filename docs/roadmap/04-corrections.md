# Phase 4 corrective implementation — Publication integrity, recovery and zero-cost safeguards

**Execution order:** H15–H25
**Assigned implementer:** Sol
**Independent reviewer:** Astra
**Starting branch:** `phase-4-hosting`
**Reviewed HEAD:** `01dc862`
**Reviewed implementation:** `db7189d`
**Merged baseline:** `98d5675`
**Historical test baseline:** 666 passing tests
**Review disposition:** Changes requested
**Outstanding defects:** P29–P43

---

## 1. Executive summary

Phase 4 establishes the infrastructure that the future website will depend on. Its architecture is appropriate, and the existing implementation should be preserved wherever possible.

The independent review identified 15 defects across several interconnected mechanisms. This corrective assignment must resolve those mechanisms and establish permanent regression coverage.

The implementation must guarantee five things.

1. **Publication safety.** Information that loses publication permission cannot remain publicly accessible after the withdrawal takes effect.
2. **Recovery integrity.** A successful restore means the requested backup was restored, verified and made accessible through the intended database path.
3. **Zero-cost enforcement.** Concurrent operations, retries, clock differences and interrupted processes cannot bypass resource accounting.
4. **Data correctness.** Public information agrees with the authoritative operational records, including corrections, omissions and equal-time observations.
5. **Truthful reporting.** Every reported timestamp, measurement, recovery point and status is supported by evidence available at the requested time.

The intended architecture remains unchanged.

```text
                 PRIVATE OPERATIONAL ENVIRONMENT

        Approved sources and operator confirmations
                            │
                            ▼
                 Existing Python collector
                            │
                            ▼
                  Authoritative SQLite
                       │          │
                       │          └─────────► Verified private backups
                       │                              │
                       ▼                              ▼
                Shared selectors              Independent restore
                       │                              │
                       ▼                              ▼
               Publication policy             Controlled handoff
                       │
                       ▼
              Validated public snapshot
                       │
    ───────────────────┼──────────────────────────────────
                       │
                  PUBLIC BOUNDARY
                       │
                       ▼
                 Single current.json
                       │
                       ▼
               Independent static reader
                       │
                       ▼
                 Future Phase 5 UI
```

The corrective pass must preserve this separation.

---

## 2. Binding instructions for Sol

### 2.1 Mandatory reading

Read the following documents before changing production code, in this order.

1. `docs/roadmap/README.md`
2. `docs/roadmap/03B-owner-decisions.md`
3. `docs/roadmap/02-ml-deferred.md`
4. `docs/roadmap/03D-acceptance.md`
5. `docs/roadmap/03D-review.md`
6. `docs/roadmap/04-hosting.md`
7. `docs/roadmap/04-execution.md`
8. `docs/roadmap/04-architecture.md`
9. `docs/roadmap/04-budget.md`
10. `docs/roadmap/04-publication.md`
11. `docs/roadmap/04-operations.md`
12. `docs/roadmap/04-acceptance.md`
13. `docs/roadmap/04-continuity.md`
14. `docs/roadmap/04-review.md`
15. This corrective implementation plan.

H0–H14 describe the historical implementation. H15–H25 become the active execution order.

Do not restart Phase 4 from the beginning.

### 2.2 Non-negotiable owner decisions

| Area | Binding decision |
|---|---|
| Operating cost | ₹0 |
| Payment details | No mandatory payment card |
| Billing | No possible automatic charges |
| Credits | No dependence on expiring credits |
| Website | Eventually public without sign-in |
| Administration | Private |
| Research and personal records | Private |
| Initial readership | Approximately 10 |
| Stress testing | 25 readers plus unexpected traffic |
| Collection | Prefer an independent hosted collector when proven eligible |
| Fallback | Existing local collection |
| Calendar | Daily, following existing scheduling rules |
| Subscriptions | Eligible half-hour windows |
| Financials | Existing pre-listing refresh policy |
| Missing data | Retain previously supplied provable values |
| Corrections | Latest supplied observation wins |
| Numeric values | Zero, decreases and negatives remain valid |
| Equal observation times | Stored capture sequence resolves ties |
| Offline periods | No reconstruction or catch-up |
| Listing benchmark | NSE, with BSE only for confirmed BSE-only listings |
| Listing gain | Exchange opening price minus final issue price |
| Historical records | Preserve |
| ML | Deferred |
| Public source permissions | Unapproved for real sources |
| Phase 3D.2 | Deferred |
| Phase 5 | Blocked pending Phase 4 acceptance |

Never introduce plausibility checks that reject legitimate numeric values, manual conflict arbitration, preferred-provider ranking or fabricated observations.

### 2.3 Prohibited actions

During this assignment, do not:

- Install packages or change the existing Conda environment.
- Contact live IPO providers.
- Use credentials or create external accounts.
- Provision hosting, databases or storage.
- Activate scheduled collection or automation.
- Access, modify or delete Joy's runtime records.
- Change the Streamlit interface.
- Train, tune, evaluate or publish ML models.
- Introduce historical intraday subscription storage.
- Push, raise a PR, merge or deploy.
- Start Phase 3D.2 or Phase 5.

All experiments must use fictional fixtures, temporary directories, mocked transport and existing dependencies.

---

## 3. Complete defect register

Preserve these identifiers throughout implementation, tests, commits and documentation.

| ID | Priority | Defect | Primary section |
|---|---|---|---|
| P29 | Critical | Revoked publication rights survive interrupted publication | H18 |
| P30 | Critical | Equivalent accounting periods bypass quota reservations | H21 |
| P31 | Critical | Reserved restore destination produces false success | H20 |
| P32 | Critical | Restore accepts a different backup generation | H19 |
| P33 | Critical | Backup recovery timestamps lack integrity protection | H19 |
| P34 | High | Equal-time milestone revisions select the wrong observation | H22 |
| P35 | High | Missing active database can be silently recreated empty | H20 |
| P36 | High | Retention can immediately remove a newly successful backup | H19 |
| P37 | High | Corrupted backup prevents same-trigger recovery | H19 |
| P38 | High | Public JSON validation accepts inconsistent or ambiguous content | H17 |
| P39 | High | Publication ordering and policy comparison can regress | H18 |
| P40 | High | Quota settlement and retry identities are incorrectly scoped | H21 |
| P41 | Medium | Exchange normalization differs between operational and public data | H17 |
| P42 | Medium | Carried-field and calendar provenance is incomplete | H22 |
| P43 | Medium | Historical hosting reports include future information | H23 |

Every defect requires:

- A permanent regression test reproducing the reviewed behavior.
- An explanation of its underlying cause.
- A correction at the appropriate shared mechanism.
- Adjacent boundary tests.
- A successful recovery scenario.
- Evidence through the relevant application entry point.
- A corresponding acceptance-register update.

---

# Part I — Establish the corrective baseline

## H15. Preserve the plan and reopen acceptance

### H15.1 Verify the working tree

Run:

```bash
git status --short --branch
git branch --show-current
git log -10 --oneline
git rev-parse HEAD
git rev-parse origin/main
git merge-base --is-ancestor 98d5675 HEAD
git diff --stat 98d5675...HEAD
git diff db7189d..01dc862 -- src tests scripts
```

Confirm the existing implementation and review commits are present.

Preserve unrelated changes. Do not reset, clean, rebase or replace existing commits.

If resuming after interruption, inspect continuity and continue from the first unfinished correction.

### H15.2 Preserve this plan

Create:

```text
docs/roadmap/04-corrections.md
```

Save the complete implementation plan, including the regression matrix, acceptance requirements, execution order and final Sol prompt.

Update:

- `docs/roadmap/README.md`
- `docs/roadmap/04-continuity.md`
- `docs/roadmap/04-acceptance.md`
- `docs/roadmap/04-hosting.md`

Preserve the original review packet as historical evidence.

The master roadmap must identify Phase 4 as **independent review completed, corrections required**.

Record that Phase 5 remains blocked.

### H15.3 Reopen affected acceptance criteria

Retain the existing 62 identifiers. Do not replace the register or erase historical evidence.

Initially reopen the following 37 rows.

| Group | Rows | Reason |
|---|---|---|
| Budget | B01, B04, B05, B07–B10 | Workload evidence, reservations, degradation and recovery |
| Publication | C02–C06, C08–C11, C13–C18 | Contract, permissions, provenance, corrections and publication safety |
| Recovery | D02–D03, D05–D12 | Generation identity, integrity, handoff, retention and recovery |
| Integration | E01–E05 | Combined failures, CLI behavior and rehearsal evidence |

Mark the remaining rows as retained historical evidence pending final verification.

Reassess every row at H25, including those initially retained.

Use the following implementation statuses consistently.

- `REOPENED`
- `REPRODUCED`
- `IN PROGRESS`
- `IMPLEMENTED`
- `VERIFIED LOCALLY`
- `BLOCKED`

Keep independent approval and owner acceptance separate.

### H15.4 Establish an isolated baseline

Use the existing environment.

```bash
conda activate ipo-intel

export PYTHONPATH="$PWD/src"
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1

export IPO_HOME="$(mktemp -d)"
export IPO_FORECAST_LEDGER_PATH="$IPO_HOME/ledger.csv"

cp -R seed "$IPO_HOME/"

unset IPO_ENABLE_SCRAPERS
unset IPO_ENABLE_AUTOMATION

python -m pytest -q --tb=short -p no:cacheprovider
python scripts/check_3b_acceptance.py --require-closure
```

Expected historical baseline — 666 passing tests.

Record the actual result, duration, environment and exact SHA.

### H15 completion gate

- Correct branch and ancestry established.
- Existing work preserved.
- Corrective plan committed separately.
- Master execution order updated.
- Acceptance register reopened.
- Baseline recorded.

**Suggested commit**

```text
docs: preserve Phase 4 corrective plan and reopen independent review findings
```

---

## H16. Reproduce all 15 defects before production corrections

This section is mandatory.

Do not start by editing the implementation.

### H16.1 Permanent regression structure

Create focused test modules such as:

```text
tests/test_4_publication_corrections.py
tests/test_4_recovery_corrections.py
tests/test_4_budget_corrections.py
tests/test_4_projection_corrections.py
tests/test_4_integrated_corrections.py
```

Reuse existing fictional fixtures and helpers. Extract shared test helpers where necessary without importing production behavior into expected results.

Include the P-number in each relevant test name.

### H16.2 Original reproduction scenarios

| Defect | Reproduction | Required corrected result |
|---|---|---|
| P29 | Publish restricted rules, enable gain, terminate after switch, withdraw permission and attempt rollback | Restricted gain inaccessible |
| P30 | Reserve against equivalent `Z` and `+00:00` periods | Second unsafe reservation denied |
| P31 | Recover lost host into destination `operational` | Controlled rejection before transfer |
| P32 | Place one valid generation beneath another generation's directory name | Restore rejected |
| P33 | Change cutoff and completion timestamps without updating the corresponding integrity evidence | Verification fails |
| P34 | Insert revisions `z` then `a` at equal observation and ingestion times with 12× then 0× | Public milestone shows 0× |
| P35 | Remove active restored DB while retaining its manifest and replay handoff | Controlled failure and no empty DB creation |
| P36 | Create important backups at +3h, +4h and +2h | Backdated request cannot claim a missing successful generation |
| P37 | Corrupt daily backup and repeat the same trigger | A new verified generation can be created safely |
| P38 | Supply duplicate JSON keys containing a private marker or a dual listing verified using BSE | Validation fails before serving bytes |
| P39 | Crash after newer switch, roll back, submit intermediate older cutoff | Older candidate rejected |
| P40 | Reuse logical operation across accounting periods and settle one attempt | Only intended reservation changes |
| P41 | Supply `nse,bse` and `NSE/BSE` | Canonical exchanges and correct NSE benchmark |
| P42 | Supply final issue price and opening, then amend only opening | Original issue-price provenance retained and marked carried |
| P43 | Request hosting status before the current publication existed | Future publication excluded |

For tests requiring functionality that does not yet exist, first demonstrate the underlying observable failure through the existing interface. An import failure for a proposed helper is insufficient evidence.

### H16.3 Test discipline

- Use genuine SQLite databases and separate connections.
- Use real subprocess termination for crash boundaries.
- Synchronize subprocesses through events, pipes or barriers.
- Avoid relying on arbitrary sleeps.
- Use deterministic offset-aware clocks.
- Test public HTTP behavior through the existing response adapter and a local loopback server where supported.
- Use captured stdout and stderr for CLI checks.
- Use private marker strings that are unique per experiment.
- Preserve actual before-fix failures in continuity.

Do not mark failing regressions as permanently skipped or expected failures.

Commit the failing test evidence separately so it can be reproduced if needed.

**Suggested commit**

```text
test: reproduce Phase 4 independent review defects P29 through P43
```

---

# Part II — Correct the public contract and publication process

## H17. Strict public validation and exchange normalization

**Addresses P38 and P41.**

### H17.1 Establish one JSON decoding boundary

The current reader parses JSON and subsequently returns the original bytes. Duplicate keys can therefore disappear from the parsed object while remaining present in the served response.

Implement one strict JSON decoder for Phase 4 structured inputs.

It must:

- Decode UTF-8 strictly.
- Reject duplicate object keys at every nesting level.
- Reject non-finite numeric constants.
- Reject invalid numeric representations and unsafe type substitutions.
- Reject malformed Unicode and invalid timestamp structures.
- Convert decoding failures into controlled errors.
- Avoid returning raw rejected content in exceptions or CLI output.

Apply it consistently to publication files, policy documents, publication metadata, backup manifests, quota inputs and other Phase 4 control documents.

Apply this requirement only where applicable to structured Phase 4 documents. Preserve existing historical database ingestion rules.

### H17.2 Preserve static reader independence

The static reader must remain usable without importing:

- SQLite.
- Pandas.
- Requests.
- Scrapers.
- Operational database modules.
- Tracking and model modules.
- Scikit-learn.

Introduce a lightweight shared exchange-normalization helper using standard-library dependencies.

Have the existing operational benchmark selector, publication projector and public validator use the same normalization semantics.

### H17.3 Exchange and benchmark rules

| Supplied venue | Canonical public exchanges | Benchmark |
|---|---|---|
| `NSE` | `["NSE"]` | NSE |
| `BSE` | `["BSE"]` | BSE |
| `NSE,BSE` | `["BSE","NSE"]` | NSE |
| `nse,bse` | `["BSE","NSE"]` | NSE |
| `NSE/BSE` | `["BSE","NSE"]` | NSE |
| `BSE NSE` | `["BSE","NSE"]` | NSE |
| Missing | Empty | Unconfirmed |
| BSE plus unrecognized venue | Retain permitted recognized venues with unconfirmed benchmark | Unconfirmed |

Do not turn an ambiguous venue into a confirmed BSE-only listing by discarding unknown tokens before benchmark selection.

Retain the original exchange-selection rule when NSE is explicitly confirmed.

### H17.4 Validate cross-field consistency

Structural validation must also establish that:

- Verified listing dates exist and are applicable by the cutoff.
- The selected exchange agrees with documented benchmark eligibility.
- Verified prices match their permitted receipts.
- Verified prices have eligible evidence timestamps.
- Rupee gain and percentage gain are calculated correctly.
- A zero issue price produces an undefined percentage.
- An opening price cannot silently substitute for the final issue price.
- A band endpoint or closing price cannot establish a verified gain.
- Pending outcomes cannot contain verified gain values.
- Aggregate values agree with independently recomputed outcomes.
- Source labels remain within approved fictional attribution.
- Forecasts and accuracy remain withheld.

Preserve signed and zero values.

### H17.5 Reader behavior

| Request or condition | Expected response |
|---|---|
| Valid GET | 200 and validated JSON |
| Valid HEAD | 200 with no response body |
| Valid matching ETag | 304 |
| Corrupt publication | 503 |
| Unsupported schema | 503 |
| Duplicate JSON keys | 503 |
| Invalid benchmark | 503 |
| Missing publication | 503 |
| Unauthorized path | 404 |
| Write method | 405 |

Validate the document before returning a successful response or ETag-based 304.

Require controlled errors with no private paths, exception details or rejected content.

### H17 completion tests

Include duplicate keys:

- At the top level.
- Inside issue objects.
- Inside financial figures.
- Inside outcome receipts.
- Inside nested milestone fields.

Include a duplicate-key document whose parsed representation would otherwise have a valid semantic digest.

Test invalid business combinations with recomputed semantic digests so tests exercise substantive validation.

**Suggested commit**

```text
fix: enforce strict public JSON and shared exchange benchmark semantics
```

---

## H18. Recoverable publication, permission withdrawal and ordering

**Addresses P29 and P39.**

This is the most important publication correction.

### H18.1 Establish the invariant

At every completed publication operation:

- The current document is fully validated.
- Its exact content is associated with an approved policy.
- Its semantic revision is known.
- Its publication cutoff cannot regress.
- An incompatible previous document cannot be restored.
- An interrupted operation can be reconciled deterministically.

Continue serving one public `current.json` file.

Keep all coordination, permission and recovery metadata private.

### H18.2 Separate the identities

Maintain separate representations for:

| Identity | Purpose |
|---|---|
| Semantic revision | Identifies the business information and provenance |
| Exact document digest | Identifies the actual installed bytes |
| Policy fingerprint | Identifies effective publication permissions |
| Policy epoch | Orders legitimate policy changes |
| Publication watermark | Highest accepted data cutoff |
| Activation timestamp | When the specific document became publicly active |

Never use one identity as a substitute for another.

### H18.3 Canonicalize permissions

Before computing permission fingerprints:

- Sort and deduplicate issue IDs.
- Sort and deduplicate category lists.
- Normalize object ordering.
- Validate controlled labels.
- Preserve exact source identifiers.
- Reject unsupported policy fields and categories.

Equivalent policy ordering must produce identical fingerprints.

Introduce a private monotonic policy epoch for changed permissions.

Existing unversioned synthetic rules may initialize the first epoch. Require an explicit higher epoch for subsequent changed rules. Update fictional fixtures and the operator runbook accordingly.

A stale queued publisher must never reinstate withdrawn permissions.

Reject older policy epochs without disturbing a currently valid newer publication.

At the same epoch, conflicting policy definitions must block serving until the operator supplies an unambiguous newer policy.

A rollback cannot grant additional publication permissions.

### H18.4 Introduce a recoverable publication transition

Use the existing filesystem locking approach.

Maintain a private durable transition record that identifies the old and proposed states, exact document digests, policy information and watermark.

Use one fixed lock ordering.

```text
publication lock
       ↓
writer lock
       ↓
short quota transaction when required
```

No operation may acquire these locks in reverse order.

The publication sequence must be:

1. Acquire the required locks.
2. Read and validate control state.
3. Reconcile any interrupted transition.
4. Resolve authoritative publication permissions.
5. Remove incompatible serving eligibility when necessary.
6. Validate cutoff ordering.
7. Capture one operational snapshot.
8. Build and validate the candidate.
9. Detect an unchanged semantic revision.
10. Reserve the required simulated resources for charge-risk work.
11. Prepare the candidate in private staging.
12. Persist the transition record.
13. Flush staged contents and required directories.
14. Atomically replace the public document.
15. Verify its installed bytes.
16. Finalize metadata, watermark and permitted rollback state.
17. Complete quota accounting.
18. Clear completed transition metadata and owned staging remnants.

Use the same filesystem for staging and replacement.

Do not create a permanent publication archive.

### H18.5 Recovery rules

| Observed state | Recovery action |
|---|---|
| Pending transition, old document intact | Preserve valid old state and discard uninstalled candidate |
| Pending transition, new document installed | Verify and finalize installed state |
| Public document matches neither candidate | Block serving and require a safe rebuild |
| Compatible policy and failed candidate | Preserve last valid publication |
| Committed policy withdrawal | Remove incompatible current and rollback eligibility |
| Missing or corrupt control metadata | Fail safely without asserting an unproven association |
| First publication interrupted before installation | Remain unavailable |
| First publication interrupted after installation | Recover verified installed state |
| Installed candidate with failed final metadata write | Reconcile on restart using the exact byte digest |

Save sufficient information before switching to distinguish these cases.

Do not assume the presence of a file proves successful publication.

### H18.6 Permission withdrawal takes precedence

For an accepted restrictive policy change:

1. Obtain the publication lock.
2. Record the policy transition.
3. Revoke incompatible active serving eligibility.
4. Flush the serving directory.
5. Invalidate incompatible rollback material.
6. Persist the effective restriction.
7. Attempt a permitted replacement where appropriate.

A failed rebuild, denied quota, unavailable rollback or stopped publisher cannot undo a completed withdrawal.

An unchanged or broader compatible policy may continue serving its previous permitted information during failed publication.

An independent static reader cannot observe private policy files. The local withdrawal guarantee therefore depends on removal of incompatible public bytes before acknowledging withdrawal.

External cache invalidation remains a separate hosting gate.

### H18.7 Enforce monotonic data cutoffs

The durable watermark must retain the highest accepted cutoff across:

- Successful builds.
- Unchanged builds.
- Completed interrupted builds.
- Rollbacks.
- Policy changes.
- Restarts.

A rollback changes the displayed revision. It must preserve the highest accepted cutoff.

For equal cutoffs, reproject from the authoritative database while holding the writer barrier. An additional eligible receipt at the same instant may change the semantic revision according to stored capture order.

Prevent a previously generated stale candidate from overwriting newer evidence.

### H18.8 Required adversarial tests

Run real process termination at each meaningful transition boundary, including:

- Before validation.
- After staging.
- After durable transition creation.
- Before replacement.
- Immediately after replacement.
- After byte verification.
- Before metadata finalization.
- After metadata finalization.
- During rollback.
- During policy withdrawal.

For P29, reproduce the exact sequence:

```text
Restricted publication
        ↓
Permission granted for gains
        ↓
₹22 becomes current
        ↓
Publisher killed after replacement
        ↓
Permission withdrawn
        ↓
Rollback unavailable
        ↓
GET, HEAD and conditional GET
```

Required result — the withdrawn gain is inaccessible.

For P39:

```text
10:00      Publish ₹22
10:05      Publish ₹23 and interrupt after switch
10:06      Roll back display to ₹22
10:07      Submit candidate with a 10:02 data cutoff
```

Required result — reject the older candidate and retain the 10:05 watermark.

Also test reordered permissions, simultaneous old and new publishers, competing rollback, expired rollback, corrupt control records and same-evidence replay.

Retain a maximum of one compatible private previous publication for 24 hours or until supersession.

**Suggested commits**

```text
fix: make publication transitions recoverable across interrupted switches
fix: fence permission withdrawal rollback and publication cutoff ordering
```

---

# Part III — Correct backup and disaster recovery

## H19. Backup identity, manifest integrity and retention

**Addresses P32, P33, P36 and P37.**

### H19.1 Introduce backup manifest version 2

The existing manifest does not protect all operationally important metadata.

Define a strict version 2 manifest containing:

- Manifest schema version.
- Generation identifier.
- Backup kind.
- Logical trigger.
- Application format revision.
- Snapshot cutoff time.
- Completion time.
- Monotonic capture sequence.
- Database file metadata.
- Approved companion metadata.
- Explicit companion exclusions.
- Schema fingerprint.
- Table counts.
- Logical row evidence.
- Validation result.

Compute the generation identifier from a canonical representation of every manifest field except the generation identifier itself.

Require exact field validation before accepting the generation.

A checksum establishes consistency and accidental corruption detection. It does not establish authenticity against someone able to replace both the data and manifest. Document that distinction for future hosting.

### H19.2 Verify requested generation identity end to end

Require agreement between:

```text
Requested generation
        =
Backup directory name
        =
Manifest generation
        =
Recomputed generation
        =
Verified staged copy
        =
Installed restore manifest
        =
Reported successful generation
```

Any mismatch must stop restoration before activating a writer.

The verification API should accept the expected generation explicitly.

Staging directories may have temporary names, but their contained manifests must match the expected generation.

### H19.3 Validate all recovery evidence

Verify:

- Exact permitted regular files.
- No unsafe symbolic links.
- No unexpected database sidecars in sealed backups.
- File byte lengths.
- File hashes.
- SQLite integrity.
- Foreign key integrity.
- Schema fingerprint.
- Per-table record counts.
- Logical row evidence.
- Required manifest metadata.
- Valid UTC timestamps.
- Cutoff no later than completion.
- Valid daily trigger date or important-event identifier.
- Companion inclusion and exclusion consistency.

Do not silently accept unknown backup files.

Capture evidence under the existing writer and backup barriers.

### H19.4 Preserve legacy backup compatibility

Version 1 manifests must remain untouched.

Allow explicit read-only comparison restoration of structurally valid legacy backups where possible.

Treat their unprotected recovery timestamps as unverified.

Exclude legacy backups from:

- Automatic authoritative handoff.
- Automatic disaster recovery.
- Verified freshness calculations.
- Automatic retention deletion.

Document how an operator can make a fresh version 2 backup from a verified active operational database.

Do not rewrite existing historical databases or archives.

### H19.5 Correct trigger deduplication

Daily backups use the existing IST calendar-day convention.

Important backups use stable event identifiers.

An unchanged result is allowed only when:

- The matching generation still exists.
- The generation passes complete verification.
- Its backup kind and trigger match.
- It covers every requested approved companion.
- The reported generation remains accessible.

A repeat requesting additional companions must create an appropriately complete replacement or return an explicit controlled error.

A corrupted prior backup cannot count as a successful duplicate.

### H19.6 Correct retention ordering

Maintain:

- Seven verified daily generations.
- Two verified important generations.

Order generations by verified completion time, with a durable capture sequence resolving ties.

For a new request that predates the latest applicable completed backup, reject it as backdated before installation unless it is a valid exact replay.

Prevent a backdated operation from presenting current database contents as a historical backup.

Retention must follow this order:

1. Verify existing candidate generations.
2. Complete and verify the new backup.
3. Install the new generation durably.
4. Confirm the new generation remains accessible.
5. Calculate eligible retention expiry.
6. Remove only eligible, verified, owned synthetic generations beyond the retention bound.
7. Recheck surviving recovery points.
8. Report the result truthfully.

A successful response must always identify an accessible verified generation.

If retention cleanup fails, preserve the completed backup and return an explicit cleanup warning.

### H19.7 Recover from corrupted generations

When a backup is corrupt:

- Exclude it from verified recovery points.
- Preserve it privately for diagnosis.
- Do not treat its directory name as proof of validity.
- Permit a legitimate retry to create a verified replacement.
- Isolate colliding invalid artifacts only within the disposable fictional root.
- Do not overwrite or delete unrelated records.
- Retain the last verified generation throughout recovery.

Keep warnings separately by backup kind and trigger.

A successful daily backup must not silently clear an unresolved important-backup warning.

### H19.8 Required tests

- Swap two valid generation directories.
- Alter timestamps independently.
- Alter the application revision.
- Alter companion exclusions.
- Alter file contents while preserving length.
- Alter schema or logical row evidence.
- Supply malformed manifest types and duplicate JSON keys.
- Include unexpected files and symbolic links.
- Create eight daily backups.
- Create three important backups.
- Create equal-time important backups.
- Create backdated backups.
- Corrupt a same-day generation and retry.
- Retry with a newly requested companion.
- Interrupt before and after installation.
- Fail during retention.
- Fail a daily and important backup independently.

**Suggested commits**

```text
fix: bind backup identity and recovery metadata to verified generations
fix: preserve verified backups across retention and corruption recovery
```

---

## H20. Writer authority, restore verification and handoff

**Addresses P31 and P35.**

### H20.1 Explicitly initialize authority

The existing fallback to an implicit operational writer when authority metadata is missing is unsafe following a handoff.

Create explicit private authority metadata during fictional root initialization.

Maintain:

- Authority format version.
- Active owner.
- Monotonic epoch.
- Active database location identity.
- Originating restore generation when applicable.
- Activation time.

Treat missing, malformed or contradictory authority metadata as a controlled failure.

Existing fictional roots without adequate authority evidence require an explicit fresh rehearsal or documented offline recovery procedure.

Never infer that the original writer is entitled to resume because metadata disappeared.

### H20.2 Enforce unambiguous destinations

Reserve `operational` and all internal control-directory names.

Reject equivalent reserved names on case-insensitive filesystems.

Reject:

- Path traversal.
- Absolute destination paths.
- Directory aliases.
- Symlinked destinations.
- Existing unrelated destinations.
- Names outside the documented safe pattern.
- Locations resolving to the current source.
- Locations resolving to backup or public serving directories.

Ensure each accepted owner identifier resolves to exactly one database location.

Before authority transfer, prove that resolving the proposed owner returns the installed database.

### H20.3 Prevent empty database creation

Restrict database creation to explicit initialization.

Existing writer access must open an already-existing database in read-write mode using SQLite URI `mode=rw`.

Before admitting writes, validate:

- Authority owner and epoch.
- Expected database path.
- Database existence.
- Valid SQLite structure.
- Required operational schema.
- Applicable integrity checks.

A missing or zero-byte database must produce a controlled error.

An initialized empty IPO database with a complete valid schema remains a valid empty store.

Preserve historical schema support for read-only comparison and backup.

### H20.4 Implement the restore state machine

```text
Requested
    ↓
Source generation verified
    ↓
Destination validated
    ↓
Private staging completed
    ↓
Staged database verified
    ↓
Destination installed
    ↓
Independent reopen verified
    ↓
Authority transfer, if requested
    ↓
Final active path verified
    ↓
Success
```

No authority change is permitted before an independently reopened installed database passes verification.

Keep the existing writer fenced during the final transfer.

Use a durable pending handoff record to distinguish interruption before installation, after installation and after authority transfer.

### H20.5 Maintain separate recovery modes

| Mode | Required behavior |
|---|---|
| Comparison restore | Create an isolated copy, retain current writer |
| Ordinary handoff | Require verified equality between current source and backup |
| Lost-host recovery | Require explicit recovery mode and confirmed source absence |
| Publication rollback | Change public display only |
| Writer rollback | Transfer authority through the same verified handoff process |

Ordinary handoff must reject changes committed since the backup.

Lost-host recovery must report the possibility of losing newer unavailable information.

Never overwrite an existing active database.

### H20.6 Correct replay behavior

If the destination already exists and is active:

- Verify authority and epoch.
- Verify its recorded originating generation.
- Confirm the database still exists.
- Confirm database health and schema.
- Confirm the supplied operation refers to the intended restore.

A legitimately updated active database may differ from its original backup after new transactions. Do not reject those valid changes merely because its current row hashes have advanced.

A missing or corrupt active database cannot return `unchanged`.

If recovery requires a new target, require an explicitly selected fresh destination.

### H20.7 Fence retired writers

Every Phase 4 writer must revalidate authority while holding the writer lock.

A late process with an old epoch cannot regain access after:

- Handoff.
- Process restart.
- Collection lease expiry.
- Destination restoration.
- Database reconnection.

Preserve the documented limitation that existing external programs which bypass the Phase 4 writer wrapper must be quiesced before any future production migration.

Do not claim distributed writer coordination.

### H20.8 Required tests

- Reserved destination `operational`.
- Missing writer metadata after handoff.
- Missing restored database with intact manifest.
- Empty replacement file.
- Database with unrelated SQLite tables.
- Old writer attempting a late transaction.
- Independent process opening restored database.
- Crash before installation.
- Crash after installation.
- Crash before authority advancement.
- Crash after authority advancement.
- Repeated handoff after legitimate new writes.
- Ordinary handoff against a stale backup.
- Lost-host recovery while the original still exists.
- Successful lost-host recovery after simulated source loss.
- Return to a prior location through a verified fresh transfer.

**Suggested commits**

```text
fix: require explicit writer authority and existing operational databases
fix: verify restored destinations before advancing writer ownership
```

---

# Part IV — Correct zero-cost resource accounting

## H21. Canonical accounting periods and attempt-specific reservations

**Addresses P30 and P40.**

### H21.1 Establish the accounting invariant

A simulated risk-bearing operation may proceed only when every required resource has:

- Verified hard free-stop behavior.
- A current accounting period.
- A fresh usage measurement.
- Sufficient projected allowance.
- Sufficient recovery headroom.
- A successfully committed reservation.

If any required resource fails, deny the entire operation.

Local offline work remains available when it carries no external spending risk.

### H21.2 Canonicalize accounting periods

Convert every accepted offset-aware accounting timestamp into canonical UTC with microsecond precision.

The following values must represent the same accounting instant:

```text
2026-04-10T00:00:00Z
2026-04-10T00:00:00+00:00
2026-04-10T05:30:00+05:30
2026-04-10T00:00:00.000000+00:00
```

Identify an accounting window by:

- Resource.
- Canonical period start.
- Canonical reset time.

Retain the latest accepted meter observation for each resource.

Reject:

- Regressing period identities.
- Overlapping purported reset periods.
- Changed reset boundaries within the same accounting window.
- Stale measurements.
- Future measurements.
- Unknown limits.
- Invalid types and negative usage.
- Boolean values supplied as numeric quantities.
- Invalid rounding increments.

A genuinely new period must be supported by fresh non-overlapping accounting evidence.

Do not infer a reset solely from local elapsed time.

### H21.3 Separate logical operations from execution attempts

Introduce distinct identifiers.

| Identifier | Meaning |
|---|---|
| Logical operation | Intended publication, backup or other resource-consuming work |
| Attempt ticket | One specific reservation and execution attempt |
| Resource entry | One resource allocation within that attempt |
| Accounting window | Provider-defined period associated with that resource |

Use a database-generated unique attempt ticket.

Update the reservation interface to return the ticket on success.

Update settlement to require that exact ticket.

Remove operation-wide settlement behavior.

### H21.4 Reservation lifecycle

Use a durable state machine.

```text
PREPARED
   ├──► CANCELLED
   │
   └──► DISPATCHING
            ├──► CONSUMED
            └──► UNCERTAIN
```

Rules:

- Prepared reservations count against available capacity.
- Only definitely undispatched work can be cancelled.
- Mark dispatching durably before crossing the simulated billable boundary.
- Successfully dispatched work remains charged.
- Ambiguous failures remain charged.
- Process termination cannot automatically release uncertain usage.
- A confirmed new accounting window retires prior-window exposure.
- Repeated settlement of the same terminal state is idempotent.
- Contradictory terminal transitions are rejected.
- Settling one attempt cannot modify another attempt.

### H21.5 Transaction boundaries

Use `BEGIN IMMEDIATE` for reservation admission.

Within one transaction:

1. Validate all requested resource definitions.
2. Canonicalize accounting windows.
3. Verify meter freshness.
4. Read existing applicable reservations.
5. Calculate projected usage.
6. Determine the overall admission state.
7. Insert the attempt and all resource entries together.
8. Commit.

If any resource is denied, insert no partial reservation.

Do not hold the SQLite accounting transaction open during publication, copying or network simulation.

### H21.6 Preserve existing budget thresholds

Calculate:

```text
Projected usage =
    externally measured base usage
  + shared usage
  + locally reserved or uncertain usage
  + rounded requested units
  + reporting-lag reserve
  + recovery reserve
```

Keep externally supplied base usage distinct from amounts already represented by the local journal. Document the assumption in the simulator.

| Projected usage | State | Essential work | Optional work |
|---|---|---|---|
| Below 70% | NORMAL | Allowed | Allowed |
| 70% to below 85% | WARNING | Allowed | Allowed |
| 85% to below 100% | DEGRADED | Allowed within verified capacity | Blocked |
| 100% or more | STOPPED | Blocked | Blocked |
| Missing or stale evidence | UNKNOWN | Blocked | Blocked |
| Possible automatic charges | STOPPED | Blocked | Blocked |

Maintain existing local operations independently where they create no charge risk.

### H21.7 Integrate budget accounting with publication and backup

For both publication and backup:

1. Determine whether the intended artifact already exists and is verified.
2. Avoid charging an unchanged verified replay.
3. Reserve a new attempt when a new resource-consuming operation is needed.
4. Mark the simulated dispatch boundary explicitly.
5. Settle only the associated attempt.
6. Preserve completed business transactions when publication or backup fails.
7. Permit a fresh retry when verified headroom remains.

For publication, apply quota eligibility against the execution clock, separately from the historical reporting cutoff.

For backup, retain logical trigger deduplication separately from execution attempt identities.

Do not use a generic `finally` block that assumes every failure was dispatched.

### H21.8 Correct the demonstration meter

The demo currently generates different sliding accounting periods from each invocation time.

Replace that behavior with fixed, documented UTC accounting windows.

All simulated publications, backups and retries in the same period must share one applicable journal.

The viral exhaustion test must consume or reserve capacity through the same accounting machinery.

### H21.9 Legacy quota journal behavior

Existing synthetic journals may lack sufficient information to distinguish old attempts or reset boundaries.

Preserve those records.

If their exposure cannot be established reliably, deny further simulated risk-bearing work with an explicit legacy-accounting error.

Use fresh isolated fictional roots for the new demonstrations.

No production migration is required.

### H21.10 Required budget tests

Include the exact independent reproduction:

```text
Allowance                 100
Base usage                 95
Recovery reserve            1
First requested units       2
Second requested units      2
```

The first reservation projects 98 and succeeds.

The second projects 100 and must fail, including when the period start uses a different equivalent timestamp representation.

Additionally test:

- Two independent subprocesses.
- Multiple simultaneous required resources.
- Exact thresholds of 69%, 70%, 84%, 85% and 100%.
- Increment rounding.
- Same logical operation across different periods.
- Delayed settlement from a previous period.
- Repeated cancellation.
- Contradictory settlement.
- Crash before dispatch.
- Crash after dispatch.
- Retry with remaining headroom.
- Retry without remaining headroom.
- Stale usage during a provider outage.
- Changed accounting period boundaries.
- Verified reset.
- Successful unchanged publication without extra resource consumption.
- Successful unchanged backup without extra resource consumption.

**Suggested commits**

```text
fix: canonicalize quota windows and reserve resources atomically
fix: scope quota settlements to durable execution attempts
```

---

# Part V — Correct operational projection and reporting

## H22. Shared observation selection and field provenance

**Addresses P34 and P42.**

### H22.1 Preserve operational authority

The operational database and established selectors remain authoritative.

The publication layer must not independently decide the newest business fact using source names, revision labels, dictionary ordering or presentation logic.

For each affected selector, inspect:

- Operational selection.
- Lifecycle reporting.
- Public projection.
- Historical cutoff behavior.
- Existing evidence import.
- Replay and deduplication.
- Source permissions.

Share evidence-selection helpers wherever divergence exists.

### H22.2 Correct milestone ordering

The existing lifecycle grouping loses capture ordering when revisions have identical timestamps.

Preserve the stable stored sequence from `collection_evidence.id` through the internal selection process.

Use this precedence:

```text
1. Eligible event and effective schedule
2. Observation and ingestion available by cutoff
3. Latest observation time
4. Stored capture sequence for an equal observation time
```

Ingestion time must establish eligibility. It must not supersede capture sequence as the tie-breaker.

Source name, lexical revision order and publication date must never determine which equal-time correction wins.

Process explicit milestones and confirmed subscription evidence using one consistent ordering across their shared evidence table.

Avoid exposing raw database identifiers in public responses.

### H22.3 Select fields independently

An updated revision containing only one field must preserve all other eligible prior fields.

Example:

| Receipt | Retail | QIB |
|---|---:|---:|
| First | 5 | 12 |
| Second | Missing | 0 |
| Third | -2 | Missing |

Expected current state:

- Retail is -2 with the third receipt.
- QIB is 0 with the second receipt.

Maintain original source and timing information independently.

Apply the same rule across aliases and equal-time corrections.

### H22.4 Preserve milestone applicability

Keep the existing documented session rules.

- Opening evidence must correspond to the documented opening.
- A later live reading cannot become a missed opening.
- Daily closes must correspond to documented closes.
- Final and daily roles may share the final close.
- Schedule corrections can change applicability.
- Historical milestone revisions remain privately preserved.
- Invalidated roles cannot survive merely because other fields remain available.

The lifecycle report may display retained historical revisions. The public contract displays the effective permitted milestone values and roles only.

### H22.5 Apply rights after selecting the effective observation

For each field:

1. Resolve the effective observation from operational evidence.
2. Establish its actual source and receipt time.
3. Determine publication eligibility.
4. Publish the permitted value or mark it withheld.

A restricted latest correction must not cause an older permitted value to reappear as current.

Apply this to:

- Calendar facts.
- Exchange eligibility.
- Financial figures.
- Subscription fields.
- Milestones.
- Listing dates.
- Opening prices.
- Final issue prices.
- Derived gains.
- Aggregate results.

Public data-quality flags must not expose conclusions derived solely from restricted information.

### H22.6 Correct carried outcome fields

Example:

```text
10:00   Final issue price ₹98
        NSE opening ₹120

10:05   NSE opening corrected to ₹121
        Final issue price omitted
```

Expected:

| Field | Value | Observed | Carried |
|---|---:|---|---|
| Final issue price | ₹98 | 10:00 | Yes |
| NSE opening price | ₹121 | 10:05 | No |
| Opening gain | ₹23 | Derived | Applicable |

Determine carried state using the latest applicable observation receipt for the same outcome and actual listing context.

Distinguish equal-time receipts through capture identity when available.

A listing-date correction must not carry an opening price belonging to the previous actual listing date.

If legacy evidence cannot establish a precise provenance detail, expose that detail as unavailable.

### H22.7 Add calendar field provenance

Extend shared calendar receipt selection to retain per-field provenance.

Cover:

- Name.
- Opening date.
- Closing date.
- Listing date.
- Exchange declarations.
- Price-band endpoints.
- Issue size.
- Supplied status.

Use existing operational identity, eligibility, observation, ingestion and stored receipt ordering.

Do not grant publication permission by matching an effective numeric value to an unrelated receipt containing the same number.

A genuine later receipt carrying the same value must advance its provenance and affect the semantic publication revision.

A failed fetch or omitted field must preserve the prior receipt.

### H22.8 Version the public contract safely

The existing v1 validator deliberately rejects unknown fields. Adding required provenance fields silently would break that contract.

Use the following compatibility strategy:

- Preserve the original `publication-v1.json` fixture unchanged.
- Maintain strict read and validation support for valid v1 documents.
- Introduce publication schema v2 for newly generated documents.
- Add calendar-field provenance, applicable outcome provenance and activation metadata to v2.
- Add a fictional `publication-v2.json` fixture.
- Update the contract documentation with a v1-to-v2 field mapping.
- Reject unknown major versions.
- Preserve the documented v1 optional-field test.

The new reference reader must validate both supported versions.

New publication builds should emit v2 by default.

Carry forward availability, withdrawal, withholding and signed-value behavior.

Do not invent missing provenance when reading v1.

### H22.9 Required projection tests

- Equal observation and ingestion timestamps with reverse-lexical revisions.
- Equal observation time with delayed ingestion.
- Equal-time observations across different sources.
- Equal-time observations across explicit and confirmed milestones.
- Aliased issues with corrections.
- Corrected schedule applicability.
- Withdrawn latest field permission.
- Repeated same-value fetch.
- Exact retry.
- Failed fetch.
- Partial financial statement.
- Actual listing-date amendment.
- BSE-only to dual amendment.
- Missing NSE opening.
- Flat, negative, zero and positive results.
- Original ₹22, corrected ₹23 and restored-copy ₹25.
- Frozen decision hashes unchanged.
- Historical cutoff after an overwritten live field remains unavailable when the original value is no longer retained.

**Suggested commits**

```text
fix: preserve capture sequence across effective milestone selection
fix: publish field provenance and carried outcomes through contract v2
```

---

## H23. Honest historical status and freshness

**Addresses P43.**

### H23.1 Separate clocks

Existing reporting conflates several distinct times.

Keep them separate.

| Timestamp | Meaning |
|---|---|
| Observation | When the source supplied the fact |
| Ingestion | When the system obtained the evidence |
| Data cutoff | Latest information eligible for the projection |
| Publication | When the document was generated |
| Activation | When the document became publicly accessible |
| Backup cutoff | Recovery point represented by the copy |
| Backup completion | When the copy was successfully completed |
| Reporting time | Time requested by the reader or operator |

Use canonical UTC internally and IST for market-day boundaries.

### H23.2 Historical publication eligibility

A historical publication report may include a document only when its applicable data cutoff, publication time and activation time are no later than the requested reporting time.

If the active document is newer, report publication information as unavailable at that cutoff.

Do not:

- Clamp its age to zero.
- Expose its newer revision.
- Return newer issue counts.
- Return newer subscription information.
- Treat a subsequently rolled-back document as continuously active.
- Reconstruct a missing public revision from the operational database.

Continue to avoid permanent publication history.

For v1 standalone inspection, use the available document timestamps and report activation history as unverified when it cannot be established.

### H23.3 Historical backup eligibility

Only report a verified recovery point when:

- The generation exists.
- Full verification succeeds.
- The backup cutoff is eligible.
- Completion occurred by the requested reporting time.

Calculate the protection gap from the verified cutoff.

If no eligible generation exists, represent the recovery point and gap as unavailable.

Exclude future backup warnings and future successful recoveries from historical reporting.

Do not reconstruct warning history that is no longer retained.

### H23.4 Separate historical information from present health

Present filesystem health may still be inspected by the operator.

Label current health explicitly so it cannot be mistaken for historical proof.

Keep public inspection independent of the underlying database.

Retain existing freshness rules:

- Calendar grace through 07:30 IST.
- Subscription staleness at 45 minutes inside an evidenced active session.
- No invented stale subscription values for missing observations.
- Separate partial, failed, complete and missing activity states.
- No penalty for observations that were never collected.

### H23.5 Correct the existing misleading test

Inspect `test_operator_cli` in `tests/test_4_hosting.py`.

The existing rehearsal creates a corrected publication after the timestamp used by one inspection assertion.

Replace that assertion with two independent cases:

1. Inspection before the document existed returns unavailable.
2. Inspection after activation returns the expected issue count.

Preserve all other valid CLI coverage.

### H23.6 Required historical tests

For each relevant boundary, test:

- One microsecond before.
- Exactly at the timestamp.
- One microsecond after.

Cover:

- Observation.
- Ingestion.
- Publication.
- Activation.
- Rollback.
- Backup completion.
- Warning creation.
- IST midnight.
- Year transition.
- 07:30 calendar grace.
- 45-minute subscription threshold.

Verify no future values, timestamps, counts or derived metrics escape into historical results.

**Suggested commit**

```text
fix: enforce reporting cutoffs across publication and backup status
```

---

# Part VI — Prove the corrected system under combined failures

## H24. Integrated rehearsal, capacity and fault recovery

Individual regression tests establish necessary behavior. This section must demonstrate that the corrections remain valid when multiple failure modes interact.

### H24.1 Repeat the complete original lifecycle

Reuse the existing Phase 3D.1 fictional April timeline and mocked HTTP collection.

Exercise:

1. Pre-bidding discovery.
2. Opening.
3. Partial subscription response.
4. Missing observation.
5. Zero and decreasing subscriptions.
6. Confirmed daily milestones.
7. Final subscription.
8. Listing-date eligibility.
9. BSE opening while NSE remains pending.
10. Verified NSE opening.
11. Corrected NSE opening.
12. Publication.
13. Backup.
14. Independent restoration.
15. Correction confined to the restored copy.

Required values:

| Stage | Expected opening gain |
|---|---:|
| Final issue price ₹98 without NSE opening | Pending |
| NSE opening ₹120 | ₹22 |
| Corrected NSE opening ₹121 | ₹23 |
| Verified restored copy | ₹23 |
| Restored-copy amendment to ₹123 | ₹25 |
| Original after copy amendment | ₹23 |

Verify the original four frozen decisions remain unchanged and no predictions are created.

### H24.2 Reassess all F01–F36 scenarios

Retain the original identifiers and document each scenario separately.

| ID | Scenario |
|---|---|
| F01 | Source outage |
| F02 | Partial calendar |
| F03 | Issuer detail failure |
| F04 | Publisher crash before validation |
| F05 | Publisher crash before switch |
| F06 | Publisher crash after switch |
| F07 | Competing publishers |
| F08 | Concurrent readers |
| F09 | Corrupt candidate |
| F10 | Corrupt active document |
| F11 | Expired rollback |
| F12 | Unsupported major schema |
| F13 | Compatible documented optional field |
| F14 | Permission withdrawal |
| F15 | Private information contamination |
| F16 | Anonymous write attempt |
| F17 | Missing quota information |
| F18 | Simultaneous reservations |
| F19 | Provider outage |
| F20 | Interrupted backup |
| F21 | Corrupt backup |
| F22 | Interrupted migration |
| F23 | Repeated transfer |
| F24 | Late retired writer |
| F25 | Machine restart |
| F26 | Identical publication |
| F27 | Newer observation with unchanged value |
| F28 | No reconstructed intraday history |
| F29 | Exchange benchmark amendment |
| F30 | Actual listing-date amendment |
| F31 | IST midnight |
| F32 | Year boundary |
| F33 | Host loss |
| F34 | Unexpected public traffic |
| F35 | Valid empty database |
| F36 | Missing database |

Each entry must identify a concrete test, exercised boundary, expected result, actual result and recovery behavior.

A single loosely related test name is insufficient evidence for several different failures.

### H24.3 Execute all ten original combined scenarios

| ID | Combined failure | Mandatory assertion |
|---|---|---|
| K01 | Partial calendar, timeout and publication | Preserve membership, permitted prior fields and failure state |
| K02 | Correction, concurrent publisher and reader | Readers see one complete revision |
| K03 | Important backup at budget boundary | Business correction survives denied backup |
| K04 | Publication crash and replay | Deterministic recovery without duplicate consumption |
| K05 | Interrupted handoff and expired lease | Only the authorized writer can resume |
| K06 | Withdrawn permission during rollback | Incompatible data inaccessible |
| K07 | Stale quota, viral traffic and provider outage | Existing permitted data remains readable, risk-bearing work stops |
| K08 | Identity amendment with delayed ingestion | Correct before-and-after historical eligibility |
| K09 | Clock skew and concurrent publication failure | Durable high-water mark survives interruption |
| K10 | Restored-copy amendment | Original data and frozen decisions remain unchanged |

Each combination must be exercised within one coordinated scenario using shared state.

Do not claim combined coverage by citing independent tests that never interact.

### H24.4 Add corrective interaction scenarios

Add these additional combinations.

| ID | Combined scenario | Required result |
|---|---|---|
| K11 | Permission grant, switch crash, withdrawal, failed rollback | No access to withdrawn gain |
| K12 | Newer switch, crash, rollback, stale publisher | Older candidate fenced |
| K13 | Equivalent period offsets and simultaneous reservations | Exactly one eligible operation admitted |
| K14 | Interrupted backup, uncertain usage, retry | No released uncertain exposure or permanently poisoned operation |
| K15 | Backup timestamp corruption and host loss | Invalid recovery point excluded |
| K16 | Swapped generation and authoritative handoff | No writer change |
| K17 | Lost active database and repeated handoff | No empty database creation |
| K18 | Equal-time milestone correction and restricted source | Correct field selection followed by permission filtering |
| K19 | Restored publication, historical reporting and subsequent correction | No future information leaked |
| K20 | Concurrent backup, publication, correction and handoff | Consistent authority, coherent output and no deadlock |

Include meaningful assertions for private artifacts, public bytes, SQLite contents, authority metadata and quota reservations wherever applicable.

### H24.5 Measure actual reader traffic

The previous viral profile calculated a large monthly workload while performing only 25 local reads.

Preserve the monthly forecast and add measured local traffic exercises.

| Profile | Issues | Concurrent readers | Minimum measured requests |
|---|---:|---:|---:|
| Normal | 3 | 10 | 10 |
| Busy | 8 | 25 | 25 |
| Stress | 15 | 25 | 250 |
| Viral | 15 | 50 | 1,000 |

For viral traffic, use 25 expected readers plus 25 additional unexpected clients in synchronized waves.

Exercise GET, HEAD and conditional GET requests.

Where local socket use is available, run the HTTP fixture over loopback. Retain deterministic adapter-level coverage independently.

Measure:

- Actual request count.
- Successful reads.
- Conditional responses.
- Controlled unavailable responses.
- Unexpected failures.
- Bytes returned.
- Wall time.
- Median and p95 latency.
- Peak process memory.
- Number of upstream requests triggered by readers.
- Number of operational database writes triggered by readers.

Required reader-triggered upstream requests and business writes — zero.

During concurrent publication, readers may observe complete eligible old or new revisions. They must never observe a partial document or an unauthorized payload.

Do not retain response bodies as a permanent traffic history.

### H24.6 Correct publication size reporting

Measure actual encoded and compressed document lengths.

Use deterministic gzip compression.

Expose:

- `publication_bytes`
- `gzip_bytes`
- `partition_recommended`

Recommend partitioning only when compressed size exceeds 1,048,576 bytes.

Test just below, exactly at and immediately above the threshold.

Do not implement partitioned publication in this assignment.

### H24.7 Correct the budget worksheet

Retain all four original workload profiles.

Document measured values separately from modeled assumptions.

Include:

- Daytime and full-day scheduler checks.
- Calendar requests.
- Subscription requests.
- Financial requests.
- Fallback and retry requests.
- Robots requests.
- Rounded execution minutes.
- Publication operations.
- Build minutes, where relevant.
- Static reader requests.
- Total and peak-day transfer.
- Cache and no-cache assumptions.
- Database growth.
- Indexes and WAL.
- Backup retention.
- Temporary backup and restoration workspace.
- Operational installation footprint.
- Storage at 1, 3, 6, 12 and 24 months.

Reconcile the worksheet with actual existing Conda installation measurements.

A smaller theoretical deployment footprint must be identified as an assumption until independently demonstrated.

No new provider research is required for this corrective pass unless an existing claim is discovered to be unsupported. Maintain all hosted eligibility gates.

### H24.8 Measure recovery honestly

Replace hardcoded recovery results with observed calculations.

Measure:

- Original database bytes.
- Backup database bytes before subsequent mutation.
- Total backup artifact bytes.
- Sampled WAL size.
- Verified snapshot cutoff.
- Completion time.
- Backup elapsed time.
- Transfer elapsed time.
- Restore elapsed time.
- Independent reopen time.
- Total time to verified operational recovery.
- Recovery-point exposure.

Use monotonic clocks for process durations and deterministic business clocks for data age.

Run two mandatory recovery scenarios.

#### Healthy recovery

- Capture the verified ₹23 state.
- Restore independently.
- Reopen and verify.
- Confirm zero simulated data-loss exposure at the backup boundary.

#### Lost-host recovery

- Capture verified ₹22.
- Apply ₹23 ten minutes later.
- Simulate loss of the active host.
- Preserve the displaced fictional source separately.
- Recover the verified backup.
- Confirm ₹22 on the restored authority.
- Confirm ₹23 remains visible only in the displaced source.
- Report exactly 600 seconds of potential loss.

Do not manufacture the missing correction.

### H24.9 Verify historical migration

Run all six existing historical schema fixtures.

For each:

- Create its original schema in a disposable database.
- Insert representative historical records where appropriate.
- Create a verified backup.
- Restore into a separate directory.
- Compare schema and logical records.
- Compare nullable fields, identities and preserved history.
- Verify relevant private record hashes.
- Reopen through a separate process.
- Validate compatibility through the read-only migration path.
- Confirm original storage remains unchanged.

Keep legacy schema compatibility distinct from legacy backup-manifest integrity.

**Suggested commits**

```text
test: exercise corrected publication quota and recovery interactions
test: measure static traffic and verified disaster recovery
docs: reconcile Phase 4 capacity and recovery evidence
```

---

# Part VII — Final verification and independent review handoff

## H25. Complete acceptance and prepare Astra's review

### H25.1 Run focused corrections

```bash
python -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_4_*corrections.py

python -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_4_*.py
```

Record the exact number of new tests and passing cases.

Do not set an arbitrary target count. Coverage and observed behavior determine completion.

### H25.2 Repeat concurrency, restart and crash testing

Run the critical selection five times.

```bash
for round in 1 2 3 4 5; do
  echo "Round $round"

  python -m pytest -q --tb=short -p no:cacheprovider \
    tests/test_4_*.py \
    tests/test_collection_reliability.py \
    tests/test_3c_reliability_closure.py \
    -k 'concurrent or crash or interrupt or restart or contention or snapshot or handoff or quota or rollback or withdrawal or recovery' \
    || exit 1
done
```

Ensure every intended concurrency test is actually selected. Include explicit test node IDs if the keyword expression misses an important scenario.

Investigate any intermittent failure.

Do not rerun until green and discard failed evidence.

### H25.3 Run prior-phase regression matrices

```bash
python -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_3d_*.py
```

```bash
python -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_tracking.py \
  tests/test_forecast_ledger.py \
  tests/test_owner_collection.py \
  tests/test_pipeline_cli_app.py
```

```bash
python -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_collection_reliability.py \
  tests/test_3c_*.py
```

```bash
python -m pytest -q --tb=short -p no:cacheprovider \
  tests/test_4_*.py \
  -k 'historical or legacy or migration or schema'
```

### H25.4 Complete the full Conda suite

```bash
python -m pytest -q --tb=short -p no:cacheprovider

python scripts/check_3b_acceptance.py --require-closure
```

The original 666 tests represent historical evidence.

Explain every changed existing assertion. Preserve the underlying business behavior and retain regression protection.

### H25.5 Inspect repository changes

```bash
git status --short --branch

git diff --check

git diff --cached --check

git diff --check 98d5675...HEAD

git diff --stat 01dc862...HEAD

git log --oneline 01dc862..HEAD
```

Inspect changed files for:

- Runtime databases.
- Accidental backup archives.
- Logs.
- Private research.
- Secrets.
- Model files.
- Generated credentials.
- Real provider records.
- Accidental temporary artifacts.
- Unintended UI changes.
- Unrelated dependency modifications.

Confirm that only intended fictional fixtures are tracked.

### H25.6 Reassess all 62 acceptance criteria

Do not automatically translate a passing suite into approval.

For each acceptance row, record:

| Evidence field | Required content |
|---|---|
| Criterion | Existing acceptance ID |
| Invariant | Exact guarantee being established |
| Test | Specific test or reproducible command |
| Original result | Historical evidence or independent failure |
| Corrected result | Actual observed behavior |
| Tested SHA | Exact implementation revision |
| Limitation | Remaining qualification or external dependency |
| Status | Verified locally or blocked |

Pay particular attention to these relationships.

| Defects | Acceptance criteria requiring direct evidence |
|---|---|
| P29 | C03, C13, C17, E02, E03 |
| P30 | B07, B09, B10 |
| P31 | D03, D08, D09, D10 |
| P32 | D02, D03, D08, D11 |
| P33 | D02, D12 |
| P34 | C05, C06, C08, E01 |
| P35 | D03, D09, D11 |
| P36 | D06, D07, D12 |
| P37 | D02, D06, D07 |
| P38 | C02, C03, C04, C09, C10 |
| P39 | C13, C14, C15, C17 |
| P40 | B07, B09, B10, D07 |
| P41 | C05, C09, C10 |
| P42 | C05, C06, C08, C10 |
| P43 | C16, D12, E05 |

Keep the remaining criteria independently verified through their applicable original and updated evidence.

### H25.7 Preserve external gates

These seven gates must remain pending.

| Gate | Required future evidence |
|---|---|
| X01 | Complete hosted-stack eligibility |
| X02 | Actual provider-enforced spending controls |
| X03 | Real scheduled collection reliability |
| X04 | Independent off-host backup and restoration |
| X05 | Upstream access and redistribution permissions |
| X06 | Accepted real Phase 3D.2 lifecycle |
| X07 | Explicit activation and publication approval |

A successful local rehearsal cannot close any of these external gates.

---

## 4. Documentation deliverables

Update or create the following documents.

| Document | Required content |
|---|---|
| `04-corrections.md` | Complete H15–H25 corrective assignment |
| `04-continuity.md` | Section progress, commits, commands and remaining work |
| `04-acceptance.md` | All 62 criteria with preserved historical and corrected evidence |
| `04-architecture.md` | Corrected publication, quota and recovery mechanisms |
| `04-publication.md` | v1 compatibility, v2 contract, provenance and withdrawal rules |
| `04-budget.md` | Revised accounting model and measured workload results |
| `04-operations.md` | Tested recovery, incident and compatibility procedures |
| `04-corrections-review.md` | Final independent review packet |
| `README.md` under roadmap | Current execution order and milestone state |

Retain the original `04-review.md` as historical evidence.

### Required contents of `04-corrections-review.md`

1. Reviewed starting revision.
2. Final tested implementation revision.
3. Implementation commit list.
4. P29–P43 before-and-after results.
5. Underlying causes and corrections.
6. Public contract compatibility.
7. Recovery-manifest compatibility.
8. Quota-journal compatibility.
9. F01–F36 evidence.
10. K01–K20 combined evidence.
11. Full test commands and counts.
12. Five concurrency rounds.
13. Historical migration results.
14. Measured recovery times and loss windows.
15. Measured reader traffic.
16. Updated budget assumptions.
17. All 62 acceptance statuses.
18. Remaining limitations.
19. External gates.
20. Suggested independent challenges for Astra.

Record exact tested implementation SHAs before making final documentation-only commits.

If production code or tests change after the final full suite, repeat the affected verification and update the recorded SHA.

---

## 5. Commit and continuity workflow

Maintain separate logical commits.

The following sequence is recommended.

| Order | Commit scope |
|---|---|
| 1 | Corrective plan and acceptance reopening |
| 2 | Original failing regression evidence |
| 3 | Strict validation and exchange normalization |
| 4 | Durable publication recovery |
| 5 | Permission withdrawal and ordering |
| 6 | Backup identity and integrity |
| 7 | Backup retention and corruption recovery |
| 8 | Writer authority and database admission |
| 9 | Verified restore and handoff |
| 10 | Canonical quota accounting |
| 11 | Attempt-specific settlement and retry |
| 12 | Milestone capture ordering |
| 13 | Provenance and public contract v2 |
| 14 | Historical status |
| 15 | Integrated failure scenarios |
| 16 | Traffic and recovery measurements |
| 17 | Updated operating documentation |
| 18 | Final acceptance evidence and review handoff |

Combine adjacent commits only when separating them would leave an unnecessarily incoherent intermediate implementation.

Do not squash all corrections into one commit.

### Continuity after every section

Maintain an entry containing:

```markdown
## Hxx — Section title

Status
Implementation commit
Defects addressed
Acceptance rows affected
Files changed
Tests added
Commands executed
Observed results
Remaining failures
Known limitations
Next section
Exact next command
```

If interrupted, leave enough information for a new Sol session to resume without relying on the conversation.

The register must distinguish regressions deliberately awaiting later sections from unexpected new failures.

---

## 6. Correction-wide quality requirements

### Keep the implementation maintainable

- Reuse current architectural boundaries.
- Prefer small shared helpers over competing selection implementations.
- Avoid adding dependencies.
- Avoid adding database engines or external services.
- Avoid parallel publication systems.
- Avoid rewriting functioning operational collection code unnecessarily.
- Maintain clear separation between production business data and reference-hosting metadata.
- Keep private coordination records outside the public directory.
- Document lock ordering and crash recovery invariants.
- Use explicit controlled errors.
- Preserve existing CLI commands wherever their behavior is safe.
- Document intentional interface changes.

### Protect against repeating the same review cycle

Before marking any correction complete, answer these questions with executable evidence.

1. What happens when the process stops immediately before the operation?
2. What happens when it stops immediately after the irreversible local switch?
3. What happens when another process performs the same operation simultaneously?
4. What happens when the operation is replayed?
5. What happens when the clock moves backward?
6. What happens when prior metadata is missing or corrupt?
7. What happens when the associated permission is withdrawn?
8. What happens when the quota is exhausted?
9. What happens when an older value is unavailable?
10. Can a successful response refer to a resource that does not exist?

Apply the relevant questions to every subsystem. Document why a question is inapplicable if necessary.

---

## 7. Definition of completion

Sol may stop for independent review only when all the following conditions are satisfied.

- [ ] H15–H25 completed.
- [ ] P29–P43 individually reproduced and corrected.
- [ ] Permanent regression tests added.
- [ ] Original failure cases and adjacent boundaries pass.
- [ ] All F01–F36 scenarios evidenced.
- [ ] All K01–K20 combinations exercised.
- [ ] Public permission withdrawal survives process interruption.
- [ ] Quota limits survive concurrent reservations and equivalent timestamps.
- [ ] No successful restore can reference an unverified or missing database.
- [ ] Backup timestamps and generation identities are protected.
- [ ] Corrupted backups can be recovered safely.
- [ ] Retired writers remain fenced.
- [ ] Public observations preserve authoritative capture ordering.
- [ ] Historical reports exclude future information.
- [ ] Both supported publication contract versions validated.
- [ ] Existing historical schemas preserved.
- [ ] Actual 10-reader and 25-reader tests completed.
- [ ] Additional uncontrolled traffic simulated and measured.
- [ ] Recovery measurements derived from verified observations.
- [ ] Full available Conda suite passes.
- [ ] Five concurrency rounds pass.
- [ ] Strict Phase 3B acceptance guard passes.
- [ ] Repository diff checks pass.
- [ ] All 62 acceptance criteria individually reassessed.
- [ ] External eligibility gates remain pending.
- [ ] Continuity and independent review documentation completed.
- [ ] No unauthorized external or runtime changes.

If a genuine blocker prevents completion, finish all unaffected work first. Document the exact blocker, failed recovery attempts and remaining criteria.

Do not mark independent approval, Joy's acceptance or production readiness as granted.

---

# 8. Ready-to-use execution prompt for Sol

Copy the following prompt after switching models.

```text
Sol, implement Astra's complete Phase 4 corrective plan,
H15 through H25, from the preceding conversation.

This is a corrective implementation following Astra's independent
review of HEAD 01dc862, with reviewed source revision db7189d.

The existing implementation has 666 passing tests, but Astra
independently reproduced 15 defects, P29 through P43.

The objective is to resolve the underlying mechanisms and prevent
another corrective review cycle.

FIRST ACTIONS

1. Read the master roadmap, Phase 3B owner decisions, ML deferral,
   Phase 3D acceptance and review, Phase 4 specification, execution
   plan, architecture, publication contract, budget, operating guide,
   acceptance register, continuity and original review packet.

2. Preserve Astra's complete H15–H25 corrective plan in
   docs/roadmap/04-corrections.md.

3. Update the master roadmap, continuity and acceptance register
   to reflect independent review changes requested, P29–P43 and
   the new active execution order.

4. Commit planning documents separately before production edits.

5. Verify the existing phase-4-hosting branch and merged baseline
   98d5675. Preserve all existing commits and unrelated changes.

6. Establish the isolated Conda test baseline.

7. Reproduce all P29–P43 failures using permanent regression tests
   BEFORE beginning production corrections.

EXECUTION ORDER

H15 — Planning preservation and baseline.
H16 — Permanent reproduction of P29–P43.
H17 — Strict JSON validation and shared exchange normalization.
H18 — Crash-consistent publication, permissions and watermarks.
H19 — Backup identity, integrity, retention and corruption recovery.
H20 — Writer authority, verified restoration and handoff.
H21 — Canonical quota periods and attempt-specific accounting.
H22 — Milestone ordering, provenance and public contract v2.
H23 — Historical reporting and freshness.
H24 — Integrated failures, traffic and recovery rehearsals.
H25 — Full verification, acceptance and independent review packet.

Follow Astra's complete plan for the detailed implementation
requirements, interfaces, state transitions, migration behavior,
test matrices and completion conditions.

IMPLEMENTATION REQUIREMENTS

Correct the shared mechanisms. Do not implement narrow special
cases that pass only the original synthetic reproductions.

For every defect, inspect affected callers and dependent consumers.
Establish the invariant, implement it, exercise the original failure,
test adjacent boundary cases and demonstrate successful recovery.

Use genuine SQLite transactions, independent connections, real
subprocess termination, deterministic synchronization, controlled
clocks, temporary fictional roots and mocked HTTP.

Pay particular attention to interactions between permission changes
and interrupted publication, generation identity and recovery,
retention and corruption, accounting periods and retries, equal-time
capture ordering and historical cutoffs.

The authoritative operational database remains the source of truth.
The public reader must remain independently usable without database,
scraper or estimator access.

Preserve Joy's final decisions exactly.

The latest supplied observation wins. Equal observation times use
the stable stored capture sequence. Omitted fields retain their
previous provable value, timestamp and source. Zero, negative values
and decreases remain valid.

No conflict review, fabricated observations, backfill or permanent
intraday subscription history.

Preserve the daily calendar, existing eligible half-hour subscription
windows, financial refresh policy, NSE opening benchmark and confirmed
BSE-only exception.

Opening gain equals the applicable exchange opening price minus the
final issue price. Never substitute a closing price or band endpoint.

Keep forecasts and accuracy withheld.

Preserve existing historical records, legacy schemas, private
research and frozen historical decisions.

Keep the solution small and consistent with the current architecture.

WORKFLOW

Continue on phase-4-hosting.

Maintain separate logical commits.

Update continuity and acceptance evidence after EVERY section.

If interrupted, document the exact remaining work, implementation
commit, test failures and next command.

Continue through all authorized sections without asking for routine
confirmation or stopping at intermediate milestones.

Do not weaken existing tests to accommodate incorrect behavior.
Explain any intentionally changed assertion.

VERIFICATION

Run all P29–P43 regressions.

Exercise all F01–F36 original scenarios.

Execute K01–K20 as genuine combined failure scenarios.

Repeat concurrency, crash, quota, recovery and handoff selections
five times.

Run existing historical migration checks, the Phase 3D lifecycle
suite, Phase 3C reliability suite, tracking, ledger, owner decisions,
Streamlit AppTest and the full Conda pytest suite.

Run the strict Phase 3B acceptance guard and repository diff checks.

Measure actual static reads for 10 readers, 25 readers and the
additional 50-client viral exercise with at least 1,000 requests.

Verify the original ₹22 gain, corrected ₹23 gain and restored-copy
₹25 gain.

Measure healthy recovery and the 600-second fictional host-loss gap
from verified evidence.

Review all 62 Phase 4 acceptance criteria individually.
A passing suite alone does not establish acceptance.

Prepare docs/roadmap/04-corrections-review.md with exact revisions,
commands, counts, before-and-after evidence, measurements, migration
implications, limitations and remaining external gates.

BOUNDARIES

Keep operating costs at ₹0.

Keep ML training, EDA, inference and forecasts deferred.

Do not install packages.
Do not contact live IPO providers.
Do not use credentials.
Do not create accounts or provision infrastructure.
Do not access or modify user runtime data.
Do not change the UI.
Do not activate automation.
Do not push, raise a PR, merge or deploy.
Do not proceed to Phase 3D.2 or Phase 5.

STOP CONDITION

Stop for Astra's independent review only after the complete authorized
corrective implementation and verification are finished, or a genuine
unresolved blocker remains after all independent work is exhausted.

Your final response must include implementation commits, tested SHA,
P29–P43 status, all test results, acceptance status, measured traffic
and recovery results, migration implications and remaining limitations.

Do not mark Astra's independent approval, Joy's acceptance or
production readiness as granted.
```

---

## 9. Roadmap after corrections

| Milestone | Status |
|---|---|
| Phase 3D.1 | Accepted and merged |
| Phase 4 original implementation | Completed and independently reviewed |
| **Phase 4 H15–H25 corrections** | **Next authorized implementation assignment** |
| Astra independent review | Required after corrections |
| Joy's Phase 4 acceptance | Pending |
| Phase 4 PR and merge | Separate authorization |
| Phase 5A website planning and prototypes | Pending Phase 4 acceptance |
| Phase 5B–5C website implementation | Pending design approval |
| Phase 3D.2 real lifecycle | Separately deferred |
| Phase 6 release | Blocked by outstanding release gates |
| ML development | Deferred until joint review |

The goal of this corrective pass is to establish a dependable foundation for the website while preserving the existing product, the ₹0 operating requirement and your final data decisions.

No development work or repository changes have been performed during this planning turn.
