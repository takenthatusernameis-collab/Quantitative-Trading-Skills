# Handoff — Session 305: capacity frontier reporting convention integrated

**Date:** 2026-12-19
**Status:** The previous session's assigned task (integrate the capacity frontier into the reporting convention for future capacity experiments) is complete. No locked result, threshold, pin, fixture, CLI default, source JSON, or 64/64 chain artifact was changed. The derived threshold-sensitivity artifact was regenerated with additive reporting fields only; its matrix and summary core are equal to the prior values. No commit made (per standing constraint). Working tree has 7 modified tracked files plus this handoff.

---

## What changed

- `skills/quantitative-backtesting/scripts/reporting.py`
  - Added `_impact_grid_range_problems(result)` and strengthened `validate_capacity_reporting_convention` so element (c) requires a machine-readable `impact_grid_range` block that is either embedded (`used_in_measurement: true` with min/max/arm labels) or an explicitly labeled prior-context cross-reference (`used_in_measurement: false` plus `prior_context.source_path` and `prior_context.source_sha256`). Bare min/max blocks and inverted ranges (min > max) are rejected. The old leniency (`measured.impact_capacity` or any `arms` list) was removed.
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py`
  - Imports `compute_capacity_frontier` and `validate_capacity_reporting_convention` from `scripts/reporting.py`.
  - Adds `_measured_dict`, `_cross_check_helper`, and `_impact_grid_range_prior_context`.
  - The example computes the frontier with the shared helper and aborts (exit 2, no output) if the helper's continuous bounds or per-criterion flip thresholds disagree with its own matrix derivation, if the impact-binding flag/binding asset/trend criterion disagree, or if the A5 capacity is not within the source impact grid.
  - Adds `summary.impact_grid_range`: `used_in_measurement=false`, min/max capacity and arms (A7 $4,736,032.17 / A3 $75,776,514.65, 9 arms, A5 $18,944,128.66), and a `prior_context` with the source path and SHA-256. The block is context only; the 25-combo matrix and classification still use only the locked A5 aggregates.
  - Runs the validator on the assembled artifact before writing and records `reporting.cross_check` (including `validator_missing: []`).
  - Prints the prior-context block and the helper/validator cross-check in its report.
- `results/sector_etf_csmom_capacity_threshold_sensitivity.json`
  - Regenerated with the additive `reporting` and `summary.impact_grid_range` blocks. `matrix` (25 rows), `summary` core (counts, locked combo, pass counts, flip thresholds, frontier, classification), `source`, and `fixed_parameters` are unchanged; the source SHA-256 remains `54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`.
- `skills/quantitative-backtesting/tests/test_capacity_frontier_reporting.py`
  - Added `test_committed_threshold_sensitivity_artifact_passes_convention`, `test_committed_impact_grid_range_is_labeled_prior_context`, `test_validator_flags_unlabeled_impact_grid_range`, `test_validator_flags_inverted_impact_grid_range`, and `test_example_and_shared_helper_agree`.
  - Updated `test_validator_accepts_well_formed_result` to use `used_in_measurement: true` for the synthetic embedded case.
- `skills/quantitative-backtesting/references/capacity_frontier_reporting.md` and `skills/quantitative-backtesting/results_capacity/CAPACITY_FRONTIER_REPORTING_CONVENTION.md`
  - Document the machine-readable impact-grid block, the embedded-vs-prior-context labeling rule, the validator rejection of bare/inverted blocks, the example's helper cross-check and pre-write validation, and updated worked examples with the actual block and `[]` validation result.
- `CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY_OUTCOME.md`
  - Added the integration section, verification evidence, and the next task (joint impact-grid × threshold mapping).

---

## What was actually verified (evidence)

- **Focused tests:** `test_capacity_frontier_reporting.py` + `test_sector_etf_capacity_threshold_sensitivity.py` → **15 passed in 0.80s**.
- **Broader slice:** `test_reporting.py` + `test_falsification_chain_inventory_regression.py` → **67 passed, 11 skipped in 0.36s**.
- **Validator on the regenerated artifact:** `validate_capacity_reporting_convention(result) == []`. The pre-integration artifact failed with exactly `['impact-grid range of the capacity level']`; the strengthened validator was the cause of that failure and is now satisfied by the labeled block.
- **Determinism / no matrix drift:** the regenerated `matrix` (25 rows) and the summary core are equal to the prior committed values (checked programmatically); the source SHA-256 is unchanged.
- **Helper agreement:** the example's continuous bounds (`$18,032,549.172236253` / `$8,416,533.858681679`) and all five per-criterion flip thresholds equal the shared helper's values; `reporting.cross_check` records all four match booleans true and `validator_missing: []`.
- **Impact-grid block:** min `$4,736,032.165849797` (A7), max `$75,776,514.65359676` (A3), `arm_count=9`, A5 `$18,944,128.66339919`, `used_in_measurement=false`, prior context source path/SHA-256 matching the source artifact.
- **Negative tests:** an unlabeled min/max block and an inverted min>max block are both flagged by the strengthened validator; the committed artifact passes.
- **Syntax:** `py_compile` passes for `reporting.py`, the example, and the test file.
- **Abort paths:** the A5 baseline guard, helper disagreement, and validator failure all abort before writing; the tampered-A5 test (exit 2, no output) still passes.

**Classification unchanged:** `threshold-sensitive at A5: the binary verdict flips to SUPPORTED under at least one pre-registered threshold combo`. Locked `$50M/$25M` remains NOT SUPPORTED (4/5 criteria failed; only the fixed trend criterion passes). This is a threshold-sensitivity result, not a SUPPORTED strategy evaluation, not profitability, and not independent out-of-sample evidence.

---

## What remains unresolved / next task

**One precise next task:** **Joint impact-grid × threshold frontier mapping on the committed session-302 A1–A9 aggregates** (pre-register before computing; no backtest re-run).

- Inputs: `results/sector_etf_csmom_capacity_impact_sensitivity.json`, arms A1–A9, each with `capacity_analysis.final_capacity`, `final_capacity_book`, `oos_min_capacity`, `oos_min_capacity_book`, `capacity_trend.min_to_median_ratio`, and `full_panel_capacity_detail` (binding asset / impact vs participation).
- Design: reuse the same five criteria and the same locked `$50M/$25M` base; sweep the 5×5 threshold grid from the session-304 pre-registration across all 9 arms → 9×25 = 225 combos. Report the joint SUPPORTED set, the threshold frontier within each arm, the impact frontier within each threshold combo, and which dimension drives each verdict change. Include a machine-readable `impact_grid_range` (embedded this time, with per-arm values) and a labeled per-arm matrix; use the shared helper/validator and abort on disagreement.
- Pre-registration must lock the matrix shape, criteria, classification rule, the no-re-run constraint, and the distinction between a threshold-sensitivity pass and a SUPPORTED strategy evaluation before any computation. Do not change locked results, thresholds, pins, fixtures, or the 64/64 chain; no V65; no commits unless asked.
- Why this next: it directly follows the 1/25 threshold-sensitive result and separates threshold-driven from impact-driven verdicts across the full measured grid, without a new backtest.

**Other known pending item (separate, not a substitute):** the seven stale TSMOM documentation files from session 287's follow-up still carry pre-normalization figures and `[STALE]` markers. Use the current normalized 18-directory table in `HANDOFF_SESSION_287.md` (c=1 baseline: +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26). Do not bulk-regenerate.

**Chronology caveat for any follow-up:** `index_etf_real` and `largecap_single_name_real` document a 2024-01-01..2025-12-31 held-out period; the other four classes do not. Any held-out-excluded variant needs a new pre-registration and a uniform window; do not present it as a replication of locked results.

---

## Approaches already failed / do not repeat

- Do not re-run the session-301 or session-302 backtests and call this new evidence; the capacity measurements are deterministic and already recorded.
- Do not vary the impact model in the threshold diagnostic; that is session 302's dimension. A joint impact × threshold experiment is a new pre-registered diagnostic, not a loosening of this one.
- Do not loosen the locked `$50M/$25M` cutoffs or relabel the `$10M/$5M` pass as a SUPPORTED strategy evaluation; it is a threshold-sensitivity result.
- Do not edit the source JSON, its A5 arm, the locked audit, or the 64/64 chain.
- Do not treat the threshold sensitivity as independent out-of-sample evidence; it is a re-application of cutoffs to prior aggregates.
- Do not commit unless explicitly asked.
- Do not repeat the broad coverage-suite run expecting a quick result; it is pre-existing slow. Use the focused tests for fast verification.

## One precise next task (restated)

**Joint impact-grid × threshold frontier mapping on the committed session-302 A1–A9 aggregates**, pre-registered before computation, using the shared helper/validator and the constraints above. If the next agent prefers a different bounded task, it should first inspect this handoff and the regenerated artifact rather than re-running the identical threshold matrix.

(End of file)