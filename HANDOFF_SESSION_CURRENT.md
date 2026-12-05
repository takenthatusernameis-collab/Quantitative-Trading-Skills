# Handoff — MACD parameter-selection (data-mining) bias quantified (9th family)

## What changed
- **Added one test-only file** (additive; no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_macd_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"` (per-asset book pricing
  for the per-asset MACD target book), advertised costs
  (2bp comm + 1bp slip), PIT validation + Deflated Sharpe deflation engaged,
  train=24mo/test=12mo/step=12mo (`n_periods==3`):
  - (a) fixed fast_period=12, slow_period=26, signal_period=9 (single config, no in-sample selection) -- the advertised MACD setting
  - (b) pre-registered grid signal_period∈{6,9,12} (the signal_period axis of the
    pinned `PARAM_SENSITIVITY_GRID` in `examples/macd_hypothesis.py`
    — rows (12,26,6)/(12,26,9)/(12,26,12) all hold fast_period=12, slow_period=26 fixed), with in-sample
    per-window selection; fast_period=12, slow_period=26 held fixed.
- Reuses `build_strategy("macd", json.dumps(params))` and committed
  fixtures only; no live network.

## What was actually verified
- `python3 <new_file>.py` → **2/2 passed, prints OK**
- `pytest <new_file>.py` → **2 passed, 12.7s** (only benign pytest.ini `timeout`
  config warnings; unrelated to this file)
- Printed result:
  `[data-mining bias] fixed fast=12 slow=26 signal=9 oos_sharpe=-0.550304 total_return=-0.804924
  grid signal_period=[6, 9, 12] oos_sharpe=-0.582303 total_return=-0.822201
  selection_bias=-0.031998 fixed_n_trials=3 fixed_p=0.9525797421975271
  grid_n_trials=9 grid_p=0.9754479939359881`
- **Honest finding:** for MACD, in-sample per-window selection
  picked a worse signal_period than the advertised setting in aggregate,
  so grid OOS Sharpe < fixed OOS Sharpe (selection_bias = -0.032) — selection
  did NOT inflate OOS here; it slightly degraded it.
  Grid deflated p = 0.975 >= 0.10 → verdict stays NOT SUPPORTED. No profitability
  claim; quantifies selection inflation (here negative) and regression-guards deflation.
- `grid n_trials (9) >= fixed n_trials (3)` ✓; PIT "Point-in-time validation
  passed" count == 2 ✓; `bias_controls_engaged` True ✓; both runs n_periods==3 ✓.
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **nine**
families: time_series_momentum, sma_crossover, cross_sectional_momentum,
dual_momentum, rsi_mean_reversion, zscore_mean_reversion, donchian_breakout,
ema_crossover, macd (this session). Bollinger Bands was already implemented and
passing at session start.

## What remains unresolved (background, not this task)
- `results/` stale omega regeneration — blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default flip — deferred; needs user-approved regression-repin.
- `test_reporting.py` ~9 pre-existing failures (matplotlib/backend env issue),
  unrelated.
- `pytest-xdist` not pinned in any requirements file (minor).
- Families still lacking data-mining-bias coverage: `volatility_targeting`.
- Remaining families still lack cost/capacity/regime/borrow/benchmark-aware
  coverage beyond base+multiplicity+protocol sensitivity.

## Approaches already tried / failed (this session)
- None — the macd data-mining-bias test passed on first run. The
  signal_period grid reused the already-pinned PARAM_SENSITIVITY_GRID
  fast=12/slow=26 rows so the result is reproducible rather than hand-tuned.

## One precise next task for the next agent
**Extend parameter-selection/data-mining-bias quantification to a tenth family:**
`volatility_targeting` (volatility-managed strategy, distinct from the
trend-following/breakout/mean-reversion families already covered) on the committed triple
panel. New test file modeled on the TSMOM/SMA/CSMOM/dual_momentum/RSI/zscore/
Donchian/EMA/MACD data-mining-bias tests above:
- Inspect `examples/volatility_targeting_hypothesis.py` (or the strategy
  defaults in `strategy_builder.py`) for a pinned `PARAM_SENSITIVITY_GRID`
  and pick a clean single-axis sub-grid (one param varied, the rest held at
  advertised defaults). Do NOT invent params; reuse an already-pinned grid
  axis where one exists.
- `walk_forward_analysis` with `build_strategy("volatility_targeting", ...)`,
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
