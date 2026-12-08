# V46 Completion Record — commodity_real + dual_momentum

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V46.md`
**Prior Chain:** V1–V45 (45 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (0/4 pre-registered criteria passed) |
| **Universe** | 6 committed real US commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/`, provenance in `PROVENANCE_COMMODITY_REAL.json` |
| **Hypothesis Class** | dual_momentum — absolute + relative momentum panel strategy (Antonacci): each period, filter assets with trailing lookback return above the risk-free rate, then select the top quantile by relative momentum; equal weight among selected names; long-only book, cash when no asset clears the absolute-momentum filter; priced at book (`panel_pricing="book"`); monthly rebalance via walk-forward step |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage, matching the V45 commodity_real convention), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (held-out 2024–2025), enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63,126,252]`, `top_quantile=0.2`, `risk_free_rate=0.0` (fixed in pre-registration; no tuning after seeing results). Short lookbacks required because `panel_warmup=False` generates OOS signals on the test window alone (~251–253 bars): a 252-day lookback would signal only on the final bar and be shifted out of range by the one-bar book lag. |
| **Total Trials (DSR)** | n_trials = 12 |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **-0.0319** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **-0.2824** vs **+0.1734** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.9512** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold commodity benchmark) | **0.8037** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

dual_momentum on commodity_real underperforms the equal-weight buy-and-hold commodity benchmark on total return (-28.2% vs +17.3%) with a slightly negative OOS Sharpe (-0.0319), and clears neither the multiple-testing bar (DSR p 0.9512) nor the benchmark-alpha bar (p 0.8037). Because the overall verdict requires all four criteria, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | -0.03186282995170277 |
| Total OOS Return | -0.2823618800037694 |
| Benchmark Total Return | 0.17340333363212723 |
| Alpha | -0.03211244832552551 |
| Alpha p-value | 0.8037468300491728 |
| DSR p-value | 0.9512285424862078 |
| Deflated Sharpe Ratio | 0.048771457513792194 |
| Expected Max Sharpe | 0.6476247814118603 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_trials (DSR) | 12 |
| n_observations | 1498 |

Pinned in `_EXPECTED` of `test_walk_forward_dual_momentum_benchmark_aware_commodity_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (12 trials across the locked lookback grid) drives the DSR correction. The observed Sharpe (-0.0319) is negative and does not clear any criterion.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market commodity ETF fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` |
| Symbols | GLD.csv, SLV.csv, USO.csv, UNG.csv, DBA.csv, DBC.csv |
| Columns | date, open, high, low, close, volume (no `annualized_carry` column → `commodity_real + carry` is NOT viable on these fixtures) |
| Common Index | Intersection across all 6 symbols, restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_dual_momentum_commodity_real_held_out_excluded` (raw fixtures contain held-out rows; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed V1–V45 pair; commodity_real + dual_momentum was not previously evaluated (closed commodity_real classes: cross_sectional_momentum V25, time_series_momentum V9, cross_sectional_low_volatility V32, cross_sectional_mean_reversion, sma_crossover V45) |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |

**23/23 regression guard tests pass (~118s).** V46 adds one additive test file only (`test_walk_forward_dual_momentum_benchmark_aware_commodity_real.py`); no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`) was modified. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V46 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_dual_momentum_commodity_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_dual_momentum_commodity_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_dual_momentum_commodity_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_dual_momentum_commodity_real_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via direct `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed commodity_real fixtures present (6 CSVs) | ✅ Done |
| 2 | Lock grid (lookback [63,126,252], top_quantile 0.2, risk_free_rate 0.0) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Implement benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_dual_momentum_benchmark_aware_commodity_real.py`) |
| 4 | Execute walk-forward with locked grid; pin `_EXPECTED` from first deterministic run | ✅ Done (NOT SUPPORTED, 0/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `V46_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The dual_momentum hypothesis is NOT SUPPORTED on the committed real commodity ETF universe (held-out 2024–2025 excluded).**

Key observations:
- Negative OOS Sharpe (-0.0319) and underperforms equal-weight buy-and-hold on total return (-28.2% vs +17.3%).
- DSR p-value 0.9512 (far above 0.10 multiple-testing threshold) and benchmark alpha p-value 0.8037 (above 0.05) → all four criteria fail → NOT SUPPORTED.
- Overall verdict requires all four criteria.

**Limitations:**
- Held-out period (2024–2025) not evaluated per pre-registration (only triggered on SUPPORTED).
- Locked grid (lookback [63,126,252]); no post-hoc tuning, but the grid is short-lookback-biased by necessity (panel_warmup=False + ~252-bar windows).
- Costs modeled at 3 bps round-trip (commodity ETF convention); the verdict is driven by negative Sharpe / DSR / alpha failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 6 commodity ETFs.
- `commodity_real + carry` is NOT viable on these fixtures (no `annualized_carry` column); commodity_real is now fully closed for all viable classes.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V46 direction joins V1–V45 as another honest NOT SUPPORTED result (**46/46 NOT SUPPORTED**). The (commodity_real, dual_momentum) pair is now closed; do **not** re-open it.

Continuation requires a **fresh pre-registration (V47)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 46 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

Closed pairs now include:
- futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
- commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry not viable — no carry column)

Concrete candidates (unverified — confirm fixtures exist first): `sector_etf_real + time_series_momentum`, `sector_etf_real + sma_crossover`, `sector_etf_real + cross_sectional_mean_reversion`, `largecap_single_name_real + carry`, `largecap_single_name_real + sma_crossover` — any open pair differing on universe or class from all 46 closed directions. Confirm committed real-market fixtures with documented provenance exist for the chosen universe before executing.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V46 direction. All four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V46 protocol
**Date:** 2026-12-08
**Status:** COMPLETE — V46 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (46/46 NOT SUPPORTED)
