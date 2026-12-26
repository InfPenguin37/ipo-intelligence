# Phase 3 continuity

PR #3 merged at `203afe6`. For the next milestone use [3C continuity](03C-continuity.md). Everything below is the 3A–3B record. Earlier resume instructions have expired.

## Active checkpoint · structural closure

The independent review of `6da6a61` requested changes. Three local commits address its four findings. The revised code at `1fcc83c` passed 321 Conda tests in 16.08 seconds, including all 96 replay cases. Astra signed off at `b80aa2e` on 26 December 2026. Joy authorized the merge of [PR #3](https://github.com/InfPenguin37/ipo-intelligence/pull/3). The independent rerun passed all 321 tests in 18.86 seconds and the strict acceptance check. In-memory checks covered alternating financial sources, a four-field JSON submission, delayed exchange observations and partial prices in reverse order. The final result was ₹22 per share from a ₹98 issue and ₹120 NSE opening.

- `694a138` stores partial outcome receipts in collection evidence and selects each price by observation time. The regression imports a later opening followed by an older one, across a restart after the issue price arrived. The gain remains ₹22.
- `a357fe4` replays financial receipts with their original statement data. Repeating A’s ₹500 crore after B’s ₹600 crore restores A’s figure and date. The additive variants table preserves different statements captured at the same instant.
- `1fcc83c` combines fields from one source observation in quality reports. All four categories imported through JSON match the CSV result. A later partial receipt starts a fresh field list.

The final owner rules are accepted. See the [acceptance register](03B-acceptance.md) and the [final collection decisions](03B-owner-decisions.md). Keep forecasts withheld and stop before Phase 3C. Current evidence is offline and synthetic.

- C01–C05 and C10 — Source updates apply by dated receipt. Accepted offer IDs, legacy mappings and original data remain. Dates and values update automatically. Partial calendars apply supplied fields while retaining other offers. Separate subscription receipt metadata from current values. Keep documented milestones and retire new intraday snapshot retention. Track compatible financial statement periods and use receipts for repeated partial figures.
- C06–C09 — Keep forecast eligibility and frozen evidence separate from current source facts. Removal of collection coverage accounting does not change the forecast denominators. Outcomes use the exchange benchmark with later sourced revisions. A zero issue price leaves the percentage undefined.
- C11 — Share actual activity reporting across the runner, dry run and CLI. Streamlit marks carried fields with their original receipt and source. No missed-window projections or backfill. Legacy review rows remain inspectable.
- C12 — CSV and JSON apply values through the same atomic evidence batch. The JSON import isolates offer terms from milestones and accepts documented opening and close milestones. Decode errors roll back proposed writes. Keep exact retries idempotent.
- C13–C17 — All 96 replay cells pass with an independent IPO and actual-only quality comparisons. Original-schema tests upgrade and restore separate copies. The April rehearsal restores a copy, applies a later outcome and compares frozen bytes. The populated WAL checks protect the original file. See the register for evidence and any open criteria.
- C18–C19 — The pre-review Conda suite passed 315 tests in 16.31 seconds at `6da6a61`. Strict register validation passed with zero open implementation criteria. See A34 and A35 for subsequent approval. Existing tests asserting retired queue and missed-slot behavior were replaced or retired. Prior test versions remain at `e2ae992`. Operating guides describe the schema additions, actual receipts and rollback.

The final run used the existing environment from the repository root.

```bash
export PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
/Users/joy/miniconda3/envs/ipo-intel/bin/python -m pytest -q --tb=short
/Users/joy/miniconda3/envs/ipo-intel/bin/python scripts/check_3b_acceptance.py
/Users/joy/miniconda3/envs/ipo-intel/bin/python scripts/check_3b_acceptance.py --require-closure
git diff --check e62e49d
git diff --check d9dece9
```

The implementation and regression commits are `6268b32`, `dc65274` and the following acceptance commit. No live source test was run. Automatic exchange outcome collection and unsourced opening and final subscription milestones remain unavailable. Historical intraday values that were never stored or are displaced in the bounded live projection cannot be reconstructed. Existing research eligibility retains its original input contract.

## Historical checkpoint before owner decisions

Section 3 C10–C12 is implemented locally through `125c3e9`. The full Conda suite passed 331 tests in 17.35 seconds. Six criteria have local verification. A55 has entry-point parity evidence and remains open for historical missed demand. The quality report shows due but unattempted financial work and calendar freshness at the selected cutoff. It does not reconstruct every earlier unattempted calendar or financial window. Use the existing dated calendar and identity history when extending this under C11/C13. Keep the opportunity denominator separate from raw observations and activity.

The normal acceptance checker passes. The strict checker still reports 13 outstanding implementation criteria. Keep the branch local, keep forecasts withheld and leave ML deferred. C13–C17 remains the next validation section after any necessary follow-through on A55. Do not advance to Phase 3C until closure, independent review and owner acceptance.

## Historical checkpoints · Section 3

Section 3 verification — invalid core financial values no longer satisfy collection completeness and are counted separately from missing fields. Full Conda suite passed 331 tests in 17.35s. Six targeted criteria have local evidence. A55 has shared entry-point evidence for the selected window and remains open for reconstruction of unattempted historical calendar and financial demand.

C12 after `1a12cd3` — CSV and JSON share transaction and confirmation validation. Mixed batches report original rows, classify stored and tentative duplicates separately, and preserve only conflicts reproducible against committed evidence. A matched correction resolves a dated review entry while retaining the original event. Injected failures during reconciliation and review persistence rolled back and retried. Full Conda suite passed 330 tests in 16.85s.

C11 after `f00805d` — shared quality counts wholly missed verified slots, separates invalid fields and tracks per-field receipt times. Planner demand surfaces unattempted financial work and the last complete calendar deadline. CLI activity, opportunity, dry run and runner paths use the same quality calculation. Focused tests covered six of ten slots, missed fields, timestamps and freshness. Next C12 mixed import failures and review resolution.

Section 3 C10 — planner and calendar refresh share the 07:00 IST deadline and preserve an in-window complete refresh through later partial results. Financial demand distinguishes accepted material terms from missing fields and cosmetic revisions. Added two regressions. Full suite passed 323 tests. Next C11 quality reporting.

## Historical handoff · Section 2

**Section 2 completed locally through `465f19b` on `review/phase-2-handoff`.** Twelve eligibility and accounting criteria have local evidence in the [acceptance register](03B-acceptance.md). No independent sign-off, PR update, merge or activation. ML remains deferred. No real training data or models were used. See the [operating notes](../FORECAST_HISTORY.md) for the additive evidence table and coverage definitions.

**Next for Sol after owner authorization is Section 3, [C10–C12 collection quality and imports](03B-closure-03-quality.md).** Read the [master roadmap](README.md) and [closure order](03B-closure.md). Seven primary criteria remain in this section, A18, A19, A21–A24 and A55. Start with tests for entirely missed slots in the summary, per-field observation time, unattempted financial opportunities and calendar freshness. Then handle mixed CSV/JSON batches, rollback, deduplicated conflicts and closing the matching review after correction. Use separate commits and update this file after each section. Recheck the register before C13–C17 validation and recovery, followed by C18–C19 documentation and evidence. Stop for A34 and A35 before 3C.

Use the existing ipo-intel Conda environment with `PYTHONPATH=src`, `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`. The offline `python -m pytest -q --tb=short` run passed 321 tests in 16.84s. Run `python scripts/check_3b_acceptance.py` and repeat with `--require-closure`. The strict check remains blocked on 19 criteria. All tests used isolated synthetic fixtures. The rates below are test expectations, not model performance.

## Historical checkpoints · Section 2

Final C07 parity check after `3d641e7` — the recording path incorrectly returned Already recorded for a mismatched model, contract or a forecast inside a suspension. Those three red tests pass after using the same forecast validation and eligible portions across issuance, coverage and evaluation. Seven archive cases preserve payloads. Full suite passed 321 tests in 16.84s.

C09 after `f0d7502` — five failures reproduced, including an alias label lost from research and incorrect cached gains accepted in evaluation. Outcome selection now verifies primary prices and exchange and preserves original source and decision IDs. Tests cover positive, negative and flat openings, missing NSE, BSE-only, same name/day, alias conflicts, corrections and unchanged stored bytes. Full suite passed 313 tests in 15.69s followed by seven targeted passes including same-name isolation. Next run final parity checks and record the Section 2 register.

C08 after `1fc3c54` — independently dated artifact eligibility is tied to opportunity revision and decision ID. Synthetic E/D/M/F/S of 10/8/6/4/3 yielded 80%, 40%, 66.67%, 75%. Two artifacts count once per IPO. Expired or malformed inventory blocks issuance. The full suite passed 308 tests in 16.09s. Follow-up checks passed for five eligible with no issuance and UI invalidation after schedule, identity and settlement changes. Production artifact inventory remains unconfigured. Next C09 canonical labels and settlement validation.

C07 after `e24484a` — nine failing negative cases corrected. Shared frozen-decision validation checks the actual source schedule, selected evidence, event, IDs, version, cutoff, digest and eligible intervals. Invalid payloads remain archived and cannot be reused. The availability boundary matrix passed. Full offline suite passed 302 tests in 15.47s. Next C08 independent artifact cohorts and semantic cache tests.

Section 2 C06 from `e55af58` — transition evidence now links prior and replacement events, revisions, source references and processing time. Linked corrections restore disputed completed intervals. Coverage exposes segmented windows. Three focused failures reproduced and corrected. Full Conda suite passed 286 tests in 15.30s including replay comparisons of the new evidence. Next C07, frozen decision and forecast validation. Keep ML deferred.

## Historical handoff · Section 1

**Section 1 reviewed locally through `aa19dc3`** on `review/phase-2-handoff`. Nine state and collection criteria now have local verification in the [register](03B-acceptance.md). The full offline suite passed 283 tests in 14.82 seconds. No live verification, publishing, merge or independent acceptance. Keep ML deferred and stay in Phase 3B.

**Resume with C06–C09, eligibility and accounting**, following the [closure order](03B-closure.md). Start with opportunity provenance and reinstatement, then frozen decision validation, denominator checks and canonical labels. The remaining groups are C10–C12 collection quality and imports, C13–C17 combined validation and recovery, then C18–C19 final evidence. Recheck the register at each handoff. Section numbering in chat is descriptive. The C numbers and register control dependencies.

Reproduce with the existing `ipo-intel` Conda environment, `PYTHONPATH=src`, `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`. Run `python -m pytest -q --tb=short`, `python scripts/check_3b_acceptance.py`, then add `--require-closure`. The strict check still blocks on 31 criteria. A34 and A35 remain separate review and owner decisions.

See [source coverage](../SOURCE_COVERAGE.md) for the two additive tables, expected behavior and operational limitations. Existing records were not rewritten. The earlier dated checkpoints below describe intermediate results only.

## Historical checkpoints · Section 1

Following `2693953`, A17 — the legacy inventory regression failed with a later history row and forecast counted before their timestamps. Explicit cutoffs now exclude undated and later records. The undated inventory still reports archived records. Synthetic fixtures only. Full Conda suite passed 283 tests in 14.82s.

After `60de564`, A03/A17/A51 — exact offset-aware cutoffs for financial, calendar and settlement history, read compatibility before the hold table exists, and cutoff-specific issuer details. Three red tests passed after correction. All six original schema fixtures passed baseline interruption, retry, amendment and repeated reopen checks. Full Conda suite passed 282 tests in 14.98s.

Following `742db56`, one shared review guard now pauses collection, checkpoints, planning and settlement for the affected identity while a second IPO continues. A simulated amendment during collection also rejects a now-late subscription. All 273 tests passed in 14.78s. Verify historical schema compatibility and record evidence before handoff.

After `3109628`, A54 — six red cases now pass. Before and after provider requests the runner validates identity, current source and eligible interval. Direct subscription collection now honors documented closes. Interactive provider calls discard results on selection changes. Full Conda suite passed 271 tests in 14.90s. Next check review consistency across planner, UI, evidence and settlement.

After `ae80f5a`, A03/A17/A48/A51 — three failures reproduced. Planning now normalizes dated attempts and uses accepted discovery, checkpoint inputs filter aliases by cutoff, earlier stored baselines survive partial observations, and settlement visibility follows verification time. All 265 tests passed in 15.24s. Next validate detail requests at dispatch and receipt.

After `beffd79`, A02/A42 — preserve each annual response, failed scope and fallback in `calendar_sources`. New partial names are provisional, outside IPO records and actions. Streamlit, CLI refresh and dry-run quality expose them. Three red tests passed after changes. Added adjacent-year outage and Streamlit checks. Full Conda suite passed 262 tests in 14.12s. Next cover time boundaries and receipt validation.

Section 1 from `b9c0008` — A06–A07. Three failures reproduced before corrections. Identity approval now preserves a conflicting alias calendar in `alias_calendar_holds` and opens a separate dated review. The mapping audit retains prior edges. Tests cover both calendar decisions, a repeated approval, injected rollback and retry. The suite initially passed 256 with the April rehearsal failing on its placeholder URL. The corrected synthetic URL passed the focused rehearsal. Next cover provisional sources, cutoff consistency and collection timing.

Prior handoff at `0d5de44`. All six R20–R25 regressions failed at `7f0e832` and passed after correction. No schema migration or data rewrite. Previously overwritten dates without recoverable evidence cannot be reconstructed automatically. No live verification or independent sign-off. Resume with open C03–C05 cases including legacy shapes, conflicting evidence already present at identity approval, and timing changes during fetch. Continue in [closure order](03B-closure.md). Keep ML and 3C gated. The older checkpoints below describe intermediate results.

Reproduce with the ipo-intel Conda environment and `PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` exported. Run `python -m pytest -q --tb=short`, `python scripts/check_3b_acceptance.py` and the same checker with `--require-closure`. The strict check remains blocked by 40 outstanding criteria.

R20–R24 in `230dc7c` from `7f0e832` covers canonical alias comparisons, missing listing dates with preserved evidence authority, visible unresolved disputes, first-time resolution and historical visibility. All five reproduced failures now pass, plus reverse-alias and legacy checks. Full offline Conda suite passed 250 tests in 13.57 seconds. The wider closure register stays open.

R25 in `149f19f` moves the live guard into collection. Duplicate names need a selected issue and a validated direct URL. Stale selections are checked again. Unresolved names without any accepted row are also protected. The 23 focused checks and all 252 tests passed. No live requests were made. A subsequent Streamlit test checked the original listing date, warning, empty refresh and explicit resolution to a new date. The full suite passed 253 tests in 13.42 seconds.

Baseline at `e62e49d` passed 124 tests in 6.48 seconds. Six focused regressions failed on the baseline and pass with the first state changes. Full suite passed 130 tests in 6.62 seconds. Starting checkout was `e62e49d` on `review/phase-2-handoff`. Use the [closure plan](03B-closure.md) and [acceptance register](03B-acceptance.md). Start with C01–C05. Use disposable data and the existing Conda environment. Phase 3C and ML remain gated.

- C02–C04 first state slice is `97347b0`. Six passing regressions cover partial identity promotion, known provider URL conflict, original discovery, legacy alias without an IPO row, future partial financial evidence and duplicate parser rows.
- C04–C05 added a dated calendar review and resolution workflow, shared as-of tracking, planner and collection safeguards, and canonical Streamlit selection. Full suite passed 131 tests in 6.63 seconds. The state foundation still needs field-specific legacy corroboration, full visibility and historical lifecycle parity, and broader migration and UI evidence.

- C04–C05 integration commit is `478bb69`.
- C07/C09/C12 added shared opportunity membership to decision selection, alias-settlement conflict handling with immutable correction links, and atomic confirmation/evidence reconciliation. The equivalent-refresh fixture now checks frozen decision, evaluation and coverage together. Full validation and artifact denominators remain open.

- C07/C09/C12 slice is `cb0e411`. Full suite passed 134 tests.
- C08/C14/C15 in the current validation slice adds independently recorded artifact eligibility, 96 parametrized replay cases, and source SQL upgrade/restore fixtures for six historical revisions. The replay suite passed all 96 tests, and the upgrade/rehearsal module passed 18 tests. Validation commit is `229c57c`. Real artifact inventory remains unconfigured.

- Commit `ce26653` adds point-in-time legacy listing corroboration, retrospective subscription disputes, historical identity cycle review, research eligibility, same-name Streamlit regression, query-scaling measurements and the acceptance checker. Full suite passed 242 tests in 14.14 seconds. The normal register check passes.
- The current quality slice accounts for missing core financial fields after a failed retrieval, retains the date of the prior trusted value and orders raw alias readings by canonical observation time. Verified subscription field counts combine eligible readings from the selected provider. The full Conda suite passed 243 tests in 13.75 seconds after the date-bucket refinement.
- Resume with the unfinished acceptance rows. Prioritize C03–C04 identity and calendar state around reopened conflicts and real legacy shapes, C06 transition evidence and dispute resolution, C11 complete financial and field freshness, C12 the remaining mixed-bundle and rollback cases, and broad parity and failure injection. The 96 replay cases cover the documented core outputs. They do not replace the wider consumer and recovery checks. This handoff remains in progress.

## Historical handoff · independent review of corrective pass 3

Sol started from `ee2c24e` on `review/phase-2-handoff`. The tracked remote remains at `d9dece9`. Follow the [pass 3 checklist](03B-corrections-3.md) and [review record](03B-review-3.md).

- 3B.19. Recorded 115 passing baseline tests in 6.09 seconds and independent reproductions. Next section is 3B.20.
- 3B.20. Shared accepted calendar history preserves the last complete listing date and checkpoint across a partial refresh. All 116 tests passed. Next is 3B.21.
- 3B.21. R02 and R03 pass. The focused tracking and rehearsal suite passed 42 tests. Prior automatic mappings and legacy reciprocal queues still need migration review. Next is 3B.22.
- 3B.22. R04 is excluded with a reason. Coverage, evaluation and recording share forecast validation. Artifact issuance denominators remain undefined until dated eligibility can be proven. The synthetic evaluation test now supplies its historical cutoff. Next is 3B.23.
- 3B.23. Opportunity transitions record evidence time and replacement/removal/reinstatement reason. Clean and incremental shortening produce identical transition history. Focused suite passed 43 tests. Retrospective completed-window dispute classification is still open. Next is 3B.24.
- 3B.24. Historical anomaly inputs now respect the cutoff, provider attribution follows stored evidence, and resolved identities leave the pending queue. Broader financial freshness and disputed-window metrics remain open. Next is 3B.25.
- 3B.25. Both import routes collect row-level validation failures and roll back accepted changes with deduplicated review evidence. The full suite passed 120 tests. Next is 3B.26.
- 3B.26. Shortened schedules matched across incremental, hourly, duplicate-import and restored runs. The WAL fixture now exercises read-only evaluation. The upgrade fixture removes the new authority and transition tables to test additive initialization. A legacy automatic merge between different provider IDs now requires review. Full suite passed 124 tests. Next is 3B.27. The full cross-product replay matrix remains open.
- 3B.27. Operating guidance and the review record are updated. The next milestone is independent review of the four fixes and remaining acceptance items. The branch is local.
- Environment. Run `PYTHONPATH=src OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 /Users/joy/miniconda3/envs/ipo-intel/bin/python -m pytest -q --tb=short`.
- ML and Phase 3C remain deferred. Use disposable data.

## Historical handoff · corrective pass 2

Joy authorized GPT-6.2 Sol to implement corrective pass 2. The local branch `review/phase-2-handoff` tracks `origin/phase-3a-3b-observations`. The last verified remote PR #3 head is `d9dece9` and main is `4bf30b2`. [ML](02-ml-deferred.md) remains deferred.

| Section | Local commit and evidence |
| --- | --- |
| 3B.10 | `469c90e`. Incremental and clean replay agree on four slots and one final. |
| 3B.11 | `7f6386c`. A prior forecast is preserved after an extension and cannot fulfill the replacement. |
| 3B.12 | `418a7ff`. Immediate future-artifact regression and strict version validation. |
| 3B.13 | `8427d1a`. Fallback-to-provider review and alias resolution preserve both source observations. |
| 3B.14 | `2c28f65`. Dec 24 event and later decision activity use their respective IST dates. |
| 3B.15 | `5ffe207`. Both confirmation routes reject conflicts and accept an explicit reasoned correction. |
| 3B.16 | `715df43`. Field-level missing counts include fully missed slots. |
| 3B.17 | `5694514`. April lifecycle, stale projections, atomic rollback, revised-slot readings, WAL read-only checks and disposable upgrades. |
| 3B.18 | Review handoff and operating docs in the current local commit. |

**Next action is independent review.** Review `git diff d9dece9..HEAD` and use the [acceptance record](03B-review-2.md) to distinguish verified cases and remaining gaps. The focused suite passed 74 tests. The full Conda suite passed 115 tests in 5.84 seconds. For recovery, run `python -m pytest -q tests/test_tracking.py tests/test_observation_rehearsal.py --tb=short` with the shared environment exports. Phase 3C awaits acceptance and separate authorization.

## Historical pass 1

| Section | Progress | Commit and evidence |
| --- | --- | --- |
| 3B.1 | Frozen inputs and forecast provenance | `7657c2b`, 15 focused tests |
| 3B.2 | Chronology and v2 evidence | `c9d1ca0`, 89 full-suite tests |
| 3B.3 | Inactive issue lifecycle | `b517501`, 90 full-suite tests |
| 3B.4 | Applicable windows and financial refresh | `25e5208`, 14 tracking tests |
| 3B.5 | Opportunity coverage and read-only CLI | `6c9c762`, 15 tracking tests |
| 3B.6 | Source quality and cross-day anomalies | `2e7fa74`, 92 full-suite tests |
| 3B.7 | Simulation and migrations | `212be52`, 101 full-suite tests and 60 focused tests |
| 3B.8 | Documentation and handoff | `d9dece9`, [review record](03B-review.md) |

## Historical PR #3 implementation before corrections

| Work | State |
| --- | --- |
| Shared checkpoint rules and dated evidence | Implemented and checked on the four parity cases |
| Due-job planner, replay and quality report | Local runner tested with an outage, retry and disable switch |
| Collection-to-research export and source validation | Synthetic lifecycle passed. Live calendar, financials and raw subscriptions probed |
| Full regression and owner review | 87 tests passed. Live verified outcome cycle and independent source checks remain open |

## Current reference cycle for isolated use

Use a disposable database with a known synthetic issue, a matching reviewed bundle and unique output paths. Live collection requires separate authorization. With scrapers disabled the runner does no collection.

```bash
conda activate ipo-intel
export PYTHONPATH="$PWD/src"
python -m ipo_intel.cli observe --dry-run
python -m ipo_intel.cli observation-quality
python -m ipo_intel.cli import-observation-evidence reviewed-evidence.json
python -m ipo_intel.cli observe
python -m ipo_intel.cli export-observation-evidence phase3-evidence.json
python -m ipo_intel.feature_availability --evidence phase3-evidence.json --output phase3-candidates.json
python -m pytest -q --tb=short
```

The dry run and export take a read-only SQLite backup into memory. The normal runner writes only to the configured database and requests calendar, financials and subscription observations when due. It runs once and needs an awake host and network for live requests. Set `IPO_ENABLE_SCRAPERS=0` to stop live work. Existing observations remain readable. Keep evidence and exports local. The exporter refuses to overwrite an existing output file.

Evidence exports use schema version 2. Legacy research data without ingestion time is reported separately. The optional reviewed evidence import bundle has `schema_version: 1`, a `schedules` array and an `observations` array. Use the actual stored `issue_id`, a traceable source and revision, and offset-aware publication and observation times on every row. A schedule also needs `bid_open` and an ordered `session_closes` array. Use amended dates and exchange notices to establish the actual sessions. For offer observations use `feature`, `value` and `basis`; size in crore uses `offer_terms`, an independent band high in rupees uses `published_upper_band`, and OFS fraction uses `offer_terms`. The [forecast guide](../FORECAST_HISTORY.md#record-a-forecast) shows CSV confirmation columns. Reviewed subscription observations can also use `confirmed_subscription` with a matching `checkpoint` and offset-aware `session_close` in the bundle. A future publication or observation timestamp is rejected. Ingestion time is recorded automatically. A revision ingested after a frozen decision cannot change that decision's feature inputs.

## Source status and remaining work

| Source or path | Data and units | Evidence and run status |
| --- | --- | --- |
| Chittorgarh structured calendar and issuer details | Mainboard dates, issue size in crore, reported band in rupees, supported financial and valuation fields | Read-only probe returned six calendar issues and 12 financial fields for Krishna Buildspace. Fetches honor source controls. Retain raw source observations for local use. Automated redistribution and publication timestamps are unverified. |
| Chittorgarh linked subscription page | Total, QIB, NII and retail in multiples | All four fields parsed for Krishna Buildspace. No verified publication time or close flag. Keep these as raw readings and confirm separately. |
| Exchange notices and offer filings | Actual session schedule and independent offer terms | Operator supplies dated records and checks their applicability. [SEBI public issues](https://www.sebi.gov.in/filings/public-issues.html) |
| Exchange open and final issue price | Rupees per share, NSE unless BSE-only | Use the existing manual CSV with exchange evidence. The official NSE samples in the Phase 2 review passed. BSE daily evidence for the sampled issue remains unresolved. No automatic outcome path is enabled. |
| Market indicators | Dated level or return | Planner reports this job skipped. A timestamped feed and redistribution basis still need validation. |

The synthetic replay verifies a missed window, a failed refresh and a retry, a post-close confirmation, the settled opening gain and a subsequent feature correction. It produces one final-subscription candidate and zero predictions. A partial calendar retains the previous full issue and its freshness while preserving the newer raw observation. The dry run against the existing database left its checksum unchanged. The live probe verifies access and parsing only. A full live cycle, exact publish lag, source rights for publication, complete historical corroboration and production recovery testing remain open. Keep Phase 3C–3D pending.
