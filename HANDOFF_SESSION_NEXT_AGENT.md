# Handoff — next agent task: COMMIT + VERIFY the new capacity_sensitivity guard, then pick the next bounded gap

## State of play (this session)

The previous agent's assigned task — the normalized-book TSMOM regression guard (`test_normalized_book_tsmom_artifacts_regression.py`) — is **complete and committed** (HEAD `755faac`, tree was clean at session start).

This session added a second, bounded regression guard:
- **NEW (uncommitted):** `skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py`
  - Locks `results_capacity/capacity_sensitivity.json` against a return to stale raw-unit TSMOM values (capacity_book ≈ 3,182,491 / oos_sharpe ≈ 1.0883), mirroring the existing normalized-book guard.
  - 4 tests: file structure, no stale capacity_book, no stale oos_sharpe, all-points-normalized positive assertion.
  - Detector sanity-checked: catches `3,182,491.0` / `1.0883`, does not flag normalized values (e.g. 9,547,472.26 / 0.8989).

## What was actually verified (evidence)

- `python3 test_capacity_sensitivity_normalized_regression.py`: 4/4 passed.
- `python3 test_normalized_book_tsmom_artifacts_regression.py`: 4/4 passed.
- `python3 -m pytest <both guard files> -q`: 8 passed in 0.10s (pytest-compatible).
- Focused regression slice: 83 passed, 11 skipped in 15.34s (green).
- `git status`: clean EXCEPT 1 new untracked file (`test_capacity_sensitivity_normalized_regression.py`). Nothing committed this session.
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no threshold/pin/fixture/CLI-default changes; no `panel_warmup` flip; no validation weakened.

## What remains unresolved

- The new guard file is **untracked and uncommitted** (constraint: no commits unless explicitly asked). It is not durable until committed.
- Chronology-locked / blocked (do NOT reopen): resolution_floor code triage (absent October commits, no numpy/pandas — see `HANDOFF_SESSION_BLOCKED.md`); §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py` (gated); no V65; falsification tally 64/64 NOT SUPPORTED.

## One precise next task

**If explicitly authorized to commit:**
1. `git add skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py`
2. `git commit -m "test(quant): regression guard for normalized capacity_sensitivity.json"`
3. Re-run both guards + focused slice to confirm green:
   `python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short`

**If NOT authorized to commit:** leave the tree with the 1 untracked guard file and select a new bounded methodological gap (honesty/robustness/reproducibility, not another strategy falsification test). Do NOT reopen resolution_floor / held-out / §8.5 / V65.

## Approaches already failed / avoided (do not repeat)

- Re-doing the 47-file benchmark_aware_real reproducibility sweep (complete, all green).
- Adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Re-opening resolution_floor triage / §8.5 / held-out (chronology-locked or gated).
- Speculative edits to `walk_forward.py` / `measure_resolution_vs_sample_size.py`.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
