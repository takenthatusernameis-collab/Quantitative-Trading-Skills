# Pre-Registration: CSMOM Capacity on `sector_etf` — Joint Impact-Grid x Threshold Frontier Mapping (A1-A9)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-19
**Type:** Methodological pre-registration for a descriptive diagnostic (NOT a falsification evaluation; no V-number; does not extend the 64/64 chain)
**Parent:** `HANDOFF_SESSION_305.md` (next task: joint impact-grid × threshold frontier mapping on the committed session-302 A1–A9 aggregates)
**Source measurement:** `results/sector_etf_csmom_capacity_impact_sensitivity.json` (session 302, sha256 `54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`), arms **A1–A9**, the committed impact_coefficient × max_impact grid from session 302.
**Chronology:** This pre-registration is authored before any matrix computation. The grid, criteria, classification rule, deliverables, and the no-re-run constraint are locked here and are not tuned to any result of this diagnostic. The A1–A9 aggregates are prior session-302 measurements, not new measurements; this diagnostic re-applies decision thresholds to them and does not re-run any backtest.

---

## 0. Why this diagnostic exists

Session 301 measured CSMOM capacity on the committed `sector_etf` panel at the locked configuration (arm A5, impact 0.10 / 5 bps) and returned **NOT SUPPORTED (1/5 criteria)** at the locked `$50M / $25M` cutoffs.

Session 302 swept the impact model (A1–A9) and returned **NOT ROBUST**, with final basket capacity spanning **$4,736,032 (A7) to $75,776,515 (A3)** across arms. The level of measured capacity is sensitive to the impact model: A3 (0.05 / 10 bps) clears the $50M final-capacity cutoff; A5 ($18,944,129) does not.

Session 304 (threshold sensitivity at A5 only) then isolated the threshold dimension at A5: of the 5×5 grid, exactly one combo (`$10M / $5M`) is SUPPORTED, so the A5 binary verdict is **threshold-sensitive** at that arm — but it did not show how the verdict moves across the impact grid, nor separate "impact-driven flips" from "threshold-driven flips."

The open question this diagnostic answers, descriptively: across all 9 arms and all 25 threshold combos (225 combos total), where is the binary verdict SUPPORTED, how does the threshold frontier move within each arm, how does the impact frontier move within each threshold combo, and which dimension (impact model vs decision thresholds) drives each verdict change?

Scope limitation, stated up front: this diagnostic varies **only** the two decision thresholds across **fixed, prior** capacity measurements. It does **not** re-estimate capacity, does not test the impact model, and cannot by itself separate "impact-model-tight" from "genuinely low capacity." It measures how the **binary verdict** depends on the two dimensions applied to fixed measurements.

No profitability claim is made. Capacity is not return. A SUPPORTED outcome under any combo is a statement about the cutoffs and the impact configuration, not about strategy quality, robustness, or production readiness. Not a V-number.

---

## 1. Chosen direction

**Joint impact-grid × decision-threshold frontier mapping of the sector_etf CSMOM capacity verdict over the committed A1–A9 arms.**

- **In-scope:** the committed `sector_etf` fixtures (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) as represented by the session-302 A1–A9 arms. No new data, no synthetic data, no live network, no carry proxy.
- **Strategy / engine configuration:** exactly the session-302 configurations as recorded per arm in the source JSON (cross_sectional_momentum, lookback ∈ {63, 126, 252}, top_quantile 0.4, bottom_quantile 0.2, `panel_pricing="book"`, 3 bps round-trip, borrow 3%/yr, funding 3%/yr, 10% max participation, 20-bar ADV, linear impact, leverage 1.0, short exposure 0.5, borrow cap 5%/yr, funding cap 3%/yr, walk-forward train 12 / test 12 / step 12 months, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, `QUANT_ALLOW_HELDOUT` unset). These are fixed inputs copied from the source JSON, not re-measured here.
- **Source of measurements:** `results/sector_etf_csmom_capacity_impact_sensitivity.json`, all 9 arms. Per arm the script reads `capacity_analysis.final_capacity`, `final_capacity_book`, `oos_min_capacity`, `oos_min_capacity_book`, `capacity_trend.min_to_median_ratio`, and `full_panel_capacity_detail` (binding asset, impact_capacity, participation_capacity). It does not re-run the backtest.
- **Threshold grid (locked):** `T_final ∈ {10M, 25M, 50M, 100M, 250M}` and `T_oos_min ∈ {5M, 10M, 25M, 50M, 100M}`, a full 5 × 5 = 25-combo grid per arm, 9 × 25 = 225 combos total. The locked base pair is `T_final = $50M`, `T_oos_min = $25M`. All values are whole-dollar nominal capacity cutoffs; comparisons use strict `>`.
- **Why this grid:** identical to the session-304 A5-only grid so the two diagnostics are directly comparable; the grid is fixed here; no level may be added, removed, or moved after any result.

---

## 2. Pre-registered evaluation criteria (per arm)

The locked base experiment's five criteria are reused with parameterized thresholds, identically for every arm. Criteria 1/2/4/5 use the swept thresholds; criterion 3 is fixed at the locked 0.5 trend ratio. A combo is **SUPPORTED** only if all five criteria pass; otherwise **NOT SUPPORTED**. Honest reporting for every combo. No profitability claim.

| # | Criterion | Rule at combo (T_final, T_oos_min) |
|---|-----------|-----------------------------------|
| 1 | Final basket capacity > T_final | `final_capacity > T_final` |
| 2 | Walk-forward `oos_min_capacity` > T_oos_min | `oos_min_capacity > T_oos_min` |
| 3 | Capacity trend min/median > 0.5 | `capacity_trend.min_to_median_ratio > 0.5` (fixed, not swept) |
| 4 | Book final capacity > T_final | `final_capacity_book > T_final` |
| 5 | Book `oos_min_capacity` > T_oos_min | `oos_min_capacity_book > T_oos_min` |

Reported per combo: the five booleans, the failed criterion names, the verdict, and the margin to the binding capacity (min of basket/book on the relevant side). The locked base pair is reported explicitly per arm alongside the full grid.

**Validity guard (pre-registered, per arm):** each arm must carry finite `final_capacity`, `final_capacity_book`, `oos_min_capacity`, `oos_min_capacity_book`, `capacity_trend.min_to_median_ratio`, and `full_panel_capacity_detail` with `binding_asset` and impact/participation capacities. The source's A5 arm must additionally match the session-301 locked values within a $1 whole-dollar tolerance (`final_capacity` rounds to $18,944,129; `oos_min_capacity` to $11,040,228; trend ratio to 0.790; `binding_asset == "XLB"`; `impact_capacity < participation_capacity`). If any arm fails its guard or A5 fails its baseline guard, the diagnostic aborts rather than silently re-baselining. The source SHA-256 is recorded in the result JSON.

---

## 3. Pre-registered decision criteria (joint)

These govern the **interpretation** of the joint 225-combo matrix, not a new profitability test.

| # | Decision criterion | Pre-registered rule |
|---|-------------------|---------------------|
| J1 | Joint SUPPORTED set | Enumerate every (arm, T_final, T_oos_min) combo that is SUPPORTED; report count and list. |
| J2 | Threshold frontier within each arm | For each arm, report the continuous frontier (`T_final < min(final_capacity, final_capacity_book)`; `T_oos_min < min(oos_min_capacity, oos_min_capacity_book)`) and the grid frontier (max supported T_final / max supported T_oos_min among the 25 grid points), plus the arm's SUPPORTED set. |
| J3 | Impact frontier within each threshold combo | For each of the 25 threshold combos, report which arms are SUPPORTED; derive the impact frontier (the subset of arms at which the verdict flips for that combo), indexed by impact_coefficient and max_impact. |
| J4 | Dimension attribution | For every verdict change between neighboring cells (arm-to-arm at fixed combo, or combo-to-combo within an arm), state whether the move is attributable to the impact dimension (capacity level moves across a threshold) or the threshold dimension (a threshold moves across a fixed capacity). Report the counts: verdict changes driven by impact vs driven by thresholds. |
| J5 | Locked-pair behavior | Report how many arms are NOT SUPPORTED / SUPPORTED at the locked `$50M / $25M` pair, and confirm the locked pair's verdict is unchanged from session 301/304 for A5 (NOT SUPPORTED, 4/5 failed). |

**Classification rule (locked):**
- If the joint SUPPORTED set is non-empty → classify the binary verdict as **threshold- and impact-sensitive over A1–A9**, with the per-arm threshold frontiers and per-combo impact frontiers reported. No arm-level or combo-level SUPPORTED label is a SUPPORTED strategy evaluation.
- If the joint SUPPORTED set is empty → classify the binary verdict as **threshold- and impact-robust within this grid** over A1–A9.
- If any arm fails J2's validity guard (binding constraint not impact, i.e. impact_capacity >= participation_capacity at that arm) → that arm's slice is **invalid/confounded** and excluded from classification with the reason recorded; do not infer from it.

In all cases, the classification is about the binary verdict across the two swept dimensions only. It is not a SUPPORTED/NOT SUPPORTED evaluation of the strategy, not a profitability result, and not a claim that the strategy is production-ready.

---

## 4. Continuous and grid frontier (derivation rule, not the result)

The pre-registration fixes the derivation rule; the script computes the numbers.

- For SUPPORTED at an arm, the binding conditions are `T_final < min(final_capacity, final_capacity_book)` and `T_oos_min < min(oos_min_capacity, oos_min_capacity_book)`, with the trend criterion independent of thresholds. The continuous frontier is therefore the open box below those two minima (strict inequality).
- The grid frontier per arm is the subset of the locked 25 combos satisfying the same strict inequalities. The script reports both, plus per-criterion flip thresholds per arm.
- The script must not tune the grid or the classification after seeing the matrix. If a computed frontier disagrees with the derivation rule's expectation, that is a bug or a source-data mismatch (abort), not a reason to change the grid.
- The shared helper `compute_capacity_frontier` in `skills/quantitative-backtesting/scripts/reporting.py` is the single source of truth for the derivation rule; each arm's example derivation is cross-checked against it and the script aborts on disagreement.

---

## 5. Impact-grid range reporting convention

The result JSON carries a machine-readable `impact_grid_range` block at the top level:

- `used_in_measurement: true` — this diagnostic spans the A1–A9 impact grid, so the range is an embedded measurement, not cited prior context.
- `min_capacity` / `max_capacity` / `min_arm` / `max_arm` over the 9 arms' `final_capacity` values (expected: min $4,736,032.17 at A7, max $75,776,514.65 at A3).
- `arms`: per-arm list of `{arm, final_capacity, impact_coefficient, max_impact, binding_asset}`.
- `impact_binding_per_arm`: per-arm `impact_capacity < participation_capacity` booleans (expected all true, binding asset XLB).

Each arm's slice is additionally validated with `validate_capacity_reporting_convention` (point estimates, locked combo verdict, frontier, embedded per-arm impact-grid block), and the script aborts on any missing convention element.

---

## 6. Chronology / honesty disclosure

- The A1–A9 aggregates are prior measurements from session 302 and are copied, not re-measured. The source SHA-256 is recorded.
- This pre-registration does not modify the locked audit, the session-301 capacity result, the session-302 impact-sensitivity result, the session-304 threshold-sensitivity result, any fixture, threshold pin, CLI default, or the 64/64 chain.
- The joint matrix is a re-analysis of already-measured aggregates. It is not a new backtest and does not create new out-of-sample evidence. Any statement about the capacity level remains conditional on the session-302 impact model per arm.
- No number in this pre-registration is tuned to a result of this diagnostic; the A5 values cited in §0 are prior published measurements.

---

## 7. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data; no carry proxy; no fabricated data.
- No V65; this diagnostic does not extend the falsification evaluation chain (64/64 NOT SUPPORTED unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults on the locked grids.
- Real data only for evaluations; no profitability/production-readiness claim.
- Do not alter `results/sector_etf_csmom_capacity_impact_sensitivity.json` or any of its arms. This is a separate artifact.
- No commits unless explicitly asked.

---

## 8. Deliverables

1. This pre-registration (locked before computation): `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md`.
2. `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_joint_impact_threshold.py` — deterministic script: loads the source JSON, runs the per-arm baseline/validity guards, builds the 25-combo matrix per arm (225 combos), cross-checks each arm's frontier against the shared `compute_capacity_frontier` helper (abort on disagreement), computes per-arm threshold frontiers, per-threshold-combo impact frontiers, dimension-attribution counts, the classification, and an embedded `impact_grid_range` with per-arm values; runs `validate_capacity_reporting_convention` per arm and at top level (abort on missing elements); writes `results/sector_etf_csmom_capacity_joint_impact_threshold.json`. It must not re-run the backtest.
3. `results/sector_etf_csmom_capacity_joint_impact_threshold.json` — full 225-combo matrix (labeled per arm), per-arm summaries, joint summary (SUPPORTED set, per-arm threshold frontiers, per-combo impact frontiers, dimension attribution, locked-pair behavior), source provenance/SHA-256, fixed parameters, classification, embedded impact-grid range, validity-guard status. Deterministic (no wall-clock fields; reruns byte-identical).
4. `CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD_OUTCOME.md` — short outcome note: the joint SUPPORTED set, per-arm threshold frontiers, per-combo impact frontiers, J1–J5 results, classification, limitations, reproduction command, and the next task.
5. A focused regression test in `skills/quantitative-backtesting/tests/` that encodes the derivation rule (25 combos per arm, SUPPORTED set equals grid points strictly below binding minima, locked pair behavior at A5, all arms impact-binding, validator passes on the committed artifact, example and shared helper agree). The test must not assert a specific SUPPORTED count beyond what the locked grid and source values determine.

---

## 9. Approaches already avoided / do not repeat

- Do not re-run the session-301 or session-302 backtests and call this new evidence; the capacity measurements are deterministic and already recorded.
- Do not vary the impact model beyond reading the committed A1–A9 arms; that is session 302's dimension.
- Do not loosen the locked $50M/$25M cutoffs or relabel a loose-threshold/loose-impact pass as a SUPPORTED strategy evaluation; a pass under swept thresholds is a threshold-sensitivity result, not a strategy verdict.
- Do not edit the source JSON or any of its arms.
- Do not treat this as independent out-of-sample evidence; it is a re-application of cutoffs to prior aggregates across two swept dimensions.
- Do not commit unless explicitly asked.

---

## 10. One precise next task after this diagnostic

If the joint mapping completes and the classification is recorded, the next bounded task is to extend the capacity reporting convention (`validate_capacity_reporting_convention` in `skills/quantitative-backtesting/scripts/reporting.py`) so every capacity pre-registration/results artifact reports (a) the point estimates at locked thresholds, (b) the threshold frontier at which the verdict would flip, and (c) the impact-grid range of the capacity level, for multi-arm artifacts as well as single-arm ones. That is a methodology/reporting task, not a new strategy test; it must not change locked results or add a V-number.

(End of file)
