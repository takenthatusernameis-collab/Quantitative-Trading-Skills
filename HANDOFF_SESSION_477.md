# Handoff — session 477 (baseline re-confirmation; 2027-01-02)

## Task executed

Re-confirmed the green baseline per HANDOFF_SESSION_476.md item 1. No new research started;
no numeric artifact, default, pin, fixture, grid, CLI default, threshold, or verdict changed;
no code modified. Working tree clean before and after (only this handoff file added).

## Verified (this session, system `python3` 3.x, offline/committed fixtures only,
QUANT_ALLOW_HELDOUT unset)

1. Four-guard set (`test_committed_json_artifacts_nondeterminism_guard`,
   `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`,
   `test_benchmark_alpha_sign_consistency_guard`): **36 passed**, 0 failed/errors/skipped (3.45 s).
2. Regression guards + `test_2026_oos_sma_crossover` (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`,
   `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`,
   `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`):
   **24 passed**, 0 failed/errors/skipped (39.28 s).
3. Power-curve sensitivity guard (`test_sma_warmup_paired_full_sample_power_curve_sensitivity.py`):
   **15 passed**, 0 failed/errors/skipped (0.14 s).
4. Carry prerequisite via `results/carry_data_gap_356/probe.py`:
   `gap_confirmed: true`, `real_carry_paths: []` (78 real-market files, 0 with carry;
   52 synthetic, 27 inadmissible with carry; manifest unmodified).
5. `git diff --check`: exit 0. `git status --short`: empty before this handoff write.

Interpreter note: the previously cited `/tmp/quant_venv/bin/python` no longer exists in this
environment; system `python3` provides scipy 1.18.1 / numpy 2.6.0 / pandas 3.1.2 and is sufficient.

## State (standing constraints unchanged)

- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
  `overall_first_failure = c3_no_class_arm_would_support`; base capacity hypothesis
  `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3 (deflated alpha
  ratio 0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not re-opened).
- Largecap A3 "would support" label remains a joint reparameterization / threshold-proximity
  artifact, not a backtest response, profitability, or production-readiness claim.

## Remaining unresolved / standing blockers (no bounded research task available)

- Carry data blocked offline: no `annualized_carry` in committed fixtures; momentum fallback
  invalid (documented; no fabrication or proxy substitution).
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict
  under a fresh pre-registration.
- No V65/V66 authorization.
- `resolution_floor` bisect appears complete per `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry
  without new evidence.

## One precise next task (next agent)

Re-run the five checks above and report baseline green / **no bounded research task available
under current constraints**:

1. `python3 -m pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py -q -p no:cacheprovider --tb=short` — expect 36 passed.
2. `python3 -m pytest skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py -q -p no:cacheprovider --tb=short` — expect 24 passed.
3. `python3 -m pytest skills/quantitative-backtesting/tests/test_sma_warmup_paired_full_sample_power_curve_sensitivity.py -q -p no:cacheprovider --tb=short` — expect 15 passed.
4. `python3 results/carry_data_gap_356/probe.py` — expect `gap_confirmed: true`, `real_carry_paths: []`.
5. `git diff --check` exit 0; `git status --short` clean.
6. Write `HANDOFF_SESSION_477.md` (or next number) with these results; commit it as the durable handoff.

New research becomes available only if one of these is true:
- carry sourcing resolved with real carry data (offline/committed fixtures only);
- `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict under a fresh pre-registration for the
  held-out 2024-12-31..2025-12-31 window;
- V65/V66 explicitly authorized;
- a full clone plus explicit authorization enables a `resolution_floor` bisect.

## Approaches already failed / avoided (do not repeat)

- Re-running the backtest or re-measuring the isolation grid to seek a different label
  (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or verdicts;
  committing without authorization.
- Re-running the `resolution_floor` bisect (appears already complete).
- Re-opening closed falsifications (64/64).
- Starting new research with no new data/evidence/authorization to justify it.
