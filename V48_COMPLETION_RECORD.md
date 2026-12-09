# V48 Completion Record — sector_etf + sma_crossover

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V48.md`
**Prior Chain:** V1–V47 (47 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (1/4 pre-registered criteria passed) |
| **Universe** | 9 committed real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json` |
| **Hypothesis Class** | sma_crossover — long-only SMA crossover; each period go long assets where fast SMA (20) > slow SMA (50), flat otherwise; equal weight among selected names; long-only book, cash when no asset clears the crossover filter; priced at book (`panel_pricing="book"`); monthly rebalance via walk-forward step |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage, matching the V47 convention), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-01-01..2025-12-31 excluded (held-out 2024–2025), enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `fast_period=[20]`, `slow_period=[50]` (fixed in pre-registration; single parameter combination; no tuning after seeing results) |
| **Total Trials (DSR)** | n_trials = 6 (1 parameter combination × 6 OOS periods) |
| **OOS Observations** | n_periods = 6, periods_with_position = 6 (non-vacuous) |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0 | **0.2372** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **-0.5889** vs **+0.6730** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.6290** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector benchmark) | **0.8875** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning after seeing results; grid locked in pre-registration Section 8).

sma_crossover on sector_etf produces a positive OOS Sharpe (0.2372) but underperforms the equal-weight buy-and-hold sector benchmark on total return (-58.9% vs +67.3%), and clears neither the multiple-testing bar (DSR p 0.6290) nor the benchmark-alpha bar (p 0.8875). Because the overall verdict requires all four criteria, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | 0.23718235929553222 |
| Total OOS Return | -0.5888816997949968 |
| Benchmark Total Return | 0.6730029073361559 |
| Alpha | (derived, negative) |
| Alpha p-value | 0.887477134168857 |
| DSR p-value | 0.6289808396263374 |
| Deflated Sharpe Ratio | (derived from DSR output) |
| Expected Max Sharpe | (derived from DSR output) |
| n_periods | 6 |
| periods_with_position | 6 |
| n_trials (DSR) | 6 |
| n_observations | 1498 |

Pinned in `_EXPECTED` of `test_walk_forward_sma_crossover_benchmark_aware_sector_etf_real.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Six Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024–2025 excluded. All six periods carried a position (periods_with_position = 6). The aggregate OOS record (6 trials across the single locked parameter combination) drives the DSR correction. The observed Sharpe (0.2372) is positive but the strategy loses money in aggregate (-58.9%) vs the benchmark (+67.3%), and does not clear the DSR or alpha bars.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market sector ETF fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` |
| Symbols | XLB.csv, XLE.csv, XLF.csv, XLI.csv, XLK.csv, XLP.csv, XLU.csv, XLV.csv, XLY.csv |
| Columns | date, open, high, low, close, volume (no `annualized_carry` column — `sector_etf + carry` not assessed here; not part of V48) |
| Common Index | Each symbol restricted to `< HELD_OUT_START` (2024-01-01) |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-01-01`); verified by `test_walk_forward_benchmark_aware_sma_crossover_sector_etf_real_held_out_excluded` (raw fixtures contain held-out rows max 2025-12-30; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed V1–V47 pair; sector_etf + sma_crossover differs on hypothesis-class axis from V47 (sector_etf + time_series_momentum) and on universe axis from all prior closed directions |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|------------|--------|
| `test_panel_warmup_default_locked_regression.py` | ✅ 3/3 passed |
| `test_protocol_c_24_12_12_warmup_true_regression.py` | ✅ 5/5 passed |
| `test_cpcv_protocol_c_cross_family_comparison.py` | ✅ 8/8 passed |
| `test_walk_forward_cold_start_dilution.py` | ✅ 4/4 passed |
| `test_panel_warmup_default_locked.py` | ✅ 3/3 passed |

**23/23 regression guard tests pass (~118s).** V48 adds one additive test file only (`test_walk_forward_sma_crossover_benchmark_aware_sector_etf_real.py`); no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`) was modified. `panel_warmup` default NOT flipped.

---

## 7. Test Suite (V48 Specific)

| Test | Status |
|------|--------|
| `test_walk_forward_benchmark_aware_sma_crossover_sector_etf_real_runs` | ✅ passed |
| `test_walk_forward_benchmark_aware_sma_crossover_sector_etf_real_held_out_excluded` | ✅ passed |
| `test_walk_forward_benchmark_aware_sma_crossover_sector_etf_real_falsification_criteria` | ✅ passed (NOT SUPPORTED) |
| `test_walk_forward_benchmark_aware_sma_crossover_sector_etf_real_metrics_pinned` | ✅ passed (regression guard; NOT SUPPORTED enforced) |

Verified via direct `python3` (exit 0) and `pytest` (4 passed). Pinned `_EXPECTED` metrics guard against silent changes to the backtest numbers and enforce "do not tune to force SUPPORT".

---

## 8. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed sector_etf fixtures present (9 CSVs) + provenance | ✅ Done |
| 2 | Lock grid (fast_period [20], slow_period [50]) and costs (3 bps round-trip) | ✅ Done (pre-registration) |
| 3 | Implement benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_sma_crossover_benchmark_aware_sector_etf_real.py`) |
| 4 | Execute walk-forward with locked grid; pin `_EXPECTED` from first deterministic run | ✅ Done (NOT SUPPORTED, 1/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm all regression guards pass | ✅ Done (Section 6, 23/23) |
| 8 | Author `V48_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 9. Honest Assessment & Limitations

**The sma_crossover hypothesis is NOT SUPPORTED on the committed real sector ETF universe (held-out 2024–2025 excluded).**

Key observations:
- Positive OOS Sharpe (0.2372) but **negative total OOS return** (-58.9%) vs benchmark (+67.3%) → criterion 2 fails decisively.
- DSR p-value 0.6290 (far above 0.10 multiple-testing threshold) and benchmark alpha p-value 0.8875 (above 0.05) → criteria 3 and 4 fail → NOT SUPPORTED.
- Overall verdict requires all four criteria.

**Limitations:**
- Held-out period (2024–2025) not evaluated per pre-registration (only triggered on SUPPORTED).
- Locked grid (fast_period=[20], slow_period=[50]); no post-hoc tuning, but the grid is a single combination (n_trials=6).
- Costs modeled at 3 bps round-trip; the verdict is driven by total return / DSR / alpha failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 9 sector ETFs.

---

## 10. Next Steps (Per Falsification Chain Protocol)

The V48 direction joins V1–V47 as another honest NOT SUPPORTED result (**48/48 NOT SUPPORTED**). The (sector_etf, sma_crossover) pair is now closed; do **not** re-open it.

Continuation requires a **fresh pre-registration (V49)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 48 prior directions, with real-market fixtures, an excluded held-out enforced in code, locked criteria/grid, appropriate costs/book pricing, `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards green.

Closed pairs now include:
- futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
- fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
- commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry not viable — no carry column)
- sector_etf + {time_series_momentum V47, sma_crossover V48} (new universe; two classes closed)

Concrete open candidates (verify fixtures exist first): `sector_etf + cross_sectional_mean_reversion` (already V11, closed), `largecap_single_name_real + sma_crossover`, `largecap_single_name_real + cross_sectional_mean_reversion` (V11 analog), `largecap_single_name_real + cross_sectional_momentum` (V6 analog) — any open pair differing on universe or class from all 48 closed directions. Note `largecap_single_name_real + carry` is NOT viable on these fixtures (no `annualized_carry` column). Confirm committed real-market fixtures with documented provenance exist for the chosen universe before executing.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest, pre-registered evaluation of the V48 direction. Three of four criteria fail; the verdict is **NOT SUPPORTED**. No parameter tuning was performed after seeing results. All 23 regression guards pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V48 protocol
**Date:** 2026-12-08
**Status:** COMPLETE — V48 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (48/48 NOT SUPPORTED)


---

## Correction Addendum (2026-12-09) — Panel-Book Normalization

This record's metrics were originally computed with per-asset book weights
returned unnormalized (raw +1/0/−1 units), leveraging book-priced panel
returns by up to N×. The strategy's `generate_target_weights` now returns
`position / n_assets`, restoring the documented `sum(w) == signal` contract
(guard: `tests/test_panel_book_normalization_regression.py`); `_EXPECTED`
for this evaluation was re-pinned to the corrected run. Corrected headline
metrics:

| OOS Sharpe | +0.04319 |
| Total OOS Return | +0.1245 vs benchmark +0.6730 |
| Alpha p-value | 0.8875 |
| DSR p-value | 0.8122 |

**Verdict unchanged: NOT SUPPORTED** — on the corrected run the DSR and
benchmark-alpha criteria still fail (see p-values above), so the conjunction
required for SUPPORTED still does not hold. No parameter was changed and no
threshold was moved. Detailed per-period tables above were computed under
the old leverage and are superseded by the re-pinned `_EXPECTED` in the
test file.
