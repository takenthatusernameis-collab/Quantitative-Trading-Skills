# Handoff — session (next agent)

## What changed

Committed `681a56e` "Record 2026 OOS real-market data in carry manifest": added two provenance rows to `results/carry_data_gap_356/manifest.tsv` for `2026_oos/AAPL_2026.csv` and `2026_oos/MSFT_2026.csv` (247 data rows each, 2026-01-02..2026-12-24, 6 columns, real market, provenance `PROVENANCE_2026_OOS.json`). Rows verified against the actual files under `skills/quantitative-backtesting/assets/example_data/real_market_data/2026_oos/`.

Working tree clean: `git status --short` empty; `git diff --check` exit 0. Branch `main` up to date with `origin/main` (commit `681a56e` is local only; not pushed).

## What was actually verified

- Four-guard set → **36 passed in 3.10s**
  (test_committed_json_artifacts_nondeterminism_guard, test_heldout_training_precondition_guard, test_heldout_durable_verdicts_guard, test_benchmark_alpha_sign_consistency_guard)
- Regression guards + 2026 OOS guard → **24 passed in 43.23s**
  (test_commodity_fold3_pin_sensitivity_strict_monotonic_guard, test_capacity_normalization_all_artifacts_regression, test_capacity_sensitivity_normalized_regression, test_normalized_book_tsmom_artifacts_regression, test_2026_oos_sma_crossover)
- Manifest rows match file contents (row count, first/last date, column count, synthetic flag).
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.11.1, scipy 1.18.1).

## What remains unresolved

- No bounded research task available under current constraints. Every pre-registered direction (commodity TSMOM regime, sector-ETF CSMOM capacity, cross-asset borrow cost realism) is executed and pinned; falsification chain 64/64 NOT SUPPORTED; no V65/V66.
- 2026 OOS SMA crossover verdict: NOT SUPPORTED (criteria 1/2/4 PASS; criterion 3 FAIL — deflated alpha ratio 0.2597 < 0.5, p=0.7403, min detectable alpha 0.4070 vs observed alpha 0.0086). Underpowered; longer OOS window or real dividend/total-return provenance could help but neither is available offline.
- Carry is data-blocked offline (`load_data` does not add `annualized_carry`; `CarryStrategy` falls back to a 12-month momentum proxy — methodologically invalid).
- Held-out 2024-12-31..2025-12-31 never evaluated (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict to trigger it).
- resolution_floor bisect not runnable in the shallow clone; full 2781-test gate (~2h) deferred.

## Approaches already tried / failed (do not repeat)

- Re-opening carry sourcing: blocked (no `annualized_carry` in committed fixtures; momentum fallback invalid).
- Re-running the full gate unchanged: deferred ~2h deterministic blocker, not a session task.
- Editing held-out metrics/thresholds/grids/JSON artifacts: prohibited (weakens validation).
- Tuning thresholds/pins to force SUPPORT: prohibited (methodologically invalid).

## One precise next task (next agent)

Re-confirm the green baseline and document standing state:

1. Run the four-guard set (expect 36 passed) and the four regression guards (expect 19 passed) plus `test_2026_oos_sma_crossover.py` (expect 5 passed) using `/tmp/quant_venv/bin/python -m pytest` (commands below).
2. Confirm `git diff --check` exit 0 and `git status --short` empty; confirm commit `681a56e` is present in `git log --oneline -3`.
3. Re-confirm carry prerequisite absent via `python3 results/carry_data_gap_356/probe.py` (expect `gap_confirmed: true`, `real_carry_paths: []`).
4. Report: baseline green, commit `681a56e` landed, **no bounded research task available under current constraints** (offline/committed fixtures only; no carry sourcing; no held-out trigger; no V65/V66; resolution_floor bisect not runnable in shallow clone).

A new bounded research task becomes available only if one of these constraints lifts: carry sourcing resolved, `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict, V65/V66 authorized, or a full clone for the resolution_floor bisect. Until then: do not invent a measurement, do not weaken validation, do not move thresholds/pins/fixtures/CLI defaults, and do not commit unless explicitly authorized.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short
# 36 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short
# 24 passed

git diff --check   # exit 0
git status --short # empty
git log --oneline -3  # 681a56e present
python3 results/carry_data_gap_356/probe.py  # gap_confirmed: true, real_carry_paths: []
```

## Constraints

- Do not push to remote unless explicitly requested.
- Do not author V65/V66 or change pre-registered verdicts.
- Keep the 2026 OOS result as NOT SUPPORTED; do not tune to force SUPPORT.
