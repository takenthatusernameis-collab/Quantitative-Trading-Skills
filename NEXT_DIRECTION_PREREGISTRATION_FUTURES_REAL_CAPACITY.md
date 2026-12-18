# Next Methodological Direction — Pre-Registration: Futures Strategy Capacity Under Realistic Liquidity Constraints

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration for a falsifiable hypothesis test
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The commodity futures TSMOM capacity test (Session 298, `NEXT_DIRECTION_PREREGISTRATION_CAPACITY_LIQUIDITY_COMMODITY.md`) was **NOT SUPPORTED** (5 of 5 criteria failed). The binding constraint was DBA's low liquidity (ADV ~$5M), and the market-impact constraint (5 bps max, 0.1 coefficient) bound before the participation-rate cap at all tested levels (5%–20%).

This pre-registration tests **capacity on a genuinely different asset class** — the committed `futures_real/` panel (18 liquid futures contracts: equity indices, rates, energy, metals, agriculture, currencies) — which has **orders of magnitude higher ADV** than the commodity ETFs. This is a cross-asset-class capacity comparison, not a re-test of the same hypothesis.

- **Asset class:** Liquid futures (committed `futures_real/` fixtures: ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B)
- **Strategy class:** Time-series momentum (TSMOM) — same strategy logic, evaluated on its *scalability* on a high-liquidity universe
- **Primary metric:** Strategy capacity (notional) under realistic market-impact and participation-rate constraints, measured via `estimate_capacity` with `max_participation_rate` binding
- **Secondary metric:** Capacity trend (min/median/max across walk-forward windows) and `oos_min_capacity`
- **Cost model:** Full book-pricing cost model with participation-rate cap as the binding constraint candidate

No profitability claim is made. The test is a falsification exercise against pre-registered capacity criteria.

---

## 1. Hypothesis (Pre-Registered, Bounded)

**HYPOTHESIS:** The time-series momentum strategy on the committed futures_real panel (18 liquid futures contracts) has a **market-impact-constrained capacity** (with 10% max participation rate) that exceeds **$50M notional** on the final walk-forward window, AND the **worst out-of-sample capacity** across all walk-forward periods (`oos_min_capacity`) exceeds **$25M notional**, net of the full cost model (3 bps round-trip commission+slippage, 3% borrow, 3% funding, 0.1 impact coefficient, 5 bps max impact threshold).

**FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):**

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Final walk-forward window `capacity` (impact + participation-rate constrained) > $50M | `capacity_final > 50_000_000` |
| 2 | Walk-forward summary `oos_min_capacity` > $25M | `oos_min_capacity > 25_000_000` |
| 3 | Capacity trend `min_to_median_ratio` > 0.5 (capacity does not collapse to <50% of median in any period) | `capacity_trend.min_to_median_ratio > 0.5` |
| 4 | Book-based capacity `capacity_book` on final window > $50M (strategy's actual book trading pattern) | `capacity_book_final > 50_000_000` |
| 5 | Book-based `oos_min_capacity_book` > $25M | `oos_min_capacity_book > 25_000_000` |

**Validation design:**
- Chronological walk-forward analysis on committed futures real data only (no live fetch/network)
- Train 12 / test 12 / step 12 months (same window structure as commodity capacity test)
- Pre-registered TSMOM parameter grid: `lookback ∈ {63, 126, 252}`, `allow_short ∈ {True, False}` (6 combinations)
- Point-in-time validation engaged
- `panel_pricing="book"` with full cost model
- Capacity estimation parameters locked (see Section 2)

---

## 2. Locked Parameter Grid (Fixed Before Measurement)

**TSMOM parameter grid (6 combinations):**
```
lookback = [63, 126, 252]
allow_short = [True, False]
```

**Walk-forward window (locked, same structure as commodity capacity test):**
```
train_months = 12
test_months = 12
step_months = 12
```

**Cost settings (locked, same as commodity capacity test):**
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

**Futures panel (locked, from committed fixtures):**
```
ES.csv, NQ.csv, RTY.csv, ZB.csv, ZN.csv, ZF.csv,
CL.csv, NG.csv, GC.csv, SI.csv, HG.csv,
ZC.csv, ZW.csv, ZS.csv, 6E.csv, 6J.csv, 6B.csv
```
(18 futures contracts, equal-weight allocation by default in TSMOM)

**Number of TSMOM parameter trials (for Deflated Sharpe context):** `N_TRIALS = 6`

---

## 3. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any capacity measurement on the futures_real panel. The strategy, walk-forward window, cost model, and capacity parameters are adopted from the commodity capacity pre-registration (which has already been executed and falsified). The **futures_real panel is new** and has never been measured for TSMOM capacity. The capacity thresholds ($50M, $25M, 0.5 ratio) are set higher than the commodity test based on the framework's capacity estimation logic and typical futures ADV levels (ES, NQ, CL, GC, 6E, etc. have ADV in the hundreds of millions to billions), not tuned to any prior measurement.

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
1. Runs the pre-registered TSMOM walk-forward on the futures_real panel with the full cost model
2. Runs `estimate_capacity` on each walk-forward period's data with the locked capacity parameters
3. Reports all 5 falsification criteria with pass/fail
4. Reports walk-forward OOS metrics, capacity per period, capacity trend, `oos_min_capacity`, `capacity_book`, `capacity_book_trend`, `oos_min_capacity_book`
5. Runs capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%) as regression guard
6. Outputs structured JSON result with verdict (SUPPORTED / NOT SUPPORTED)

This pre-registration is the execution boundary: measurement happens only in a subsequent session, against this locked grid and criteria.

---

**End of pre-registration.** Grid, seeds, windows, cost model, capacity parameters, and criteria locked as of 2026-12-18. No capacity measurements have been run for this hypothesis.