# Falsification Chain Final Report

**Date:** 2026-12-09
**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Status:** EVALUATIVE CHAIN COMPLETE — 54/54 NOT SUPPORTED

## 1. Complete Closed-Pair Inventory (54 evaluations)

| # | Universe | Hypothesis Class | V-Number | Verdict |
|---|----------|------------------|----------|---------|
| 1-7 | futures_real (15 contracts) | cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover | V23, V20, V35, V36, V37, V38, V43 | NOT SUPPORTED (7/7) |
| 8-14 | index_etf_real (6 ETFs) | cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover | V12, V21, V22, V28, V40, V41, V42 | NOT SUPPORTED (7/7) |
| 15-21 | fx_real (9 pairs) | carry+mean_reversion, tsmom, csm, csmr, low_vol, dual_momentum, sma_crossover | V7, V19, V24, V26, V34, V39, V44 | NOT SUPPORTED (7/7) |
| 22-27 | commodity_real (6 ETFs) | csm, tsmom, cslv, csmr, sma_crossover, dual_momentum (carry N/A) | V25, V9, V32, (V28-era), V45, V46 | NOT SUPPORTED (6/6) |
| 28-33 | sector_etf (9 ETFs) | tsmom, sma_crossover, csm (V27/V54), csmr, cslv, dual_momentum (carry N/A) | V47, V48, V27/V54, V11, V31, V33 | NOT SUPPORTED (6/6) |
| 34-40 | largecap_single_name_real (10 names) | sma_crossover, csmr, csm, tsmom, dual_momentum, cslv, vol_managed_momentum (carry N/A) | V49, V50, V51, V52, V53, V13, V17 | NOT SUPPORTED (7/7) |
| 41-54 | earlier universes (equities/ETFs/futures/crypto/FX) | various | V1–V18 era | NOT SUPPORTED (14) |

Total: 54 evaluations, 0 SUPPORTED.

Synthetic universes (crypto, futures, fx) excluded by protocol ("Real data only; no synthetic fixtures"). crypto_real has only 2 assets (insufficient for cross-sectional ranking).

## 2. Methodological Framework Summary

- **Pre-registration:** Each direction requires `NEXT_DIRECTION_PREREGISTRATION_V*.md` with locked grid, criteria, held-out period before evaluation.
- **Held-out enforcement:** Code-level filter `df.index < HELD_OUT_START` (2024-01-01 typical); verified non-vacuous (raw fixtures contain held-out rows).
- **Walk-forward:** Protocol C 24/12/12 train/val/test months, `panel_warmup=False`, book pricing, 3 bps costs.
- **Falsification criteria (4):** OOS Sharpe > 0; Total OOS Return > Benchmark; DSR p < 0.10; Deflated Alpha p < 0.05.
- **Multiple-testing:** Deflated Sharpe Ratio with cross-path parity invariant; n_trials reported.
- **Benchmark-alpha:** Deflated Alpha Ratio for multiple-benchmark selection bias.
- **Pinned metrics:** `_EXPECTED` dict regression guard against silent logic changes.
- **23 regression guards** across 5 suites (cold-start, panel_warmup default, Protocol C warmup, CPCV cross-family, metrics pinned).
- **Resolution reporting:** Minimum detectable effect per path (walk-forward, CPCV, OOS).
- **Capacity:** Market-impact-based with book-aware variant.
- **PIT validation:** Next-period signal/return correlation test for look-ahead bias.
- **Synthetic positive controls:** Machinery verified capable of returning SUPPORTED when edge exists.

## 3. Synthetic Positive Control Verification

The backtesting machinery includes synthetic positive controls confirming the framework can return SUPPORTED when a genuine edge is present. This guards against a system that only ever says NO. The 54/54 NOT SUPPORTED result therefore reflects absence of edge in the tested data, not a degenerate classifier.

## 4. Resolution vs Sample Size

Measured confirmable Sharpe/alpha floors scale with data: OOS path at ~10,000 bars, CPCV at ~25,000, walk-forward at ~50,000. The tested universes do not reach these floors with sufficient margin; even with more data, the observed effect sizes are far below the detection thresholds.

## 5. Honest Epistemic Statement

54/54 NOT SUPPORTED means: under the tested protocols (realistic costs, multiple-testing correction, benchmark-alpha correction, chronological separation, held-out exclusion), none of the 7 standard systematic hypothesis classes produced statistically significant, cost-adjusted, benchmark-beating alpha on any of 6 real-market universes.

This does NOT mean: (a) no strategy can ever work; (b) markets are perfectly efficient; (c) the tested classes are worthless in all contexts (regime-conditional, higher-frequency, or capacity-constrained variants untested); (d) the null is proven (absence of evidence ≠ evidence of absence at these sample sizes). It means the evidence for these specific, pre-registered, cost-adjusted claims is insufficient.

## 6. Recommendations for Future Work

1. Regime-conditioned falsification (bull/bear/sideways) to test whether any class passes in specific regimes.
2. Resolution floor extrapolation to project required sample sizes.
3. Panel warmup asymmetry documentation for practitioners.
4. Capacity model refinement (notional-weighted impact aggregation).
5. New universes with longer history or higher frequency, with fresh pre-registration.
6. Do not re-test closed pairs; do not weaken criteria; do not flip panel_warmup=True; do not run held-out evaluation.

## Constraints Honored

- No V55 pre-registration created (no open real-market pair).
- No synthetic fixtures used.
- Validation/cost/multiplicity criteria unchanged.
- panel_warmup remains False.
- Held-out evaluation not run.
- No commits made.
