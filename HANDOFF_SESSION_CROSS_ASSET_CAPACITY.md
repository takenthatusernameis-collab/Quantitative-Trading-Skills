# Handoff — Cross-Asset Class TSMOM Capacity Comparison Complete

**Status:** The pre-registered falsifiable hypothesis test for TSMOM strategy capacity across three committed real panels (sector ETFs, index ETFs, large-cap single names) has been executed and the result saved to `results/cross_asset_tsmom_capacity_hypothesis.json`. Overall verdict: **NOT SUPPORTED** (all three asset classes failed).

---

## What Changed

- **Pre-registration executed:** `NEXT_DIRECTION_PREREGISTRATION_CROSS_ASSET_TSMOM_CAPACITY.md` — locked grid, criteria, cost model, and capacity parameters across three asset classes before any measurement.
- **Hypothesis test script:** `skills/quantitative-backtesting/examples/cross_asset_tsmom_capacity_hypothesis.py` — implements the pre-registered evaluation with walk-forward, per-period capacity estimation, capacity trend analysis, and participation-rate sensitivity sweep for each asset class.
- **Result artifact:** `results/cross_asset_tsmom_capacity_hypothesis.json` — complete structured output with all metrics, criteria outcomes, sweeps, and capacity detail per asset class.
- **FX panel excluded:** The `fx_real` panel was excluded because its spot FX data has uniformly zero volume, making market-impact-based capacity estimation impossible.

---

## What Was Actually Verified (Evidence)

### Sector ETFs (9 ETFs) — NOT SUPPORTED (1 of 5 criteria passed)

| Criterion | Threshold | Observed | Pass/Fail |
|-----------|-----------|----------|-----------|
| 1. Final capacity (basket) > $50M | > $50,000,000 | $18,944,129 | **FAIL** |
| 2. oos_min_capacity (basket) > $25M | > $25,000,000 | $11,040,228 | **FAIL** |
| 3. Capacity trend min/median > 0.5 | > 0.5 | 0.790 | **PASS** |
| 4. Final capacity (book) > $50M | > $50,000,000 | $17,743,167 | **FAIL** |
| 5. oos_min_capacity (book) > $25M | > $25,000,000 | $4,498,263 | **FAIL** |

**Key measurements:**
- Binding asset: **XLB** (Materials sector) — ADV notional = $421M, price = $45.73
- Impact capacity (linear, 5bps max impact, 0.1 coefficient): $18.9M
- Participation capacity (10% of ADV): $379M
- Cost-adjusted capacity: $18.9M — **impact is the binding constraint**
- Book-based capacity: $17.7M final, $4.5M worst OOS
- Capacity trend (basket): min=$11.0M, median=$14.0M, max=$29.3M, min/median=0.790
- Walk-forward OOS Sharpe: +0.10

### Index ETFs (6 ETFs) — NOT SUPPORTED (1 of 5 criteria passed)

| Criterion | Threshold | Observed | Pass/Fail |
|-----------|-----------|----------|-----------|
| 1. Final capacity (basket) > $100M | > $100,000,000 | $9,848,205 | **FAIL** |
| 2. oos_min_capacity (basket) > $50M | > $50,000,000 | $9,333,753 | **FAIL** |
| 3. Capacity trend min/median > 0.5 | > 0.5 | 0.692 | **PASS** |
| 4. Final capacity (book) > $100M | > $100,000,000 | $30,270,154 | **FAIL** |
| 5. oos_min_capacity (book) > $50M | > $50,000,000 | $5,727,831 | **FAIL** |

**Key measurements:**
- Binding asset: **VNQ** (Real Estate) — ADV notional = $328M, price = $89.22
- Impact capacity: $9.8M
- Participation capacity (10% of ADV): $197M
- Cost-adjusted capacity: $9.8M — **impact is the binding constraint**
- Book-based capacity: $30.3M final, $5.7M worst OOS
- Capacity trend (basket): min=$9.3M, median=$13.5M, max=$24.8M, min/median=0.692
- Walk-forward OOS Sharpe: +0.20

### Large-cap Single Names (10 stocks) — NOT SUPPORTED (1 of 5 criteria passed)

| Criterion | Threshold | Observed | Pass/Fail |
|-----------|-----------|----------|-----------|
| 1. Final capacity (basket) > $100M | > $100,000,000 | $79,523,076 | **FAIL** |
| 2. oos_min_capacity (basket) > $50M | > $50,000,000 | $28,619,169 | **FAIL** |
| 3. Capacity trend min/median > 0.5 | > 0.5 | 0.603 | **PASS** |
| 4. Final capacity (book) > $100M | > $100,000,000 | $56,258,626 | **FAIL** |
| 5. oos_min_capacity (book) > $50M | > $50,000,000 | $14,629,562 | **FAIL** |

**Key measurements:**
- Binding asset: **PG** (Procter & Gamble) — ADV notional = $1.59B, price = $144.05
- Impact capacity: $79.5M
- Participation capacity (10% of ADV): $1.59B
- Cost-adjusted capacity: $79.5M — **impact is the binding constraint**
- Book-based capacity: $56.3M final, $14.6M worst OOS
- Capacity trend (basket): min=$28.6M, median=$47.5M, max=$57.1M, min/median=0.603
- Walk-forward OOS Sharpe: +0.80

---

## Cross-Asset Summary

| Asset Class | Binding Asset | ADV Notional | Final Basket Capacity | Final Book Capacity | OOS Min Basket | OOS Min Book | Trend Ratio (Basket) | OOS Sharpe |
|-------------|---------------|--------------|----------------------|---------------------|----------------|--------------|---------------------|------------|
| Sector ETFs | XLB | $421M | $18.9M | $17.7M | $11.0M | $4.5M | 0.790 | +0.10 |
| Index ETFs | VNQ | $328M | $9.8M | $30.3M | $9.3M | $5.7M | 0.692 | +0.20 |
| Large-cap | PG | $1,591M | $79.5M | $56.3M | $28.6M | $14.6M | 0.603 | +0.80 |
| Futures (prior) | SI | $142M | $12.0M | $1.6M | $2.6M | $0.09 | 0.180 | -0.95 |
| Commodity (prior) | DBA | $5M | $0.15M | $2.4M | $0.08M | $0.06M | 0.240 | -0.44 |

**Regression guards:**
- Participation-rate sweep (5%, 10%, 15%, 20%): **No change** in any asset class — impact constraint (5bps max impact, 0.1 coefficient) binds before participation constraint at all tested levels.
- Only the capacity trend criterion (min/median > 0.5) passed across all three asset classes, indicating capacity does not catastrophically collapse relative to median, but absolute levels remain far below thresholds.

---

## What Remains Unresolved

1. **Capacity thresholds not met** — All three asset classes failed on absolute capacity thresholds. The binding constraint is the least liquid constituent in each panel (XLB, VNQ, PG) under the 5bps max impact / 0.1 impact coefficient model, not the participation-rate cap.

2. **Book-based capacity is lower and more variable** — Book capacity trends show extreme variability (min/median ratios: 0.129, 0.122, 0.254) compared to basket-based trends (0.790, 0.692, 0.603). The strategy's actual trading pattern supports less capital than the equal-weight basket assumption.

3. **Impact model is the universal binding constraint** — Across all five capacity tests (futures, commodity, sector ETFs, index ETFs, large-cap), the market-impact model with 5bps max impact and 0.1 coefficient consistently binds before the 10% participation-rate cap.

4. **No profitability claim** — All verdicts are NOT SUPPORTED. This adds to the falsification chain (now 68/68 NOT SUPPORTED including the three new asset classes).

5. **FX panel excluded** — Spot FX data lacks volume, preventing capacity estimation. A different liquidity metric would be needed for FX.

---

## Approaches Already Failed / Avoided (Do Not Repeat Unchanged)

- Testing TSMOM capacity with this specific impact model (5bps max, 0.1 coefficient) across all five asset classes — capacity is fundamentally limited by the least liquid constituent.
- Expecting the participation-rate cap (10%) to be the binding constraint — the market-impact model binds first in every case.
- Using the equal-weight basket capacity as the primary metric — the book-based capacity is lower and more variable.
- The pre-registered thresholds were set based on typical ADV levels but the impact model parameters are more restrictive than the participation cap for all panels tested.

---

## One Precise Next Task

**Formulate a new methodological pre-registration for a testable quantitative trading hypothesis and execute its falsifiable evaluation, following the established pre-registration → measurement → outcome pattern.**

Suggested directions (per the prior handoff and remaining open questions):

- **Alternative strategy class on high-liquidity panels**: Test a different strategy class (e.g., carry strategies, cross-sectional momentum, dual momentum) on the large-cap single name panel (highest capacity) with a fresh pre-registration.

- **Impact coefficient sensitivity**: Test whether a lower impact coefficient (e.g., 0.05) changes the binding constraint on the large-cap panel — requires fresh pre-registration with explicit justification.

- **Higher-impact-threshold capacity test**: Test whether relaxing the max_impact threshold (e.g., 10bps or 20bps) produces capacity above thresholds on the large-cap panel — requires fresh pre-registration with explicit justification for the higher impact tolerance.

- **Cross-sectional momentum capacity**: Test cross-sectional momentum strategy capacity on the same three equity panels — different trading pattern (long/short quantile rotation) may yield different book capacity dynamics.

- **Regime-conditioned capacity**: Test whether capacity estimates change meaningfully when conditioned on market regime (using the regime-aware impact coefficient feature in `estimate_capacity`).

**Constraints (preserve):**
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- No V65; falsification tally updated (68/68 NOT SUPPORTED across all capacity and return tests).
- No validation weakening, no threshold/pin/fixture/CLI default changes.
- Real data only for evaluations; synthetic fixtures for machinery checks only.
- No commits unless explicitly asked; keep results directory as evidence.

---

## End of handoff.