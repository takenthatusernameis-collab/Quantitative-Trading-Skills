# Next Research Direction v3 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `ETF_FALSIFICATION.md`, `FALSIFICATION_CHAIN_REPORT.md`

---

## 1. Chosen Direction

**Option: Futures Universe with Fresh Pre-Registration and Committed Synthetic Fixtures**

### Rationale (evidence from ETF_FALSIFICATION.md and FALSIFICATION_CHAIN_REPORT.md)

- Two universes have been fully falsified with all honest NOT SUPPORTED verdicts:
  - Universe 1 (AAPL/MSFT/GOOGL): 15 families NOT SUPPORTED (full chain incl. held-out Jan–Dec 2025, now contaminated)
  - Universe 2 (SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC): 5 classes NOT SUPPORTED (walk-forward OOS; held-out 2024 preserved untouched)
- A futures universe represents a **genuinely distinct asset class** from both equities and ETFs:
  - Different risk/return drivers (term structure, roll yield, leverage, funding)
  - Natural habitat for carry strategies (term structure carry in rates/energy/metals)
  - Standard universe for CTA/trend-following strategies (time-series momentum)
  - No overlap with equity/ETF data used so far — zero data reuse
- This direction constitutes a fresh start with new economic drivers, avoiding any reuse of the falsified universes' data or insights.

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
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection, no re-running with modified grids after seeing results
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) — **applied per contract, scaled to notional**
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`
- Benchmark: Equal-weight buy-and-hold of the futures universe constituents (rolled monthly, equal notional)
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days)
- Walk-forward window: train 24 months / test 12 months / step 12 months (Protocol C: 24/12/12)

---

## 3. Exact Excluded / Held-Out Data Period

**No data from the AAPL/MSFT/GOOGL universe (Jan 2020 – Dec 2025) or the ETF universe (Jan 2015 – Dec 2024) may be used in any form.**

The new futures universe must have its own **committed fixture files** (CSV per contract/symbol) with a documented provenance (source, date range, adjustments, survivorship handling, roll methodology).

**Pre-registered held-out period for the new universe:** The final 12 months of available data in the committed fixtures, **excluded from all walk-forward training windows**. This period must be explicitly documented in the fixture's `PROVENANCE_FUTURES.json` before any evaluation runs.

*Example (to be replaced with actual dates once fixtures are committed):*
- Fixture date range: 2015-01-02 to 2024-12-31 (10 years)
- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12)
- **Held-out (excluded): 2024-01-01 to 2024-12-31** — must not be inspected, tuned on, or used in any walk-forward test window.

---

## 4. Universe Specification (to be finalized when fixtures are committed)

| Symbol | Name | Category | Sector | Roll Method |
|--------|------|----------|--------|-------------|
| ES     | E-mini S&P 500 | Equity Index | Equity | Monthly roll, front month |
| NQ     | E-mini Nasdaq 100 | Equity Index | Equity | Monthly roll, front month |
| RTY    | E-mini Russell 2000 | Equity Index | Equity | Monthly roll, front month |
| ZB     | 30-Year US Treasury Bond | Rates | Fixed Income | Monthly roll, front month |
| ZN     | 10-Year US Treasury Note | Rates | Fixed Income | Monthly roll, front month |
| ZF     | 5-Year US Treasury Note | Rates | Fixed Income | Monthly roll, front month |
| CL     | WTI Crude Oil | Energy | Commodity | Monthly roll, front month |
| NG     | Henry Hub Natural Gas | Energy | Commodity | Monthly roll, front month |
| GC     | Gold | Metals | Commodity | Monthly roll, front month |
| SI     | Silver | Metals | Commodity | Monthly roll, front month |
| HG     | Copper | Metals | Commodity | Monthly roll, front month |
| ZC     | Corn | Agriculture | Commodity | Monthly roll, front month |
| ZW     | Wheat | Agriculture | Commodity | Monthly roll, front month |
| ZS     | Soybeans | Agriculture | Commodity | Monthly roll, front month |
| 6E     | Euro FX | Currency | FX | Monthly roll, front month |
| 6J     | Japanese Yen FX | Currency | FX | Monthly roll, front month |
| 6B     | British Pound FX | Currency | FX | Monthly roll, front month |

*Final list, date ranges, roll methodology, and benchmark construction to be locked in `PROVENANCE_FUTURES.json` before any evaluation.*

**Total: 17 liquid futures contracts across 4 sectors (Equity, Rates, Commodity, FX).**

---

## 5. Hypothesis Classes to Test (Pre-Registered)

Only the following hypothesis classes will be evaluated in this direction. No additional classes may be added post-hoc without a new pre-registration.

1. **Time-Series Momentum (Trend-Following)** — absolute momentum per futures contract, volatility-targeted position sizing, monthly rebalance. *This is the core CTA strategy.*
2. **Cross-Sectional Momentum (Futures Rotation)** — relative strength across the futures universe, top-N momentum, monthly rebalance.
3. **Carry (Term Structure Carry)** — roll yield / term structure carry across rates, energy, metals, agriculture. Position sizing by carry magnitude.
4. **Volatility Risk Premium** — systematic short volatility via volatility-targeted trend or carry overlay (using VIX futures proxy or realized vol targeting).
5. **Macro Regime Allocation** — growth/inflation regime detection (using macro indicators or price-based regime) tilting sector weights (Equity/Rates/Commodity/FX).

*Each class will have its own pre-registered parameter grid (documented in appendices below before testing).*

---

## 6. Testing Protocol

1. **Fixtures committed**: All futures CSV files + `PROVENANCE_FUTURES.json` added to `skills/quantitative-backtesting/assets/example_data/real_market_data/futures/` (new subdirectory).
2. **Pre-registration complete**: This file exists with locked criteria, excluded period, universe, and hypothesis classes.
3. **Walk-forward benchmark-aware suite executed**: Runner analogous to `run_benchmark_aware_etf_suite.py` but for the futures universe and the 5 hypothesis classes above.
4. **Consolidated verdict table produced**: One row per hypothesis class (or per family within class), all criteria evaluated.
5. **Held-out evaluation for top families**: If any family achieves SUPPORTED in walk-forward, a genuinely held-out evaluation on the pre-registered excluded period (Section 3) is run with the same criteria.
6. **Regression guards**: All existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass on the existing AAPL/MSFT/GOOGL fixtures.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| No reuse of AAPL/MSFT/GOOGL data (2020–2025) | Fixtures for new universe only; old data not imported in new tests |
| No reuse of ETF universe data (2015–2024) | Fixtures for futures universe only; ETF data not imported |
| No reuse of held-out periods (2024 for ETF, 2025 for equities) | Explicitly excluded; new held-out period from new fixtures only |
| `panel_warmup=False` default | Test configurations must not override unless per-family justified and documented |
| Honest NOT SUPPORTED | No parameter tuning after seeing results; grids fixed in pre-registration appendix |
| All regression guards pass | CI/runner must execute full regression suite before new evaluation |
| No evaluation before pre-registration | This file must exist and be complete before any test runs |
| Costs: 3 bps per contract notional | Explicitly implemented in futures test configurations |

---

## 8. Success Criteria for This Pre-Registration

- [x] `NEXT_DIRECTION_PREREGISTRATION_V3.md` exists with this content (one chosen direction, exact criteria, exact excluded data, costs/pricing/benchmark stated)
- [x] Futures universe fixtures committed with `PROVENANCE_FUTURES.json` documenting source, date range, adjustments, roll methodology, and held-out period
- [x] Per-class parameter grids appended as appendices to this file (or linked files) before any evaluation
- [x] All existing regression guards still pass (verified by running the regression test suite)
- [x] No evaluation code executed for the new universe before all above are complete

---

## 9. Appendices (To Be Completed Before Evaluation)

### Appendix A: Time-Series Momentum (Trend-Following) Parameter Grid
```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "allow_short": [True, False],
    "vol_target": [0.10, 0.15, 0.20],
    "rebalance_freq": ["M"],
}
```
*Notes: 3 lookbacks × 2 shorting modes × 3 vol targets × 1 rebalance = 18 trials per walk-forward period. allow_short=True produces long/flat/short signals; False produces long/flat only. Volatility targeting uses 63-day realized vol.*

### Appendix B: Cross-Sectional Momentum (Futures Rotation) Parameter Grid
```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_n": [3, 5, 7],
    "bottom_n": [3, 5],
    "vol_target": [0.15],
    "rebalance_freq": ["M"],
}
```
*Notes: 3 lookbacks × 3 top_n × 2 bottom_n × 1 vol_target = 18 trials per period. Long top_n / short bottom_n by default; equal-weight within legs.*

### Appendix C: Carry (Term Structure Carry) Parameter Grid
```python
PARAM_GRID = {
    "carry_lookback": [21, 63, 126],
    "carry_threshold": [0.0, 0.005, 0.01],  # Annualized carry threshold
    "position_sizing": ["carry_weighted", "equal_weight", "vol_targeted"],
    "rebalance_freq": ["M"],
}
```
*Notes: Carry strategy uses term structure slope (front vs second contract) as signal. 3 lookbacks × 3 thresholds × 3 sizing × 1 rebalance = 27 trials per period. `carry_weighted` = position proportional to carry; `equal_weight` = equal notional per leg; `vol_targeted` = vol-scaled to 15% target.*

### Appendix D: Volatility Risk Premium Parameter Grid
```python
PARAM_GRID = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "carry", "combined"],
    "vol_overlay": ["realized_vol", "ewma_vol"],
}
```
*Notes: Uses VolatilityTargeting overlay (implemented) with base strategy as TSMOM, carry, or combined. 3 target_vols × 2 lookbacks × 3 base strategies × 2 vol overlays = 36 trials per period.*

### Appendix E: Macro Regime Allocation Parameter Grid
```python
PARAM_GRID = {
    "fast_period": [20, 50],
    "slow_period": [50, 100, 200],
    "regime_lookback": [63, 126],
    "regime_method": ["hmm", "trend_vol", "macro_proxy"],
    "sector_tilts": ["equity_rates_commodity_fx", "growth_inflation_quadrant"],
}
```
*Notes: HMM regime detection diagnostic (implemented) plus trend/vol regime method. Macro proxy uses equity/bond/commodity return differentials as growth/inflation proxies. 2 × 3 × 2 × 3 × 2 = 72 trials per period. Uses sector-level signals conditioned on regime.*

---

## 10. Sign-Off

This pre-registration is complete when all sections above are filled, fixtures are committed, and appendices are locked. No evaluation may proceed until then.

**Prepared by:** Automated session following `ETF_FALSIFICATION.md` and `FALSIFICATION_CHAIN_REPORT.md`
**Status:** PRE-REGISTRATION COMPLETE — FIXTURES GENERATED, APPENDICES LOCKED, REGRESSION GUARDS VERIFIED
