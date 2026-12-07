# Next Research Direction v30 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `NEXT_DIRECTION_PREREGISTRATION_V29.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-nine universes/classes, all honest NOT SUPPORTED** (V1–V29). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V30 differs on the **hypothesis axis** (new class on an existing universe):

- **Universe:** real US sector SPDR ETFs (9 funds: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `PROVENANCE_SECTOR_ETF.json`, common panel 2015-01-02..2025-12-30, held-out 2024-01-01..2025-12-31. Sector ETFs previously appeared in V11 (CSMR) and V27 (CSM); carry has **not** been evaluated on this universe.
- **Hypothesis class:** Cross-Sectional Carry — rank sector ETFs by trailing carry (yield/dividend proxy) each rebalance; long top `long_quantile` (high carry), short bottom `short_quantile` (low carry); equal weight `1 / n_assets` within each leg; monthly rebalance via walk-forward step.
- vs. V11 (real sector ETFs + CSMR): same universe, different hypothesis class — distinct on hypothesis axis.
- vs. V27 (real sector ETFs + CSM): same universe, different hypothesis class — distinct on hypothesis axis.
- vs. crypto carry (V4 family): different universe.
- Does **not** re-test any closed V1–V29 pair. The (real sector ETF, carry) pair is new as a formal evaluated direction.

---

## 1. Chosen Direction

**Real-market US sector SPDR ETF universe testing a cross-sectional carry hypothesis class under a fresh pre-registration.**

- Universe: 9 real sector SPDR ETF fixtures (see Section 4).
- Hypothesis class: cross-sectional carry — rank assets by trailing carry signal; long top `long_quantile` (high carry), short bottom `short_quantile` (low carry); equal weight `1 / n_assets` within each leg; monthly rebalance.
- Benchmark: equal-weight buy-and-hold of all 9 sector ETFs.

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

`skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` — 9 CSVs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) plus `PROVENANCE_SECTOR_ETF.json`. Common panel 2015-01-02..2025-12-30.

---

## 5. Methodological controls

- Held-out filter `< 2024-01-01` enforced in `_build_panel`.
- Equal-weight benchmark.
- `walk_forward_analysis` Protocol C: train 24 / test 12 / step 12 months.
- Book pricing (long/short legs priced separately); no net-exposure pricing.
- `panel_warmup=False`.
- `apply_deflation=True` (DSR on pooled OOS record).
- `validate_pit=True`.
- Costs: 3 bps commission + 1 bps slippage = 4 bps round-trip per notional (consistent with V24–V29 cadence; adjust if carry test conventions differ — confirm against `test_walk_forward_etf_carry_benchmark_aware.py`).

---

## 6. Implementation notes

Mirror `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_crypto_real.py` (V29) cadence. Pin `_EXPECTED` from first locked-grid run. Confirm regression guards pass:
- `test_panel_warmup_default_locked_regression.py` (3/3)
- `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5)
- `test_cpcv_protocol_c_cross_family_comparison.py` (8/8)

---

## 7. Locked Section 8 grid

To be filled by executing agent after inspecting `test_walk_forward_etf_carry_benchmark_aware.py` carry grid; lock before running. Candidate: carry lookback [21, 63, 126], threshold [0.0, 0.005, 0.01], position sizing [carry_weighted, equal_weight, vol_targeted], rebalance [M].

---

## 8. Provenance

Fixtures + `PROVENANCE_SECTOR_ETF.json` (sha256 pins per fixture). No live network.

---

## 9. Sign-off

Pre-registered 2026-12-07. Execution pending.
