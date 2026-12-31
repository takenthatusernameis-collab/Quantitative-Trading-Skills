# Handoff — negative-control validation of the dimension-attribution diagnostic (completed)

## What changed

- Added pure decision-rule function `classify_dimension_attribution(evidence)` to
  `skills/quantitative-backtesting/examples/cross_asset_tsmom_backtest_dimension_attribution.py`
  (+114 lines). It replicates the conditions the committed checks D1-D10
  collectively encode so the classification rule can be exercised with synthetic
  evidence without reading committed records. The real CLI output path
  (`_build_analysis` → `finding.classification`, computed from `ok_all`) is
  unchanged.
- Added
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_negative_controls.py`
  (6 tests, stdlib-only, pytest-compatible) covering three synthetic fixtures,
  each pre-registered before running:
  - (c) coef-only cost, constant ADV -> `joint_reparameterization_threshold_artifact` / branch `estimator_only`
  - (a) cap binding (nonzero book component, broken rectangle scaling) -> `unresolved` / branch `cap_binding`
  - (b) ADV growth (nonzero ADV component/spread) -> `unresolved` / branch `adv_growth`
  Plus a fidelity check that evidence reconstructed from the committed record
  reproduces the real CLI classification, and two extra boundary checks
  (nonzero max-impact-only Sharpe delta -> cap_binding; single-dimension
  would-support -> not estimator-only).
- Fixture -> branch table is in the test module docstring.

## What was actually verified

- New negative-control tests: **6/6 passed** (stdlib `python3 <file>` and under
  `/tmp/quant_venv/bin/python -m pytest`).
- Existing dimension-attribution guard: **10/10 passed**, including
  `test_diagnostic_reproduces_committed_outputs_byte_for_byte`.
- Prior decomposition guard: **9/9 passed**.
- `python3 -m py_compile` on both touched files: OK.
- `git diff --check`: exit 0.
- Real CLI outputs byte-identical to committed
  `results/cross_asset_tsmom_backtest_dimension_attribution/{record.json,summary.md}`
  (verified via `cmp` after a fresh run into /tmp).
- `git status --short` shows only:
  ` M skills/quantitative-backtesting/examples/cross_asset_tsmom_backtest_dimension_attribution.py`
  `?? skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_negative_controls.py`
- No committed JSON, threshold, grid, fixture, engine, CLI default, or verdict
  modified. No commit made (not authorized).

## Interpretation

The negative controls confirm the diagnostic does not false-positive: cap-binding
and ADV-growth evidence are classified `unresolved` (branches `cap_binding` /
`adv_growth`), while genuine coef-only cost with constant ADV reproduces the
real `joint_reparameterization_threshold_artifact` / `estimator_only`
classification. The largecap A3 "would support" label remains a joint
reparameterization / threshold-proximity artifact, not a backtest response,
profitability, or production-readiness claim.

## What remains unresolved

Same standing blockers as before — no bounded research task available under
current constraints (offline/committed fixtures only; carry data blocked
offline; held-out 2024-12-31..2025-12-31 gated via `QUANT_ALLOW_HELDOUT`
unset / no SUPPORTED verdict; `resolution_floor` bisect not runnable in shallow
clone; no V65/V66 authorization). 2026 OOS SMA crossover remains NOT SUPPORTED
on criterion 3 (deflated alpha ratio 0.2597 < 0.5). Falsification tally
64/64 NOT SUPPORTED.

## One precise next task (next agent)

Re-confirm the green baseline and document standing state:

1. Run the four-guard set (expect 36 passed) and the four regression guards plus
   `test_2026_oos_sma_crossover` (expect 24 passed), plus the dimension-attribution
   guard (10/10) and the new negative-control guard (6/6), with
   `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`.
2. Confirm `git diff --check` exit 0 and `git status --short` shows only the two
   intended files above.
3. Report: negative-control validation complete, baseline green, **no bounded
   research task available under current constraints**. A new task becomes
   available only if carry sourcing is resolved, `QUANT_ALLOW_HELDOUT` is set
   with a SUPPORTED verdict, V65/V66 is authorized, or a full clone enables the
   `resolution_floor` bisect.

Do not retry the bisect, do not edit committed metrics/thresholds/grids/JSON
artifacts, do not tune thresholds/pins/fixtures/CLI defaults to force SUPPORTED,
and do not re-open the closed 64/64 falsifications. Do not commit unless
explicitly authorized.

## Approaches already failed / avoided (do not repeat)

- Running the diagnostic CLI on fully independent synthetic records: precluded
  because several checks hardcode real committed values (largecap coef-only
  Sharpe delta, committed decomposition record, committed verdicts). Used the
  pure-function refactor instead (handoff step 3 path).
- Re-running the backtest to chase a different verdict; editing committed
  records/thresholds/grids/fixtures/engine/CLI defaults; committing.
