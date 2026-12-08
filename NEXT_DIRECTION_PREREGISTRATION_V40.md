# Next Research Direction v40 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Reports:** `V39` (fx_real + dual_momentum, NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_NEXT.md`

---

## 0. Why this direction is genuinely distinct

V40 differs from all 39 prior directions:

- **Universe:** real index ETF spot (6 committed ETFs: SPY, QQQ, IWM, EFA, EEM, VNQ — PROVENANCE_INDEX_ETF_REAL.json; common panel 2015-01-01..2025-12-31). index_etf_real appeared in V21 (cross_sectional_momentum), V22 (time_series_momentum), V12 (cross_sectional_low_volatility), V28 (cross_sectional_mean_reversion).
- **Hypothesis class:** dual_momentum (per-asset trailing lookback return vs risk-free rate gates eligibility; among eligible assets the top quantile by relative momentum is selected; equal notional per selected asset; long-only, flat when nothing qualifies; monthly rebalance). **dual_momentum has never been evaluated on index_etf_real.** The only prior dual_momentum on an index-like universe is sector_etf dual_momentum (V33), a different universe.
- Does not re-test any closed V1–V39 universe/class pair. index_etf_real + dual_momentum is open.

---

## 1. Chosen Direction

Real index ETF spot testing a dual_momentum hypothesis class under a fresh pre-registration.

- Universe: 6 index ETFs from committed fixtures (SPY, QQQ, IWM, EFA, EEM, VNQ) — PROVENANCE_INDEX_ETF_REAL.json, 2015-01-01..2025-12-31.
- Hypothesis class: dual_momentum — per-asset trailing lookback return vs risk-free rate gates eligibility; top `top_quantile` by relative momentum selected; equal notional per selected asset; long-only/flat; monthly rebalance via walk-forward step.
- Benchmark: equal-weight buy-and-hold of all 6 index ETFs (same benchmark convention as V12/V21/V28 on index_etf_real).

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
- Costs: 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional — matches the V24–V39 cadence (V39 fx_real dual_momentum).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Walk-forward: Protocol C 24/12/12.
- Held-out: 2024-01-01 to 2025-12-31 (excluded per PROVENANCE_INDEX_ETF_REAL.json).

---

## 3. Held-Out Period

2024-01-01 to 2025-12-31. Excluded from all walk-forward windows. Enforced in code (`_build_panel` filters the common index to `< HELD_OUT_START`).

---

## 4. Universe Specification

Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/`. No new fetch. Universe is all 6 committed fixtures (PROVENANCE_INDEX_ETF_REAL.json).

---

## 5. Hypothesis & Falsification

- Hypothesis: dual momentum (absolute + relative) on real index ETF spot produces positive risk-adjusted OOS returns net of costs vs equal-weight benchmark.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- `validate_pit=True`, `apply_deflation=True`, `panel_pricing="book"`, `panel_warmup=False`.
- Held-out exclusion enforced in code (verified by `*_held_out_excluded` test against raw fixtures).
- Grid locked in Section 8 before execution; no parameter tuning after seeing results.
- `_EXPECTED` pinned from first locked-grid run; regression guard asserts verdict stays NOT SUPPORTED.

---

## 7. Implementation Notes

- Builder: `dual_momentum` registered in `STRATEGY_REGISTRY`; verify before execution. Strategy params: `lookback`, `top_quantile`, `risk_free_rate`.
- Test file: `test_walk_forward_dual_momentum_benchmark_aware_index_etf_real.py` (existing draft scaffold, `_EXPECTED` empty — awaiting first locked-grid run).
- `_EXPECTED` pinned from first locked-grid run (relative tolerance only, never exact equality).

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| lookback | 63, 126, 252 (trading days; trailing return per asset) |
| top_quantile | 0.2 (fixed) |
| risk_free_rate | 0.0 (fixed) |
| Rebalance | monthly (handled by the walk-forward step; does not multiply the trial count) |

3 × 1 × 1 = 3 parameter configurations. Costs and held-out fixed per Sections 2–3. 3 configs × 6 OOS periods = 18 DSR trials.

---

## 9. Data Provenance

Reuses committed index ETF spot fixtures (PROVENANCE_INDEX_ETF_REAL.json). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-08
**Status:** PRE-REGISTERED
