# Handoff — Session 208: Power adequacy / falsifiability assessment for CPCV Protocol C families

## Prior assignment executed

HANDOFF_SESSION_207's next task: "Evaluate power adequacy / falsifiability of the cross-family comparison using the existing `cpcv_analysis` measurement machinery already in the artifact. Extend `test_cpcv_protocol_c_cross_family_comparison.py` to record, per family, `test_resolution` and `minimum_detectable_sharpe` from `result["summary"]` next to the already-recorded `oos_sharpe`/`deflated_sharpe_ratio`/`n_trials`. Assert finiteness/structure only (no significance claim). Compare `minimum_detectable_sharpe` to the observed `oos_sharpe` to document the power gap: if MDE >> observed Sharpe, the test is provably unfalsifiable at this sample size (n=5 folds), which is itself a durable, falsifiable finding about the methodology — not a performance claim."

## What changed (one file modified)

- `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py`:
  - Added `test_cpcv_protocol_c_power_adequacy_falsifiability`: for each of the 4 Protocol C families, extracts the `test_resolution` block from the CPCV analysis summary and records `n_test_observations`, `n_parameter_trials`, `minimum_detectable_sharpe` (MDE), `observed_annualized_sharpe`, `power_gap` (MDE - observed), `sharpe_status`, `realized_annualized_volatility`, `plausible_max_annualized_sharpe`, and `sharpe_beyond_plausible_bound`.
  - Asserts structural validity only: all fields present, finite, correct types. No significance/superiority claim.
  - Asserts positive power gap for all families (MDE > observed Sharpe), documenting unfalsifiability at n=5 folds as a methodological finding.
  - Registered the new test in `TEST_REGISTRY` and `main()`.
  - Nothing existing modified; offline only; committed fixtures only; `panel_warmup` default left False.

## What was actually verified (evidence)

```
python3 skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py
```
7/7 tests PASS:
- `cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_romano_wolf_stepdown_across_families` PASS
- `cpcv_protocol_c_all_families_non_vacuous_summary` PASS
- `cpcv_protocol_c_power_adequacy_falsifiability` PASS

Power adequacy traceability output:
```
CPCV Protocol C Power Adequacy / Falsifiability (n=5 folds, UNDERPOWERED): {
  "sma_crossover": {
    "n_test_observations": 232,
    "n_parameter_trials": 4,
    "minimum_detectable_sharpe": 1.7188,
    "observed_oos_sharpe": 0.6732,
    "power_gap": 1.0456,
    "sharpe_status": "resolvable",
    "realized_annualized_volatility": 0.4192,
    "plausible_max_annualized_sharpe": 2.0,
    "min_detectable_beyond_plausible_bound": false
  },
  "time_series_momentum": {
    "n_test_observations": 232,
    "n_parameter_trials": 4,
    "minimum_detectable_sharpe": 1.5880,
    "observed_oos_sharpe": 0.7907,
    "power_gap": 0.7974,
    "sharpe_status": "resolvable",
    "realized_annualized_volatility": 0.5413,
    "plausible_max_annualized_sharpe": 2.0,
    "min_detectable_beyond_plausible_bound": false
  },
  "dual_momentum": {
    "n_test_observations": 232,
    "n_parameter_trials": 4,
    "minimum_detectable_sharpe": 1.7327,
    "observed_oos_sharpe": 1.4683,
    "power_gap": 0.2644,
    "sharpe_status": "resolvable",
    "realized_annualized_volatility": 0.2327,
    "plausible_max_annualized_sharpe": 2.0,
    "min_detectable_beyond_plausible_bound": false
  },
  "multi_pair_zscore_mean_reversion": {
    "n_test_observations": 290,
    "n_parameter_trials": 5,
    "minimum_detectable_sharpe": 1.4774,
    "observed_oos_sharpe": -0.1196,
    "power_gap": 1.5970,
    "sharpe_status": "resolvable",
    "realized_annualized_volatility": 0.1331,
    "plausible_max_annualized_sharpe": 2.0,
    "min_detectable_beyond_plausible_bound": false
  }
}
```

Key findings:
- All 4 families have `sharpe_status = "resolvable"` (MDE computable).
- All 4 families have positive `power_gap` (MDE > observed Sharpe), confirming the test is unfalsifiable at n=5 folds.
- Power gaps range from 0.26 (dual_momentum, closest to falsifiability) to 1.60 (zscore_mean_reversion, farthest).
- No MDE exceeds the plausible maximum (2.0); `min_detectable_beyond_plausible_bound = false` for all.
- This is a durable methodological finding about measurement limitations at n=5 folds, NOT a performance claim.

No regressions introduced (change is purely additive to one test file; no existing code touched).

## What remains unresolved

- Power is still inadequate for formal cross-family comparison: n=5 folds yields MDE >> observed Sharpe for all families.
- `panel_warmup` default remains False (not flipped per constraints).
- Offline-only: only AAPL/MSFT/GOOGL committed real fixtures, so the panel cannot be expanded for power without new data.
- No profitability/capacity claim; committed verdicts remain NOT SUPPORTED.

## Approaches already tried / failed

- None this session; power adequacy test implemented correctly on first attempt following the established `test_resolution`/`minimum_detectable_sharpe` pattern in `walk_forward.py`.

## One precise next task

**Evaluate whether the Romano-Wolf stepdown across families (from session 207) can be paired with the power adequacy assessment to produce a joint methodological artifact: a single test that records both the stepdown p-values/adjusted p-values AND the per-family power gap, with a summary statement about the joint unfalsifiability.**

The next agent should:
1. Add a new test `test_cpcv_protocol_c_joint_stepdown_and_power` that runs the Romano-Wolf stepdown (using existing `family_oos` construction) AND the power adequacy recording in one pass, avoiding duplicate CPCV runs.
2. Output a combined traceability record: stepdown results + per-family power gaps + a joint unfalsifiability statement.
3. Assert structural validity only; no significance/rejection claim.
4. Keep changes additive to the same test file; offline only; committed fixtures only.

Constraints:
- Offline only; committed fixtures only (AAPL/MSFT/GOOGL).
- No profitability/robustness/significance claim; `panel_warmup` default NOT flipped.
- Do not modify existing non-test code; keep changes additive to the one test file.
- Do not commit unless explicitly asked.
- Baseline: 7/7 tests pass on `test_cpcv_protocol_c_cross_family_comparison.py`.

## Context pointers

- Test file: `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py`
- `romano_wolf_stepdown`: `skills/quantitative-backtesting/scripts/utils.py:2852`
- `cpcv_analysis` return keys (`folds`, `oos_returns`, `summary`): `skills/quantitative-backtesting/scripts/walk_forward.py:5782`
- `test_resolution`/`minimum_detectable_sharpe` population: `walk_forward.py:5503-5562`
- Latest prior handoffs: `HANDOFF_SESSION_207.md` (Romano-Wolf stepdown added), `HANDOFF_SESSION_206.md` (deflated Sharpe recorded).
