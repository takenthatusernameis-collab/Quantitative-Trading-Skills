# Handoff — Session 307: capacity reporting convention extended to multi-arm artifacts

**Date:** 2026-12-19
**Status:** The task assigned in `HANDOFF_SESSION_306.md` (extend `validate_capacity_reporting_convention` so every capacity artifact — single-arm and multi-arm — reports point estimates at locked thresholds, the threshold frontier, and the impact-grid range) is complete. No locked result, threshold, pin, fixture, CLI default, source JSON, or 64/64 chain artifact was changed. No commit made (standing constraint). Working tree has 2 modified tracked files plus this handoff.

## What changed

- `skills/quantitative-backtesting/scripts/reporting.py`
  - Added `_capacity_report_scopes(result)`: returns one scope for single-arm artifacts (from `summary`/`measured`/`measured_a5`) or one scope per arm for multi-arm artifacts (each arm read from its own `measured`/`summary`, so a missing element is attributed to that arm instead of being masked by a complete neighbour arm). Single-arm keeps the legacy fallback to top-level `per_criterion_flip_thresholds`.
  - Extended `validate_capacity_reporting_convention` to iterate scopes and require, per scope: (a) point estimates `final_capacity`, `final_capacity_book`, `oos_min_capacity`, `oos_min_capacity_book` plus a `locked_combo` verdict block; (b) threshold frontier (`continuous_frontier.t_final_max_exclusive`/`t_oos_min_max_exclusive` or per-criterion flip thresholds); (c) impact-grid range via the existing `_impact_grid_range_problems(result)` (embedded `used_in_measurement=true` block or explicitly labeled `prior_context` with source path/sha256). Multi-arm artifacts also require the top-level impact-grid block.
- `skills/quantitative-backtesting/tests/test_capacity_frontier_reporting.py`
  - Added `test_committed_joint_impact_threshold_artifact_passes_convention` (the committed 9-arm joint artifact now passes with `[]` missing).
  - Added `test_validator_flags_multi_arm_missing_point_estimate`, `test_validator_flags_multi_arm_missing_locked_combo`, `test_validator_flags_multi_arm_missing_frontier` (each flags `arms[1] (A2)` and leaves `arms[0] (A1)` clean).
  - Added `test_validator_flags_multi_arm_missing_impact_grid_range` (multi-arm without top-level block flagged).
  - Added `test_validator_accepts_single_arm_with_top_level_flip_thresholds` (regression guard: single-arm frontier stand-in still accepted, preserving pre-refactor behaviour).

## What was actually verified (evidence)

- **Focused capacity slice:** `test_capacity_frontier_reporting.py` + `test_sector_etf_capacity_joint_impact_threshold.py` + `test_sector_etf_capacity_threshold_sensitivity.py` → **31 passed** (previously 25 passed + new multi-arm tests). The committed joint artifact passes `validate_capacity_reporting_convention(...) == []`.
- **Broader slice:** `test_reporting.py` + `test_falsification_chain_inventory_regression.py` → **67 passed, 11 skipped** (baseline unchanged from session 306).
- **Direct validator check:** committed `results/sector_etf_csmom_capacity_threshold_sensitivity.json` → `[]`; committed `results/sector_etf_csmom_capacity_joint_impact_threshold.json` → `[]` (was 6 missing before the change).
- **No matrix/result drift:** neither committed JSON was modified; `git diff --check` clean; `py_compile` passes for both edited files.
- Existing single-arm error messages preserved as substrings (`"final_capacity"`, `"frontier"`, `"impact-grid"`), so prior negative tests still pass.

## What remains unresolved

1. **`resolution_floor/` HEAD recapture divergence — root cause unknown.** Per `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` and `results/resolution_floor_HEAD_20261218/OUTCOME.md` + `comparison_HEAD_vs_October.md`: HEAD recaptures exist but diverge from the committed October captures (cost sweep 0/162 passing, WF window sweep 0/5 passing; bound flips observed, e.g. min_detectable_sharpe committed 2.3713 → recaptured 1.9649; capture-output schema itself changed between October and HEAD). The October capture script commits (`42e7ebda`, `6415fba`) are **not in this repo's history**, so the framework diff cannot be inspected in-repo. Likely causes: dependency drift (Oct: python 3.12.3/numpy 2.5.4/pandas 3.1.0 vs HEAD: python 3.14.4/numpy 2.5.5/pandas 3.1.2) vs framework logic change in `walk_forward.py`/`measure_resolution_vs_sample_size.py`. Committed `results/resolution_floor/` originals untouched; no regeneration decision made yet.
2. **Seven stale TSMOM documentation files** still carry pre-normalization figures and `[STALE]` markers; use the normalized 18-directory table in `HANDOFF_SESSION_287.md` (c=1 baseline: +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26). Do not bulk-regenerate.

## Approaches already failed / do not repeat

- Do not re-run session-301/302 backtests or re-measure to "confirm" the joint artifact; it is deterministic and already recorded.
- Do not weaken the validator (e.g., drop the per-arm attribution or the top-level impact-grid requirement for multi-arm artifacts).
- Do not edit locked results (`results/sector_etf_csmom_capacity_*`, `results/cross_asset_borrow_cost_realism.json`, `results/resolution_floor/`) or add a V-number / re-open the 64/64 falsification tally.
- Do not run held-out evaluation (`QUANT_ALLOW_HELDOUT` unset); no profitability claims; real/committed fixtures only.
- The resolution_floor investigation cannot be completed in this session: `scipy` is not installed (measurement imports `scipy.special.logsumexp`), and the October capture code is unavailable in-repo.

## One precise next task

**Investigate the `resolution_floor/` HEAD recapture divergence root cause and decide whether the committed October artifacts remain the reference.**

Prerequisite (blocker in this session): provision a python environment with `scipy` matching the HEAD capture environment (python 3.14.4 / numpy 2.5.5 / pandas 3.1.2; HEAD capture OUTCOME records it). Then:

1. **Determinism check first:** re-run both HEAD captures twice (`cost_sweep_2500_5000_10000.json` and `wf_window_sweep_real_504.json`, same locked commands from `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`, `env -u QUANT_ALLOW_HELDOUT`, offline/committed fixtures only) to `/tmp/...` and confirm byte-identical output excluding timing fields (`measured_at_utc`, environment block) — if not deterministic, stop and report the nondeterminism source.
2. **Root-cause inspection:** read `skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py` and `walk_forward.py` resolution computation paths for version-sensitive behaviour (pandas quantile/nan policy, `pct_change` head drop, groupby/rolling, float reduction order). Report any code-level explanation; note that the October script commits are not in-repo, so a true framework diff is impossible without that code.
3. **Decision rule (pre-registration §9.4):** if pinned-environment recaptures reproduce the October captures → dependency drift confirmed; HEAD captures stand as the current measurement, committed October originals remain historical reference, no regeneration. If not reproducible even pinned → framework logic change suspected (old code unavailable); record the limitation, do not change any committed artifact or threshold/plausibility bound/criterion, and hand off with the evidence.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; do not modify or overwrite `results/resolution_floor/`; do not change thresholds, plausibility bounds, pass/fail criteria, pins, fixtures, or CLI defaults; falsification tally stays 64/64; no V65; no commits unless explicitly asked; all focused capacity + broader reporting regression slices must stay green.

(End of file)
