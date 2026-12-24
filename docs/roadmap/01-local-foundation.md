# Phase 1 · Local foundation

**Merged in PR #1.** Use this file as a regression checklist when establishing a new baseline. Reopen a section only for a reproduced gap. Read the [working agreement](README.md#working-agreement) before running checks.

## A. Mainboard discovery

- [x] Chittorgarh structured report, validated detail links, India-local status, adjacent-year discovery and limited HTML fallback. IPOWatch supplements financial context.
- [ ] Recheck `calendar.py`, `fetchers/`, `operations.py` and `app.py` under `src/ipo_intel/`. Confirm an empty valid feed, failed refresh, partial response, stale cache, disabled collection and manual lookup remain distinct. Check the dropdown and the selected schedule on an active date.
- [ ] Confirm a matching IPOWatch homepage details link works if its calendar omits the issue. Missing supplemental fields must remain missing.

## B. Opening-price benchmark

- [x] Separate upper band and final price. Require the correct exchange and recompute gains from positive finite prices. Reject incompatible training artifacts.
- [ ] Trace `outcomes.py`, `history_import.py`, `store.py` and `ml/train.py`. A dual listing at ₹120 NSE, ₹119 BSE and ₹98 final issue price produces ₹22 and approximately 22.45%. A missing NSE open stays pending. Verify a BSE-only loss, zero gain, invalid prices and a changed listing date.

## C. Local tracking

- [x] SQLite observations, immutable scheduled predictions, model hashes, revisioned outcomes, CSV archival and cohort metrics.
- [ ] Follow [forecast history](../FORECAST_HISTORY.md) in a sandbox. Re-run each import and check duplicate counts, review a conflicting correction and verify the original prediction payload is identical. Confirm personal records cannot enter scheduled performance.
- [ ] Check `operations.py`, `tracking.py`, `forecast_ledger.py` and `cli.py`. Confirm a fresh database returns an empty evaluation and manual imports preserve legacy columns.

## D. Streamlit

- [x] Calendar freshness, analysis persistence, prediction history and performance view.
- [ ] Exercise `python -m streamlit run src/ipo_intel/app.py` with isolated storage. Test selecting another company, rerunning, exporting a personal CSV, and unavailable tier messaging. Use a synthetic model only in an isolated test for the forecast display.

## Baseline evidence and open items

The branch recorded 77 passing tests before merge. A live check displayed six IPOs and opened Krishna Buildspace's schedule. A subsequent direct IPOWatch test resolved the page and returned no supported supplemental values. These are historical observations. Record a new timestamp and result for any repeat.

The last audit found 746 history rows, 745 opening labels and zero complete verifications. Manual checkpoint and outcome files, unscheduled commands and local persistence were accepted Phase 1 limits. Automatic collection belongs to Phase 3. The older model figures cannot establish live accuracy.

To recheck, run the shared suite and focus on `tests/test_calendar.py`, `tests/test_parsers.py`, `tests/test_outcomes.py`, `tests/test_tracking.py` and `tests/test_pipeline_cli_app.py`. Report any regression and its smallest reproduction before changing the accepted baseline.

## Regression review

Use the merged baseline as the prerequisite. All four checks are required when repeating the full review. Live checks depend on authorized source availability. Keep this review read-only against user data and discard experimental changes by switching back to the clean sandbox baseline.

```bash
python -m pytest -q tests/test_calendar.py tests/test_parsers.py tests/test_outcomes.py tests/test_tracking.py tests/test_forecast_ledger.py tests/test_pipeline_cli_app.py
```

Record the date, checked commit, commands, pass/fail/skip counts, live evidence, migration findings and any reproduction steps. Compare with the original 77-test run by behavior, since the suite size may change. Report regressions to the owner before reopening a completed section.

## Continuation prompt

> Resume the Phase 1 regression review using the [working agreement](README.md#working-agreement). Record fresh evidence for the remaining checks. Stop after reporting the baseline and any regressions. The next planned development milestone is 2A–2B.
