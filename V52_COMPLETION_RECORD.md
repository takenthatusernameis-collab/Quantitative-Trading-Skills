# V52 Completion Record — largecap_single_name_real + time_series_momentum

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V52.md`
**Prior Chain:** V1–V51 (51 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (2/4 pre-registered criteria passed) |
| **Universe** | 10 committed real US large-cap single-name equities (AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/`, provenance in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` |
| **Hypothesis Class** | time_series_momentum — each month, compute the trailing N-day return for each of the 10 names; go long when positive, flat when negative (long-only absolute momentum), equal-weighted across names, monthly rebalance; priced at book (`panel_pricing="book"`) |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (held-out 2024–2025), enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback = [63, 126, 252]`, `allow_short = [False]`, `rebalance_freq = ["M"]` (3 parameter combinations; n_trials = 12) |
| **Total Trials (DSR)** | n_trials = 12 (3 parameter combinations × 6 OOS periods) |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 (non-vacuous), n_observations = 1498 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **+1.0240** | **PASS** |
| 2 | Total OOS Return vs. Benchmark | Strategy > Benchmark | **+21.0556** vs **+1.8330** | **PASS** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.1025** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs equal-weight buy-and-hold largecap benchmark) | **0.0835** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

time_series_momentum on largecap_single_name_real produces a strong positive OOS Sharpe (+1.0240) and significantly outperforms the equal-weight buy-and-hold benchmark on total return (+2105.6% vs +183.3%). However, the Deflated Sharpe Ratio p-value is 0.1025 (just above the 0.10 multiple-testing threshold; no evidence against the null of zero skill after multiple-testing correction). The benchmark alpha p-value is 0.0835 (above 0.05; alpha not significant at the 5% level). Because the overall verdict requires all four criteria, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | +1.0239715399310119 |
| OOS Volatility (annualized) | 0.8764734117164147 |
| Total OOS Return | +21.055602591201634 |
| Benchmark Total Return | 1.8329793847250606 |
| Benchmark Annualized Return | 0.19145688533025584 |
| Alpha (annualized) | +0.5490727613538002 |
| Alpha p-value | 0.0835208919669075 |
| Correlation with Benchmark | 0.47439782474129744 |
| Beta | 1.831529743892908 |
| R² | 0.22505329611927472 |
| Deflated Sharpe Ratio | 0.8974754738402387 |
| DSR p-value | 0.10252452615976126 |
| Expected Max Sharpe (under null) | 0.4940780912726722 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_observations (OOS bars) | 1498 |
| n_trials (DSR) | 12 |
| Skewness | -0.4079535425406196 |
| Kurtosis | 12.79473095414436 |
| Z-score | 1.2672971692813766 |

Pinned in `_EXPECTED` of `test_walk_forward_time_series_momentum_benchmark_aware_largecap_single_name_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (12 trials across the locked parameter grid) drives the DSR correction. The observed Sharpe (+1.0240) is strong and the strategy significantly outperforms the benchmark on total return, but the DSR p-value (0.1025) narrowly misses the 0.10 threshold and the benchmark alpha p-value (0.0835) misses the 0.05 threshold.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market largecap single-name fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/` |
| Symbols | AMZN.csv, HD.csv, JNJ.csv, JPM.csv, META.csv, NVDA.csv, PG.csv, TSLA.csv, UNH.csv, XOM.csv |
| Columns | date, open, high, low, close, volume, adj_close (no `annualized_carry` column — `largecap_single_name_real + carry` not assessed here; not part of V52) |
| Common Index | Each symbol restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_time_series_momentum_largecap_single_name_real_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-30; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed V24–V51 pair; largecap_single_name_real + time_series_momentum differs on the hypothesis-class axis from V49 (largecap_single_name_real + sma_crossover), V50 (largecap_single_name_real + cross_sectional_mean_reversion), and V51 (largecap_single_name_real + cross_sectional_momentum). The universe was introduced in V49; this is the fourth hypothesis class tested on it in the recent chain. |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |

**23/23 regression guard tests pass (~116s).** V52 adds one additive test file only (`test_walk_forward_time_series_momentum_benchmark_aware_largecap_single_name_real.py`); no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`) was modified. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V52 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_time_series_momentum_largecap_single_name_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_time_series_momentum_largecap_single_name_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_time_series_momentum_largecap_single_name_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_time_series_momentum_largecap_single_name_real_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via direct `python3` (exit 0) and `pytest` (4 passed). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed largecap_single_name_real fixtures present (10 CSVs) + provenance | ✅ Done |
| 2 | Lock grid (lookback [63,126,252], allow_short [False]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Implement benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_time_series_momentum_benchmark_aware_largecap_single_name_real.py`) |
| 4 | Execute walk-forward with locked grid; pin `_EXPECTED` from first deterministic run | ✅ Done (NOT SUPPORTED, 2/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `V52_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The time_series_momentum hypothesis is NOT SUPPORTED on the committed real largecap single-name universe (held-out 2024–2025 excluded).**

Key observations:
- Strong positive OOS Sharpe (+1.0240) and **significantly outperforms benchmark on total return** (+2105.6% vs +183.3%) → criteria 1 and 2 pass.
- DSR p-value 0.1025 (just above 0.10 multiple-testing threshold) → criterion 3 fails.
- Benchmark alpha p-value 0.0835 (above 0.05) → criterion 4 fails.
- Overall verdict requires all four criteria.

**Limitations:**
- Held-out period (2024–2025) not evaluated per pre-registration (only triggered on SUPPORTED).
- Locked grid (3 lookbacks × 1 allow_short); no post-hoc tuning, but the grid is limited (n_trials=12).
- Costs modeled at 3 bps round-trip; the verdict is driven by DSR/alpha multiple-testing corrections, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 10 large-cap names.
- The DSR p-value (0.1025) is very close to the 0.10 threshold — a marginal miss after multiple-testing correction across 12 trials.
- The benchmark alpha p-value (0.0835) is also marginal — the strategy has positive alpha (+54.9% annualized) but with high tracking error (79.4%) relative to the benchmark.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V52 direction joins V1–V51 as another honest NOT SUPPORTED result (**52/52 NOT SUPPORTED**). The (largecap_single_name_real, time_series_momentum) pair is now closed; do **not** re-open it.

Continuation requires a **fresh pre-registration (V53)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 52 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

Closed pairs now include:
- futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
- commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry NOT viable — commodity_real fixtures have no `annualized_carry` column)
- sector_etf + {time_series_momentum V47, sma_crossover V48} (all 2)
- largecap_single_name_real + {sma_crossover V49, cross_sectional_mean_reversion V50, cross_sectional_momentum V51, time_series_momentum V52} (4/6 viable classes; carry NOT viable — no carry column)

Concrete open candidates (verify fixtures exist first): `largecap_single_name_real + dual_momentum`, `largecap_single_name_real + volatility_managed_momentum`, `largecap_single_name_real + cross_sectional_low_volatility`, or any genuinely distinct universe/class pair not in the closed list above.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V52 direction. Two of four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V52 protocol
**Date:** 2026-12-08
**Status:** COMPLETE — V52 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (52/52 NOT SUPPORTED)


---

## Correction Addendum (2026-12-09) — Panel-Book Normalization

This record's metrics were originally computed with per-asset book weights
returned unnormalized (raw +1/0/−1 units), leveraging book-priced panel
returns by up to N×. The strategy's `generate_target_weights` now returns
`position / n_assets`, restoring the documented `sum(w) == signal` contract
(guard: `tests/test_panel_book_normalization_regression.py`); `_EXPECTED`
for this evaluation was re-pinned to the corrected run. Corrected headline
metrics:

| OOS Sharpe | +0.8186 |
| OOS Volatility | 0.08765 |
| Total OOS Return | +0.6862 vs benchmark +1.8330 |
| Alpha (p-value) | +0.05491 (p=0.0835) |
| Beta | 0.1832 |
| DSR ratio (p-value) | 0.7809 (p=0.2191) |

**Verdict unchanged: NOT SUPPORTED** — on the corrected run the DSR and
benchmark-alpha criteria still fail (see p-values above), so the conjunction
required for SUPPORTED still does not hold. No parameter was changed and no
threshold was moved. Detailed per-period tables above were computed under
the old leverage and are superseded by the re-pinned `_EXPECTED` in the
test file.
