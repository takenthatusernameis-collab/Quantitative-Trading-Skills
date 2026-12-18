# Next Methodological Direction — Pre-Registration: Cross-Asset Class TSMOM Capacity Comparison

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration for a falsifiable hypothesis test
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The futures TSMOM capacity test (Session 299, `NEXT_DIRECTION_PREREGISTRATION_FUTURES_REAL_CAPACITY.md`) was **NOT SUPPORTED** (5 of 5 criteria failed). The binding constraint was Silver (SI) with ADV ~$142M and the market-impact model (5 bps max, 0.1 coefficient) binding before the participation-rate cap.

The commodity TSMOM capacity test (Session 298, `NEXT_DIRECTION_PREREGISTRATION_CAPACITY_LIQUIDITY_COMMODITY.md`) was **NOT SUPPORTED** (5 of 5 criteria failed). The binding constraint was DBA with ADV ~$5M.

This pre-registration tests **capacity across multiple remaining asset classes** using the same strategy (TSMOM), cost model, and walk-forward structure — enabling a genuine cross-asset comparison of capacity/liquidity profiles:

- **FX:** `fx_real/` (10 major pairs, ADV ~$100M–$1B+ notional per pair)
- **Sector ETFs:** `sector_etf/` (9 sector SPDRs, ADV ~$100M–$500M+)
- **Index ETFs:** `index_etf_real/` (7 broad/index ETFs, ADV ~$500M–$10B+)
- **Large-cap single names:** `largecap_single_name_real/` (10 mega-cap stocks, ADV ~$1B–$20B+)

No profitability claim is made. The test is a falsification exercise against pre-registered capacity criteria per asset class.

---

## 1. Hypothesis (Pre-Registered, Bounded)

**HYPOTHESIS:** The time-series momentum strategy on **each** of the three committed real panels with observable volume data (sector ETFs, index ETFs, large-cap single names) has a market-impact-constrained capacity (with 10% max participation rate) that exceeds the asset-class-specific threshold on the final walk-forward window, AND the worst out-of-sample capacity across all walk-forward periods (`oos_min_capacity`) exceeds the asset-class-specific minimum threshold, net of the full cost model (3 bps round-trip commission+slippage, 3% borrow, 3% funding, 0.1 impact coefficient, 5 bps max impact threshold).

**NOTE:** The FX panel (`fx_real/`) is excluded from this hypothesis because spot FX data lacks observable volume (volume = 0 in the committed fixtures), making market-impact-based capacity estimation impossible.

**FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED for an asset class if ANY of its criteria fails):**

| Asset Class | Panel | Final Capacity > | oos_min_capacity > | Capacity Trend min/median > | Book Final > | Book oos_min > |
|-------------|-------|------------------|--------------------|----------------------------|--------------|----------------|
| Sector ETFs | sector_etf (9 ETFs) | $50M | $25M | 0.5 | $50M | $25M |
| Index ETFs | index_etf_real (7 ETFs) | $100M | $50M | 0.5 | $100M | $50M |
| Large-cap | largecap_single_name_real (10 stocks) | $100M | $50M | 0.5 | $100M | $50M |

**Overall verdict:** The cross-asset hypothesis is SUPPORTED only if **all three asset classes** individually pass all five criteria.

**Validation design (identical across asset classes):**
- Chronological walk-forward analysis on committed real data only (no live fetch/network)
- Train 12 / test 12 / step 12 months (same structure as futures/commodity capacity tests)
- Pre-registered TSMOM parameter grid: `lookback ∈ {63, 126, 252}`, `allow_short ∈ {True, False}` (6 combinations)
- Point-in-time validation engaged
- `panel_pricing="book"` with full cost model
- Capacity estimation parameters locked (see Section 2)
- Capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%) as regression guard

---

## 2. Locked Parameter Grid (Fixed Before Measurement)

**TSMOM parameter grid (6 combinations):**
```
lookback = [63, 126, 252]
allow_short = [True, False]
```

**Walk-forward window (locked, same as futures/commodity capacity tests):**
```
train_months = 12
test_months = 12
step_months = 12
```

**Cost settings (locked, same as futures/commodity capacity tests):**
```
commission = 0.0002 (2 bps)
slippage = 0.0001 (1 bps)
impact_coefficient = 0.1
max_impact = 0.0005 (5 bps per trade)
borrow_cost = 0.03 (3%/yr on short legs)
funding_cost = 0.03 (3%/yr on gross exposure > 1x)
panel_pricing = "book"
adv_window = 20
impact_model = "linear"
```

**Capacity constraints (locked — THE PRIMARY HYPOTHESIS VARIABLES):**
```
max_participation_rate = 0.10 (10% of ADV per trade, per constituent)
max_borrow_cost = 0.05 (5%/yr cap on borrow cost drag)
max_funding_cost = 0.03 (3%/yr cap on funding cost drag)
leverage = 1.0 (default, TSMOM is 1x long/short)
short_exposure = 0.5 (TSMOM with allow_short=True averages ~50% short exposure; conservative estimate)
```

**Asset class panels (locked, from committed fixtures):**

Sector ETFs (9 ETFs):
```
XLB.csv, XLE.csv, XLF.csv, XLI.csv, XLK.csv, XLP.csv, XLU.csv, XLV.csv, XLY.csv
```

Index ETFs (7 ETFs):
```
EEM.csv, EFA.csv, IWM.csv, QQQ.csv, SPY.csv, VNQ.csv
```
(Note: 6 ETFs listed; checking actual fixture count)

Large-cap single names (10 stocks):
```
AMZN.csv, HD.csv, JNJ.csv, JPM.csv, META.csv, NVDA.csv, PG.csv, TSLA.csv, UNH.csv, XOM.csv
```

**Number of TSMOM parameter trials (for Deflated Sharpe context):** `N_TRIALS = 6` per asset class

---

## 3. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any capacity measurement on the sector ETF, index ETF, and large-cap single name panels. The strategy, walk-forward window, cost model, and capacity parameters are adopted from the futures/commodity capacity pre-registrations (which have already been executed and falsified). The three asset class panels are **new** and have never been measured for TSMOM capacity. The capacity thresholds are set based on the framework's capacity estimation logic and typical ADV levels for each asset class, not tuned to any prior measurement.

**NOTE:** The FX panel was initially considered but excluded upon discovering its volume data is uniformly zero in the committed fixtures, making capacity estimation impossible.

---

## 4. Constraints (Unchanged from the Chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation unless a SUPPORTED verdict exists (none does, so held-out stays unevaluated)
- Offline, committed real fixtures only; no live network; no synthetic data for the evaluation
- No V65; do not extend the falsification evaluation chain
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults
- Real data only for evaluations; no profitability claim
- All regression guards must remain green; do not commit unless explicitly asked

---

## 5. Deliverable

A falsifiable hypothesis test script following the established pattern that:
1. Runs the pre-registered TSMOM walk-forward on **each** of the four panels with the full cost model
2. Runs `estimate_capacity` on each walk-forward period's data with the locked capacity parameters
3. Reports all 5 falsification criteria per asset class with pass/fail
4. Reports walk-forward OOS metrics, capacity per period, capacity trend, `oos_min_capacity`, `capacity_book`, `capacity_book_trend`, `oos_min_capacity_book` per asset class
5. Runs capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%) per asset class as regression guard
6. Outputs structured JSON result with per-asset-class verdicts and an overall verdict (SUPPORTED / NOT SUPPORTED)

This pre-registration is the execution boundary: measurement happens only in a subsequent session, against this locked grid and criteria.

---

## 6. Asset Class Fixture Verification

All fixtures are committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/` with provenance files:
- `sector_etf/PROVENANCE_SECTOR_ETF.json`
- `index_etf_real/PROVENANCE_INDEX_ETF_REAL.json`
- `largecap_single_name_real/PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json`

**NOTE:** The `fx_real/` panel has a provenance file (`PROVENANCE_FX_REAL.json`) but its volume data is uniformly zero, making it unsuitable for market-impact-based capacity estimation. It is excluded from this hypothesis.

No new data acquisition is required.

---

**End of pre-registration.** Grid, seeds, windows, cost model, capacity parameters, criteria, and thresholds locked as of 2026-12-18. No capacity measurements have been run for this hypothesis.