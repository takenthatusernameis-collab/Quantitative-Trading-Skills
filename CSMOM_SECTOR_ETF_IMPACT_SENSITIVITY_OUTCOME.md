# CSMOM Capacity on `sector_etf` — Impact-Model Sensitivity Outcome

**Date:** 2026-12-18
**Skill:** `skills/quantitative-backtesting/`
**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_IMPACT_SENSITIVITY.md` (locked before measurement)
**Script:** `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_impact_sensitivity.py`
**Result:** `results/sector_etf_csmom_capacity_impact_sensitivity.json`
**Base experiment:** session 301 `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_CAPACITY.md` / `results/sector_etf_csmom_capacity_hypothesis.json` (impact_coefficient=0.1, max_impact=5 bps, verdict NOT SUPPORTED, impact binds)
**Status:** Complete. Capacity/liquidity sensitivity measurement only. **No profitability claim. Not a V-number. Does not extend the 65/65 falsification chain.**

---

## 1. Headline result

The session-301 impact-binding / NOT SUPPORTED conclusion for CSMOM on `sector_etf` is **NOT ROBUST** across the pre-registered impact grid (9 arms, full factorial over impact_coefficient × max_impact).

- **Impact-binding is robust:** impact remains the binding constraint at all 9 arms (impact_capacity ≪ participation_capacity; binding asset XLB, ADV notional $421.0M everywhere). The constraint never shifts to participation/liquidity, even at the loosest impact model.
- **The below-threshold / NOT SUPPORTED verdict is configuration-sensitive:** at arm A3 (impact_coefficient=0.05, max_impact=10 bps — a still-plausible looser impact model) final basket capacity rises to **$75.78M (> $50M)** and oos_min capacity to **$44.16M (> $25M)**, so the strategy clears both capacity thresholds under that assumption.
- **Capacity scales monotonically and predictably** with the impact model (linear model): capacity ∝ max_impact / impact_coefficient. Halving impact_coefficient doubles capacity; doubling max_impact doubles capacity. No surprises.

**Bottom line:** the ~$19M session-301 capacity ceiling is partly an artifact of the tight locked impact model (0.1 coefficient / 5 bps max impact). The session-301 NOT SUPPORTED verdict holds at 0.1/5bps (and across most of the grid) but is not robust to a looser, still-plausible impact model. Impact-binding (not liquidity-binding) is robust.

---

## 2. Design (locked before measurement)

| Item | Value |
|------|-------|
| Assets | 9 sector ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY), committed real fixtures only; ETF multiplier = 1 |
| Strategy | `cross_sectional_momentum`, lookback ∈ {63, 126, 252}, top_quantile 0.4, bottom_quantile 0.2 (3 combos) |
| Walk-forward | train 12 / test 12 / step 12 months; 9 periods; 2246 OOS bars; PIT passed at every arm |
| Costs | 2 bps commission + 1 bps slippage, 3%/yr borrow, 3%/yr funding, linear impact, 20-bar ADV window, 10% max participation |
| Capacity params | leverage 1.0, short exposure 0.5, borrow/funding caps 5%/3% |
| Thresholds | final > $50M, oos_min > $25M, trend min/median > 0.5 (identical to session 301) |
| Impact grid (9 arms) | coefficient {0.05, 0.10, 0.20} × max_impact {2.5, 5, 10 bps}; A5 = 0.10/5bps = session-301 baseline |
| Each arm | full pipeline re-run (walk-forward + per-period capacity + full-panel detail + participation sweep) with that arm's impact parameters |

---

## 3. Per-arm results

| Arm | coef | max_impact | final capacity | oos_min capacity | trend min/med | binding | impact binds? | c3 ≤$50M | c4 ≤$25M | arm check |
|-----|------|-----------|---------------|-----------------|---------------|---------|---------------|----------|----------|-----------|
| A1 | 0.05 | 2.5 bps | $18.94M | $11.04M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A2 | 0.05 | 5 bps | $37.89M | $22.08M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A3 | 0.05 | 10 bps | $75.78M | $44.16M | 0.79 | XLB | yes | **FAIL** | **FAIL** | FAIL |
| A4 | 0.10 | 2.5 bps | $9.47M | $5.52M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A5 | 0.10 | 5 bps | $18.94M | $11.04M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A6 | 0.10 | 10 bps | $37.89M | $22.08M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A7 | 0.20 | 2.5 bps | $4.74M | $2.76M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A8 | 0.20 | 5 bps | $9.47M | $5.52M | 0.79 | XLB | yes | PASS | PASS | PASS |
| A9 | 0.20 | 10 bps | $18.94M | $11.04M | 0.79 | XLB | yes | PASS | PASS | PASS |

- C1 (baseline A5 reproduces session 301): **PASS** — final $18,944,129 / oos_min $11,040,228 / trend 0.790 / XLB / impact binds (matches session 301 exactly).
- C2 (impact binds at every arm): **PASS** — impact_capacity < participation_capacity at all 9 arms.
- C3 (NOT SUPPORTED at every arm, final ≤ $50M): **FAIL** — A3 = $75.78M.
- C4 (oos_min ≤ $25M at every arm): **FAIL** — A3 = $44.16M.
- C5 (monotonicity): **PASS** — capacity non-increasing in coefficient at fixed max_impact; non-decreasing in max_impact at fixed coefficient (all 12 adjacent pairs).

**Overall verdict: NOT ROBUST** (any criterion fails → falsified). Driven solely by A3.

---

## 4. OOS performance (for context only, not a profitability claim)

OOS walk-forward Sharpe is essentially unchanged across arms (−0.228 to −0.229; total return +11.47% to +11.50%) because the impact cap does not bind on the actual backtest position sizes at these levels — it binds only in capacity estimation (how much notional *could* be traded). Both Sharpe and return are reported; neither implies profitability. PIT passed at every arm; no point-in-time violations.

---

## 5. Honest classification

- **Robust:** impact is the binding constraint (not participation/liquidity) across the entire grid; XLB is the binding asset throughout; capacity scales monotonically with the linear impact model.
- **Not robust:** the claim that capacity is below $50M / oos_min below $25M (i.e., NOT SUPPORTED) fails at arm A3. Under a looser impact model (0.05 coefficient / 10 bps cap), CSMOM on sector_etf clears both thresholds.
- **Not a profitability or production-readiness result.** Capacity ≠ returns. A capacity-SUPPORTED outcome at A3 would not imply a tradable edge.
- **Not a V-number.** The 65/65 falsification chain is unchanged. No engine code, fixture, threshold, pin, CLI default, or prior capacity artifact was modified.

---

## 6. What was not done / constraints preserved

- No held-out carve-out (`QUANT_ALLOW_HELDOUT` unset); full committed history 2015-01-02..2025-12-30.
- No V65; no extension of the 65/65 chain.
- No changes to CLI defaults, thresholds, pins, fixtures, or validation; `panel_warmup=False`; no `panel_warmup=True` flip.
- Real data only; no carry proxy; no fabricated data.
- The locked audit, prior capacity results, and the commodity fixed-selection diagnostic are untouched; this is a separate artifact.
- No commit made (per constraint, no commits unless explicitly asked).
