# Handoff — Session Current — Panel warmup-dilution probe COMPLETE

## What changed
New read-only probe `skills/quantitative-backtesting/tests/_probe_panel_walk_forward_warmup_dilution.py` (not collected by pytest). Runs cross-sectional, time-series, and dual momentum walk-forward on committed AAPL/MSFT/GOOGL triple. No published numbers, walk_forward.py, tests, or results/*.json touched.

## Verified
Probe EXIT 0. cross_sectional OOS Sharpe = -0.3533 (matches pinned), time_series = +0.9349, dual = +0.5454. All 4 periods each, ~250 bars/period.

## Next task
Quantify cold-start dilution fraction and warmup-fix Sharpe direction for each panel strategy (compare keep/drop/warmup) to test generalisation of ~19.5% dilution and fix-lowers-Sharpe direction. Extend probe with warmup regeneration using panel history prepend. Anchor: scripts/walk_forward.py:970 vs :4385-4407.