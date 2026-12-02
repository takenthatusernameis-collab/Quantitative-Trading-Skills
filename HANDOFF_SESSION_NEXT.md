# Handoff — Next Session

## Prior assignment executed (this session)
SMA crossover benchmark-aware triple falsification test is DONE: added
`skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`
(`sma_crossover`, triple panel AAPL/MSFT/GOOGL vs MSFT buy-and-hold, book pricing,
train 24 / test 12 / step 12, 2x2 pre-registered grid fast 20/30 x slow 50/80,
DSR + benchmark alpha). Pinned metrics from a clean run:
oos_sharpe 0.2922, total_oos_return 0.1897, benchmark_total_return 0.3607,
alpha_pvalue 0.8275, deflated_sharpe_pvalue 0.8915, n_trials 12, n_periods 3.
Verdict pinned NOT SUPPORTED (raw Sharpe positive but total return does not beat
buy-and-hold MSFT; both corrected criteria fail). Test passes (`pytest` 2 passed);
focused regression subset (new SMA + EMA triple + existing SMA custom-harness
triple) 6 passed. No engine change; no `results/` churn. See `HANDOFF_SESSION_CURRENT.md`.

## One precise next task (bounded, evidence-based, this tree)
Add a positive-control / framework-validity test proving `walk_forward_analysis`
book-mode benchmark-aware walk-forward CAN return SUPPORTED when a genuine edge
exists, so the all-NOT-SUPPORTED body (EMA, SMA, tsmom, dual_momentum) is
interpretable as evidence of no edge rather than an underpowered framework.
- Probe first: deterministic trending synthetic panel (alternating rising/falling
  drift regimes), price a per-asset crossover signal via
  `walk_forward_analysis(panel_pricing="book", benchmark=..., apply_deflation=True,
  validate_pit=True)`; assert SUPPORTED with effect present and NOT SUPPORTED with
  effect removed.
- Evidence/constraints: `scripts/generate_positive_control_data.py` documents a
  synthetic control construction but targets `falsifiable_hypothesis_example`,
  not `walk_forward_analysis` — adapt the idea, don't reuse the file directly.
  Offline; synthetic only; committed fixtures preferred; no engine changes; do not
  tune real-data tests to force SUPPORT.

## Constraints
No commit unless asked; offline; committed fixtures only; do not modify engine code
unless the root cause is in the library; `panel_warmup=False` default must not
change without regression-repin + user approval.

## What remains unresolved (background)
- `volatility_targeting` / `macd` / `bollinger_bands` cannot be priced on the
  triple panel (periods_with_position=0); needs engine work, out of scope.
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).

(End of file)
