# Handoff — Session 195 — Added benchmark-aware WALK-FORWARD falsification test for RSI mean reversion on the triple (AAPL/MSFT/GOOGL)

## Prior assignment executed
`HANDOFF_SESSION_CURRENT.md` / `HANDOFF_SESSION_NEXT.md` left one precise next
task: *add a benchmark-aware walk-forward falsification test for RSI mean
reversion on the committed triple panel (AAPL/MSFT/GOOGL)*, mirroring the
just-added simple-momentum benchmark-aware triple test and the existing RSI
pair benchmark-aware test. Done.

## What changed (1 new file, uncommitted — no commit without user request)
- **New** `skills/quantitative-backtesting/tests/test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`
  - `build_strategy("rsi_mean_reversion", …)` with the advertised params
    `period=14, oversold=30, overbought=70, neutral=50` (single-combo grid,
    `n_trials = n_periods = 4`).
  - `walk_forward_analysis` on the AAPL/MSFT/GOOGL panel, `panel_pricing="book"`,
    commission 2 bps + slippage 1 bps, train/test/step = 12/12/12 months,
    `benchmark=` MSFT buy-and-hold, `apply_deflation=True`, `validate_pit=True`.
  - Two tests: (1) run/structure + honest falsification criteria (NOT SUPPORTED),
    (2) regression guard pinning observed metrics at rel tol 1e-3, verdict pinned
    NOT SUPPORTED (no tuning to force SUPPORT).
- No engine code touched. No other files changed (the test run regenerated
  `results/simple_momentum_hypothesis.json`'s timestamp; reverted to keep a clean tree).

## The honest result (captured by running first, never tuned)
| metric | value |
|---|---|
| oos_sharpe | 0.14885 ( > 0 ) |
| total_oos_return | -0.07910 ( << benchmark ) |
| benchmark_total_return (MSFT B&H) | 1.10026 |
| alpha | 0.09551 (p = 0.68611) |
| correlation_with_benchmark | -0.01426 |
| deflated_sharpe_ratio | 0.35554 (p = 0.64446, n_trials 4) |
| n_periods / periods_with_position / n_observations | 4 / 4 / 997 |

Falsification criteria: `oos_sharpe_gt_zero`=True; `oos_total_return_gt_benchmark`,
`deflated_sharpe_pvalue_lt_0.10`, `benchmark_alpha_pvalue_lt_0.05` all **False** →
verdict **NOT SUPPORTED**. No profitability claim.

## Verified (exact)
- `python3 tests/test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py` → **OK**.
- `python3 -m pytest tests/test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py -q` → **2 passed** (3.5 s).
- `python3 -m pytest tests/ -k rsi_mean_reversion -q` → **41 passed, 1870 deselected** (229 s).
- `python3 -m pytest tests/ -k simple_momentum -q` → **36 passed, 1875 deselected** (284 s).
- `python3 -m py_compile <new test>` → OK. `git status` clean except the new file.

## Environment note (differs from prior handoffs)
- This runtime had **no pandas/numpy/pytest and no nix**. Installed via
  `python3 -m pip install -r skills/quantitative-backtesting/requirements.txt pytest`
  (succeeded; network was available this session). `pytest` via `python3 -m pytest`.
- `background_process` runs in a separate FS namespace — use foreground `python3`.

## Approaches already failed / cautions (do not repeat)
- Do NOT pin placeholder metrics — always run first and capture real values.
- `deflated_sharpe_pvalue` lives under the dsr key `"p_value"` (not `"deflated_sharpe_pvalue"`).
- The pair RSI benchmark test pins `n_observations` as float `997.0`; the triple
  run also yields 997 observations / 4 trials (int-compared equal to float).
- Do NOT use `_vol` regime names for capacity/returns runs (detector emits non-`_vol`).

## What remains unresolved (background, not this task)
- No strategy in the base family shows a confirmed edge: all benchmark-aware
  walk-forward triple tests (dual, simple, rsi) return NOT SUPPORTED; DSR p-values
  all ≫ 0.10 and none beat MSFT buy-and-hold on this window.
- `results/` stale omega regeneration and any `panel_warmup` default change remain
  blocked/needs-approval (unchanged from prior handoffs).
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests;
  retirement is cosmetic/deferred.

## One precise next task for the next agent
**Add a benchmark-aware WALK-FORWARD falsification test for time-series momentum
(TSMOM) on the committed triple (AAPL/MSFT/GOOGL) vs the MSFT buy-and-hold
benchmark** — the last base-family strategy lacking a benchmark-aware triple guard.
- Gap evidence: `test_walk_forward_time_series_momentum_real_triple_aapl_msft_googl.py`
  exists with NO benchmark comparison; benchmark-aware triple walk-forward tests
  already exist for dual / simple / rsi momentum but NOT for TSMOM.
- Strategy: `build_strategy("time_series_momentum", json.dumps(params))`; defaults
  `lookback=252, allow_short=False` (strategy_builder.py:1944). The non-benchmark
  triple TSMOM test uses `PARAM_GRID={"lookback":[126,189,252]}` with
  train/test/step = **24/12/12** (the 252-day lookback needs the longer train
  window) — mirror that protocol, not 12/12/12.
- Deliverable: `test_walk_forward_time_series_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
  with `panel_pricing="book"`, 3 bp costs, MSFT benchmark, `apply_deflation=True`,
  `validate_pit=True`; honest NOT SUPPORTED verdict; pinned metrics (rel tol)
  captured by running first, never tuned to force SUPPORT.
- Verify: `python3 -m pytest <new test> -q` passes; `-k time_series_momentum` and
  `-k simple_momentum` stay green. Revert any test-generated timestamp churn in
  `results/`. Do NOT commit unless the user explicitly asks.

## Working tree
Uncommitted (per no-commit-without-request rule): one new test file
`skills/quantitative-backtesting/tests/test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`.
No secrets/caches. Next agent: inspect `git status` before checkpointing.