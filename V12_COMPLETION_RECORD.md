# V12 Completion Record — Real Index-ETF Cross-Sectional Low-Volatility (Defensive)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V12.md`
**Prior Chain:** V1–V11 (11 universes, 45 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (all four pre-registered criteria failed) |
| **Universe** | 6 real US index ETFs (SPY, QQQ, IWM, EFA, EEM, VNQ) — fresh Yahoo Finance fetch, sha256-pinned |
| **Hypothesis Class** | Cross-Sectional Low-Volatility (Defensive) — long bottom-vol-quantile / short top-vol-quantile, monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01 to 2025-12-31 (excluded in code, verified by dedicated test) |
| **Parameter Grid (Locked)** | `lookback ∈ {63, 126, 252}`, `long_quantile=0.2`, `short_quantile=0.35`, `rebalance_freq="M"` |
| **Total Trials (DSR)** | 12 (3 lookbacks × 4 walk-forward periods) |
| **OOS Observations** | 1,498 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **−0.7719** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **−0.1158** vs **+0.3679** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 | **0.9991** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 | **0.6065** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results)

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | −0.771942660004675 |
| OOS Volatility (annualized) | 0.051044212247537704 |
| Total OOS Return | −0.11581486960147724 |
| Benchmark Total Return | 0.3679286844324432 |
| Benchmark Annualized Return | 0.05411787921027944 |
| Alpha (annualized) | −0.008938752905920182 |
| Alpha p-value | 0.6064617126467973 |
| Correlation with Benchmark | −0.5604857532001365 |
| Beta | −0.14422292074094686 |
| R² | 0.3141442795403242 |
| Deflated Sharpe Ratio | 0.0009032032834095371 |
| DSR p-value | 0.9990967967165905 |
| Expected Max Sharpe (under null) | 0.50566752616982 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1,498 |
| n_trials (DSR) | 12 |

---

## 4. Walk-Forward Periods

| Period | Train Window | Test Window | Best Lookback | Test Sharpe | Position Bars |
|--------|--------------|-------------|---------------|-------------|---------------|
| 1 | 2015-01 → 2016-12 | 2017-01 → 2017-12 | 63 | −0.831 | 187 |
| 2 | 2016-01 → 2017-12 | 2018-01 → 2018-12 | 63 | −1.492 | 244 |
| 3 | 2017-01 → 2018-12 | 2019-01 → 2019-12 | 63 | −0.867 | 252 |
| 4 | 2018-01 → 2019-12 | 2020-01 → 2020-12 | 63 | −0.559 | 248 |
| 5 | 2019-01 → 2020-12 | 2021-01 → 2021-12 | 63 | −0.062 | 250 |
| 6 | 2020-01 → 2021-12 | 2022-01 → 2022-12 | 63 | −0.366 | 251 |

All 6 periods selected `lookback=63` as optimal (shortest lookback in grid). The strategy consistently underperformed the equal-weight buy-and-hold benchmark.

---

## 5. Regime Analysis (Point-in-Time)

The strategy was tested across market regimes detected on the benchmark index:

| Regime | Observations | Strategy Sharpe | Benchmark Sharpe |
|--------|--------------|-----------------|------------------|
| bull_high | 756 | −0.395 | +0.180 |
| bear_high | 281 | −0.901 | −0.239 |
| sideways_high | 148 | **+1.168** | +0.056 |
| bull_low | 114 | +0.363 | +0.011 |
| unknown | 199 | N/A | N/A |

- **Regime Robustness:** Moderate (positive Sharpe in 2/4 regimes, but wide spread: best +1.168 vs worst −0.901)
- **Dominant Regime:** bull_high (756 obs, strategy Sharpe −0.395)
- The strategy only outperformed in the sideways_high regime (148 observations), which is a minority of the sample.

---

## 6. Capacity & Execution Diagnostics

| Metric | Value |
|--------|-------|
| Gross Book Exposure (avg) | 0.626 |
| Net Exposure (avg) | −0.125 |
| Gross Turnover (avg per bar) | 0.0251 |
| Framework Turnover (net-exposure) | 0.00067 |
| Book Return (before costs) | −0.1058 |
| Framework Return (before costs) | −0.0749 |
| Reported Return (after 3 bps costs) | −0.1158 |
| Cost Drag (total) | 0.0309 (30.9 bps) |
| Return Gap (book vs framework) | 0.186 bps/bar |

The book pricing mode captures the true per-asset long/short book return. The net-exposure pricing convention used by the framework understates both the gross book exposure and the cost drag.

---

## 7. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Yahoo Finance chart API (v8/finance/chart) |
| Fetch Timestamp | 2026-12-06T23:16:59.248888Z |
| Fetch Parameters | start=2015-01-01, end=2025-12-31, interval=1d, events=div,splits |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/` |
| Provenance File | `PROVENANCE_INDEX_ETF_REAL.json` (sha256-pinned per symbol) |
| Common Index | Verified identical across all 6 symbols (2765 rows, 2015-01-02 to 2025-12-30) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_held_out_excluded` |
| Survivorship | All 6 index ETFs persist; no delisting bias; intersection is availability artifact only |
| No Reuse | Synthetic root fixtures (`real_market_data/*.csv`, seed=12345) NOT used; sector ETFs, futures, FX, crypto, commodity ETFs, single-name equities NOT used |

---

## 8. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

All 23 regression guard tests pass. The V12 evaluation does not introduce any silent changes to the backtest infrastructure.

---

## 9. Test Suite (V12 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_cslv_index_etf_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_cslv_index_etf_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_cslv_index_etf_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_cslv_index_etf_metrics_pinned` | ✅ passed (regression guard) |

---

## 10. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Fetch 6 index ETFs via `data_loader.fetch_ohlcv_yahoo` | ✅ Done (2026-12-06) |
| 2 | Commit `PROVENANCE_INDEX_ETF_REAL.json` with sha256 pins | ✅ Done |
| 3 | Verify common index identical; fill Section 9 | ✅ Done |
| 4 | Implement `cross_sectional_low_volatility` builder + unit test | ✅ Done (in `strategy_builder.py`, registered) |
| 5 | Lock grid (Section 8) | ✅ Done (pre-registration) |
| 6 | Implement benchmark-aware walk-forward test | ✅ Done (`test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py`) |
| 7 | Execute walk-forward with locked grid | ✅ Done |
| 8 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 9 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 10 | Confirm all regression guards pass | ✅ Done (Section 8) |

---

## 11. Honest Assessment & Limitations

**The cross-sectional low-volatility (defensive) hypothesis is NOT SUPPORTED on the real US index-ETF cross-section (2015–2023, held-out 2024–2025 excluded).**

Key observations:
- The strategy consistently lost money (−11.6% total OOS return) while the equal-weight buy-and-hold benchmark gained +36.8%.
- The OOS Sharpe is negative (−0.77), the DSR p-value is 0.999 (no evidence against the null of zero skill), and the benchmark alpha is negative with p-value 0.61.
- The strategy selected the shortest lookback (63 days) in all 6 walk-forward periods, suggesting the volatility signal is noisy and the "defensive" tilt does not persist.
- Regime analysis shows the strategy only works in sideways-high-volatility regimes (148 observations, 9.9% of sample), but fails in bull and bear regimes which dominate the sample.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid was limited to 3 lookbacks × 1 quantile pair; other quantile choices (e.g., 0.1/0.4) were not tested.
- Transaction costs were modeled at 3 bps round-trip (equity-like); actual index-ETF costs may be lower (1–2 bps), but this would not change the verdict given the magnitude of underperformance.
- The benchmark is equal-weight buy-and-hold of the 6 ETFs; a cap-weighted benchmark (dominated by SPY/QQQ) would have returned even more, widening the gap.

---

## 12. Next Steps (Per Falsification Chain Protocol)

The V12 direction joins V1–V11 as another honest NOT SUPPORTED result (now 12 universes, 48 evaluations, all NOT SUPPORTED).

Per the decision rule, continuation requires a **fresh pre-registration for a genuinely distinct direction** (new universe, new hypothesis class, or both) differing on at least one axis from all 12 prior directions, with:
- Real-market fixtures (fresh fetch, sha256-pinned)
- Exact criteria, clean held-out period
- Costs/book pricing/`panel_warmup=False`
- Honest NOT SUPPORTED over tuned SUPPORT
- All regression guards passing

**Candidate next directions (not pre-registered, for consideration):**
- Real single-name equity cross-section (different universe, same class)
- Cross-sectional carry on index ETFs (same universe, different class)
- Time-series low-volatility / volatility risk premium on index ETFs (same universe, different class)
- Cross-sectional momentum on a new real universe (e.g., global equity index futures)

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V12 direction. All criteria failed; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V12 protocol
**Date:** 2026-12-07
**Status:** COMPLETE — V12 ADDS 1 UNIVERSE + 1 CLASS TO THE FALSIFICATION CHAIN (12/12 NOT SUPPORTED)