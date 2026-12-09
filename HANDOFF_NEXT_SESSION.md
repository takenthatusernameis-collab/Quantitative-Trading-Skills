# Task for Next Agent

## What changed (this session)
- Investigated benchmark total return alignment artifact in walk_forward_analysis.
- Located `_compute_benchmark_returns` (walk_forward.py ~10067): benchmark returns are aligned to strategy returns via `strategy_returns.align(benchmark_returns, join="inner")`, so each strategy's benchmark total return is computed only over that strategy's realized OOS window.
- Root cause: different strategies/families have different OOS windows (different test periods/param selections), so their "benchmark total return" figures are not comparable across classes. This is by construction, not a bug in alignment code.

## What was actually verified
- Code path traced; alignment uses inner join on common trading dates (correct for per-strategy evaluation).
- No code change made; artifact is methodological, not a defect.

## Unresolved
- Cross-class comparison of benchmark total return requires a common OOS window or normalized benchmark metric. Not implemented.
- Fixtures synthetic; no second-contract data.

## One precise next task
Implement a common-OOS-window benchmark comparison (intersection of all strategy OOS windows) in the futures suite runner and report it alongside per-strategy benchmark returns, with a test asserting the common-window benchmark return is identical across classes. Then rerun suite.
