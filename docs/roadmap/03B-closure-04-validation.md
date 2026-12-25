# C13–C19 · Rehearsal and acceptance

Apply the [final collection decisions](03B-owner-decisions.md) to every fixture. Older evidence below is a baseline only.

C13. Build a scenario runner with fixed source and ingestion instants, separately stated expected results and a second independent IPO. Compare calendar, CLI, planner, observation runner, state projection, reports, confirmation, decision, evaluation, research, labels and Streamlit for the facts they share. For retained facts and frozen records assert prior results survive new out-of-cutoff evidence, reordered equivalent events, duplicates, changed offsets, restore and cosmetic revisions. Check that real amendments affect their dependent populations.

C14. Run the complete 96-case matrix. Cross unchanged, extended, shortened, extension then shortening, reversion, suspension/resumption, withdrawal, partial calendar, identity alternation, existing mapping, automatic confirmation update and settlement correction with final-only, per-event, hourly, daily, restart, duplicate, restore and failure/retry. Reuse genuine fixture observation, decision and forecast times. Restore into a separate DB and apply a later amendment. Compare canonical IDs, revisions, actual milestones, carried-field provenance, transitions, frozen hashes, outcomes, quality for identical receipt histories, eligibility and export. Ignore only physical IDs, invocation time and execution-dependent attempts.

C15. Use original SQL and historical writer-compatible fixtures from `8d30ecb`, `4bf30b2`, `6d2f6cd`, `d9dece9`, `ee2c24e` and `e62e49d`. Cover empty, partial, alias with and without IPO row, cycle, legacy baseline, stale projection, reinstatement, incomplete provenance, immutable forecast, conflicting confirmation, alias outcome and WAL fixtures. Upgrade twice, inspect integrity and foreign keys, compare keys and payload hashes, restore independently, upgrade and amend. Inject rollback and retry across migration, baseline, acceptance, resolution, projection, decision and correction boundaries. Preserve original rows and report preexisting anomalies.

C16. Rehearse April 6, 8 and 9 sessions, April 7 holiday, April 10 listing. Include outage, retry, unobserved interval without backfill, unexpected supplied number, partial and equivalent refresh, alias, ₹100 frozen terms and later ₹103 revision, ₹98 issue price, ₹120 NSE and ₹122 BSE opening, correction, restart and restore. Expect four distinct checkpoints, ₹22 gain and unchanged frozen bytes. Test with zero model calls under observation-only and a separate deterministic synthetic forecast. Verify populated WAL snapshots for dry run, quality, current identity and calendar display, evaluation and export, including overwrite refusal and unchanged logical and physical data. Exercise Streamlit amendments and freshness indicators, cache, same names and offline analysis.

C17. Measure planner, reporting, reconciliation and SQL counts for 10, 100 and 500 synthetic IPOs. Index and batch reads. Avoid per-IPO full scans and quadratic query counts. Record elapsed time and storage. Repeated read-only views create no projection writes.

C18. Run the focused calendar, parser, tracking, availability, outcome, rehearsal and UI tests, then the full Conda suite. Validate the acceptance register, test collection, 96 named cells and active links. Run Git diff checks against `e62e49d` and `d9dece9`. Record exact tested revision and commands, migrations, limitations and handoff status.

C19. Reconcile guides, migration/backup/rollback instructions and roadmap to verified behavior. Preserve past reviews. Owner approval and independent review remain separate. Live production reliability is Phase 3C, the real source lifecycle Phase 3D, and hosting and publication have later gates. Keep ML deferred.

## Historical local measurements

An isolated in-memory workload with a documented schedule and one synthetic reading per IPO produced the following measurements. The second reconciliation ran in 0.004, 0.041 and 0.221 seconds respectively. These numbers describe this workload and local machine.

| IPOs | Planner SQL / seconds | Coverage SQL / seconds | Reconcile SQL / seconds | SQLite bytes |
| --- | --- | --- | --- | --- |
| 10 | 701 / 0.004 | 316 / 0.003 | 278 / 0.004 | 311296 |
| 100 | 6911 / 0.041 | 3106 / 0.028 | 2708 / 0.042 | 946176 |
| 500 | 34511 / 0.239 | 15506 / 0.175 | 13508 / 0.219 | 3706880 |

The permanent query-count regression checks scaling and repeat read-only behavior. Evidence for the complete adversarial mix and all acceptance requirements remains tracked in the register.


## Final local measurements

The revised code passed the query-count regression on temporary in-memory databases. The table uses the first invocation of each operation. Timings come from a separate run of the same fixture.

| IPOs | Planner statements / seconds | Coverage statements / seconds | Reconciliation statements / seconds | SQLite bytes after reconciliation |
| --- | --- | --- | --- | --- |
| 10 | 555 / 0.00266 | 424 / 0.00194 | 306 / 0.00182 | 319488 |
| 100 | 5505 / 0.02430 | 4204 / 0.01858 | 3006 / 0.01751 | 466944 |
| 500 | 27505 / 0.15309 | 21004 / 0.11765 | 15006 / 0.10084 | 1077248 |

These are local synthetic measurements. Production storage growth and source retrieval latency need live operating evidence.
