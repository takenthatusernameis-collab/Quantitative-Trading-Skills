# Handoff — Session 478: baseline independently re-confirmed green (75/75 focused checks); no bounded research task

## What changed

Nothing new committed or modified by this session's work. The only new artifact is
this handoff note (`HANDOFF_SESSION_478.md`), written after the checks below. No
code, metric, threshold, pin, fixture, grid, CLI default, JSON, or verdict changed.
No commit made by this session (see "Commit status").

## What was actually verified (this session, /tmp absent so system `python3` with
scipy 1.18.1 / numpy 2.6.0 / pandas 3.1.2; offline/committed fixtures only,
QUANT_ALLOW_HELDOUT unset)

1. Four-guard set:
   `test_committed_json_artifacts_nondeterminism_guard`,
   `test_heldout_training_precondition_guard`,
   `test_heldout_durable_verdicts_guard`,
   `test_benchmark_alpha_sign_consistency_guard`
   — **36 passed**, 0 failed/errors/skipped (3.41s).
2. Regression set + OOS test:
   `test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`,
   `test_capacity_normalization_all_artifacts_regression`,
   `test_capacity_sensitivity_normalized_regression`,
   `test_normalized_book_tsmom_artifacts_regression`,
   `test_2026_oos_sma_crossover`
   — **24 passed**, 0 failed/errors/skipped (39.28s).
3. Power-curve sensitivity guard:
   `test_sma_warmup_paired_full_sample_power_curve_sensitivity` — **15 passed**
   (0.13s). This was listed in `HANDOFF_SESSION_477.md` and is included here so
   the full 75-test focused set is green.
4. Carry prerequisite: `python3 results/carry_data_gap_356/probe.py` →
   `gap_confirmed: true`, `real_carry_paths: []`
   (78 real-market files, 0 with carry; 52 synthetic, 27 admissible with carry;
   manifest unmodified).
5. `git diff --check`: exit 0. `git status --short`: empty (clean tree).

## Environment note (durable, fixes a recurring ambiguity)

`/tmp/quant_venv/bin/python` no longer exists in this session. The handoff's
recorded interpreter `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0,
pandas 3.1.2, scipy 1.18.1) is not present. The system `python3` has the same
scipy/numpy/pandas versions and all focused checks pass with it. Use
`python3` unless a different interpreter is explicitly required; do not create
or rely on a missing venv silently.

## Standing state (unchanged)

- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
  `overall_first_failure = c3_no_class_arm_would_support`; base capacity
  hypothesis `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on
  criterion 3 (deflated alpha ratio 0.2597 < 0.5); falsification tally
  64/64 NOT SUPPORTED (recorded, not re-opened).
- Largecap A3 "would support" label remains a joint reparameterization /
  threshold-proximity artifact, not a backtest response, profitability, or
  production-readiness claim.
- The descriptive full-sample paired power-curve sensitivity (15-test guard plus
  its committed JSON) is complete; it is a design/power description, not
  evidence of zero/non-zero effects or profitability.

## Remaining unresolved / standing blockers (no bounded research task available)

- Carry data blocked offline: no `annualized_carry` in committed fixtures;
  momentum fallback invalid (documented; no fabrication or proxy substitution).
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no
  SUPPORTED verdict under a fresh pre-registration.
- No V65/V66 authorization.
- `resolution_floor` bisect appears already complete per
  `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.
- The descriptive power-curve candidate from earlier sessions is already
  implemented and green; do not re-open it.

## One precise next task (next agent)

**No bounded research task is available under current constraints.** Re-confirm
the green baseline and document standing state:

1. `python3 -m pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py -q -p no:cacheprovider --tb=short` — expect **36 passed**.
2. `python3 -m pytest skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py -q -p no:cacheprovider --tb=short` — expect **24 passed**.
3. `python3 -m pytest skills/quantitative-backtesting/tests/test_sma_warmup_paired_full_sample_power_curve_sensitivity.py -q -p no:cacheprovider --tb=short` — expect **15 passed**.
4. `python3 results/carry_data_gap_356/probe.py` — expect `gap_confirmed: true`, `real_carry_paths: []`.
5. `git diff --check` exit 0; `git status --short` clean.
6. Report: baseline green, **no bounded research task available under current constraints**.

New research becomes available only if one of these is true:
- carry sourcing resolved with real carry data (offline/committed fixtures only);
- `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict under a fresh pre-registration for the held-out 2024-12-31..2025-12-31 window;
- V65/V66 explicitly authorized;
- a full clone plus explicit authorization enables a `resolution_floor` bisect.

## Approaches already failed / avoided (do not repeat)

- Re-running the backtest or re-measuring the isolation grid to seek a different label (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or verdicts; committing without authorization.
- Re-running the `resolution_floor` bisect (appears already complete).
- Re-opening closed falsifications (64/64).
- Re-opening the completed descriptive power-curve analysis.
- Starting new research with no new data/evidence/authorization to justify it.

## Commit status

No commit made in this session. The durable handoff convention is a commit of
the `HANDOFF_SESSION_<n>.md` file only; if the next session commits, commit only
that file and leave all other tracked changes untouched.