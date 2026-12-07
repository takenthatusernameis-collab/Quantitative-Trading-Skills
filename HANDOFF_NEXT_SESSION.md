# Task for Next Agent

## What changed (this session)
- Verified carry strategy already implemented in strategy_builder.py and registered as "carry".
- Ran test_walk_forward_futures_carry_benchmark_aware.py -> Verdict NOT SUPPORTED (OOS Sharpe 0.5733, return 1.5955, BM 0.2775, DSR p 0.7951, alpha p 0.2747).
- Ran run_benchmark_aware_futures_suite.py -> ALL NOT SUPPORTED (all 5 classes), exit 0.

## What was actually verified
- Suite table complete; all 5 classes ran with NOT SUPPORTED.
- Exit 0.

## Unresolved
- Benchmark total return differs across classes (0.2775 carry vs 0.5264 others vs 0.1706 VRP). Alignment artifact in walk_forward_analysis.
- Fixtures synthetic; no second-contract data. Carry uses annualized_carry column present.

## One precise next task
Investigate benchmark total return alignment artifact in walk_forward_analysis (benchmark return computed over each strategy's realized OOS window). Document fix or note. Then broader methodological robustness tests.
