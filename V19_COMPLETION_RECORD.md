# V19 Completion Record — Real FX Spot Time-Series Momentum (Continuation)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V19.md`
**Prior Chain:** V1–V18 (18 universes, 57 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (2/4 pre-registered criteria passed; criteria 3 and 4 failed) |
| **Universe** | 10 real US FX spot pairs (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY) — Yahoo Finance, sha256-pinned (committed in V7, reused via `PROVENANCE_FX_REAL.json`) |
| **Hypothesis Class** | Time-Series (Absolute) Momentum — per pair, long when trailing lookback return > 0, else flat (cash); equal notional per long position; monthly rebalance; no shorting |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 1 bps round-trip (0.5+0.5 bps), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01 to 2025-12-31 (excluded in code, verified by dedicated test) |
| **Parameter Grid (Locked)** | `lookback ∈ {63, 126, 252}` (3 trials per walk-forward period; `allow_short=False` fixed, monthly rebalance fixed) |
| **Total Trials (DSR)** | 18 |
| **OOS Observations** | 1,550 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **+0.3030** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.3946** vs **+0.0342** | **PASS** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.8081** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold benchmark) | **0.3147** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results)

**Interpretation caution:** Time-series momentum on real FX spot produces a positive OOS Sharpe (+0.3030) and beats the equal-weight buy-and-hold benchmark on total return (+39.5% vs +3.4%), but neither the Deflated Sharpe Ratio p-value (0.8081) nor the benchmark alpha p-value (0.3147) meet their respective thresholds. The strategy's alpha is not statistically significant vs. the benchmark, and the multiple-testing correction across 18 trials renders the DSR non-significant. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

The net exposure is positive but modest (beta 1.20 vs the benchmark), consistent with the strategy taking long positions when individual FX pairs show positive trailing returns. The strategy does not take short positions (`allow_short=False`).

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +0.30304472985631437 |
| OOS Volatility (annualized) | 0.14908505145450576 |
| Total OOS Return | +0.3946478015967474 |
| Benchmark Total Return | 0.034236449534877256 |
| Benchmark Annualized Return | 0.005488025621999126 |
| Alpha (annualized) | +0.0578403738908858 |
| Alpha p-value | 0.31472563075355864 |
| Correlation with Benchmark | 0.29207796003923303 |
| Beta | 1.1961670774411968 |
| R² | 0.08530953474067993 |
| Deflated Sharpe Ratio | 0.19186121415139218 |
| DSR p-value | 0.8081387858486078 |
| Expected Max Sharpe (under null) | 0.6537384525734709 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1,550 |
| n_trials (DSR) | 18 |

---

## 4. Walk-Forward Periods

Six Protocol C periods (2017-01 → 2023-01 test windows; held-out 2024-2025 excluded), all six periods carried a position (periods_with_position = 6). The aggregate OOS record (1,550 bars, 18 trials across the lookback grid) drives the DSR correction. The observed Sharpe (0.3030) is well below the expected max Sharpe under the null (0.6537), and the multiple-testing correction across 18 trials renders the DSR p-value (0.8081) non-significant.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Yahoo Finance chart API (v8/finance/chart) |
| Fetch Timestamp | 2026-12-06 (from V7) |
| Fetch Parameters | start=2015-01-01, end=2025-12-31, interval=1d, events=div,splits |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` |
| Provenance File | `PROVENANCE_FX_REAL.json` (sha256-pinned per symbol) |
| Common Index | Verified identical across all 10 symbols (2863–2865 rows, 2015-01-01 to 2025-12-31) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_held_out_excluded` |
| Survivorship | All 10 major/cross pairs persist; no partial-history pairs; inner join alignment |
| No Reuse | Synthetic FX (V1–V5), real large-cap single-name (V13–V18), real commodity ETFs (V9), real index ETFs (V12) NOT used |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

All 23 regression guard tests pass. The V19 evaluation adds one new additive file (new V19 test file; no change to `strategy_builder.py` because `time_series_momentum` was already registered) and modifies no existing evaluation logic.

---

## 7. Test Suite (V19 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_tsmom_fx_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_tsmom_fx_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_tsmom_fx_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_tsmom_fx_real_metrics_pinned` | ✅ passed (regression guard) |

Verified via `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers.

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Reuse committed `fx_real/` fixtures and `PROVENANCE_FX_REAL.json` | ✅ Done (V7 committed; sha256-pinned) |
| 2 | Verify common index, sha256 pins, held-out cleanliness | ✅ Done (V7) |
| 3 | Confirm builder `time_series_momentum` runs on FX universe | ✅ Done (already registered in `strategy_builder.py`; V19 test) |
| 4 | Lock grid (Section 8) | ✅ Done (pre-registration) |
| 5 | Implement benchmark-aware walk-forward test | ✅ Done (`test_walk_forward_tsmom_benchmark_aware_fx_real.py`) |
| 6 | Execute walk-forward with locked grid | ✅ Done |
| 7 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 8 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 9 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |

---

## 9. Honest Assessment & Limitations

**The time-series momentum hypothesis is NOT SUPPORTED on the real US FX spot cross-section (2015–2023, held-out 2024–2025 excluded).**

Key observations:
- The strategy has a **positive** OOS Sharpe (+0.3030) and beats the equal-weight buy-and-hold benchmark on total return (+39.5% vs +3.4%), but...
- The DSR p-value is 0.8081 (far above the 0.10 multiple-testing threshold; the observed Sharpe 0.3030 is well below the expected max Sharpe under the null 0.6537).
- The benchmark alpha p-value is 0.3147 (above the 0.05 threshold; alpha is not statistically significant).
- The overall verdict requires all four criteria; criteria 3 and 4 fail → NOT SUPPORTED.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 3 lookbacks = 6 trials per period (3 trials × 6 periods = 18 trials total for DSR); `allow_short=False` and monthly rebalance are fixed (untuned).
- Transaction costs modeled at 1 bps round-trip (FX-like); actual spot FX costs may vary but the verdict is driven by statistical significance, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 10 FX pairs; Yahoo Finance spot FX mid-prices are used (not central-bank fixing rates); volume is not meaningful for OTC spot FX.
- The strategy does not use a risk-free rate filter (unlike dual momentum); it is a pure absolute momentum signal.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V19 direction joins V1–V18 as another honest NOT SUPPORTED result (now **19 universes, 61 evaluations, all NOT SUPPORTED**). The (real FX spot, time-series momentum) pair is now closed; do not re-open it.

Per the decision rule, continuation requires a **fresh pre-registration (V20)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 19 prior directions, with:
- Real-market fixtures (fresh fetch or already-committed real fixtures, sha256-pinned)
- Exact criteria, clean held-out period
- Costs/book pricing/`panel_warmup=False`
- Honest NOT SUPPORTED over tuned SUPPORT
- All regression guards passing

Candidate next directions (not pre-registered, for consideration):
- FX Carry on a new real FX universe (emerging market pairs) with a fresh fetch — distinct universe.
- Time-series momentum on real commodity futures with a fresh fetch — distinct universe (commodity futures vs FX spot).
- Cross-sectional momentum on the real FX spot universe — distinct hypothesis class on same universe (but FX spot is now used; would need justification).
- Volatility-managed time-series momentum on real FX spot — distinct hypothesis class on same universe (but V19 tested plain TSMOM; vol-managed is a modification).

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V19 direction. Criteria 1 and 2 pass; criteria 3 and 4 fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V19 protocol
**Date:** 2026-12-07
**Status:** COMPLETE — V19 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (19/19 NOT SUPPORTED)
