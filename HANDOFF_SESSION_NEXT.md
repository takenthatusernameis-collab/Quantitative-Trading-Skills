# Handoff — Next Session

## Prior assignment executed (this session)
Handoff option 1 (new hypothesis + walk-forward falsification test) is DONE. Added
`skills/quantitative-backtesting/tests/test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`
(EMA crossover, triple panel AAPL/MSFT/GOOGL vs MSFT buy-and-hold, book pricing,
train 24 / test 12, 2x2 pre-registered grid, DSR + benchmark alpha). Verdict pinned
NOT SUPPORTED (raw total return +68.5% beats benchmark +36.1%, but DSR p=0.686 and
alpha p=0.501 are insignificant). Test passes (pytest 2 passed); focused regression
subset 6 passed; no engine change; no `results/` churn. See `HANDOFF_SESSION_CURRENT.md`.

## One precise next task (bounded, evidence-based, this tree)
Add the symmetric benchmark-aware triple falsification test for `sma_crossover`:
`test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`,
mirroring the EMA test. `walk_forward_analysis` book mode on the triple with
`sma_crossover` (fast 20 / slow 50) works (3 periods with positions). Pin exact
metrics from a clean run; keep an honest verdict; do not tune to force SUPPORT.
`sma_crossover` currently has only a custom-harness triple test, not a
`walk_forward_analysis` benchmark-aware one.

## Constraints
No commit unless asked; offline; committed fixtures only; do not modify engine code
unless the root cause is in the library; `panel_warmup=False` default must not change
without regression-repin + user approval.

## What remains unresolved (background)
- No base-family strategy shows a confirmed edge: benchmark-aware walk-forward triple
  tests return NOT SUPPORTED; DSR p-values all >> 0.10.
- `volatility_targeting` / `macd` / `bollinger_bands` cannot be priced on the triple
  panel (per-asset DataFrame signal, no book accessor → `periods_with_position=0`);
  needs engine work, out of scope.
- `results/` stale omega regeneration (blocked offline); `panel_warmup` default change
  (needs regression-repin + user approval).

(End of file)