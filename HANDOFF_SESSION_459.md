# Handoff — session 459: committed hypothesis record aligned with its generator; reproducibility guard added and negative-tested

## What changed (this session)

- Regenerated the committed `results/simple_momentum_hypothesis.json` with the
  current root generator (`simple_momentum_hypothesis.py --output-json
  results/simple_momentum_hypothesis.json`).
  - Diff vs `HEAD`: 29 insertions, 1 deletion.
  - Exactly two changes: `generated_at` refresh (allowlisted wall-clock field)
    and a new `metrics.train_val_test_split` block (train 302 / val 100 / test
    102 rows, chronological and disjoint).
  - Every other field, including all numeric metrics, criteria, sweeps, and
    verdicts, is byte-identical after removing `generated_at` (verified by a
    scripted recursive diff: exactly 1 differing key, the added split block).
  - The committed record was a legacy snapshot predating the split key that
    the current script now emits; it is now reproducible from the generator.
- Added `skills/quantitative-backtesting/tests/test_simple_momentum_hypothesis_reproducibility_guard.py`
  (1 test). It runs the root script to a temp `--output-json`, asserts the
  committed record equals the fresh run modulo `generated_at`, and asserts the
  `metrics.train_val_test_split` key is present so a silent rollback to the
  legacy schema fails with a clear message.
- No source, engine, threshold, grid, fixture, CLI default, committed verdict,
  or other committed metric was modified. No commit was made (no commit
  authorization).
- Note for the next agent: session 457's triple-test isolation fix and the
  `results/gate_serial_455/` green records are present in the tree.

## What was actually verified (this session)

Environment: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0,
pandas 3.1.2, scipy 1.18.1, pytest 9.2.0), offline/committed fixtures only,
`QUANT_ALLOW_HELDOUT` unset. The venv was absent at session start and was
recreated with those exact versions.

| Check | Result | Time |
|---|---|---|
| New reproducibility guard alone | 1 passed | 15.8s |
| New guard vs `HEAD` legacy JSON (negative control) | 1 failed with the expected legacy-schema message | 15.7s |
| New guard after restoring the regenerated record | 1 passed | 15.8s |
| Fast matrix with new guard (22 files) | **207 passed**, 0 failed/errors/skipped | 106.12s |
| Split-flag batch (11 files, incl. `test_simple_momentum_hypothesis.py`) | **82 passed**, 0 failed/errors/skipped | 148.11s |
| Nondeterminism guard + reproducibility guard together | **7 passed** | 15.87s |
| `git diff --check` | exit 0 | — |
| `git status --short` | `M results/simple_momentum_hypothesis.json`, `?? .../test_simple_momentum_hypothesis_reproducibility_guard.py` | — |

Reporting correction (not a test change): the "211" fast-matrix subtotal in
`HANDOFF_SESSION_457.md` double-counts `test_2026_oos_sma_crossover.py` (5
tests), which appears in both the 24-test regression set and the 116-test
broader OOS set. The unique fast-matrix total is 206; with the new guard it is
207. This handoff reports unique counts.

## What remains unresolved

- Standing blockers unchanged: carry data blocked offline (no
  `annualized_carry` fixture); held-out 2024-12-31..2025-12-31 gated
  (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict under a fresh
  pre-registration); no V65/V66 authorization; V70 execution authorization-gated
  (ascending-order V69 reproduction ready if authorized); `resolution_floor`
  bisect appears complete (do not retry without new evidence); 64/64
  falsifications closed (do not re-open).
- The broad suite was green before this regeneration (2866 passed / 18 skipped
  per `HANDOFF_SESSION_457.md`, gate 455). A post-regeneration broad run is the
  remaining verification owed by session 458's step 4, including a tracked-file
  snapshot sweep to identify any other test-induced artifact writes.
- Commit authorization was not given; the regeneration and guard are left
  uncommitted.

## Approaches already failed / avoided (do not repeat)

- Blindly regenerating the committed JSON without a diff/impact check; the diff
  was checked first and touched only the timestamp/split block.
- Editing/weakening/skipping tests or tuning thresholds/pins/fixtures/CLI
  defaults/verdicts to force a different result.
- Re-running the four documented slow files (already green per gate 453).
- Re-running the `resolution_floor` bisect or the closed 64/64 falsifications.
- Re-running the broad suite a third time without a concrete new cause (the
  order-dependent failure was fixed deterministically in session 457).

## One precise next task (next agent)

**Post-regeneration broad-suite verification with a tracked-file hash watcher**
(~2 hours, run alone; no other heavy suites batched):

1. Snapshot tracked-file hashes before the run:
   `git ls-files -z | xargs -0 sha256sum > /tmp/tracked_before.sha256`
2. Run the broad suite alone under `/tmp/quant_venv/bin/python`, offline
   fixtures only, `QUANT_ALLOW_HELDOUT` unset, with the four documented slow
   files ignored (consistent with gate 455):
   ```
   /tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests -q \
     -p no:cacheprovider --tb=short \
     --ignore=skills/quantitative-backtesting/tests/test_walk_forward.py \
     --ignore=skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py \
     --ignore=skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
     --ignore=skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py
   ```
3. Snapshot hashes after the run and diff against `/tmp/tracked_before.sha256`.
   Expected: no tracked-file modifications. If any appear, identify the test
   writer, fix or document it; do not regenerate or weaken artifacts to hide
   it.
4. Record `results/gate_serial_459/manifest.tsv`, `SUMMARY.md`, and the log.
   If green: note the V69 sha
   `6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`,
   the 207/82 fast results, and the clean hash diff. If red on the same
   order-dependent file: re-check the session 457 fix; do not force green.
5. If commit authorization is granted, commit only the intended files
   (`results/simple_momentum_hypothesis.json`, the new guard test) after
   `git status --short`, `git diff`, and `git diff --check` (exit 0). If not,
   leave them uncommitted and report the exact diff.

Fallback if a full 2-hour broad run is unavailable: re-run the fast matrix
(207 passed) and the split-flag batch (82 passed) above and treat the broad
verification as outstanding with the hash-watcher recipe.

Verification commands:

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_negative_controls.py \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_isolation_decomposition_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_impact_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_joint_cost_impact.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_2026_oos_total_return.py \
  skills/quantitative-backtesting/tests/test_data_loader.py \
  skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py \
  skills/quantitative-backtesting/tests/test_v69_provenance_record_consistency.py \
  skills/quantitative-backtesting/tests/test_v70_section4_cell_order_resolution.py \
  skills/quantitative-backtesting/tests/test_simple_momentum_hypothesis_reproducibility_guard.py \
  -q -p no:cacheprovider --tb=short                      # 207 passed

git diff --check                                         # exit 0
git status --short                                       # M JSON, ?? new guard
```

No commit was made (no commit authorization).