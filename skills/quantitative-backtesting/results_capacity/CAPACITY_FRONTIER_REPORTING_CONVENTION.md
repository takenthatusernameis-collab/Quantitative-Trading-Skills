# Capacity Frontier Reporting Convention

**Purpose**: Ensure a capacity result is never reduced to a single binary `SUPPORTED` / `NOT SUPPORTED` label. A binary verdict is a function of the decision thresholds applied to a fixed capacity measurement; it is not, by itself, a capacity estimate, a profitability claim, or a production-readiness statement. Every capacity pre-registration and every capacity results artifact must therefore report three things: (a) the point estimates at the locked thresholds, (b) the threshold frontier at which the verdict would flip, and (c) the impact-grid range of the capacity level.

**Status**: Decided convention. Applies to new capacity pre-registrations and results artifacts. Does not modify locked results, thresholds, pins, fixtures, CLI defaults, or the 64/64 falsification chain. Does not add a V-number.

---

## 1. Required elements

Every capacity result must contain all three of the following.

### (a) Point estimates at the locked thresholds

Report the raw capacity measurements and the verdict at the locked (pre-registered) decision thresholds, including margins. Minimum fields:

| Field | Meaning |
|---|---|
| `final_capacity` | Basket-based final capacity estimate (notional) |
| `final_capacity_book` | Book-based final capacity estimate (notional) |
| `oos_min_capacity` | Worst out-of-sample capacity across walk-forward periods/folds |
| `oos_min_capacity_book` | Worst out-of-sample book-based capacity |
| `capacity_trend.min_to_median_ratio` | Degradation ratio inside the window |
| `t_final`, `t_oos_min` | The locked decision thresholds |
| `verdict` | `SUPPORTED` only if all criteria pass at the locked thresholds; otherwise `NOT SUPPORTED` |
| `failed_criteria`, `margins` | Which criteria failed and by how much at the locked thresholds |

Comparisons use strict `>` (e.g. `final_capacity > t_final`). Capacity is `None` (not zero) when impact is disabled or ADV is not estimable; a `None` capacity is never treated as a pass.

### (b) Threshold frontier at which the verdict would flip

Report the frontier separating SUPPORTED from NOT SUPPORTED, in both continuous and grid form.

**Continuous frontier (derivation rule):** with strict `>` comparisons and a fixed trend criterion independent of thresholds,
- `T_final < min(final_capacity, final_capacity_book)` and
- `T_oos_min < min(oos_min_capacity, oos_min_capacity_book)`
- trend criterion unchanged by thresholds.

So the continuous frontier is the open box below the two binding aggregates:
- `t_final_max_exclusive = min(final_capacity, final_capacity_book)`
- `t_oos_min_max_exclusive = min(oos_min_capacity, oos_min_capacity_book)`

**Grid frontier:** the subset of the pre-registered threshold grid satisfying the same strict inequalities. Report `max_t_final_supported`, `max_t_oos_min_supported`, `n_supported`, `single_point_frontier` (true when only one grid point is SUPPORTED), and the supported pairs.

**Per-criterion flip thresholds:** for each capacity criterion, the measured value at which the strict `>` flips (e.g. c1 flips at `final_capacity`, c4 flips at `final_capacity_book`). Report these separately from the frontier so a reader can see which aggregate binds.

### (c) Impact-grid range of the capacity level

If capacity was measured across an impact-model sweep (coefficients / max-impact levels), report the observed range of the capacity level across that grid (min and max, with the arm/config at each extreme), so the binary verdict is read against the measurement's sensitivity to the impact-model assumption rather than treated as a single fixed level. Report the binding asset and whether impact binds (`impact_capacity < participation_capacity`) alongside.

Carry this as a machine-readable `impact_grid_range` (or `impact_grid_range_summary`) block with `min_capacity`, `max_capacity`, `min_arm`, `max_arm`, and `arm_count` or an `arms` list. The block must say whether it is embedded in the current measurement (`used_in_measurement: true`) or a labeled prior-context cross-reference (`used_in_measurement: false` plus `prior_context.source_path` and `prior_context.source_sha256`). A bare min/max block that does not say which it is does not satisfy the convention; `validate_capacity_reporting_convention` rejects it.

---

## 2. Honest-reporting rules

- The **flip** is threshold-driven by construction when only thresholds vary; the **location** of the measured capacity is impact-model-driven. State both separately. Do not claim a unique causal attribution from a threshold sensitivity alone.
- A `SUPPORTED` result under any (including loose) threshold is a statement about cutoffs, not about strategy quality, robustness, or profitability. Capacity is not return. No profitability claim.
- The locked verdict is a statement about the locked cutoffs relative to the measured book-based capacities, not a capacity estimate.
- Do not tune the grid, the thresholds, or the classification after seeing results. If the computed frontier disagrees with the derivation rule, treat it as a bug or a source-data mismatch, not a reason to re-baseline.
- Record the source SHA-256 and the validity/baseline guard so a regenerated source invalidates derived artifacts rather than silently re-baselining.
- The impact-grid range must be machine-readable and explicitly labeled as embedded or prior context. `validate_capacity_reporting_convention` enforces this, and the A5 example aborts rather than writing an artifact that fails it; the example also cross-checks the shared helper's frontier/flips against its own derivation and records the result in `reporting.cross_check`.

---

## 3. Worked example — CSMOM `sector_etf` at A5 (session 302 locked configuration)

Source: `results/sector_etf_csmom_capacity_impact_sensitivity.json`, arm **A5** (`impact_coefficient = 0.10`, `max_impact = 0.0005`), binding asset **XLB**, impact-binding (`impact_capacity` $18,945,256.29 < `participation_capacity` $378,905,125.80).

### (a) Point estimates at locked thresholds ($50M final / $25M oos_min)

| Metric | Value |
|---|---|
| final_capacity | $18,944,128.66 |
| final_capacity_book | $18,032,549.17 |
| oos_min_capacity | $11,040,227.83 |
| oos_min_capacity_book | $8,416,533.86 |
| capacity_trend.min_to_median_ratio | 0.79046 (fixed criterion > 0.5 passes) |
| locked `t_final` / `t_oos_min` | $50,000,000 / $25,000,000 |
| locked verdict | **NOT SUPPORTED** (4/5 criteria failed: final, oos_min, book final, book oos_min) |

Only the fixed trend criterion passes at the locked pair.

### (b) Threshold frontier

Binding aggregates: `min(final, book_final) = $18,032,549.17` (book final binds), `min(oos_min, book_oos_min) = $8,416,533.86` (book oos_min binds).

- Continuous frontier (strict): `T_final < $18,032,549.17` and `T_oos_min < $8,416,533.86`
- Per-criterion flip thresholds: c1 $18,944,128.66; c2 $11,040,227.83; c3 never flips (fixed 0.5; measured 0.790); c4 $18,032,549.17; c5 $8,416,533.86
- Grid over `T_final ∈ {10M, 25M, 50M, 100M, 250M}`, `T_oos_min ∈ {5M, 10M, 25M, 50M, 100M}`: **1 SUPPORTED** (`$10M / $5M`), **24 NOT SUPPORTED**; `single_point_frontier = true`; `max_t_final_supported = $10M`, `max_t_oos_min_supported = $5M`.

Interpretation: the locked `NOT SUPPORTED` is threshold-sensitive at A5 — loosening both thresholds below the book-based capacities flips the verdict — but the measured capacity level itself is unchanged and impact-bound.

### (c) Impact-grid range (session 302, A1–A9)

Capacity spans **$4,736,032 (A7) – $75,776,515 (A3)** across the impact grid; A5 sits at $18,944,129. A3 is the only arm above the $50M final-capacity cutoff. So whether A5's locked verdict reads as "tight capacity" depends on the impact-model assumption; the threshold sensitivity isolates only the cutoff dimension.

The committed threshold-sensitivity artifact carries this as a machine-readable `summary.impact_grid_range` block: `used_in_measurement=false`, `prior_context.source_path`/`source_sha256` pointing at the session-302 source, min/max/arms, and A5 capacity. The artifact passes `validate_capacity_reporting_convention` with an empty missing list, and the example refuses to write output if the shared helper disagrees with its derivation or the validator reports anything missing.

---

## 4. Where this applies

New capacity pre-registrations (modeled on `NEXT_DIRECTION_PREREGISTRATION_*.md`) and their result artifacts (`results/*`, `results/sector_etf_csmom_capacity_threshold_sensitivity.json`, etc.) must include sections for (a), (b), and (c). New capacity examples should import `compute_capacity_frontier` and `validate_capacity_reporting_convention` from `skills/quantitative-backtesting/scripts/reporting.py`, cross-check the helper against their own derivation, and refuse to write non-conforming output. Existing session artifacts and historical handoffs are left as-is; this convention is prospective only.

---

## 5. Constraints (unchanged)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation in capacity reports unless a separate pre-registration adopts a uniform held-out window.
- Offline, committed real fixtures only; no live network; no synthetic data; no carry proxy; no fabricated data.
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults on locked grids.
- No V65; this convention does not extend the falsification evaluation chain (64/64 NOT SUPPORTED unchanged).
- No commits unless explicitly asked.
