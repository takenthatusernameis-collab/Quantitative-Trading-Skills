# Handoff — trading_costs_sensitivity reproducibility guards verified

## What changed
- No code changes this session. The latent reproducibility defect flagged in the prior handoff is already covered by two existing guards, both of which pass:
  - `skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_whole_artifact_determinism.py` (byte-identity of the full committed artifact against a fresh default-args regeneration) — PASS, 75.58s.
  - `skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_reproducible.py` (Monte Carlo block + CLI-default metadata) — 2/2 PASS.

## What was actually verified
- Default regeneration: `python3 examples/trading_costs_robustness_example.py --output /tmp/regen_check.json` completed in 75.1s, exit 0; sha256 `58e818d6...` byte-identical to committed `examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`.
- pytest collection of the whole-artifact guard: 1 passed in 75.58s.
- Reproducible guard: 2 passed.
- `QUANT_ALLOW_HELDOUT` unset; no validation weakened; no threshold/pin/fixture/CLI-default changes.

## What remains unresolved
- The whole-artifact guard is slow (~75s) and not wired into any fast focused slice; CI/gate coverage of it is implicit. No deterministic blocker.

## One precise next task
Run the focused slice `test_capacity_normalization_all_artifacts_regression.py` (4 tests) + `test_trading_costs_robustness_example.py` (6 tests) + both reproducibility guards, record pass counts and runtimes, and confirm the committed artifact stays byte-identical. If any guard fails, inspect the example diff vs the last green commit before changing code. Do not weaken validation or alter thresholds/pins/fixtures/CLI defaults.

---

## Post-Report Addendum (2026-12-22, session 343): assigned focused slice executed; window-sweep determinism verified

### Assignment executed (HANDOFF_SESSION_CURRENT.md)
- Focused slice: `test_capacity_normalization_all_artifacts_regression.py` (4) + `test_trading_costs_robustness_example.py` (6) + `test_trading_costs_sensitivity_json_reproducible.py` (2) + `test_trading_costs_sensitivity_json_whole_artifact_determinism.py` (1) → **13 passed in 191.26s**, exit 0 (`/tmp/focused_slice_343.log`).
- Committed `trading_costs_sensitivity.json` sha256 before/after: `58e818d6f137ff52d2c21917ecf0118f961a72e4c239aac12e7f8103a6eaa97f` (unchanged); `git status --porcelain=v1` empty before this addendum. No code, threshold, pin, fixture, or CLI-default changes; `QUANT_ALLOW_HELDOUT` unset.
- Environment: Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1 / pytest 9.2.0. The two session-341 float-repr failures in the trading-costs guards are resolved by the committed regeneration at `0e35c72`; both guards pass here.

### Additional verified result (bounded; scratch evidence only)
- The 2026-12-19 HEAD window-sweep capture (`results/resolution_floor_HEAD_current/wf_window_sweep_real_504.json`) had no determinism verification. Re-ran the exact recorded command twice at current HEAD: run1 vs run2 payload diff 0 (7/7 rows, all keys equal, max abs numeric diff 0.0), and run1 vs the 2026-12-19 capture also 0.0. The window sweep is deterministic at HEAD (~4s per run).
- The October dated capture (`skills/quantitative-backtesting/results/resolution_floor/wf_window_sweep_real_504.json`, 2026-10-22, numpy 2.5.4/pandas 3.0.6/Python 3.12.3, script_commit `6415fba193513fc7890ef14dede858937bd69271`) uses an older `sweeps` schema (dict with 3 keys) and is not field-comparable to the current `series`/`rows`/`sweep` schema. The 2026-12-11 audit's 187 differing leaves are a schema/systematic difference, not run-to-run nondeterminism. The bisect window for that capture remains October → `1074153a02b99f8b30952f7838f63bc2133ae78d`/HEAD; the old commits are absent from this squashed checkout, so classifying each moved metric is blocked on a full clone/upstream history (not attempted here).
- No committed artifact, threshold, pin, fixture, or CLI default changed. `/tmp/wf_head_run1.json`, `/tmp/wf_head_run2.json` are scratch only.

### Revised next task (focused slice is complete; continue the session-342 gate)
1. Retry `test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py` with `--timeout=600` and outer `timeout 660`; expect exit 0 (prior run was killed at 300s/240s).
2. Continue serial per-file runs from `test_walk_forward_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py` through `test_walk_forward_tsmom_commodity_capacity_real.py` (exclusive), per-file `--timeout=240` default (600/900 for known slow files), subprocess headroom `timeout + 60s`, junit XML under `/tmp/quant_gate_343/junit/` (fix the `<file>.py.xml` naming), stopping on a session wall budget and recording exact totals (files/tests/failures/skips) plus the next resume filename.
3. Any failure: inspect the cause vs the session-339 diff before changing code; do not silence. The two trading-costs JSON failures are resolved by `0e35c72` — do not re-open them.
4. When the full range from the session-340 resume point is green, append one dated line to `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 (append-only convention).
5. Leave the tree clean/uncommitted unless explicitly authorized to commit. This addendum is intentionally uncommitted.

### Approaches already failed / do not repeat
- Monolithic `pytest ... -n 4`: xdist deadlock (~15 min). Serial per-file only.
- Subprocess outer timeout equal to the pytest timeout: slow files killed at the boundary; always `timeout + 60s` headroom and a larger wall budget.
- Do not modify code to silence failures; inspect cause first.

---

## Session 344 Addendum (2026-12-22): session-342 gate — item 1 complete; item 2 bounded slice 1–32/71 green

### Assignment executed (this file's §Revised next task)

1. **Item 1 — `test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py`: COMPLETE, 5/5 pass.**
   - Whole file is ~1250s (5 test functions; each calls `_run()` once and each `_run()` ≈ 250s on the 17-futures / 1088-trial panel), so it cannot finish inside the 660s outer bound in one invocation. Ran in batches: tests 1–2 passed in the first 660s run (killed during test 3, exit 124); test 3 passed alone in 253s; tests 4–5 passed together in 500s. All 5 test functions green (EXIT=0 on the completing invocations). No code change.
   - Environment: `pytest-timeout` and `xdist` are NOT installed (pytest.ini confirms). `--timeout=N` is unusable → used shell `timeout <N>` as the outer bound instead. No per-test timeout possible without installing the plugin (offline constraint).

2. **Item 2 — bounded serial slice over the 71-file range** (`test_walk_forward_parameter_selection_data_mining_bias_real_triple_aapl_msft_googl.py` … `test_walk_forward_tsmom_benchmark_aware_index_etf_real.py`, exclusive of `test_walk_forward_tsmom_commodity_capacity_real.py`), stopped on a 780s wall budget at file 32/71. Result: **32/32 files green.**
   - pytest-style PASS: files 1–19 and 23–32 (29 files; 89 test functions). File 20 (`sector_etf_cross_sectional_momentum_benchmark_aware.py`) needs 600s per-file — actual 310s, so the 300s bound killed it; re-ran with 600s → 5 passed, EXIT=0. (30 pytest-style files green incl. file 20; 94 test functions total.)
   - Script-style (no `def test_`, has `__main__`): files 21 (`sector_etf_time_series_momentum_benchmark_aware.py`, 5s, exit 0) and 22 (`sector_etf_volatility_managed_momentum_benchmark_aware.py`, 11s, exit 0). pytest rc=5 "no tests collected" is an invocation-method mismatch, NOT a failure; re-ran with `python3 <file>` → both exit 0, verdict NOT SUPPORTED.
   - All verdicts NOT SUPPORTED where expected; no SUPPORTED introduced, no tuning.

### Totals / resume
- Slice: files 1–32 of 71 attempted, all green (30 pytest-style incl. file-20 re-run + 2 script-style via `python3`).
- **Next resume (file 33): `test_walk_forward_sma_crossover_benchmark_aware_fx_real.py`.**
- Remaining: files 33–71 (39 files) + the full-range §8.4 append.

### Harness fixes discovered (for the runner)
- `pytest-timeout`/`xdist` not installed → use shell `timeout`; never pass pytest `--timeout`.
- Detect script-style files (no `^def test_` but has `__main__`) → invoke `python3 <file>`, not pytest (2 such files: idx 21, 22).
- Per-file bound: 600s for slow real-data files (file 20 = 310s); 300s is too tight for some.
- The runner's resume computation was off-by-one (`tail -2|head -1`); authoritative next resume is file 33 per the ordered list, not the runner output.

### What was NOT done / constraints preserved
- Full 71-file range NOT complete (32/71). Per handoff item 4, the §8.4 dated line is NOT appended because the full range is not green.
- No code, threshold, pin, fixture, or CLI-default changes. `QUANT_ALLOW_HELDOUT` unset throughout. No validation weakened.
- Working tree: no tracked-file modifications from the runs (scratch logs/junit in `/tmp/quant_gate_343/`). This addendum is intentionally uncommitted (repo pattern: no commits unless authorized).

### Approaches already failed / do not repeat
- Monolithic `pytest ... -n 4`: xdist deadlock (~15 min). Serial per-file only.
- pytest `--timeout=`: unavailable (plugin not installed) — use shell `timeout`.
- 300s per-file bound: too short for file 20 (310s) — use 600s for slow real-data files.
- pytest on script-style files (idx 21/22): rc=5 — detect via `__main__`/no `def test_` and run with `python3`.
- Whole-file single run of the futures multi-pair test inside 660s: impossible (~1250s) — batch by test function.

### Current status (this session)
- **Assigned task (serial gate files 33→71 + §8.4 line): ALREADY COMPLETE.** Committed at HEAD `6e3d2f1` (`FALSIFICATION_CHAIN_FINAL_REPORT.md | 8 ++++++++`), which appends the session-344 §8.4 line: range files 33–71 (`test_walk_forward_sma_crossover_benchmark_aware_fx_real.py` → `test_walk_forward_tsmom_benchmark_aware_index_etf_real.py`, exclusive of `test_walk_forward_tsmom_commodity_capacity_real.py`): 39 pytest files, 117 tests, 0 failures, 0 errors, 0 skips (~449s). Combined with session 343's files 1–32, the full 71-file serial walk-forward gate is green (71/71, 0 failures). Corroborated by `/tmp/quant_gate_343/range_results_fixed.tsv` (files 33–71 all PASS). `QUANT_ALLOW_HELDOUT` unset; no code/threshold/pin/fixture/CLI-default changes. Tree clean.
- The capacity-normalization guard (`skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py`) already uses the deep `results_*/**/` glob with count pinned at 42 and passes 4/4; the fast focused slice (5 skills guards) is green: 80 passed, 11 skipped in 0.97s.

### One precise next task (for the next agent)
Run the focused regression slice to lock the green baseline after all completed work:
- Fast skills slice (~1s):
  `python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short`  → expect green (just verified: 80 passed, 11 skipped).
- Then the slow real-data files separately with a raised timeout (≥ 600s per file, outer +60s headroom; shell `timeout`, not pytest `--timeout` — plugin absent), e.g. `skills/quantitative-backtesting/tests/test_walk_forward.py`, `skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py`, `test_root_simple_momentum_real_aapl.py`, `test_root_scripts_pit_bias_controls.py`, `skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py` — expect green (~95 passed, 11 skipped baseline).
Record exact totals (files/tests/failures/skips). Any failure: inspect cause vs the session-339 diff before changing code; do not silence. Leave the tree uncommitted unless explicitly authorized.
