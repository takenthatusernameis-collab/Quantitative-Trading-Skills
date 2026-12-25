# Handoff — Panel warmup ON/OFF sweep (partial, read-only)

## What changed
Nothing in repo. Read-only runs; outputs in /tmp/wf_sweep/.

## Verified (SMA crossover, triple panel AAPL/MSFT/GOOGL, 24/12/12, panel-pricing book)
- OFF Sharpe: 0.0363317, periods_with_position 3
- ON  Sharpe: -0.0260028, periods_with_position 3
- Delta ON−OFF: -0.0623 (SIGN FLIPS from positive to negative)

## Implication
Warmup does NOT consistently improve OOS Sharpe across families. Cross-sectional momentum (prior session) improved (+0.078); SMA crossover worsens (-0.062). Default must NOT be flipped without full family sweep.

## Next task
Complete read-only sweep for time-series momentum, dual momentum, multi-pair z-score (and bollinger) on same triple panel, report deltas/signs. Do NOT change defaults or pinned tests.
