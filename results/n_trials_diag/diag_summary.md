# n_trials diagnostic summary — resolution_floor HEAD recapture follow-up

**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_N_TRIALS_DIAGNOSTIC.md` (authored 2026-12-18, before any measurement for this diagnostic).
**Outcome reference:** `RESOLUTION_FLOOR_HEAD_RECAPTURE_OUTCOME.md` — the HEAD recapture is DIVERGED; the primary driver is a systematic ~3x reduction in `n_parameter_trials` (HEAD 0.250-0.354x the committed October values, median 0.327).
**Committed reference:** `no_effect` 2500 bars OOS path = 233 `n_parameter_trials` (from `results/resolution_floor/cost_sweep_2500_5000_10000.json`, script commit `42e7ebda`, absent from shallow history).
**HEAD baseline (variant 2.1, already run):** `n_parameter_trials = 78` (ratio 0.335 vs committed). Confirms the ~3x reduction at HEAD.

All variants run from repo root with `QUANT_ALLOW_HELDOUT` unset, synthetic control fixture (2500 bars, seed 7, `no_effect`, shipped cost regime), out-of-sample path only. Outputs are untracked scratch in `results/n_trials_diag/`; nothing committed, no committed artifact touched.

## Results per variant

| Variant | Command | n_parameter_trials | vs committed (233) | Explains ~3x reduction? |
|---|---|---|---|---|
| 2.1 Baseline (locked HEAD config) | `--sizes 2500 --seeds 7 --cost-regimes shipped --series no_effect --json --paths out_of_sample` | 78 | 0.335x | N/A (HEAD baseline) |
| 2.2 TSMOM grid | wrapper: `PARAM_GRID={"lookback":[20,60,120],"allow_short":[True,False]}`, factory `time_series_momentum` | 57 | 0.245x | No — fewer trials than baseline despite more combos |
| 2.3 A WF window train 3 / test 2 | `--wf-windows 3:2` | 122 | 0.524x | No — closer, but still well short |
| 2.3 B WF window train 12 / test 2 | `--wf-windows 12:2` | 138 | 0.592x | No — closer, but still well short |
| 2.4 Panel warmup True | wrapper sets `panel_warmup=True` in `_run_validation` | not measurable | — | Not applicable |

Notes:
- Variant 2.2 confirms the pre-registration's static observation: the tsmom grid (6 combos) yields **57** trials — fewer than the sma_crossover baseline (78), so grid size alone cannot explain the higher original count.
- Variants 2.3 A/B show walk-forward window configuration moves the count (78 -> 122 / 138) but neither reaches 233. Window config alone does not explain the reduction either.
- Variant 2.4 could not be exercised: `measure_resolution_vs_sample_size.py::_run_validation` does not accept `panel_warmup`, and `out_of_sample_validation` (walk_forward.py:7951) does not list or forward `panel_warmup` (only `**kwargs`, not forwarded to `walk_forward_analysis`). `panel_warmup` is a `walk_forward_analysis`/CLI-layer concept (walk_forward.py:662), not part of the OOS path the measurement script uses. Per the pre-registration's static observation, warmup does not change trial counts; this is consistent with it not being in play for trial enumeration at all.

## Conclusion

No single variant reproduces the committed ~233 trials. The closest single variant (2.3 B, train 12 / test 2) reaches 138 (0.59x), still far short of 233. Grid size, window configuration, and warmup each fail individually.

The original configuration (strategy/param grid, OOS validation window, warmup) is **not recoverable from available evidence**: the original script commits (`6415fba…`, `42e7ebda…`) are absent from this shallow history, and the capture does not record the grid/window/warmup. Per pre-registration §4/§8: when no single variant explains the reduction, either combine variants or conclude the original configuration is unrecoverable and preserve the HEAD captures as dated reference with a documented provenance gap.

**Disposition (per pre-registration §8, step 5):** conclude the original configuration is unrecoverable from available evidence. Preserve the HEAD captures (`results/resolution_floor_HEAD_20261218/`) as dated reference, do NOT overwrite the October captures, and do not change the locked grid/warmup/defaults without a separate pre-registration. A combined-variant experiment (e.g. tsmom grid × walk-forward window) remains an open option but requires its own pre-registration before any measurement; it is not part of this diagnostic.

## Reproduction gate status

The resolution_floor HEAD recapture gate remains **DIVERGED** (both captures). This diagnostic isolates the primary driver (~3x `n_parameter_trials` reduction) but does not resolve the divergence; it establishes that the October configuration cannot be reproduced from evidence at HEAD.

No profitability claim; no V65; falsification tally unchanged (64/64 NOT SUPPORTED); `QUANT_ALLOW_HELDOUT` unset throughout.
