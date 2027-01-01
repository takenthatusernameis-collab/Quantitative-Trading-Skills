# Handoff — SMA crossover warmup Sharpe loss (investigation note)

## What changed
Nothing in repo. Read-only investigation of the warmup delta for `sma_crossover`
(cold-start OFF vs CPCV warmup ON): OOS Sharpe -0.0623 delta (handoff_warmup_sweep).

## Hypothesis (mechanism)
SMA crossover is a level-crossing signal: fast (20) vs slow (50) moving averages.
- Cold-start: first `slow_period` (~50) bars of each test window are flat (signal 0),
  so the strategy skips the noisy early-window region where moving averages are
  still converging to the new regime; entries only fire once the trend is
  established.
- Warmup: moving averages are pre-seeded on the training window, so signals are
  valid from bar 1 of the test window. This captures earlier entries but also
  carries stale trend state across the train/test boundary, producing premature
  entries/exits at regime transitions and higher turnover/volatility that
  dilutes risk-adjusted return even when raw return improves.

Contrast with momentum/zscore families, whose signals are monotonic lookback
returns or normalized spreads; seeding them on prior data adds information
without a stale-state penalty, so warmup helps.

## Evidence gap
No per-period breakdown or volatility decomposition exists yet for the SMA
crossover family (the WARMUP_ASYMMETRY_ANALYSIS.md covers CSMOM/DMOM/TSMOM only).
The committed measurement script (measure_panel_warmup_impact.py) does not even
include an sma_crossover family.

## Next task (precise)
Add `sma_crossover` (fast_period 20, slow_period 50) to the FAMILIES dict in
`skills/quantitative-backtesting/scripts/measure_panel_warmup_impact.py`, run the
12 walk-forward cells, and write a per-period return/volatility breakdown plus
turnover estimate into a new `WARMUP_SMA_CROSSOVER_ANALYSIS.md` (mirroring
WARMUP_ASYMMETRY_ANALYSIS.md). Do not flip `panel_warmup` default. Keep
offline/committed fixtures only.
