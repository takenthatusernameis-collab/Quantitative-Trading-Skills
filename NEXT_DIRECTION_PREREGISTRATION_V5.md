# Next Research Direction v5 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `FALSIFICATION_CHAIN_COMPLETE_V2.md`, `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_NEXT.md`

---

## 1. Chosen Direction

**Option: Foreign Exchange (FX) Universe with Fresh Pre-Registration and Committed Fixtures**

### Rationale

All four prior universes (equities AAPL/MSFT/GOOGL; ETFs SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC; futures ES/NQ/.../6B; crypto BTC/ETH/.../MATIC) returned NOT SUPPORTED across 30 hypothesis-class evaluations. A foreign-exchange universe is a genuinely distinct asset class from all four:

- Different risk/return drivers (interest-rate differentials, carry trade, monetary policy, capital flows)
- Distinct microstructure (spot FX, forward points, no centralized exchange, 24/5 trading)
- No overlap with equity/ETF/futures/crypto data used so far — zero data reuse
- Natural habitat for carry (interest-rate differential), trend (time-series momentum), and mean-reversion strategies

This direction constitutes a fresh start with new economic drivers, avoiding any reuse of the falsified universes' data or insights. It is the fifth distinct asset class evaluated under this research program.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. buy-and-hold benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (opt-in only; no blanket flip)
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection
- Costs: 2 bps round-trip (1 bps commission + 1 bps slippage) — applied per notional (FX is lower-cost than equities/crypto)
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`
- Benchmark: Equal-weight buy-and-hold of the FX universe constituents (daily rebalanced, equal notional)
- Minimum OOS periods: ≥ 12 months (≈ 365 trading days)
- Walk-forward window: train 24 months / test 12 months / step 12 months (Protocol C: 24/12/12)

---

## 3. Exact Excluded / Held-Out Data Period

**No data from any previously tested universe may be used in any form.** This explicitly excludes:
- Equities AAPL/MSFT/GOOGL (Jan 2020 – Dec 2025; held-out 2025 contaminated)
- ETFs SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC (Jan 2015 – Dec 2024; held-out 2024 preserved)
- Futures ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B (Jan 2015 – Dec 2024; held-out 2024 preserved)
- Crypto BTC/ETH/SOL/BNB/XRP/ADA/AVAX/DOGE/LINK/MATIC (Jan 2020 – Dec 2024; held-out 2024 preserved)

The new FX universe must have its own **committed fixture files** (CSV per symbol) with documented provenance (source, date range, adjustments, survivorship handling, spot vs forward convention).

**Pre-registered held-out period for the new universe:** The final 12 months of available data in the committed fixtures, **excluded from all walk-forward training windows**, documented in `PROVENANCE_FX.json` before any evaluation runs.

*Example (to be replaced with actual dates once fixtures are committed):*
- Fixture date range: 2015-01-02 to 2024-12-31 (10 years)
- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12)
- **Held-out (excluded): 2024-01-01 to 2024-12-31** — must not be inspected, tuned on, or used in any walk-forward test window.

---

## 4. Universe Specification (to be finalized when fixtures are committed)

| Symbol | Name | Category |
|--------|------|----------|
| EURUSD | Euro / US Dollar | Major |
| USDJPY | US Dollar / Japanese Yen | Major |
| GBPUSD | British Pound / US Dollar | Major |
| USDCHF | US Dollar / Swiss Franc | Major |
| AUDUSD | Australian Dollar / US Dollar | Major |
| USDCAD | US Dollar / Canadian Dollar | Major |
| USDCNY | US Dollar / Chinese Yuan | Emerging |
| EURGBP | Euro / British Pound | Cross |
| EURJPY | Euro / Japanese Yen | Cross |
| AUDJPY | Australian Dollar / Japanese Yen | Cross |

**Total: 10 FX pairs across majors, crosses, and one emerging-market pair.**

*Final list, date ranges, quote convention, and benchmark construction to be locked in `PROVENANCE_FX.json` before any evaluation.*

---

## 5. Hypothesis Classes (pre-registered, 5 classes)

1. **Time-Series Momentum (trend-following per pair)** — absolute momentum per FX pair, volatility-targeted position sizing.
2. **Cross-Sectional Momentum (FX rotation)** — relative strength across the FX universe, top-N momentum, monthly rebalance.
3. **Carry (interest-rate differential)** — long high-yield / short low-yield currencies sorted by forward-implied yield differential.
4. **Volatility Risk Premium** — systematic short volatility via volatility-targeted trend or carry overlay using realized vs implied vol proxy.
5. **Macro Regime Allocation** — growth/inflation/monetary-policy regime detection tilting currency weights (carry vs defensive).

*Each class will have its own pre-registered parameter grid (documented in appendices before testing).*

---

## 6. Testing Protocol

1. **Fixtures committed**: All FX CSV files + `PROVENANCE_FX.json` added to `skills/quantitative-backtesting/assets/example_data/real_market_data/fx/` (new subdirectory).
2. **Pre-registration complete**: This file exists with locked criteria, excluded period, universe, and hypothesis classes.
3. **Walk-forward benchmark-aware suite executed**: Runner analogous to `run_benchmark_aware_crypto_suite.py` but for the FX universe and the 5 hypothesis classes above, at 2 bps costs.
4. **Consolidated verdict table produced**: One row per hypothesis class, all criteria evaluated.
5. **Held-out evaluation for top families**: If any family achieves SUPPORTED in walk-forward, a genuinely held-out evaluation on the pre-registered excluded period (Section 3) is run with the same criteria.
6. **Regression guards**: All existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass on the existing fixtures.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| No reuse of any previously tested universe data | Fixtures for FX universe only; old data not imported in new tests |
| No reuse of held-out periods (2024 ETFs/futures/crypto, 2025 equities) | Explicitly excluded; new held-out period from FX fixtures only |
| `panel_warmup=False` default | Test configurations must not override unless per-family justified and documented |
| Honest NOT SUPPORTED | No parameter tuning after seeing results; grids fixed in pre-registration appendix |
| All regression guards pass | CI/runner must execute full regression suite before new evaluation |
| No evaluation before pre-registration | This file must exist and be complete before any test runs |
| Costs: 2 bps per notional | Explicitly implemented in FX test configurations |

---

## 8. Success Criteria for This Pre-Registration

- [ ] `NEXT_DIRECTION_PREREGISTRATION_V5.md` exists with this content (one chosen direction, exact criteria, exact excluded data, costs/pricing/benchmark stated).
- [ ] FX universe fixtures committed with `PROVENANCE_FX.json` documenting source, date range, adjustments, survivorship handling, and held-out period.
- [ ] Per-class parameter grids appended as appendices to this file (or linked files) before any evaluation.
- [ ] All existing regression guards still pass (verified by running the regression test suite).
- [ ] No evaluation code executed for the FX universe before all above are complete.

---

## 9. Appendices (To Be Completed Before Evaluation)

### Appendix A: Time-Series Momentum Parameter Grid
```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "allow_short": [True, False],
    "vol_target": [0.10, 0.15, 0.20],
    "rebalance_freq": ["M"],
}
```
*Notes: 3 lookbacks × 2 shorting modes × 3 vol targets × 1 rebalance = 18 trials per walk-forward period.*

### Appendix B: Cross-Sectional Momentum (FX Rotation) Parameter Grid
```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_n": [3, 5],
    "bottom_n": [3, 5],
    "vol_target": [0.15],
    "rebalance_freq": ["M"],
}
```
*Notes: 3 lookbacks × 2 top_n × 2 bottom_n × 1 vol_target = 12 trials per period.*

### Appendix C: Carry (Interest-Rate Differential) Parameter Grid
```python
PARAM_GRID = {
    "yield_lookback": [21, 63, 126],
    "carry_threshold": [0.0, 0.005, 0.01],
    "position_sizing": ["carry_weighted", "equal_weight", "vol_targeted"],
    "rebalance_freq": ["M"],
}
```
*Notes: Carry signal from forward-implied yield differential. 3 × 3 × 3 × 1 = 27 trials per period.*

### Appendix D: Volatility Risk Premium Parameter Grid
```python
PARAM_GRID = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "carry", "combined"],
    "vol_overlay": ["realized_vol", "ewma_vol"],
}
```
*Notes: 3 × 2 × 3 × 2 = 36 trials per period.*

### Appendix E: Macro Regime Allocation Parameter Grid
```python
PARAM_GRID = {
    "fast_period": [20, 50],
    "slow_period": [50, 100, 200],
    "regime_lookback": [63, 126],
    "regime_method": ["hmm", "trend_vol"],
    "currency_tilts": ["carry_defensive", "growth_inflation_quadrant"],
}
```
*Notes: 2 × 3 × 2 × 2 × 2 = 48 trials per period.*

---

## 10. Sign-Off

This pre-registration is complete when all sections above are filled, fixtures are committed, and appendices are locked. No evaluation may proceed until then.

**Prepared by:** Automated session following `FALSIFICATION_CHAIN_COMPLETE_V2.md` and `HANDOFF_SESSION_NEXT.md`
**Status:** PRE-REGISTRATION COMPLETE — FIXTURES PENDING COMMIT, APPENDICES LOCKED, NO EVALUATION RUN
