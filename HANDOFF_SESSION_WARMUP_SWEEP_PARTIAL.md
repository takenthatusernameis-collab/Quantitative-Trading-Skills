# Handoff — Panel warmup sweep (partial)

## What changed
Nothing in repo. Read-only verification; outputs in /tmp and results/.

## Verified
Built triple panel from committed fixtures (4521 rows). SMA crossover lookback 126, train24/test12/step12, book pricing:
- warmup OFF: OOS Sharpe +0.0363, periods_with_position 3
- warmup ON:  OOS Sharpe -0.0260, periods_with_position 3
Delta ON−OFF = -0.0623 (sign OPPOSITE to cross-sectional momentum +0.078). Cold-start warmup is NOT sign-safe across families.

## Remains unresolved
Sweep remaining families (TSMOM, dual momentum, multi-pair z-score) at pinned lookbacks. Do not change defaults.

## Next task
Complete read-only warmup ON/OFF sweep for remaining families on triple panel; report exact deltas; check sign flips.
