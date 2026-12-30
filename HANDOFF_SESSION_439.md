# Handoff — session 439: largecap single-name real variants pinned-metrics verified; baseline green

## What changed

Nothing in the codebase. Working tree clean (`git diff --check` exit 0, `git status --short` empty). No code/metric/threshold/grid/fixture/CLI-default/JSON artifact touched. No commit made. HEAD unchanged from session 438.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python` Python 3.14.4)

Session-438 assigned task (five `_real`-suffixed largecap single-name variants): each test has a populated `_EXPECTED` dict (not an empty placeholder), each runs end-to-end, pinned metrics reproduce within tolerance, and each returns an honest **NOT SUPPORTED** verdict:

| Version | Strategy | OOS Sharpe | Deflated Sharpe p | Alpha p | Verdict | Pinned metrics reproduce |
|---|---|---|---|---|---|---|
| V49 | SMA Crossover | 0.6350 | 0.3008 | 0.4489 | NOT SUPPORTED | yes |
| V50 | Cross-Sectional Mean Reversion | -1.2549 | 0.99998 | 0.0287 | NOT SUPPORTED | yes |
| V51 | Cross-Sectional Momentum | -0.5007 | 0.9935 | 0.5183 | NOT SUPPORTED | yes |
| V52 | Time-Series Momentum | 0.8186 | 0.2191 | 0.0835 | NOT SUPPORTED | yes |
| V53 | Dual Momentum | 1.2090 | 0.1480 | 0.0128 | NOT SUPPORTED | yes |

Each test file's `__main__` runs `*_metrics_pinned()` plus held-out-exclusion and falsification-criteria checks; all printed `OK - ... completed`, exit 0.

Baseline re-confirmed:
- Four-guard set → **36 passed** in 2.14s
  (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`)
- Regression guards + `test_2026_oos_sma_crossover` → **24 passed** in 21.91s
  (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`, `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`, `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`)
- `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (78 real-market files, 0 with carry; 52 synthetic, 27 inadmissible with carry)
- `git diff --check`: exit 0; `git status --short`: empty

## What remains unresolved (standing constraints — no bounded research task available)

- Carry data-blocked offline: no `annualized_carry` in committed fixtures; `real_carry_paths: []`; carry sourcing cannot be resolved from this clone. Do not fabricate carry data.
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict to trigger it.
- `resolution_floor` bisect not runnable in shallow clone; terminal here.
- Full ~2781-test gate (~2h) deferred, not re-run.
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66 authorized.
- 2026 OOS SMA crossover remains NOT SUPPORTED on criterion 3 (DAR 0.2597 < 0.5).

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited (weakens validation).
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited.
- Re-running the full 2781-test gate unchanged — ~2h deterministic blocker, not a session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Retrying the `resolution_floor` bisect — terminal in this checkout.

## One precise next task (next agent)

Re-confirm the green baseline and document standing state (same as this session):

1. Run the four-guard set (expect 36 passed) and the four regression guards plus `test_2026_oos_sma_crossover` (expect 24 passed) with `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`.
2. Confirm `git diff --check` exit 0 and `git status --short` empty.
3. Re-confirm carry prerequisite absent via `/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py` (expect `gap_confirmed: true`, `real_carry_paths: []`).
4. Report: baseline green, **no bounded research task available under current constraints**. A new task becomes available only if one constraint lifts, with concrete evidence:
   - carry sourcing resolved (an `annualized_carry` fixture appears), or
   - `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict, or
   - V65/V66 authorized, or
   - a full (non-shallow) clone enabling the `resolution_floor` bisect.

If none lifts, record findings (baseline green, standing constraints unchanged) and stop; do not weaken validation or tune thresholds/pins/fixtures to force SUPPORTED. Do not commit unless explicitly authorized.

Verification commands:
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short   # 36 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short   # 24 passed
git diff --check                      # exit 0
git status --short                    # empty
/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py   # gap_confirmed: true, real_carry_paths: []
```

Do not retry the bisect, do not edit committed metrics/thresholds/grids/JSON artifacts, do not tune thresholds/pins/fixtures/CLI defaults to force SUPPORT, and do not re-open the closed 64/64 falsifications.
