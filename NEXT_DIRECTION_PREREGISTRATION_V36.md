# Next Research Direction v36 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V35` (futures_real + cross_sectional_low_volatility, NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_NEXT.md`

---

## 0. Why this direction is genuinely distinct

V36 differs from all 35 prior directions on the hypothesis-class axis:

- **Universe:** real futures spot (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, 6E) — 10 committed real fixtures, continuous 2015-01-02..2025-12-30 (PROVENANCE_FUTURES_REAL.json; sha256 pins per fixture). futures_real appeared in V23 (cross_sectional_momentum), V20 (time_series_momentum), and V35 (cross_sectional_low_volatility).
- **Hypothesis class:** cross_sectional_mean_reversion (relative-strength reversal: long bottom long_quantile by trailing lookback return / short top short_quantile, equal-weight within books, monthly rebalance). cross_sectional_mean_reversion has been evaluated on real FX (V26), but **never on real futures**. Closed futures_real pairs: CSM (V23), TSMOM (V20), low_volatility (V35). futures_real + cross_sectional_mean_reversion is open.

Does not re-test any closed V1–V35 universe/class pair.

---

## 1. Chosen Direction

Real futures spot testing a cross_sectional_mean_reversion hypothesis class under a fresh pre-registration.

- Universe: 10 liquid futures contracts from the committed fixtures (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, 6E) — same 10-contract universe as V35 for a clean hypothesis-class comparison on identical data, costs, held-out, and benchmark.
- Hypothesis class: cross_sectional_mean_reversion — rank contracts by trailing lookback-day return each rebalance; long bottom `long_quantile` (recent losers), short top `short_quantile` (recent winners); equal notional (`1 / n_assets`) within each leg; monthly rebalance via walk-forward step.
- Benchmark: equal-weight buy-and-hold of the 10 selected futures contracts.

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
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional — matches the established real-futures convention (V20, V23, V35).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Walk-forward: Protocol C 24/12/12.
- Held-out: 2024-12-30 to 2025-12-30 (excluded per PROVENANCE_FUTURES_REAL.json).

---

## 3. Held-Out Period

2024-12-30 to 2025-12-30. Excluded from all walk-forward windows. Enforced in code (`_build_panel` filters the common index to `< HELD_OUT_START`).

---

## 4. Universe Specification

Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/`. No new fetch. Universe is 10 liquid futures contracts from 17 committed fixtures with continuous listings over 2015-2025 (PROVENANCE_FUTURES_REAL.json; sha256 pins per fixture). Selected: ES, NQ, RTY (Equity Index); ZB, ZN, ZF (Rates); CL, NG (Energy); GC (Metals); 6E (Currency). Identical universe to V35 so the only changing axis is the hypothesis class (mean reversion vs low volatility).

---

## 5. Hypothesis & Falsification

- Hypothesis: cross-sectional mean reversion on real futures spot produces positive risk-adjusted OOS returns net of costs.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- `validate_pit=True`, `apply_deflation=True`, `panel_pricing="book"`, `panel_warmup=False`.
- Held-out exclusion enforced in code.
- Grid locked in Section 8 before execution; no parameter tuning after seeing results.

---

## 7. Implementation Notes

- Builder: `cross_sectional_mean_reversion` must be registered in `STRATEGY_REGISTRY` (it is); verify before execution. Strategy params: `lookback`, `long_quantile`, `short_quantile` (no `rebalance_freq` for CSMR).
- Test file: `test_walk_forward_csmr_benchmark_aware_futures_real.py`.
- `_EXPECTED` pinned from first locked-grid run.

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| lookback | 63, 126, 252 |
| long_quantile | 0.2 (fixed) |
| short_quantile | 0.3 (fixed) |

3 parameter configurations (lookback axis only). Costs and held-out fixed per Sections 2–3.

---

## 9. Data Provenance

Reuses committed futures spot fixtures (PROVENANCE_FUTURES_REAL.json). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED
