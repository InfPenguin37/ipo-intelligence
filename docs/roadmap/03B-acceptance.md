# Phase 3B acceptance register

Statuses are PENDING, IN_PROGRESS, IMPLEMENTED, VERIFIED, FAILED, BLOCKED or DEFERRED_BY_OWNER. Record expected and actual results, tests, commit and blocker before verification. A34 and A35 are reviewer and owner decisions.

| ID | Required result | Section | Status | Evidence and actual result | Commit / blocker |
| --- | --- | --- | --- | --- | --- |
| A01 | Full refresh survives partial | 04 | PENDING | — | — |
| A02 | Provisional discovery is distinct | 02–04 | IMPLEMENTED | Cold-start display still requires parity. `tests/test_tracking.py::test_partial_discovery_cannot_establish_duplicate_identity` | 229c57c |
| A03 | Historical calendar respects cutoff | 04 | IMPLEMENTED | Full legacy corroboration and historical visibility outstanding. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | 229c57c |
| A04 | Alternating identities remain canonical | 03 | PENDING | — | — |
| A05 | Provider conflicts require review | 03 | PENDING | — | — |
| A06 | Mapping history is auditable | 03,15 | PENDING | — | — |
| A07 | Resolution is atomic and idempotent | 03 | IMPLEMENTED | Legacy mapping resolved with original rows preserved. `tests/test_tracking.py::test_legacy_alias_without_ipo_row_can_be_resolved` | 229c57c |
| A08 | Unverified forecasts excluded | 07 | VERIFIED | Legacy prediction remains stored and accuracy is empty. `tests/test_tracking.py::test_unverified_forecast_is_preserved_outside_accuracy` | Closure verification commit |
| A09 | Applicability agrees across consumers | 07 | IMPLEMENTED | Full parity inventory outstanding. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | 229c57c |
| A10 | Trusted artifact timing | 07–08 | PENDING | — | — |
| A11 | Revised checkpoint excludes prior forecast | 06–07 | PENDING | — | — |
| A12 | Immutable forecast bytes | 07,15 | PENDING | — | — |
| A13 | Supersession provenance | 06 | PENDING | — | — |
| A14 | Reinstatement | 06 | PENDING | — | — |
| A15 | Completed dispute audit | 06 | IMPLEMENTED | Explicit correction excludes two completed slots and preserves prior report; all dispute-resolution and replacement links remain open. `tests/test_tracking.py::test_retrospective_schedule_dispute_preserves_previous_as_of` | Closure verification commit |
| A16 | Eligible interval portions | 06 | PENDING | — | — |
| A17 | No future evidence in reports | 04,11 | IMPLEMENTED | Temporal transformations across all consumers outstanding. `tests/test_tracking.py::test_future_partial_calendar_cannot_change_financial_window` | 229c57c |
| A18 | Field counts reconcile | 11 | PENDING | — | — |
| A19 | Financial and calendar freshness | 10 | IMPLEMENTED | Field-level financial freshness outstanding. `tests/test_tracking.py::test_future_partial_calendar_cannot_change_financial_window` | 229c57c |
| A20 | Undefined metrics are null | 08,11 | PENDING | — | — |
| A21 | CSV and JSON parity | 12 | PENDING | — | — |
| A22 | Every batch row validated | 12 | PENDING | — | — |
| A23 | Batch atomicity | 12 | IMPLEMENTED | Injected projection failure rolled back both routes; broader migration and conflict-persistence injection remains open. `tests/test_tracking.py::test_confirmation_and_reconciliation_roll_back_together` | Closure verification commit |
| A24 | Deduplicated review events | 12 | PENDING | — | — |
| A25 | Replay strategies agree | 14 | IMPLEMENTED | Current replay comparison covers coverage, transitions, export and identity; full consumer projection still open. `tests/test_tracking.py::test_observation_replay_matrix` | 229c57c |
| A26 | Historical schema upgrades | 15 | IMPLEMENTED | Original schema tests pass; full fixture matrix and injected failures open. `tests/test_observation_rehearsal.py::test_original_schema_restart_and_independent_restore` | 229c57c |
| A27 | Independent restore | 15 | IMPLEMENTED | Restored copies agree for tested originals; wider migration matrix open. `tests/test_observation_rehearsal.py::test_original_schema_restart_and_independent_restore` | 229c57c |
| A28 | Read-only source preservation | 16 | PENDING | — | — |
| A29 | Synthetic lifecycle | 16 | PENDING | — | — |
| A30 | Open benchmark and gain | 09,16 | PENDING | — | — |
| A31 | Full suite | 18 | PENDING | — | — |
| A32 | Operating documentation accurate | 19 | PENDING | — | — |
| A33 | Restrictions respected | 19 | PENDING | — | — |
| A34 | Astra independent review | Astra | PENDING | — | — |
| A35 | Joy owner acceptance and merge | Joy | PENDING | — | — |
| A36 | Partial identity promotion revalidates | 03 | VERIFIED | One canonical offer after partial and complete transitions. `tests/test_tracking.py::test_partial_discovery_cannot_establish_duplicate_identity` | 229c57c |
| A37 | Known URL contradiction guarded | 03 | VERIFIED | Trusted URL retained and conflict flagged. `tests/test_tracking.py::test_known_identity_keeps_trusted_url_on_conflict` | 229c57c |
| A38 | Equivalent refresh preserves opportunity | 04,07 | VERIFIED | Decision export, evaluation and coverage all retain one applicable record. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | 229c57c |
| A39 | Missing alias-row legacy mapping review | 03,15 | VERIFIED | No fictitious IPO inserted. `tests/test_tracking.py::test_legacy_alias_without_ipo_row_can_be_resolved` | 229c57c |
| A40 | Same-time conflict parity | 04 | VERIFIED | Trusted display, pending review, excluded denominator; history stays dated. `tests/test_tracking.py::test_simultaneous_calendar_conflict_keeps_trusted_state_until_review` | 229c57c |
| A41 | Parser retains conflicting rows | 02 | VERIFIED | Both contradictory dates survive both row orders. `tests/test_calendar.py::test_parser_preserves_conflicting_duplicate_rows` | 229c57c |
| A42 | Cross-year precedence stable | 02 | PENDING | — | — |
| A43 | Future partial rows cannot affect financials | 10 | VERIFIED | Future partial rows leave earlier financial need unchanged. `tests/test_tracking.py::test_future_partial_calendar_cannot_change_financial_window` | 229c57c |
| A44 | Duplicate names selectable | 05 | VERIFIED | Two names with distinct IDs are selectable. `tests/test_pipeline_cli_app.py::test_streamlit_selects_distinct_same_name_ipos` | Closure verification commit |
| A45 | Semantic performance cache | 08 | IMPLEMENTED | UI cache key updated; end-to-end invalidation coverage open. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | 229c57c |
| A46 | Research eligibility parity | 09 | VERIFIED | Operational inventory excludes missing frozen provenance. `tests/test_feature_availability.py::test_inventory_separates_unverified_history_and_manual_predictions` | Closure verification commit |
| A47 | Canonical operational labels | 09 | PENDING | — | — |
| A48 | Historical planning excludes future attempts | 04,10 | PENDING | — | — |
| A49 | Proven artifact denominator | 08 | IMPLEMENTED | Exact 0% and 100% synthetic tests pass; wider cohort numerical matrix open. `tests/test_tracking.py::test_artifact_issuance_has_independent_denominator` | 229c57c |
| A50 | Active roadmap links agree | 19 | PENDING | — | — |
| A51 | Baseline idempotency | 04,15 | IMPLEMENTED | Original boundary survives refresh; full upgrade and mutation matrix remains open. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | Closure verification commit |
| A52 | Uncorroborated legacy excluded | 04,07 | VERIFIED | Contemporaneous listing corroboration required; later refresh cannot backdate eligibility. `tests/test_tracking.py::test_dated_legacy_listing_requires_corroborating_evidence` | Closure verification commit |
| A53 | Trusted listing warning | 05 | IMPLEMENTED | Trusted warning resumes after review; full Streamlit assertion open. `tests/test_tracking.py::test_simultaneous_calendar_conflict_keeps_trusted_state_until_review` | 229c57c |
| A54 | Disputed fetch blocked | 05 | PENDING | — | — |
| A55 | Shared quality | 11,13 | PENDING | — | — |
| A56 | Multi-artifact aggregate bounded | 08 | PENDING | — | — |
| A57 | Conflicting alias outcomes reviewed | 09 | VERIFIED | Explicit correction resolves conflicting aliases without removing history. `tests/test_tracking.py::test_conflicting_alias_outcomes_remain_pending_until_reviewed` | 229c57c |
| A58 | 96 replay cells | 14 | VERIFIED | All 96 named scenario-strategy cases pass. `tests/test_tracking.py::test_observation_replay_matrix` | 229c57c |
| A59 | Original writer fixtures | 15 | PENDING | — | — |
| A60 | Failure and recovery | 15 | PENDING | — | — |
| A61 | Streamlit workflows | 16 | PENDING | — | — |
| A62 | Query scaling | 17 | VERIFIED | Query counts measured at 10, 100 and 500 with read-only repeats. `tests/test_observation_rehearsal.py::test_observation_query_count_scales_with_independent_issues` | Closure verification commit |
| A63 | Traceable acceptance register | 19 | PENDING | — | — |
| A64 | Independent IPO isolation | 16 | PENDING | — | — |
| A65 | Temporal transformations | 13–16 | PENDING | — | — |
