# V18 Completion Record — Real Large-Cap Single-Name Equity Dual Momentum (Continuation)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V18.md`
**Prior Chain:** V1–V17 (17 universes, 56 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (3/4 pre-registered criteria passed; criterion 3 failed) |
| **Universe** | 10 real US large-cap single-name equities (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD) — Yahoo Finance, sha256-pinned (committed in V13) |
| **Hypothesis Class** | Dual Momentum (Antonacci) — each period apply an absolute-momentum filter (keep names whose trailing lookback return exceeds the risk-free rate), then a relative-momentum selection (rank survivors by trailing return, go long the top quantile equal-weighted, long-only; cash when no name clears the filter); monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01 to 2025-12-31 (excluded in code, verified by dedicated test) |
| **Parameter Grid (Locked)** | `lookback ∈ {63, 126, 252}`, `top_quantile ∈ {0.2, 0.4}` (6 trials per walk-forward period; `risk_free_rate=0.0` fixed, untuned) |
| **Total Trials (DSR)** | 24 |
| **OOS Observations** | 1,498 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **+1.2090** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+4.5150** vs **+1.8330** | **PASS** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.1480** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold benchmark) | **0.0128** | **PASS** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results)

**Interpretation caution:** Dual momentum on large-cap single names produces a clearly positive OOS Sharpe (+1.21) and beats the equal-weight buy-and-hold benchmark on total return (+451.5% vs +183.3%), and the benchmark alpha is statistically significant (p = 0.0128). However, the decisive multiple-testing bar is not met: the Deflated Sharpe Ratio p-value (0.1480) exceeds the 0.10 threshold across the 24-trial lookback/quantile grid. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

The strategy's net exposure is modest (beta 0.43 vs the benchmark), consistent with dual momentum rotating to cash when no name clears the absolute-momentum filter — it is not a permanent long-bias bet.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +1.2090234641331397 |
| OOS Volatility (annualized) | 0.24618595388368264 |
| Total OOS Return | +4.515033748528073 |
| Benchmark Total Return | 1.8329793847250606 |
| Benchmark Annualized Return | 0.19145688533025584 |
| Alpha (annualized) | +0.2319452324404456 |
| Alpha p-value | 0.01276585831447855 |
| Correlation with Benchmark | 0.3928828632505136 |
| Beta | 0.4260483598551398 |
| R² | 0.15435694423592183 |
| Deflated Sharpe Ratio | 0.8519848983564724 |
| DSR p-value | 0.1480151016435276 |
| Expected Max Sharpe (under null) | 0.7788870758622712 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1,498 |
| n_trials (DSR) | 24 |

---

## 4. Walk-Forward Periods

Six Protocol C periods (2017-01 → 2023-01 test windows; held-out 2024-2025 excluded), all six periods carried a position (periods_with_position = 6). The aggregate OOS record (1,498 bars, 24 trials across the lookback × quantile grid) drives the DSR correction. The observed Sharpe (1.2090) exceeds the expected max Sharpe under the null (0.7789), but the multiple-testing correction across 24 trials renders the DSR p-value (0.1480) non-significant.

---

## 5. Data Provenance & Integrity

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
| No Reuse | Synthetic root fixtures NOT used; index ETFs, sector ETFs, futures, FX, crypto, commodity ETFs NOT used |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

All 23 regression guard tests pass. The V18 evaluation adds two new additive files (new V18 test file; no change to `strategy_builder.py` because `dual_momentum` was already registered) and modifies no existing evaluation logic.

---

## 7. Test Suite (V18 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_dual_mom_largecap_single_name_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_dual_mom_largecap_single_name_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_dual_mom_largecap_single_name_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_dual_mom_largecap_single_name_metrics_pinned` | ✅ passed (regression guard) |

Verified via `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers.

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Fetch 10 large-cap CSVs via `data_loader.fetch_ohlcv_yahoo` | ✅ Done (V13 committed; `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` sha256-pinned) |
| 2 | Commit `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` with sha256 pins | ✅ Done (V13) |
| 3 | Verify common index, sha256 pins, held-out cleanliness | ✅ Done (V13) |
| 4 | Confirm builder `dual_momentum` runs on new universe | ✅ Done (already registered in `strategy_builder.py`; V18 test) |
| 5 | Lock grid (Section 8) | ✅ Done (pre-registration) |
| 6 | Implement benchmark-aware walk-forward test | ✅ Done (`test_walk_forward_largecap_single_name_dual_momentum_benchmark_aware.py`) |
| 7 | Execute walk-forward with locked grid | ✅ Done |
| 8 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 9 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 10 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |

---

## 9. Honest Assessment & Limitations

**The dual-momentum hypothesis is NOT SUPPORTED on the real US large-cap single-name equity cross-section (2015–2023, held-out 2024–2025 excluded).**

Key observations:
- The strategy has a **positive** OOS Sharpe (+1.21) and beats the equal-weight buy-and-hold benchmark on total return (+451.5% vs +183.3%), and benchmark alpha is statistically significant (p = 0.0128), but...
- The DSR p-value is 0.1480 (above the 0.10 multiple-testing threshold; despite the observed Sharpe 1.2090 exceeding the expected max Sharpe under the null 0.7789, the 24-trial multiple-testing correction across the lookback/quantile grid renders the result not significant).
- Net exposure is modest (beta 0.43); the strategy rotates to cash when no name clears the absolute-momentum filter, so it is not a permanent long-bias bet.
- The overall verdict requires all four criteria; criterion 3 fails → NOT SUPPORTED.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 3 lookbacks × 2 quantiles = 6 trials per period; `risk_free_rate=0.0` and monthly rebalance are fixed (untuned).
- Transaction costs modeled at 3 bps round-trip (equity-like); actual large-cap equity costs may be 1–2 bps, but the verdict is driven by the DSR multiple-testing failure, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 10 names; a cap-weighted benchmark (dominated by NVDA/AMZN/META) would have returned even more, widening the gap.
- Yahoo Finance close is not dividend-adjusted; total-return comparability is approximate but consistent with the committed root real-equity fixtures.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V18 direction joins V1–V17 as another honest NOT SUPPORTED result (now **18 universes, 57 evaluations, all NOT SUPPORTED**). The (large-cap single-name, dual momentum) pair is now closed; do not re-open it.

Per the decision rule, continuation requires a **fresh pre-registration (V19)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 18 prior directions, with:
- Real-market fixtures (fresh fetch or already-committed real fixtures, sha256-pinned)
- Exact criteria, clean held-out period
- Costs/book pricing/`panel_warmup=False`
- Honest NOT SUPPORTED over tuned SUPPORT
- All regression guards passing

Candidate next directions (not pre-registered, for consideration):
- Dual momentum or cross-sectional carry on a new real universe (global equity index futures / real commodity futures) with a fresh fetch — distinct universe.
- A different real asset class (e.g., real corporate bond ETFs, real FX spot) with a distinct hypothesis class.
- Cross-sectional carry on the large-cap single-name universe — requires a yield/dividend proxy not present in the committed fixtures; document the proxy if used.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V18 direction. Criterion 3 fails (criteria 1, 2, and 4 pass); the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V18 protocol
**Date:** 2026-12-07
**Status:** COMPLETE — V18 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (18/18 NOT SUPPORTED)
