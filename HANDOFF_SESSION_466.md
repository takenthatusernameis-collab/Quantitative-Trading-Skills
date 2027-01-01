# Handoff — session 466: pre-registered paired block-bootstrap for the warm-minus-cold full-sample Sharpe difference (2027-01-01)

## Task executed

Executed the high-value next task recommended in `HANDOFF_SESSION_465.md`:
a pre-registered paired block bootstrap for the warm-minus-cold full-sample
Sharpe difference. The pre-registration was written before the measurement ran.
No default, threshold, pin, fixture, grid, CLI default, or committed verdict
was changed; the source decomposition JSON and the companion bootstrap JSON
were not modified.

## What changed

New files (all under `skills/quantitative-backtesting/`):

- `PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md` (new) — pre-registered
  question, data/sample, full-sample pairing, statistic, paired two-level
  within-period circular moving-block bootstrap (L=1/6/12/24, B=10,000,
  seed 20270101, 95% percentile, same block indices for cold and warm in
  every draw, periods not resampled, blocks never cross period boundaries),
  decision rule, non-goals, reproduction, falsification criteria.
- `scripts/measure_sma_warmup_paired_cold_warm.py` (new) — measurement utility.
  Rebuilds the cold and warm full-sample series from the six committed
  walk-forward cells, verifies the warm pooled series equals the source
  decomposition's `full_returns`, and runs the paired bootstrap. Output:
  `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`.
- `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json` (new) — additive artifact.
  Result: all six point differences negative (warm full Sharpe below cold
  full Sharpe); all six primary 12-bar intervals include zero (INCONCLUSIVE);
  all sensitivity block lengths (1, 6, 12, 24) also include zero.
- `tests/test_sma_warmup_paired_cold_warm.py` (new, 9 tests) — pins committed
  JSON == fresh build; metadata and pre-registered design; cold/warm date and
  length pairing plus reconciliation with the source decomposition and the
  companion warm point estimate; primary L=12 equals the L=12 block entry and
  follows the pre-registered classification rule; sensitivity block lengths
  reported and self-classifying without overriding the primary; observed
  all-inconclusive result; negative controls for tampered CI bound, point
  difference, sample hash, and source hash.
- `WARMUP_SMA_CROSSOVER_ANALYSIS.md` (modified) — added section 11.5 with the
  paired result table, limits, and reproduction; added a cross-reference in
  section 11.3; added section 11.6 non-goals. No other section was changed.

## What was actually verified (this session, /tmp/quant_venv/bin/python, offline/committed fixtures only)

1. **New paired guard: 9 passed in 31.49 s.**
2. **Paired guard + adjacent warmup guards (bootstrap CI, decomposition identity, genuine-flat prefix sensitivity): 29 passed in 83.06 s.**
3. **Four-guard set: 36 passed in 2.77 s.**
4. **Regression guards + `test_2026_oos_sma_crossover`: 24 passed in 29.06 s.**
5. **Measurement reproducibility:** re-running the measurement rewrote the JSON
   with the identical SHA-256 `3da8bea9c63a10676eb793868aa2e5f5bca6514b50560134316036700a6241d7`
   (before/after), so the committed artifact is reproducible. Runtime 20.18 s.
6. `py_compile` clean on the new script and test; `git diff --check` exit 0.

## Result (what the committed measurement actually reports)

All six point differences are negative (warm full-sample Sharpe below cold
full-sample Sharpe), but every primary 12-bar interval includes zero and every
sensitivity interval (L=1/6/24) also includes zero. The paired difference is
therefore not statistically distinguishable from zero under this scheme. This is
a joint uncertainty statement for the realized difference; it does not
attribute the difference to warmup, the cold-start artifact, exposure
differences, or the walk-forward-selected parameter path, and it is not a
profitability, robustness, or production-readiness claim.

## What remains unresolved

- No commit (no commit authorization). The five intended paths are uncommitted;
  `git status --short` lists them as untracked/modified. `git diff --check`
  exit 0.
- The broad ~2 h suite was not re-run. The change is additive (one new
  measurement/script/test/artifact plus an analysis-doc section and a
  preregistration), and the focused guards, the 29-test warmup set, the
  36-test four-guard set, and the 24-test regression set pass.
- Environment: `/tmp/quant_venv` exists (Python 3.14.4, numpy 2.6.0, pandas
  3.1.2, scipy 1.18.1, pytest 9.2.0). `/tmp` is ephemeral; recreate the venv
  if it is gone.
- Standing blockers unchanged: carry data blocked offline; held-out
  2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED
  verdict); V65/V66 not authorized; falsification chain 64/64 closed (do not
  reopen); `resolution_floor` bisect appears complete.

## Approaches already failed / not repeated

- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or
  verdicts; committing without authorization — prohibited and not done.
- Re-opening closed falsifications (64/64) — not done.
- Re-running the `resolution_floor` bisect — not done (appears complete).

## One precise next task (next agent)

1. If commit authorization is granted, commit only the five intended paths
   (`PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md`,
   `scripts/measure_sma_warmup_paired_cold_warm.py`,
   `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`,
   `tests/test_sma_warmup_paired_cold_warm.py`,
   `WARMUP_SMA_CROSSOVER_ANALYSIS.md`) with a message such as
   `Add pre-registered paired warm-minus-cold bootstrap CI guard`; otherwise
   leave them untracked and report `git status --short`.
2. On the final tree, re-run the new guard plus the adjacent warmup guards:
   ```
   /tmp/quant_venv/bin/python -m pytest \
     tests/test_sma_warmup_paired_cold_warm.py \
     tests/test_sma_warmup_bootstrap_ci.py \
     tests/test_sma_warmup_decomposition_identity.py \
     tests/test_sma_warmup_flat_prefix_sensitivity.py \
     -q -p no:cacheprovider --tb=short   # expect 29 passed
   ```
   plus, if any tracked file changes, the 218-test fast matrix from
   `HANDOFF_SESSION_464.md`.
3. If continuing research, the next high-value task is either:
   (a) a pre-registered family-wise joint/max-statistic bootstrap across the
   six protocols for the paired difference (the current intervals are
   descriptive per-protocol intervals with no multiplicity adjustment), or
   (b) a pre-registered paired bootstrap restricted to the early window only
   (warm early minus cold early), which directly tests the cold-start artifact
   boundary. Pre-register the statistic, decision rule, block scheme, and
   non-goals before running, and add a guard that pins the committed JSON to a
   fresh build. Do not change any default, threshold, pin, fixture, grid, CLI
   default, or verdict.

Verification commands:
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_sma_warmup_paired_cold_warm.py \
  skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py \
  skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py \
  skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py \
  -q -p no:cacheprovider --tb=short   # 29 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short   # 36 passed
git diff --check                      # exit 0
/tmp/quant_venv/bin/python skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_cold_warm.py  # reproducible
```