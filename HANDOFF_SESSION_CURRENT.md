# Handoff — RSI mean reversion parameter-selection (data-mining) bias quantified (5th family)

## What changed
- **Added one test-only file** (additive; no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_rsi_mean_reversion_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"` (per-asset book pricing
  for the per-asset RSI mean-reversion target book), advertised costs
  (2bp comm + 1bp slip), PIT validation + Deflated Sharpe deflation engaged,
  train=24mo/test=12mo/step=12mo (`n_periods==3`):
  - (a) fixed period=14 (single config, no in-sample selection)
  - (b) pre-registered grid period∈{10,14,20} (the period axis of the pinned
    `PARAM_SENSITIVITY_GRID` in `examples/rsi_mean_reversion_hypothesis.py`)
    with in-sample per-window selection; oversold=30/overbought=70/neutral=50
    held fixed.
- Reuses `build_strategy("rsi_mean_reversion", json.dumps(params))` and committed
  fixtures only; no live network.

## What was actually verified
- `python3 <new_file>.py` → **2/2 passed, prints OK**
- `pytest <new_file>.py` → **2 passed, 12s** (only benign pytest.ini `timeout`
  config warnings; unrelated to this file)
- Printed result:
  `[data-mining bias] fixed period=14 oos_sharpe=+0.593855 total_return=+0.761197
  grid periods=[10, 14, 20] oos_sharpe=+0.123285 total_return=-0.126222
  selection_bias=-0.470570 fixed_n_trials=3 fixed_p=0.34488791337633806
  grid_n_trials=9 grid_p=0.727787245403259`
- **Honest finding:** in-sample selection *hurt* OOS here (grid OOS Sharpe
  +0.123 < fixed +0.594, selection_bias = -0.471); selection did NOT inflate OOS.
  Grid deflated p = 0.728 >= 0.10 → verdict stays NOT SUPPORTED. No profitability
  claim; quantifies selection inflation only and regression-guards deflation.
- `grid n_trials (9) >= fixed n_trials (3)` ✓; PIT "Point-in-time validation
  passed" count == 2 ✓; `bias_controls_engaged` True ✓; both runs n_periods==3 ✓.
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **five**
families: time_series_momentum, sma_crossover, cross_sectional_momentum,
dual_momentum, rsi_mean_reversion (this session).

## What remains unresolved (background, not this task)
- `results/` stale omega regeneration — blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default flip — deferred; needs user-approved regression-repin.
- `test_reporting.py` ~9 pre-existing failures (matplotlib/backend env issue),
  unrelated.
- `pytest-xdist` not pinned in any requirements file (minor).
- Remaining families still lack cost/capacity/regime/borrow/benchmark-aware
  coverage beyond base+multiplicity+protocol sensitivity.

## Approaches already tried / failed (this session)
- None — the rsi_mean_reversion data-mining-bias test passed on first run
  (grid reused the already-pinned PARAM_SENSITIVITY_GRID period axis so the
  result is reproducible rather than hand-tuned).

## One precise next task for the next agent
**Extend parameter-selection/data-mining-bias quantification to a sixth family:**
`zscore_mean_reversion` on the committed triple panel. New test file modeled on
the TSMOM/SMA/CSMOM/dual_momentum/RSI data-mining-bias tests above:
- fixed: single pre-registered config vs a pre-registered grid of the parameter
  the family is most sensitive to (inspect
  `test_walk_forward_zscore_triple_real_aapl_msft_googl.py` and
  `examples/zscore_mean_reversion_hypothesis.py` `PARAM_SENSITIVITY_GRID` and
  `build_strategy("zscore_mean_reversion", ...)` param names — do NOT invent
  params; reuse an already-pinned grid where one exists).
- `walk_forward_analysis` with `build_strategy("zscore_mean_reversion", ...)`,
  `param_grid={...}`, train=24mo/test=12mo/step=12mo, `panel_pricing="book"`,
  `apply_deflation=True`, `validate_pit=True`, advertised costs (2bp+1bp).
- Assert: both runs pass PIT (stdout count==2), n_periods==3,
  bias_controls_engaged True, grid n_trials >= fixed n_trials, print
  selection_bias = grid OOS Sharpe − fixed OOS Sharpe, assert grid deflated
  p_value >= 0.10 (verdict stays NOT SUPPORTED).
- Verify with `python3 tests/<new_file>.py` → 2/2 passed, OK (and via pytest).
Constraints: offline; committed fixtures only; `panel_warmup=False` unchanged;
do NOT weaken any multiplicity/cost/PIT criterion; verdicts must remain NOT
SUPPORTED; do not commit unless explicitly asked.
