# Handoff — session 418 (2026-12-27): restore broken 2026 OOS API and regeneration path

## What changed

Uncommitted (no commit authorization given). Two files:

1. `simple_momentum_hypothesis.py`
   - Restored the date-split API removed by commit `5ce325f`:
     `run_hypothesis_test(..., train_frac, val_frac, test_frac, include_walk_forward)`,
     the fifth `CRITERIA` entry `walk_forward_oos_sharpe_gt_zero`, and the
     `run_walk_forward_robustness` layer (constants, function, criterion-5
     append, `walk_forward` in the result, `train_val_test_split` in metrics).
   - Added `_scripts_dir()`, which resolves the directory containing
     `run_backtest.py` instead of preferring the root's unrelated `scripts/`
     helper directory (which lacks the engine and caused `FileNotFoundError`).
   - Fixed explicit-benchmark handling: an explicit benchmark is combined with
     the strategy data (deduplicated), restoring the two-benchmark deflated-alpha
     set used by the 2026 primary. `5ce325f` treated it as the sole benchmark,
     which produced `deflated_alpha=None` and a silent `N/A` criterion 3.
   - Restored `_resolve_benchmarks_for_record` / `_build_record` and the prior
     `main()` with `--output-json` and the correct skill-asset path.
     `5ce325f` had removed the record builder and pointed `main()` at a
     nonexistent `repo/assets/...` path, so the documented regeneration command
     failed.
2. `skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py`
   - Pinned the 2026 primary criterion names to the pre-registered fixed four,
     preventing a silent swap to `BENCHMARK_CRITERIA`.

No thresholds, grids, fixtures, data, or committed JSON metrics were changed.

## What was actually verified

- 2026 OOS guard (`test_2026_oos_sma_crossover.py`): **5 passed** — split
  boundaries, pinned metrics/verdict, record consistency, snapshot tampering,
  default parity (4 criteria without WF, 5 with WF; committed metrics;
  0.6/0.2/0.2 split sizes), and the new fixed-criteria pin.
- Four-guard set: **36 passed**.
- Benchmark-aware simple momentum (AAPL real and AAPL/MSFT/GOOGL triple):
  **6 passed** (four `BENCHMARK_CRITERIA`, pinned NOT SUPPORTED).
- Capacity regression guards: **19 passed**.
- Root PIT + real AAPL/MSFT/GOOGL guards: **16 passed**.
- Full regeneration: `python simple_momentum_hypothesis.py --output-json
  /tmp/smh_regen.json` exits 0 and writes the complete record (headline +
  walk-forward + four sweeps). Semantic diff vs committed
  `results/simple_momentum_hypothesis.json` excluding `generated_at`: one
  additive field, `metrics.train_val_test_split`; all metrics, criteria,
  verdict, walk-forward numbers, and sweeps match.
- `git diff --check`: exit 0. `git status --short`: 2 modified files, no
  untracked/stray files.
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4).

## What remains unresolved

- The fix is uncommitted. No commit authorization was given, so per the
  handoff rule I did not commit.
- The 2026 primary remains **NOT SUPPORTED** (criteria 1/2/4 PASS, criterion 3
  FAIL: deflated alpha ratio 0.2597 < 0.5; p=0.7403, 2 benchmarks, 247 test
  obs, min detectable alpha 0.4070). This is a pre-registered result, not a
  regression.
- Carry remains data-blocked offline; held-out 2024-12-31..2025-12-31 remains
  gated; V65/V66 not authored; full 2781-test gate (~2h) not re-run (deferred,
  not evidence of failure).
- The committed `results/simple_momentum_hypothesis.json` predates the additive
  `metrics.train_val_test_split` field; its numbers match the current
  regeneration exactly except `generated_at` and that field. I did not overwrite
  the committed artifact.
- Commit `5ce325f`'s removal of the API/record builder was the root cause; do
  not re-apply that refactor.

## Approaches already tried / failed (do not repeat)

- Assuming the 2026 runner failure was transient: it was a deterministic API
  removal in `5ce325f`; restoring the prior API was required.
- Treating an explicit benchmark as the sole benchmark: wrong for the 2026
  primary (it suppressed the two-benchmark deflated alpha); fixed by combining
  strategy data + explicit benchmark.
- Preferring `<root>/scripts` because it exists: wrong; that directory holds
  unrelated fetch/generate helpers and lacks `run_backtest.py`; resolve by
  engine-file presence.
- Overwriting the committed JSON to "match" regeneration: avoided; the only
  delta is an additive split field and a timestamp.

## One precise next task (next agent)

1. If explicitly authorized: commit the two modified files
   (`simple_momentum_hypothesis.py`,
   `skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py`) with
   a message such as "Restore 2026 OOS split/walk-forward API and regeneration
   path (fixes 5ce325f regression)"; then re-run the 2026 guard (expect 5
   passed), the four-guard set (expect 36), and `git diff --check` /
   `git status --short` (expect clean). If not authorized: leave the working
   tree as-is and hand off this diff plus this file.
2. Separate, pre-registered research follow-up (only if data/network/authorization
   allow): a total-return variant of the 2026 SMA test using adjusted-close/
   dividend provenance for 2020-2026, or a longer OOS window to resolve the
   deflated-alpha underpowering. Do not tune fractions/params/costs/thresholds
   to force SUPPORT, and do not reopen closed falsifications (64/64) or the
   held-out window.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py -q -p no:cacheprovider --tb=short   # 5 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py -q -p no:cacheprovider --tb=short  # 36 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_aapl.py skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py -q -p no:cacheprovider --tb=short  # 6 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py -q -p no:cacheprovider --tb=short  # 19 passed
/tmp/quant_venv/bin/python -m pytest test_root_scripts_pit_bias_controls.py test_root_simple_momentum_real_aapl.py test_root_simple_momentum_real_googl.py test_root_simple_momentum_real_msft.py -q -p no:cacheprovider --tb=short  # 16 passed
/tmp/quant_venv/bin/python simple_momentum_hypothesis.py --output-json /tmp/smh_regen.json  # exit 0; semantic diff vs committed JSON only additive train_val_test_split + generated_at
git diff --check   # exit 0
git status --short # 2 modified files
```