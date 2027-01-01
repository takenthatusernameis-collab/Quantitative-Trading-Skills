# Handoff — session 471 (family-wise max-t regression guard; 2027-01-01)

## Task executed

1. Verified the task assigned in `HANDOFF_SESSION_470.md` item 3 (the
   descriptive minimum-effect / power analysis for the tail-window paired
   bootstrap). That work was already implemented and committed in
   `568bd81` (pre-registration, analysis script, committed JSON, and an
   8-test guard). I re-ran the guard: **8 passed in 0.08 s**, and confirmed the
   pinned values (one `DISTINGUISHABLE_FROM_ZERO` protocol, five
   `INCONCLUSIVE`, all MDE values below 0.005, power for a 0.005 effect at
   least 0.994). Do not redo that analysis.
2. Selected and executed the next high-value gap: the pre-registered
   family-wise max-t bootstrap
   (`PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT.md`, measurement script,
   and committed
   `WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json`) existed, but the guard
   required by its own section 8 (`tests/test_sma_warmup_paired_familywise_maxt.py`)
   was missing. Added that guard.

## What changed

- New untracked file:
  `skills/quantitative-backtesting/tests/test_sma_warmup_paired_familywise_maxt.py`
  (8 tests). It:
  - pins the committed family-wise JSON to a fresh in-memory `build_output()`
    with a 1e-12 absolute tolerance;
  - pins metadata hashes/bytes for the source and paired measurements, the
    bootstrap design (B=10,000, seed 20270101, 95%, L=12 primary, L=1/6/24
    sensitivity, studentized max-t, draw-index alignment, independent
    per-protocol streams, no cross-protocol dependence modeled);
  - reconciles per-protocol point differences, SEs, unadjusted percentile
    intervals, classifications, and warm/cold full-series hashes with
    `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`;
  - pins the primary max-t result and the L=1/6/24 sensitivity results;
  - includes negative controls for tampered global p, adjusted p,
    simultaneous CI, classification, paired hash, and source byte count;
  - asserts `build_output()` does not modify the source, paired, or output
    JSON files.

- No committed JSON, script, threshold, pin, fixture, grid, CLI default, or
  verdict was edited. Running the measurement script rewrote
  `WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json` byte-for-byte with the
  same SHA-256, so `git status` shows only the new untracked test file.

## Verified (this session, `/tmp/quant_venv/bin/python`, committed fixtures only)

- New family-wise guard: **8 passed in 19.38 s**.
- Paired/warmup suite (`test_sma_warmup_paired_cold_warm.py`,
  `test_sma_warmup_bootstrap_ci.py`, `test_sma_warmup_decomposition_identity.py`,
  `test_sma_warmup_flat_prefix_sensitivity.py`): **29 passed in 82.30 s**.
- Four-guard baseline (committed JSON nondeterminism, held-out training
  precondition, held-out durable verdicts, benchmark alpha sign consistency):
  **36 passed in 2.79 s**.
- Regression + 2026 OOS set (commodity fold3 pin sensitivity, capacity
  normalization, capacity sensitivity, normalized book TSMOM, 2026 OOS SMA
  crossover): **24 passed in 28.53 s**.
- Tail minimum-effect guard (prior assignment): **8 passed in 0.08 s**.
- Measurement reproducibility: re-running
  `scripts/measure_sma_warmup_paired_familywise_maxt.py` produced SHA-256
  `053b0e4eb60128a7add90e228699e40cff355a5bb5c15de68e2503798c84fa36`,
  identical to the committed artifact (before/after).
- `git diff --check` exit 0; `py_compile` clean on the new test.
- Working tree: only the new untracked test file. No tracked file modified.

## Result (what the committed family-wise measurement reports)

Primary 12-bar max-t across the six full-sample warm-minus-cold differences:

- Global adjusted p = `0.5708429157084292`; direct global p = same; Monte
  Carlo resolution `1/10001`.
- Simultaneous critical value c = `2.7022011904205048`.
- All six protocols `INCONCLUSIVE`; `distinguishable_protocols == []`.
- Per-protocol adjusted p: train24 `0.9998000199980002`, train36
  `0.9998000199980002`, train18 `0.9699030096990301`, train30
  `0.5708429157084292`, train12_test12 `1.0`, train12_test6_step6
  `0.8136186381361864`.
- Sensitivity L=1/6/24: all `INCONCLUSIVE`, no distinguishable protocols;
  global p `0.5225477452254774` / `0.5046495350464953` /
  `0.5046495350464953`, c `2.6437787303737723` / `2.65799558109647` /
  `2.7077967945067023`.

This is a descriptive multiplicity-adjusted uncertainty result under the
pre-registered max-t construction. It is not evidence of profitability,
robustness, or production readiness, and it does not guarantee exact family-wise
coverage: the six per-protocol bootstrap streams are independent and aligned by
draw index, so cross-protocol dependence from shared data/parameters/overlapping
periods is not modeled.

## Remaining unresolved / standing constraints

1. No commit authorization was given; the new guard is uncommitted. If
   authorization is granted, commit only
   `skills/quantitative-backtesting/tests/test_sma_warmup_paired_familywise_maxt.py`
   with a message such as `Add family-wise max-t regression guard`; otherwise
   report `git status --short`.
2. The full-sample paired cold-warm minimum-effect / power analysis is still
   missing. The committed full-sample 12-bar standard errors are
   0.226–0.349, so the 95% MDE is roughly 0.44–0.68 and power for a 0.005
   effect is negligible; a pre-registered descriptive analysis using the
   committed standard errors (no bootstrap rerun) would quantify this and
   complete the power picture alongside the tail minimum-effect analysis.
3. Carry data is still blocked offline (no `annualized_carry` in committed
   fixtures); momentum fallback is invalid and must not be substituted.
4. Held-out 2024-12-31..2025-12-31 remains gated (`QUANT_ALLOW_HELDOUT` unset).
5. No V65/V66 authorization. The `resolution_floor` bisect appears complete per
   `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.
6. The early-window paired bootstrap is structurally `INSUFFICIENT_DATA`; do
   not "fix" it by proxy substitution or dropping structural zeros.

## Approaches already failed / not repeated

- Re-running backtests or re-measuring grids to seek a different label
  (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, pins, fixtures, engine, CLI defaults, or
  verdicts; committing without authorization.
- Re-running the `resolution_floor` bisect (appears complete).
- Re-opening closed falsifications (64/64).
- Treating the family-wise measurement as broken: it reproduces the committed
  JSON byte-for-byte, so no repair was needed. The missing piece was only the
  regression guard.

## One precise next task (next agent)

1. If commit authorization is granted, commit only the new family-wise guard
   test file with a message such as `Add family-wise max-t regression guard`;
   otherwise leave it untracked and report `git status --short`.
2. On the final tree, re-run:
   ```
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_familywise_maxt.py \
     -q -p no:cacheprovider --tb=short   # expect 8 passed (~19 s)
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_cold_warm.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py \
     -q -p no:cacheprovider --tb=short   # expect 29 passed (~82 s)
   git diff --check                      # exit 0
   ```
3. Next high-value bounded task (pre-register before running; change no
   numeric artifact/default/pin/verdict): add a **descriptive minimum-effect /
   power analysis for the full-sample paired cold-warm bootstrap**, mirroring
   the completed tail-window analysis. Use the committed
   `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json` 12-bar standard errors and the
   same fixed definitions (`mde_95_50pct_power = z_975 * se`,
   `mde_95_80pct_power = (z_975 + z_80) * se`,
   `power_detect_0_005 = Phi(delta/se - z_975) + Phi(-delta/se - z_975)` with
   `delta = 0.005`), plus the same economic reading and multiplicity caveat.
   Expected result: all six MDEs are far above 0.005 and power for 0.005 is
   near zero, so the full-sample paired design cannot resolve a 0.005 Sharpe
   difference; report that as a finding, not a failure. Add a pre-registration,
   generator, committed JSON, and an 8-test-style guard that pins the JSON to
   a fresh computation and includes negative controls. Do not convert low power
   into evidence that every difference is zero, and do not claim profitability,
   robustness, or family-wise significance. If the analysis becomes a committed
   artifact, add a guard that pins it to a fresh build and that the full-sample
   paired JSON and source measurement hashes are unchanged.

4. If none of the standing blockers lifts and no new pre-registered task is
   authorized, record the green baseline and standing constraints unchanged and
   stop; do not weaken validation or tune thresholds/pins/fixtures to force
   `FAMILY_WISE_DISTINGUISHABLE` or `SUPPORTED`.

(End of file - total 92 lines)