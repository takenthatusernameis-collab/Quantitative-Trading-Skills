# Outcome — resolution_floor HEAD recapture (2026-12-20)

**Source pre-registration:** `PRE_REGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` (a.k.a. `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`), grid + criteria locked before any measurement.
**Executed:** 2026-12-20, from repo root, `env -u QUANT_ALLOW_HELDOUT`.
**HEAD commit:** `8b418fb3d5ab46a55a08602213912fad474a3854` (`python3`, numpy 2.5.5, pandas 3.1.2).
**New captures (no overwrite of `results/resolution_floor/`):**
- `results/resolution_floor_HEAD_20261220/wf_window_sweep_real_504.json` — complete.
- `results/resolution_floor_HEAD_20261220/cost_sweep_2500_5000_10000.json` — complete (valid JSON; §5 analysis applied below).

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

## Cost sweep — complete (applied §5 criteria)

The background capture finished; `results/resolution_floor_HEAD_20261220/cost_sweep_2500_5000_10000.json` is valid JSON (provenance `script_commit` 9920dcf..., HEAD `8b418fb`, python 3.14.4 / numpy 2.5.5 / pandas 3.1.2). Rung-by-rung comparison against the committed October capture (`results/resolution_floor/cost_sweep_2500_5000_10000.json`) per §5 — 324 rungs = 3 sizes × 3 seeds × 2 series × 6 cost regimes × 3 paths (out_of_sample, walk_forward, cpcv):

| Criterion | Tolerance | Result |
|---|---|---|
| `min_detectable_sharpe` | ±5% relative | HEAD consistently lower |
| `min_detectable_alpha` | ±5% relative | mixed |
| `expected_max_sharpe` | ±2% relative | HEAD consistently lower |
| `expected_max_alpha` | ±2% relative | mixed |
| `sharpe_beyond_plausible_bound` / `alpha_beyond_plausible_bound` | exact match | 36 bound flips |
| `plausible_max_annualized_sharpe` / `plausible_max_annualized_alpha` | exact (2.0 / 0.1) | hold |

Result: **5 / 324 rungs pass (1.5%); 319 fail (98.5%).** Failures span all 6 cost regimes, both series, and all 3 paths; the 5 passing rungs are all `no_effect` at bars=10000 / seed=7 / out_of_sample. Representative (no_effect, 2500 bars, seed 7, shipped, out_of_sample): `min_detectable_sharpe` 2.3975 → 2.2098 (−7.8% FAIL), `expected_max_sharpe` 1.4403 → 1.2696 (−11.8% FAIL), `expected_max_alpha` 0.00194 → 0.00086 (−56% FAIL), bound side holds.

**Cost sweep: DIVERGED** — far exceeds the §5 tolerances; systematic shift, not sampling noise. Same shared code-path explanation as the WF sweep: first metric-moving commit `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166` shrank the worked example's `PARAM_GRID` (4×4 → 2×2), which `measure_resolution_vs_sample_size.py` imports as `n_parameter_trials`, weakening the deflation penalty (see `RESOLUTION_FLOOR_DISPOSITION.md`, `RESOLUTION_FLOOR_CODE_TRIAGE.md`). Classification: intentional example/falsification scaffolding, not a regression.

## Combined outcome

- WF window sweep (`wf_window_sweep_real_504.json`): DIVERGED — 0/6 scored rungs pass (see rung table earlier in this note).
- Cost sweep (`cost_sweep_2500_5000_10000.json`): DIVERGED — 5/324 rungs pass (1.5%).
- **Combined HEAD recapture (2026-12-20): DIVERGED.**

The October captures in `results/resolution_floor/` remain the historical reference and are **not** overwritten. The HEAD recaptures in `results/resolution_floor_HEAD_20261220/` stand as the current measurement. Per `RESOLUTION_FLOOR_DISPOSITION.md`, the divergence is accepted as intentional example/falsification scaffolding, not a regression; no committed artifact, threshold, bound, criterion, pin, fixture, or CLI default was changed.

## Constraints preserved

- `QUANT_ALLOW_HELDOUT` unset; offline, committed fixtures only; no live network.
- `results/resolution_floor/` October originals untouched (no overwrite).
- No thresholds, plausibility bounds, criteria, pins, fixtures, or CLI defaults changed.
- No held-out evaluation; no V65; falsification tally 64/64 unchanged.
- `data_provenance.json` / `benchmark_provenance.json` untouched (dead vintage).
- Nothing committed (working-tree captures remain uncommitted per pre-registration §7).

## Next step

This recapture strand is complete: pre-registration locked (`PRE_REGISTRATION_RESOLUTION_FLOOR_HEAD.md`), both captures executed at HEAD and valid, WF sweep = DIVERGED, cost sweep = DIVERGED, combined = DIVERGED, root cause pinned to commit `4d09a205` (worked-example `PARAM_GRID` 4×4 → 2×2 → `n_parameter_trials`), disposition accepted (no regression, no overwrite, no committed change). Nothing committed; captures remain uncommitted scratch in `results/resolution_floor_HEAD_20261220/`. Hand off to the next agent: see `HANDOFF_SESSION_CURRENT.md` / `HANDOFF_SESSION_NEXT.md` chain; the resolution_floor strand has no remaining measurement work.
