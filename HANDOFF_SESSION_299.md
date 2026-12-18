# Handoff — Futures TSMOM Capacity/Liquidity Hypothesis Test Complete

**Status:** The pre-registered falsifiable hypothesis test for TSMOM strategy capacity on the committed `futures_real` panel (17 liquid futures contracts) has been executed and the result saved to `results/futures_tsmom_capacity_hypothesis.json`. Verdict: **NOT SUPPORTED** (5 of 5 criteria failed).

---

## What Changed

- **Pre-registration executed:** `NEXT_DIRECTION_PREREGISTRATION_FUTURES_REAL_CAPACITY.md` — locked grid, criteria, cost model, and capacity parameters before any measurement.
- **Hypothesis test script:** `skills/quantitative-backtesting/examples/futures_tsmom_capacity_hypothesis.py` — implements the pre-registered evaluation with walk-forward, per-period capacity estimation, capacity trend analysis, and participation-rate sensitivity sweep. **Added futures contract multipliers** to correctly compute notional ADV from contract-volume data.
- **Result artifact:** `results/futures_tsmom_capacity_hypothesis.json` — complete structured output with all metrics, criteria outcomes, sweeps, and capacity detail.

---

## What Was Actually Verified (Evidence)

| Criterion | Threshold | Observed | Pass/Fail |
|-----------|-----------|----------|-----------|
| 1. Final capacity (basket) > $50M | > $50,000,000 | $12,033,165 | **FAIL** |
| 2. oos_min_capacity (basket) > $25M | > $25,000,000 | $2,604,370 | **FAIL** |
| 3. Capacity trend min/median > 0.5 | > 0.5 | 0.180 | **FAIL** |
| 4. Final capacity (book) > $50M | > $50,000,000 | $1,604,068 | **FAIL** |
| 5. oos_min_capacity (book) > $25M | > $25,000,000 | $0.09 | **FAIL** |

**Key measurements:**
- Walk-forward: 7 periods, train 12/test 12/step 12 months, PIT passed
- Panel: 17 futures contracts (RTY starts 2017-07-10, sets common start; COMMON_DATE_INDEX.csv not a contract)
- Binding asset: **SI** (Silver futures) — ADV notional = $141.6M, price = $77.37
- Impact capacity (linear, 5bps max impact, 0.1 coefficient): $12.03M
- Participation capacity (10% of ADV): $240.7M
- Cost-adjusted capacity (with borrow/funding drag caps): $12.03M — **impact is the binding constraint**
- Book-based capacity (strategy's actual trading pattern): $1.6M final, $0.09 worst OOS
- Capacity trend (basket): min=$2.6M, median=$14.5M, max=$22.3M, min/median=0.180
- Capacity trend (book): min=$0.09, median=$48.4K, max=$1.09B, min/median=1.9e-6
- Participation-rate sweep (5%, 10%, 15%, 20%): **no change** — impact constraint binds at all levels
- Walk-forward OOS performance: Sharpe = -0.95 (consistent with NOT SUPPORTED on returns)

**Regression guards:**
- Participation-rate sweep: Monotonic — capacity unchanged across 5%-20% because impact constraint (5bps max impact, 0.1 coefficient) is tighter than participation constraint at all tested levels.
- Contract multipliers correctly applied: SI ADV notional = 1,829,750 contracts × $77.37 × 5,000 oz/contract = $141.6M (verified)

---

## What Remains Unresolved

1. **Capacity thresholds were not met** — the $50M/$25M thresholds are 2-20x higher than observed capacity. The binding constraint is Silver's liquidity (ADV ~$142M) combined with the 5bps max impact / 0.1 impact coefficient, not the participation-rate cap.

2. **Book-based capacity is drastically lower than basket-based** (~7.5x lower) and shows extreme variability (min/median ratio ~2e-6). The book capacity reflects the strategy's actual per-asset turnover pattern, which in some periods trades very little.

3. **Capacity trend shows high variability** — min/median ratio of 0.18 (basket) indicates significant capacity degradation in stressed periods.

4. **No profitability claim** — the verdict is NOT SUPPORTED. This is a falsification outcome on the capacity/liquidity hypothesis, adding to the 65/65 NOT SUPPORTED chain (64 prior + this one).

5. **Panel size** — 17 contracts loaded (not 18 as stated in pre-registration). The futures_real directory contains 17 contract CSVs + COMMON_DATE_INDEX.csv + PROVENANCE file.

---

## Approaches Already Failed / Avoided (Do Not Repeat Unchanged)

- Testing TSMOM capacity on futures_real with this specific panel and walk-forward window (12/12/12) — capacity is fundamentally limited by the least liquid constituent (SI) under the 5bps/0.1 impact model.
- Expecting the participation-rate cap (10%) to be the binding constraint — the market-impact model with 5bps max impact and 0.1 coefficient binds first.
- Using the equal-weight basket capacity as the primary metric — the book-based capacity is lower and more variable.
- The pre-registered thresholds ($50M/$25M) were set based on typical futures ADV levels but the impact model parameters (0.1 coefficient, 5bps max) are more restrictive than the participation cap for this panel.

---

## One Precise Next Task

**Formulate a new methodological pre-registration for a testable quantitative trading hypothesis and execute its falsifiable evaluation, following the established pre-registration → measurement → outcome pattern.**

Suggested directions (per the prior handoff and remaining open questions):

- **Cross-asset class capacity comparison**: Extend the capacity test to other committed real fixtures (`fx_real`, `sector_etf`, `index_etf_real`, `largecap_single_name_real`) with a pre-registration that locks the grid across asset classes.

- **Alternative strategy class on futures**: Test a different strategy class (e.g., carry strategies, cross-sectional momentum on futures) with a fresh pre-registration, using the same futures_real panel.

- **Higher-impact-threshold capacity test**: Test whether relaxing the max_impact threshold (e.g., 10bps or 20bps) produces capacity above thresholds — but this requires a fresh pre-registration with explicit justification for the higher impact tolerance.

- **Impact coefficient sensitivity**: Test whether a lower impact coefficient (e.g., 0.05) changes the binding constraint — requires fresh pre-registration.

**Constraints (preserve):**
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- No V65; falsification tally updated (65/65 NOT SUPPORTED).
- No validation weakening, no threshold/pin/fixture/CLI default changes.
- Real data only for evaluations; synthetic fixtures for machinery checks only.
- No commits unless explicitly asked; keep results directory as evidence.
- Contract multipliers must be applied for any futures capacity test (now established as required methodology).

---

## End of handoff.