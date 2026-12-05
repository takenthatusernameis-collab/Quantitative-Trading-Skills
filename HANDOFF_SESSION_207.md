# Handoff — Session 207: Romano-Wolf stepdown across Protocol C families on pooled OOS returns

## Prior assignment executed

HANDOFF_SESSION_206's next task: "Add Romano-Wolf stepdown across the 4 families using family_stepdown on pooled OOS returns, or expand panel for power." (There is no `family_stepdown` function; the implemented analogue is `romano_wolf_stepdown` in `skills/quantitative-backtesting/scripts/utils.py:2852`, already used by `walk_forward.py:_family_multiple_testing_summary` with `stepdown=True`.)

## What changed (one file modified)

- `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py`:
  - Imported `romano_wolf_stepdown` from `utils`.
  - Added `test_cpcv_protocol_c_romano_wolf_stepdown_across_families`: pools each family's top-level `oos_returns` (concatenation of its 5 CPCV fold test returns, chronological since folds are sequential groups) into a (T, 4) matrix aligned on the shared fold date grid via `pd.concat(..., axis=1)` (missing values stay NaN; `romano_wolf_stepdown` drops non-finite rows listwise, so no arbitrary fill), then runs `romano_wolf_stepdown(matrix, seed=42, n_bootstrap=200, alpha=0.05)`.
  - Asserts structural validity only: `stepdown` is a dict, `n_strategies == 4`, `n_observations >= 2`, 4 finite p-values and adjusted p-values, 4 rejection flags. Records output for traceability. No significance/superiority claim (n=5 folds is UNDERPOWERED).
  - Registered the new test in `TEST_REGISTRY` and `main()`.
  - Nothing existing modified; no profitability/capacity/robustness claim; offline only; committed fixtures only; `panel_warmup` default left False.

## What was actually verified (evidence)

```
python3 skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py
```
6/6 tests PASS:
- `cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe` PASS
- `cpcv_protocol_c_romano_wolf_stepdown_across_families` PASS
- `cpcv_protocol_c_all_families_non_vacuous_summary` PASS

Stepdown traceability output:
```
CPCV Protocol C Romano-Wolf stepdown (n=5 folds, UNDERPOWERED): n_observations=232, n_rejected=0, p_values=[0.125, 0.37, 0.33, 0.36], adjusted_p=[0.125, 0.37, 0.37, 0.37]
```
(all p/adjusted p finite; n_rejected=0 consistent with the UNDERPOWERED reading.)

CPCV OOS Sharpe + deflated Sharpe (unchanged from session 205/206):
- sma_crossover: oos_sharpe 0.6732, DSR ~0.70
- time_series_momentum: oos_sharpe 0.7907, DSR ~0.71
- dual_momentum: oos_sharpe 1.4683, DSR ~0.85
- multi_pair_zscore_mean_reversion: oos_sharpe -0.1196, DSR ~0.34

No regressions introduced (change is purely additive to one test file; no existing code touched).

## What remains unresolved

- Power is still inadequate for formal cross-family comparison / Romano-Wolf rejection at the 12-month horizon: n=5 folds, n_observations=232 aligned, n_rejected=0, all p/adjusted p > 0.05. Deflated Sharpe ratios remain in [0,1] (NOT SUPPORTED territory).
- `panel_warmup` default remains False (not flipped per constraints).
- Offline-only: only AAPL/MSFT/GOOGL committed real fixtures, so the panel cannot be expanded for power without new data.
- No profitability/capacity claim; committed verdicts remain NOT SUPPORTED.

## Approaches already tried / failed

- None this session; stepdown implemented correctly on first attempt following the established `_family_multiple_testing_summary`/`romano_wolf_stepdown` pattern.

## One precise next task

**Evaluate power adequacy / falsifiability of the cross-family comparison using the existing `cpcv_analysis` measurement machinery already in the artifact.**

The `cpcv_analysis` summary already carries `summary["test_resolution"]` (via `_build_test_resolution`, walk_forward.py:5562) and `summary["minimum_detectable_sharpe"]` (walk_forward.py:5512) per family — the smallest annualized Sharpe the aggregate Deflated Sharpe test could have confirmed at the available sample size. The next agent should:
1. Extend `test_cpcv_protocol_c_cross_family_comparison.py` to record, per family, `test_resolution` and `minimum_detectable_sharpe` from `result["summary"]` next to the already-recorded `oos_sharpe`/`deflated_sharpe_ratio`/`n_trials`.
2. Assert finiteness/structure only (no significance claim).
3. Compare `minimum_detectable_sharpe` to the observed `oos_sharpe` to document the power gap: if MDE >> observed Sharpe, the test is provably unfalsifiable at this sample size (n=5 folds), which is itself a durable, falsifiable finding about the methodology — not a performance claim.

Constraints:
- Offline only; committed fixtures only (AAPL/MSFT/GOOGL).
- No profitability/robustness/significance claim; `panel_warmup` default NOT flipped.
- Do not modify existing non-test code; keep changes additive to the one test file.
- Do not commit unless explicitly asked.
- Baseline: 6/6 tests pass on `test_cpcv_protocol_c_cross_family_comparison.py`.

## Context pointers

- Test file: `skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py`
- `romano_wolf_stepdown`: `skills/quantitative-backtesting/scripts/utils.py:2852`
- `cpcv_analysis` return keys (`folds`, `oos_returns`, `summary`): `skills/quantitative-backtesting/scripts/walk_forward.py:5782`
- `test_resolution`/`minimum_detectable_sharpe` population: `walk_forward.py:5503-5562`
- Latest prior handoffs: `HANDOFF_SESSION_205.md` (CPCV test added), `HANDOFF_SESSION_206.md` (deflated Sharpe recorded; this stepdown task).
