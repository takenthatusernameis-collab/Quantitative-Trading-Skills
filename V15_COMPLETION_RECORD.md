# V15 Completion Record — Real Large-Cap Single-Name Equity Cross-Sectional Momentum (Continuation)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V15.md`
**Prior Chain:** V1–V14 (14 universes, 53 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (3/4 pre-registered criteria failed) |
| **Universe** | 10 real US large-cap single-name equities (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD) — Yahoo Finance, sha256-pinned (committed in V13) |
| **Hypothesis Class** | Cross-Sectional Momentum (Relative-Strength Continuation) — long top-return-quantile / short bottom-return-quantile, monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01 to 2025-12-31 (excluded in code, verified by dedicated test) |
| **Parameter Grid (Locked)** | `lookback ∈ {63, 126, 252}`, `top_quantile=0.4`, `bottom_quantile=0.2`, `rebalance_freq="M"` |
| **Total Trials (DSR)** | 12 (3 lookbacks × 4 walk-forward periods) |
| **OOS Observations** | 1,498 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **+0.3961** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.3318** vs **+1.8330** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 | **0.5172** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 | **0.2437** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results)

**Note:** Unlike V13/V14, the cross-sectional momentum OOS Sharpe is **positive** (+0.3961) — criterion 1 passes. However, the strategy badly underperforms the equal-weight buy-and-hold benchmark on total return (+33.2% vs +183.3%), and fails the multiple-testing (DSR) and benchmark-alpha criteria. The overall verdict requires all four criteria to pass.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +0.3961088435675793 |
| OOS Volatility (annualized) | 0.07908543138294884 |
| Total OOS Return | +0.33177125378421546 |
| Benchmark Total Return | 1.8329793847250606 |
| Benchmark Annualized Return | 0.19145688533025584 |
| Alpha (annualized) | +0.03711498848931307 |
| Alpha p-value | 0.24368141171281033 |
| Correlation with Benchmark | 0.20281061331833874 |
| Beta | 0.07065122676279591 |
| R² | 0.04113214487456063 |
| Deflated Sharpe Ratio | 0.48283959414316296 |
| DSR p-value | 0.5171604058568371 |
| Expected Max Sharpe (under null) | 0.41375378290221565 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1,498 |
| n_trials (DSR) | 12 |

---

## 4. Walk-Forward Periods

| Period | Train Window | Test Window | Best Lookback | Test Sharpe | Position Bars |
|--------|--------------|-------------|---------------|-------------|---------------|
| 1 | 2015-01 → 2017-01 | 2017-01 → 2018-01 | 63 | +0.403 | 187 |
| 2 | 2015-01 → 2018-01 | 2018-01 → 2019-01 | 126 | −0.828 | 124 |
| 3 | 2015-01 → 2019-01 | 2019-01 → 2020-01 | 126 | +0.048 | 125 |
| 4 | 2015-01 → 2020-01 | 2020-01 → 2021-01 | 63 | +2.092 | 189 |
| 5 | 2015-01 → 2021-01 | 2021-01 → 2022-01 | 63 | +0.913 | 188 |
| 6 | 2015-01 → 2022-01 | 2022-01 → 2023-01 | 63 | −1.431 | 187 |

The lookback selection is unstable (63 in four periods, 126 in two), and the test Sharpe swings from +2.09 (2020) to −1.43 (2022). The strategy captured the 2020–2021 post-COVID large-cap rally but gave it back in 2022, consistent with a regime-dependent, non-robust signal.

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

All 23 regression guard tests pass. The V15 evaluation does not introduce any silent changes to the backtest infrastructure (only two new files added; no existing file modified).

---

## 7. Test Suite (V15 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_csmom_largecap_single_name_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_csmom_largecap_single_name_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_csmom_largecap_single_name_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_csmom_largecap_single_name_metrics_pinned` | ✅ passed (regression guard) |

Verified both via direct `python3` (exit 0) and `pytest` (4 passed).

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Fetch 10 large-cap CSVs via `data_loader.fetch_ohlcv_yahoo` | ✅ Done (V13, 2026-12-07) |
| 2 | Commit `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` with sha256 pins | ✅ Done (V13) |
| 3 | Verify common index identical; fill Section 9 | ✅ Done (V13) |
| 4 | Confirm builder `cross_sectional_momentum` runs on new universe + focused unit test | ✅ Done (registered in `strategy_builder.py`; V15 test) |
| 5 | Lock grid (Section 8) | ✅ Done (pre-registration) |
| 6 | Implement benchmark-aware walk-forward test | ✅ Done (`test_walk_forward_largecap_single_name_cross_sectional_momentum_benchmark_aware.py`) |
| 7 | Execute walk-forward with locked grid | ✅ Done |
| 8 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 9 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 10 | Confirm all regression guards pass | ✅ Done (Section 6) |

---

## 9. Honest Assessment & Limitations

**The cross-sectional momentum (relative-strength continuation) hypothesis is NOT SUPPORTED on the real US large-cap single-name equity cross-section (2015–2023, held-out 2024–2025 excluded).**

Key observations:
- The strategy has a **positive** OOS Sharpe (+0.40) but still lost the race badly: +33.2% total OOS return vs +183.3% for the equal-weight buy-and-hold benchmark.
- The DSR p-value is 0.5172 (no evidence against the null of zero skill after multiple-testing correction); the benchmark-alpha p-value is 0.2437 (alpha not significant).
- The lookback selection is unstable and the per-period test Sharpe is highly variable (+2.09 in 2020 to −1.43 in 2022), indicating a regime-dependent, non-robust signal.
- The strategy's low beta (0.07) and low correlation (0.20) with the benchmark show it captured only a small, inconsistent slice of the large-cap rally.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid was limited to 3 lookbacks × 1 quantile pair; other quantile choices were not tested.
- Transaction costs were modeled at 3 bps round-trip (equity-like); actual large-cap equity costs may be 1–2 bps, but this would not change the verdict given the magnitude of underperformance vs the benchmark.
- The benchmark is equal-weight buy-and-hold of the 10 names; a cap-weighted benchmark (dominated by NVDA/AMZN/META) would have returned even more, widening the gap.
- Yahoo Finance close is not dividend-adjusted; total-return comparability is approximate but consistent with the committed root real-equity fixtures.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V15 direction joins V1–V14 as another honest NOT SUPPORTED result (now 15 universes, 54 evaluations, all NOT SUPPORTED). The (large-cap single-name, cross-sectional momentum) pair is now closed; do not re-open it.

Per the decision rule, continuation requires a **fresh pre-registration for a genuinely distinct direction** (new universe, new hypothesis class, or both) differing on at least one axis from all 15 prior directions, with:
- Real-market fixtures (fresh fetch or already-committed real fixtures, sha256-pinned)
- Exact criteria, clean held-out period
- Costs/book pricing/`panel_warmup=False`
- Honest NOT SUPPORTED over tuned SUPPORT
- All regression guards passing

**Candidate next directions (not pre-registered, for consideration):**
- Time-series (single-asset) momentum on the large-cap single-name universe (different class: time-series vs cross-sectional; same universe) — note the V15 test already exercises a single-asset fallback path during warmup probing, but a dedicated time-series momentum walk-forward on this universe has not been run.
- Cross-sectional carry / volatility-managed momentum on real index ETFs (same universe as V12, different class) — requires a carry/yield proxy; document the proxy if used.
- A new real universe (e.g., global equity index futures, or real commodity futures) with a fresh fetch and a distinct hypothesis class.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V15 direction. Criteria 2–4 failed (criterion 1 passed); the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V15 protocol
**Date:** 2026-12-07
**Status:** COMPLETE — V15 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (15/15 NOT SUPPORTED)