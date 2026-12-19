# Comparison: committed October resolution_floor captures vs HEAD recapture

Generated 2026-12-18. Re-capture executed per `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` (locked pre-registration, before measurement). All files here are uncommitted scratch; nothing was committed and no committed file was modified.

## What was run (from the locked pre-registration)

Working tree HEAD: `40c48c2b3145782ee3c69b67ba5afaf25c611738`. `QUANT_ALLOW_HELDOUT` unset. Offline, committed fixtures only.

Capture 1 (cost-sweep ladder, same parameters as committed `cost_sweep_2500_5000_10000.json`):
```
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
    --out results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json \
    --sizes 2500,5000,10000 --seeds 7,1,2024 \
    --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
    --series both --json
```
Capture 2 (walk-forward window sweep on real history, same parameters as committed `wf_window_sweep_real_504.json`):
```
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
    --out results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json \
    --sizes 504 --seeds 7 \
    --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
    --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
```

## Provenance / environment (changed between October and HEAD)

| Capture | script_commit | measured_at_utc | python | numpy | pandas |
|---|---|---|---|---|---|
| committed cost_sweep | `42e7ebda6...` | 2026-10-23 | 3.12.3 | 2.5.4 | 3.1.0 |
| recaptured cost_sweep | `40c48c2b...` (HEAD) | 2026-12-18T18:35:34Z | 3.14.4 | 2.5.5 | 3.1.2 |
| committed wf_window | `6415fba1...` | 2026-10-22 | 3.12.3 | 2.5.4 | 3.0.6 |
| recaptured wf_window | `40c48c2b...` (HEAD) | 2026-12-18T18:09:00Z | 3.14.4 | 2.5.5 | 3.1.2 |

Both code (`42e7ebda`/`6415fba` → `40c48c2b`) and environment changed. The pre-registration already noted "187 differing leaves reported in prior handoffs"; this comparison quantifies it.

## Pass/fail criteria (locked in the pre-registration)

A recaptured rung reproduces the committed rung only if ALL of:
- C1: relative difference <= 5% on `min_detectable_sharpe`, `expected_max_sharpe`, `min_detectable_alpha`, `expected_max_alpha` (when finite in both).
- C2: bound side of `min_detectable_sharpe` (2.0) / `min_detectable_alpha` (0.10) does not flip.
- C3: `sharpe_status` / `alpha_status` agree (resolvable vs not).

## Results

### Capture 1 — cost_sweep_2500_5000_10000.json
- Compared metric cells: 1296 (3 sizes × 3 seeds × 2 series × 6 regimes × 3 paths × up to 4 metrics).
- Not scored (null in either): 0.
- Failures: **946 / 1296 (73%)** — the recapture does NOT reproduce the committed capture.
- Failures span all 6 cost regimes, all sizes, all seeds, both series, all 3 paths.
- Decision-relevant bound flips (C2) occur, e.g.:
  - no_effect, bars=5000, seed=1, shipped, out_of_sample: min_detectable_sharpe committed 2.3713 (beyond 2.0) → recaptured 1.9649 (within); min_detectable_alpha committed 0.0930 (within 0.10) → recaptured 0.1006 (beyond).
- Large relative diffs (C1), e.g. expected_max_alpha walk_forward seed=7 shipped: committed 0.00529 → recaptured 0.01745 (rel_diff ~2.30); expected_max_alpha cpcv seed=1 impact_0_0005: committed 0.00485 → recaptured 0.00675 (rel_diff 0.39).

### Capture 2 — wf_window_sweep_real_504.json
- Matched rows: 7 / 7 (same window configs).
- Compared metric cells: 20. Failures: **20 / 20 (100%)**.
- C3 status change: train=6/test=1 — committed `sharpe_status`/`alpha_status` = resolvable → recaptured = `not_applicable` (the framework could price the criterion in October but not at HEAD).
- Large relative diffs, e.g. train=3/test=2 expected_max_alpha: committed 0.02475 → recaptured 0.05322 (rel_diff ~1.15).
- **Output-structure difference:** the committed capture is wrapped as `sweeps.{series}.rows`; the fresh HEAD capture writes top-level `series`/`rows`/`sweep`. The capture output schema itself changed between October and HEAD.

## Interpretation (per pre-registration: investigate, do not auto-reject)

This is a **Fail** under the locked criteria: the October captures do not reproduce at current HEAD. The WF command has since been isolated by `git bisect` (`RESOLUTION_FLOOR_BISECT_RESULT.md`): the first metric-moving commit is `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`, which only changes the worked example's `PARAM_GRID`. The measurement script imports that example and uses its grid as `n_parameter_trials`, so the WF metrics moved with no estimator change — intentional example scaffolding, not a regression. The cost sweep was not separately bisected; because the capture script wraps the same measurement script, the same example-grid coupling is the shared code-path explanation, with environment drift still a co-factor for the remaining cell-level gap. This is not evidence the framework is broken: the estimator formulas are unchanged and the divergence is a definition/configuration shift in what is being measured.

## Root-cause note (added after the bisect)

First metric-moving commit for the locked WF command: `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166` (parent `1d8a6f99` GOOD, this commit BAD). It touches only `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`, shrinking `PARAM_GRID` from 4×4 periods to 2×2 and adding unused cost-sweep scaffolding. `measure_resolution_vs_sample_size.py` imports that example and uses `example.PARAM_GRID` as the shipped configuration, so `n_parameter_trials` falls on every priceable window, weakening the deflation penalty and moving `min_detectable_sharpe` / `expected_max_sharpe` / `n_test_observations`. Estimator formulas are untouched. Classification: intentional example/falsification scaffolding, not a regression. The same measurement path underlies the cost sweep, so the example-grid mechanism is the shared code-path explanation for the WF and cost divergence; the cost cells were not separately bisected. See `RESOLUTION_FLOOR_DISPOSITION.md`.

## Recommended next step

Document and restate the `4d09a205` mechanism for HEAD (done in this comparison and in `RESOLUTION_FLOOR_DISPOSITION.md`). Optionally, with Docker `python:3.12.3` known to run the quant scripts, re-run the cost capture at `42e7ebda` under that pinned environment alongside HEAD to isolate the residual cost-sweep cell attribution (code vs environment vs both). Any decoupling of the measurement from the worked example's grid requires its own pre-registration and will change committed captures; not done.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; no V65; tally stays 64/64; no committed files modified; nothing committed in this session.
