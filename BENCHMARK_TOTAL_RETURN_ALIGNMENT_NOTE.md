# Benchmark Total Return Alignment Artifact

## Finding

In `skills/quantitative-backtesting/scripts/walk_forward.py`, benchmark comparison metrics
(`benchmark_total_return`, `oos_total_return` benchmark) are computed from the benchmark
return series inner-joined to each strategy's realized OOS return index
(`_compute_benchmark_returns` uses `strategy_returns.align(benchmark_returns, join="inner")`).

Because strategies have different signal availability (lookbacks, warmup, NaN drops),
their realized OOS windows differ in start/end. Consequently the reported
"benchmark total return" is not comparable across strategy classes: it is measured over
each class's own realized OOS window, not a common window. This explains the observed
discrepancy (e.g., 0.2775 carry vs 0.5264 others vs 0.1706 VRP).

## Conclusion

This is a methodological reporting artifact, not a computation bug. The inner-join
alignment is correct for per-strategy alpha/beta/DSR (which require paired observations),
but the headline benchmark total return should not be compared across classes without
normalizing to a common window.

## Recommendation

- Do not "fix" by forcing a common window into per-strategy metrics (would distort
  alpha/beta pairing).
- For cross-class comparison, add a separate "common-window benchmark return" metric
  computed over the intersection of all classes' realized OOS windows, reported
  alongside, not replacing, the per-strategy benchmark return.
- Alternatively report benchmark total return over a fixed evaluation window defined
  in pre-registration (e.g., held-out start boundary) independent of strategy warmup.

## Evidence

- `_compute_benchmark_returns` (walk_forward.py ~10067): inner join on common dates.
- `_add_benchmark_to_summary` / walk-forward OOS path (walk_forward.py ~1372-1405).
- `_compute_benchmark_total_return` (data_loader.py ~70): total-return series from OHLCV.
