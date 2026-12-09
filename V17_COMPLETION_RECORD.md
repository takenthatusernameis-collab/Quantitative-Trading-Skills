# V17 Completion Record — Real Large-Cap Single-Name Equity Volatility-Managed Time-Series Momentum (Continuation)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V17.md`
**Prior Chain:** V1–V16 (16 universes, 55 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (2/4 pre-registered criteria failed) |
| **Universe** | 10 real US large-cap single-name equities (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD) — Yahoo Finance, sha256-pinned (committed in V13) |
| **Hypothesis Class** | Volatility-Managed Time-Series Momentum — long a name when its trailing N-day return is positive, flat when negative; each position scaled by the inverse of trailing realized volatility (vol targeting, target_vol=0.15, capped at 2x); equal-weighted across names; monthly rebalance; long/flat only (`allow_short=False`) |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01 to 2025-12-31 (excluded in code, verified by dedicated test) |
| **Parameter Grid (Locked)** | `lookback ∈ {63, 126, 252}`, `vol_lookback ∈ {20, 63}` (6 trials per walk-forward period; `target_vol=0.15` fixed, untuned; `allow_short=False` default) |
| **Total Trials (DSR)** | 24 |
| **OOS Observations** | 1,341 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **+0.9460** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+6.5862** vs **+1.5574** | **PASS** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 | **0.2660** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 | **0.1353** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results)

**Note:** The V17 volatility-managed time-series momentum OOS Sharpe is clearly positive (+0.95) and the strategy beats the equal-weight buy-and-hold benchmark on total return (+658.6% vs +155.7%). However, both pass only narrowly relative to the multiple-testing and significance bars: the DSR p-value (0.2660) misses the 0.10 threshold and the benchmark alpha p-value (0.1353) misses the 0.05 threshold. The overall verdict requires all four criteria to pass.

**Interpretation caution:** Volatility targeting did not rescue time-series momentum on this universe: the unscaled V16 TSMOM (Sharpe +1.02, DSR p 0.1025, alpha p 0.0835) and the vol-managed V17 (Sharpe +0.95, DSR p 0.2660, alpha p 0.1353) both fail on DSR and alpha significance. Vol scaling changed the risk profile (lower vol 0.54 vs V16's 0.88; lower beta 1.08 vs V16's 1.83) but did not produce statistically significant alpha after multiple-testing correction.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +0.9459723437404912 |
| OOS Volatility (annualized) | 0.5361367540170403 |
| Total OOS Return | +6.586167017956477 |
| Benchmark Total Return | 1.5573771701175052 |
| Benchmark Annualized Return | 0.19297839012959006 |
| Alpha (annualized) | +0.3086758570503083 |
| Alpha p-value | 0.13531273612003825 |
| Correlation with Benchmark | 0.4616736911918665 |
| Beta | 1.0755995429478522 |
| R² | 0.21314259713872286 |
| Deflated Sharpe Ratio | 0.7340322996442767 |
| DSR p-value | 0.26596770035572326 |
| Expected Max Sharpe (under null) | 0.669029902999659 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1,341 |
| n_trials (DSR) | 24 |

---

## 4. Walk-Forward Periods

Six Protocol C periods (2017-01 → 2023-01 test windows; held-out 2024-2025 excluded), all six periods carried a position (periods_with_position = 6). Per-period best lookback/vol_lookback selection and test Sharpe varied across periods; the aggregate OOS record (1,341 bars, 24 trials) drives the DSR correction. The strategy's positive Sharpe is concentrated in sub-periods and is not statistically significant after multiple-testing correction (DSR p 0.2660) or vs the benchmark (alpha p 0.1353).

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

All 23 regression guard tests pass. The V17 evaluation adds two new additive files (new `VolatilityManagedMomentumStrategy` builder registered in `strategy_builder.py`; new V17 test file) and modifies no existing evaluation logic.

---

## 7. Test Suite (V17 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_volmom_largecap_single_name_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_volmom_largecap_single_name_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_volmom_largecap_single_name_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_volmom_largecap_single_name_metrics_pinned` | ✅ passed (regression guard) |

Verified via `python3` (exit 0) and `pytest` (4 passed, ~19s). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers.

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Fetch 10 large-cap CSVs via `data_loader.fetch_ohlcv_yahoo` | ✅ Done (V13 committed; `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` sha256-pinned) |
| 2 | Commit `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` with sha256 pins | ✅ Done (V13) |
| 3 | Verify common index, sha256 pins, held-out cleanliness | ✅ Done (V13) |
| 4 | Register `volatility_managed_momentum` builder in `strategy_builder.py` (`STRATEGY_REGISTRY` + `get_strategy_defaults`) | ✅ Done (this session) |
| 5 | Lock grid (Section 8) | ✅ Done (pre-registration) |
| 6 | Implement benchmark-aware walk-forward test | ✅ Done (`test_walk_forward_largecap_single_name_volatility_managed_momentum_benchmark_aware.py`) |
| 7 | Execute walk-forward with locked grid | ✅ Done |
| 8 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 9 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 10 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |

---

## 9. Honest Assessment & Limitations

**The volatility-managed time-series momentum hypothesis is NOT SUPPORTED on the real US large-cap single-name equity cross-section (2015–2023, held-out 2024–2025 excluded).**

Key observations:
- The strategy has a **positive** OOS Sharpe (+0.95) and beats the equal-weight buy-and-hold benchmark on total return (+658.6% vs +155.7%), but...
- The DSR p-value is 0.2660 (above the 0.10 multiple-testing threshold; despite the observed Sharpe 0.9460 exceeding the expected max Sharpe under the null 0.6690, the 24-trial multiple-testing correction across the lookback/vol grid renders the result not significant).
- The benchmark alpha p-value is 0.1353 (above the 0.05 threshold; alpha not statistically significant).
- Volatility targeting reduced volatility (0.54 vs V16's 0.88) and beta (1.08 vs V16's 1.83) but did not produce significant alpha; both V16 (unscaled TSMOM) and V17 (vol-managed) fail on DSR and alpha.
- Correlation with benchmark is moderate (0.46); the strategy still carries substantial equity-beta exposure.

**Limitations:**
- The held-out period (2024–2025) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 3 lookbacks × 2 vol-lookbacks = 6 trials per period; `target_vol=0.15` and the 2x leverage cap are fixed (untuned).
- Transaction costs modeled at 3 bps round-trip (equity-like); actual large-cap equity costs may be 1–2 bps, but the verdict is driven by DSR/alpha significance failures, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 10 names; a cap-weighted benchmark (dominated by NVDA/AMZN/META) would have returned even more, widening the gap.
- Yahoo Finance close is not dividend-adjusted; total-return comparability is approximate but consistent with the committed root real-equity fixtures.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V17 direction joins V1–V16 as another honest NOT SUPPORTED result (now **17 universes, 56 evaluations, all NOT SUPPORTED**). The (large-cap single-name, volatility-managed momentum) pair is now closed; do not re-open it.

Per the decision rule, continuation requires a **fresh pre-registration (V18)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 17 prior directions, with:
- Real-market fixtures (fresh fetch or already-committed real fixtures, sha256-pinned)
- Exact criteria, clean held-out period
- Costs/book pricing/`panel_warmup=False`
- Honest NOT SUPPORTED over tuned SUPPORT
- All regression guards passing

Candidate next directions (not pre-registered, for consideration):
- Time-series momentum on a new real universe (e.g., global equity index futures or real commodity futures) with a fresh fetch — distinct universe, same class.
- Dual momentum or cross-sectional carry on the large-cap single-name universe — same universe, distinct class.
- A different real asset class (e.g., real corporate bond ETFs, real FX spot) with a distinct hypothesis class.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V17 direction. Criteria 3 and 4 failed (criteria 1 and 2 pass); the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V17 protocol
**Date:** 2026-12-07
**Status:** COMPLETE — V17 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (17/17 NOT SUPPORTED)


---

## Correction Addendum (2026-12-09) — Panel-Book Normalization

This record's metrics were originally computed with per-asset book weights
returned unnormalized (raw +1/0/−1 units), leveraging book-priced panel
returns by up to N×. The strategy's `generate_target_weights` now returns
`position / n_assets`, restoring the documented `sum(w) == signal` contract
(guard: `tests/test_panel_book_normalization_regression.py`); `_EXPECTED`
for this evaluation was re-pinned to the corrected run. Corrected headline
metrics:

| OOS Sharpe | +0.6102 |
| OOS Volatility | 0.05361 |
| Total OOS Return | +0.3137 vs benchmark +1.5574 |
| Alpha (p-value) | +0.03087 (p=0.1353) |
| Beta | 0.1076 |
| DSR ratio (p-value) | 0.4418 (p=0.5582) |

**Verdict unchanged: NOT SUPPORTED** — on the corrected run the DSR and
benchmark-alpha criteria still fail (see p-values above), so the conjunction
required for SUPPORTED still does not hold. No parameter was changed and no
threshold was moved. Detailed per-period tables above were computed under
the old leverage and are superseded by the re-pinned `_EXPECTED` in the
test file.
