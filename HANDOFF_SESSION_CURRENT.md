# Handoff — Session (current)

## What changed
- Added two additive, offline walk-forward **multiplicity-control** test files
  (data-mining / multiple-testing controls) on the committed AAPL+MSFT+GOOGL
  triple panel, closing a real coverage gap (previously only sma_crossover,
  cross_sectional, dual_momentum, time_series_momentum had these):
  - `skills/quantitative-backtesting/tests/test_walk_forward_bollinger_multiplicity_control_real_triple_aapl_msft_googl.py`
  - `skills/quantitative-backtesting/tests/test_walk_forward_rsi_multiplicity_control_real_triple_aapl_msft_googl.py`
- Each mirrors the existing sma_crossover multiplicity-control test: a fold x
  parameter grid, per-cell one-sided paired stationary-bootstrap Sharpe-diff
  p-values, Benjamini-Hochberg FDR + Bonferroni across all cells, and
  Romano-Wolf stepdown FWER within each fold. Pre-registered grids reused from
  the param-sensitivity studies (bollinger 6 combos; rsi 5 combos).
- No engine, fixture, existing test, or `panel_warmup` default was modified.
  `git status` shows only the two new files.

## What was actually verified
- `python3 tests/test_walk_forward_bollinger_multiplicity_control_real_triple_aapl_msft_googl.py`
  → 2/2 passed, ~11 s. 3 folds x 6 params = 18 cells. BH 0/18, Bonferroni 0/18,
  Romano-Wolf 0 rejected in every fold. Verdict **NOT SUPPORTED**.
- `python3 tests/test_walk_forward_rsi_multiplicity_control_real_triple_aapl_msft_googl.py`
  → 2/2 passed, ~9 s. 3 folds x 5 params = 15 cells. BH 0/15, Bonferroni 0/15,
  Romano-Wolf 0 rejected in every fold. Verdict **NOT SUPPORTED**.
- `python3 -m py_compile` on both files → clean.
- Both use only committed fixtures, fully offline; fixed seed 20261123 →
  reproducible p-values.

## What remains unresolved
- `simple_momentum` still has **no** multiplicity-control walk-forward test. It is
  NOT in `STRATEGY_REGISTRY`; it uses `examples/simple_momentum_hypothesis.py`
  (own return/backtest path), so its test must call that module rather than
  `build_strategy`.
- Other families without multiplicity-control tests: donchian_breakout,
  ema_crossover, macd, volatility_targeting, zscore (lower priority).
- 9 pre-existing `test_reporting.py` failures (environment/backend), unrelated.
- `results/` stale omega regeneration (blocked offline); `panel_warmup` default
  change (needs regression-repin + user approval).

## Approaches already failed / avoided
- pytest is importable in this env but the portable convention is
  `python3 <file>` from the skill dir; direct python3 is what was used and works.
- Did NOT touch shared engine/utils or existing tests (kept change additive and
  reversible) — no regressions possible from these additions.

## One precise next task
Add `test_walk_forward_simple_momentum_multiplicity_control_real_triple_aapl_msft_googl.py`
mirroring the two files above, but build the strategy returns via
`examples/simple_momentum_hypothesis.py` (NOT `build_strategy`, since
`simple_momentum` is not registered). Use its pre-registered 6-point grid
`PARAM_SENSITIVITY_GRID = (10,30),(7,30),(15,30),(10,20),(10,40),(5,20)`.
Reuse the same BH/Bonferroni/Romano-Wolf helpers from `scripts/utils.py` and the
same 24/6/12/12-month walk-forward splits. Run with
`python3 tests/<file>.py` from `skills/quantitative-backtesting` (generous
timeout). Constraints: offline, committed fixtures only, additive only, no engine
changes, `panel_warmup=False` default unchanged, no commits unless asked.