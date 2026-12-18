# Next Methodological Direction — Pre-Registration: Commodity Futures Strategy Capacity Under Realistic Liquidity Constraints

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration for a falsifiable hypothesis test
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The falsification chain is closed: V1–V64 all NOT SUPPORTED on equity strategies. The most recent test (commodity TSMOM regime-conditioned, Session 297) was also NOT SUPPORTED (3 of 6 criteria failed). That test produced an **estimated capacity** figure as a by-product of the walk-forward analysis, but capacity was never the *primary hypothesis*.

This pre-registration makes **capacity/liquidity the primary hypothesis** — a genuinely new combination:
- **Asset class:** Commodity futures (committed `commodity_real/` fixtures: DBA, DBC, GLD, SLV, UNG, USO)
- **Strategy class:** Time-series momentum (TSMOM) — same strategy as the failed regime test, but now evaluated on its *scalability* rather than its raw return
- **Primary metric:** Strategy capacity (notional) under realistic market-impact and participation-rate constraints, measured via the framework's built-in `estimate_capacity` with `max_participation_rate` binding
- **Secondary metric:** Capacity trend (min/median/max capacity across walk-forward windows) and `oos_min_capacity` (worst capacity in any out-of-sample window)
- **Cost model:** Full book-pricing cost model (commission, slippage, borrow on shorts, funding on gross exposure, market impact) with participation-rate cap as the binding constraint

No profitability claim is made. The test is a falsification exercise against pre-registered capacity criteria.

---

## 1. Hypothesis (Pre-Registered, Bounded)

**HYPOTHESIS:** The time-series momentum strategy on the committed commodity futures panel (DBA, DBC, GLD, SLV, UNG, USO) has a **market-impact-constrained capacity** (with 10% max participation rate) that exceeds **$10M notional** on the final walk-forward window, AND the **worst out-of-sample capacity** across all walk-forward periods (`oos_min_capacity`) exceeds **$5M notional**, net of the full cost model (3 bps round-trip commission+slippage, 3% borrow, 3% funding, 0.1 impact coefficient, 5 bps max impact threshold).

**FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):**

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Final walk-forward window `capacity` (impact + participation-rate constrained) > $10M | `capacity_final > 10_000_000` |
| 2 | Walk-forward summary `oos_min_capacity` > $5M | `oos_min_capacity > 5_000_000` |
| 3 | Capacity trend `min_to_median_ratio` > 0.5 (capacity does not collapse to <50% of median in any period) | `capacity_trend.min_to_median_ratio > 0.5` |
| 4 | Book-based capacity `capacity_book` on final window > $10M (strategy's actual book trading pattern) | `capacity_book_final > 10_000_000` |
| 5 | Book-based `oos_min_capacity_book` > $5M | `oos_min_capacity_book > 5_000_000` |

**Validation design:**
- Chronological walk-forward analysis on committed commodity real data only (no live fetch/network)
- Train 12 / test 12 / step 12 months (same as Session 297 pre-registration)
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

**Walk-forward window (locked, same as Session 297):**
```
train_months = 12
test_months = 12
step_months = 12
```

**Cost settings (locked, same as Session 297):**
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

**Commodity panel (locked, from committed fixtures):**
```
DBA.csv, DBC.csv, GLD.csv, SLV.csv, UNG.csv, USO.csv
```
(6 commodities, equal-weight allocation by default in TSMOM)

**Number of TSMOM parameter trials (for Deflated Sharpe context):** `N_TRIALS = 6`

---

## 3. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any capacity measurement on the commodity futures panel. The strategy, walk-forward window, cost model, and commodity panel are adopted from the Session 297 pre-registration (which has already been executed and falsified on return criteria). The capacity parameters (`max_participation_rate`, `max_borrow_cost`, `max_funding_cost`, `max_impact`, `adv_window`, `impact_model`) are **new** and have never been measured on this panel/strategy combination. The capacity thresholds ($10M, $5M, 0.5 ratio) are set based on the framework's capacity estimation logic and typical commodity futures ADV levels, not tuned to any prior measurement.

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
1. Runs the pre-registered TSMOM walk-forward on the commodity panel with the full cost model
2. Runs `estimate_capacity` on each walk-forward period's data with the locked capacity parameters
3. Reports all 5 falsification criteria with pass/fail
4. Reports walk-forward OOS metrics, capacity per period, capacity trend, `oos_min_capacity`, `capacity_book`, `capacity_book_trend`, `oos_min_capacity_book`
5. Runs capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%) as regression guard
6. Outputs structured JSON result with verdict (SUPPORTED / NOT SUPPORTED)

This pre-registration is the execution boundary: measurement happens only in a subsequent session, against this locked grid and criteria.

---

**End of pre-registration.** Grid, seeds, windows, cost model, capacity parameters, and criteria locked as of 2026-12-18. No capacity measurements have been run for this hypothesis.