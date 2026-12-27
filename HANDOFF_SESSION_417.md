# Handoff — session 417 (2026-12-27): 2026 out-of-sample confirmatory test (pre-registered)

## What changed

Uncommitted (no commit authorization given). Six deliverables:

1. `PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md` — pre-registration written before any code/data change: fixed SMA 10/30 long/flat rule, 2020-01-02..2026-12-24 panel, date-defined train 2020-2023 / val 2024-2025 / test 2026, 2bp+1bp costs, impact 0.1, primary criteria 1-4 (fixed rule) on 2026, criterion 5 (walk-forward) as secondary whole-sample reading.
2. `skills/quantitative-backtesting/assets/example_data/real_market_data/2026_oos/` — AAPL_2026.csv and MSFT_2026.csv (247 rows each, 2026-01-02..2026-12-24, OHLCV, price-only) plus PROVENANCE_2026_OOS.json (source, fetch time, params, sha256, price-only limitation).
3. `run_2026_oos.py` — builds/validates combined panels, realizes the date split, runs the fixed-rule primary test, reports secondary walk-forward, writes `results/2026_oos/2026_oos_record.json` + `2026_oos_summary.md`.
4. `simple_momentum_hypothesis.py` — backward-compatible optional `train_frac/val_frac/test_frac` and `include_walk_forward` (defaults unchanged: 0.6/0.2/0.2, True). Also exposes `train_val_test_split` in the returned metrics. Default parity vs `results/simple_momentum_hypothesis.json` verified exact.
5. `skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py` — 5 tests: split boundaries, pinned metrics/verdict, record consistency, snapshot tampering (missing/altered), default-parity + include_walk_forward flag.
6. `results/2026_oos/` — 2026 OOS record + summary (NOT SUPPORTED).

No existing metric, threshold, grid, fixture, CLI default, or committed JSON artifact was modified. No commits made.

## What was actually verified

- 2026 OOS primary verdict: **NOT SUPPORTED** (criteria 1, 2, 4 PASS; criterion 3 FAIL).
  - Net 2026 test Sharpe: 0.7959 (>0, PASS)
  - Net 2026 test total return: +0.1675 (>0, PASS)
  - Deflated alpha ratio: 0.2597 (<0.5, FAIL); p=0.7403, 2 benchmarks, 247 test obs, min detectable alpha 0.4070 (beyond plausibility bound)
  - Capacity: 74,609,839 (>100,000, PASS)
  - Split: train 1006 (2020-01-02..2023-12-29), val 501 (2024-01-02..2025-12-30), test 247 (2026-01-02..2026-12-24); disjoint, chronological.
- Secondary walk-forward (whole sample): OOS Sharpe -0.2506, 37 periods (secondary only; in-window selection).
- Four-guard set: 36 passed in 3.10s.
- Capacity guards: 19 passed in 33.07s.
- 2026 guard: 5 passed in 11.33s.
- Real-data root guards (pit bias + real AAPL): 12 passed.
- Default parity: exact (sharpe/total_return match committed record).
- Mutation checks: missing/altered 2026 snapshot detected.
- `git diff --check`: exit 0. `git status --short`: 5 modified/untracked paths, no stray files.

## What remains unresolved

- Primary 2026 hypothesis NOT SUPPORTED because the multiple-benchmark deflated-alpha correction (2 benchmarks, 247 test obs) is not significant (ratio 0.2597). A larger OOS window, more benchmarks, or a longer horizon would be needed to resolve it; do not tune or re-run with changed fractions/params/costs.
- Carry remains data-blocked offline (no real point-in-time carry; synthetic inadmissible). Network is now reachable (Yahoo responds), but real carry/funding data has not been sourced.
- Held-out 2024-12-31..2025-12-31 remains gated (no SUPPORTED verdict to trigger it); do not reopen.
- resolution_floor bisect not runnable in the shallow clone; full 2781-test gate (~2h) not re-run (deferred, not evidence of failure).
- V65/V66 not authored; no data/pre-registration basis. Do not fabricate.
- All changes are uncommitted (no commit authorization given).

## Approaches already tried / failed (do not repeat)

- Re-opening carry sourcing offline: blocked (no `annualized_carry` in committed fixtures; momentum fallback invalid).
- Re-running the full 2781-test gate unchanged: ~2h deterministic blocker.
- Editing held-out metrics/thresholds/grids/JSON artifacts: prohibited.
- Re-opening closed falsifications (64/64), V65/V66, resolution_floor, §8.5, held-out: explicitly closed.
- (New) Presenting the 2026 positive Sharpe/return as a profitability claim: rejected — the deflated-alpha criterion failed, so the 2026 hypothesis is NOT SUPPORTED.

## One precise next task (next agent)

1. **With explicit commit authorization:** commit the uncommitted changes (simple_momentum_hypothesis.py; PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md; run_2026_oos.py; skills/.../2026_oos/ snapshot; skills/.../tests/test_2026_oos_sma_crossover.py; results/2026_oos/) with a message referencing the pre-registered 2026 OOS test and the NOT SUPPORTED verdict. Then re-run the 2026 guard (expect 5 passed) and the four-guard set (expect 36 passed), and confirm `git status --short` clean.
2. **Without commit authorization:** leave the working tree as-is; re-run the guards; hand off the diff plus this file.
3. Conditional higher-value follow-ups (only if data/network available and authorized): (a) a total-return variant of the 2026 test (requires dividend/adj_close provenance for 2020-2026); (b) real carry/funding provenance and a V66+ pre-registration; (c) a longer 2026+ OOS window to resolve the deflated-alpha underpowering. Do not tune to force SUPPORT; do not re-open closed lines.

## Verification commands

```
/tmp/quant_venv/bin/python run_2026_oos.py   # NOT SUPPORTED, criteria 1/2/4 PASS, 3 FAIL
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py -q -p no:cacheprovider --tb=short   # 5 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py -q -p no:cacheprovider --tb=short   # 36 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py -q -p no:cacheprovider --tb=short   # 19 passed
git diff --check   # exit 0
git status --short
```