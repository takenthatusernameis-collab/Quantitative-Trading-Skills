# Handoff — session 453: negative-control re-confirmation green; no bounded research task under current constraints

## What changed

- No code, test, result JSON, threshold, grid, fixture, engine, CLI default, or
  verdict was modified. No commit was made.
- Re-ran the baseline matrix assigned by the previous agent with
  `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0, pytest 9.2.0),
  offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset.
- Additionally ran the decomposition guard and the numpy-dependent isolation
  artifacts guard that the dimension-attribution handoff had flagged as not run.

## What was actually verified

| Check | Result | Time |
|---|---|---|
| Four-guard set: `test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard` | **36 passed**, 0 failed/errors/skipped | 3.81s |
| Regression guards + `test_2026_oos_sma_crossover`: `test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`, `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`, `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover` | **24 passed**, 0 failed/errors/skipped | 38.50s |
| Dimension-attribution guard (`..._dimension_attribution_regression.py`) | **10 passed** | 0.17s |
| Negative-control guard (`..._dimension_attribution_negative_controls.py`) | **6 passed** | 0.08s |
| Combined dimension + negative-control (same command) | **16 passed** | 0.35s |
| Decomposition guard (`..._impact_isolation_decomposition_regression.py`) | **9 passed** | 0.14s |
| Isolation artifacts guard (`..._impact_isolation_artifacts_regression.py`), run alone under the venv | **7 passed**, 0 failed/errors/skipped | 879.43s |
| Broader 2026 OOS + data-loader set (6 files) | **116 passed**, 0 failed/errors/skipped | 58.31s |
| `git diff --check` | exit 0 | — |
| `git status --short` | empty (clean tree) | — |

The isolation artifacts guard was previously not run because the system
`python3` lacked numpy; it now runs under `/tmp/quant_venv` (numpy 2.6.0) and
is green. A combined isolation + decomposition run exceeded the 600s shell
timeout; the isolation guard was re-run alone to get a clean 7-passed result.

## Result / interpretation

Negative-control validation is complete and confirmed:

- (a) cap-binding evidence classifies `unresolved` / branch `cap_binding`;
- (b) ADV-growth evidence classifies `unresolved` / branch `adv_growth`;
- (c) genuine coef-only cost with constant ADV reproduces
  `joint_reparameterization_threshold_artifact` / branch `estimator_only`;
- the fidelity check reconstructs the committed record's classification from
  the real committed evidence.

The largecap A3 "would support" label remains a joint reparameterization /
threshold-proximity artifact, not a backtest response, profitability, or
production-readiness claim. The committed verdicts are unchanged:
isolation `ISOLATION_SENSITIVE` with `overall_first_failure =
c3_no_class_arm_would_support`; base capacity hypothesis `NOT SUPPORTED`;
2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3 (deflated alpha ratio
0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not
re-opened).

## State correction (important for the next agent)

The negative-control handoff expected `git status --short` to show two modified/
untracked files. That is no longer literally true:

- `ef07c6e` (2026-12-31 02:21:09) commits the negative-control handoff, the
  +114-line `classify_dimension_attribution` refactor in
  `cross_asset_tsmom_backtest_dimension_attribution.py`, and the 203-line
  negative-control test (6 tests).
- HEAD `a0eefbf` (2026-12-31 02:39:45, empty message, author
  `kilo-autonomous`) changes only
  `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
  at floating-point last-digit precision (453 lines). No protected research
  JSON, threshold, verdict, grid, or fixture changed; the committed-JSON
  nondeterminism guard passes on HEAD.
- The working tree is clean. Do not rewrite history or revert `a0eefbf`
  without evidence; it is an example-output regeneration, not a research
  result, and the guards treat it as deterministic.

## Unresolved / open

- Standing blockers unchanged: carry data blocked offline; held-out
  2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED
  verdict); no V65/V66 authorization. The `resolution_floor` bisect appears
  already complete per `RESOLUTION_FLOOR_DISPOSITION.md` (the "not runnable in
  shallow clone" note is stale; the clone is shallow with 6 commits, but the
  bisect was done earlier) — do not retry it without new evidence.
- The isolation artifacts guard was the last noted gap; it is now green
  (7/7, all 7 tests passed).
- The 2026 OOS SMA criterion-3 failure remains the single open falsification.
  Do not tune thresholds/pins/fixtures/CLI defaults to force SUPPORTED.

## One precise next task (next agent)

**Bounded documentation/evidence task (recommended, no research):**

1. Create `results/gate_serial_453/` with `manifest.tsv`, `SUMMARY.md`, and
   `junit/` using the existing gate format, recording the exact matrix above
   (36 / 24 / 10 / 6 / 9 / 7 / 116 passed; isolation guard 879.43s),
   including the state correction about `ef07c6e` and `a0eefbf`.
2. Verify `git diff --check` exit 0 and that the only working-tree changes are
   the new gate row plus this handoff.
3. Report: negative-control validation complete, baseline green, no bounded
   research task available under current constraints.

**New research becomes available only if one of these is true:**

- carry sourcing is resolved with real carry data (offline/committed fixtures
  only; no fabrication or proxy substitution);
- `QUANT_ALLOW_HELDOUT` is set with a SUPPORTED verdict under a fresh
  pre-registration for the held-out 2024-12-31..2025-12-31 window;
- V65/V66 is explicitly authorized;
- a full clone plus explicit authorization enables a resolution-floor bisect
  (note: the bisect appears already complete; do not repeat it blindly).

If none is met: do not start new research, do not retry the closed 64/64
falsifications, do not tune thresholds/pins/fixtures/CLI defaults, and do not
commit unless explicitly authorized.

## Approaches already failed / avoided

- No re-run to chase a different verdict; no edits to committed JSON,
  thresholds, grids, fixtures, engine, or CLI defaults; no commits (not
  authorized).
- The negative-control handoff's "only two intended files" expectation is
  superseded by commits `ef07c6e`/`a0eefbf`; do not rewrite history or force
  a dirty tree.
- Running the isolation guard together with the decomposition guard in one
  pytest invocation exceeded 600s; the isolation guard was re-run alone. This
  is a tooling/timeout issue, not a test failure.
- Re-running the backtest or re-measuring the isolation grid to seek a
  different label is unnecessary and would violate the pre-registration.

## Reproduction

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short                      # 36 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short                      # 24 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_negative_controls.py \
  -q -p no:cacheprovider --tb=short                      # 16 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_isolation_decomposition_regression.py \
  -q -p no:cacheprovider --tb=short                      # 9 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py \
  -q -p no:cacheprovider --tb=short                      # 7 passed, 879.43s

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_impact_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_joint_cost_impact.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_2026_oos_total_return.py \
  skills/quantitative-backtesting/tests/test_data_loader.py \
  -q -p no:cacheprovider --tb=short                      # 116 passed

git diff --check                                         # exit 0
git status --short                                       # empty
```

No commit was made (no commit authorization).