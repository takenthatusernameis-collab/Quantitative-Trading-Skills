# Handoff — Multiplicity-control coverage completed for all 5 remaining families

## What changed (additive, test-only; no engine/fixture/existing-test edits)
Closed the multiplicity-control (data-mining / multiple-testing) coverage gap
identified in `HANDOFF_SESSION_COMPLETE.md` Option A. Previously only
sma_crossover, bollinger, rsi, simple_momentum, cross_sectional, dual_momentum,
time_series_momentum had walk-forward multiplicity-control tests. Added the 5
missing families on the committed AAPL+MSFT+GOOGL triple panel:

- `skills/quantitative-backtesting/tests/_multiplicity_control_harness.py` (NEW shared test-only harness)
- `.../tests/test_walk_forward_donchian_breakout_multiplicity_control_real_triple_aapl_msft_googl.py`
- `.../tests/test_walk_forward_ema_crossover_multiplicity_control_real_triple_aapl_msft_googl.py`
- `.../tests/test_walk_forward_macd_multiplicity_control_real_triple_aapl_msft_googl.py`
- `.../tests/test_walk_forward_volatility_targeting_multiplicity_control_real_triple_aapl_msft_googl.py`
- `.../tests/test_walk_forward_zscore_mean_reversion_multiplicity_control_real_triple_aapl_msft_googl.py`

Design: the harness factors out the proven sma_crossover template logic (fold x
parameter grid; per-cell one-sided paired stationary-bootstrap Sharpe-diff
p-value vs equal-weight buy-and-hold benchmark, net of 2bp commission + 1bp
slippage; Benjamini-Hochberg FDR + Bonferroni across all cells; Romano-Wolf
stepdown FWER within each fold). Each family file only declares its
pre-registered 6-point grid (copied verbatim from the corresponding
`examples/*_hypothesis.py` `PARAM_SENSITIVITY_GRID`) and a `build_strategy`
callback. 3 folds x 6 params = 18 cells per family. Fixed seed 20261123 ->
reproducible. `panel_warmup=False` unchanged. No verdict forced; the tests pin
the observed honest outcome (NOT SUPPORTED) and would surface any future flip.

## What was actually verified (offline, committed fixtures only)
`python3 -m py_compile` clean on all 6 files.
Direct `python3 tests/<file>.py` from `skills/quantitative-backtesting` (repo
convention; pytest not used):
- donchian_breakout: 2/2 passed, NOT SUPPORTED, BH 0/18, Bonferroni 0/18, RW 0 rejected every fold
- ema_crossover:     2/2 passed, NOT SUPPORTED, 0 rejections
- macd:             2/2 passed, NOT SUPPORTED, 0 rejections
- volatility_targeting: 2/2 passed, NOT SUPPORTED, 0 rejections
- zscore_mean_reversion: 2/2 passed, NOT SUPPORTED, 0 rejections
- Regression sanity: existing `test_walk_forward_sma_crossover_multiplicity_control_*` still 2/2 passed.
`git status` shows ONLY the 6 new files (no modifications, no deletions).

## What remains unresolved
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval) — untouched.
- 9 pre-existing `test_reporting.py` failures (environment/backend), unrelated.
- `simple_momentum` multiplicity-control test exists but uses its own module path
  (not `build_strategy`); left as-is.
- No commits made (tree has only the 6 untracked new files). Commit only if asked.

## Approaches already failed / avoided
- Did NOT modify shared engine/utils or any existing test (kept change additive/reversible).
- Did NOT use the benchmark-aware single-asset-from-triple pattern for these
  families; used the per-symbol `build_strategy` + `_calculate_strategy_returns`
  approach from the proven sma_crossover multiplicity-control template instead.
- Smoke-tested all 5 families build+returns before writing files (caught that
  volatility_targeting returns a shorter series due to lookback NaN warmup —
  handled by the harness's dropna alignment).

## One precise next task
Option A (methodological, recommended): add a walk-forward multiplicity-control
test for `simple_momentum` that calls `examples/simple_momentum_hypothesis.py`
(its own return/backtest path, NOT `build_strategy`), mirroring the harness
statistics (fold x grid, paired bootstrap Sharpe-diff, BH/Bonferroni/RW) on the
triple panel; reuse its pre-registered grid. Verify with
`python3 tests/<new_file>.py` -> 2/2 passed, verdict NOT SUPPORTED, 0 rejections.

Option B (validation): run the protocol-sensitivity + benchmark-aware walk-forward
variants for the 5 newly-covered families to confirm no family flips toward
SUPPORTED under alternate protocols (some timed out in earlier sessions).

Constraints for all options: offline; committed fixtures only; `panel_warmup=False`
unchanged; do NOT weaken any multiplicity/cost criterion; verdicts must remain
NOT SUPPORTED; no commits unless asked.