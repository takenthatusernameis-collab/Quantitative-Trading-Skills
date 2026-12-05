# Handoff — TSMOM walk-forward baseline VERIFIED

## Task executed
Ran panel_warmup_default_locked (3/3 PASS) and test_walk_forward_time_series_momentum_real_triple_aapl_msft_googl (OK). No code changes.

## What remains unresolved
- Cross-family walk-forward comparison test (mirror pinned-protocol falsification style) not yet added.
- panel_warmup default flip deferred.
- results/ regeneration blocked offline.

## One precise next task
Add a new test file `tests/test_walk_forward_cross_family_comparison_real_triple_aapl_msft_googl.py` that, for each of the four families at their pinned protocols, runs the walk-forward harness with panel_warmup=False and asserts non-vacuity (periods_with_position>0, finite oos_sharpe) plus records OOS Sharpe/return in a JSON artifact; mirror the falsification style of test_walk_forward_time_series_momentum_real_triple_aapl_msft_googl.py. Do not flip panel_warmup default, do not repin verdict numbers, do not modify existing tests, do not commit unless asked.
