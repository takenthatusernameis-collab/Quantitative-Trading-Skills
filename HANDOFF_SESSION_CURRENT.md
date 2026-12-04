# Handoff — SMA→CSMOM parameter-selection (data-mining) bias quantified (3rd family)

## What changed
- **Added one test-only file** (additive; no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"`, `panel_warmup=False`,
  advertised costs (2bp comm + 1bp slip), PIT validation + Deflated Sharpe
  deflation engaged, asymmetric quantiles top 0.4 / bottom 0.2:
  - (a) fixed lookback=60 (single config, no in-sample selection)
  - (b) pre-registered grid lookback∈{60,126,252} (the same grid pinned in
    `test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple`)
    with in-sample per-window selection

## What was actually verified (offline, committed fixtures, direct python3 + pytest)
- New test → **2/2 passed, prints OK** (pytest: `2 passed, 12 warnings in 49.85s`)
- `[data-mining bias] fixed lookback=60 oos_sharpe=-0.366920 total_return=-0.072829
  grid lookbacks=[60, 126, 252] oos_sharpe=-0.673710 total_return=-0.107436
  selection_bias=-0.306790 fixed_n_trials=3 fixed_p=0.974084 grid_n_trials=6
  grid_p=0.998753`
- The grid cell reproduces the pinned protocol-sensitivity (24,12,12) numbers
  exactly (sharpe -0.6737, tot -0.1074, p 0.9988, n_trials 6) → independent
  cross-check that the new test is wired to the same verified config.
- Here selection made raw OOS Sharpe *worse* (bias -0.3068); deflation keeps both
  verdicts NOT SUPPORTED (fixed p=0.974, grid p=0.999, both >= 0.10).
- The 12 pytest warnings are the pre-existing benign "single-asset fallback"
  UserWarning from walk_forward.py:884 (same as the protocol-sensitivity test);
  panel-level results are correct and match pinned values.
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **three**
families: time_series_momentum (pre-existing), sma_crossover (prior session),
cross_sectional_momentum (this session). All confirm selection changes raw OOS
Sharpe while Deflated Sharpe deflation honestly reports NOT SUPPORTED.

## What remains unresolved (background, not this task)
- `results/` stale omega regeneration — blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default flip — deferred; needs user-approved regression-repin.
- `test_reporting.py` ~9 pre-existing failures (matplotlib/backend env issue),
  unrelated.
- `pytest-xdist` not pinned in any requirements file (minor).
- Many families still lack cost/capacity/regime/borrow/benchmark-aware coverage
  beyond base+multiplicity+protocol sensitivity.

## Approaches already tried / failed (this session)
- None — the CSMOM data-mining-bias test passed on first run (numbers probed
  before pinning assertions; grid reused the already-pinned protocol grid so the
  result is reproducible rather than hand-tuned).

## One precise next task for the next agent
**Extend parameter-selection/data-mining-bias quantification to a fourth family:**
`dual_momentum` on the committed triple panel. New test file modeled on the
TSMOM/SMA/CSMOM tests above:
- fixed: single pre-registered dual_momentum config vs a pre-registered grid of
  the parameter the family is most sensitive to (inspect
  `test_dual_momentum_param_sensitivity_real_triple_aapl_msft_googl.py` and
  `test_walk_forward_dual_momentum_*` for the pinned lookback / grid and the
  `build_strategy("dual_momentum", ...)` param names — do NOT invent params).
- `walk_forward_analysis` with `build_strategy("dual_momentum", ...)`,
  `param_grid={...}`, train=24mo/test=12mo/step=12mo, `panel_pricing="book"`,
  `apply_deflation=True`, `validate_pit=True`, advertised costs (2bp+1bp).
- Assert: both runs pass PIT (stdout count==2), n_periods==3, bias_controls_engaged
  True, grid n_trials >= fixed n_trials, print selection_bias = grid OOS Sharpe −
  fixed OOS Sharpe, assert grid deflated p_value >= 0.10 (verdict stays NOT
  SUPPORTED).
- Verify with `python3 tests/<new_file>.py` → 2/2 passed, OK (and via pytest).
Constraints: offline; committed fixtures only; `panel_warmup=False` unchanged;
do NOT weaken any multiplicity/cost/PIT criterion; verdicts must remain NOT
SUPPORTED; do not commit unless explicitly asked.