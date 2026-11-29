# Handoff — Next Session

## Prior assignment executed (see HANDOFF_SESSION_CURRENT.md for full evidence)
The walk-forward protocol sensitivity audit was verified ALREADY COMPLETE
(5 files, 23 tests, 0 failures, all NOT SUPPORTED).

This session executed backlog task #2: added a pinned regime-aware capacity
trend test across TSMOM / cross-sectional momentum / dual-momentum /
zscore mean-reversion to
`skills/quantitative-backtesting/tests/test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`.
Both tests in the file pass and are deterministic (EXIT 0, offline, committed
fixtures only). `git diff --stat`: 1 file, ~150 lines added; no existing
assertions touched; nothing committed.

## One precise next task (bounded, evidence-based, this tree)
**Broader walk-forward family regression guard.**

Run the non-protocol-sensitivity walk-forward tests directly with `python3`
and confirm no regressions (every verdict NOT SUPPORTED; all exit 0). Targets
on the committed AAPL/MSFT/GOOGL triple panel:
- `test_walk_forward_sma_crossover_real_triple_aapl_msft_googl.py`
- `test_walk_forward_cross_sectional_momentum_real_triple.py`
- `test_walk_forward_time_series_momentum_real_triple.py`
- `test_walk_forward_dual_momentum_real_triple_aapl_msft_googl.py`
- `test_walk_forward_zscore_multi_pair_real_triple.py`

Constraint: Committed fixtures only; offline only; run tests as `python3 <file>`
foreground. Each test is slow (~30–60s+); budget time accordingly. No commit
unless explicitly asked.

## Alternative high-value tasks (if regression guard not preferred)
1. **Deflated alpha multiple-testing robustness**: Romano-Wolf stepdown test for
   the cross-sectional momentum DAR pipeline (note: `test_walk_forward_cross_sectional_momentum_multiplicity_control_real_triple_aapl_msft_googl.py`
   already applies `romano_wolf_stepdown` to CSM — verify whether a separate DAR
   pipeline test adds coverage or is redundant).
2. **Borrow cost realism sweep**: `test_cross_sectional_momentum_borrow_funding_cost_sweep_real_triple_aapl_msft_googl.py`
   already exists — verify coverage before adding a new sweep.

(End of file)
