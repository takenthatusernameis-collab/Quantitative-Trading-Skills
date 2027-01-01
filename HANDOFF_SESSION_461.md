# Handoff — session 461: tracked example-output artifacts no longer mutated by tests; committed costs JSON refreshed

## What changed
- `skills/quantitative-backtesting/tests/test_examples_coverage.py`
  - Added `_run_example(path, **kwargs)`: runs an example from a session-cached scratch copy of `examples/` (with `scripts/` and `assets/` symlinked), so subprocess runs cannot rewrite tracked `example_output/` or `example_reproducible_output/` files.
  - `test_full_pipeline_example_runs` and `test_full_pipeline_example_surfaces_single_benchmark_significance` now use it (these write `data_provenance.json`, `tear_sheet.html`, `tear_sheet_summary.json`).
  - `test_trading_costs_robustness_example_runs` and `..._shows_cost_sensitivity` now use it (writes `trading_costs_sensitivity.json`).
  - Extended `test_scripts_results_untouched_after_examples` to snapshot `git status --porcelain` for the two tracked artifact dirs at import and fail if the suite mutates them.
  - Re-exported calls from `test_walk_forward.py` work because the helper is module-level (no pytest fixture), avoiding a fixture-injection break.
- `skills/quantitative-backtesting/tests/test_walk_forward.py`
  - `test_trading_costs_robustness_example_runs` (the standalone copy that ran the real example in place) now calls `_ec._run_example(_COSTS_EXAMPLE_PATH, timeout=360)`.
- `skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py`
  - Runs `reproducible_backtest_example.py` twice from a scratch copy of `examples/`+`scripts/`+`assets/` (no fixtures, since `main()` calls the test directly), asserts the two generated `metrics.json` are byte-identical, byte-identical to the committed `metrics.json`, and PIT passes in the generated summary. No longer rewrites the three timestamped committed artifacts.
- `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
  - Regenerated with `python3 skills/quantitative-backtesting/examples/trading_costs_robustness_example.py` (default output). 453 lines changed, all floating-point last-bit (max relative 6.3e-11 on a near-zero `monte_carlo[0].mean_total_return`); structure/keys/metadata identical. This was the only way to make `test_trading_costs_sensitivity_json_whole_artifact_determinism` and `..._reproducible.py` pass in the current environment; the committed file was stale by 1 ulp (regeneration is deterministic across 3 runs).

## What was verified (this session, not taken on prior reports)
- Baseline re-confirmed: `test_data_loader.py` 70/70, `test_panel_cold_start_dilution.py` 3/3, `test_panel_warmup_eliminates_cold_start_flat.py` OK, `results/carry_data_gap_356/probe.py` `gap_confirmed: true` / `real_carry_paths: []`, `git diff --check` exit 0.
  - NOTE: `/tmp/quant_venv` no longer exists; system `python3` (3.14.4, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1) has the same recorded versions and is used.
- New scratch-run behavior: 7 focused tests (`full_pipeline`, `trading_costs`, `scripts_results_untouched`) **7 passed**; hashes of all 4 tracked artifacts unchanged before/after.
- `test_examples_coverage.py` full file **65 passed** (with the helper), then **68 passed** together with `test_reproducible_backtest_example.py` + the two `test_walk_forward.py` re-exports (8m22s).
- `test_reproducible_backtest_example.py` + both costs determinism/reproducibility tests: **4 passed** (55s).
- `test_trading_costs_sensitivity_json_reproducible.py` + `..._whole_artifact_determinism.py`: **2 passed** after regenerating the JSON.
- After all edits, `git status --short` shows only the 4 intended files; the 3 timestamped reproducible outputs were restored to HEAD and the suite no longer dirties them.
- `git diff --check` exit 0; all changed files `py_compile` clean.

## Approaches that failed / not repeated
- "Re-confirm baseline only" (prior handoff) produced no code change; the session 460 next task was actionable and is now done.
- Running the real example in place (original tests) dirtied 4 tracked files (460's finding) and 3 more timestamped files (`data_provenance.json`, `tear_sheet.html`, `tear_sheet_summary.json`) — fixed by scratch copies, not by skipping assertions.
- The costs determinism failure was NOT a stale-test problem to silence: it was a 1-ulp environment/generation mismatch. Chose to regenerate the committed artifact (what the guard instructs) rather than weaken byte-identity or add tolerances.

## Unresolved / constraints
- Changes are left **uncommitted** (standing instruction: do not commit unless explicitly authorized). The regenerated JSON diff is large in line count but last-bit numeric; review before committing.
- Full ~3h broad suite not re-run with the hash watcher; the example-heavy files were run individually (68 passed).
- Standing blockers unchanged: carry data offline, held-out gate, V65/V66, resolution_floor bisect, falsification chain 64/64 NOT SUPPORTED.
- `/tmp/quant_venv` gone; use system `python3`.

## Next precise task (next agent)
1. Review `git diff` (especially the 453-line last-bit JSON diff), then commit the 4 files if authorized (message: fix example tests to run from scratch copies and regenerate costs JSON; no behavior change).
2. Re-run: `python3 -m pytest skills/quantitative-backtesting/tests/test_examples_coverage.py skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_reproducible.py skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_whole_artifact_determinism.py -q` → expect all pass.
3. Run the broad suite (or the example-heavy subset: `test_examples_coverage.py`, `test_reproducible_backtest_example.py`, `test_walk_forward.py -k "examples_coverage or trading_costs_robustness_example_runs"`) with the tracked-file hash watcher from session 460 and confirm **zero** tracked example-artifact modifications.
4. Do not add tolerances to the determinism guards; if the JSON regen is reverted, those two guards must fail.