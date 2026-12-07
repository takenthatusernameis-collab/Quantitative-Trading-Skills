# Next Research Direction v32 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `NEXT_DIRECTION_PREREGISTRATION_V31.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **thirty-one universes/classes, all honest NOT SUPPORTED** (V1–V31). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V32 differs on the **hypothesis axis** (new class on an existing universe):

- **Universe:** real US commodity ETFs (6 funds: GLD, SLV, USO, UNG, DBA, DBC) — committed fixtures in `PROVENANCE_COMMODITY_REAL.json`, common panel 2015-01-02..2025-12-30, held-out 2024-01-01..2025-12-31. Commodity ETFs previously appeared in V9 (TSMOM), V25 (CSM); **low-volatility has not** been formally evaluated on this universe.
- **Hypothesis class:** Cross-Sectional Low-Volatility (Defensive) — rank assets by trailing realized volatility each rebalance; long bottom `long_quantile` (lowest-volatility / defensive), short top `short_quantile` (highest-volatility / aggressive); equal weight `1 / n_assets` within each leg; monthly rebalance via walk-forward step.
- vs. V9 (real commodity ETFs + TSMOM): same universe, different hypothesis class — distinct on hypothesis axis.
- vs. V25 (real commodity ETFs + CSM): same universe, different hypothesis class — distinct on hypothesis axis.
- vs. V12 (real index ETFs + low-volatility): different universe (index ETFs vs commodity ETFs), same hypothesis class — distinct on universe axis.
- vs. V31 (real sector ETFs + low-volatility): different universe (sector ETFs vs commodity ETFs), same hypothesis class — distinct on universe axis.
- Does **not** re-test any closed V1–V31 pair. The (real commodity ETF, low-volatility) pair is new as a formally evaluated direction.

---

## 1. Chosen Direction

**Real-market US commodity ETF universe testing a cross-sectional low-volatility (defensive) hypothesis class under a fresh pre-registration.**

- Universe: 6 real commodity ETF fixtures (see Section 4).
- Hypothesis class: cross-sectional low-volatility — rank assets by trailing realized volatility; long bottom `long_quantile` (lowest-vol / defensive), short top `short_quantile` (highest-vol / aggressive); equal weight `1 / n_assets` within each leg; monthly rebalance.
- Benchmark: equal-weight buy-and-hold of all 6 commodity ETFs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe ratio | > 0.5 |
| 2 | Total OOS return vs equal-weight benchmark | > benchmark |
| 3 | Deflated Sharpe Ratio p-value | < 0.10 |
| 4 | Alpha p-value (vs benchmark) | < 0.05 |

---

## 3. Held-out period

2024-01-01 .. 2025-12-31 — excluded from all walk-forward training windows; must not be inspected or tuned on. Clean held-out, never used.

---

## 4. Committed real fixtures

`skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` — 6 CSVs (GLD, SLV, USO, UNG, DBA, DBC) plus `PROVENANCE_COMMODITY_REAL.json`. Common panel 2015-01-02..2025-12-30.

---

## 5. Methodological controls

- Held-out filter `< 2024-01-01` enforced in `_build_panel`.
- Equal-weight benchmark.
- `walk_forward_analysis` Protocol C: train 24 months / test 12 months / step 12 months.
- Book pricing (long/short legs priced separately); no net-exposure pricing.
- `panel_warmup=False`.
- `apply_deflation=True` (DSR on pooled OOS record).
- `validate_pit=True`.
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional per trade, consistent with V24–V31 cadence.

---

## 6. Implementation notes

Mirror `skills/quantitative-backtesting/tests/test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` (V12) and `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_sector_etf_real.py` (V31) cadence. Pin `_EXPECTED` from first locked-grid run. Confirm regression guards pass:
- `test_panel_warmup_default_locked_regression.py` (3/3)
- `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5)
- `test_cpcv_protocol_c_cross_family_comparison.py` (8/8)

---

## 7. Locked Section 8 grid

**Locked pre-evaluation:**

- Lookback windows: `{63, 126, 252}` trading days (trailing realized vol per asset).
- Long book quantile (lowest-vol / defensive): `{0.2}` (fixed).
- Short book quantile (highest-vol / aggressive): `{0.35}` (fixed; asymmetric books with 6 assets: ceil(6*0.2)=2 long, ceil(6*0.35)=3 short).
- Rebalance frequency: `{"M"}` (monthly; single value; does not multiply trial count).
- Total grid size: 3 × 1 × 1 × 1 = 3 combinations. Walk-forward steps (6 periods) yield `n_trials = 3 × 6 = 18` for DSR correction.

---

## 8. Provenance

Fixtures + `PROVENANCE_COMMODITY_REAL.json` (sha256 pins per fixture). No live network.

---

## 9. Sign-off

Pre-registered 2026-12-07. Execution pending.
