# Session 374 Handoff

## What changed
- Verified `test_out_of_sample_cli_multi_benchmark_list.py` already exists and passes (1 passed, 1.12s), covering the list-mode surface for the `out_of_sample_validation` CLI subcommand (`benchmark_count`, `multiple_benchmarks`, `benchmark_metrics`, aggregate `deflated_alpha`).
- No production code, test, fixture, or CLI changes this session.

## What was actually verified
- `test_out_of_sample_cli_multi_benchmark_list.py`: 1 passed in 1.12s (serial).

## What remains unresolved
- API-level order-invariance test for `_benchmark_list_alpha_correction` (optional from session 366) not yet added.
- Real ETF carry data remains DATA-BLOCKED.
- New test files from sessions 370/374 (if any untracked) remain uncommitted pending authorization.

## One precise next task
Add an API-level order-invariance test for `_benchmark_list_alpha_correction` asserting that permuting the benchmark order leaves aggregate `deflated_alpha` (p_value, n_benchmarks) and per-benchmark metrics invariant up to matching. Probe `_benchmark_list_alpha_correction` signature first.

## Constraints
- Offline/committed fixtures only; no live network; no commits without explicit authorization; serial pytest only.
