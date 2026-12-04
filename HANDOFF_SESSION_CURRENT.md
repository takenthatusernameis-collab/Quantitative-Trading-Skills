# Handoff — Donchian breakout parameter-selection (data-mining) bias quantified (7th family)

## What changed
- **Added one test-only file** (additive; no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_donchian_breakout_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"` (per-asset book pricing
  for the per-asset Donchian breakout target book), advertised costs
  (2bp comm + 1bp slip), PIT validation + Deflated Sharpe deflation engaged,
  train=24mo/test=12mo/step=12mo (`n_periods==3`):
  - (a) fixed exit_period=10 (single config, no in-sample selection)
  - (b) pre-registered grid exit_period∈{5,10,20} (the exit_period axis of the
    pinned `PARAM_SENSITIVITY_GRID` in `examples/donchian_breakout_hypothesis.py`
    — rows (20,10)/(20,5)/(20,20) all hold period=20 fixed), with in-sample
    per-window selection; period=20 held fixed.
- Reuses `build_strategy("donchian_breakout", json.dumps(params))` and committed
  fixtures only; no live network.

## What was actually verified
- `python3 <new_file>.py` → **2/2 passed, prints OK**
- `pytest <new_file>.py` → **2 passed, 25s** (only benign pytest.ini `timeout`
  config warnings; unrelated to this file)
- Printed result:
  `[data-mining bias] fixed exit_period=10 oos_sharpe=-0.581925 total_return=-0.726578
  grid exit_period=[5, 10, 20] oos_sharpe=-0.581925 total_return=-0.726578
  selection_bias=+0.000000 fixed_n_trials=3 fixed_p=0.9705925119906685
  grid_n_trials=9 grid_p=0.9780731800742108`
- **Honest finding:** for Donchian breakout, in-sample per-window selection
  stably picked the advertised exit_period=10 in every window, so grid OOS Sharpe
  == fixed OOS Sharpe (selection_bias = 0.0) — selection did NOT inflate OOS here.
  Grid deflated p = 0.978 >= 0.10 → verdict stays NOT SUPPORTED. No profitability
  claim; quantifies selection inflation (here null) and regression-guards deflation.
- `grid n_trials (9) >= fixed n_trials (3)` ✓; PIT "Point-in-time validation
  passed" count == 2 ✓; `bias_controls_engaged` True ✓; both runs n_periods==3 ✓.
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **seven**
families: time_series_momentum, sma_crossover, cross_sectional_momentum,
dual_momentum, rsi_mean_reversion, zscore_mean_reversion, donchian_breakout
(this session).

## What remains unresolved (background, not this task)
- `results/` stale omega regeneration — blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default flip — deferred; needs user-approved regression-repin.
- `test_reporting.py` ~9 pre-existing failures (matplotlib/backend env issue),
  unrelated.
- `pytest-xdist` not pinned in any requirements file (minor).
- Families still lacking data-mining-bias coverage: `ema_crossover`, `macd`,
  `bollinger_bands`, `volatility_targeting`.
- Remaining families still lack cost/capacity/regime/borrow/benchmark-aware
  coverage beyond base+multiplicity+protocol sensitivity.

## Approaches already tried / failed (this session)
- None — the donchian_breakout data-mining-bias test passed on first run. The
  exit_period grid reused the already-pinned PARAM_SENSITIVITY_GRID period=20 rows
  so the result is reproducible rather than hand-tuned. (Note: the prior
  handoff's "next task" — zscore_mean_reversion 6th family — was found already
  implemented and passing at session start; verified, not re-done.)

## One precise next task for the next agent
**Extend parameter-selection/data-mining-bias quantification to an eighth family:**
`bollinger_bands` (mean-reversion family, distinct from the trend/breakout and
momentum families already covered) on the committed triple panel. New test file
modeled on the TSMOM/SMA/CSMOM/dual_momentum/RSI/zscore/Donchian data-mining-bias
tests above:
- Inspect `examples/bollinger_bands_hypothesis.py` (or the closest bollinger
  example) for a pinned `PARAM_SENSITIVITY_GRID` and pick a clean single-axis
  sub-grid (one param varied, the rest held at advertised defaults from
  `strategy_builder.get_strategy_defaults` — bollinger defaults are
  period=20, std_dev=2.0). Do NOT invent params; reuse an already-pinned grid
  axis where one exists.
- `walk_forward_analysis` with `build_strategy("bollinger_bands", ...)`,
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