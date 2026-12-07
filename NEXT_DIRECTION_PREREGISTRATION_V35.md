# Next Research Direction v35 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V34` (NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`

---

## 0. Why this direction is genuinely distinct

V35 differs from all 34 prior directions on at least one axis:

- **Universe:** real futures spot (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B) — 17 committed real fixtures, continuous 2015-01-02..2025-12-30. futures_real appeared in V23 (CSM) and V20 (TSMOM), but **never with a low-volatility hypothesis class**.
- **Hypothesis class:** cross-sectional low volatility (defensive: long the lowest trailing-volatility quantile, short the highest, monthly rebalance) — tested on real index ETFs (V12), real sector ETFs (V31), real commodity ETFs (V32), and real FX (V34), but **never on real futures**. The (real futures, cross-sectional low volatility) pair is new.

Does not re-test any closed V1–V34 universe/class pair. Closed futures_real pairs: CSM (V23), TSMOM (V20). futures_real + low_volatility is open.

---

## 1. Chosen Direction

Real futures spot testing a cross-sectional low-volatility hypothesis class under a fresh pre-registration.

- Universe: 10 liquid futures contracts from the 17 committed fixtures (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, 6E) — selected for sector diversity and liquidity.
- Hypothesis class: cross-sectional low volatility — long bottom ``long_quantile`` by trailing realized vol, short top ``short_quantile``, equal-weight within books, monthly rebalance via walk-forward step.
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

- ``panel_warmup=False``
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional — matches the established V24–V34 convention.
- Pricing: ``panel_pricing="book"``, ``apply_deflation=True``, ``validate_pit=True``.
- Walk-forward: Protocol C 24/12/12.
- Held-out: 2024-12-30 to 2025-12-30 (excluded per PROVENANCE_FUTURES_REAL.json).

---

## 3. Held-Out Period

2024-12-30 to 2025-12-30. Excluded from all walk-forward windows. Enforced in code (``_build_panel`` filters the common index to ``< HELD_OUT_START``).

---

## 4. Universe Specification

Reuses ``skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/``. No new fetch. Universe is 10 liquid futures contracts from 17 committed fixtures with continuous listings over 2015-2025 (PROVENANCE_FUTURES_REAL.json; sha256 pins per fixture). Selected: ES, NQ, RTY (Equity Index); ZB, ZN, ZF (Rates); CL, NG (Energy); GC (Metals); 6E (Currency). Partial-history contracts excluded to keep a common panel with no survivorship artifacts.

---

## 5. Hypothesis & Falsification

- Hypothesis: cross-sectional low volatility on real futures spot produces positive risk-adjusted OOS returns net of costs.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- ``validate_pit=True``, ``apply_deflation=True``, ``panel_pricing="book"``, ``panel_warmup=False``.
- Held-out exclusion enforced in code.
- Grid locked in Section 8 before execution; no parameter tuning after seeing results.

---

## 7. Implementation Notes

- Builder: ``cross_sectional_low_volatility`` must be registered in ``STRATEGY_REGISTRY`` (it is); verify before execution.
- Test file: ``test_walk_forward_cslv_benchmark_aware_futures_real.py``.
- ``_EXPECTED`` pinned from first locked-grid run.

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| lookback | 63, 126, 252 |
| long_quantile | 0.2 (fixed) |
| short_quantile | 0.35 (fixed) |
| rebalance_freq | M (fixed) |
| commission | 0.0002 |
| slippage | 0.0001 |

3 parameter configurations (lookback axis only).

---

## 9. Data Provenance

Reuses committed futures spot fixtures (PROVENANCE_FUTURES_REAL.json). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED
