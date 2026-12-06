# Next Research Direction v6 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `FALSIFICATION_CHAIN_COMPLETE_V3.md`, `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_NEXT.md`, `NEXT_DIRECTION_PREREGISTRATION_V5.md`

---

## 0. Why this direction is genuinely distinct (and why the prior five were not enough)

The first five research directions produced **35 evaluations, 35 NOT SUPPORTED verdicts**. That
breadth is real, but a methodological review of the *evidence base* (not the verdicts) surfaces a
limitation the prior handoffs did not foreground:

- **Only one universe used real-market data:** equities AAPL/MSFT/GOOGL (2020-01-02 to 2025-12-30,
  committed real Yahoo Finance fixtures). Its held-out period (2025) is **contaminated** — 2025 was
  inside the walk-forward windows of the 15 equity families.
- **The other four universes are synthetic:** ETFs, futures, crypto, and FX fixtures were generated
  by factor models (`scripts/generate_*_universe.py`, seed=12345) with **positive expected returns
  calibrated to historical characteristics**. The pre-registered benchmark is equal-weight
  buy-and-hold, which **captures exactly that embedded positive drift**. Any active strategy that
  deviates from the factor drift is therefore structurally handicapped, so a NOT SUPPORTED verdict is
  *nearly baked in* rather than a pure test of the hypothesis. This is an external-validity threat:
  the synthetic verdicts falsify "active beats buy-and-hold **on data constructed to reward
  buy-and-hold**", which is weaker than falsifying it on real prices.

**Conclusion:** the highest-value next step is not a sixth synthetic universe (which would repeat the
circularity). It is a **real-market direction with a genuinely clean, never-used held-out period**,
so that a NOT SUPPORTED (or SUPPORTED) verdict is informative about real prices.

This V6 therefore differs from all prior directions on **both** axes the pre-registration rules allow:

1. **New universe (real, not synthetic):** US sector SPDR ETFs, freshly fetched from Yahoo Finance,
   sha256-pinned in `PROVENANCE_SECTOR_ETF.json`.
2. **New, clean held-out period:** 2024-01-01 to 2025-12-31 (24 months) excluded from all training
   windows — never touched in any prior session and not overlapping any prior universe's data.

---

## 1. Chosen Direction

**Real-market US sector SPDR ETF universe with a clean 24-month held-out period, testing
cross-sectional sector rotation and a volatility-managed variant under a fresh pre-registration.**

### Rationale

- **Real prices, not factor-model output** — removes the synthetic-circularity handicap.
- **Survivorship-minimized** — sector SPDRs (not individual stocks) all have continuous listings
  across 2015-2025; XLRE (Dec-2015 inception) and XLC (2018 inception) are excluded to keep a common
  full-history panel with no partial-history artifacts.
- **Genuinely clean held-out** — 2024-2025 has never been used; the verdict will be the first
  real-data, uncontaminated out-of-sample test in this program.
- **Economically distinct margin** — sector rotation (relative strength across economic sectors) and a
  volatility-managed overlay test a different mechanism than single-asset time-series momentum.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (opt-in only; no blanket flip).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grids fixed below.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional — applied per trade,
  matching the committed real-equity convention (equities/ETFs are higher-cost than FX).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 9 sector ETFs** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward window.
- This held-out period is **genuinely clean**: it has never been used in any prior session and does
  not overlap any previously tested universe (its 2024-2025 window is distinct from the *synthetic*
  ETF/futures/crypto/FX 2024 held-outs because those are different, synthetic fixtures).

**No data from any previously tested universe may be used in any form.** This explicitly excludes:
- Equities AAPL/MSFT/GOOGL (2020-2025; held-out 2025 contaminated)
- Synthetic ETFs SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC (2015-2024)
- Synthetic futures (17 contracts, 2015-2024)
- Synthetic crypto (11 symbols, 2020-2024)
- Synthetic FX (10 pairs, 2015-2024)

---

## 4. Universe Specification (committed)

Fixtures committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`
with `PROVENANCE_SECTOR_ETF.json` (real Yahoo Finance source, sha256 pins, held-out documented).

| Symbol | Name | Category |
|--------|------|----------|
| XLK | Technology Select Sector SPDR | US Sector Equity ETF |
| XLF | Financials Select Sector SPDR | US Sector Equity ETF |
| XLE | Energy Select Sector SPDR | US Sector Equity ETF |
| XLV | Health Care Select Sector SPDR | US Sector Equity ETF |
| XLI | Industrials Select Sector SPDR | US Sector Equity ETF |
| XLY | Consumer Discretionary Select Sector SPDR | US Sector Equity ETF |
| XLP | Consumer Staples Select Sector SPDR | US Sector Equity ETF |
| XLU | Utilities Select Sector SPDR | US Sector Equity ETF |
| XLB | Materials Select Sector SPDR | US Sector Equity ETF |

**Total: 9 sector ETFs, 2015-01-02 to 2025-12-30, 2765 rows each, identical date index.**
XLRE and XLC excluded (partial history). Prices are Yahoo close (no dividend adjustment), consistent
with the committed root real-equity fixtures.

---

## 5. Hypothesis Classes (pre-registered, 2 classes)

1. **Cross-Sectional Sector Momentum (rotation)** — long top-quantile / short bottom-quantile sectors
   by trailing return, monthly rebalance, equal notional within each book.
2. **Volatility-Managed Sector Momentum** — the same cross-sectional signal with a realized-volatility
   targeting overlay (scale exposure to a fixed annualized target), testing whether risk management
   improves risk-adjusted OOS performance vs. the equal-weight benchmark.

*Each class has its own fixed parameter grid (Section 9). No parameter tuning after seeing results.*

---

## 6. Testing Protocol

1. **Fixtures committed** (done): 9 real sector-ETF CSVs + `PROVENANCE_SECTOR_ETF.json` in the new
   `sector_etf/` subdirectory. Root real-equity fixtures and synthetic universes untouched.
2. **Pre-registration complete** (this file): locked criteria, excluded period, universe, classes,
   grids.
3. **Walk-forward benchmark-aware suite executed** (NEXT session): a runner analogous to
   `run_benchmark_aware_etf_suite.py` but for the `sector_etf/` universe and the 2 classes above, at
   3 bps costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures
   only.
4. **Consolidated verdict table produced**: one row per hypothesis class, all four criteria.
5. **Held-out evaluation for top families**: only if a class achieves SUPPORTED in walk-forward, run a
   genuinely held-out evaluation on 2024-01-01..2025-12-31 with the same criteria. (Pre-registered:
   do NOT run held-out unless a class is SUPPORTED in walk-forward.)
6. **Regression guards**: all existing regression guards (cold-start dilution, panel_warmup default,
   Protocol C warmup, CPCV cross-family) must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | Fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_SECTOR_ETF.json` |
| No reuse of any previously tested universe data | New `sector_etf/` subdirectory only; old data not imported |
| Held-out 2024-2025 excluded | Explicitly excluded from all training/test windows |
| `panel_warmup=False` default | Test configs must not override unless per-class justified and documented |
| Honest NOT SUPPORTED | No parameter tuning after seeing results; grids fixed in Section 9 |
| All regression guards pass | Runner must execute full regression suite before new evaluation |
| No evaluation before pre-registration | This file + committed fixtures must exist before any test runs |
| Costs: 3 bps per notional | Explicitly implemented in the V6 test configurations |

---

## 8. Success Criteria for This Pre-Registration

- [x] `NEXT_DIRECTION_PREREGISTRATION_V6.md` exists with this content (one chosen direction, exact
      criteria, exact excluded data, costs/pricing/benchmark stated).
- [x] Real sector-ETF fixtures committed with `PROVENANCE_SECTOR_ETF.json` documenting real source,
      date range, sha256 pins, survivorship handling, and the held-out period.
- [x] Per-class parameter grids locked (Section 9) before any evaluation.
- [x] All existing regression guards still pass (20 tests across 4 suites).
- [ ] No evaluation code executed for the sector-ETF universe before the next session (gate honored:
      this session only fetched fixtures and wrote this pre-registration).

---

## 9. Appendices (Locked Before Evaluation)

### Appendix A: Cross-Sectional Sector Momentum Parameter Grid
```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.3, 0.4],
    "bottom_quantile": [0.2],
    "risk_free_rate": [0.0],
}
```
*Notes: 3 lookbacks × 2 top_quantile × 1 bottom_quantile = 6 trials per walk-forward period. Asymmetric
quantiles (top > bottom) keep the long/short books differently sized so the signal is non-zero.*

### Appendix B: Volatility-Managed Sector Momentum Parameter Grid
```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.3, 0.4],
    "bottom_quantile": [0.2],
    "target_vol": [0.10, 0.15],
    "risk_free_rate": [0.0],
}
```
*Notes: 3 × 2 × 1 × 2 = 12 trials per walk-forward period. Realized-volatility targeting overlay scales
net exposure to the annualized target using trailing realized volatility.*

---

## 10. Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No
evaluation may proceed until the next session confirms the regression guards pass and then runs the
Section 6 protocol.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED, APPENDICES LOCKED, NO EVALUATION RUN.