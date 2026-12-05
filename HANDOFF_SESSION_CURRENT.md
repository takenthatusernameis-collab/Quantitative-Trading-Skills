# Handoff — copy-paste guard + regression check (this session)

## What changed
- Prior agent (prior session): split the duplicated GOOGL/MSFT block out of `test_falsifiable_machinery_on_aapl_real_market_data_alt_benchmark` into its own test `test_falsifiable_machinery_on_googl_real_market_data_msft_benchmark`, registered in `TEST_REGISTRY`. No test logic/assertions altered; GOOGL/MSFT real-market coverage preserved (previously existed only via the accidental duplicate). (+4 lines)
- This session: added structural regression test `test_real_market_machinery_tests_each_copy_one_named_pair_and_call_run_hypothesis_test_once` in `skills/quantitative-backtesting/tests/test_falsifiable_hypothesis_example.py`. It asserts every `test_falsifiable_machinery_on_*_real_market_data*` function calls `run_hypothesis_test(` exactly once, and when its docstring names a (primary, benchmark) pair, the body copies exactly those two files into `sample_ohlcv.csv` / `sample_benchmark.csv`. Registered in `TEST_REGISTRY`. (+55 lines; the duplicated-block defect would have been caught by this: 2 `run_hypothesis_test(` calls + a body pair that doesn't match the docstring). Only this one file modified.

## What was actually verified
- `python3 -c "ast.parse(...)"` → syntax OK.
- New test passes standalone (import + call) and under `python3 -m pytest skills/quantitative-backtesting/tests/test_falsifiable_hypothesis_example.py::test_real_market_machinery_tests_each_copy_one_named_pair_and_call_run_hypothesis_test_once` → 1 passed in 0.98s.
- Full local falsifiable suite: `pytest .../test_falsifiable_hypothesis_example.py -k "not live_fetched"` → **39 passed, 1 deselected** (network live-fetch test), 271.55s (~4.5 min). The network-dependent `test_falsifiable_machinery_on_live_fetched_real_market_data` passed in the prior session and was NOT re-hit here (avoid Yahoo rate limits).
- Negative check: the guard's regex/count logic flags the historical defective body (2 `run_hypothesis_test(` calls; body pair GOOGL/MSFT vs docstring AAPL/GOOGL).
- `git status --short` → only `skills/quantitative-backtesting/tests/test_falsifiable_hypothesis_example.py` modified (`git diff --stat`: 1 file, +55).
- `test_reporting.py`: 62 passed, 11 skipped under pytest (no live regression; prior "9 failures" not reproducible under pytest).

## Environment notes (re-verified this session)
- `pytest 9.2.0` available via `python3 -m pytest`; `pytest-timeout` NOT installed, so `pytest.ini`'s `timeout`/`timeout_method` emit "Unknown config option" warnings (harmless).
- `matplotlib` absent → reporting-figure tests that import it fail (environment only).
- `pytest-xdist` still not pinned in `requirements.txt`; tests ran under `/tmp/venv`.

## What remains unresolved
- `results/` stale omega regeneration blocked offline (needs never-committed 2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `panel_warmup` default stays `False` (mixed Sharpe impact across panel families; live `--panel-warmup` flag at `skills/quantitative-backtesting/scripts/walk_forward.py:13344`, store_true, default False). Do NOT flip without a full repin plan — see next task.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default (breaks pinned panel numbers).
- Do NOT recover the 2515-row data from git or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT visible — run tests foreground with `python3 <file>`.
- When running the falsifiable suite, pass a large tool `timeout` (e.g. 1500000 ms); the local suite is ~4.5 min, longer with network.
- Do not commit unless explicitly asked.

## One precise next task
- Measure the `panel_warmup` impact across panel families to inform the default question — MEASUREMENT ONLY; do NOT flip the default and do NOT repin published numbers. Run walk-forward on 2–3 panel families with `--panel-warmup` on vs off and record the OOS Sharpe delta. Evidence: `--panel-warmup` flag at `walk_forward.py:13344`; its help warns the default-off cold-start "can FLIP OOS VERDICTS qualitatively (e.g., TSMOM Sharpe -0.12 -> +0.43 at baseline protocol)." Related docs: `WARMUP_ASYMMETRY_ANALYSIS.md`, `SKILL.md`, this handoff. Feasibility check first: confirm panel data fixtures exist and per-run runtime is bounded; scope to a small number of families.

(End of file)
