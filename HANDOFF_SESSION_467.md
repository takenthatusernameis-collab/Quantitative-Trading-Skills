# Handoff — session 467: early-window measurement; paired early bootstrap structurally INSUFFICIENT_DATA (2027-01-01)

## Task executed

1. Executed the prior handoff assignment (`HANDOFF_SESSION_CURRENT.md` / `HANDOFF_SESSION_NEXT.md`): re-confirmed the green baseline on the constrained offline fixture set, then ran the carry gap probe.
2. Took the open high-value research item from `HANDOFF_SESSION_466.md` option (b): a pre-registered early-window warm-minus-cold measurement at the cold-start artifact boundary. The pre-registration was written before the measurement ran. No default, threshold, pin, fixture, grid, CLI default, or committed verdict was changed; the source decomposition JSON and the full-sample paired JSON were not modified.

## What changed

New files (all under `skills/quantitative-backtesting/`):

- `PREREGISTRATION_SMA_WARMUP_PAIRED_EARLY_WINDOW.md` (new) — pre-registered early-window question, sample/definition (first `W_i` bars per period where `W_i` is the committed leading exact-zero count in the cold returns), statistic, two-level paired circular moving-block scheme, warm-only descriptive companion, degenerate rule, decision rule, non-goals. No measured result values.
- `scripts/measure_sma_warmup_paired_early_window.py` (new) — measurement utility. Rebuilds early cold/warm slices from the six committed walk-forward cells, verifies the warm early pooled series equals the source decomposition `early_returns`, verifies the warm early Sharpe equals the source decomposition `early.sharpe`, computes the early difference, runs the paired and warm-only bootstraps, and writes `WARMUP_SMA_PAIRED_EARLY_WINDOW_BOOTSTRAP.json`.
- `WARMUP_SMA_PAIRED_EARLY_WINDOW_BOOTSTRAP.json` (new, additive artifact) — per-protocol early point estimates, per-period rows, paired bootstrap block lengths (all structurally `INSUFFICIENT_DATA`, `n_valid=0`), and a descriptive warm-only bootstrap.
- `tests/test_sma_warmup_paired_early_window.py` (new, 8 tests) — pins committed JSON == fresh build; metadata/pre-registration design; early slices vs source decomposition leading zeros and `early_returns`/`early.sharpe`; cold early exactly zero and degenerate; paired bootstrap structurally `INSUFFICIENT_DATA`; warm-only companion finite/consistent/descriptive and non-overriding; observed all-warm-only-intervals-include-zero; negative controls for tampered CI bound, point difference, paired classification, and source hash.
- `WARMUP_SMA_CROSSOVER_ANALYSIS.md` (modified) — added section 11.7 with the result table, reproduction, and limitations. No other section changed.

Root-cause fix in the new measurement script (not in any committed engine/verdict): the initial `_sharpe` treated a constant excess series as finite when `np.std` returned a denormal nonzero value after mean subtraction. For two protocols this produced fake Sharpes of about `9.27e16` and false `DISTINGUISHABLE_FROM_ZERO` paired intervals. Fixed by explicit constancy checks (`np.all(excess == excess[0])` in `_sharpe`, `_constant_rows` in the bootstrap valid masks). The re-run is clean: all paired early bootstraps are `INSUFFICIENT_DATA` with `n_valid=0`.

## What was actually verified (this session, /tmp/quant_venv/bin/python, offline/committed fixtures only, QUANT_ALLOW_HELDOUT unset)

- New early guard: **8 passed in 26.93 s.**
- New early guard + adjacent warmup guards (`test_sma_warmup_bootstrap_ci`, `test_sma_warmup_decomposition_identity`, `test_sma_warmup_flat_prefix_sensitivity`): **28 passed in 83.78 s.**
- Four-guard set (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`): **36 passed in 4.87 s.**
- Regression guards + `test_2026_oos_sma_crossover`: **24 passed in 41.00 s.**
- Baseline re-confirmed green (the prior assignment): same three sets above, plus `/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py` → `gap_confirmed: true`, `real_carry_paths: []` (78 real-market files, 0 with carry; 52 synthetic, 27 inadmissible with carry; manifest unmodified).
- Measurement reproducibility: re-running the measurement rewrote the JSON with identical SHA-256 `bd0b4140795d11dea756476e252485acf31e3f832ec1433ea080f7c2adfd016e` (before/after); runtime about 15 s.
- `py_compile` clean on the new script and test; `git diff --check` exit 0.
- Working tree: only `WARMUP_SMA_CROSSOVER_ANALYSIS.md` modified (53 insertions, section 11.7); four new files untracked. No committed JSON, verdict, threshold, pin, fixture, grid, or CLI default changed.

## Result (what the committed measurement actually reports)

Early window = first `W_i` bars per period (`W_i` = committed leading exact zeros of the cold returns). The early cold slice is exactly zero by construction, so the paired early-window bootstrap is structurally `INSUFFICIENT_DATA` in all six protocols (`n_valid=0` of 10,000 for every block length). The early point difference equals the warm early Sharpe under the measurement convention:

| Protocol | early bars | warm early | cold early | diff | paired 12-bar | warm-only 95% CI (L=12, descriptive) |
|---|---:|---:|---:|---:|---:|---:|
| train24_test12_step12 | 156 | -0.4455 | 0.0000 | -0.4455 | INSUFFICIENT_DATA (n_valid=0) | [-2.4735, 1.8381] |
| train36_test12_step12 | 96 | 0.0626 | 0.0000 | 0.0626 | INSUFFICIENT_DATA (n_valid=0) | [-2.4348, 2.9796] |
| train18_test12_step12 | 192 | -0.8584 | 0.0000 | -0.8584 | INSUFFICIENT_DATA (n_valid=0) | [-2.8532, 1.2439] |
| train30_test12_step12 | 144 | -1.8289 | 0.0000 | -1.8289 | INSUFFICIENT_DATA (n_valid=0) | [-4.1705, 0.6787] |
| train12_test12_step12 | 204 | 0.0162 | 0.0000 | 0.0162 | INSUFFICIENT_DATA (n_valid=0) | [-1.9288, 1.9794] |
| train12_test6_step6 | 479 | -0.6001 | 0.0000 | -0.6001 | INSUFFICIENT_DATA (n_valid=0) | [-1.8045, 0.6556] |

Every warm-only primary and sensitivity interval also includes zero. So the early-window difference is neither demonstrated nonzero nor demonstrated zero; the paired design is not identified because the cold early leg is a structural zero region, and the warm-only descriptive interval is consistent with no early-window effect. This does not establish profitability, robustness, family-wise significance, or production readiness.

## Standing state (unchanged)

- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with `overall_first_failure = c3_no_class_arm_would_support`; base capacity hypothesis `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3 (deflated alpha ratio 0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not re-opened).
- No commit authorization was given, so nothing was committed. The five intended paths are uncommitted (one modified tracked file, four untracked). `git status --short` lists exactly those five paths.
- Environment: `/tmp/quant_venv` (Python 3.14.4, numpy 2.6.0, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0); `/tmp` is ephemeral, recreate if gone. System python3 lacks scipy.

## Remaining unresolved / standing blockers (no new blocker created)

- Carry data blocked offline: no `annualized_carry` in committed fixtures; momentum fallback invalid (documented; no fabrication or proxy substitution).
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict under a fresh pre-registration.
- No V65/V66 authorization.
- `resolution_floor` bisect appears already complete per `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.
- The early-window paired bootstrap is now known to be structurally unidentified for these six protocols; do not "fix" that by switching the cold leg to a proxy or by dropping the zeros.

## Approaches already failed / not repeated

- Re-running the backtest or re-measuring the full-sample isolation grid to seek a different label (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or verdicts; committing without authorization.
- Re-running the `resolution_floor` bisect (appears complete).
- Re-opening closed falsifications (64/64).
- The first early-window measurement run produced spurious `9.27e16` Sharpes for `train12_test12_step12` and `train12_test6_step6` from the constant-excess denormal-std issue; that was fixed in the new script by explicit constancy checks, then re-run. Do not reintroduce a `std == 0`-only degeneracy test.

## One precise next task (next agent)

1. If commit authorization is granted, commit only these five paths with a descriptive message such as `Add pre-registered early-window warm-cold measurement and degenerate paired guard`; otherwise leave them uncommitted and report `git status --short`.
2. On the final tree, re-run:
   ```
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_early_window.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py \
     -q -p no:cacheprovider --tb=short   # expect 28 passed
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
     skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
     skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
     skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
     -q -p no:cacheprovider --tb=short   # expect 36 passed
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
     skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
     skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
     skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
     skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
     -q -p no:cacheprovider --tb=short   # expect 24 passed
   /tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py  # gap_confirmed true, real_carry_paths []
   git diff --check   # exit 0
   ```
3. If continuing research, the next high-value bounded task is a **pre-registered paired bootstrap restricted to the post-warmup tail** (cold tail vs warm tail, using the same `W_i` per period and the same two-level within-period circular block scheme). The cold tail is non-degenerate (real returns, with per-bar agreement to warm tail <=3e-4), so this is identifiable; it tests whether any full-sample warm-minus-cold difference is a tail effect or is dominated by the structural early-window zeros. Pre-register the statistic, decision rule, block scheme, and non-goals before running, add a guard that pins the committed JSON to a fresh build, and do not change any default, threshold, pin, fixture, grid, CLI default, or verdict. Expect a small/near-zero tail difference and an inconclusive interval; report that as a finding, not a failure.
4. If none of the standing blockers lifts and no new pre-registered task is authorized, record the green baseline and standing constraints unchanged and stop; do not weaken validation or tune thresholds/pins/fixtures to force SUPPORTED.