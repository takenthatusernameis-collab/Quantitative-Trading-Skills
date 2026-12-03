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

## This session — executed `HANDOFF_SESSION_NEXT.md` task
Ran the 10 single-asset `real_googl`/`real_msft` walk-forward variants (one at a
time, `python3 tests/<file>.py` from `skills/quantitative-backtesting`, generous
timeout) for bollinger, rsi, sma_crossover, simple_momentum, time_series_momentum.
Zero code modified; `git status` clean throughout; all failures are pre-existing
on the committed baseline, not regressions.

PASS (exit 0, "OK"):
- test_walk_forward_bollinger_real_googl.py
- test_walk_forward_sma_crossover_real_googl.py

FAIL (exit 1) — honest findings, do NOT weaken assertions:
- test_walk_forward_bollinger_real_msft.py: `oos_sharpe_gt_zero is False` failed.
  Actual: oos_sharpe = +0.5628, total_oos_return = +0.5177, DSR p = 0.372 (>=0.10).
  Apparent profitability on Sharpe/return but DSR not multiplicity-significant
  (borderline flip toward SUPPORTED).
- test_walk_forward_rsi_real_googl.py: `oos_sharpe_gt_zero is False` failed (OOS Sharpe > 0).
- test_walk_forward_rsi_real_msft.py: `oos_sharpe_gt_zero is False` failed (OOS Sharpe > 0).
- test_walk_forward_sma_crossover_real_msft.py: pinned `oos_sharpe_gt_zero is True`
  failed; actual Sharpe <= 0 (flips AWAY from SUPPORTED).
- test_walk_forward_simple_momentum_real_googl.py: pinned profitable; actual Sharpe <= 0.
- test_walk_forward_simple_momentum_real_msft.py: pinned profitable; actual Sharpe <= 0.
- test_walk_forward_time_series_momentum_real_googl.py: structural `runs` check
  failed: periods_with_position = 2 (expected 3); n_periods = 3.
- test_walk_forward_time_series_momentum_real_msft.py: pinned metrics regression:
  oos_volatility got 0.1187 vs expected 0.0937.

## What remains unresolved
- Classify each of the 8 failures: stale pinned metric (re-pipe w/ user approval),
  genuine apparent profitability (oos_sharpe > 0), or structural drift. Do not
  modify test/engine code or weaken assertions to make them pass.
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).
- Pre-existing discrepancy: `test_walk_forward_simple_momentum_multiplicity_control_real_triple_aapl_msft_googl.py`
  exists but uses `build_strategy("sma_crossover")` with a bollinger-styled docstring
  rather than `examples/simple_momentum_hypothesis.py` as originally specified.

## One precise next task
Investigate and classify the 8 pre-existing failures above (bollinger_msft,
rsi_googl/msft, sma_crossover_msft, simple_momentum_googl/msft,
ts_momentum_googl/msft): for each, determine whether it is a stale pinned metric,
genuine apparent profitability, or structural drift — starting with
`bollinger_real_msft` (oos_sharpe +0.5628, DSR p 0.372) to confirm the positive
Sharpe is genuine fixture behavior, not an engine bug. Offline, committed fixtures
only; no modifications to tests/fixtures/engine; `panel_warmup=False` unchanged;
no commits unless asked; report which (if any) genuinely flip toward SUPPORTED net
of costs.