# Handoff — Session 210: Protocol C cross-family comparison closed as underpowered scaffold

## Decision made

**Close out Protocol C cross-family comparison as an explicitly underpowered methodological scaffold.** Do not pursue new data acquisition or panel expansion.

## Evidence basis

The joint Romano-Wolf stepdown + power adequacy artifact (`test_cpcv_protocol_c_joint_stepdown_and_power`) records, in one combined traceability record:

- **Stepdown**: n_observations=232, n_rejected=0, p_values=[0.125, 0.37, 0.33, 0.36], adjusted_p=[0.125, 0.37, 0.37, 0.37]
- **Power**: all 4 families have MDE (1.48–1.73) >> observed Sharpe (−0.12 to 1.47); power gaps 0.26–1.60
- **Joint unfalsifiability**: `joint_unfalsifiable_at_n5_folds = true` (all power gaps > 0 AND n_rejected == 0)

All 8 tests pass (baseline 8/8). No profitability, robustness, or significance claim is made.

## Why not expand the panel

1. **Offline-only constraint**: Only 3 committed real-market fixtures exist (AAPL, MSFT, GOOGL, 2020–2025, ~1507 bars each). Adding symbols requires live Yahoo Finance fetches — not offline.

2. **Time-horizon limitation**: 6 years of daily data fundamentally bounds independent observations. CPCV n_splits=5 already extracts maximum folds from this span. Cross-sectional expansion (more symbols) does not linearly increase effective sample size due to temporal dependence and shared market regime.

3. **Methodological honesty**: The scaffold's value is demonstrating *correct procedure* (Romano-Wolf FWER control + power adequacy + joint unfalsifiability statement) under known limitations. Pretending more symbols would yield "adequate" power would contradict the repository's principle: *"When data or computation is unavailable, state the exact limitation and preserve a reproducible next step instead of inventing results."*

## What the scaffold delivers (durable methodological value)

- Reproducible CPCV-based cross-family comparison with proper purging/embargo
- Romano-Wolf stepdown across families controlling FWER (not naive per-family testing)
- Power adequacy assessment via `test_resolution`/`minimum_detectable_sharpe` vs observed OOS Sharpe
- Joint unfalsifiability statement combining both: all families underpowered AND no rejections
- Regression guard: 8/8 tests pass, asserting non-vacuity, finite Sharpe, structural validity of both artifacts
- All code additive; no existing logic modified; offline-only; committed fixtures only

## Remaining unresolved (by design)

- Cross-family superiority/inference: **not supported** at n=5 folds, 6-year panel, 3 symbols
- `panel_warmup` default remains False
- No committed verdicts beyond NOT SUPPORTED

## Next agent task (if any)

No further work on Protocol C cross-family comparison is needed. The scaffold is complete-as-scaffold. Future sessions should:
- Reference this joint artifact as a methodological template for cross-family comparison
- Apply the same pattern (CPCV + Romano-Wolf stepdown + power adequacy + joint unfalsifiability) to any new hypothesis family set with adequate data
- Not re-open this comparison unless a materially larger, point-in-time-correct panel becomes available with explicit provenance

## Context pointers

- Test file: `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py` (8 tests, all PASS)
- Joint test: `test_cpcv_protocol_c_joint_stepdown_and_power` (lines 371–511)
- `romano_wolf_stepdown`: `skills/quantitative-backtesting/scripts/utils.py:2852`
- `cpcv_analysis` / `test_resolution`: `skills/quantitative-backtesting/scripts/walk_forward.py:5782` / `5503`
- Prior handoffs: `HANDOFF_SESSION_209.md` (joint artifact), `HANDOFF_SESSION_208.md` (power), `HANDOFF_SESSION_207.md` (stepdown)

(End of file - total 78 lines)