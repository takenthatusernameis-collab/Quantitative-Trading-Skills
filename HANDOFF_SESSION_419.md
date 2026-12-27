# Handoff — session 419 (2026-12-27): verify and preserve the committed 2026 OOS fix; baseline green

## What changed

No source, metric, threshold, grid, fixture, or JSON-artifact change this session.

- The prior session's fix is already committed as `HEAD 232aa04` (blank message; authored by `kilo-autonomous`), containing:
  - `simple_momentum_hypothesis.py` restoration (date-split API, `include_walk_forward`, CRITERIA #5, `run_walk_forward_robustness`, `train_val_test_split`, engine/benchmark resolution, `_build_record`/`main` with `--output-json`).
  - `skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py` fixed-criteria pin.
- Working tree was clean before and after this session (`git status --short` empty before adding this handoff).
- Added this handoff file (untracked documentation only).

Note: `232aa04` has an empty commit subject/body. Do not amend/rebase or rewrite history without explicit authorization; the content is correct and the blank message is cosmetic.

## What was actually verified (this session)

- 2026 OOS guard: **5 passed** (`test_2026_oos_sma_crossover.py`).
- Four-guard set: **36 passed** (committed JSON nondeterminism, held-out training precondition, held-out durable verdicts, benchmark alpha-sign consistency).
- Benchmark-aware simple momentum (AAPL and AAPL/MSFT/GOOGL): **6 passed**.
- Capacity regression guards: **19 passed**.
- Root PIT + real-data guards: **16 passed**.
- Focused total: **82 passed** across the five sets above.
- Full regeneration: `python simple_momentum_hypothesis.py --output-json /tmp/smh_regen.json` exits 0.
  - Semantic diff vs committed `results/simple_momentum_hypothesis.json`, excluding `generated_at` and the additive `metrics.train_val_test_split`, is **equal** (`semantic_equal: True`).
  - Default record (example data) verdict: NOT SUPPORTED; its criteria are 1/2/3 FAIL, 4 PASS. This is **not** the 2026 OOS record — do not conflate the two artifacts.
  - The 2026 OOS record `results/2026_oos/2026_oos_record.json` remains: status `completed`, verdict **NOT SUPPORTED**, criteria 1/2/4 PASS, criterion 3 FAIL (deflated alpha ratio 0.2597 < 0.5; p=0.7403; 246 alpha obs; min detectable alpha 0.4070).
- `git diff --check`: exit 0.

## What remains unresolved

- 2026 primary remains **NOT SUPPORTED** (pre-registered, not a regression). Criterion 3 measures sample size/underpowering, not a failed strategy.
- Carry remains data-blocked offline (`load_data` does not add `annualized_carry`; momentum fallback is invalid and documented as not re-runnable).
- Held-out 2024-12-31..2025-12-31 never evaluated (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict triggers it).
- V65/V66 not authored. Full 2781-test gate (~2h) not re-run (deferred, not evidence of failure).
- `resolution_floor` bisect not runnable in the shallow clone.
- The committed default `results/simple_momentum_hypothesis.json` predates `metrics.train_val_test_split`; the regen delta is exactly that additive field plus `generated_at`. It was not overwritten.

## Approaches already tried / failed (do not repeat)

- Assuming the 2026 runner failure was transient: it was the deterministic API removal in `5ce325f`; the prior API restore is required and is now committed.
- Treating an explicit benchmark as the sole benchmark: wrong for the 2026 primary; explicit benchmark must be combined with strategy data.
- Preferring root `scripts/` for the engine: wrong; that directory lacks `run_backtest.py`; resolve by engine-file presence.
- Overwriting the committed default JSON to "match" regeneration: avoided; only an additive split field + timestamp differs.
- Re-running the full gate unchanged: deferred ~2h deterministic blocker, not a session task.
- Re-opening carry sourcing / held-out window / thresholds/grids/pins: prohibited or blocked.

## One precise next task (next agent)

Bounded, data-gated research follow-up (choose one, do not mix):

1. **2026 total-return variant (preferred if data exists):** check whether adjusted-close/dividend provenance for AAPL and MSFT is available offline for 2020-2026. If yes: author a new pre-registration stating the total-return hypothesis, the price-vs-total-return distinction, the 2026 test slice, costs, benchmarks, and falsification criteria — then run it without changing any existing threshold/grid/pin/artifact. If no real dividend data exists: document the exact data limitation and stop; do not substitute synthetic prices or claim a total-return result.
2. **Longer 2026 OOS window:** only with a new pre-registration and a pre-specified extension; do not tune fractions/params/costs/thresholds to force SUPPORT, and do not reopen closed falsifications (64/64) or the held-out window.

Stop conditions: if neither data nor authorization is available, re-confirm the green baseline and report "no bounded research task available under current constraints."

If a commit is explicitly authorized later: make a normal commit (not an amend/rebase) with a descriptive message; leave `232aa04` history intact.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py -q -p no:cacheprovider --tb=short   # 5 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py -q -p no:cacheprovider --tb=short  # 36 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_aapl.py skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py -q -p no:cacheprovider --tb=short  # 6 passed
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py -q -p no:cacheprovider --tb=short  # 19 passed
/tmp/quant_venv/bin/python -m pytest test_root_scripts_pit_bias_controls.py test_root_simple_momentum_real_aapl.py test_root_simple_momentum_real_googl.py test_root_simple_momentum_real_msft.py -q -p no:cacheprovider --tb=short  # 16 passed
/tmp/quant_venv/bin/python simple_momentum_hypothesis.py --output-json /tmp/smh_regen.json   # exit 0; semantic_equal True excluding generated_at + additive split field
git diff --check   # exit 0
git status --short # clean before this handoff; 1 untracked handoff file after it
```

Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4).