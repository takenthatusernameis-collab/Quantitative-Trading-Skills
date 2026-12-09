# V60 Completion Record — crypto_real_expanded + sma_crossover

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V60.md`
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py` (implements the V60 pre-registration; held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V59 (59 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (1/4 pre-registered criteria passed; criteria 2, 3, 4 failed) |
| **Universe** | 10 committed real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/`, provenance in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| **Hypothesis Class** | sma_crossover — each asset long when its fast SMA exceeds its slow SMA, flat otherwise (long/flat); per-asset target book priced with `panel_pricing="book"`; monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-12-31..2025-12-31 excluded (enforced in code, `_build_panel` filters the common index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `fast_period=[10, 20]`, `slow_period=[50, 100]` (all fast < slow; 4 combinations per walk-forward period); `risk_free_rate=0.0` fixed (untuned). Rebalance monthly (does not multiply trial count). |
| **Total Trials (DSR)** | n_trials = 8 (4 per period × 2 periods) |
| **OOS Observations** | n_periods = 2, periods_with_position = 2 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 | **+0.3714** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.2828** vs **+0.6408** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.7138** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold crypto benchmark) | **0.9465** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

sma_crossover on crypto_real_expanded produces a positive OOS Sharpe (+0.3714) and a total OOS return of +28.3%, underperforming the equal-weight buy-and-hold benchmark (+28.3% vs +64.1%), and neither the multiple-testing bar (DSR p 0.7138) nor the benchmark-alpha bar (alpha p 0.9465) is met. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +0.3714333003938468 |
| OOS Volatility (annualized) | 0.29681930156513914 |
| Total OOS Return | +0.2827882640634196 |
| Benchmark Total Return | 0.6407862290219042 |
| Benchmark Annualized Return | 0.187253538488785 |
| Alpha (annualized) | +0.008474624207887096 |
| Alpha p-value | 0.9464971862375041 |
| Correlation with Benchmark | 0.6925111539162714 |
| Beta | 0.4016371909688223 |
| R² | 0.4795716982984456 |
| Deflated Sharpe Ratio | 0.2861698297818703 |
| DSR p-value | 0.7138301702181298 |
| Expected Max Sharpe (under null) | 0.7033451006261286 |
| z_score | −0.5646091216484127 |
| Skewness | 0.2431955855762884 |
| Kurtosis | 10.440807220406725 |
| n_periods | 2 |
| periods_with_position | 2 |
| n_observations (OOS bars) | 727 |
| n_trials (DSR) | 8 |

Pinned in `_EXPECTED` of `test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Two Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024-12-31..2025-12-31 excluded. Both periods carried a position (periods_with_position = 2). Only 2 full periods fit because the pre-held-out history (2020-09-22..2024-12-30) spans ~51 months: 24 months of training then two 12-month test windows. The aggregate OOS record (8 trials across the locked fast_period/slow_period grid) drives the DSR correction. The observed Sharpe (+0.3714) is below the expected max Sharpe under the null (0.7033), and the DSR p-value (0.7138) is non-significant.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market crypto spot fixtures (offline; no live network at evaluation time) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` |
| Symbols | BTC-USD.csv, ETH-USD.csv, SOL-USD.csv, ADA-USD.csv, DOGE-USD.csv, AVAX-USD.csv, LINK-USD.csv, DOT-USD.csv, ATOM-USD.csv, LTC-USD.csv |
| Columns | date, open, high, low, close, volume, adj_close (adj_close == close; no splits/dividends for crypto) |
| Common Index | 1927 daily dates (2020-09-22..2025-12-31, 7-day weeks incl. weekends); inner join from latest first-date; restricted to `< 2024-12-31` for walk-forward |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-12-31`); verified by `test_walk_forward_benchmark_aware_sma_crossover_crypto_real_expanded_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-31; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; differs on the class axis from V58 (cross_sectional_momentum) and V59 (time_series_momentum, same universe), and on the universe axis from V49 (sma_crossover, largecap_single_name_real). |
| Survivorship | 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead. |

---

## 6. Regression Guards (All Passed)

The V60 test file adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); `panel_warmup` default NOT flipped.

**4/4 V60 tests pass (~3.9s):**
- `test_walk_forward_benchmark_aware_sma_crossover_crypto_real_expanded_runs` ✅
- `test_walk_forward_benchmark_aware_sma_crossover_crypto_real_expanded_held_out_excluded` ✅
- `test_walk_forward_benchmark_aware_sma_crossover_crypto_real_expanded_falsification_criteria` ✅ (NOT SUPPORTED)
- `test_walk_forward_benchmark_aware_sma_crossover_crypto_real_expanded_metrics_pinned` ✅ (regression guard; NOT SUPPORTED enforced)

**Regression guard suites (direct `pytest`, offline): all green** across the 5 suites — panel_warmup default lock, Protocol C warmup, CPCV cross-family, pin criteria consistency, statistical engine determinism — in ~45s.

Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 7. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance | ✅ Done (prior handoff session) |
| 2 | Lock grid (fast_period [10,20], slow_period [50,100]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py`) |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 1/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V60.md` | ✅ Done |
| 9 | Author `V60_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 8. Honest Assessment & Limitations

**The sma_crossover hypothesis is NOT SUPPORTED on the committed real expanded crypto spot universe (held-out 2024-12-31..2025-12-31 excluded).**

Key observations:
- The strategy has a **positive** OOS Sharpe (+0.3714) and a positive total OOS return (+28.3%) versus +64.1% for the equal-weight buy-and-hold benchmark.
- The DSR p-value is 0.7138 (far above the 0.10 multiple-testing threshold; observed Sharpe 0.3714 is below the expected max Sharpe under the null 0.7033).
- Benchmark alpha is positive but insignificant (alpha +0.0085, p = 0.9465); beta is 0.40 and correlation with the benchmark is 0.693.
- The overall verdict requires all four criteria; criteria 2, 3, and 4 fail → NOT SUPPORTED.

**Limitations:**
- Only 2 Protocol C walk-forward periods fit the pre-held-out history (~51 months); the small period count limits statistical power. This is a statement about the available sample, not about the criteria.
- The held-out period (2024-12-31..2025-12-31) was not evaluated per pre-registration (only triggered on SUPPORTED).
- The parameter grid is limited to 2 fast_periods × 2 slow_periods = 4 combinations per walk-forward period; `risk_free_rate=0.0` and monthly rebalance are fixed (untuned).
- Transaction costs modeled at 3 bps round-trip; real crypto spot trading costs are typically higher, so the cost assumption is favorable to the hypothesis; the verdict is driven by return/DSR/alpha failures, not cost magnitude.
- The benchmark is equal-weight buy-and-hold of the 10 crypto spot fixtures.
- Yahoo Finance close is not dividend-adjusted (not relevant for crypto); adj_close == close.
- **Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance. SMA crossover is long/flat (no shorts), so borrow is inert, but the 3 bps cost assumption is favorable vs real crypto spot trading costs; result is reported honestly.
- **Framework limitation (same as V53–V59):** the walk-forward engine feeds single-asset data sequentially rather than a true synchronous multi-asset panel; the per-asset SMA positions are aggregated into a target book and priced on book.

---

## 9. Next Steps (Per Falsification Chain Protocol)

The V60 direction joins V1–V59 as another honest NOT SUPPORTED result (**60/60 NOT SUPPORTED**). The (crypto_real_expanded, sma_crossover) pair is now closed; do **not** re-open it.

With V60, `crypto_real_expanded` has 3 of its viable classes tested (csm V58, tsmom V59, sma_crossover V60); the remaining viable classes (ema_crossover, dual_momentum, cslv, csmr) are untested. Per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §12, the next agent decides whether the real-market search space is exhausted:
- Six universes fully exhausted (54/54).
- `crypto_real_expanded` PARTIAL (3/6 viable classes tested).
- If NOT exhausted: continue with V61+ on `crypto_real_expanded` using an untested class, following the V24–V59 cadence.
- If exhausted: stop evaluative work and pivot to methodological improvements (resolution floor extrapolation, panel warmup asymmetry, capacity estimation, regime-conditioned falsification, cost realism audit).

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V60 direction. Criteria 2, 3, and 4 fail (criterion 1 passes); the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All V60 tests pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V60 continuation decision in `FALSIFICATION_CHAIN_FINAL_REPORT.md` §12.
**Date:** 2026-12-09
**Status:** COMPLETE — V60 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (60/60 NOT SUPPORTED)


---

## 12. Correction Addendum (2026-12-09) — Panel-Book Normalization

The metrics in Sections 1–11 above were originally recorded with a defect in
`SMACrossoverStrategy.generate_target_weights`: it returned raw per-asset
positions (+1/0) as book weights, so the book-priced panel return was
leveraged by up to N× (10× on crypto_real_expanded) rather than being the
equal-weighted portfolio the scalar signal describes. The strategy now
returns `position / n_assets`, restoring the documented `StrategyBase`
contract `sum(w) == signal` (guard:
`tests/test_panel_book_normalization_regression.py`). Corrected headline
figures are the ones shown in Sections 2–3 above (e.g. OOS volatility
2.968 → 0.297, beta 4.016 → 0.402, total OOS return −100% → +28.3%);
`_EXPECTED` in the test file was re-pinned to the corrected run. **The
verdict is unchanged: NOT SUPPORTED (1/4 criteria).** Criterion 1 still
passes (Sharpe +0.3714 > 0); criteria 2–4 still fail. No parameter was
changed and no threshold was moved.
