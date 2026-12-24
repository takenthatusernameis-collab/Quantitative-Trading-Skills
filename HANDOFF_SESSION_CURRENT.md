---

Falsification-chain tally: 64/64 NOT SUPPORTED (V1–V64); chain closed.

## Session 370 Addendum (2026-12-24): walk_forward CLI multi-benchmark smoke test added

### What changed
- NEW `skills/quantitative-backtesting/tests/test_walk_forward_cli_multi_benchmark_list.py` (untracked, no production/existing test changes):
  - Mirrors `test_cpcv_cli_multi_benchmark_list.py` for the `walk_forward walk-forward` subcommand: two scaled OHLCV benchmarks derived from the committed `sample_ohlcv.csv` fixture, passed via `--benchmark b1 b2`.
  - Asserts the list-mode surface survives the CLI trip into `walk_forward_summary.json`: `benchmark_count == 2`, `multiple_benchmarks is True`, `benchmark_metrics` is a 2-list with `alpha_pvalue_original`/`alpha_pvalue` per row, and aggregate `deflated_alpha` is a dict with non-null `p_value` and `n_benchmarks == 2`.
- No production code, threshold, pin, fixture, or CLI-default changes; no committed artifact changes. Only this one new test file.

### What was actually verified
- New test: **1 passed in 1.28s** (pytest); script mode `OK`, exit 0.
- Mutation check (isolated copy `/tmp/mut_wf/test_wf.py`): passing a single benchmark makes `benchmark_count` `None` → the assertion fails at line 100. The test is load-bearing for the list branch (a single-benchmark run does not populate the list-mode fields).
- Focused regression slice (5 historical guards + new WF CLI test + CPCV CLI list test + WF CLI regime test): **84 passed, 11 skipped in 4.71s**, exit 0 — no regression against the 80/11 baseline.
- Environment: system Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1 / pytest 9.2.0. `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only. Monolithic `-n 4` forbidden (xdist deadlock); serial per-file. pytest `--timeout` unavailable (no plugin) — shell `timeout`.
- `git status`: only this one new untracked test file. No commit (repo convention: no commit without explicit authorization).

### What remains unresolved
- The new test is untracked/uncommitted; commit authorization not granted. Next agent commits if authorized, otherwise preserves the diff.
- Real ETF carry data remains DATA-BLOCKED (offline, probe 0/74 real-market files with carry columns; `results/carry_data_gap_356/probe.py`). `test_walk_forward_etf_carry_benchmark_aware.py` stays NOT IMPLEMENTED. Do not convert without sourced data + provenance per `results/carry_data_gap_356/SOURCING_PLAN.md`.
- The `out_of_sample_validation` CLI multi-benchmark smoke test has not been added (CPCV and walk-forward are covered). Optional follow-up only if a fast CLI fixture path exists; probe first.
- The API-level order-invariance test for `_benchmark_list_alpha_correction` (optional from session 366) is not yet added.
- No real-data `SUPPORTED` claim is made; this is synthetic machinery coverage only. Do not re-open the session-350 `...000846` MC claim (unsupported on this machine; trading-costs guards pass consistently).

### One precise next task
1. If commit authorization is granted: commit the new test file with a message such as "test: add walk_forward CLI multi-benchmark list smoke test (list-mode fields survive CLI trip)" and report the commit SHA; otherwise leave it untracked/uncommitted and preserve the diff above.
2. Optional follow-up only if desired: probe whether the `out_of_sample_validation` CLI subcommand supports `--benchmark nargs="+"` and, if so, add an analogous CLI smoke test asserting the list-mode surface (`benchmark_count`, `multiple_benchmarks`, `benchmark_metrics`, aggregate `deflated_alpha`). Probe first; do not assume a fast path.
3. Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and do not change thresholds/pins/fixtures/CLI defaults.

### Constraints / do not repeat
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default moves; no commits without explicit authorization.
- Background processes die silently between turns — foreground bash with raised timeout. Monolithic `pytest ... -n 4` deadlocks (xdist); serial per-file only. pytest `--timeout` unavailable (plugin absent) — use shell `timeout`/runner bounds with +60s headroom.
- Do not fabricate carry from OHLCV or use synthetic FX/futures carry for a real ETF verdict.
- Do not re-open the session-350 `...000846` MC "defect" (unsupported on this machine; trading-costs guards pass consistently).

## Session 371 Addendum (2026-12-24): probe out-of-sample CLI multi-benchmark surface

### Probe result
- `out-of-sample` subcommand inherits `--benchmark nargs="+"`, so multi-benchmark invocation is supported at the CLI.
- However the OOS list branch (`scripts/walk_forward.py` ~10525-10535) sets only `results["summary"]["benchmark_metrics"]` and `deflated_alpha`; it does NOT set `multiple_benchmarks` or `benchmark_count` (those fields appear only in the walk-forward/CPCV/Monte-Carlo paths at lines 1447-1448, 6291-6292, 13871-13872). An analogous smoke test asserting `benchmark_count == 2` / `multiple_benchmarks is True` would fail against the current implementation.

### One precise next task
Do not add the OOS CLI smoke test as-is. Either (a) add `multiple_benchmarks`/`benchmark_count` to the OOS list branch first (small production change + test), or (b) scope the OOS smoke test to only the fields actually produced (`benchmark_metrics` list length 2, aggregate `deflated_alpha` dict with non-null `p_value` and `n_benchmarks == 2`). Probe first; no fixture/threshold/CLI-default changes. Carry remains DATA-BLOCKED.
