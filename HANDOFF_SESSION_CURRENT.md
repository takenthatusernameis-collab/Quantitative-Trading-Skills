# Handoff — SMA crossover parameter-selection (data-mining) bias quantified

## What changed
- **Added one test-only file** (additive, no engine/fixture/existing-test edits):
  `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py`
- Compares out-of-sample performance of two walk-forward runs on the committed
  triple panel (AAPL/MSFT/GOOGL), `panel_pricing="book"`, `panel_warmup=False`,
  advertised costs (2bp comm + 1bp slip), PIT validation + Deflated Sharpe
  deflation engaged:
  - (a) fixed fast=10/slow=30 (single config, no in-sample selection)
  - (b) pre-registered grid fast∈{10,15} × slow∈{20,30,40} (6 valid combos,
    cartesian) with in-sample per-window selection

## What was actually verified (offline, committed fixtures, direct python3)
- New test → **2/2 passed, prints OK**
- `[data-mining bias] fixed fast=10/slow=30 oos_sharpe=-0.264542
  total_return=-0.437151 | grid oos_sharpe=-0.077224 total_return=-0.333159
  selection_bias=+0.187318 | fixed_n_trials=3 fixed_p=0.969958 grid_n_trials=18
  grid_p=0.975410`
- In-sample selection inflated raw OOS Sharpe by +0.1873; deflation keeps both
  verdicts NOT SUPPORTED (fixed p=0.970, grid p=0.975, both >= 0.10).
- Tree clean apart from the new untracked test file; nothing else modified.

## Coverage now
Parameter-selection / data-mining-bias quantification exists for **two**
families: time_series_momentum (pre-existing) and sma_crossover (this session).
Both confirm selection changes raw OOS Sharpe while Deflated Sharpe deflation
honestly reports NOT SUPPORTED.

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
- None — baseline TSMOM selection-bias test confirmed green, then the SMA variant
  was added and passes on first run.

## One precise next task for the next agent
**Extend parameter-selection/data-mining-bias quantification to a third family:**
`cross_sectional_momentum` on the committed triple panel. New test file modeled
on the TSMOM and SMA tests above:
- fixed: single pre-registered CSMOM config (lookback from the committed
  CSMOM study, e.g. the triple's lookback 60) vs grid of lookbacks
  (e.g. {20, 60, 120}, matching the CSMOM protocol-sensitivity grid)
- `walk_forward_analysis` with `build_strategy("cross_sectional_momentum", ...)`,
  `param_grid={"lookback": [...]}`, train=24mo/test=12mo/step=12mo,
  `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`
- Assert: both runs pass PIT, n_periods==3, bias_controls_engaged True,
  grid n_trials >= fixed n_trials, print selection_bias = grid OOS Sharpe − fixed
  OOS Sharpe, assert grid deflated p_value >= 0.10 (verdict stays NOT SUPPORTED).
- Verify with `python3 tests/<new_file>.py` → 2/2 passed, OK.
Constraints: offline; committed fixtures only; `panel_warmup=False` unchanged;
do NOT weaken any multiplicity/cost/PIT criterion; verdicts must remain NOT
SUPPORTED; do not commit unless explicitly asked.
