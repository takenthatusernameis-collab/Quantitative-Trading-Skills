# V47 Completion Record — sector_etf + time_series_momentum

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V47.md`
**Prior Chain:** V1–V46 (46 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (2/4 pre-registered criteria passed) |
| **Universe** | 9 committed real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json` |
| **Hypothesis Class** | time_series_momentum — long-only trailing lookback return; each period go long assets whose trailing lookback return exceeds 0, flat otherwise; equal weight among selected names; long-only book, cash when no asset clears the momentum filter; priced at book (`panel_pricing="book"`); monthly rebalance via walk-forward step |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage, matching the V45/V46 convention), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (held-out 2024–2025), enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63,126,252]`, `allow_short=[False]` (fixed in pre-registration; no tuning after seeing results). Short lookbacks required because `panel_warmup=False` generates OOS signals on the test window alone (~251–253 bars). |
| **Total Trials (DSR)** | n_trials = 12 |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **0.4538** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **0.8887** vs **+0.6730** | **PASS** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.5975** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector benchmark) | **0.5049** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

time_series_momentum on sector_etf beats the equal-weight buy-and-hold sector benchmark on total return (88.9% vs 67.3%) with a positive OOS Sharpe (0.4538), but clears neither the multiple-testing bar (DSR p 0.5975) nor the benchmark-alpha bar (p 0.5049). Because the overall verdict requires all four criteria, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | 0.4538138683738494 |
| Total OOS Return | 0.8886813191075023 |
| Benchmark Total Return | 0.6730029073361559 |
| Alpha | 0.14551505066840026 |
| Alpha p-value | 0.5049073980023038 |
| DSR p-value | 0.5974987578684691 |
| Deflated Sharpe Ratio | 0.40250124213153093 |
| Expected Max Sharpe | 0.5567722755677335 |
| n_periods | 6 |
| periods_with_position | 6 |
| n_trials (DSR) | 12 |
| n_observations | 1498 |

Pinned in `_EXPECTED` of `test_walk_forward_time_series_momentum_benchmark_aware_sector_etf_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (12 trials across the locked lookback grid) drives the DSR correction. The observed Sharpe (0.4538) is positive but does not clear the DSR or alpha bars.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market sector ETF fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` |
| Symbols | XLB.csv, XLE.csv, XLF.csv, XLI.csv, XLK.csv, XLP.csv, XLU.csv, XLV.csv, XLY.csv |
| Columns | date, open, high, low, close, volume (no `annualized_carry` column — `sector_etf + carry` not assessed here; not part of V47) |
| Common Index | Each symbol restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_time_series_momentum_sector_etf_real_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-30; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed V1–V46 pair; sector_etf is a new universe not present in any closed direction (closed universes are futures_real, index_etf_real, fx_real, commodity_real only) |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |

**23/23 regression guard tests pass (~118s).** V47 adds one additive test file only (`test_walk_forward_time_series_momentum_benchmark_aware_sector_etf_real.py`); no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`) was modified. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V47 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_time_series_momentum_sector_etf_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_time_series_momentum_sector_etf_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_time_series_momentum_sector_etf_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_time_series_momentum_sector_etf_real_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via direct `python3` (exit 0) and `pytest` (4 passed). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed sector_etf fixtures present (9 CSVs) + provenance | ✅ Done |
| 2 | Lock grid (lookback [63,126,252], allow_short [False]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Implement benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_time_series_momentum_benchmark_aware_sector_etf_real.py`) |
| 4 | Execute walk-forward with locked grid; pin `_EXPECTED` from first deterministic run | ✅ Done (NOT SUPPORTED, 2/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `V47_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The time_series_momentum hypothesis is NOT SUPPORTED on the committed real sector ETF universe (held-out 2024–2025 excluded).**

Key observations:
- Positive OOS Sharpe (0.4538) and outperforms equal-weight buy-and-hold on total return (88.9% vs 67.3%).
- DSR p-value 0.5975 (far above 0.10 multiple-testing threshold) and benchmark alpha p-value 0.5049 (above 0.05) → criteria 3 and 4 fail → NOT SUPPORTED.
- Overall verdict requires all four criteria.

**Limitations:**
- Held-out period (2024–2025) not evaluated per pre-registration (only triggered on SUPPORTED).
- Locked grid (lookback [63,126,252], allow_short [False]); no post-hoc tuning, but the grid is short-lookback-biased by necessity (panel_warmup=False + ~252-bar windows).
- Costs modeled at 3 bps round-trip; the verdict is driven by DSR / alpha failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 9 sector ETFs.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V47 direction joins V1–V46 as another honest NOT SUPPORTED result (**47/47 NOT SUPPORTED**). The (sector_etf, time_series_momentum) pair is now closed; do **not** re-open it.

Continuation requires a **fresh pre-registration (V48)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 47 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

Closed pairs now include:
- futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
- commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry not viable — no carry column)
- sector_etf + {time_series_momentum V47} (new universe; open candidates remain for other classes)

Concrete open candidates (verify fixtures exist first): `sector_etf + sma_crossover`, `sector_etf + cross_sectional_mean_reversion`, `largecap_single_name_real + sma_crossover` — any open pair differing on universe or class from all 47 closed directions. Confirm committed real-market fixtures with documented provenance exist for the chosen universe before executing. Note `largecap_single_name_real + carry` is NOT viable on these fixtures (no `annualized_carry` column).

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V47 direction. Two of four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V47 protocol
**Date:** 2026-12-08
**Status:** COMPLETE — V47 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (47/47 NOT SUPPORTED)


---

## Correction Addendum (2026-12-09) — Panel-Book Normalization

This record's metrics were originally computed with per-asset book weights
returned unnormalized (raw +1/0/−1 units), leveraging book-priced panel
returns by up to N×. The strategy's `generate_target_weights` now returns
`position / n_assets`, restoring the documented `sum(w) == signal` contract
(guard: `tests/test_panel_book_normalization_regression.py`); `_EXPECTED`
for this evaluation was re-pinned to the corrected run. Corrected headline
metrics:

| OOS Sharpe | +0.1849 |
| Total OOS Return | +0.1954 vs benchmark +0.6730 |
| Alpha (p-value) | +0.01617 (p=0.5049) |
| DSR p-value | 0.8020 |

**Verdict unchanged: NOT SUPPORTED** — on the corrected run the DSR and
benchmark-alpha criteria still fail (see p-values above), so the conjunction
required for SUPPORTED still does not hold. No parameter was changed and no
threshold was moved. Detailed per-period tables above were computed under
the old leverage and are superseded by the re-pinned `_EXPECTED` in the
test file.
