# Handoff — session 493: baseline green; excluded-suite evidence gap quantified

## What changed
Docs-only handoff. No source/test/artifact/metric/threshold/grid/fixture/CLI-default or JSON change. No commit of code; this handoff file is the only new path (docs-only commit, repo convention).

## Verified this session (independent, not taken on report)
Interpreter `/tmp/qv2/bin/python`, offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset.

1. Four-guard set
   `test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`,
   `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`:
   **36 passed**, 0 failed/errors/skipped (2.54 s).
2. Regression guards + `test_2026_oos_sma_crossover`
   (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`,
   `test_capacity_normalization_all_artifacts_regression`,
   `test_capacity_sensitivity_normalized_regression`,
   `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`):
   **24 passed**, 0 failed/errors/skipped (30.11 s).
3. `git diff --check` exit 0; `git status --short` empty before this handoff was written.
4. Carry prerequisite `results/carry_data_gap_356/probe.py`:
   `gap_confirmed: true`, `real_carry_paths: []`, 78 real-market files, 0 with carry,
   52 synthetic, 27 synthetic with carry, manifest unmodified. Carry remains blocked offline.

## Excluded slow suites — partial evidence only
Collected 91 tests from
`test_resolution_vs_sample_size.py`,
`test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py`, and
`test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py`.
A 600 s bounded run was killed mid-run with no summary; none of the three was verified to
completion. `test_walk_forward.py` remains excluded and is documented (prior handoff) as
needing ~1–2 h. Therefore a clean broad gate still does **not** imply these four pass.
Do not report the four excluded suites as green.

## State (standing constraints unchanged)
- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
  `overall_first_failure = c3_no_class_arm_would_support`; base capacity hypothesis
  `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3
  (deflated alpha ratio 0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not re-opened).
- Largecap A3 "would support" label remains a joint reparameterization / threshold-proximity artifact,
  not a backtest response, profitability, or production-readiness claim.
- Carry blocked offline (no `annualized_carry` in committed fixtures; momentum fallback invalid;
  no fabrication/proxy substitution).
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict
  under a fresh pre-registration.
- No V65/V66 authorization. `resolution_floor` bisect appears complete per
  `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.

## Approaches already failed / avoided (do not repeat)
- Broad suite as a blocking shell call; use a persistent job plus a collector.
- Killing a slow run because output lagged — workers were live and CPU-busy.
- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or verdicts to force green;
  weakening byte-identity or adding tolerances.
- Re-running the closed 64/64 falsifications; re-running the `resolution_floor` bisect;
  re-running 2026 OOS to seek a different label.
- Fabricating carry or held-out data, or re-opening carry sourcing offline.
- Committing substantive changes without authorization (only docs handoffs committed).

## One precise next task (next agent)
1. Re-confirm green baseline on the constrained offline fixture set (same two pytest commands
   as above, expect 36 and 24 passed), `git diff --check` exit 0, `git status --short` empty,
   carry probe `gap_confirmed: true`. Report baseline green; do not re-run the four excluded
   suites as a blocking call unless a persistent job with a separate collector is available.
2. Only start a bounded research task once a constraint lifts with concrete evidence:
   - carry sourcing resolved with a real `annualized_carry` fixture (offline/committed only);
   - `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict under a fresh pre-registration;
   - V65/V66 explicitly authorized;
   - a full (non-shallow) clone enabling a `resolution_floor` bisect.
3. If none lifts, record findings and stop. Do not weaken validation, tune thresholds/pins/fixtures/
   CLI defaults to force SUPPORTED, or commit substantive changes without explicit authorization.
4. If a persistent background job is started for any excluded suite, preserve it with a collector
   and report partial counts only, clearly labeled incomplete.

## Commit status
Docs-only handoff committed as the single new path; no code/test/artifact changes.