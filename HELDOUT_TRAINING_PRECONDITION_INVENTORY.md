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
