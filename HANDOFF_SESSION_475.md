# Handoff — session 475 (baseline re-confirmation; no bounded research task available; 2027-01-02)

## Task executed

Executed the task assigned in `HANDOFF_SESSION_474.md` item 3 (mirroring
`HANDOFF_SESSION_CURRENT.md`): re-confirm the green baseline on the final tree,
verify the committed power-curve artifact and its guard, run the carry
prerequisite probe, and document standing state for the next agent. No new
research was started, no numeric artifact, default, pin, fixture, grid, CLI
default, threshold, or verdict was changed, and no commit was made by this
session.

## What changed

Nothing substantive. No new project files, no edits to tracked files, no
commits. Before writing this handoff the working tree was clean
(`git status --short` empty, `git diff --check` exit 0). This handoff file is
the only new untracked file; it is a record, not a project source change.

The environment snapshot commit `e7cd46b` (author `kilo-autonomous`, empty
message, 2027-01-01 23:21:21Z) contains the six session-474 files:
`HANDOFF_SESSION_474.md`, `PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.md`,
`scripts/analyze_sma_warmup_paired_full_sample_power_curve_sensitivity.py`,
`WARMUP_SMA_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.json`,
`tests/test_sma_warmup_paired_full_sample_power_curve_sensitivity.py`, and the
`WARMUP_SMA_CROSSOVER_ANALYSIS.md` section 11.11 addition. That commit is an
environment snapshot, not a substantive commit made under authorization; do not
count it as project progress by itself. This session made no commit.

## Verified (this session, system `python3` 3.14.4 with numpy 2.6.0, scipy
1.18.1, pytest 9.2.0; `/tmp/quant_venv/bin/python` no longer exists; offline/
committed fixtures only; `QUANT_ALLOW_HELDOUT` unset)

- Baseline four-guard set (`test_committed_json_artifacts_nondeterminism_guard`,
  `test_heldout_training_precondition_guard`,
  `test_heldout_durable_verdicts_guard`,
  `test_benchmark_alpha_sign_consistency_guard`): **36 passed in 4.00 s**,
  0 failed/errors/skipped.
- Regression + 2026 OOS set (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`,
  `test_capacity_normalization_all_artifacts_regression`,
  `test_capacity_sensitivity_normalized_regression`,
  `test_normalized_book_tsmom_artifacts_regression`,
  `test_2026_oos_sma_crossover`): **24 passed in 39.12 s**.
- New power-curve sensitivity guard
  (`test_sma_warmup_paired_full_sample_power_curve_sensitivity.py`):
  **15 passed in 0.27 s**. The guard pins the analysis to a fresh computation,
  pins the input/sibling hashes and bytes, includes negative controls for
  tampered analysis/SE/point-difference/interval-bound/sibling values,
  asserts strict monotonicity per protocol, pins summary counts, asserts the
  0.005 column matches the committed 11.8 sibling within tolerance, and
  asserts `no_bootstrap_rerun`, no RNG/`np.random`, and no input modification.
- Full warmup bootstrap suite (cold-warm, early-window, tail-window,
  tail minimum-effect, family-wise max-t, bootstrap CI, decomposition identity,
  flat-prefix sensitivity, full-sample minimum-effect, block-length
  sensitivity, new power-curve): **97 passed in 212.71 s** (0 failed/errors/
  skipped).
- Measurement reproducibility: re-running
  `scripts/analyze_sma_warmup_paired_full_sample_power_curve_sensitivity.py`
  with the committed input and sibling JSONs to a temporary output produced a
  byte-identical file (`cmp` clean; SHA-256
  `38d2a3e51c03759eb1a669b6acb45caa2a05161a234fdc5429dd3fe307afa9f2`,
  20294 bytes). Before/after hashes identical.
- `py_compile` clean on the new script and test; `git diff --check` exit 0.
- Carry prerequisite via `results/carry_data_gap_356/probe.py`:
  `gap_confirmed: true`, `real_carry_paths: []` (130 CSV files: 78 real-market,
  52 synthetic; 0 real-market files with carry, 27 synthetic files with carry;
  manifest unmodified).
- Working tree before this handoff: clean (`git status --short` empty); no
  tracked or untracked project changes beyond the environment snapshot
  described above. After writing this handoff, `git status --short` reports
  only `?? HANDOFF_SESSION_475.md`.

## Result (what the committed analysis reports)

All 72 grid entries are strictly increasing in `delta` within each protocol
(all six `power_monotone_on_grid = true`); all six
`power_at_0_005_matches_committed` are true; all 0.005 powers are approximately
the 5% false-positive rate; all 12 threshold crossings are above the 0.005
economic threshold; no protocol's 0.005 power reaches 0.80.

| Protocol | n_bars | se_12 | power at 0.005 | delta at power 0.50 | delta at power 0.80 |
|---|---:|---:|---:|---:|---:|
| train12_test12_step12 | 997 | 0.2264 | 0.0501 | 0.4436 | 0.6342 |
| train12_test6_step6 | 1110 | 0.3360 | 0.0500 | 0.6585 | 0.9414 |
| train18_test12_step12 | 995 | 0.2685 | 0.0500 | 0.5261 | 0.7521 |
| train24_test12_step12 | 747 | 0.2295 | 0.0501 | 0.4499 | 0.6431 |
| train30_test12_step12 | 745 | 0.3489 | 0.0500 | 0.6838 | 0.9775 |
| train36_test12_step12 | 498 | 0.3053 | 0.0500 | 0.5982 | 0.8552 |

The exact 0.50/0.80 crossings are at or below the committed `MDE_95` 50%/80%
half-widths by at most 3.9e-5 and 1.2e-6 respectively; the half-widths remain
the committed 11.8 reference values and the two quantities are reported
separately. The 0.005 column reproduces the committed 11.8
`power_detect_0_005` within `1e-12`, and the committed 12-bar standard errors,
point differences, interval bounds, and classifications match the 11.8 sibling
within `1e-12`. Interpretation: the full-sample 12-bar paired design cannot
resolve a 0.005 Sharpe difference at any studied protocol; its minimum
detectable differences are far above 0.005 and its power for 0.005 is
approximately the 5% size. This is a design/power limitation, not evidence
that any difference is zero or non-zero, and not evidence of profitability,
robustness, or production readiness.

Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
`overall_first_failure = c3_no_class_arm_would_support`; base capacity
hypothesis `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on criterion
3 (deflated alpha ratio 0.2597 < 0.5); falsification tally 64/64
`NOT SUPPORTED` (recorded, not re-opened).

## Remaining unresolved / standing constraints (unchanged)

1. No commit authorization was given by the user. The environment snapshot
   `e7cd46b` includes the session-474 files; this session made no commit. If a
   substantive commit is desired, explicit authorization is required. Do not
   commit research artifacts, handoffs, or docs as a substitute for
   authorization.
2. Carry data is still blocked offline (no `annualized_carry` in committed
   fixtures); the momentum fallback is invalid and must not be substituted.
3. Held-out 2024-12-31..2025-12-31 remains gated (`QUANT_ALLOW_HELDOUT` unset).
4. No V65/V66 authorization. The `resolution_floor` bisect appears complete
   per `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.
5. The early-window paired bootstrap is structurally `INSUFFICIENT_DATA`; do
   not "fix" it by proxy substitution or dropping structural zeros.
6. The full-sample design is underpowered for 0.005 by construction. Do not
   "fix" this by narrowing intervals, editing SEs, or changing the economic
   threshold; report the limitation.
7. The analysis uses normal approximations and per-protocol descriptive SEs,
   not a family-wise or multiplicity-adjusted test. Do not describe its output
   as family-wise significance.
8. The 0.005 power is approximately the 5% size and is not evidence that the
   true difference is zero or non-zero. Do not rewrite it as such.
9. The environment changed: `/tmp/quant_venv/bin/python` no longer exists. Use
   system `python3` (numpy 2.6.0, scipy 1.18.1, pytest 9.2.0) for verification.
10. The three recent commits (`e2067e8`, `255093e`, `e7cd46b`) have empty
    messages and are environment snapshots authored by `kilo-autonomous`; do
    not count them as substantive project progress. The substantive work is
    present in the tree and verified by the guards.

## Approaches already failed / not repeated

- Re-running any bootstrap or re-measuring a grid to seek a different label
  (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, pins, fixtures, engine, CLI defaults, or
  verdicts; committing without authorization.
- Re-running the `resolution_floor` bisect (appears complete).
- Re-opening closed falsifications (64/64).
- Treating the full-sample design as broken: it reproduces the committed paired
  JSON byte-for-byte and its wide intervals are a real power limitation, not a
  measurement defect.
- Treating low power as evidence that every difference is zero (or non-zero).
- Assuming monotone L-ordering: the sweep falsified that expectation for two
  protocols, so the pre-registration expectation was corrected rather than the
  data or results edited.
- Using the default `math.isclose` relative tolerance in cross-checks: a 1e-9
  tamper on a ~1.07 interval bound can be masked by the default
  `rel_tol=1e-9`; the generator forces `rel_tol=0.0` and the guard's
  interval-bound negative control pins this.
- Starting new research that is not authorized under the standing blockers.

## One precise next task (next agent)

1. Re-confirm the green baseline on the final tree:
   ```
   python3 -m pytest \
     skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
     skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
     skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
     skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
     -q -p no:cacheprovider --tb=short   # expect 36 passed
   python3 -m pytest \
     skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
     skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
     skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
     skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
     skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
     -q -p no:cacheprovider --tb=short   # expect 24 passed
   python3 -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_full_sample_power_curve_sensitivity.py \
     -q -p no:cacheprovider --tb=short   # expect 15 passed
   git diff --check                     # exit 0
   git status --short                   # expect clean
   python3 results/carry_data_gap_356/probe.py  # expect gap_confirmed: true, real_carry_paths: []
   ```
2. No bounded research task is available under the standing constraints.
   Report: baseline green, **no bounded research task available under current
   constraints**, standing constraints unchanged. Do not start new research,
   do not retry the closed 64/64 falsifications, do not tune
   thresholds/pins/fixtures/CLI defaults to force `SUPPORTED` or
   `FAMILY_WISE_DISTINGUISHABLE`, and do not weaken validation.
3. If one of these becomes true, pre-register before running and change no
   existing numeric artifact, default, pin, fixture, grid, CLI default, or
   verdict:
   - carry sourcing resolved with real carry data (offline/committed fixtures
     only);
   - `QUANT_ALLOW_HELDOUT` set with a `SUPPORTED` verdict under a fresh
     pre-registration for the held-out 2024-12-31..2025-12-31 window;
   - V65/V66 explicitly authorized;
   - a full clone plus explicit authorization enables a `resolution_floor`
     bisect.
4. If a new task is authorized, a natural next bounded step would be a
   descriptive power-curve sensitivity for the narrow post-warmup tail-window
   design (much smaller SEs than the full-sample design), clearly labeled as a
   separate per-protocol analysis with no pooling or family-wise upgrade. This
   is a candidate only if explicitly authorized; it is not started here.

(End of file - total 150 lines)
