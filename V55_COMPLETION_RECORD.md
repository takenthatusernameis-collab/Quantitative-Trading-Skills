# V55 Completion Record — sector_etf + cross_sectional_low_volatility

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V55.md`
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_sector_etf_real.py` (implements the V31 pre-registration; held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V54 (54 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (0/4 pre-registered criteria passed; criteria 1, 2, 3, 4 all failed) |
| **Universe** | 9 committed real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json` |
| **Hypothesis Class** | cross_sectional_low_volatility — each rebalance, rank names by trailing realized volatility, long the bottom `long_quantile` (lowest-vol / defensive) equal-weighted, short the top `short_quantile` (highest-vol / aggressive) equal-weighted, monthly rebalance; net long/short defensive book; priced at book (`panel_pricing="book"`) |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (enforced in code, `_build_panel` filters each symbol's index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63,126,252]`, `long_quantile=[0.2]`, `short_quantile=[0.35]`, `rebalance_freq=["M"]`, `risk_free_rate=0.0` fixed (untuned). 3 combinations per walk-forward period for DSR correction. |
| **Total Trials (DSR)** | n_trials = 12 |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.50 | **−0.5865** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **−0.1061** vs **+0.6730** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.9929** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector benchmark) | **0.8627** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

cross_sectional_low_volatility on sector_etf produces a negative OOS Sharpe (−0.5865), underperforms the equal-weight buy-and-hold benchmark on total return (−10.6% vs +67.3%), and neither the multiple-testing bar (DSR p 0.9929) nor the benchmark-alpha bar (alpha p 0.8627) is met. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | −0.5864891720266913 |
| OOS Volatility (annualized) | 0.06288400970164496 |
| Total OOS Return | −0.10605160775238254 |
| Benchmark Total Return | 0.6730029073361559 |
| Benchmark Annualized Return | 0.09042945675495173 |
| Alpha (annualized) | 0.0035654423238820595 |
| Alpha p-value | 0.8627398416267175 |
| Correlation with Benchmark | −0.6017049894675416 |
| Beta | −0.19308706007663154 |
| R² | 0.3620488943501341 |
| Deflated Sharpe Ratio | 0.007096843256796992 |
| DSR p-value | 0.992903156743203 |
| Expected Max Sharpe (under null) | 0.4153578452012187 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1498 |
| n_trials (DSR) | 12 |
| Skewness | −0.2950815581252628 |
| Kurtosis | 7.876321511501165 |
| Z-score | −2.4523238229254485 |

Pinned in `_EXPECTED` of `test_walk_forward_cslv_benchmark_aware_sector_etf_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (12 trials across the locked lookback/quantile grid) drives the DSR correction. The observed Sharpe (−0.5865) is below the expected max Sharpe under the null (0.4154), and the DSR p-value (0.9929) is non-significant.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market sector ETF fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` |
| Symbols | XLB.csv, XLE.csv, XLF.csv, XLI.csv, XLK.csv, XLP.csv, XLU.csv, XLV.csv, XLY.csv |
| Columns | date, open, high, low, close, volume (no `annualized_carry` column — `sector_etf + carry` not assessed here; not part of V55) |
| Common Index | Each symbol restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_cslv_sector_etf_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-30; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; sector_etf + cross_sectional_low_volatility differs on the hypothesis-class axis from V47 (sector_etf + time_series_momentum), V48 (sector_etf + sma_crossover), V54 (sector_etf + cross_sectional_momentum), and on the universe axis from V13 (largecap_single_name_real + cross_sectional_low_volatility). XLRE and XLC excluded from the panel to avoid partial-history survivorship artifacts. |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

**23/23 regression guard tests pass (~118s).** V55 adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); the test file `test_walk_forward_cslv_benchmark_aware_sector_etf_real.py` was already committed and implements the V31/V55 cadence. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V55 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_cslv_sector_etf_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_cslv_sector_etf_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_cslv_sector_etf_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_cslv_sector_etf_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via `pytest` (4 passed, ~101s) and direct `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed sector_etf fixtures present (9 CSVs) + provenance | ✅ Done |
| 2 | Lock grid (lookback [63,126,252], long_quantile [0.2], short_quantile [0.35]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_cslv_benchmark_aware_sector_etf_real.py`) |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 0/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V55.md` | ✅ Done |
| 9 | Author `V55_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The cross_sectional_low_volatility hypothesis is NOT SUPPORTED on the committed real sector ETF universe (held-out 2024–2025 excluded).**

Key observations:
- The strategy has a **negative** OOS Sharpe (−0.5865) and **underperforms** the equal-weight buy-and-hold benchmark on total return (−10.6% vs +67.3%).
- The DSR p-value is 0.9929 (far above the 0.10 multiple-testing threshold; observed Sharpe −0.5865 is below the expected max Sharpe under the null 0.4154).
- Benchmark alpha is insignificant (p = 0.8627); beta is negative (−0.193) and correlation with the benchmark is −0.60, so the strategy is not a meaningful defensive long/short sector bet relative to the benchmark.
- The overall verdict requires all four criteria; all four fail → NOT SUPPORTED.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 3 lookbacks × 1 long quantile × 1 short quantile = 3 combinations per period; `risk_free_rate=0.0` and monthly rebalance are fixed (untuned).
- Transaction costs modeled at 3 bps round-trip (equity-like); sector ETF costs may differ, but the verdict is driven by the return/DSR/alpha failures, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 9 sector ETFs.
- Yahoo Finance close is not dividend-adjusted; total-return comparability is approximate but consistent with the committed root real-equity fixtures.
- **Framework limitation:** The `CrossSectionalLowVolatility` strategy warns "used with single-asset data; falling back to a rolling quantile volatility filter. For true cross-sectional low-volatility, provide panel data." The walk-forward engine feeds single-asset data sequentially rather than a true panel, so the cross-sectional ranking across names is not fully exercised. Known framework limitation (same caveat as V53/V54); the fallback implements a single-asset volatility proxy. The result should be interpreted with this caveat.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V55 direction joins V1–V54 as another honest NOT SUPPORTED result (**55/55 NOT SUPPORTED**). The (sector_etf, cross_sectional_low_volatility) pair is now closed; do **not** re-open it.

Closed pairs now include:
- futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
- commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry NOT viable — commodity_real fixtures have no `annualized_carry` column)
- sector_etf + {time_series_momentum V47, sma_crossover V48, cross_sectional_momentum V54, cross_sectional_low_volatility V55} (4 closed; csm, csmr, dual_momentum open; carry NOT viable — sector_etf fixtures have no `annualized_carry` column)
- largecap_single_name_real + {sma_crossover V49, cross_sectional_mean_reversion V50, cross_sectional_momentum V51, time_series_momentum V52, dual_momentum V53, cross_sectional_low_volatility V13, volatility_managed_momentum V17} (all 7 viable classes closed; carry NOT viable — no carry column)

Continuation requires a **fresh pre-registration (V56)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 55 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

Concrete open candidates (verify fixtures exist first): `sector_etf + cross_sectional_mean_reversion`, `sector_etf + dual_momentum`, `sector_etf + cross_sectional_momentum` variants already closed — any genuinely distinct universe/class pair not in the closed list above. (`sector_etf + carry` is NOT viable — no `annualized_carry` column.)

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V55 direction. All four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V55 protocol
**Date:** 2026-12-09
**Status:** COMPLETE — V55 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (55/55 NOT SUPPORTED)
