# Held-out training-precondition inventory

## Purpose

Documents the executable invariant backing the docstring premise of
`skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`:
"no SUPPORTED verdict exists in the training window" for the two held-out
families (`dual_momentum`, `zscore_mean_reversion`). The premise is now enforced
by `test_heldout_training_precondition_guard.py` rather than by prose alone.

## Audit method

Scanner: `iter_exact_supported_verdicts(roots)` recursively walks every
`*.json` under the committed results roots
`skills/quantitative-backtesting/results` and `results`, yielding each dict
whose `verdict` is exactly `"SUPPORTED"` (case-sensitive, exact match). A record
counts against the held-out-family precondition only if its `family` or `name`
field is a string containing `dual_momentum` or `zscore_mean_reversion`.
`NOT SUPPORTED`, `"supported"`, `"Supported"`, missing/non-string family, and
unrelated families (e.g. `sector_etf_csmom`) are not counted.

## Audit result (2026-12-27)

- Roots scanned: `skills/quantitative-backtesting/results`, `results`
- Exact `verdict == "SUPPORTED"` records: **36**
- Files containing SUPPORTED records: **2**
  - `results/sector_etf_csmom_capacity_joint_impact_threshold.json`
  - `results/sector_etf_csmom_capacity_threshold_sensitivity.json`
- SUPPORTED records matching held-out families `dual_momentum` /
  `zscore_mean_reversion`: **0**
- Held-out artifacts (pinned by `test_heldout_durable_verdicts_guard.py`):
  - `skills/quantitative-backtesting/results/heldout_dual_momentum.json` → NOT SUPPORTED
  - `skills/quantitative-backtesting/results/heldout_zscore_mean_reversion.json` → NOT SUPPORTED

The 36 SUPPORTED records are multiple capacity/threshold scenarios in the two
sector-ETF CSMOM files; their `family`/`name` fields are absent (None), so they
do not match the held-out-family filter.

## Guard

`skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py`

Tests:
- clean committed roots → 0 held-out-family SUPPORTED matches;
- synthetic `dual_momentum` / `zscore_mean_reversion` SUPPORTED records → detected (positive controls);
- synthetic `sector_etf_csmom` SUPPORTED record → not counted (family filter);
- synthetic `"NOT SUPPORTED"` record → not counted (exact-match guard);
- observed SUPPORTED-bearing file set equals the explicit two-file allowlist (fails loudly if extended);
- case-sensitivity and non-string-field edge cases.

## Constraints

- Do not edit held-out metrics, thresholds, grids, or the two held-out JSON artifacts.
- Do not weaken validation; do not commit unless explicitly authorized.
- Do not re-open carry sourcing, §8.5 funding rates, V65/V66, or the resolution_floor bisect.
- `QUANT_ALLOW_HELDOUT` stays unset in standard suites.

---

## Addendum (2026-12-27): committed JSON nondeterminism guard

Guard: `skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py`

### Audit method

Scanner: `iter_nondeterministic_keys(roots)` recursively walks every `*.json`
under the committed results roots `skills/quantitative-backtesting/results` and
`results`, and collects every dict key whose lowercased name contains any of
the 8 forbidden fragments (`elapsed`, `timestamp`, `generated_at`,
`created_at`, `wall_clock`, `generated_at_utc`, `run_at`, `executed_at`) at any
nesting depth. List indices are normalized to `[]` so paths are stable across
re-runs. Files that do not parse as JSON are skipped (counted, not failed).

The guard passes only when the observed set of
(relative file path, normalized key path) equals the documented allowlist
`ALLOWLISTED_NONDETERMINISTIC` exactly: any new hit, or any allowlisted entry
that no longer appears, fails loudly. Positive/negative controls run in temp
trees (planted `elapsed_s`/`generated_at_utc`/`wall_clock`/`run_at`/`executed_at`/`created_at`/`timestamp` detected; clean record not flagged; case-insensitive key match).

### Audit result (2026-12-27)

- Roots scanned: `skills/quantitative-backtesting/results`, `results`
- JSON files scanned: **72** (2 unparseable empty files under `results/n_trials_diag/` skipped)
- Forbidden fragments checked: **8**
- Total nondeterministic hits observed: **111** across **9 files** / **20 distinct (file, key-path)** entries — all pre-existing legacy fields (run timings `elapsed_s`, data-load stamps `load_timestamp`, generation stamp `generated_at`), documented in `ALLOWLISTED_NONDETERMINISTIC`
- Unallowlisted hits: **0** → guard passes

Pre-existing hits by file (all allowlisted):
- `results/commodity_fixed_selection.json` — `rows.[].elapsed_s`
- `results/commodity_fixed_selection_fold3.json` — `rows.[].elapsed_s`
- `results/commodity_fixed_selection_fold3_only.json` — `rows.[].elapsed_s`
- `results/commodity_fixed_selection_fold3_pin_sensitivity.json` — `rows.[].elapsed_s`
- `results/cross_asset_borrow_cost_realism.json` — `rows.[].elapsed_s`
- `results/fixed_selection_all_classes.json` — `class_results.<class>.<free|fixed>_rows.[].elapsed_s` for classes commodity, futures, fx, index_etf, largecap_single_name, sector_etf
- `results/simple_momentum_hypothesis.json` — `generated_at`
- `skills/quantitative-backtesting/results/benchmark_provenance.json` — `load_timestamp`
- `skills/quantitative-backtesting/results/data_provenance.json` — `load_timestamp`

### Guard tests

- committed roots → observed set equals allowlist exactly (0 unallowlisted, 0 stale);
- substantial committed corpus (>10 JSON files);
- temp-tree `elapsed_s` detected (positive control);
- temp-tree all 8 fragments detected (positive control);
- temp-tree clean record not flagged (negative control);
- case-insensitive key match.

### Fail-closed JSON parseability (2026-12-27)

The verdict scanner previously skipped any file that failed to parse, which
would let a corrupted results JSON escape silently. It now has an explicit
fail-closed check:

- 72 JSON files under the two results roots; 70 parse; 2 do not.
- The 2 are ASCII diagnostic logs (`results/n_trials_diag/panel_warmup_true_2500_noeffect_oos.json`
  and `results/n_trials_diag/tsmom_grid_2500_noeffect_oos.json`) with prose
  headers/tracebacks, misnamed `.json`, not data. They are the sole allowlisted
  non-JSON files.
- `test_committed_results_json_are_parseable_except_known_log_placeholders`
  fails if any unparseable JSON appears outside that allowlist or if an
  allowlisted placeholder disappears; positive/negative controls cover a temp
  corrupt JSON and a valid JSON tree.
