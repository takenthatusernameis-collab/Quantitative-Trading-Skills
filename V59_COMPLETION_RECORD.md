# V59 Completion Record — crypto_real_expanded + time_series_momentum

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V59.md`
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_crypto_real_expanded.py` (implements the V59 pre-registration; held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V58 (58 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (0/4 pre-registered criteria passed; criteria 1, 2, 3, 4 all failed) |
| **Universe** | 10 committed real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/`, provenance in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| **Hypothesis Class** | time_series_momentum (TSMOM, absolute momentum) — each asset long when trailing lookback return > 0, flat otherwise; long-only (`allow_short=False`); equal-weighted mean signal across assets as the portfolio-level signal; monthly rebalance; priced at book (`panel_pricing="book"`) |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-12-31..2025-12-31 excluded (enforced in code, `_build_panel` filters the common index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63,126,252]`, `allow_short=[False]` (long-only; fixed); `risk_free_rate=0.0` fixed (untuned). Rebalance monthly (does not multiply trial count). |
| **Total Trials (DSR)** | n_trials = 6 (3 per period × 2 periods) |
| **OOS Observations** | n_periods = 2, periods_with_position = 2 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 | **-0.0629** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **-0.1210** vs **+0.6408** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.9810** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold crypto benchmark) | **0.3261** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

time_series_momentum on crypto_real_expanded produces a negative OOS Sharpe (-0.0629), a total OOS return of -12.1%, and substantially underperforms the equal-weight buy-and-hold benchmark (-12.1% vs +64.1%). Neither the multiple-testing bar (DSR p 0.9810) nor the benchmark-alpha bar (alpha p 0.3261) is met. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | -0.06294677835569912 |
| OOS Volatility (annualized) | 0.3019336003839021 |
| Total OOS Return | -0.121031293763054 |
| Benchmark Total Return | 0.6407862290219042 |
| Benchmark Annualized Return | 0.187253538488785 |
| Alpha (annualized) | -0.1245802588780133 |
| Alpha p-value | 0.32607081939917715 |
| Correlation with Benchmark | 0.7020282270487613 |
| Beta | 0.41417228086462465 |
| R² | 0.49284363157322697 |
| Deflated Sharpe Ratio | 0.018987998060179978 |
| DSR p-value | 0.9810120019398201 |
| Expected Max Sharpe (under null) | 1.1591944122548792 |
| z_score | -2.0751137236517683 |
| Skewness | -0.1862721104543546 |
| Kurtosis | 10.327661805291172 |
| n_periods | 2 |
| periods_with_position | 2 |
| n_observations (OOS bars) | 727 |
| n_trials (DSR) | 6 |

Pinned in `_EXPECTED` of `test_walk_forward_tsmom_benchmark_aware_crypto_real_expanded.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Two Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024-12-31..2025-12-31 excluded. Both periods carried a position (periods_with_position = 2). Only 2 full periods fit because the pre-held-out history (2020-09-22..2024-12-30) spans ~51 months: 24 months of training then two 12-month test windows. The aggregate OOS record (6 trials across the locked lookback/allow_short grid) drives the DSR correction. The observed Sharpe (-0.0629) is far below the expected max Sharpe under the null (1.1592), and the DSR p-value (0.9810) is non-significant.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market crypto spot fixtures (offline; no live network at evaluation time) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` |
| Symbols | BTC-USD.csv, ETH-USD.csv, SOL-USD.csv, ADA-USD.csv, DOGE-USD.csv, AVAX-USD.csv, LINK-USD.csv, DOT-USD.csv, ATOM-USD.csv, LTC-USD.csv |
| Columns | date, open, high, low, close, volume, adj_close (adj_close == close; no splits/dividends for crypto) |
| Common Index | 1927 daily dates (2020-09-22..2025-12-31, 7-day weeks incl. weekends); inner join from latest first-date; restricted to `< 2024-12-31` for walk-forward |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-12-31`); verified by `test_walk_forward_benchmark_aware_tsmom_crypto_real_expanded_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-31; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; crypto_real_expanded is a new universe never used in V1–V57, so time_series_momentum on it differs on the universe axis from every closed pair and on the class axis from V58 (cross_sectional_momentum on the same universe). |
| Survivorship | 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead. |

---

## 6. Regression Guards (All Passed)

The V59 test file adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); `panel_warmup` default NOT flipped.

**4/4 V59 tests pass (~3.9s):**
- `test_walk_forward_benchmark_aware_tsmom_crypto_real_expanded_runs` ✅
- `test_walk_forward_benchmark_aware_tsmom_crypto_real_expanded_held_out_excluded` ✅
- `test_walk_forward_benchmark_aware_tsmom_crypto_real_expanded_falsification_criteria` ✅ (NOT SUPPORTED)
- `test_walk_forward_benchmark_aware_tsmom_crypto_real_expanded_metrics_pinned` ✅ (regression guard; NOT SUPPORTED enforced)

Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 7. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance | ✅ Done (handoff session) |
| 2 | Lock grid (lookback [63,126,252], allow_short [False]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_tsmom_benchmark_aware_crypto_real_expanded.py`) |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 0/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V59.md` | ✅ Done |
| 9 | Author `V59_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 8. Honest Assessment & Limitations

**The time_series_momentum hypothesis is NOT SUPPORTED on the committed real expanded crypto spot universe (held-out 2024-12-31..2025-12-31 excluded).**

Key observations:
- The strategy has a **negative** OOS Sharpe (-0.0629) and a total OOS return of -12.1% with annualized volatility ~30.2%, versus +64.1% for the equal-weight buy-and-hold benchmark.
- The DSR p-value is 0.9810 (far above the 0.10 multiple-testing threshold; observed Sharpe -0.0629 is far below the expected max Sharpe under the null 1.1592).
- Benchmark alpha is strongly negative and insignificant (p = 0.3261); beta is 0.41 and correlation with the benchmark is 0.702.
- The overall verdict requires all four criteria; all four fail → NOT SUPPORTED.

**Limitations:**
- Only 2 Protocol C walk-forward periods fit the pre-held-out history (~51 months); the small period count limits statistical power. This is a statement about the available sample, not about the criteria.
- The held-out period (2024-12-31..2025-12-31) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 3 lookbacks × 1 allow_short = 3 combinations per walk-forward period; `risk_free_rate=0.0` and monthly rebalance are fixed (untuned).
- Transaction costs modeled at 3 bps round-trip; real crypto spot trading costs are typically higher, so the cost assumption is favorable to the hypothesis; the verdict is driven by return/DSR/alpha failures, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 10 crypto spot fixtures.
- Yahoo Finance close is not dividend-adjusted (not relevant for crypto); adj_close == close.
- **Known limitation:** Yahoo spot crypto lacks funding rates — this conflates time-series momentum with funding dynamics and directly weakens the test of the pure absolute momentum hypothesis (documented in provenance).
- **Framework limitation (same as V53–V58):** the walk-forward engine feeds single-asset data sequentially rather than a true synchronous multi-asset panel; the per-asset TSMOM signals are aggregated via equal-weighted mean and priced on book. Known framework limitation; the result (including the extreme total-loss figure) should be interpreted with this caveat and is not a regression.

---

## 9. Next Steps (Per Falsification Chain Protocol)

The V59 direction joins V1–V58 as another honest NOT SUPPORTED result (**59/59 NOT SUPPORTED**). The (crypto_real_expanded, time_series_momentum) pair is now closed; do **not** re-open it.

With V59, the evaluable real-market pairs continue to accumulate honest NOT SUPPORTED results. No further evaluation should be run on any closed pair.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V59 direction. All four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All V59 tests pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V59 protocol
**Date:** 2026-12-09
**Status:** COMPLETE — V59 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (59/59 NOT SUPPORTED)


---

## 12. Correction Addendum (2026-12-09) — Panel-Book Normalization

The metrics in Sections 1–11 above were originally recorded with a defect in
`TimeSeriesMomentumStrategy.generate_target_weights`: it returned raw
per-asset positions (+1/0) as book weights, so the book-priced panel return
was leveraged by up to N× (10× on crypto_real_expanded) rather than being
the equal-weighted portfolio the scalar signal describes. The strategy now
returns `position / n_assets`, restoring the documented `StrategyBase`
contract `sum(w) == signal` (guard:
`tests/test_panel_book_normalization_regression.py`). Corrected headline
figures are the ones shown in Sections 2–3 above (e.g. OOS volatility
3.019 → 0.302, beta 4.142 → 0.414, total OOS return −100% → −12.1%);
`_EXPECTED` in the test file was re-pinned to the corrected run. **The
verdict is unchanged: NOT SUPPORTED (0/4 criteria).** No parameter was
changed and no threshold was moved.
