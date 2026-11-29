# Handoff — Session Next — Pin the panel-composition benchmark-aware sensitivity contrast

## Context
The worked example `cross_sectional_momentum_panel_composition.md` (committed)
documents in its "Sensitivity summary" that the benchmark-aware cross-sectional
momentum test (4 criteria vs MSFT buy-and-hold, 6 trials) is NOT SUPPORTED for
BOTH the MSFT/GOOGL pair and the AAPL/MSFT/GOOGL triple: the pair passes only the
Sharpe criterion, the triple fails all four. The baseline verdict flip,
cost-sweep flip, parameter-sweep flip, borrow/funding-sweep, and elevated-cost
stability contrasts are now guarded by `tests/test_panel_composition_verdict_flip.py`,
`..._cost_sweep_flip.py`, `..._param_sweep_flip.py`,
`..._borrow_funding_sweep_flip.py`, and `..._elevated_cost_flip.py`, but the
benchmark-aware contrast is not yet pinned by a single guard.

Key fact: `run_benchmark_aware_hypothesis_test(data_path)` in the hypothesis
module wraps `run_hypothesis_test` with the committed buy-and-hold benchmark
(`BENCHMARK_FILE="MSFT.csv"`) and `n_trials=N_TRIALS` (=6), and returns a dict
with `verdict`, `criteria` (list of `{name, description, passed}`), and
`observed`. A companion guard needs only ONE call per panel.

## One precise next task (bounded, evidence-based, this tree)
Create `skills/quantitative-backtesting/tests/test_panel_composition_benchmark_aware_flip.py`
(follow the `test_panel_composition_elevated_cost_flip.py` conventions):
1. Build the pair (MSFT.csv, GOOGL.csv) and triple (AAPL.csv, MSFT.csv,
   GOOGL.csv) panels from committed fixtures under
   `assets/example_data/real_market_data/` (reuse `_build_panel_csv`).
2. Call `run_benchmark_aware_hypothesis_test` once for each panel; read the
   returned dict.
3. Assert:
   - pair verdict == "NOT SUPPORTED"; triple verdict == "NOT SUPPORTED";
   - pair passes exactly `{oos_sharpe_gt_zero}` (one criterion passed);
   - triple passes none (all four criteria `passed` are False);
   - each result has exactly 4 criteria with the BENCHMARK_CRITERIA names.
4. Run: `python3 skills/quantitative-backtesting/tests/test_panel_composition_benchmark_aware_flip.py`
   (must print OK, exit 0). Do a quick negative control (in-memory override) to
   confirm the guard fails on wrong verdicts.

## Constraints / evidence
- Offline only; committed fixtures; no fabricated data; do not edit pinned hashes.
- `pytest` absent — run test files directly with `python3`.
- `background_process` hides the repo — run tests in foreground.
- Verified baseline (this session, this tree, committed fixtures) for the other
  contrasts: `ELEVATED_COST_SWEEP_LEVELS` len 4; pair all SUPPORTED; triple all
  NOT SUPPORTED. `N_TRIALS = len(PARAM_SENSITIVITY_GRID) = 6`.
- Benchmark-aware baseline RE-PROBED this session (committed fixtures):
  `N_TRIALS=6`, `BENCHMARK_FILE="MSFT.csv"`; PAIR verdict NOT SUPPORTED with
  passed=`['oos_sharpe_gt_zero']` (1 of 4); TRIPLE verdict NOT SUPPORTED with
  passed=`[]` (0 of 4); both have exactly 4 criteria. So the proposed guard's
  assertions are grounded in observed output, not assumption.

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests in foreground.
- `tests/test_examples_coverage.py` is a long end-to-end runner, not a README-index check.

(End of file - total 44 lines)