# Handoff — volatility_targeting parameter-selection (data-mining) bias quantified (10th family, complete)

## What changed
- **Added one test-only file** (additive; no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_volatility_targeting_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"` (per-asset book
  pricing for the per-asset volatility-targeting target), advertised costs
  (2bp comm + 1bp slip), PIT validation + Deflated Sharpe deflation engaged,
  train=24mo/test=12mo/step=12mo (`n_periods==3`):
  - (a) fixed target_vol=0.15, lookback=63 (single config, no in-sample
    selection) -- the advertised volatility-targeting setting
  - (b) pre-registered grid target_vol∈{0.10, 0.15, 0.20} (the target_vol axis
    of the pinned `PARAM_SENSITIVITY_GRID` in
    `examples/volatility_targeting_hypothesis.py` — rows (0.10,63)/(0.15,63)/
    (0.20,63) all hold lookback=63 fixed), with in-sample per-window
    selection; lookback=63 held fixed.
- Reuses `build_strategy("volatility_targeting", json.dumps(params))` and
  committed fixtures only; no live network.

## What was actually verified
- `python3 <new_file>.py` → **2/2 passed, prints OK**
- `pytest <new_file>.py` → **2 passed, 5.06s** (only benign pytest.ini
  `timeout` config warnings; unrelated to this file)
- Printed result:
  `[data-mining bias] fixed target_vol=0.15 lookback=63 oos_sharpe=-0.089638
  total_return=-0.140349 grid target_vol=[0.1, 0.15, 0.2] lookback=63
  oos_sharpe=-0.074888 total_return=-0.228144 selection_bias=+0.014751
  fixed_n_trials=3 fixed_p=0.7180044409774702 grid_n_trials=9
  grid_p=0.7445018683217322`
- **Honest finding:** for volatility_targeting, in-sample per-window selection
  picked a slightly better target_vol than the advertised setting in
  aggregate, so grid OOS Sharpe > fixed OOS Sharpe (selection_bias =
  +0.0148) — selection did NOT inflate OOS into profitability; both Sharpe
  estimates are negative. Grid deflated p = 0.7445 >= 0.10 → verdict stays
  NOT SUPPORTED. No profitability claim; quantifies selection inflation (here
  small/positive) and regression-guards deflation.
- `grid n_trials (9) >= fixed n_trials (3)` ✓; PIT "Point-in-time validation
  passed" count == 2 ✓; `bias_controls_engaged` True ✓; both runs
  n_periods==3 ✓.
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **ten**
families: time_series_momentum, sma_crossover, cross_sectional_momentum,
dual_momentum, rsi_mean_reversion, zscore_mean_reversion, donchian_breakout,
ema_crossover, macd, volatility_targeting (this session).

## What remains unresolved (background, not this task)
- `results/` stale omega regeneration — blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default flip — deferred; needs user-approved regression-repin.
- `test_reporting.py` ~9 pre-existing failures (matplotlib/backend env
  issue), unrelated.
- `pytest-xdist` not pinned in any requirements file (minor).
- Remaining families still lack cost/capacity/regime/borrow/benchmark-aware
  coverage beyond base+multiplicity+protocol sensitivity.

## Approaches already tried / failed (this session)
- None — the volatility_targeting data-mining-bias test passed on first run.
  The target_vol grid reused the already-pinned PARAM_SENSITIVITY_GRID
  lookback=63 rows so the result is reproducible rather than hand-tuned.

## One precise next task for the next agent
**Read-only `panel_warmup` protocol sweep across signal families** (SMA
crossover, time-series momentum, dual momentum, multi-pair z-score) on the
committed triple (AAPL/MSFT/GOOGL) at pinned lookbacks, comparing
`--panel-warmup` ON vs OFF. Confirm (a) the warmup-delta direction per family
and (b) whether any cell flips sign. Report exact numbers; write outputs to
`/tmp`; do NOT change defaults or pinned tests. Source pinned configs/verdicts
from `test_walk_forward_*_protocol_sensitivity*` files. See
`HANDOFF_SESSION_WARMUP_IMPACT.md`.

Constraints: offline; committed fixtures only; `panel_warmup=False` unchanged;
do NOT weaken any multiplicity/cost/PIT criterion; do not commit unless
explicitly asked.
