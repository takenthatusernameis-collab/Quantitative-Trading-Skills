# Next Research Direction v13 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V12_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twelve universes, 48 evaluations, 48 NOT SUPPORTED** (V1–V12). Per the decision rule, continuation requires a fresh pre-registration for a genuinely distinct direction differing on at least one axis (universe or hypothesis class) from all 12 prior directions, with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V13 differs from all 12 prior directions on **both** axes:

- **New universe:** a cross-section of **8 real US large-cap single-name equities** (AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA, BRK-B) fetched fresh from Yahoo Finance into a new committed fixture directory `largecap_single_name_real/`. Distinct from prior single-name tests (AAPL/MSFT/GOOGL only, V1) and from all index/sector/futures/FX/crypto/commodity universes.
- **New hypothesis class (never tested anywhere in the chain): Cross-Sectional MAX (lottery) effect.** Each month, rank stocks by the maximum daily return over the trailing N days; go **short the top-quantile (high-MAX, lottery-like)** and **long the bottom-quantile (low-MAX)** with equal notional within each book; monthly rebalance. Tests whether the documented lottery/MAX anomaly (high-MAX underperformance) survives costs and benchmark-alpha correction on a large-cap cross-section.

Differs from all 12 prior directions: different universe (8 large-cap single names) and different class (MAX ranking vs. momentum/mean-reversion/low-volatility/carry/regime allocation).

Does **not** re-test momentum or mean reversion, and does not touch any previously tested universe.

---

## 1. Chosen Direction

**Real-market US large-cap single-name cross-section testing a cross-sectional MAX (lottery) hypothesis class under a fresh pre-registration.**

- Universe: 8 real US large-cap single-name equities (see Section 4).
- Hypothesis class: cross-sectional MAX — short high-MAX (lottery) / long low-MAX, monthly rebalance, equal notional within each book.
- Benchmark: equal-weight buy-and-hold of the 8 equities.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**Additional constraints:** `panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, costs 5 bps round-trip (single-name equity-like), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, minimum OOS ≥ 12 months.

---

## 3. Held-Out Period

**Held-out: 2024-01-01 .. 2025-12-31.** Excluded in code and verified by a dedicated test. Only run if walk-forward achieves SUPPORTED.

---

## 4. Universe & Data

- 8 tickers: AAPL, MSFT, GOOGL, AMZN, META, NVDA, TSLA, BRK-B.
- Fetch window: 2015-01-01 .. 2025-12-31 via Yahoo Finance into `largecap_single_name_real/`.
- `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` with sha256 pins.
- Common index verified identical; held-out rows present but excluded in code.
- If fetch fails after bounded retry, record limitation and stop (no synthetic fallback).

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional MAX (lottery)** — each month compute trailing N-day maximum daily return for each stock; go **short the top-quantile (high-MAX, lottery-like stocks expected to underperform)** and **long the bottom-quantile (low-MAX)** with equal notional within each book; monthly rebalance. Distinct from momentum (ranks by cumulative return), mean reversion (inverse cumulative return), and low-volatility (ranks by realized vol).

Implementation note (gated): implement new builder `cross_sectional_max` in `strategy_builder.py`, register it, add focused unit test before evaluation.

---

## 6. Testing Protocol

1. Fixtures fetched + committed (GATED).
2. Builder implemented + unit-tested (GATED).
3. Pre-registration complete (this file).
4. Grid locked (Section 8).
5. Walk-forward benchmark-aware suite at 5 bps, book pricing, `panel_warmup=False`, Protocol C 24/12/12.
6. Consolidated verdict table.
7. Held-out only if SUPPORTED.
8. Regression guards pass before evaluation.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only | `largecap_single_name_real/` Yahoo-sourced, sha256-pinned |
| No reuse of prior universes | new directory, new class |
| Held-out 2024-2025 excluded & clean | enforced in code + test |
| `panel_warmup=False` default | test configs must not override |
| Honest NOT SUPPORTED | grid fixed; no tuning |
| All regression guards pass | before evaluation |
| No evaluation before pre-reg + fixtures + builder | this file + committed fixtures + registered builder |
| Costs: 5 bps per notional | implemented in test config |
| Not momentum/mean-reversion/low-vol/carry | class is MAX ranking |

---

## 8. Parameter Grid (LOCKED)

```python
PARAM_GRID = {
    "lookback": [21, 63, 126],     # trailing N-day window for max daily return
    "long_quantile": [0.3],        # long book = bottom MAX quantile (low-MAX)
    "short_quantile": [0.3],       # short book = top MAX quantile (high-MAX / lottery)
    "rebalance_freq": ["M"],       # monthly rebalance
}
```

3 lookbacks × 1 × 1 = 3 trials per period for DSR correction.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**PENDING FETCH (GATED).** To be filled from committed fixtures: exact common date range, rows per symbol, sha256 pins, common index verification, held-out verification, survivorship handling, provenance file.

---

## 10. Next Steps (for implementation)

1. Fetch 8 real large-cap single-name CSVs into `largecap_single_name_real/`.
2. Commit `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` with sha256 pins.
3. Verify common index identical; fill Section 9.
4. Implement `cross_sectional_max` builder + unit test; register.
5. Lock grid (Section 8). DONE (this file).
6. Implement benchmark-aware walk-forward runner (held-out excluded in code).
7. Execute walk-forward with locked grid.
8. Produce consolidated verdict table.
9. If SUPPORTED, run held-out evaluation.
10. Confirm all regression guards pass before evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures + builder are committed. No evaluation may proceed until the Section 4 gate, the Section 5 builder gate, the regression guards, and the Section 6 protocol are satisfied.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES PENDING FETCH (GATED), HELD-OUT DEFINED, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, BUILDER SPECIFIED, READY FOR FETCH + IMPLEMENTATION.
