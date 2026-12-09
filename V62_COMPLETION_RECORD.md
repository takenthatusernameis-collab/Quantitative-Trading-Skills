# V62 Completion Record — crypto_real_expanded + dual_momentum

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V62.md`
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py` (implements the V62 pre-registration; held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V61 (61 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (0/4 pre-registered criteria passed; criteria 1, 2, 3, 4 all failed) |
| **Universe** | 10 committed real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/`, provenance in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| **Hypothesis Class** | dual_momentum — absolute momentum filter (trailing lookback return > risk-free floor) plus relative momentum top-quantile selection, long-only, equally weighted among selected names, fully invested book whenever at least one asset clears the filter (gross 1.0); per-asset target book priced with `panel_pricing="book"`; monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-12-31..2025-12-31 excluded (enforced in code, `_build_panel` filters the common index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[189, 252]`, `top_quantile=[0.5]`, `risk_free_rate=[0.0]` — drawn unchanged from `PARAM_SENSITIVITY_GRID` in `examples/dual_momentum_hypothesis.py` and identical to the grid locked in the existing dual-momentum walk-forward test (`test_dual_momentum_walk_forward_real_triple_aapl_msft_googl.py`), adopted unchanged before any crypto dual_momentum result was seen; `risk_free_rate=0.0` fixed (untuned). Rebalance monthly (does not multiply trial count). |
| **Total Trials (DSR)** | n_trials = 4 (2 per period × 2 periods) |
| **OOS Observations** | n_periods = 2, periods_with_position = 2 (non-vacuous), n_observations = 727 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 | **−0.5597** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **−0.4648** vs **+0.6408** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.9764** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold crypto benchmark) | **0.0799** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

dual_momentum on crypto_real_expanded produces a negative OOS Sharpe (−0.5597) and a negative total OOS return (−46.5%), far underperforming the equal-weight buy-and-hold benchmark (+64.1%), and neither the multiple-testing bar (DSR p 0.9764) nor the benchmark-alpha bar (alpha p 0.0799) is met. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | −0.5596523427898221 |
| OOS Volatility (annualized) | 0.32736707991033726 |
| Total OOS Return | −0.4648495751138909 |
| Benchmark Total Return | 0.6407862290219042 |
| Benchmark Annualized Return | 0.187253538488785 |
| Alpha (annualized) | −0.2757252727222908 |
| Alpha p-value | 0.07986847446283626 |
| Correlation with Benchmark | 0.5801418939460166 |
| Beta | 0.3710942647371409 |
| R² | 0.33656461711127106 |
| Deflated Sharpe Ratio | 0.023572916730634552 |
| DSR p-value | 0.9764270832693654 |
| Expected Max Sharpe (under null) | 0.6189188877866597 |
| z_score | −1.9849877586603084 |
| Skewness | 0.3503319005387141 |
| Kurtosis | 11.527287692289905 |
| n_periods | 2 |
| periods_with_position | 2 |
| n_observations (OOS bars) | 727 |
| n_trials (DSR) | 4 |

Pinned in `_EXPECTED` of `test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Two Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024-12-31..2025-12-31 excluded. Both periods carried a position (periods_with_position = 2). Only 2 full periods fit because the pre-held-out history (2020-09-22..2024-12-30) spans ~51 months: 24 months of training then two 12-month test windows. The aggregate OOS record (4 trials across the locked lookback/top_quantile/risk_free_rate grid) drives the DSR correction. The observed Sharpe (−0.5597) is far below the expected max Sharpe under the null (0.6189), and the DSR p-value (0.9764) is non-significant.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market crypto spot fixtures (offline; no live network at evaluation time) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` |
| Symbols | BTC-USD.csv, ETH-USD.csv, SOL-USD.csv, ADA-USD.csv, DOGE-USD.csv, AVAX-USD.csv, LINK-USD.csv, DOT-USD.csv, ATOM-USD.csv, LTC-USD.csv |
| Columns | date, open, high, low, close, volume, adj_close (adj_close == close; no splits/dividends for crypto) |
| Common Index | 1927 daily dates (2020-09-22..2025-12-31, 7-day weeks incl. weekends); inner join from latest first-date; restricted to `< 2024-12-31` for walk-forward |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-12-31`); verified by `test_walk_forward_benchmark_aware_dual_momentum_crypto_real_expanded_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-31; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; differs on the class axis from V58 (cross_sectional_momentum), V59 (time_series_momentum), V60 (sma_crossover) and V61 (ema_crossover, same universe), and on the universe axis from prior dual_momentum evaluations on other universes. |
| Book Normalization | `DualMomentumStrategy.generate_target_weights` returns a fully invested book (`1 / n_selected` on selected names, gross 1.0 whenever invested) — the documented exception to `sum(w) == signal` flagged in session 219, deliberately NOT changed as part of V62. |
| Survivorship | 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead. |

---

## 6. Regression Guards (All Passed)

The V62 test file adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); `panel_warmup` default NOT flipped; dual_momentum's fully-invested book convention NOT "fixed".

**4/4 V62 tests pass (~15.5s):**
- `test_walk_forward_benchmark_aware_dual_momentum_crypto_real_expanded_runs` ✅
- `test_walk_forward_benchmark_aware_dual_momentum_crypto_real_expanded_held_out_excluded` ✅
- `test_walk_forward_benchmark_aware_dual_momentum_crypto_real_expanded_falsification_criteria` ✅ (NOT SUPPORTED)
- `test_walk_forward_benchmark_aware_dual_momentum_crypto_real_expanded_metrics_pinned` ✅ (regression guard; NOT SUPPORTED enforced)

**Focused guard set (offline): inventory guard + panel-book normalization guard + V61 test + V62 test = 23 passed (~18.5s).** Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 7. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance | ✅ Done (prior handoff session) |
| 2 | Lock grid (lookback [189,252], top_quantile [0.5], risk_free_rate [0.0]) and costs (3 bps round-trip) | ✅ Done (pre-registration, before any crypto dual_momentum evaluation) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py`) |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 0/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6 above) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V62.md` | ✅ Done |
| 9 | Author `V62_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 8. Honest Assessment & Limitations

**The dual_momentum hypothesis is NOT SUPPORTED on the committed real expanded crypto spot universe (held-out 2024-12-31..2025-12-31 excluded).**

Key observations:
- The strategy has a **negative** OOS Sharpe (−0.5597) and a **negative** total OOS return (−46.5%) versus +64.1% for the equal-weight buy-and-hold benchmark — criterion 1 fails outright, so no criterion passes.
- The DSR p-value is 0.9764 (far above the 0.10 multiple-testing threshold; observed Sharpe −0.5597 is far below the expected max Sharpe under the null 0.6189).
- Benchmark alpha is negative and insignificant (alpha −0.2757, p = 0.0799); beta is 0.37 and correlation with the benchmark is 0.580.
- The overall verdict requires all four criteria; all four fail → NOT SUPPORTED.

**Limitations:**
- Only 2 Protocol C walk-forward periods fit the pre-held-out history (~51 months); the small period count limits statistical power. This is a statement about the available sample, not about the criteria.
- The held-out period (2024-12-31..2025-12-31) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 2 lookbacks × 1 top_quantile × 1 risk_free_rate = 2 combinations per walk-forward period; monthly rebalance is fixed (untuned).
- Transaction costs modeled at 3 bps round-trip; real crypto spot trading costs are typically higher, so the cost assumption is favorable to the hypothesis; the verdict is driven by return/DSR/alpha failures, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 10 crypto spot fixtures.
- Yahoo Finance close is not dividend-adjusted (not relevant for crypto); adj_close == close.
- **Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance. Dual momentum is long-only, so borrow is inert; funding is not applicable to the long-only book; the 3 bps cost assumption is favorable vs real crypto spot trading costs; result is reported honestly.
- **Framework limitation (same as V53–V61):** the walk-forward engine feeds single-asset data sequentially rather than a true synchronous multi-asset panel; the per-asset dual-momentum positions are aggregated into a target book and priced on book. The PIT validation path exercises the single-asset fallback (documented UserWarning in `walk_forward.py:884`) without affecting the panel book result.

---

## 9. Next Steps (Per Falsification Chain Protocol)

The V62 direction joins V1–V61 as another honest NOT SUPPORTED result (**62/62 NOT SUPPORTED**). The (crypto_real_expanded, dual_momentum) pair is now closed; do **not** re-open it.

With V62, `crypto_real_expanded` has 5 of its viable classes tested (csm V58, tsmom V59, sma_crossover V60, ema_crossover V61, dual_momentum V62); the remaining viable classes (cslv, csmr) are untested. Per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12, the next agent decides whether the real-market search space is exhausted:
- Six universes fully exhausted.
- `crypto_real_expanded` PARTIAL (5/7 classes tested).
- If NOT exhausted: continue with V63+ on `crypto_real_expanded` using an untested class (cslv or csmr), following the V24–V62 cadence.
- If exhausted: stop evaluative work and pivot to methodological improvements (resolution floor extrapolation §8.1, panel warmup asymmetry §8.2, capacity estimation §8.3, regime-conditioned falsification §8.4, cost realism audit §8.5).

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V62 direction. All four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All V62 tests pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session 221 executing the V62 continuation directed in `HANDOFF_SESSION_CURRENT.md` (session 220).
**Date:** 2026-12-09
**Status:** COMPLETE — V62 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (62/62 NOT SUPPORTED)
