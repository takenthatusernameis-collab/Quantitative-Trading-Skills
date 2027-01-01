# Handoff — session 465: bootstrap guard added; pre-registered block-bootstrap result closed (2027-01-01)

## Task executed

Completed the high-value task recommended in `HANDOFF_SESSION_464.md`: the
pre-registered block-bootstrap confidence intervals for the SMA-warmup early/full
Sharpes. On arrival, the pre-registration
(`PREREGISTRATION_SMA_WARMUP_BOOTSTRAP_CI.md`), measurement
(`scripts/measure_sma_warmup_bootstrap_ci.py`), and committed results
(`WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json`) already existed from an unlogged
session, but `WARMUP_SMA_CROSSOVER_ANALYSIS.md` section 11 claimed a 9-test
guard (`tests/test_sma_warmup_bootstrap_ci.py`) that did not exist. Added the
missing 9-test guard. No default, threshold, pin, fixture, grid, CLI default, or
committed verdict was changed; the committed JSON was not edited and the base
decomposition JSON was not modified.

## What changed

- `skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py` (new,
  9 tests). It pins:
  1. committed JSON == fresh in-memory `build_output()` (recursive exact
     equality, including all block-length intervals and metadata);
  2. metadata design: measurement-only, preregistration/source filenames,
     source SHA-256 and byte count, B=10,000, seed 20270101, 95% percentile,
     primary L=12, sensitivity L=1/6/24, no bias correction/studentization,
     PCG64, decision-rule text, non-goals;
  3. preregistration is present and pre-registered, with the method, seed,
     B, block length, classifications, two-level/within-period scheme, no
     multiplicity adjustment, and the non-assertion of either outcome;
  4. all six protocols and twelve windows match the source decomposition's
     bar counts, period counts, and 252 annualization;
  5. every window's point Sharpe matches the source decomposition and early
     per-period bar counts equal the source `leading_zero_bars_per_period`;
  6. primary interval equals the L=12 block entry and follows the
     pre-registered classification rule;
  7. all four block lengths are reported, valid, self-classifying, and the
     primary does not override the L=12 entry;
  8. the pre-registered result is 12/12 `INCONCLUSIVE` with every primary and
     sensitivity interval containing zero;
  9. negative controls: tampering with a CI bound or the source hash makes the
     committed-vs-fresh comparison fail.

## What was actually verified (this session, not taken on prior reports)

1. **New guard: 9 passed in 17.83 s.**
   ```
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py \
     -q -p no:cacheprovider --tb=short
   # 9 passed
   ```
2. **Measurement reproducibility:** the measurement ran clean in 17.63 s and
   rewrote `WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json` with the identical SHA-256
   `eba9ce05220bad93321bb19b1f5afcd6b7c4fffde8a2d91824001344709f51c0`
   (before/after), so the committed artifact is reproducible from the committed
   source measurement.
3. **Adjacent warmup guards: 11 passed in 35.12 s** —
   `test_sma_warmup_decomposition_identity.py` (4) plus
   `test_sma_warmup_flat_prefix_sensitivity.py` (7).
4. `py_compile` clean on the new test; `git diff --check` exit 0.
5. `git status --short` shows only the new untracked test file; the bootstrap
   JSON is byte-identical to HEAD (no diff) and the analysis doc needs no edit
   because its section 11 claim is now true.
6. First guard run had 2 failures, both **test-authoring bugs, not measurement
   defects**: the metadata percentile is `2.500000000000002` because the
   script computes `(1 - 0.95) / 2 * 100`, and the preregistration text wraps
   "does not assert either / outcome in advance" across a line. Fixed by
   numeric tolerance for the percentile and separate substring assertions for
   the wrapped text. The guard still pins the design and result; do not "fix"
   these by changing the preregistration's percentile or prose.

Result (what the committed measurement actually reports): all 12 primary
12-bar intervals include zero (`INCONCLUSIVE`); all 24 early/full sensitivity
intervals across L=1/6/24 also include zero. Early point Sharpes range from
-1.8289 (train30) to +0.0626 (train36); full-sample point Sharpes from -0.0260
(train24) to +0.9980 (train36). The negative early Sharpe is not resolved from
flat at the 95% level, and neither is any full-sample warm Sharpe. This is a
statistical-uncertainty statement, not evidence that any Sharpe is zero, and
not a profitability/robustness/production-readiness claim. The bootstrap
pre-registration explicitly does not test the cold-vs-warm difference.

## What remains unresolved

- No commit (no commit authorization). The only working-tree change is the new
  untracked test file; `git diff`/`git status` are the handoff state.
- The broad ~2 h suite was not re-run. The change is additive (one test file,
  no engine/threshold/grid/fixture/verdict changes), and the new guard plus
  adjacent warmup guards pass.
- Environment: `/tmp/quant_venv` was recreated this session with Python 3.14.4,
  numpy 2.6.0, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0. System `python3`
  currently has no numpy/pandas/pytest. `/tmp` is ephemeral; recreate the venv
  if it is gone. The bootstrap measurement is reproducible in this venv and
  produces the committed bytes.
- Standing blockers unchanged: carry data offline; held-out 2024-12-31..2025-12-31
  gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); V65/V66 not
  authorized; falsification chain 64/64 closed (do not reopen);
  `resolution_floor` bisect appears complete.
- The bootstrap is a single-protocol-family descriptive uncertainty analysis.
  It does not test the cold-vs-warm difference, parameter/model selection
  uncertainty, regime shifts, or family-wise multiplicity, by design.

## Approaches already failed / not repeated

- Two initial guard failures were assertion bugs (float percentile representation
  and a line-wrapped preregistration phrase). They were fixed by narrowing the
  assertions to the actual pre-registered values, not by weakening the guard,
  changing the measurement, or editing the committed JSON.
- Re-running the ~2 h broad suite without a concrete new cause — not done; the
  additive test plus adjacent guards is sufficient verification for this change.
- Changing `panel_warmup`, thresholds/pins/fixtures/CLI defaults, or reopening
  closed falsifications — prohibited and not done.
- Editing the committed bootstrap JSON or source measurement — not done; the
  guard's job is to prove the committed artifact equals a fresh build.

## One precise next task (next agent)

1. If commit authorization is granted, commit only
   `skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py`
   with a message such as `Add pre-registered SMA-warmup block-bootstrap CI guard`;
   otherwise leave it untracked and report `git status --short` and the file.
   Do not commit unrelated files or revert the test to hide a guard failure.
2. On the final tree, re-run the new guard and the adjacent warmup guards:
   ```
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py \
     -q -p no:cacheprovider --tb=short
   # expect 20 passed (9 + 4 + 7)
   ```
   plus, if any tracked file changes, the 218-test fast matrix from
   `HANDOFF_SESSION_464.md`.
3. If continuing research, the next high-value pre-registered task is a
   **paired block bootstrap for the warm-minus-cold full-sample Sharpe
   difference**: same six protocols, same two-level within-period circular
   moving-block scheme (L=1/6/12/24, B=10,000, seed 20270101, 95% percentile),
   with the cold and warm segments resampled jointly within each test period
   so the paired difference keeps the period's realized pairing. Pre-register
   the difference statistic, decision rule (CI excludes 0 →
   `DISTINGUISHABLE_FROM_FLAT`, else `INCONCLUSIVE`, degenerate →
   `INSUFFICIENT_DATA`), and non-goals before running; add a guard that pins
   the committed JSON to a fresh build and that the difference equals warm
   minus cold on the same decomposition. This directly tests the limitation
   recorded in analysis section 11.3 ("not a cold-vs-warm paired test") and
   section 6. Do not change any default, threshold, pin, fixture, or verdict.
   If a paired bootstrap is judged too heavy, the fallback is a pre-registered
   paired block bootstrap only for the full-sample difference at L=12 with the
   same seed, reported with the same decision rule and no multiplicity claim.