# Handoff — Next Session: Pre-register next research direction (pause on this universe)

## Context

The consolidated falsification chain report (`FALSIFICATION_CHAIN_REPORT.md`) is
complete. All 15 families on AAPL/MSFT/GOOGL are NOT SUPPORTED across
in-sample → walk-forward → held-out. The held-out period (Jan–Dec 2025) is now
contaminated and must not be re-used. No family warrants further optimization on
this universe.

## Immediate Task

Write `NEXT_DIRECTION_PREREGISTRATION.md` pre-registering the next research
direction. Choose exactly one of:

1. Capacity/turnover diagnostics for the top-2 (Dual Momentum, Z-Score Mean
   Reversion grid) on a **fresh** held-out split — not Jan–Dec 2025 (contaminated).
   Measurement only (book turnover, gross/net exposure, capacity estimates),
   no optimization.
2. A different asset universe (futures, ETFs, international equities) with
   committed fixtures.
3. A different hypothesis class (carry, volatility risk premium, macro).

The file must record:
- The chosen direction and why (evidence from FALSIFICATION_CHAIN_REPORT.md)
- Exact pre-registered criteria (DSR p<0.10, alpha p<0.05, total return >
  benchmark return, OOS Sharpe > 0 — all must pass for SUPPORTED)
- Exact excluded/held-out data period (must not overlap any data used so far)
- Costs (3 bps RT), pricing (`panel_pricing="book"`), benchmark
- Constraint: honest NOT SUPPORTED over tuned SUPPORT
- Constraint: `panel_warmup=False` default

## Files to Reference

- `FALSIFICATION_CHAIN_REPORT.md` — full falsification chain and pinned numbers
- `skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py`
- `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`

## Constraints

- Do not commit unless explicitly asked.
- Do not re-use the held-out period (Jan–Dec 2025).
- Do not run any evaluation until the pre-registration is written.
- No tuning to force SUPPORT.
- Keep `panel_warmup=False` default.
- All existing regression guards must still pass.

## Success Criteria

- `NEXT_DIRECTION_PREREGISTRATION.md` exists with one chosen direction, exact
  criteria, exact excluded data, costs/pricing/benchmark stated.
- All existing regression guards still pass.
- No evaluation run before pre-registration is complete.

(End of file - total 65 lines)
