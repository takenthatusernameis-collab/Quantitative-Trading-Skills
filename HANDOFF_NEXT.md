# Handoff — Next Session: Common-Window Benchmark Return Metric

## State (verified this session)
- Investigated benchmark total return alignment artifact in walk_forward_analysis.
- Root cause documented in BENCHMARK_TOTAL_RETURN_ALIGNMENT_NOTE.md: benchmark total
  return is computed over each strategy's realized OOS window (inner join), making
  cross-class comparison invalid. Not a computation bug.
- All V1-V22 NOT SUPPORTED; no class achieved SUPPORTED.

## One precise next task
Implement a "common-window benchmark total return" metric in walk_forward.py: compute
benchmark return over the intersection of all classes' realized OOS windows, reported
alongside (not replacing) per-strategy benchmark return. Add a test asserting the
common-window value equals a manually computed intersection-window compound return.
Do not alter existing per-strategy metrics or validation.

## Constraints
- Do not weaken existing validation.
- Foreground python3 only.
- Do not commit unless explicitly asked.
