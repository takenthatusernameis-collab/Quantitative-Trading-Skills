# Handoff — Session 300: Futures Cross-Sectional Momentum Capacity Hypothesis Test Complete

**Status:** The pre-registered falsifiable hypothesis test for CSMOM strategy capacity on the committed `futures_real` panel (17 liquid futures contracts) has been executed and the result saved to `results/futures_csmom_capacity_hypothesis.json`. Verdict: **NOT SUPPORTED** (5 of 5 criteria failed). This extends the capacity/liquidity strand to a new strategy class (cross-sectional momentum) on the same panel used by sessions 298/299 (TSMOM).

---

## What changed

- **New pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_FUTURES_CSMOM_CAPACITY.md` — grid, criteria, cost model, walk-forward window, and capacity parameters locked BEFORE any measurement.
- **New hypothesis test script:** `skills/quantitative-backtesting/examples/futures_csmom_capacity_hypothesis.py` — CSMOM walk-forward + per-period capacity estimation + participation-rate sensitivity sweep on `futures_real`, following the futures TSMOM capacity pattern (session 299).
- **New result artifact:** `results/futures_csmom_capacity_hypothesis.json`.
- Working tree: 3 new untracked files, **nothing existing modified**; no commit made (per constraint, no commits unless explicitly asked).

---

## What was actually verified (evidence)

- PIT passed (no point-in-time violations), 7 walk-forward periods, train 12 / test 12 / step 12 months.
- OOS Sharpe = -1.83 (negative).
- Binding asset: **SI** (Silver), ADV notional ~$141.6M — the same binding asset as the TSMOM futures test; market-impact model (5 bps max, 0.1 coefficient) binds before the participation-rate cap.

| Criterion | Threshold | Observed | Pass/Fail |
|---|---|---|---|
| 1. Final capacity (basket) > $50M | $50,000,000 | $12,033,165 | **FAIL** |
| 2. oos_min_capacity (basket) > $25M | $25,000,000 | $2,604,370 | **FAIL** |
| 3. Capacity trend min/median > 0.5 | 0.5 | 0.180 | **FAIL** |
| 4. Book-based capacity final > $50M | $50,000,000 | $39,933 | **FAIL** |
| 5. Book-based oos_min_capacity > $25M | $25,000,000 | $0.04 | **FAIL** |

- Participation-rate sweep (5%/10%/15%/20%): capacity unchanged at all levels (impact constraint binds) — regression guard holds, monotonic.
- **Methodological finding:** CSMOM book-based capacity ($39.9K final) is far below its basket-based capacity ($12.0M), showing the strategy's actual per-asset turnover is far more impact-constrained than the equal-weight basket assumption. Measurement only; no profitability claim.
- No profitability claim; verdict NOT SUPPORTED, consistent with the 64/64 NOT SUPPORTED falsification chain (V1–V64). The futures CSMOM capacity test and the later sector ETF capacity tests are separate pre-registered strands, not V65, and do not extend the numbered chain.

---

## What remains unresolved

- None for this strand. Falsification tally unchanged (no V65); this CSMOM result is a separate capacity strand, not an addition to the numbered falsification chain.
- Cross-cutting (prior handoffs, not part of this strand): resolution_floor HEAD recapture DIVERGED, cause undeterminable in-repo (Oct-era commits not in repo history) — blocked.

---

## Approaches already failed / avoided (do not repeat)

- N/A (this task succeeded on first run).
- Did NOT relax thresholds, change the impact model, or change CLI defaults (would require a fresh pre-registration).
- Did NOT touch existing fixtures, pins, or validation.

---

## One precise next task

Extend capacity coverage to a new strategy class on a committed real panel, following the pre-registration → measurement → outcome pattern. Suggested directions:

- **Carry-strategy capacity on `futures_real`** (new strategy class, same panel) — requires a fresh pre-registration locking the carry signal grid, cost model, and capacity criteria before measurement.
- **Cross-sectional momentum on `sector_etf` / `index_etf_real` / `largecap_single_name_real`** (same CSMOM class, different panel) — note `fx_real` is excluded (zero volume, no impact-based capacity).

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; no validation weakening, no `panel_warmup` flip, no threshold/pin/fixture/CLI-default changes; real data only; no commits unless explicitly asked; contract multipliers required for any futures capacity test.
