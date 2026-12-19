# Next Methodological Direction — Pre-Registration: CSMOM Capacity on `sector_etf`, Impact-Model Sensitivity

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Pre-registration for a capacity/liquidity sensitivity experiment (NOT a profitability claim; not a V-number; does not extend the 65/65 falsification chain)
**Parent:** `HANDOFF_SESSION_301.md` (precise next task: pre-register and run an impact-model sensitivity for CSMOM capacity on `sector_etf`)
**Base experiment:** `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_CAPACITY.md` + `results/sector_etf_csmom_capacity_hypothesis.json` (session 301, locked grid, impact_coefficient=0.1, max_impact=5 bps, verdict NOT SUPPORTED, impact binds)
**Chronology:** Grid, criteria, cost model, walk-forward, and the impact-parameter grid are locked HERE before any measurement; nothing is tuned to a result. The base (0.10 / 5 bps) arm is expected to reproduce the session-301 numbers exactly and serves as the internal consistency check.

---

## 0. Why this direction is genuinely distinct

Session 301 established that CSMOM capacity on the committed `sector_etf` panel (9 sector ETFs, XLB…XLY) is **impact-bound, not participation-bound**: binding asset XLB has ADV notional $421.0M, yet impact capacity (~$18.95M) is far below participation capacity (~$378.9M), and the final basket capacity is $18.94M (< $50M threshold) → NOT SUPPORTED.

The open methodological question: is the ~$19M capacity ceiling an artifact of the tight locked impact model (0.1 coefficient, 5 bps max impact), or does the impact-binding / NOT SUPPORTED conclusion hold across a plausible range of impact-model tightness? Sector ETFs are liquid (XLB ADV $421M), so "illiquid constituents" is not the explanation; the impact model is the suspect. This experiment separates "impact-model-tight" from "genuinely low capacity" by varying impact_coefficient and max_impact over a pre-registered grid while holding everything else fixed.

No profitability claim; capacity ≠ returns. Not a V-number; the 65/65 falsification chain is unchanged.

---

## 1. Chosen direction

**Cross-sectional momentum capacity on the committed `sector_etf` real panel** (9 sector ETFs: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY), sensitivity over the impact model.

- **In-scope assets:** `sector_etf/` committed real fixtures only (9 ETFs). No synthetic, no live network, no carry proxy, no fabricated data.
- **Strategy class:** `cross_sectional_momentum`, `lookback ∈ {63, 126, 252}`, `top_quantile = 0.4`, `bottom_quantile = 0.2` (3 combos; identical to session 301).
- **Pricing/cost convention:** `panel_pricing="book"`; 3 bps round-trip base (2 bps commission + 1 bps slippage); borrow 3%/yr on short legs; funding 3%/yr on gross exposure > 1x; borrow cap 5%/yr; funding cap 3%/yr. ETF `multiplier = 1` (volume is shares, close is $/share; `volume * close` is ADV notional; no contract multiplier).
- **Benchmark:** equal-weight buy-and-hold of the 9 sector ETFs over the common OOS window.
- **Walk-forward protocol:** train 12 / test 12 / step 12 months; `panel_warmup=False`; `apply_deflation=True`; `validate_pit=True`; `QUANT_ALLOW_HELDOUT` unset (full committed history; no held-out carve-out).
- **Fixed capacity parameters (all arms):** `max_participation_rate=0.10`, `adv_window=20`, `impact_model="linear"`, `leverage=1.0`, `short_exposure=0.5`, `max_borrow_cost=0.05`, `max_funding_cost=0.03`.

---

## 2. Impact-parameter grid (locked before measurement)

Full factorial over two impact-model dimensions:

| Arm | impact_coefficient | max_impact | max_impact (bps) | Notes |
|-----|-------------------|-----------|------------------|-------|
| A1 | 0.05 | 0.00025 | 2.5 | loose coefficient, tight cap |
| A2 | 0.05 | 0.0005 | 5 | loose coefficient, base cap |
| A3 | 0.05 | 0.0010 | 10 | loose coefficient, loose cap |
| A4 | 0.10 | 0.00025 | 2.5 | base coefficient, tight cap |
| A5 | 0.10 | 0.0005 | 5 | **BASELINE** — reproduces session 301 exactly |
| A6 | 0.10 | 0.0010 | 10 | base coefficient, loose cap |
| A7 | 0.20 | 0.00025 | 2.5 | tight coefficient, tight cap |
| A8 | 0.20 | 0.0005 | 5 | tight coefficient, base cap |
| A9 | 0.20 | 0.0010 | 10 | tight coefficient, loose cap |

9 arms total. Arm A5 (0.10 / 5 bps) is the session-301 locked configuration and must reproduce `results/sector_etf_csmom_capacity_hypothesis.json` exactly (final basket $18,944,129; oos_min $11,040,228; trend 0.790; XLB binding; impact binds). Any deviation in A5 invalidates the grid and must be investigated before interpreting other arms.

Each arm re-runs the full pipeline (walk-forward + per-period capacity estimation + full-panel capacity detail + participation sweep) with that arm's impact parameters, because the engine's book-mode max_impact block scales positions by `(max_impact * ADV) / (equity * impact_coefficient)` (walk_forward.py:3919), so the impact model affects both the backtest positions and the capacity estimate. This is stated explicitly; it is not a separation-of-concerns experiment.

---

## 3. Pre-registered evaluation criteria (robustness of the session-301 conclusion)

Hypothesis under test (robustness): **the impact-binding / NOT SUPPORTED conclusion from session 301 holds across the impact grid** — i.e., no plausible arm in the grid shifts the binding constraint away from impact, and no arm becomes capacity-SUPPORTED.

The hypothesis is **NOT ROBUST** (falsified) if ANY criterion fails; **ROBUST** only if ALL pass. Honest reporting for every arm regardless of outcome. No profitability claim.

| # | Criterion (pre-registered) | Threshold / rule |
|---|----------------------------|------------------|
| 1 | Baseline arm A5 reproduces the session-301 result exactly | final basket capacity == $18,944,129 (within float tolerance); oos_min == $11,040,228; trend min/median == 0.790; binding asset XLB; impact_capacity < participation_capacity |
| 2 | Impact remains the binding constraint at every arm | `impact_capacity < participation_capacity` for all 9 arms (constraint never shifts to participation/liquidity) |
| 3 | NOT SUPPORTED holds at every arm | final basket capacity ≤ $50M for all 9 arms (no arm crosses the $50M threshold) |
| 4 | Worst-OOS capacity stays below $25M at every arm | oos_min basket capacity ≤ $25M for all 9 arms |
| 5 | Monotonicity sanity check | For adjacent arms differing only in impact_coefficient (0.05 → 0.10 → 0.20 at fixed max_impact), capacity is non-increasing as coefficient rises; for adjacent arms differing only in max_impact (2.5 → 5 → 10 bps at fixed coefficient), capacity is non-decreasing as max_impact rises |

Verdict vocabulary: **ROBUST** (all criteria pass — the impact-binding NOT SUPPORTED conclusion is not an artifact of 0.1/5bps) or **NOT ROBUST** (any criterion fails — e.g., a looser impact model pushes capacity above $50M or shifts the binding constraint). ROBUST/NOT ROBUST is about robustness of the capacity conclusion only; it is not a profitability or production-readiness statement.

Regression guard: participation-rate sweep (5/10/15/20%) at each arm must be monotonic non-increasing in capacity as participation is relaxed beyond the binding constraint (same structure as session 301).

---

## 4. Arms / design (locked before measurement)

Nine arms A1–A9 as above. No additional arms, levels, or parameter changes are added after seeing any measurement. The participation sweep (5/10/15/20%) is the only per-arm sensitivity and is locked here. The base walk-forward grid, cost model, and thresholds are identical to session 301 for cross-arm comparability.

---

## 5. Chronology note (honesty disclosure)

This pre-registration is authored before any impact-grid measurement. Arm A5 is adopted from the already-executed session-301 configuration solely as an internal consistency check; the session-301 result and artifact are not modified. No number in this pre-registration is tuned to a measurement.

---

## 6. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data; no carry proxy; no fabricated data.
- No V65; do not extend the falsification evaluation chain (65/65 unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Real data only for evaluations; no profitability/production-readiness claim.
- The locked audit, prior capacity results, and the commodity fixed-selection diagnostic are not modified; this is a separate artifact.
- All regression guards remain green; do not commit unless explicitly asked.

---

## 7. Deliverable

1. This pre-registration (locked before measurement).
2. `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_impact_sensitivity.py` implementing arms A1–A9 exactly as locked here.
3. Result artifact `results/sector_etf_csmom_capacity_impact_sensitivity.json`: per-arm table (impact_coefficient, max_impact, final basket capacity, oos_min basket, trend min/median, binding asset, impact_capacity, participation_capacity, cost_adjusted_capacity, OOS Sharpe, PIT passed, participation sweep) plus the ROBUST/NOT ROBUST verdict and criterion-by-criterion pass/fail.
4. A short outcome note separating what is and is not concluded (capacity vs profitability; robustness vs the specific 0.1/5bps configuration). Prior capacity artifacts remain untouched.
