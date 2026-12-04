# Handoff — SMA→CSMOM→dual_momentum parameter-selection (data-mining) bias quantified (4th family)

## What changed
- **Added one test-only file** (additive; no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"`, `panel_warmup=False`,
  advertised costs (2bp comm + 1bp slip), PIT validation + Deflated Sharpe
  deflation engaged, `top_quantile=0.5`, `risk_free_rate=0.0`:
  - (a) fixed lookback=189 (single config, no in-sample selection)
  - (b) pre-registered grid lookback∈{189,252,280} (the lookback axis of the
    pinned `PARAM_SENSITIVITY_GRID` in
    `test_dual_momentum_param_sensitivity_real_triple`) with in-sample
    per-window selection

## What was actually verified (offline, committed fixtures, direct python3 + pytest)
- New test → **2/2 passed, prints OK** (pytest: `2 passed, 12 warnings in 22.86s`)
- `[data-mining bias] fixed lookback=189 oos_sharpe=+0.984368 total_return=+0.242503
  grid lookbacks=[189, 252, 280] oos_sharpe=+0.984368 total_return=+0.242503
  selection_bias=+0.000000 fixed_n_trials=2 fixed_p=0.11304708127000951
  grid_n_trials=2 grid_p=0.11304708127000951`
- **Honest finding:** in-sample selection is *stable* on this panel — every
  walk-forward window picks lookback 189 — so grid OOS Sharpe == fixed-189 OOS
  Sharpe and measured selection bias is 0.0. Selection does NOT inflate OOS here;
  deflation still keeps the verdict NOT SUPPORTED (grid p=0.113 >= 0.10).
- The grid cell reproduces the pinned protocol-sensitivity (24,12,12) numbers
  exactly (sharpe 0.9844, tot 0.2425, p 0.1130, n_trials 2) → independent
  cross-check the new test is wired to the same verified config.
- Fixed lookback=252 is degenerate on (24,12,12) (no OOS position → oos_sharpe
  None), which is why fixed=189 (shortest grid member, matching the CSMOM test's
  "fixed = shortest member" pattern) is the correct baseline.
- The 12 pytest warnings are the pre-existing benign "single-asset fallback"
  UserWarning from walk_forward.py:884 (same as the protocol-sensitivity test);
  panel-level results are correct and match pinned values.
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **four**
families: time_series_momentum (pre-existing), sma_crossover, cross_sectional_momentum,
dual_momentum (this session). All confirm selection changes (or, for dual_momentum,
does not change) raw OOS Sharpe while Deflated Sharpe deflation honestly reports
NOT SUPPORTED.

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
- None — the dual_momentum data-mining-bias test passed on first run (numbers
  probed before writing the test; grid reused the already-pinned param-sensitivity
  lookback axis so the result is reproducible rather than hand-tuned; fixed=252
  was probed and rejected as degenerate before choosing fixed=189).

## One precise next task for the next agent
**Extend parameter-selection/data-mining-bias quantification to a fifth family:**
`rsi_mean_reversion` (or `zscore_mean_reversion`) on the committed triple panel.
New test file modeled on the TSMOM/SMA/CSMOM/dual_momentum tests above:
- fixed: single pre-registered config vs a pre-registered grid of the parameter
  the family is most sensitive to (inspect
  `test_rsi_mean_reversion_param_sensitivity_real_triple*` /
  `test_walk_forward_rsi_mean_reversion_*` and `build_strategy("rsi_mean_reversion", ...)`
  param names — do NOT invent params; reuse an already-pinned grid where one exists).
- `walk_forward_analysis` with `build_strategy(<family>, ...)`, `param_grid={...}`,
  train=24mo/test=12mo/step=12mo, `panel_pricing="book"`, `apply_deflation=True`,
  `validate_pit=True`, advertised costs (2bp+1bp).
- Assert: both runs pass PIT (stdout count==2), n_periods==3, bias_controls_engaged
  True, grid n_trials >= fixed n_trials, print selection_bias = grid OOS Sharpe −
  fixed OOS Sharpe, assert grid deflated p_value >= 0.10 (verdict stays NOT
  SUPPORTED).
- Verify with `python3 tests/<new_file>.py` → 2/2 passed, OK (and via pytest).
Constraints: offline; committed fixtures only; `panel_warmup=False` unchanged;
do NOT weaken any multiplicity/cost/PIT criterion; verdicts must remain NOT
SUPPORTED; do not commit unless explicitly asked.