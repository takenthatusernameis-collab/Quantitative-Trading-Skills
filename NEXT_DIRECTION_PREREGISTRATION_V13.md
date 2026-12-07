# Next Research Direction v13 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V12_COMPLETION_RECORD.md`

---

## 0. Why this direction is genuinely distinct

V12 falsified cross-sectional low-volatility on real US index ETFs (NOT SUPPORTED, 4/4 criteria failed). The falsification chain stands at 12 universes, 48 evaluations, 12/12 NOT SUPPORTED.

This V13 differs from all 12 prior directions on the **universe** axis:

- **New universe:** a cross-section of **real US large-cap single-name equities** (10 liquid names, distinct from the single-name tests in the root synthetic equity fixtures and from the index-ETF V12 universe). It is not sector ETFs, not index ETFs, not futures/FX/crypto/commodity.
- **Class:** cross-sectional low-volatility (defensive), reusing the V12 class but on a genuinely new universe, so it differs on the universe axis from V12.

It does not re-test momentum or mean reversion on any universe, and does not reuse synthetic root fixtures or any prior real universe.

---

## 1. Chosen Direction

Real US large-cap single-name equity cross-section testing cross-sectional low-volatility (defensive) under a fresh pre-registration.

- Universe: 10 real US large-cap equities (Section 4).
- Hypothesis class: cross-sectional low-volatility — long bottom-volatility-quantile / short top-volatility-quantile, monthly rebalance, equal notional within each book.
- Benchmark: equal-weight buy-and-hold of the 10 names.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for SUPPORTED. Any failure → NOT SUPPORTED.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

Constraints: panel_warmup=False, honest NOT SUPPORTED, 3 bps round-trip, panel_pricing="book", apply_deflation=True, validate_pit=True, Protocol C 24/12/12, minimum 12 months OOS.

---

## 3. Exact Excluded / Held-Out Data Period

Held-out (excluded from all training and walk-forward test windows): 2024-01-01 to 2025-12-31. Walk-forward training windows: 2015-01 → 2023-12. Enforced in code via _build_panel truncation; dedicated *_held_out_excluded test.

---

## 4. Universe Specification (GATED)

Source: Yahoo Finance daily OHLCV. Target: `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/` (new directory; do not overwrite synthetic root).

Symbols (10): AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD.

Gating: all 10 CSVs committed with canonical schema; PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json with sha256 pins; common index verified; held-out verified; no fabrication on fetch failure.

---

## 5. Hypothesis Class (pre-registered, 1 class)

Cross-Sectional Low-Volatility (Defensive) on single-name equities. Distinct from V12 on universe (single-name equities ≠ index ETFs). Reuses V12 builder `cross_sectional_low_volatility` (registered); no new builder needed; focused unit test on new universe required before evaluation.

---

## 6. Testing Protocol

1. Fetch + commit 10 CSVs + provenance (GATED).
2. Verify common index + held-out.
3. Pre-registration complete (this file).
4. Grid locked (Section 8).
5. Walk-forward benchmark-aware suite at 3 bps, book pricing, panel_warmup=False, Protocol C 24/12/12.
6. Consolidated verdict table.
7. Held-out only if SUPPORTED.
8. Regression guards pass before evaluation.

---

## 7. Constraints & Guardrails

Real data only; no reuse of prior universes; held-out excluded & clean; panel_warmup=False; honest NOT SUPPORTED; regression guards pass; no evaluation before pre-registration + fixtures; 3 bps costs.

---

## 8. Parameter Grid (LOCKED)

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "long_quantile": [0.2],
    "short_quantile": [0.35],
    "rebalance_freq": ["M"],
}
```

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

STATUS: PENDING FETCH. To be filled after fixtures committed.

---

## 10. Next Steps (for implementation)

1. Fetch 10 real large-cap CSVs via data_loader.fetch_ohlcv_yahoo into largecap_single_name_real/.
2. Commit PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json with sha256 pins.
3. Verify common index identical; fill Section 9.
4. Confirm builder cross_sectional_low_volatility runs on new universe + focused unit test.
5. Lock grid (done).
6. Implement benchmark-aware walk-forward runner on new panel (held-out excluded in code).
7. Execute walk-forward with locked grid.
8. Produce consolidated verdict table.
9. If SUPPORTED, run held-out evaluation.
10. Confirm regression guards pass before evaluation.

---

## Sign-Off

Pre-registration complete when all sections filled and fixtures committed. No evaluation before Section 4 gate and regression guards.

**Prepared by:** Automated session executing the handoff in HANDOFF_SESSION_CURRENT.md.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES PENDING FETCH (GATED), HELD-OUT DEFINED, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, READY FOR FETCH + IMPLEMENTATION.
