# Handoff — Next Session

## Prior assignment executed (see HANDOFF_SESSION_CURRENT.md for full evidence)
Fixed stale omega-ratio artifacts in `examples/example_panel_output/`:
- `metrics.json` omega_ratio: 2.4406999132837495 → 0.9397069433666663
- `tear_sheet_summary.json` omega_ratio: 2.4406999132837495 → 0.9397069433666663
Surgical edit only (no timestamp/plot churn); all verification tests green.

The `results/` directory mentioned in HANDOFF_SESSION_185.md contains no active
omega-carrying artifacts (archived experiments only). No action needed there.

## One precise next task (bounded, evidence-based, this tree)
**Walk-forward protocol sensitivity audit**

Verify that `test_walk_forward_*_protocol_sensitivity_*` tests cover all
strategy families and document any gaps in multiplicity control coverage.

Evidence/starting points:
- `test_walk_forward_sma_crossover_protocol_sensitivity_real_triple_aapl_msft_googl.py`
- `test_walk_forward_ema_crossover_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_bollinger_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_donchian_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_macd_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_rsi_mean_reversion_protocol_sensitivity_real_triple_aapl_msft_googl.py`
- `test_walk_forward_zscore_multi_pair_protocol_sensitivity_real_triple.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_triple_summary.py`
- `test_walk_forward_dual_momentum_protocol_sensitivity_real_triple_aapl_msft_googl.py`
- `test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py`
- `test_walk_forward_time_series_momentum_protocol_sensitivity_real_triple.py`
- `test_walk_forward_kelly_criterion_protocol_sensitivity_real_aapl.py`

Deliverable: A markdown table in `docs/` (or root) mapping each strategy family to:
- Protocol sensitivity test file(s)
- Whether it uses triple-panel (AAPL/MSFT/GOOGL) or single/pair
- Multiplicity control method (family-wise, Romano-Wolf, etc.)
- Any missing coverage (e.g., no triple-panel test, no Romano-Wolf)

Constraint: Committed fixtures only; offline only; run tests as `python3 <file>`.

## Alternative high-value tasks (if protocol audit not preferred)
1. **Cross-method capacity comparison**: Extend
   `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`
   to include regime-aware capacity trends across TSMOM, CSM, dual-momentum,
   mean-reversion.
2. **Deflated alpha multiple-testing robustness**: Add a Romano-Wolf stepdown test
   for the cross-sectional momentum DAR pipeline (mirrors
   `test_romano_wolf_stepdown.py` for TSMOM).
3. **Borrow cost realism sweep**: Add parameterized sweep over borrow-rate
   multipliers (1x, 2x, 5x) for short-capable TSMOM walk-forward and document
   capacity impact.

(End of file)