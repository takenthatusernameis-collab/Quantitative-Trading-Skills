# Task for Next Agent

## What changed
- Ran `measure_resolution_vs_sample_size.py` on the synthetic control fixture at bars=500,1000,2500 (3 seeds x 2 series = 6 draws per rung), out-of-sample path.
- Artifact: `/tmp/scratchpad/resolution_clean.json`. Sharpe min-detectable shrinks from ~3.2-3.8 (500 bars) to ~1.9-2.7 (2500 bars); only 1 of 6 draws within the 2.0 bound at 2500 bars. Alpha remains above the 0.10 bound at every rung measured (min 0.10-0.12 at 2500 bars).

## Verified
- Script exited 0; JSON parsed; 6 draws per rung, all resolved except 2 zero-volatility alpha draws at 500 bars (reported as unmeasured, not zero).

## Unresolved
- Full default ladder (up to 50000 bars) not run; alpha crossing at larger samples unmeasured here.
- zscore pair file still unassessed.

## Next task
Run the full default ladder (500..50000 bars) on the synthetic control fixture and write `results/resolution_floor_crossing.md` summarizing at which rung (if any) both Sharpe and alpha min-detectable fall below their plausibility bounds across all draws.