# V14 Completion Record — Real Large-Cap Single-Name Equity Cross-Sectional Mean Reversion (Reversal)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V14.md`
**Prior Chain:** V1–V13 (13 universes, 52 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (3/4 pre-registered criteria failed) |
| **Universe** | 10 real US large-cap single-name equities (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD) — fresh Yahoo Finance fetch, sha256-pinned (committed in V13) |
| **Hypothesis Class** | Cross-Sectional Mean Reversion (Relative-Strength Reversal) — long bottom-return-quantile / short top-return-quantile, monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01 to 2025-12-31 (excluded in code, verified by dedicated test) |
| **Parameter Grid (Locked)** | `lookback ∈ {63, 126, 252}`, `long_quantile=0.2`, `short_quantile=0.3`, `rebalance_freq="M"` |
| **Total Trials (DSR)** | 12 (3 lookbacks × 4 walk-forward periods) |
| **OOS Observations** | 1,498 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **−1.2549** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **−0.3457** vs **+1.8330** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 | **0.99998** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 | **0.0287** | **PASS** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results)

**Note:** Criterion 4 (benchmark alpha) passes, but criteria 1–3 fail. The overall verdict requires all four criteria to pass.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | −1.254910793116324 |
| OOS Volatility (annualized) | 0.07079410198328175 |
| Total OOS Return | −0.3456935393030649 |
| Benchmark Total Return | 1.8329793847250606 |
| Benchmark Annualized Return | 0.19145688533025584 |
| Alpha (annualized) | −0.06345621822640136 |
| Alpha p-value | 0.028724597354726922 |
| Correlation with Benchmark | −0.08583451123073997 |
| Beta | −0.026766498161082803 |
| R² | 0.007367563318219972 |
| Deflated Sharpe Ratio | 1.8287529382210455e-05 |
| DSR p-value | 0.9999817124706178 |
| Expected Max Sharpe (under null) | 0.4360722279986755 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1,498 |
| n_trials (DSR) | 12 |

---

## 4. Walk-Forward Periods

| Period | Train Window | Test Window | Best Lookback | Test Sharpe | Position Bars |
|--------|--------------|-------------|---------------|-------------|---------------|
| 1 | 2015-01 → 2016-12 | 2017-01 → 2017-12 | 63 | −1.573 | 187 |
| 2 | 2016-01 → 2017-12 | 2018-01 → 2018-12 | 63 | −1.248 | 244 |
| 3 | 2017-01 → 2018-12 | 2019-01 → 2019-12 | 63 | −1.593 | 252 |
| 4 | 2018-01 → 2019-12 | 2020-01 → 2020-12 | 63 | −1.495 | 248 |
| 5 | 2019-01 → 2020-12 | 2021-01 → 2021-12 | 63 | −0.961 | 250 |
| 6 | 2020-01 → 2021-12 | 2022-01 → 2022-12 | 63 | −1.012 | 251 |

All 6 periods selected `lookback=63` as optimal (shortest lookback in grid). The strategy consistently underperformed the equal-weight buy-and-hold benchmark.

---

## 5. Regime Analysis (Point-in-Time)

The strategy was tested across market regimes detected on the benchmark index:

| Regime | Observations | Strategy Sharpe | Benchmark Sharpe |
|--------|--------------|-----------------|------------------|
| bull_high | 590 | −0.941 | +0.182 |
| bull_low | 169 | **+1.152** | +0.011 |
| sideways_high | 100 | −1.564 | +0.056 |
| bear_high | 305 | −1.429 | −0.239 |
| sideways_low | 99 | −2.553 | −0.056 |
| bear_low | 36 | −4.432 | −0.239 |
| unknown | 199 | N/A | N/A |

- **Regime Robustness:** Fragile (positive Sharpe in only 1/6 regimes, wide spread: best +1.152 vs worst −4.432)
- **Dominant Regime:** bull_high (590 obs, strategy Sharpe −0.941)
- The strategy only outperformed in the bull_low regime (169 observations, 8.3% of sample), but failed in all other regimes including the dominant bull_high.

---

## 6. Capacity & Execution Diagnostics

| Metric | Value |
|--------|-------|
| Gross Book Exposure (avg) | 0.313 |
| Net Exposure (avg) | −0.063 |
| Gross Turnover (avg per bar) | 0.0538 |
| Framework Turnover (net-exposure) | 0.00040 |
| Book Return (before costs) | −0.3297 |
| Framework Return (before costs) | −0.0766 |
| Reported Return (after 3 bps costs) | −0.3457 |
| Cost Drag (total) | 0.0160 (16.0 bps) |
| Return Gap (book vs framework) | 2.04 bps/bar |

The book pricing mode captures the true per-asset long/short book return. The net-exposure pricing convention used by the framework understates both the gross book exposure and the cost drag.

---

## 7. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Yahoo Finance chart API (v8/finance/chart) |
| Fetch Timestamp | 2026-12-07T00:28:10.153947Z (from V13) |
| Fetch Parameters | start=2015-01-01, end=2025-12-31, interval=1d, events=div,splits |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/` |
| Provenance File | `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (sha256-pinned per symbol) |
| Common Index | Verified identical across all 10 symbols (2264 rows, 2015-01-02 to 2023-12-29, held-out excluded) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_held_out_excluded` |
| Survivorship | All 10 large-cap names persist; no delisting bias; intersection is availability artifact only |
| No Reuse | Synthetic root fixtures (`real_market_data/*.csv`, seed=12345) NOT used; index ETFs, sector ETFs, futures, FX, crypto, commodity ETFs NOT used |

---

## 8. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

All 23 regression guard tests pass. The V14 evaluation does not introduce any silent changes to the backtest infrastructure.

---

## 9. Test Suite (V14 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_csmr_largecap_single_name_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_csmr_largecap_single_name_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_csmr_largecap_single_name_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_csmr_largecap_single_name_metrics_pinned` | ✅ passed (regression guard) |

---

## 10. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Fetch 10 large-cap CSVs via `data_loader.fetch_ohlcv_yahoo` | ✅ Done (V13, 2026-12-07) |
| 2 | Commit `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` with sha256 pins | ✅ Done (V13) |
| 3 | Verify common index identical; fill Section 9 | ✅ Done (V13) |
| 4 | Confirm builder `cross_sectional_mean_reversion` runs on new universe + focused unit test | ✅ Done (in `strategy_builder.py`, registered) |
| 5 | Lock grid (Section 8) | ✅ Done (pre-registration) |
| 6 | Implement benchmark-aware walk-forward test | ✅ Done (`test_walk_forward_largecap_single_name_cross_sectional_mean_reversion_benchmark_aware.py`) |
| 7 | Execute walk-forward with locked grid | ✅ Done |
| 8 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 9 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 10 | Confirm all regression guards pass | ✅ Done (Section 8) |

---

## 11. Honest Assessment & Limitations

**The cross-sectional mean reversion (relative-strength reversal) hypothesis is NOT SUPPORTED on the real US large-cap single-name equity cross-section (2015–2023, held-out 2024–2025 excluded).**

Key observations:
- The strategy lost money (−34.6% total OOS return) while the equal-weight buy-and-hold benchmark gained +183.3%.
- The OOS Sharpe is negative (−1.25), the DSR p-value is 0.99998 (no evidence against the null of zero skill).
- The benchmark alpha p-value passes (0.0287 < 0.05) with negative alpha (−6.3%), indicating significant underperformance relative to the benchmark, not outperformance.
- The strategy selected the shortest lookback (63 days) in all 6 walk-forward periods, suggesting the reversal signal is noisy.
- Regime analysis shows the strategy only works in the bull_low regime (169 observations, 8.3%), but fails in the dominant bull_high regime and all other regimes.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid was limited to 3 lookbacks × 1 quantile pair; other quantile choices (e.g., 0.1/0.4) were not tested.
- Transaction costs were modeled at 3 bps round-trip (equity-like); actual large-cap equity costs may be 1–2 bps, but this would not change the verdict given the magnitude of underperformance.
- The benchmark is equal-weight buy-and-hold of the 10 names; a cap-weighted benchmark (dominated by NVDA/AMZN/META) would have returned even more, widening the gap.
- The Yahoo Finance data is adjusted for splits/dividends but may not perfectly reflect real-time prices available at signal generation.

---

## 12. Next Steps (Per Falsification Chain Protocol)

The V14 direction joins V1–V13 as another honest NOT SUPPORTED result (now 14 universes, 53 evaluations, all NOT SUPPORTED).

Per the decision rule, continuation requires a **fresh pre-registration for a genuinely distinct direction** (new universe, new hypothesis class, or both) differing on at least one axis from all 14 prior directions, with:
- Real-market fixtures (fresh fetch, sha256-pinned)
- Exact criteria, clean held-out period
- Costs/book pricing/`panel_warmup=False`
- Honest NOT SUPPORTED over tuned SUPPORT
- All regression guards passing

**Candidate next directions (not pre-registered, for consideration):**
- Cross-sectional carry on index ETFs (same universe as V12, different class)
- Time-series low-volatility / volatility risk premium on index ETFs (same universe as V12, different class)
- Cross-sectional momentum on a new real universe (e.g., global equity index futures)
- Multi-asset TSMOM on futures real (different universe, different class)
- Cross-sectional mean reversion on sector ETFs (already tested in V11, NOT SUPPORTED)

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V14 direction. All criteria failed except criterion 4; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V14 protocol
**Date:** 2026-12-07
**Status:** COMPLETE — V14 ADDS 1 UNIVERSE + 1 CLASS TO THE FALSIFICATION CHAIN (14/14 NOT SUPPORTED)