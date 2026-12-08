# Next Research Direction v39 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Reports:** `V38` (futures_real + multi_pair_zscore_mean_reversion, NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_NEXT.md`

---

## 0. Why this direction is genuinely distinct

V39 differs from all 38 prior directions on the hypothesis-class axis:

- **Universe:** real FX spot (all 10 committed pairs: AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY) — continuous 2015-01-01..2025-12-31 (PROVENANCE_FX_REAL.json; sha256 pins per fixture). fx_real appeared in V24 (cross_sectional_momentum), V19 (time_series_momentum), V7 (carry+mean_reversion), V26 (cross_sectional_mean_reversion), V34 (low_volatility).
- **Hypothesis class:** dual_momentum (absolute + relative momentum: per pair, trailing lookback return vs risk-free rate determines eligibility; among eligible pairs the top quantile by relative momentum is selected; equal notional per selected pair; long-only, flat when nothing qualifies; monthly rebalance). **dual_momentum has never been evaluated on fx_real.** Closed fx_real pairs: cross_sectional_momentum (V24), time_series_momentum (V19), carry+mean_reversion (V7), cross_sectional_mean_reversion (V26), low_volatility (V34). fx_real + dual_momentum is open.

Does not re-test any closed V1–V38 universe/class pair.

---

## 1. Chosen Direction

Real FX spot testing a dual_momentum hypothesis class under a fresh pre-registration.

- Universe: 10 FX spot pairs from the committed fixtures (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY) — full 10-pair universe (PROVENANCE_FX_REAL.json; 2015-01-01..2025-12-31).
- Hypothesis class: dual_momentum — per pair trailing lookback return vs risk-free rate gates eligibility; top `top_quantile` by relative momentum selected; equal notional per selected pair; long-only/flat; monthly rebalance via walk-forward step.
- Benchmark: equal-weight buy-and-hold of all 10 FX pairs (same benchmark convention as V19/V24 on fx_real).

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
- Costs: 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional — matches the established real-FX convention (V7, V19).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Walk-forward: Protocol C 24/12/12.
- Held-out: 2024-01-01 to 2025-12-31 (excluded per PROVENANCE_FX_REAL.json).

---

## 3. Held-Out Period

2024-01-01 to 2025-12-31. Excluded from all walk-forward windows. Enforced in code (`_build_panel` filters the common index to `< HELD_OUT_START`).

---

## 4. Universe Specification

Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/`. No new fetch. Universe is all 10 committed fixtures with continuous listings over 2015-2025 (PROVENANCE_FX_REAL.json; sha256 pins per fixture). Selected: AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY (majors and crosses; emerging-market pairs excluded to keep a common 2015-2025 panel with no partial-history survivorship artifacts).

---

## 5. Hypothesis & Falsification

- Hypothesis: dual momentum (absolute + relative) on real FX spot produces positive risk-adjusted OOS returns net of costs.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- `validate_pit=True`, `apply_deflation=True`, `panel_pricing="book"`, `panel_warmup=False`.
- Held-out exclusion enforced in code.
- Grid locked in Section 8 before execution; no parameter tuning after seeing results.

---

## 7. Implementation Notes

- Builder: `dual_momentum` registered in `STRATEGY_REGISTRY`; verify before execution. Strategy params: `lookback`, `top_quantile`, `risk_free_rate`.
- Test file: `test_walk_forward_dual_momentum_benchmark_aware_fx_real.py`.
- `_EXPECTED` pinned from first locked-grid run.

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| lookback | 63, 126, 252 (trading days; trailing return per pair) |
| top_quantile | 0.2 (fixed) |
| risk_free_rate | 0.0 (fixed) |
| Rebalance | monthly (handled by the walk-forward step; does not multiply the trial count) |

3 × 1 × 1 = 3 parameter configurations. Costs and held-out fixed per Sections 2–3. 3 configs × 6 OOS periods = 18 DSR trials.

---

## 9. Data Provenance

Reuses committed FX spot fixtures (PROVENANCE_FX_REAL.json). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-08
**Status:** PRE-REGISTERED
