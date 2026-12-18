# Next Methodological Direction — Pre-Registration: Futures Cross-Sectional Momentum Capacity

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration for a falsifiable hypothesis test
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The futures TSMOM capacity test (Session 299, `NEXT_DIRECTION_PREREGISTRATION_FUTURES_REAL_CAPACITY.md`) was **NOT SUPPORTED** (5 of 5 criteria failed), with Silver (SI, ADV ~$142M) as the binding asset under the 5 bps max-impact / 0.1 coefficient market-impact model. The cross-asset TSMOM capacity test (`NEXT_DIRECTION_PREREGISTRATION_CROSS_ASSET_TSMOM_CAPACITY.md`) was also **NOT SUPPORTED** across sector ETFs, index ETFs, and large-cap single names.

This pre-registration tests the **same capacity/liquidity hypothesis on the same committed `futures_real` panel**, but with a **different strategy class**: cross-sectional momentum (CSMOM) instead of time-series momentum. CSMOM ranks the panel each period and goes long the top quantile / short the bottom quantile, so it is a market-neutral long/short book rather than a per-asset trend filter. This answers a distinct question: does CSMOM's capacity/liquidity profile differ from TSMOM's on the same liquidity-constrained futures panel?

No profitability claim is made. The test is a falsification exercise against pre-registered capacity criteria.

---

## 1. Hypothesis (Pre-Registered, Bounded)

**HYPOTHESIS:** The cross-sectional momentum strategy on the committed `futures_real` panel (17 liquid futures contracts) has a market-impact-constrained capacity (with 10% max participation rate) that exceeds $50M notional on the final walk-forward window, AND the worst out-of-sample capacity across all walk-forward periods (`oos_min_capacity`) exceeds $25M notional, net of the full cost model (2 bps commission + 1 bps slippage, 3% borrow, 3% funding, 0.1 impact coefficient, 5 bps max impact threshold).

**FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):**

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Final walk-forward window capacity (impact + participation-rate constrained) > $50M | $50,000,000 |
| 2 | Walk-forward summary `oos_min_capacity` > $25M | $25,000,000 |
| 3 | Capacity trend `min_to_median_ratio` > 0.5 | 0.5 |
| 4 | Book-based capacity on final window (`capacity_book`) > $50M | $50,000,000 |
| 5 | Book-based `oos_min_capacity_book` > $25M | $25,000,000 |

**Validation design:**
- Chronological walk-forward analysis on committed `futures_real` data only (no live fetch/network)
- Train 12 / test 12 / step 12 months (same structure as the futures/commodity/cross-asset capacity tests)
- Pre-registered CSMOM parameter grid (see Section 2)
- Point-in-time validation engaged
- `panel_pricing="book"` with full cost model (prices/costs the long/short book)
- Capacity estimation: impact + participation-rate constrained, with cost drag
- Capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%) as regression guard

---

## 2. Locked Parameter Grid (Fixed Before Measurement)

**CSMOM parameter grid (3 combinations):**
```
lookback = [63, 126, 252]
top_quantile = 0.4   (fixed, asymmetric so the book takes a net long position)
bottom_quantile = 0.2 (fixed)
```
Asymmetric quantiles (0.4 long / 0.2 short) are required so the strategy takes a directional net position rather than a flat zero-net book by construction. Quantiles are held fixed (not gridded) to keep the test bounded and avoid confounded parameter selection.

**Number of CSMOM parameter trials:** `N_TRIALS = 3`

**Walk-forward window (locked, same as the capacity tests):**
```
train_months = 12
test_months = 12
step_months = 12
```

**Cost settings (locked, same as the capacity tests):**
```
commission = 0.0002   (2 bps)
slippage   = 0.0001   (1 bps)
impact_coefficient = 0.1
max_impact = 0.0005   (5 bps per trade)
borrow_cost  = 0.03   (3%/yr on short legs)
funding_cost = 0.03   (3%/yr on gross exposure > 1x)
panel_pricing = "book"
adv_window = 20
impact_model = "linear"
```

**Capacity constraints (locked — PRIMARY HYPOTHESIS VARIABLES):**
```
max_participation_rate = 0.10   (10% of ADV per trade, per constituent)
max_borrow_cost  = 0.05         (5%/yr cap on borrow cost drag)
max_funding_cost = 0.03         (3%/yr cap on funding cost drag)
leverage       = 1.0
short_exposure = 0.5            (CSMOM with shorting averages ~50% short exposure)
```

**Futures contract multipliers (locked):** applied to volume so ADV notional = contracts × multiplier × close. Multipliers per the established methodology (ES=50, NQ=20, RTY=50, ZB=1000, ZN=1000, ZF=1000, CL=1000, NG=10000, GC=100, SI=5000, HG=25000, ZC=50, ZW=50, ZS=50, 6E=125000, 6J=12500000, 6B=62500). SI (Silver) is the expected binding asset.

**Panel (locked), from committed fixtures (`futures_real/`):**
```
ES.csv, NQ.csv, RTY.csv, ZB.csv, ZN.csv, ZF.csv,
CL.csv, NG.csv, GC.csv, SI.csv, HG.csv,
ZC.csv, ZW.csv, ZS.csv,
6E.csv, 6J.csv, 6B.csv
```
(17 contracts; `COMMON_DATE_INDEX.csv` and the PROVENANCE file are not contracts.)

---

## 3. Chronology Note (Honesty Disclosure)

The grid, walk-forward window, cost model, capacity parameters, criteria, and thresholds were locked before any measurement. They are adopted from the futures/capacity pre-registrations already executed (sessions 298/299), which are NOT SUPPORTED. The CSMOM strategy class and the asymmetric quantile convention are new and have not been measured for capacity on this panel prior to this pre-registration.

This document is locked before any measurement runs. If a criterion needs changing, that is a new pre-registration, not an edit after the fact.

---

## 4. Constraints (Unchanged from the Chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation unless a SUPPORTED verdict exists (none does, so held-out stays unevaluated)
- Offline, committed real fixtures only; no live network; no synthetic data for the evaluation
- No V65; do not extend the falsification evaluation chain
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults
- Real data only for evaluations; no profitability claim
- All regression guards must remain green; do not commit unless explicitly asked
- Contract multipliers must be applied for any futures capacity test (established methodology, session 299)

---

## 5. Deliverable

A falsifiable hypothesis test script following the established pattern that:

1. Runs the pre-registered CSMOM walk-forward on the `futures_real` panel with the full cost model
2. Runs `estimate_capacity` on each walk-forward period's test-window data with the locked capacity parameters (contract multipliers applied to volume)
3. Computes per-period basket capacity, book-based capacity (`capacity_book` from the walk-forward summary), capacity trend, `oos_min_capacity`, `oos_min_capacity_book`
4. Reports all 5 falsification criteria with pass/fail and an overall verdict (SUPPORTED / NOT SUPPORTED)
5. Runs the capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%) as regression guard
6. Outputs structured JSON result with verdict, criteria, capacity analysis, walk-forward OOS metrics, and participation sweep
7. Saves the artifact to `results/futures_csmom_capacity_hypothesis.json`

**Not yet executed.** Measurement pending this session. The thresholds are set based on the framework's capacity estimation logic and typical futures ADV levels, not tuned to any prior CSMOM measurement.

---

**End of pre-registration.** Grid, seeds, windows, cost model, capacity parameters, criteria, and thresholds locked as of 2026-12-18.
