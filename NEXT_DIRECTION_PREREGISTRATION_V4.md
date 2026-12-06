# Next Research Direction v4 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `FALSIFICATION_CHAIN_COMPLETE.md`, `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_NEXT.md`

---

## 1. Chosen Direction

**Option: Cryptocurrency Universe with Real-Market Daily Fixtures and Distinct Hypothesis Classes**

### Rationale

All three prior universes (equities AAPL/MSFT/GOOGL; ETFs SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC; futures ES/NQ/.../6B) returned NOT SUPPORTED across 25 hypothesis-class evaluations. A cryptocurrency universe is a genuinely distinct asset class with:

- Different risk/return drivers (24/7 trading, funding rates, on-chain dynamics, high idiosyncratic volatility)
- Distinct microstructure (perpetual futures, funding/basis, liquidation cascades)
- No overlap with any previously tested universe — zero data reuse
- Natural habitat for trend-following, carry (funding), and volatility strategies

This direction constitutes a fresh start with new economic drivers, avoiding reuse of the falsified universes' data or insights.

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
- Costs: 5 bps round-trip (3 bps commission + 2 bps slippage) — applied per notional
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`
- Benchmark: Equal-weight buy-and-hold of the crypto universe constituents (daily rebalanced, equal notional)
- Minimum OOS periods: ≥ 12 months (≈ 365 trading days)
- Walk-forward window: train 24 months / test 12 months / step 12 months (Protocol C: 24/12/12)

---

## 3. Exact Excluded / Held-Out Data Period

**No data from any previously tested universe may be used in any form.**

The new crypto universe must have its own **committed fixture files** (CSV per symbol) with documented provenance (exchange, date range, adjustments, survivorship handling).

**Pre-registered held-out period for the new universe:** The final 12 months of available data in the committed fixtures, **excluded from all walk-forward training windows**, documented in `PROVENANCE_CRYPTO.json` before any evaluation runs.

---

## 4. Universe Specification (to be finalized when fixtures are committed)

| Symbol | Name | Category |
|--------|------|----------|
| BTC    | Bitcoin | Large-cap |
| ETH    | Ethereum | Large-cap |
| SOL    | Solana | Large-cap |
| BNB    | Binance Coin | Large-cap |
| XRP    | Ripple | Large-cap |
| ADA    | Cardano | Mid-cap |
| AVAX   | Avalanche | Mid-cap |
| DOGE   | Dogecoin | Mid-cap |
| LINK   | Chainlink | Mid-cap |
| MATIC  | Polygon | Mid-cap |

---

## 5. Hypothesis Classes (pre-registered, 5 classes)

1. Time-Series Momentum (trend-following)
2. Cross-Sectional Momentum (relative strength)
3. Carry (funding-rate based)
4. Volatility Risk Premium
5. Macro/Regime Allocation

---

## 6. Constraints for any future session

1. **No evaluation may run until this pre-registration is reviewed and fixtures are committed with documented provenance.**
2. **No held-out evaluation** on the excluded period until a family achieves SUPPORTED in walk-forward.
3. **Do not weaken validation** or flip `panel_warmup=True`.
4. **All existing regression guards must continue to pass.**
5. **Foreground `python3` only; working tree must stay clean unless committing is explicitly requested.**
6. **Honest NOT SUPPORTED over tuned SUPPORT.**
