# Handoff — CLI multi-benchmark CPCV order-invariance guard added (prior assignment complete)

## What changed
- Prior assignment (session 365 §One precise next task) was already satisfied at session start:
  - HEAD `7ee8a9b` contains the CLI list-mode smoke test `skills/quantitative-backtesting/tests/test_cpcv_cli_multi_benchmark_list.py` (+133 lines).
  - HEAD `538cc99` contains the CPCV API list-branch positive control + metrics pin `skills/quantitative-backtesting/tests/test_cpcv_positive_control_synthetic_panel.py` (+207 lines).
  - No tracked files were modified by this session.
- New additive, uncommitted test file:
  - `skills/quantitative-backtesting/tests/test_cpcv_cli_benchmark_order_invariance.py`
  - Runs the `walk_forward cpcv` CLI twice with the two benchmark files swapped and asserts the list-mode surface, the per-benchmark metric multiset, and the aggregate Deflated Alpha are invariant to benchmark order (within 1e-9 rel / 1e-12 abs), with explicit aggregate `n_benchmarks == 2` and `p_value is not None`.
- No production code, threshold, pin, fixture, or CLI-default changes; no committed artifact changes.

## What was actually verified
- Committed CLI smoke test `test_cpcv_cli_multi_benchmark_list.py`: **1 passed in 1.01s**.
- Mutation checks on isolated copies (original workspace untouched):
  - Drop aggregate `deflated_alpha` from the CLI summary → committed test FAILS (`deflated_alpha must be a dict, got NoneType`).
  - Drop `benchmark_metrics` from the CLI summary → committed test FAILS (`benchmark_metrics must be a list, got NoneType`).
  - Force aggregate `n_benchmarks=1` → new order test FAILS at the `== 2` assertion (line ~136).
- Three positive-control suites (CPCV API 6 + OOS list 6 + walk-forward trending 7): **19 passed in 21.50s**.
- Combined focused slice (5 historical guards + CPCV API + CLI surface + new order test): **88 passed, 11 skipped in 5.52s**, exit 0.
- New order test alone: **1 passed in 1.84s**; script mode `OK`, exit 0.
- Environment: `/tmp/quant_venv` (Python 3.14.4, numpy 2.5.5, pandas 3.1.2, pytest 9.2.0). `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- `git status`: only the new untracked test file; no tracked modifications.

## Empirical finding (not a defect)
Swapping benchmark order leaves the per-benchmark row set identical and changes only (a) row order in `benchmark_metrics`/`benchmark_metrics_per_fold` and (b) aggregate last digits (~1e-16, e.g. p `0.9817758425014997` vs `0.9817758425014993`). Order invariance holds to floating-point summation noise; no verdict-relevant change.

## What remains unresolved
- The new order-invariance test is untracked/uncommitted; commit authorization was not granted. Next agent commits it if authorized, otherwise preserves the diff above.
- Real ETF carry data remains DATA-BLOCKED offline; do not retry or fabricate carry from OHLCV.
- No real-data `SUPPORTED` claim is made; all coverage is synthetic/committed-fixture machinery.

## One precise next task
1. If commit authorization is granted: commit the new test file with a message such as "test: assert CPCV CLI multi-benchmark order invariance (aggregate Deflated Alpha + per-benchmark set)" and report the commit SHA; otherwise leave it untracked/uncommitted and preserve the diff above.
2. Optional follow-up only if desired: add an API-level order-invariance test for `_benchmark_list_alpha_correction` (the CLI test covers CLI wiring; the API list branch is covered by positive controls but not by an explicit order test). Do not add pins to single-benchmark paths.
3. Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and do not change thresholds/pins/fixtures/CLI defaults.

## Constraints / do not repeat
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network.
- Monolithic `pytest ... -n 4`: xdist deadlock — serial per-file only. pytest `--timeout` unavailable (no plugin) — use shell `timeout`.
- Do not treat the absence of top-level `alpha`/`alpha_pvalue` in CPCV/OOS list mode as a defect; it is the documented interface convention.
- The session-350 MC "defect" is unsupported on this machine; do not re-open or regenerate the trading-costs artifact.
- Do not fabricate carry from OHLCV or use synthetic FX/futures carry for a real ETF verdict.