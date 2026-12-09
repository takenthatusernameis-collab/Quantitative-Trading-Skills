# V44 Completion Record — fx_real + sma_crossover

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V44.md`
**Prior Chain:** V1–V43 (43 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (0/4 pre-registered criteria passed; all four failed) |
| **Universe** | 10 committed real FX spot pairs (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/`, provenance in `PROVENANCE_FX_REAL.json` |
| **Hypothesis Class** | sma_crossover — per-pair fast/slow SMA crossover (fast=20, slow=50); long when fast > slow, flat otherwise; per-pair target priced at book (`panel_pricing="book"`); equal-weight mean of per-pair positions; monthly rebalance via walk-forward step |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 1 bps round-trip (0.5 bps commission + 0.5 bps slippage, matching the V7/V19 fx_real convention), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (held-out 2024–2025), enforced in code (`_build_panel` filters common index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `fast_period=20`, `slow_period=50` (fixed; no tuning grid — no parameter search influences the result) |
| **Total Trials (DSR)** | 6 |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **−0.0157** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **−0.0837** vs **+0.0348** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.7219** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold FX benchmark) | **0.9483** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

Interpretation caution: sma_crossover on fx_real underperforms the equal-weight buy-and-hold FX benchmark on both OOS Sharpe (−0.0157 vs > 0 required) and total return (−8.4% vs +3.5%), and clears neither the multiple-testing bar (DSR p 0.7219) nor the benchmark alpha bar (p 0.9483). Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | −0.015724348432565295 |
| Total OOS Return | −0.08371860530748032 |
| Benchmark Total Return | 0.03479418230176523 |
| DSR p-value | 0.721928824755336 |
| Alpha p-value | 0.9482943216639914 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_trials (DSR) | 6 |

Pinned in `_EXPECTED` of `test_walk_forward_sma_crossover_benchmark_aware_fx_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (6 trials across the single locked fast/slow configuration) drives the DSR correction. The observed Sharpe (−0.0157) does not clear any criterion.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market FX spot fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` |
| Symbols | AUDJPY.csv, AUDUSD.csv, EURGBP.csv, EURJPY.csv, EURUSD.csv, GBPUSD.csv, NZDUSD.csv, USDCAD.csv, USDCHF.csv, USDJPY.csv |
| Common Index | Intersection across all 10 symbols, restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_sma_crossover_fx_real_held_out_excluded` (raw fixtures contain held-out rows; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed V1–V43 pair; fx_real + sma_crossover was not previously evaluated (closed fx_real classes: cross_sectional_momentum V24, time_series_momentum V19, carry+mean_reversion V7, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39) |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |

**23/23 regression guard tests pass.** V44 adds one additive test file only (`test_walk_forward_sma_crossover_benchmark_aware_fx_real.py`); no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`) was modified. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V44 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_sma_crossover_fx_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_sma_crossover_fx_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_sma_crossover_fx_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_sma_crossover_fx_real_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via direct `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed fx_real fixtures present (10 CSVs) | ✅ Done |
| 2 | Lock grid (fast=20, slow=50) and costs (1 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Implement benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_sma_crossover_benchmark_aware_fx_real.py`) |
| 4 | Execute walk-forward with locked grid; pin `_EXPECTED` from first deterministic run | ✅ Done (NOT SUPPORTED, 0/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `V44_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The sma_crossover hypothesis is NOT SUPPORTED on the committed real FX spot universe (held-out 2024–2025 excluded).**

Key observations:
- Negative OOS Sharpe (−0.0157) and underperforms equal-weight buy-and-hold on total return (−8.4% vs +3.5%).
- DSR p-value 0.7219 (above 0.10 multiple-testing threshold) and benchmark alpha p-value 0.9483 (above 0.05) → all four criteria fail → NOT SUPPORTED.
- Overall verdict requires all four criteria.

**Limitations:**
- Held-out period (2024–2025) not evaluated per pre-registration (only triggered on SUPPORTED).
- Single locked configuration (fast=20, slow=50); no parameter search, so no data-mining from tuning, but limited robustness coverage across lookbacks.
- Costs modeled at 1 bps round-trip (fx convention); the verdict is driven by DSR/alpha significance failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 10 FX spot pairs.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V44 direction joins V1–V43 as another honest NOT SUPPORTED result (**44/44 NOT SUPPORTED**). The (fx_real, sma_crossover) pair is now closed; do **not** re-open it.

Continuation requires a **fresh pre-registration (V45)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 44 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

See closed-pair lists in `NEXT_DIRECTION_PREREGISTRATION_V43.md`/`NEXT_DIRECTION_PREREGISTRATION_V44.md` (HANDOFF_SESSION_CURRENT.md closed list: futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} and index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover}, plus fx_real classes V7/V19/V24/V26/V34/V39).

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V44 direction. All four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V44 protocol
**Date:** 2026-12-08
**Status:** COMPLETE — V44 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (44/44 NOT SUPPORTED)


---

## Correction Addendum (2026-12-09) — Panel-Book Normalization

This record's metrics were originally computed with per-asset book weights
returned unnormalized (raw +1/0/−1 units), leveraging book-priced panel
returns by up to N×. The strategy's `generate_target_weights` now returns
`position / n_assets`, restoring the documented `sum(w) == signal` contract
(guard: `tests/test_panel_book_normalization_regression.py`); `_EXPECTED`
for this evaluation was re-pinned to the corrected run. Corrected headline
metrics:

| OOS Sharpe | −0.7456 |
| Total OOS Return | +0.008080 vs benchmark +0.034794 |
| Alpha p-value | 0.9483 |
| DSR p-value | 0.9934 |

**Verdict unchanged: NOT SUPPORTED** — on the corrected run the DSR and
benchmark-alpha criteria still fail (see p-values above), so the conjunction
required for SUPPORTED still does not hold. No parameter was changed and no
threshold was moved. Detailed per-period tables above were computed under
the old leverage and are superseded by the re-pinned `_EXPECTED` in the
test file.
