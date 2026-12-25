# Phase 3B acceptance register

Statuses are PENDING, IN_PROGRESS, IMPLEMENTED, VERIFIED, FAILED, BLOCKED or DEFERRED_BY_OWNER. Record expected and actual results, tests, commit and blocker before verification. A34 and A35 are reviewer and owner decisions.

| ID | Required result | Section | Status | Evidence and actual result | Commit / blocker |
| --- | --- | --- | --- | --- | --- |
| A01 | Full refresh survives partial | 04 | VERIFIED | Accepted checkpoint survives partial withdrawal. `tests/test_tracking.py::test_partial_calendar_preserves_final_opportunity` | Latest local verification |
| A02 | Provisional discovery is distinct | 02–04 | IMPLEMENTED | Cold-start display still requires parity. `tests/test_tracking.py::test_partial_discovery_cannot_establish_duplicate_identity` | 229c57c |
| A03 | Historical calendar respects cutoff | 04 | IMPLEMENTED | Historical pending visibility survives later updates. Legacy corroboration remains open. `tests/test_tracking.py::test_pending_identity_visibility_is_historical` `tests/test_tracking.py::test_missing_date_does_not_promote_legacy_authority` | 230dc7c |
| A04 | Alternating identities remain canonical | 03 | VERIFIED | Alternation and approved aliases in both directions keep one identity and guard contradictory dates. `tests/test_tracking.py::test_alternating_provider_and_fallback_identity` `tests/test_tracking.py::test_reviewed_alias_cannot_replace_listing_date` `tests/test_tracking.py::test_provider_alias_compared_to_canonical_history` | 230dc7c |
| A05 | Provider conflicts require review | 03 | VERIFIED | Contradictory ID enters review. `tests/test_tracking.py::test_conflicting_provider_identifiers_require_review` | Latest local verification |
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
| A18 | Field counts reconcile | 11 | IMPLEMENTED | Terminal counts reconcile even without a snapshot; complete calendar and financial matrix pending. `tests/test_tracking.py::test_failed_financial_attempt_counts_each_expected_field` | Latest local verification |
| A19 | Financial and calendar freshness | 10 | IMPLEMENTED | Field-level financial freshness outstanding. `tests/test_tracking.py::test_future_partial_calendar_cannot_change_financial_window` | 229c57c |
| A20 | Undefined metrics are null | 08,11 | VERIFIED | Known zero issuance and undefined settlement distinguished. `tests/test_tracking.py::test_artifact_issuance_has_independent_denominator` | Latest local verification |
| A21 | CSV and JSON parity | 12 | IMPLEMENTED | Bidirectional basic acceptance and correction agree; mixed error matrix pending. `tests/test_tracking.py::test_subscription_conflict_policy_agrees_between_csv_and_json` | Latest local verification |
| A22 | Every batch row validated | 12 | PENDING | — | — |
| A23 | Batch atomicity | 12 | IMPLEMENTED | Injected projection failure rolled back both routes; broader migration and conflict-persistence injection remains open. `tests/test_tracking.py::test_confirmation_and_reconciliation_roll_back_together` | Closure verification commit |
| A24 | Deduplicated review events | 12 | PENDING | — | — |
| A25 | Replay strategies agree | 14 | IMPLEMENTED | Current replay comparison covers coverage, transitions, export and identity; full consumer projection still open. `tests/test_tracking.py::test_observation_replay_matrix` | 229c57c |
| A26 | Historical schema upgrades | 15 | IMPLEMENTED | Original schema tests pass; full fixture matrix and injected failures open. `tests/test_observation_rehearsal.py::test_original_schema_restart_and_independent_restore` | 229c57c |
| A27 | Independent restore | 15 | IMPLEMENTED | Restored copies agree for tested originals; wider migration matrix open. `tests/test_observation_rehearsal.py::test_original_schema_restart_and_independent_restore` | 229c57c |
| A28 | Read-only source preservation | 16 | IMPLEMENTED | WAL preservation verified on the exercised reader commands; new full review CLI matrix pending. `tests/test_observation_rehearsal.py::test_quality_cli_and_export_leave_database_intact` | Latest local verification |
| A29 | Synthetic lifecycle | 16 | IMPLEMENTED | April rehearsal passes; full combined restore/stub/second-issue fixture pending. `tests/test_observation_rehearsal.py::test_april_observation_lifecycle` | Latest local verification |
| A30 | Open benchmark and gain | 09,16 | VERIFIED | NSE opening yields ₹22 gain in the dual-listed fixture. `tests/test_observation_rehearsal.py::test_april_observation_lifecycle` | Latest local verification |
| A31 | Full suite | 18 | VERIFIED | Full offline Conda suite passed 253 tests in 13.42 seconds. | 0d5de44 |
| A32 | Operating documentation accurate | 19 | PENDING | — | — |
| A33 | Restrictions respected | 19 | VERIFIED | Local review found no real training, user database changes, remote operations or activation. | Current quality and acceptance commit |
| A34 | Astra independent review | Astra | PENDING | — | — |
| A35 | Joy owner acceptance and merge | Joy | PENDING | — | — |
| A36 | Partial identity promotion revalidates | 03 | VERIFIED | One canonical offer after partial and complete transitions. `tests/test_tracking.py::test_partial_discovery_cannot_establish_duplicate_identity` | 229c57c |
| A37 | Known URL contradiction guarded | 03 | VERIFIED | Trusted URL retained and conflict flagged. `tests/test_tracking.py::test_known_identity_keeps_trusted_url_on_conflict` | 229c57c |
| A38 | Equivalent refresh preserves opportunity | 04,07 | VERIFIED | Decision export, evaluation and coverage all retain one applicable record. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | 229c57c |
| A39 | Missing alias-row legacy mapping review | 03,15 | VERIFIED | No fictitious IPO inserted. `tests/test_tracking.py::test_legacy_alias_without_ipo_row_can_be_resolved` | 229c57c |
| A40 | Same-time conflict parity | 04 | VERIFIED | Trusted display, pending review, excluded denominator and first-discovery resolution. `tests/test_tracking.py::test_simultaneous_calendar_conflict_keeps_trusted_state_until_review` `tests/test_tracking.py::test_first_conflict_becomes_visible_on_review` | 230dc7c |
| A41 | Parser retains conflicting rows | 02 | VERIFIED | Both contradictory dates survive both row orders. `tests/test_calendar.py::test_parser_preserves_conflicting_duplicate_rows` | 229c57c |
| A42 | Cross-year precedence stable | 02 | PENDING | — | — |
| A43 | Future partial rows cannot affect financials | 10 | VERIFIED | Future partial rows leave earlier financial need unchanged. `tests/test_tracking.py::test_future_partial_calendar_cannot_change_financial_window` | 229c57c |
| A44 | Duplicate names selectable | 05 | VERIFIED | Distinct IDs selectable. Ambiguous names cannot trigger provider search. `tests/test_pipeline_cli_app.py::test_streamlit_selects_distinct_same_name_ipos` `tests/test_tracking.py::test_ambiguous_live_name_cannot_bypass_review` | 149f19f |
| A45 | Semantic performance cache | 08 | IMPLEMENTED | UI cache key updated; end-to-end invalidation coverage open. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | 229c57c |
| A46 | Research eligibility parity | 09 | VERIFIED | Operational inventory excludes missing frozen provenance. `tests/test_feature_availability.py::test_inventory_separates_unverified_history_and_manual_predictions` | Closure verification commit |
| A47 | Canonical operational labels | 09 | PENDING | — | — |
| A48 | Historical planning excludes future attempts | 04,10 | PENDING | — | — |
| A49 | Proven artifact denominator | 08 | IMPLEMENTED | Exact 0% and 100% synthetic tests pass; wider cohort numerical matrix open. `tests/test_tracking.py::test_artifact_issuance_has_independent_denominator` | 229c57c |
| A50 | Active roadmap links agree | 19 | VERIFIED | Master roadmap, automation continuation and continuity point to structural closure. | Current quality and acceptance commit |
| A51 | Baseline idempotency | 04,15 | IMPLEMENTED | Original boundary survives refresh; full upgrade and mutation matrix remains open. `tests/test_tracking.py::test_equivalent_refresh_retains_original_discovery` | Closure verification commit |
| A52 | Uncorroborated legacy excluded | 04,07 | VERIFIED | Contemporaneous listing corroboration required; later refresh cannot backdate eligibility. `tests/test_tracking.py::test_dated_legacy_listing_requires_corroborating_evidence` | Closure verification commit |
| A53 | Trusted listing warning | 05 | VERIFIED | Streamlit retained 28 October with a warning through omission and showed 29 October after explicit review. `tests/test_pipeline_cli_app.py::test_streamlit_keeps_disputed_listing_visible_until_resolution` `tests/test_tracking.py::test_disputed_listing_survives_omission_until_review` `tests/test_tracking.py::test_missing_listing_date_does_not_reset_authority` | 230dc7c, 0d5de44 |
| A54 | Disputed fetch blocked | 05 | IMPLEMENTED | Live pipeline and direct selection blocked for ambiguous, unresolved and stale selections. Further runner timing checks pending. `tests/test_tracking.py::test_ambiguous_live_name_cannot_bypass_review` `tests/test_tracking.py::test_direct_collection_rechecks_stale_selection_and_unresolved_names` | 149f19f |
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
