# Handoff — Next Session

## Prior assignment executed (this session)
Added and verified the benchmark-aware WALK-FORWARD falsification test for
time-series momentum (TSMOM) on the triple (AAPL/MSFT/GOOGL) vs MSFT buy-and-hold:
`test_walk_forward_time_series_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
→ standalone OK, pytest 2 passed; `-k time_series_momentum` 39 passed,
`-k simple_momentum` 36 passed. Honest verdict NOT SUPPORTED. No commit. See
`HANDOFF_SESSION_196.md`.

## One precise next task (bounded, evidence-based, this tree)
Add a benchmark-aware WALK-FORWARD falsification test for cross-sectional
momentum on the committed triple (AAPL/MSFT/GOOGL) vs the MSFT buy-and-hold
benchmark — a genuine gap:
- `test_walk_forward_cross_sectional_momentum_real_triple_aapl_msft_googl.py`
  exists (walk-forward triple, NO benchmark): strategy
  `build_strategy("cross_sectional_momentum", …)`, `PARAM_GRID` lookback=[10,20],
  top_quantile=[0.4], bottom_quantile=[0.2], train/test/step = 12/12/12.
- `test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
  exists (benchmark-aware triple, but NOT walk-forward).
- No `test_walk_forward_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`.
- Deliverable: that file, mirroring the TSMOM/simple-momentum benchmark-aware
  walk-forward triple tests: book pricing, 3 bp costs, MSFT benchmark,
  apply_deflation=True, validate_pit=True; honest NOT SUPPORTED verdict; pinned
  metrics (rel tol) captured by running first, never tuned to force SUPPORT.
- Verify: `python3 -m pytest <new test> -q` passes; `-k cross_sectional` and
  `-k time_series_momentum` stay green. Revert any `results/` timestamp churn.
  Do NOT commit unless the user explicitly asks.
- (Alternative equally-valid gap: sma_crossover — walk-forward triple has no
  benchmark; benchmark-aware triple is not walk-forward.)

## Constraints
- Do not commit unless the user explicitly asks. Offline; committed fixtures only.
- Do not modify engine code unless the root cause is in the library.
- `pytest` via `python3 -m pytest`; pass a larger tool timeout (>120 s) for
  family sweeps (e.g. `-k simple_momentum` ~253 s).
- Revert any test-generated timestamp churn in `results/` before checkpointing.
- Default `panel_warmup=False` must not change (190+ session artifacts).

## What remains unresolved (background, not this task)
- No base-family strategy shows a confirmed edge: all benchmark-aware
  walk-forward triple tests (dual, simple, rsi, tsmom) return NOT SUPPORTED.
- `results/` stale omega regeneration (blocked offline) and `panel_warmup`
  default change (needs regression-repin + user approval).
- Root scratch probes duplicate committed tests; retirement is cosmetic/deferred.

(End of file)