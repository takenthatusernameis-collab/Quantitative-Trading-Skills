# n_trials diagnostic — findings summary

**Source pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_N_TRIALS_DIAGNOSTIC.md` (authored 2026-12-18, grid/criteria locked before any measurement).
**Executed:** 2026-12-20, from repo root, `env -u QUANT_ALLOW_HELDOUT python3 ... --json`.
**HEAD commit:** `3db93e7556902ca294021f9b8a2b0e4a473c633e`.
**Environment:** python 3.14.4, numpy 2.5.5, pandas 3.1.2.
**Outputs:** `results/n_trials_diag/*.json` (tracked scratch; no committed artifact modified; nothing committed).

## Committed reference (October capture, not modified)
`results/resolution_floor/cost_sweep_2500_5000_10000.json`, no_effect / bars=2500 / seed=7 / OOS path: `n_parameter_trials = 233`.

## Results (all at 2500 bars / seed 7 / no_effect / shipped cost regime unless noted)

| Variant (pre-registration §) | Command | Path | n_parameter_trials | Ratio vs 233 | min_detectable_sharpe | expected_max_sharpe | n_test_observations |
|---|---|---|---|---|---|---|---|
| Committed October (reference) | — | OOS | **233** | 1.00 | — | — | — |
| 2.1 baseline HEAD | `--sizes 2500 --paths out_of_sample` | OOS | **78** | 0.335 | 2.2098 | 1.2696 | 498 |
| 2.3a wf-window 3:2 | `--wf-windows 3:2` | walk_forward | **122** | 0.524 | 1.8706 | 1.3454 | 1706 |
| 2.3b wf-window 12:2 | `--wf-windows 12:2` | walk_forward | **138** | 0.592 | 1.5753 | 1.0669 | 1664 |
| 2.2 tsmom grid | `_diag_wrapper.py tsmom -- --sizes 2500 --paths out_of_sample` | OOS | **57** | 0.245 | — | — | — |
| 2.4 panel_warmup=True | `_diag_wrapper.py warmup -- --sizes 2500 --paths out_of_sample` | OOS | FAILED (traceback) | n/a | — | — | — |

Note: `baseline_head_2500_noeffect_wf.json` (walk_forward path, shipped WF config) independently confirms `n_parameter_trials=78`, matching the OOS path.

## Evaluation against pre-registration §4 criterion
A variant "explains" the reduction if its `n_parameter_trials` matches the committed 233 within ±5%, or if combining variants reproduces it.

- Baseline HEAD = 78 (0.335×): the ~3× reduction is confirmed at HEAD. ✗ does not match 233.
- wf-window 3:2 = 122, 12:2 = 138: window config raises trial count but neither reaches 233. ✗ window config alone does not explain it.
- tsmom grid = 57 (0.245×): fewer, not more. ✗ grid size alone cannot explain the higher *original* count.
- panel_warmup=True: variant could not be executed (wrapper traceback; `panel_warmup` is not forwardable through `_diag_wrapper.py`). Static code reading in the pre-registration noted `panel_warmup` (True vs False) does not change trial counts for either strategy on this data, so this is not expected to change the conclusion.
- No single variant matches 233 within ±5%. ✗ no single variant explains the reduction.

## Root cause (already identified by `git bisect`, `RESOLUTION_FLOOR_BISECT_RESULT.md`)
First metric-moving commit for the locked walk-forward command: `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`. It touches only `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`, shrinking `PARAM_GRID` from 4×4 periods (16 combos) to 2×2 (4 combos: `fast_period` [10,20] × `slow_period` [30,40]) and adding unused cost-sweep scaffolding. `measure_resolution_vs_sample_size.py` imports that example and uses `example.PARAM_GRID` as the shipped grid, so `n_parameter_trials` falls on every priceable window with no estimator change. Estimator formulas are untouched. Classification: intentional example/falsification scaffolding, not a regression. The same measurement path underlies the cost sweep, so this is the shared code-path explanation; the cost cells were not separately bisected.

The original October configuration (grid/window/warmup) is unrecoverable from available evidence because the October capture script commits (`42e7ebda…`, `6415fba1…`) and the Oct-era code are absent from this repo's shallow history (5 commits total; each of `walk_forward.py` and `measure_resolution_vs_sample_size.py` has a single in-repo commit `c8340d2`). Co-factor: environment drift (python 3.12.3→3.14.4, numpy 2.5.4→2.5.5, pandas 3.1.0→3.1.2).

## Conclusion
No measured variant reproduces the committed 233 trials within ±5%. The divergence is attributed to the intentional `PARAM_GRID` reduction (`4d09a205`) plus environment drift, not to a regression in the estimator.

## Disposition
- Preserve the HEAD captures in `results/resolution_floor_HEAD_20261218/` as the current, deterministic measurement (determinism confirmed by re-run: `no_effect/shipped/bars=2500/seed=7/OOS` → `min_detectable_sharpe=2.209791`, exact match).
- The committed October `results/resolution_floor/` captures remain the historical reference; they are NOT modified, overwritten, or deleted.
- No regeneration decision can be made in-repo; the provenance gap is documented here and in `comparison_HEAD_vs_October.md` / `OUTCOME.md`.
- No threshold, plausibility bound, criterion, pin, fixture, or CLI default changed; `QUANT_ALLOW_HELDOUT` unset throughout; no held-out evaluation; no V65; falsification tally 64/64 unchanged; nothing committed.
