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

This is a **Fail** under the locked criteria: the October captures do not reproduce at current HEAD. Two candidate explanations changed simultaneously and cannot be separated from this comparison alone:

1. **Code change:** script_commit moved from `42e7ebda`/`6415fba` (October) to `40c48c2b` (current HEAD). The pre-registration's stated purpose was to detect exactly this ("187 differing leaves"). The magnitude (73-100% of cells exceeding a 5% tolerance, plus bound flips and status changes) is larger than trivial float drift, so a code change is the likely dominant driver — but it is not yet isolated.
2. **Environment drift:** python 3.12.3 → 3.14.4, numpy 2.5.4 → 2.5.5, pandas 3.1.0/3.0.6 → 3.1.2.

Per the pre-registration, this is NOT treated as evidence the framework is broken until the divergence is traced to a code change rather than environment drift.

## Recommended next step

Isolate the cause: re-run both measurements at the October script commits (`42e7ebda` for the cost sweep, `6415fba` for the wf_window sweep) under the current environment, OR at HEAD under the October environment, to determine which factor drives the divergence. Then decide (a) whether to replace/commit the HEAD recaptures as the new baseline, or (b) whether to treat the October captures as historical reference only, and (c) whether any resolution-floor-based conclusion (e.g. "how much data does criterion 2/5 need") must be re-stated for HEAD.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; no V65; tally stays 64/64; no committed files modified; nothing committed in this session.
