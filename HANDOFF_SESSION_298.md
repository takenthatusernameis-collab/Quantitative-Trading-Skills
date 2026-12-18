# Handoff — Commodity Futures TSMOM Capacity/Liquidity Hypothesis Test Complete

**Status:** The pre-registered falsifiable hypothesis test for TSMOM strategy capacity on commodity futures has been executed and the result saved to `results/commodity_tsmom_capacity_hypothesis.json`. Verdict: **NOT SUPPORTED** (5 of 5 criteria failed).

---

## What Changed

- **New pre-registration authored:** `NEXT_DIRECTION_PREREGISTRATION_CAPACITY_LIQUIDITY_COMMODITY.md` — locked grid, criteria, cost model, and capacity parameters before any measurement.
- **New hypothesis test script:** `skills/quantitative-backtesting/examples/commodity_tsmom_capacity_hypothesis.py` — implements the pre-registered evaluation with walk-forward, per-period capacity estimation, capacity trend analysis, and participation-rate sensitivity sweep.
- **Result artifact:** `results/commodity_tsmom_capacity_hypothesis.json` — complete structured output with all metrics, criteria outcomes, sweeps, and capacity detail.

---

## What Was Actually Verified (Evidence)

| Criterion | Threshold | Observed | Pass/Fail |
|-----------|-----------|----------|-----------|
| 1. Final capacity (basket) > $10M | > $10,000,000 | $151,401 | **FAIL** |
| 2. oos_min_capacity (basket) > $5M | > $5,000,000 | $79,684 | **FAIL** |
| 3. Capacity trend min/median > 0.5 | > 0.5 | 0.240 | **FAIL** |
| 4. Final capacity (book) > $10M | > $10,000,000 | $2,431,269 | **FAIL** |
| 5. oos_min_capacity (book) > $5M | > $5,000,000 | $55,093 | **FAIL** |

**Key measurements:**
- Walk-forward: 9 periods, train 12/test 12/step 12 months, PIT passed
- Binding asset: **DBA** (Agriculture ETF) — ADV notional = $5.05M, price = $25.57
- Impact capacity (linear, 5bps max impact): $151,410
- Participation capacity (10% of ADV): $3,028,204
- Cost-adjusted capacity (with borrow/funding drag caps): $151,401 — **impact is the binding constraint**
- Book-based capacity (strategy's actual trading pattern): $2,431,269 final, $55,093 worst OOS
- Capacity trend (basket): min=$79,684, median=$332,517, max=$3,387,535, min/median=0.240
- Capacity trend (book): min=$55,093, median=$1,543,664, max=$27,725,783, min/median=0.036
- Participation-rate sweep (5%, 10%, 15%, 20%): **no change** — impact constraint binds at all levels

**Regression guards:**
- Participation-rate sweep: Monotonic — capacity unchanged across 5%-20% because impact constraint (5bps max impact, 0.1 coefficient) is tighter than participation constraint at all tested levels.
- Walk-forward OOS performance: Sharpe = -0.44 (consistent with prior NOT SUPPORTED on returns)

---

## What Remains Unresolved

1. **Capacity thresholds were not met by a large margin** — the $10M/$5M thresholds are 50-100x higher than observed capacity. The binding constraint is DBA's low liquidity (ADV ~$5M), not the participation-rate cap.

2. **Book-based capacity is higher than basket-based** (~16x) but still well below thresholds. The book capacity reflects the strategy's actual per-asset turnover pattern, which trades less aggressively than the equal-weight basket assumption on some names.

3. **Capacity trend shows high variability** — min/median ratios of 0.24 (basket) and 0.036 (book) indicate severe capacity degradation in stressed periods. The book trend min/median of 0.036 is particularly concerning.

4. **No profitability claim** — the verdict is NOT SUPPORTED. This is a falsification outcome on the capacity/liquidity hypothesis, adding to the 64/64 NOT SUPPORTED chain.

---

## Approaches Already Failed / Avoided (Do Not Repeat Unchanged)

- Testing TSMOM capacity on commodity futures with this specific panel (DBA/DBC/GLD/SLV/UNG/USO) and walk-forward window (12/12/12) — capacity is fundamentally limited by the least liquid constituent (DBA).
- Expecting the participation-rate cap (10%) to be the binding constraint — the market-impact model with 5bps max impact and 0.1 coefficient binds first.
- Using the equal-weight basket capacity as the primary metric — the book-based capacity is higher but still insufficient.

---

## One Precise Next Task

**Formulate a new methodological pre-registration for a testable quantitative trading hypothesis and execute its falsifiable evaluation, following the established pre-registration → measurement → outcome pattern.**

Suggested directions (per the prior handoff and remaining open questions):

- **Cross-asset class capacity comparison**: Extend the capacity test to other committed real fixtures (futures_real, fx_real, sector_etf, index_etf_real, largecap_single_name_real) with a pre-registration that locks the grid across asset classes. The futures_real panel (CL, GC, ES, NQ, etc.) has much higher ADV and may support larger capacity.

- **Alternative strategy class on commodities**: Test a different strategy class (e.g., carry strategies, cross-sectional momentum on futures) with a fresh pre-registration, using the same commodity panel.

- **Higher-impact-threshold capacity test**: Test whether relaxing the max_impact threshold (e.g., 10bps or 20bps) produces capacity above thresholds — but this requires a fresh pre-registration with explicit justification for the higher impact tolerance.

**Constraints (preserve):**
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- No V65; falsification tally unchanged (64/64 NOT SUPPORTED).
- No validation weakening, no threshold/pin/fixture/CLI default changes.
- Real data only for evaluations; synthetic fixtures for machinery checks only.
- No commits unless explicitly asked; keep results directory as evidence.

---

**End of handoff.**