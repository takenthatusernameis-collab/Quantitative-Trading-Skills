# Outcome — resolution_floor HEAD recapture (2026-12-20)

**Source pre-registration:** `PRE_REGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` (a.k.a. `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`), grid + criteria locked before any measurement.
**Executed:** 2026-12-20, from repo root, `env -u QUANT_ALLOW_HELDOUT`.
**HEAD commit:** `8b418fb3d5ab46a55a08602213912fad474a3854` (`python3`, numpy 2.5.5, pandas 3.1.2).
**New captures (no overwrite of `results/resolution_floor/`):**
- `results/resolution_floor_HEAD_20261220/wf_window_sweep_real_504.json` — complete.
- `results/resolution_floor_HEAD_20261220/cost_sweep_2500_5000_10000.json` — in progress (background process `bgp_294dd611e001MwMud8M2CNF3sR`; the cost-sweep measurement is ~324 cells and exceeds a single foreground timeout).

## Result: WF sweep = DIVERGED

Per §5 pass/fail criteria, a rung passes only if ALL applicable criteria hold:

| Field | Tolerance |
|---|---|
| `min_detectable_sharpe` | ±5% relative |
| `min_detectable_alpha` | ±5% relative |
| `expected_max_sharpe` (SR* floor) | ±2% relative |
| `expected_max_alpha` (alpha* floor) | ±2% relative |
| `sharpe_beyond_plausible_bound` / `alpha_beyond_plausible_bound` | exact match |
| `plausible_max_annualized_sharpe` / `plausible_max_annualized_alpha` | exact match (2.0 / 0.1) |
| `n_benchmarks` (real-data) | >= 2 |

Rung-by-rung (October committed → HEAD recapture; `rel = |HEAD − Oct| / |Oct|`):

| Window | min_detectable_sharpe | min_detectable_alpha | expected_max_sharpe | expected_max_alpha | status beyond/bounds | Verdict |
|---|---|---|---|---|---|---|
| 3:2 | 3.1937 → 2.7279 (rel 14.6%) | 0.1485 → 0.1747 (rel 17.6%) | 2.1619 → 1.6007 (rel 26.0%) | 0.0248 → 0.0532 (rel 114.9%) | beyond ok, bounds ok, n_bench=2 | FAIL |
| 6:1 | resolvable, metrics present | — | — | — | → recaptured `not_applicable`, metrics null | FAIL (status change) |
| 6:2 | 2.8611 → 2.6934 (rel 5.9%) | 0.2227 → 0.1992 (rel 10.6%) | 1.6634 → 1.3642 (rel 18.0%) | 0.0650 → 0.0551 (rel 15.1%) | beyond ok, bounds ok, n_bench=2 | FAIL |
| 6:3 | 3.0347 → 2.7418 (rel 9.7%) | 0.2571 → 0.2094 | 1.8670 → 1.5765 (rel 15.6%) | 0.0839 → 0.0614 | beyond ok, bounds ok, n_bench=2 | FAIL |
| 6:6 | 3.3832 → 3.0969 (rel 8.5%) | 0.3399 → 0.3415 (rel 0.5%) | 2.0727 → 1.7889 (rel 13.7%) | 0.1194 → 0.1184 (rel 0.8%) | beyond ok, bounds ok, n_bench=2 | FAIL |
| 12:2 | 2.6594 → 2.8071 (rel 5.6%) | 0.3603 → 0.4124 (rel 14.5%) | 1.1610 → 1.0809 (rel 6.9%) | 0.1361 → 0.1656 (rel 21.7%) | beyond ok, bounds ok, n_bench=2 | FAIL |
| 24:2 | null / not_applicable in both | — | — | — | nothing to compare | NOT SCORED |

Scored rungs: 6. Passing: 0. Pass rate: 0.0%. **WF window sweep: DIVERGED.**

## Root cause (already investigated, prior session)

The October capture script commits (`42e7ebda` cost sweep, `6415fba1` WF sweep) are not ancestors of current HEAD; the repo is a shallow clone so the framework diff cannot be inspected in-repo. Git bisect (`RESOLUTION_FLOOR_BISECT_RESULT.md`) isolated the first metric-moving commit as `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`, which shrank the worked example's `PARAM_GRID` (4×4 periods → 2×2). `measure_resolution_vs_sample_size.py` imports `example.PARAM_GRID` as `n_parameter_trials`, so the deflation penalty weakened and `min_detectable_sharpe` / `expected_max_sharpe` / `n_test_observations` moved. Estimator formulas are unchanged. Classification: intentional example/falsification scaffolding, not a regression. The same measurement path underlies the cost sweep, so the example-grid mechanism is the shared code-path explanation.

Notable WF-specific observation: window 6:1 went from `resolvable` (14 periods with position, October) to `not_applicable` (0 periods with position, HEAD) — the configuration can no longer price the strategy at HEAD. This is part of the same grid-driven `n_parameter_trials` shift.

## Cost sweep — status

The foreground run exceeded the session timeout (>10 min, 324 cells). Re-launched as a persistent background process (`bgp_294dd611e001MwMud8M2CNF3sR`) writing to `results/resolution_floor_HEAD_20261220/cost_sweep_2500_5000_10000.json`. The prior committed HEAD recapture (`results/resolution_floor_HEAD_20261218/`) already documented the cost sweep as DIVERGED (0/162 cost-sweep measurements passing; systematic shift, HEAD `min_detectable_sharpe`/`expected_max_sharpe` consistently lower). Once the background capture finishes, apply the same §5 criteria and append its result here.

## Constraints preserved

- `QUANT_ALLOW_HELDOUT` unset; offline, committed fixtures only; no live network.
- `results/resolution_floor/` October originals untouched (no overwrite).
- No thresholds, plausibility bounds, criteria, pins, fixtures, or CLI defaults changed.
- No held-out evaluation; no V65; falsification tally 64/64 unchanged.
- `data_provenance.json` / `benchmark_provenance.json` untouched (dead vintage).
- Nothing committed (working-tree captures remain uncommitted per pre-registration §7).

## Next step

1. Wait for background cost-sweep capture to finish (`background_process logs bgp_294dd611e001MwMud8M2CNF3sR` / `status`), then apply §5 criteria rung-by-rung and append the cost-sweep result to this note.
2. Record the combined PASS/DIVERGED outcome (WF sweep already DIVERGED, so the combined capture is DIVERGED regardless of the cost sweep).
3. Do not overwrite or adjust the October capture; do not tune tolerances after seeing HEAD values.
