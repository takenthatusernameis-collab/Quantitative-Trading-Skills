# Next Research Direction v38 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Reports:** `V37` (futures_real + volatility_managed_momentum, NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_NEXT.md`

---

## 0. Why this direction is genuinely distinct

V38 differs from all 37 prior directions on the hypothesis-class axis:

- **Universe:** real futures spot (all 17 committed contracts: ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B) — continuous 2015-01-02..2025-12-30 (PROVENANCE_FUTURES_REAL.json; sha256 pins per fixture). futures_real appeared in V23 (cross_sectional_momentum), V20 (time_series_momentum), V35 (cross_sectional_low_volatility), V36 (cross_sectional_mean_reversion), V37 (volatility_managed_momentum).
- **Hypothesis class:** multi_pair_zscore_mean_reversion (z-score mean reversion over every pair in an N-asset panel: trades each of the N choose 2 = 136 pairs as an independent z-score spread with `log_ratio` or `ols_hedge` construction; long the cheap leg / short the expensive leg when |z| > entry_z, flat once |z| retreats into [-exit_z, +exit_z]; aggregates per-pair books into a single per-asset target book). **multi_pair_zscore_mean_reversion has been evaluated on largecap_single_name_real (AAPL/MSFT/GOOGL triple and AAPL/GOOGL pair) but never on real futures.** Closed futures_real pairs: CSM (V23), TSMOM (V20), low_volatility (V35), CSMR (V36), vol_managed_momentum (V37). futures_real + multi_pair_zscore_mean_reversion is open.

Does not re-test any closed V1–V37 universe/class pair.

---

## 1. Chosen Direction

Real futures spot testing a multi_pair_zscore_mean_reversion hypothesis class under a fresh pre-registration.

- Universe: 17 liquid futures contracts from the committed fixtures (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B) — full 17-contract universe for maximum cross-sectional diversification (Equity Index: 3, Rates: 3, Energy: 2, Metals: 3, Agriculture: 3, Currency: 3).
- Hypothesis class: multi_pair_zscore_mean_reversion — all 136 pairs traded independently; per pair, construct spread (log_ratio or ols_hedge), z-score with trailing `period` window; enter long spread when z ≤ -entry_z, enter short spread when z ≥ entry_z; exit when |z| ≤ exit_z; per-pair book: +0.5 / -0.5 notional; aggregate book summed across all pairs; monthly rebalance via walk-forward step.
- Benchmark: equal-weight buy-and-hold of all 17 futures contracts (same benchmark convention as V20/V23/V35/V36/V37).

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for SUPPORTED. Any failure → NOT SUPPORTED.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

- `panel_warmup=False`
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional — matches the established real-futures convention (V20, V23, V35, V36, V37).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Walk-forward: Protocol C 24/12/12.
- Held-out: 2024-12-30 to 2025-12-30 (excluded per PROVENANCE_FUTURES_REAL.json).

---

## 3. Held-Out Period

2024-12-30 to 2025-12-30. Excluded from all walk-forward windows. Enforced in code (`_build_panel` filters the common index to `< HELD_OUT_START`).

---

## 4. Universe Specification

Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/`. No new fetch. Universe is all 17 committed fixtures with continuous listings over 2015-2025 (PROVENANCE_FUTURES_REAL.json; sha256 pins per fixture). Selected: ES, NQ, RTY (Equity Index); ZB, ZN, ZF (Rates); CL, NG (Energy); GC, SI, HG (Metals); ZC, ZW, ZS (Agriculture); 6E, 6J, 6B (Currency). Full 17-contract universe (136 pairs) for maximum cross-sectional diversification in pairs trading.

---

## 5. Hypothesis & Falsification

- Hypothesis: multi-pair z-score mean reversion on real futures spot produces positive risk-adjusted OOS returns net of costs.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- `validate_pit=True`, `apply_deflation=True`, `panel_pricing="book"`, `panel_warmup=False`.
- Held-out exclusion enforced in code.
- Grid locked in Section 8 before execution; no parameter tuning after seeing results.

---

## 7. Implementation Notes

- Builder: `multi_pair_zscore_mean_reversion` registered in `STRATEGY_REGISTRY`; verify before execution. Strategy params: `period`, `entry_z`, `exit_z`, `spread_method`, `hedge_ratio`, `hedge_lookback`.
- Test file: `test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py`.
- `_EXPECTED` pinned from first locked-grid run.

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| period | 20, 60 |
| entry_z | 2.0, 2.5 |
| exit_z | 0.5 (fixed) |
| spread_method | log_ratio, ols_hedge |
| hedge_ratio | 1.0 (fixed) |
| hedge_lookback | 30 (fixed) |

2 × 2 × 1 × 2 = 8 parameter configurations. Costs and held-out fixed per Sections 2–3.

---

## 9. Data Provenance

Reuses committed futures spot fixtures (PROVENANCE_FUTURES_REAL.json). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-08
**Status:** PRE-REGISTERED