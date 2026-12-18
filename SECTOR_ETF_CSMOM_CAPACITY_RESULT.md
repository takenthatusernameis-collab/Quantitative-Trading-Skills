# Sector-ETF Cross-Sectional Momentum Capacity Test — Result

**Date:** 2026-12-18
**Skill:** `skills/quantitative-backtesting/`
**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_CAPACITY.md` (locked before measurement)
**Script:** `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_hypothesis.py`
**Result:** `results/sector_etf_csmom_capacity_hypothesis.json`
**Status:** Complete. Capacity/liquidity measurement only. **No profitability claim. Not a V-number.**

---

## 1. Headline result

CSMOM on the committed `sector_etf` panel (9 sector ETFs, 2015-01-02..2025-12-30) has a market-impact-constrained capacity of **$18.94M** (basket) / **$18.03M** (book) on the final window, with worst-OOS basket capacity **$11.04M** / book **$8.42M**. The impact model (0.1 coefficient, 5 bps max impact) is the **binding constraint** — not liquidity and not the participation-rate cap: binding asset XLB has ADV notional **$421.0M**, but impact capacity ($18.95M) is far below participation capacity ($378.9M).

**Verdict: NOT SUPPORTED (1 of 5 criteria passed; the capacity-trend min/median ratio).** No profitability claim is made; a capacity result is not a profitability or production-readiness result.

---

## 2. What was measured (pre-registered grid, locked before measurement)

| Item | Value |
|---|---|
| Assets | 9 sector ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY), committed real fixtures only; ETF multiplier = 1 (volume is shares, close is $/share) |
| Strategy | `cross_sectional_momentum`, lookback ∈ {63, 126, 252}, top_quantile 0.4, bottom_quantile 0.2 (3 combos) |
| Walk-forward | train 12 / test 12 / step 12 months; 9 periods; 2246 OOS bars; PIT passed |
| Costs | 2 bps commission + 1 bps slippage, 3%/yr borrow, 3%/yr funding, 0.1 impact coefficient, 5 bps max impact, linear impact, 20-bar ADV window, 10% max participation |
| Capacity params | leverage 1.0, short exposure 0.5, borrow/funding caps 5%/3% |
| Thresholds | identical to prior capacity tests (final > $50M, oos_min > $25M, trend min/median > 0.5, book final > $50M, book oos_min > $25M) for cross-class comparability |

---

## 3. Results

**OOS walk-forward:** Sharpe −0.228, total return +11.49% (9 periods, 2246 bars, PIT passed).

**Capacity (basket / book):**

| Metric | Basket | Book | Threshold | Result |
|---|---:|---:|---|---|
| Final capacity | $18,944,129 | $18,032,549 | > $50M | FAIL |
| oos_min_capacity | $11,040,228 | $8,416,534 | > $25M | FAIL |
| Capacity trend min/median | 0.790 | 0.347 | > 0.5 | PASS (basket) / FAIL (book) |

**Full-panel detail:** binding asset XLB, ADV notional $421,005,695, price $45.73; impact capacity $18,945,256; participation capacity $378,905,126; cost-adjusted capacity $18,944,129; estimable = true. **Impact binds** (impact ≪ participation).

**Participation-rate sweep (5/10/15/20%):** capacity flat at $18,944,129 across all levels, binding asset XLB, ADV $421,005,695 — the capacity does not increase as participation is relaxed, consistent with impact binding at every level (regression guard holds: monotonic non-increasing).

---

## 4. Pre-registered criteria check

| # | Criterion (pre-registered) | Result |
|---|---|---|
| 1 | Final basket capacity > $50M | FAIL ($18.94M) |
| 2 | oos_min basket capacity > $25M | FAIL ($11.04M) |
| 3 | Basket trend min/median > 0.5 | PASS (0.790) |
| 4 | Book final capacity > $50M | FAIL ($18.03M) |
| 5 | Book oos_min capacity > $25M | FAIL ($8.42M) |

---

## 5. Cross-class context (capacity evidence base, all impact-bound)

| Strategy × Panel | Final basket | oos_min basket | Binding asset | Binds |
|---|---:|---:|---|---|
| TSMOM × commodity_real | $151,401 | $79,684 | DBA | impact |
| TSMOM × futures_real | $12,033,165 | $2,604,370 | SI | impact |
| CSMOM × futures_real | $12,033,165 | $2,604,370 | SI | impact |
| **CSMOM × sector_etf** | **$18,944,129** | **$11,040,228** | **XLB** | **impact** |

Capacity scales with panel liquidity/asset class (sector ETFs ≫ futures > commodity), but all four combinations remain below the $50M final / $25M oos_min thresholds, and **all four are impact-bound rather than participation-bound**. The universal binding constraint is the impact model (0.1 coefficient, 5 bps max impact), not the constituents' raw liquidity (e.g., XLB ADV $421M still yields only ~$19M impact capacity).

---

## 6. Methodology notes / honesty disclosure

- The walk-forward uses the full 9-asset panel and true cross-sectional momentum. During the run, the engine's per-asset PIT screening loop (`walk_forward.py:917-919`) warns "CrossSectionalMomentum used with single-asset data; falling back to rolling quantile momentum" — that warning is a per-asset diagnostic probe, **not** the walk-forward signal (verified: the WF runs on the full dict). The script suppresses only that known-benign message.
- OOS total return is +11.49% while Sharpe is −0.228 (positive cumulative return on a volatile path); both are reported. Neither implies a profitable strategy.
- Determinism: two full runs (before/after an extraction-key fix that did not touch the capacity logic) produced identical capacity numbers ($18.94M final / $11.04M min / trend 0.790).
- No engine code, fixture, threshold, pin, CLI default, or the locked audit/prior capacity results were modified.

---

## 7. What was not done / next

- No held-out carve-out (`QUANT_ALLOW_HELDOUT` unset); full committed history.
- No V65; falsification chain remains 65/65 NOT SUPPORTED (this is a capacity measurement, not a V-number).
- Not a profitability or production-readiness test.

**Data-blocker recorded (not a task to re-run):** the session-300 suggestion "carry-strategy capacity on `futures_real`" is NOT cleanly executable — `load_data` does not add `annualized_carry` and no committed panel carries it; `CarryStrategy` would fall back to a 12-month price-momentum proxy (`strategy_builder.py:3043`), which conflates carry with momentum. A "carry" test using that fallback would be methodologically invalid, so it was not run.

**Next precise task (pre-register before measuring):** impact-model sensitivity for CSMOM capacity on `sector_etf` — vary the impact coefficient and/or max-impact over pre-registered plausible values (locked before measurement) and test whether the impact-binding / NOT SUPPORTED conclusion is robust to impact-model tightness, or whether $18.9M is an artifact of the tight 0.1/5bps parameters. The sector_etf result shows capacity is impact-bound despite $421M XLB ADV, so separating "illiquid" from "impact-model-tight" is the key open methodological question. Do not change the locked grid/thresholds/CLI defaults; do not extend the 65/65 chain; real data only; no commits unless explicitly asked.