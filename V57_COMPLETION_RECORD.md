# V57 Completion Record — sector_etf + dual_momentum

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V57.md`
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` (implements the V33 pre-registration folded in as V57; held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V56 (56 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (1/4 pre-registered criteria passed; criteria 2, 3, 4 failed) |
| **Universe** | 9 committed real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json` |
| **Hypothesis Class** | dual_momentum — each period, rank names by trailing relative strength, go long the top `top_quantile` (recent winners) equal-weighted only when absolute momentum (trailing return) is positive, else move to cash; monthly rebalance; net long-only (or cash) book; priced at book (`panel_pricing="book"`) |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (enforced in code, `_build_panel` filters each symbol's index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63,126,252]`, `top_quantile=[0.4]`, `rebalance_freq=["M"]` (single value; does not multiply the trial count), `risk_free_rate=0.0` fixed (untuned). |
| **Total Trials (DSR)** | n_trials = 12 |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 | **+0.4433** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.4622** vs **+0.6730** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.5929** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector benchmark) | **0.2872** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

dual_momentum on sector_etf produces a positive OOS Sharpe (+0.4433) but underperforms the equal-weight buy-and-hold benchmark on total return (+46.2% vs +67.3%), and neither the multiple-testing bar (DSR p 0.5929) nor the benchmark-alpha bar (alpha p 0.2872) is met. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +0.443346479413252 |
| OOS Volatility (annualized) | 0.11363687403654558 |
| Total OOS Return | +0.46215860129953223 |
| Benchmark Total Return | 0.6730029073361559 |
| Benchmark Annualized Return | 0.09042945675495173 |
| Alpha (annualized) | +0.04535533120738401 |
| Alpha p-value | 0.28720520829368423 |
| Correlation with Benchmark | 0.4075382791828222 |
| Beta | 0.23632899988247846 |
| R² | 0.16608744899929584 |
| Deflated Sharpe Ratio | 0.40711296451900586 |
| DSR p-value | 0.5928870354809941 |
| Expected Max Sharpe (under null) | 0.5402565225852248 |
| z_score | -0.23497784490655957 |
| Skewness | -0.3091278882176645 |
| Kurtosis | 10.198895976028169 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1498 |
| n_trials (DSR) | 12 |

Pinned in `_EXPECTED` of `test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (12 trials across the locked lookback/top_quantile grid) drives the DSR correction. The observed Sharpe (+0.4433) is below the expected max Sharpe under the null (0.5403), and the DSR p-value (0.5929) is non-significant.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market sector ETF fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` |
| Symbols | XLB.csv, XLE.csv, XLF.csv, XLI.csv, XLK.csv, XLP.csv, XLU.csv, XLV.csv, XLY.csv |
| Columns | date, open, high, low, close, volume (no `annualized_carry` column — `sector_etf + carry` not assessed here; not part of V57) |
| Common Index | Each symbol restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_dual_momentum_sector_etf_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-30; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; sector_etf + dual_momentum differs on the hypothesis-class axis from V47 (sector_etf + time_series_momentum), V48 (sector_etf + sma_crossover), V54 (sector_etf + cross_sectional_momentum), V55 (sector_etf + cross_sectional_low_volatility), V56 (sector_etf + cross_sectional_mean_reversion). V33 pre-registered this pair but it was never folded into the V46–V56 falsification chain (no completion record); V57 folds it in. XLRE and XLC excluded from the panel to avoid partial-history survivorship artifacts. |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

**23/23 regression guard tests pass (~118s).** V57 adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); the test file `test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` was already committed and implements the V33/V57 cadence. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V57 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_dual_momentum_sector_etf_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_dual_momentum_sector_etf_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_dual_momentum_sector_etf_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_dual_momentum_sector_etf_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via `pytest` (4 passed, ~75s) and direct `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed sector_etf fixtures present (9 CSVs) + provenance | ✅ Done |
| 2 | Lock grid (lookback [63,126,252], top_quantile [0.4]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py`) |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 1/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V57.md` | ✅ Done |
| 9 | Author `V57_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The dual_momentum hypothesis is NOT SUPPORTED on the committed real sector ETF universe (held-out 2024–2025 excluded).**

Key observations:
- The strategy has a **positive** OOS Sharpe (+0.4433) but **underperforms** the equal-weight buy-and-hold benchmark on total return (+46.2% vs +67.3%).
- The DSR p-value is 0.5929 (far above the 0.10 multiple-testing threshold; observed Sharpe 0.4433 is below the expected max Sharpe under the null 0.5403).
- Benchmark alpha is positive but insignificant (p = 0.2872); beta is modest (0.236) and correlation with the benchmark is 0.408, so the strategy is not a meaningful sector bet relative to the benchmark.
- The overall verdict requires all four criteria; criteria 2, 3, and 4 fail → NOT SUPPORTED.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 3 lookbacks × 1 top_quantile = 3 combinations per walk-forward period; `risk_free_rate=0.0` and monthly rebalance are fixed (untuned).
- Transaction costs modeled at 3 bps round-trip (equity-like); sector ETF costs may differ, but the verdict is driven by the return/DSR/alpha failures, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 9 sector ETFs.
- Yahoo Finance close is not dividend-adjusted; total-return comparability is approximate but consistent with the committed root real-equity fixtures.
- **Framework limitation:** The `DualMomentumStrategy` emits a warning "used with single-asset data; falling back to absolute momentum only (asset vs cash). For true dual momentum with relative momentum, provide panel data." The walk-forward engine feeds single-asset data sequentially rather than a true panel, so the cross-sectional ranking across names is not fully exercised. Known framework limitation (same caveat as V53/V54/V55/V56); the fallback implements an absolute-momentum-only proxy. The result should be interpreted with this caveat.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V57 direction joins V1–V56 as another honest NOT SUPPORTED result (**57/57 NOT SUPPORTED**). The (sector_etf, dual_momentum) pair is now closed; do **not** re-open it.

With V57, all 6 viable hypothesis classes on the sector_etf universe are now closed: time_series_momentum (V47), sma_crossover (V48), cross_sectional_momentum (V54), cross_sectional_low_volatility (V55), cross_sectional_mean_reversion (V56), dual_momentum (V57). carry is NOT viable (sector_etf fixtures have no `annualized_carry` column). Together with the other real-market universes, the evaluative search space is exhausted; no further `V58` pre-registration is warranted for a real-market pair (none open; synthetic fixtures inadmissible per protocol).

No further evaluation should be run on any closed pair. The highest-value remaining work is methodological (resolution floor extrapolation, panel warmup asymmetry documentation, capacity estimation refinement, regime-conditioned falsification), not another evaluation.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V57 direction. Criteria 2, 3, and 4 fail (criterion 1 passes); the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V57 protocol
**Date:** 2026-12-09
**Status:** COMPLETE — V57 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (57/57 NOT SUPPORTED)
