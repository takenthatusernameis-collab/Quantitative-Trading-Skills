# Handoff — Next Session: Document full falsification chain & decide next research direction

## Context

The held-out evaluation capstone is complete. Both top families (Dual Momentum,
Z-Score Mean Reversion grid) fail on genuinely out-of-sample data (Jan–Dec 2025).
The walk-forward OOS Sharpe signals (0.95 and 0.49) did not persist.

## Immediate Task

1. **Generate a consolidated falsification report** (markdown) that documents:
   - All 15 families: in-sample hypothesis → walk-forward benchmark-aware results (pinned) → held-out (top-2 only)
   - Honest conclusion: no family survives the full chain
   - Methodological lessons: pre-registration, multiple-testing correction, held-out evaluation

2. **Decide next research direction** (pre-register before implementing):
   - Capacity/turnover diagnostics for top-2 on held-out (measurement only, no optimization)
   - Different asset universe (futures, ETFs, international equities)
   - Different hypothesis class (carry, volatility risk premium, macro)
   - Cross-asset/class ensemble approaches

## Files to Reference

- `skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py` — consolidated walk-forward runner
- `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py` — held-out evaluation
- `HANDOFF_SESSION_CURRENT.md` — this session's evidence

## Constraints

- Do not re-use the held-out period (Jan–Dec 2025) for any further testing.
- Pre-register all criteria before running any new evaluation.
- No tuning to force SUPPORT.
- Keep `panel_warmup=False` default.

## Success Criteria

- One reproducible markdown report summarizing the full falsification chain.
- One pre-registered next hypothesis (or explicit decision to pause/redirect).
- All existing regression guards still pass.