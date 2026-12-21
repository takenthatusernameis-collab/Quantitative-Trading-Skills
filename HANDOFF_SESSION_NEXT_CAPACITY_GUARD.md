# Handoff — capacity-guard extension COMPLETE (all 42 capacity-bearing artifacts guarded)

## What changed

Extended `skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py` so discovery covers every nested `results_*/**/walk_forward_summary.json` artifact instead of only top-level `results_*/walk_forward_summary.json`.

- `_discovered_artifacts()`: glob changed to `results_*/**/walk_forward_summary.json`.
- Added `EXPECTED_ARTIFACT_COUNT = 42`; `test_artifacts_discovered` now pins the count at exactly 42 (fails on an incomplete glob).
- Stale detectors unchanged (`capacity_book ≈ 3,182,491.0` / `oos_sharpe ≈ 1.0883`, `REL_TOL=1e-3`).
- Docstring updated to describe the 42-artifact coverage and pinned count.

Only this one test file is modified; tree otherwise clean. **Not committed** (constraint: no commits unless explicitly asked).

## What was actually verified (evidence)

- Standalone: `python3 tests/test_capacity_normalization_all_artifacts_regression.py` → **4/4 passed**, EXIT 0.
- pytest three guard files: **12 passed** in 0.30s.
- Fast subset (3 guards + reporting + resolution_floor_head): **80 passed, 11 skipped** in 0.94s.
- Discovery count: nested glob returns **42** artifacts; one-level glob returned only 5 (the 18 gap files are now covered).
- **Mutation proof (required):** backed up `results_capacity/cross_sectional_momentum/walk_forward_summary.json`, set `summary.capacity_book` to `3_182_491.0` → guard **failed** with a clear path (`results_capacity/cross_sectional_momentum/walk_forward_summary.json: 3182491.0`); restored original bytes → `git status` shows **no diff** for that file; guard re-passes 4/4.
- All 42 artifacts currently hold clean/normalized values (e.g. cross_sectional_momentum `capacity_book ≈ 11,200,064.75`), so the guard passes today and locks against future stale-unit regressions.

## What remains unresolved

- The change is **uncommitted**. Commit only if explicitly authorized (repo pattern: recent commits `a674ca3`/`fa1f569`/`ba0a2f0` use empty subjects; do not amend pushed commits without authorization).
- Full focused regression slice timed out at 300s (the slice includes slow real-data tests: `test_walk_forward.py`, `test_cpcv_sma_crossover_real_aapl.py`, `test_root_simple_momentum_real_aapl.py`). The fast subset is green; the slow real-data tests still need a confirmed green run (longer timeout or separate invocation).
- Full quant gate not re-run this session.

## Approaches already failed / avoided (do not repeat)

- Full focused slice in a single 300s bash call — timed out; run slow real-data tests separately or with a larger timeout.
- Re-doing the 47-file benchmark_aware_real sweep (complete, all green).
- Adding another strategy falsification test (64/64 NOT SUPPORTED, no V65).
- Re-opening resolution_floor / held-out / §8.5 / V65 (chronology-locked or gated).
- Speculative edits to `walk_forward.py` / weakening validation / threshold/fixture/CLI-default changes.

## One precise next task

1. If explicitly authorized, commit `skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py` (empty-subject commit matching repo pattern; verify `git status`/`git diff` first, stage only this file).
2. Re-run the focused regression slice to lock the baseline green, invoking slow real-data tests separately or with a raised timeout:
   ```
   python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short
   ```
   then the slow real-data files separately:
   ```
   python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py -q -p no:cacheprovider --tb=short
   ```
   Expect green (~95 passed, 11 skipped baseline).
3. If green and committed, select a new bounded methodological gap (honesty/robustness/reproducibility — not another strategy falsification test) and record it as the following session's task.

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no `panel_warmup` flip; no threshold/pin/fixture/CLI-default changes; no commits unless explicitly asked; all regression guards remain green.
