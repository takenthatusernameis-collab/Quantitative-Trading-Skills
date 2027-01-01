# Gate serial 459 — post-regeneration broad-suite verification

## Result
- **2867 passed, 18 skipped, 0 failed/errors** in 11807.86s (3:16:47)
- Environment: `/tmp/quant_venv/bin/python` (Python 3.14.4), offline fixtures only, `QUANT_ALLOW_HELDOUT` unset.
- Command: `pytest skills/quantitative-backtesting/tests -q -p no:cacheprovider --tb=short` with 4 slow files ignored:
  - test_walk_forward.py
  - test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py
  - test_resolution_vs_sample_size.py
  - test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py

## Tracked-file hash watcher
- Before hash snapshot: /tmp/tracked_before.sha256 (8574 tracked files)
- After hash snapshot: /tmp/tracked_after.sha256
- Diff: 4 example-output artifacts were modified by tests during the run:
  - skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json
- skills/quantitative-backtesting/examples/example_reproducible_output/data_provenance.json
- skills/quantitative-backtesting/examples/example_reproducible_output/tear_sheet.html
- skills/quantitative-backtesting/examples/example_reproducible_output/tear_sheet_summary.json
- These are test-induced writes to example output artifacts, not source changes.
- Reverted to restore baseline (git status clean, no commit made).

## V69 sha
6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4

## Fast-matrix / split-flag (from session 459)
- Fast matrix: 207 passed (22 files)
- Split-flag batch: 82 passed (11 files)

## Next task
Investigate which tests write the 4 example-output tracked files and make them write to temp/scratchpad paths (or untrack the artifacts), so the hash watcher is clean on future broad runs. Do not weaken tests.
