# C10–C12 · Collection and quality

Implement the [owner decisions](03B-owner-decisions.md) after updating shared state. Treat `e2ae992` as historical evidence. These are target behaviours.

## C10 · Collect current information

- Keep 07:00 IST daily calendar refresh, five-minute manual cooldown and eligible half-hour bidding checks. Do not issue earlier jobs after downtime. Keep separate last attempt, successful response and complete response times. Apply available fields even from a partial feed.
- Collect financials at discovery, once daily while required income, PAT or net worth is absent, and after a material pre-listing amendment. Stop routine work after listing. Use compatible statements only. A repeated partial fetch must refresh the supplied field's time. Test two days of identical income with PAT absent.
- In operations and persistence separate live state, lightweight retrieval metadata and milestone history. Exercise fresh, restarted and upgraded databases. Prove intraday changes update current values without accumulating new full intraday payloads. Preserve old records. Test a missed opening, two daily closes, final close, a dated correction, holiday and overnight restart.

## C11 · Describe only what was fetched

- Share the operational summary across runner, dry run, CLI and Streamlit wherever shown. Use actual activity dates in IST, with milestone dates identified separately. No missing-window ledger or retrospective demands. Preserve forecast metrics independently.
- Test a partial update from another provider, unchanged repeat, outage, successful empty response, midnight boundary and later retrieval. Verify exact source and receipt time for each carried field, including after restart. No fabricated earlier state when history was never retained. Display a general timestamp and accessible carried-field indicators.
- Compare the same cutoff across consumers. Read-only reports must leave stored state unchanged.

## C12 · Apply imports consistently

- Use one field-level merge for CSV, JSON and automated readings. Keep category routing strict. An offer term carrying checkpoint metadata can never become a subscription figure. Apply supplied values without approval, conflict events, correction reasons or plausibility checks. Existing correction metadata may remain as provenance.
- Keep manual batch writes and dependent reconciliation atomic. Preserve row positions. Report technical decoding failures and rollbacks. Distinguish an exact retry from a new observation with the same value. Failure for one automated IPO must not block independent IPOs.
- Reproduce retail unchanged plus QIB changed via both routes, with equivalent metadata, separate and grouped rows. Expect identical final state and no conflict cases. Test omitted categories, zero, negative figures, same-bundle schedules, later amendments and out-of-order ingestion. Inject write and reconciliation failures, retry and compare to a clean run. Preserve legacy review history and frozen bytes.
