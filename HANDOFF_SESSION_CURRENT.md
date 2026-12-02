# Handoff — Session — EMA crossover benchmark-aware triple falsification test ADDED

## Prior assignment executed
The assigned task (handoff option 1: "New hypothesis + falsification test … add a
walk-forward falsification test with honest NOT SUPPORTED/SUPPORTED verdict") is
COMPLETE (this session).

## What changed
- Added `skills/quantitative-backtesting/tests/test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`.
  - New benchmark-aware walk-forward falsification test for the `ema_crossover`
    strategy on the committed triple panel (AAPL / MSFT / GOOGL) vs MSFT buy-and-hold.
  - Config: train 24 / test 12 months, step 12; pre-registered 2x2 grid
    (fast 12/20 x slow 26/50, N=12 trials); book panel pricing; 2 bps commission +
    1 bps slippage; `apply_deflation=True`, `validate_pit=True`.
  - Fills a real gap: EMA previously had only single-asset
    (`test_walk_forward_ema_crossover_real_aapl.py`) and protocol-sensitivity
    coverage — no triple-panel, benchmark-aware, multiple-testing-corrected test.
- Added a matching entry to the `### tests/` list in `SKILL.md`.
- No engine code touched. No `results/` churn. Working tree otherwise clean.

## Verified (evidence)
- `python3 test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py` → `OK`.
- `pytest` on the new file → 2 passed.
- Focused regression subset (`test_walk_forward_ema_crossover_real_aapl.py`,
  `..._time_series_momentum_benchmark_aware_...`, `..._dual_momentum_benchmark_aware_...`)
  → 6 passed.
- `git status --porcelain` shows only the new test (untracked) + `SKILL.md` (modified).

## Honest result (pinned, NOT SUPPORTED)
- oos_sharpe = +0.5733, total_oos_return = +0.6851 vs benchmark_total_return = +0.3607
  (raw total return BEATS buy-and-hold MSFT).
- deflated_sharpe p-value = 0.6860 (>= 0.10) and benchmark alpha p-value = 0.5009 (>= 0.05).
- Verdict: NOT SUPPORTED — the raw outperformance is not statistically distinguishable
  from the multiple-testing / benchmark-corrected null. No profitability claim.

## Approaches that failed this session (do not repeat blindly)
- `volatility_targeting` on the triple panel: returns a per-asset DataFrame signal with
  no book accessor, so `walk_forward_analysis` book mode reports `periods_with_position=0`
  (net-exposure collapses to ~0). Not fixable without engine changes → abandoned as
  out-of-scope. `macd` / `bollinger_bands` behave the same way on the panel.

## One precise next task (bounded, evidence-based, this tree)
Add the symmetric benchmark-aware triple falsification test for `sma_crossover`
(`test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`),
mirroring the EMA test just added. Probe first: `walk_forward_analysis` book mode on
the triple with `sma_crossover` (fast 20 / slow 50) works (3 periods with positions,
oos_sharpe ~ +0.132, total ~ -0.040 at 24/12/12 in a quick probe) — pin the exact
metrics from a clean run, keep the honest NOT SUPPORTED/SUPPORTED verdict, do not tune
to force SUPPORT. `sma_crossover` currently has only a custom-harness triple test
(`test_walk_forward_sma_crossover_real_triple_aapl_msft_googl.py`), not a
`walk_forward_analysis` benchmark-aware one.

## Constraints
- No commit unless the user explicitly asks. Offline; committed fixtures only.
- Do not modify engine code unless the root cause is in the library.
- Default `panel_warmup=False` must not change (190+ session artifacts).

(End of file)