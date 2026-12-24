# Handoff — Session 371 (2026-12-24): out-of-sample CLI benchmark order-invariance test added

## What changed
- NEW `skills/quantitative-backtesting/tests/test_out_of_sample_cli_benchmark_order_invariance.py` (untracked, no production/existing test changes):
  - Mirrors `test_walk_forward_cli_benchmark_order_invariance.py` for the `walk_forward out-of-sample` subcommand.
  - Two distinct (non-uniform-scaling) benchmark CSVs derived from `sample_ohlcv.csv` (seeds 99/7, drifts 0.0003/-0.0002, vols 0.01/0.015) passed in both orders.
  - Asserts benchmark_count/multiple_benchmarks survive the CLI trip, per-benchmark rows form the same multiset across orderings, aggregate `deflated_alpha` tracks each ordering's primary benchmark, and the two primaries differ so order dependence is actually exercised.
- No production code, threshold, pin, fixture, or CLI-default changes; no committed artifact changes. Only this one new test file.

## What was actually verified
- New test: **1 passed in 3.92s** (pytest); script mode `OK`, exit 0.
- Focused regression slice (OOS CLI multi-benchmark + OOS CLI order-invariance + WF CLI multi-benchmark + WF CLI order-invariance + CPCV API order-invariance): **5 passed** (run this session).
- Environment: offline/committed fixtures only. `QUANT_ALLOW_HELDOUT` unset.

## What remains unresolved
- The new test is untracked/uncommitted; commit authorization not granted. Next agent commits if authorized, otherwise preserves the diff.
- Real ETF carry data remains DATA-BLOCKED (offline; probe 0/74 real-market files with carry columns; `results/carry_data_gap_356/probe.py`). Do not convert without sourced data + provenance per `results/carry_data_gap_356/SOURCING_PLAN.md`.
- The API-level order-invariance test for `_benchmark_list_alpha_correction` on the out-of-sample path is not separately present (only CPCV has `test_cpcv_api_benchmark_order_invariance.py`); the shared function is already covered by the CPCV API test. Optional follow-up if a distinct OOS assertion is desired.
- No real-data `SUPPORTED` claim is made; machinery coverage only.

## One precise next task
1. If commit authorization is granted: commit the new test file with a message such as "test: add out-of-sample CLI benchmark order-invariance smoke test (aggregate tracks primary benchmark)" and report the commit SHA; otherwise leave it untracked/uncommitted and preserve the diff.
2. Optional follow-up: probe whether an API-level OOS order-invariance test adds distinct value beyond the shared CPCV API test; if so, mirror `test_cpcv_api_benchmark_order_invariance.py` for the OOS consumption path. Probe first.
3. Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and do not change thresholds/pins/fixtures/CLI defaults.

## Constraints (preserve)
`QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default moves; no commits without explicit authorization.
