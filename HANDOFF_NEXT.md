# Handoff — CPCV list real-split pin already landed (session 247); 29/29 pass

## Verified
- `test_walk_forward_benchmark_common_window.py`: 29 passed (includes `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`).
- `git diff --check` clean; working tree clean.

## Remaining next task (one precise task)
Add `test_oos_list_real_split_benchmark_common_recomputes_from_helper` to `tests/test_walk_forward_benchmark_common_window.py`, mirroring the WF/CPCV list pins. Construction per session-246 handoff: build split benchmark on `data.index` (`close = 100·1.01^k`, `splits=0` except `2.0` at the median intended position derived in-test via `_run_oos`/periods — do not hardcode bar 468), plus a plain second benchmark (same close, no `splits`), run `_run_oos(_ImmediateLong, data, [bench_split, bench_plain])` plus a single-benchmark reference, and assert:
(a) `summary["benchmark_total_return_common_window_per_benchmark"]` is a 2-list whose entries each carry all `COMMON_KEYS`;
(b) entry 0 recomputes from `_common_window_benchmark_diagnostic(bench_split, intended)` (rel=1e-12 total, exact start/end/n vs helper fields), equals the single-run common total, and equals `2·1.01^n−1` for helper n, while entry 1 recomputes from the plain helper and equals `1.01^n−1` — entries differ and both helpers share n;
(c) `summary["benchmark_metrics"][0]["benchmark_total_return"]` recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over `oos_returns` and equals the single-run paired `2·1.01^102−1`, while `[1]` equals plain paired `1.01^102−1`; assert `len(oos_returns) < n_helper`, paired != plain paired, paired != common.
Note: surfaces differ — `benchmark_metrics` and the per-benchmark list live only on `summary`/`test_benchmark`, not `test_performance`. Re-probe independently first (probe file `/home/runner/work/_temp/kilo-tmp/kilo/probe_246_next.py`); pin only what reproduces; stop and report root cause if list branch diverges from single-benchmark path.

## Constraints (unchanged)
`QUANT_ALLOW_HELDOUT` unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults; real data only; tally stays 64/64.

## Session completion
- test_oos_list_real_split_benchmark_common_recomputes_from_helper already present and passing.
- Full suite: 29/29 pass; git diff --check clean.
