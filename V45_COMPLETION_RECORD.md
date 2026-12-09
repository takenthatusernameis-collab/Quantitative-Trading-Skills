# V45 Completion Record — commodity_real + sma_crossover

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V45.md`
**Prior Chain:** V1–V44 (44 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (2/4 pre-registered criteria passed; criteria 3 and 4 failed) |
| **Universe** | 6 committed real US commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/`, provenance in `PROVENANCE_COMMODITY_REAL.json` |
| **Hypothesis Class** | sma_crossover — per-asset fast/slow SMA crossover (fast=20, slow=50); long when fast > slow, flat otherwise; per-asset target priced at book (`panel_pricing="book"`); equal-weight mean of per-asset positions; monthly rebalance via walk-forward step |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage, matching the V9/V25/V32 commodity_real convention), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (held-out 2024–2025), enforced in code (`_build_panel` filters common index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `fast_period=20`, `slow_period=50` (fixed; no tuning grid — no parameter search influences the result) |
| **Total Trials (DSR)** | 6 |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **+0.3966** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.5689** vs **+0.1734** | **PASS** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.5563** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold commodity benchmark) | **0.3795** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

Interpretation caution: sma_crossover on commodity_real produces a positive OOS Sharpe (+0.3966) and beats the equal-weight buy-and-hold commodity benchmark on total return (+56.9% vs +17.3%), but the decisive multiple-testing bar is not met: DSR p-value (0.5563) and benchmark alpha p-value (0.3795) both exceed their thresholds. Because the overall verdict requires all four criteria to pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | 0.3965824267435611 |
| Total OOS Return | 0.5688633299188144 |
| Benchmark Total Return | 0.17340333363212723 |
| DSR p-value | 0.5562665344176141 |
| Alpha p-value | 0.3794766847091663 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_trials (DSR) | 6 |

Pinned in `_EXPECTED` of `test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (6 trials across the single locked fast/slow configuration) drives the DSR correction. The observed Sharpe (0.3966) does not clear the multiple-testing bar.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market commodity ETF fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` |
| Symbols | GLD.csv, SLV.csv, USO.csv, UNG.csv, DBA.csv, DBC.csv |
| Common Index | Intersection across all 6 symbols, restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_sma_crossover_commodity_real_held_out_excluded` (raw fixtures contain held-out rows; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed V1–V44 pair; commodity_real + sma_crossover was not previously evaluated (closed commodity_real classes: cross_sectional_momentum V25, time_series_momentum V9, cross_sectional_low_volatility V32) |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |

**23/23 regression guard tests pass.** V45 adds one additive test file only (`test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py`); no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`) was modified. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V45 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_sma_crossover_commodity_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_sma_crossover_commodity_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_sma_crossover_commodity_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_sma_crossover_commodity_real_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via direct `python3` (exit 0). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed commodity_real fixtures present (6 CSVs) | ✅ Done |
| 2 | Lock grid (fast=20, slow=50) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Implement benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py`) |
| 4 | Execute walk-forward with locked grid; pin `_EXPECTED` from first deterministic run | ✅ Done (NOT SUPPORTED, 2/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `V45_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The sma_crossover hypothesis is NOT SUPPORTED on the committed real commodity ETF universe (held-out 2024–2025 excluded).**

Key observations:
- Positive OOS Sharpe (+0.3966) and beats equal-weight buy-and-hold on total return (+56.9% vs +17.3%), but...
- DSR p-value 0.5563 (above 0.10 multiple-testing threshold) and benchmark alpha p-value 0.3795 (above 0.05) → criteria 3 and 4 fail → NOT SUPPORTED.
- Overall verdict requires all four criteria.

**Limitations:**
- Held-out period (2024–2025) not evaluated per pre-registration (only triggered on SUPPORTED).
- Single locked configuration (fast=20, slow=50); no parameter search, so no data-mining from tuning, but limited robustness coverage across lookbacks.
- Costs modeled at 3 bps round-trip (commodity ETF convention); the verdict is driven by DSR/alpha significance failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 6 commodity ETFs.
- Edge is concentrated in 'bull_high' regime (regime_robustness = 'fragile'); Sharpe spread across regimes is 3.48.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V45 direction joins V1–V44 as another honest NOT SUPPORTED result (**45/45 NOT SUPPORTED**). The (commodity_real, sma_crossover) pair is now closed; do **not** re-open it.

Continuation requires a **fresh pre-registration (V46)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 45 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

Concrete candidates (unverified — confirm fixtures exist first): `commodity_real + carry`, `commodity_real + dual_momentum`, `commodity_real + cross_sectional_mean_reversion`, `sector_etf + sma_crossover`, `sector_etf + time_series_momentum`, `largecap_single_name_real + sma_crossover`, `largecap_single_name_real + carry` — any open pair differing on universe or class from all 45 closed directions.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V45 direction. Criteria 1 and 2 pass; criteria 3 and 4 fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V45 protocol
**Date:** 2026-12-08
**Status:** COMPLETE — V45 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (45/45 NOT SUPPORTED)


---

## Correction Addendum (2026-12-09) — Panel-Book Normalization

This record's metrics were originally computed with per-asset book weights
returned unnormalized (raw +1/0/−1 units), leveraging book-priced panel
returns by up to N×. The strategy's `generate_target_weights` now returns
`position / n_assets`, restoring the documented `sum(w) == signal` contract
(guard: `tests/test_panel_book_normalization_regression.py`); `_EXPECTED`
for this evaluation was re-pinned to the corrected run. Corrected headline
metrics:

| OOS Sharpe | +0.2275 |
| Total OOS Return | +0.2501 vs benchmark +0.1734 |
| Alpha p-value | 0.3795 |
| DSR p-value | 0.7212 |

**Verdict unchanged: NOT SUPPORTED** — on the corrected run the DSR and
benchmark-alpha criteria still fail (see p-values above), so the conjunction
required for SUPPORTED still does not hold. No parameter was changed and no
threshold was moved. Detailed per-period tables above were computed under
the old leverage and are superseded by the re-pinned `_EXPECTED` in the
test file.
