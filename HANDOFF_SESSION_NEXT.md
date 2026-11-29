# Handoff — Next Session

## Prior assignment executed (see HANDOFF_SESSION_CURRENT.md for full evidence)
The assigned "missing dual-momentum triple base test" was already present as
`test_dual_momentum_walk_forward_real_triple_aapl_msft_googl.py` (filename word
order differs). No duplicate was created. Instead the genuine adjacent gap was
filled: added the RSI mean reversion triple-panel base walk-forward test
`test_walk_forward_rsi_mean_reversion_real_triple_aapl_msft_googl.py`
(verified: OK / EXIT 0 twice, deterministic, NOT SUPPORTED).

## One precise next task (bounded, evidence-based, this tree)
**Add a base triple-panel walk-forward test for the simple-momentum parameterization
(`sma_crossover` fast=10 / slow=30) on AAPL/MSFT/GOOGL.**

"simple momentum" is `build_strategy("sma_crossover", ...)` with
`fast_period=10, slow_period=30` (not a separate registry strategy). The SMA
crossover triple base test uses fast=20 / slow=50, so the 10/30 config has no
base triple walk-forward test with pinned OOS metrics. Mirror
`test_walk_forward_rsi_mean_reversion_real_triple_aapl_msft_googl.py` and the
other base-triple tests (`panel_pricing="book"`, 10/30 grid). Probe first to
obtain pinned metrics, then pin with relative tolerance 1e-6 and assert the
honest verdict.

Constraint: committed fixtures only; offline only; run as `python3 <file>`
foreground. No commit unless explicitly asked.

## Alternative high-value tasks (if simple_momentum triple base not preferred)
1. Verify the new RSI triple base test is discovered by the suite runner (no
   naming collision; any test-list/registry picks it up).
2. Confirm `test_walk_forward_cross_family_meta_analysis_real_triple.py` still
   reflects the now-complete base-triple family.

(End of file)