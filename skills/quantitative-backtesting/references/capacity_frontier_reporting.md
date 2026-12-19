# Capacity Frontier Reporting Convention

This document specifies the reporting convention that every capacity pre-registration
and every capacity results artifact in this skill should follow, so that a binary
`SUPPORTED / NOT SUPPORTED` verdict is never the only capacity claim.

## Why

A capacity verdict is a statement about the decision thresholds applied to a
measured capacity level, not a capacity estimate and not a strategy verdict.
Session 302 showed the measured level moves with the impact model
($4,736,032–$75,776,515 across A1–A9 on `sector_etf`), and session 304 showed
the binary verdict flips with the decision thresholds (1 of 25 threshold combos
SUPPORTED at A5; locked $50M/$25M NOT SUPPORTED). Reporting only the binary
therefore conflates three distinct things: the measured level, the threshold
choice, and the impact-model assumption. This convention separates them.

## Required elements

Every capacity results artifact must report:

### (a) Point estimates at locked thresholds

The measured capacity point estimates and the locked verdict block:

- `final_capacity` — basket-based final capacity.
- `final_capacity_book` — book-based final capacity.
- `oos_min_capacity` — worst out-of-sample (basket) capacity.
- `oos_min_capacity_book` — worst OOS book capacity.
- `capacity_trend.min_to_median_ratio` (or `trend_min_to_median_ratio`).
- `locked_combo` (or `locked_pair`): the locked threshold pair plus its `verdict`
  and `failed_criteria`.
- The binding asset and whether impact vs. participation binds
  (`impact_capacity`, `participation_capacity`, `binding_asset`).

Comparisons use strict `>` against the locked thresholds.

### (b) Threshold frontier at which the verdict would flip

The continuous frontier and grid rule:

- `binding_final = min(final_capacity, final_capacity_book)`;
  `binding_oos = min(oos_min_capacity, oos_min_capacity_book)`.
- Continuous frontier (strict inequalities):
  `T_final < binding_final` and `T_oos_min < binding_oos`; the trend criterion is
  independent of thresholds.
- Per-criterion flip thresholds: the measured value at which each strict `>`
  criterion flips (trend never flips; it is fixed).
- Grid frontier: the subset of the pre-registered threshold grid satisfying the
  strict inequalities (may be empty, a single point, or a region).

### (c) Impact-grid range of the capacity level

The range of the measured capacity level across the pre-registered impact-model
grid (or an explicit `impact_grid_range` block with `min_capacity`, `max_capacity`,
`min_arm`, `max_arm`), so readers can see how much the verdict depends on the
impact-model assumption versus the threshold choice. If the impact-grid range is
not embedded in the artifact, it must be cross-referenced to a specific prior
session/artifact (clearly labeled as prior context, not part of this measurement).

The artifact must carry a machine-readable `impact_grid_range` block (or an
equivalent `impact_grid_range_summary`) with `min_capacity`, `max_capacity`,
`min_arm`, `max_arm` (and, for the range itself, `arm_count` or an `arms` list).
The block must state whether it is embedded in the current measurement
(`used_in_measurement: true`) or a labeled prior-context cross-reference
(`used_in_measurement: false` plus `prior_context.source_path` and
`prior_context.source_sha256`). A bare min/max block that does not say which it
is does not satisfy the convention: a reader must be able to distinguish a new
measurement from a cited prior one. `validate_capacity_reporting_convention`
enforces this.

### Pre-registration checklist

Before locking a capacity pre-registration, confirm the results artifact will
contain:

1. (a) the four capacity point estimates, the trend ratio, the locked
   thresholds/verdict/failed criteria/margins, and the binding asset with
   impact-vs-participation detail.
2. (b) the derivation rule, the continuous frontier, the grid frontier, and
   per-criterion flip thresholds.
3. (c) the machine-readable impact-grid range block, either embedded or an
   explicitly labeled prior-context cross-reference.
4. The reporting helper/validator name and the cross-check status in the results
   artifact.

This is a checklist, not a substitute for the pre-registration's own locked
criteria.

## Shared reporting helper

`skills/quantitative-backtesting/scripts/reporting.py` provides:

- `compute_capacity_frontier(measured, trend_threshold=0.5)` — pure helper that,
  given a `measured` dict with the point estimates, returns `binding`,
  `continuous_frontier`, `grid_rule`, `per_criterion_flip_thresholds`,
  `impact_binding`, `binding_asset`, and `trend_criterion`. Missing capacities
  are reported as `None` (never treated as a pass).
- `validate_capacity_reporting_convention(result) -> list[str]` — structural
  validator returning missing/absent field descriptions; empty list means the
  artifact satisfies the convention. It checks the three elements above and,
  for (c), requires an `impact_grid_range` block that is either
  `used_in_measurement: true` or a labeled `prior_context` with source path and
  SHA-256. A bare min/max block is rejected.

Both are regression-tested by
`skills/quantitative-backtesting/tests/test_capacity_frontier_reporting.py`.

The A5 threshold-sensitivity example imports both helpers from `reporting.py`.
It computes the frontier with `compute_capacity_frontier` and cross-checks the
helper's continuous bounds and per-criterion flip thresholds against its own
matrix derivation; it aborts without writing output if they disagree. It also
runs `validate_capacity_reporting_convention` on the assembled artifact and
refuses to write it if the convention is not satisfied. The artifact's
`reporting.cross_check` records the cross-check results and the validator's
missing list, and `summary.impact_grid_range` carries the labeled prior-context
block.

## Honest-reporting rules

- A binary `SUPPORTED / NOT SUPPORTED` label is never the only capacity claim;
  always report (a), (b), and (c) alongside it.
- A `SUPPORTED` result under a loosened threshold is a threshold-sensitivity
  statement about cutoffs, not a SUPPORTED strategy evaluation, not profitability,
  not robustness, not production readiness. Capacity is not return.
- Do not change locked results, thresholds, pins, fixtures, CLI defaults, or the
  64/64 falsification chain to move a verdict; do not add a V-number for a
  capacity measurement.
- If the impact-grid range is cross-referenced rather than embedded, state that
  explicitly and label the source as prior context.
- No profitability claim; committed real fixtures only; `QUANT_ALLOW_HELDOUT`
  unset; no held-out evaluation unless separately pre-registered.

## Worked example: `sector_etf` CSMOM A5 (session 304 threshold sensitivity)

Artifact: `results/sector_etf_csmom_capacity_threshold_sensitivity.json`
(Pre-registration: `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY.md`).

- (a) Point estimates at locked thresholds ($50M final / $25M oos_min): final
  basket $18,944,129; book final $18,032,549; oos_min basket $11,040,228; book
  oos_min $8,416,534; trend 0.790; binding asset XLB; impact binds
  ($18,945,256 < $378,905,126). Locked verdict: NOT SUPPORTED, 4/5 criteria
  failed (trend passes).
- (b) Threshold frontier: continuous `T_final < $18,032,549.17` and
  `T_oos_min < $8,416,533.86` (book-based aggregates bind); grid frontier is the
  single point `($10M, $5M)`; 1 of 25 combos SUPPORTED, 24 NOT SUPPORTED.
- (c) Impact-grid range: the artifact carries a labeled prior-context
  `summary.impact_grid_range` block: min $4,736,032.17 (A7), max
  $75,776,514.65 (A3), 9 arms, A5 $18,944,128.66, with
  `used_in_measurement=false` and `prior_context` pointing to
  `results/sector_etf_csmom_capacity_impact_sensitivity.json` and its SHA-256.
  It is not used in the 25-combo matrix. The artifact passes
  `validate_capacity_reporting_convention` with an empty missing list; the
  example aborts if the shared helper disagrees with its derivation or if the
  validator reports anything missing.

Classification: threshold-sensitive at A5 — the binary verdict flips to SUPPORTED
under at least one pre-registered threshold combo while impact remains binding;
the locked NOT SUPPORTED is a statement about the $50M/$25M cutoffs relative to
the measured book-based capacities, not a capacity estimate.

## Constraints preserved

`QUANT_ALLOW_HELDOUT` unset; offline/committed real fixtures only; no live
network; no synthetic data; no carry proxy; no V65; no validation weakening; no
`panel_warmup=True`; no threshold/pin/fixture/CLI-default moves on locked grids;
real data only for evaluations; no profitability claim; no commits unless
explicitly asked.
