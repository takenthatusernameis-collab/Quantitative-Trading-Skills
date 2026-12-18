# Outcome — resolution_floor HEAD recapture

**Source pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` (authored 2026-12-18, grid/criteria locked before any measurement).
**Executed:** 2026-12-18, from repo root, `env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py ...`
**HEAD commit:** `cc7457bbc9b02ba2ea907a269e27347c061d4d2e`
**Environment at capture:** python 3.14.4, numpy 2.5.5, pandas 3.1.2
**New captures (no overwrite of `results/resolution_floor/`):**
- `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json`
- `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json`

## Result: DIVERGED

Per §4 pass/fail criteria (|new − original| ≤ max(abs tol, 2% relative), per metric: Sharpe abs 0.05, alpha abs 0.005; a rung-path measurement passes only if ALL four metrics pass):

| Sweep | measurable rung-path measurements | passing all four metrics | pass rate | ≥ 95%? |
|-------|-----------------------------------|--------------------------|-----------|--------|
| Cost sweep (synthetic fixture) | 162 | 0 | 0.0% | NO |
| WF window sweep (real 504-bar prefix) | 5 | 0 | 0.0% | NO |

**Binary gate (§7): DIVERGED.** Neither sweep meets the aggregate ≥ 95% criterion. Per §9.4 this requires investigation before any decision about regenerating the committed artifacts. The committed `results/resolution_floor/` copies were **not** modified.

## Representative divergences (original → HEAD)

Cost sweep, `out_of_sample` path:
- no_effect / shipped / bars=2500 / seed=7: `min_detectable_sharpe` 2.4011 → 2.2670, `expected_max_sharpe` 1.4985 → 1.3682
- no_effect / shipped / bars=5000 / seed=1: `min_detectable_sharpe` 2.1638 → 1.9201, `expected_max_sharpe` 1.5434 → 1.2959
- no_effect / shipped / bars=10000 / seed=2024: `min_detectable_sharpe` 1.7215 → 1.6382, `expected_max_sharpe` 1.2791 → 1.1953

Cost sweep, `walk_forward` path (Sharpe + alpha drift):
- no_effect / shipped / bars=2500 / seed=7: `min_detectable_sharpe` 1.7405 → 1.6692, `min_detectable_alpha` 0.0614 → 0.0863, `expected_max_alpha` 0.0309 → 0.0551
- no_effect / commissions_10bps / bars=10000 / seed=1: `min_detectable_sharpe` 1.4389 → 1.3136, `min_detectable_alpha` 0.1224 → 0.1599, `expected_max_alpha` 0.1010 → 0.1374

WF window sweep, `walk_forward` path:
- 3:2: `min_detectable_sharpe` 3.1937 → 2.7279, `expected_max_sharpe` 2.1619 → 1.6007, `min_detectable_alpha` 0.1485 → 0.1747, `expected_max_alpha` 0.0248 → 0.0532
- 6:6: `min_detectable_sharpe` 3.3832 → 3.0969, `expected_max_sharpe` 2.0727 → 1.7889

Shift direction: HEAD `min_detectable_sharpe` / `expected_max_sharpe` consistently LOWER than the Oct capture; `min_detectable_alpha` / `expected_max_alpha` mixed (some higher, some lower). Every one of the 167 measurable measurements fails at least one metric — a systematic shift, not sampling noise.

## Likely causes (unresolved; investigation needed)

1. **Dependency drift:** original capture environment was python 3.12.3 / numpy 2.5.4 / pandas 3.1.0; HEAD runs python 3.14.4 / numpy 2.5.5 / pandas 3.1.2. Patch-level drift alone is unlikely to explain 5–15% shifts, but cannot be ruled out without pinning the original environment.
2. **Framework logic change:** the Oct capture script commits (`42e7ebd` for cost sweep, `6415fba1` for WF sweep) are **not ancestors of current HEAD** and are not present in this repo's history, so the framework diff between capture-time and HEAD cannot be inspected in-repo. Recent in-repo commits touching the scripts tree: `9a43355` (2026-12-17, added `capture_resolution_floor.py`, `generate_positive_control_data.py`, and many others) and `3b3bd1a` (2026-12-18, 4-line edit to `capture_resolution_floor.py`). `walk_forward.py` / `measure_resolution_vs_sample_size.py` logic changes between capture-time and HEAD are the prime suspect.

## Constraints preserved

- `QUANT_ALLOW_HELDOUT` unset for all runs
- `results/resolution_floor/` originals untouched (no overwrite)
- No thresholds, plausibility bounds, criteria, pins, fixtures, or CLI defaults changed
- No held-out evaluation; no V65; falsification tally 64/64 unchanged
- `data_provenance.json` / `benchmark_provenance.json` untouched (dead vintage)
- Nothing committed (working-tree changes remain uncommitted per pre-registration §6)

## Next step (per pre-registration §9.4)

Investigate the cause of the divergence (dependency drift vs framework logic change in `walk_forward.py` / `measure_resolution_vs_sample_size.py`) before any decision about regenerating the committed `results/resolution_floor/` artifacts. If the cause is a framework logic change that is intentional, the committed Oct captures remain the historical reference and the new HEAD captures stand as the current measurement; if the change is a regression, restore prior behavior and re-capture.

---

## Investigation addendum (2026-12-18)

### Determinism confirmed

Re-ran a single HEAD cell directly via `measure_synthetic` — `no_effect / shipped / bars=2500 / seed=7 / out_of_sample` — and got `min_detectable_sharpe=2.209791`, which matches the committed HEAD capture value `2.209791` exactly. The HEAD measurement is deterministic, not a one-off. (The OUTCOME.md's cited `2.2670` corresponds to the `effect` series for the same size/seed; the `no_effect` value is `2.209791`.)

### Precise divergence — cost sweep (324 cells; WF sweep per OUTCOME.md: 5 cells, 0% pass)

| Metric | Cells passing tolerance | Direction HEAD vs OCT | Max abs divergence | Tolerance |
|--------|-------------------------|-----------------------|--------------------|-----------|
| `min_detectable_sharpe` | 1 / 324 (0.3%) | HEAD lower in 316/324 (mean −0.151) | 0.562 | 0.02 |
| `expected_max_sharpe` | — | HEAD lower | 0.514 | 0.015 |
| `min_detectable_alpha` | — | HEAD higher in 243/324 (mean +0.010) | 0.066 | 0.005 |
| `expected_max_alpha` | — | Mixed | 0.064 | 0.003 |

All divergences far exceed the locked tolerances. Systematic shift, not sampling noise. Representative: `no_effect / shipped / bars=2500 / seed=7` Sharpe `2.3975 → 2.2098`; `effect / shipped / bars=2500 / seed=7` Sharpe `2.4011 → 2.2670`.

### Cause: undeterminable in-repo

The Oct capture script commits (`42e7ebd` cost sweep, `6415fba1` WF sweep) and the recapture HEAD commit `cc7457bb` are **not present in this repo's history** (shallow clone, 5 commits total). `walk_forward.py` and `measure_resolution_vs_sample_size.py` each have a single in-repo commit (`c8340d2`), so the framework diff between capture-time and HEAD cannot be inspected in-repo.

Candidate causes:
- **Dependency drift:** OCT env python 3.12.3 / numpy 2.5.4 / pandas 3.1.0 vs HEAD python 3.14.4 / numpy 2.5.5 / pandas 3.1.2. Python 3.12→3.14 is a minor-version change, large enough to shift floating-point / hashing behavior.
- **Framework logic change:** cannot be ruled out without the Oct-era code.

Cannot be resolved without obtaining the Oct-era scripts/environment.

### Conclusion

The HEAD captures are deterministic and stand as the current measurement; the Oct `results/resolution_floor/` captures remain the historical reference. No regeneration decision can be made until the cause is determined (requires Oct-era code) or the divergence is accepted as a known environment-driven limitation.
