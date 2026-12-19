# Resolution-floor root cause: first metric-moving commit pinned

**Status:** complete — bisect executed, first metric-moving commit identified and classified as intentional; no code changed; nothing committed; working tree clean.

## Method

`git bisect` over `6415fba1..40c48c2b` (October WF capture commit → HEAD cost capture), predicate = locked October WF command:

```
python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
  --sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
```

Predicate GOOD = all seven `walk_forward` cells (`min_detectable_sharpe`, `expected_max_sharpe`, `n_test_observations`, per-window) match the committed October capture
`results/resolution_floor/wf_window_sweep_real_504.json` (compared at 1e-9 precision).

Environment: Docker `python:3.12.3` + `numpy==2.5.4`, `pandas==3.1.1`, `scipy==1.18.1`, `matplotlib==3.11.2` (no host provisioning needed; Python 3.12 is unavailable on this host, which is why sessions 311/312 were blocked). Base-good `6415fba1` reproduces the committed October capture exactly under `numpy==2.5.4/pandas==3.0.6` (the capture's own metadata) and within 1e-9 under the predicate environment; base-bad `40c48c2b` diverges on all six priceable windows. Commits that do not touch `skills/quantitative-backtesting/scripts/` are skipped instantly (they cannot move the estimator/metrics).

## Result

First 'bad' commit: **`4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`** (author date 2026-10-26, empty commit message). Parent `1d8a6f99` = GOOD; `4d09a205f` = BAD. The commit touches exactly one file:

```
skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py | 118 insertions, 1 deletion
```

Diff summary:
- `PARAM_GRID` shrank from `{"fast_period": [5, 10, 15, 20], "slow_period": [20, 30, 40, 50]}` to `{"fast_period": [10, 20], "slow_period": [30, 40]}`.
- A `run_cost_sensitivity_sweep(...)` helper + `COST_SWEEP_LEVELS` were added (example scaffolding, not used by the locked WF command).

## Mechanism

`measure_resolution_vs_sample_size.py` imports `falsifiable_hypothesis_example as example`, so the example's parameter grid feeds the walk-forward measurement's `n_parameter_trials` (deflated multiple-testing calibration). At `4d09a205f`, `n_parameter_trials` falls on every priceable window (e.g. 91→30, 34→21, 66→21, 67→18, 30→8, 45→15 across the six windows; the 24-month window stays unpriceable), weakening the deflation penalty and moving `min_detectable_sharpe`/`expected_max_sharpe` (e.g. first window 3.1937→2.7279 Sharpe, 2.1619→1.6007 expected max; `n_test_observations` shifts 415→332 on the first window because fewer parameter trials change the effective test window accounting in this example-driven path).

Estimator formulas (`deflated_sharpe_ratio`, `minimum_detectable_sharpe`, `minimum_detectable_alpha`, etc.) are untouched in this commit; `walk_forward.py`/`measure_resolution_vs_sample_size.py` estimator logic is identical between October and HEAD (per `RESOLUTION_FLOOR_CODE_TRIAGE.md` / `RESOLUTION_FLOOR_DISPOSITION.md`).

## Classification

**Intentional, not a regression.** The commit is example/falsification scaffolding (cost-sensitivity sweep + smaller example grid), part of the October falsification work; it is not an unintended change to the walk-forward engine. Per `RESOLUTION_FLOOR_DISPOSITION.md`: no regression was found, so **no speculative code change** is made, no committed capture is regenerated or overwritten, no thresholds/bounds/CLI defaults change, no validation is weakened.

## Restatement of resolution-floor conclusions for HEAD

- `results/resolution_floor/` (October, commits `6415fba1`/`42e7ebda`) = historical reference, untouched, reproduced exactly at `6415fba1`.
- `results/resolution_floor_HEAD_20261218/` = current HEAD measurement, deterministic under its own environment; HEAD values diverge from October because the example grid feeding `n_parameter_trials` changed at `4d09a205f`.
- Any resolution-floor conclusion (e.g. how much data criterion 2/5 needs) must be restated for HEAD, explicitly noting the `n_parameter_trials` mechanism above; October numbers are not evidence about HEAD and vice versa.

## What remains / next task

Nothing is broken; this closes the bisect line of work from `RESOLUTION_FLOOR_CODE_TRIAGE.md`. Suggested next task for the next agent: fold this mechanism note into `RESOLUTION_FLOOR_DISPOSITION.md` and/or `results/resolution_floor_HEAD_20261218/comparison_HEAD_vs_October.md` as a documented restatement (doc-only, no committed capture changes), then confirm the falsification tally stays 64/64 and close out. The environment blocker that held up sessions 311/312 is resolved for future pinned work: Docker `python:3.12.3` runs the quant scripts with no host privileges.

## Approaches avoided (do not repeat)

- Host `apt-get install python3.12` / `pyenv` / `conda` — impossible (no root, no such binaries).
- Bisect under host Python 3.14 — invalid: version drift makes exact-reproduction meaningless.
- Regenerating/overwriting `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/` — prohibited by disposition.
- Speculative restore of `PARAM_GRID` — not a regression; changing it would undo intentional example work.
