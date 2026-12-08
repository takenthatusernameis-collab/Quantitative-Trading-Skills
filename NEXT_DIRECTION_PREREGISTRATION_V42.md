# Next Research Direction v42 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Reports:** `V40` (index_etf_real + dual_momentum, NOT SUPPORTED), `V41` (index_etf_real + carry, NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`

---

## 0. Why this direction is genuinely distinct

V42 differs from all prior V1–V41 directions:

- **Universe:** real index ETF spot (6 committed ETFs: SPY, QQQ, IWM, EFA, EEM, VNQ — PROVENANCE_INDEX_ETF_REAL.json; common panel 2015-01-01..2025-12-31). index_etf_real appeared in V12 (cross_sectional_low_volatility), V21 (cross_sectional_momentum), V22 (time_series_momentum), V28 (cross_sectional_mean_reversion), V40 (dual_momentum), V41 (carry).
- **Hypothesis class:** sma_crossover (per-asset fast/slow simple moving average crossover; long when fast SMA > slow SMA, flat otherwise; each asset traded independently; per-asset target book priced with `panel_pricing="book"`; equal-weight mean of per-asset positions; monthly rebalance via walk-forward step). **sma_crossover has never been evaluated on index_etf_real.** Prior sma_crossover evaluation is on the real AAPL/MSFT/GOOGL triple and AAPL/GOOGL pair only — a different universe.
- Does not re-test any closed V1–V41 universe/class pair. index_etf_real + sma_crossover is open.

---

## 1. Chosen Direction

Real index ETF spot testing an sma_crossover hypothesis class under a fresh pre-registration.

- Universe: 6 index ETFs from committed fixtures (SPY, QQQ, IWM, EFA, EEM, VNQ) — PROVENANCE_INDEX_ETF_REAL.json, 2015-01-01..2025-12-31.
- Hypothesis class: sma_crossover — per-asset trailing fast/slow SMA crossover; long when fast > slow, flat otherwise; equal-weight mean of per-asset target positions; monthly rebalance via walk-forward step.
- Benchmark: equal-weight buy-and-hold of all 6 index ETFs (same benchmark convention as V12/V21/V28/V40/V41 on index_etf_real).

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
- Costs: 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional — matches the V40 index_etf_real convention.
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

- Hypothesis: a simple fast/slow SMA crossover on real index ETF spot produces positive risk-adjusted OOS returns net of costs vs the equal-weight benchmark.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- `validate_pit=True`, `apply_deflation=True`, `panel_pricing="book"`, `panel_warmup=False`.
- Held-out exclusion enforced in code (verified by `*_held_out_excluded` test against raw fixtures).
- Grid locked in Section 8 before execution; no parameter tuning after seeing results.
- `_EXPECTED` pinned from first locked-grid run; regression guard asserts verdict stays NOT SUPPORTED.

---

## 7. Implementation Notes

- Builder: `sma_crossover` registered in `STRATEGY_REGISTRY` (`strategy_builder.py:2984`); verify before execution. Strategy params: `fast_period`, `slow_period`.
- Test file: `test_walk_forward_sma_crossover_benchmark_aware_index_etf_real.py`.
- `_EXPECTED` pinned from first locked-grid run (relative tolerance only, never exact equality).

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| fast_period | 20 (trading days; fixed) |
| slow_period | 50 (trading days; fixed) |
| Rebalance | monthly (handled by the walk-forward step; does not multiply the trial count) |

1 parameter configuration. Costs and held-out fixed per Sections 2–3. 1 config × 6 OOS periods = up to 6 DSR trials.

---

## 9. Data Provenance

Reuses committed index ETF spot fixtures (PROVENANCE_INDEX_ETF_REAL.json). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-08
**Status:** PRE-REGISTERED
