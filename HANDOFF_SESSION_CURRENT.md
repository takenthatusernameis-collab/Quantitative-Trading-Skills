Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists).

## What changed (this session)

No code change; no repo edits, no commits. Executed the assigned real-pipeline negative-control task for the futures common-OOS-window benchmark parity gate entirely in /tmp scratch (working tree clean before and after).

## What was actually verified (evidence)

Environment: venv at /home/runner/work/_temp/kilo-tmp/kilo/venv (numpy 2.5.5, pandas 3.1.2, scipy 1.18.1 installed from /tmp/wheels; system python lacks numpy/pandas). Runs via `env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python` from repo root.

- Baseline (unperturbed) `skills/quantitative-backtesting/tests/verify_futures_common_window_benchmark_parity.py`: **EXIT=0**. Common OOS window 2017-03-31 to 2022-12-30 (866 bars); common-window benchmark return 0.170640 identical across all 5 classes (Carry, Cross Sectional Momentum, Macro Regime Allocation, Time Series Momentum, Volatility Risk Premium); prints `ALL NOT SUPPORTED — common-window benchmark parity holds.` Full output saved to /tmp/futures_parity_unperturbed_final.out.
- Negative control `/tmp/futures_parity_negative_control.py`: imports `verify_futures_common_window_benchmark_parity`, monkeypatches `run_class_test` so exactly one class (`cross_sectional_momentum`) has `benchmark_returns` perturbed by +1e-9 per bar (other four intact); no repo file edited. **EXIT=1**. Output: `Common-window benchmark return: 0.170641 (identical across all 5 classes: False)`; Cross Sectional Momentum = 0.170641, other four = 0.170640; `FAIL: common-window benchmark returns differ by 1.0136124461990192e-06 (tolerance 1e-12)`. It does NOT print `ALL NOT SUPPORTED — common-window benchmark parity holds.` or exit 0 — the gate detects divergence.
- Unperturbed path re-confirmed after the perturbed run (separate process, monkeypatch not persisted): **EXIT=0**, same 866-bar window, BM Common 0.170640, parity True (second baseline run above).

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; tally stays 64/64; no commits unless asked.

## Approaches already failed / avoided

- Regeneration of the 50 stale `Infinity` artifacts: rejected (session 282); moot.
- Re-opening §8.5 funding-rate lines: rejected (chronology-locked).

## One precise next task

Per `HANDOFF_NEXT.md` (session 246 → 247, next unpinned §8.5 cell): add `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` to `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py`, mirroring the WF-list real-split pin (session 246) but through `cpcv_analysis`:

1. Build the split benchmark on `data.index` (`close = 100·1.01^k`), `splits=0` except `2.0` at the median intended position derived in-test after a first plain `_run_cpcv`/`folds` run — do not hardcode bar 234; re-derive it. Plus a plain second benchmark (same close, no `splits` column).
2. Run `_run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])` plus a single-benchmark reference run.
3. Assert (a) `summary["benchmark_total_return_common_window_per_benchmark"]` is a 2-list with all `COMMON_KEYS` per entry; (b) entry 0 recomputes from `_common_window_benchmark_diagnostic(bench_split, intended)` (`rel=1e-12` total, exact start/end/`n` vs helper's own fields — NOT start == intended first bar, CPCV head-drop), equals single-benchmark CPCV common total, equals `2·1.01^n−1` for helper `n`; entry 1 from plain helper equals `1.01^n−1`; entries differ; both helpers share `n`; (c) `summary["benchmark_metrics"][0]["benchmark_total_return"]` recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over `oos_returns`, equals single-run paired `2·1.01^250−1`, `[1]` equals plain paired `1.01^250−1`; assert `len(oos_returns) < n_helper`, paired != plain paired, paired != common.

Scoping evidence carried forward from session 246 (re-probe independently before pinning; pin only what reproduces; if the list branch diverges from the single-benchmark path, stop and report the root cause rather than adjusting the helper): median split bar 234, intended union 260 dates positions 0–467; `per_bench[0]` = 25.31878312486221 (`n=259`, start 2019-01-02) == `2·1.01^259−1`; `per_bench[1]` = 12.159391562431106 == `1.01^259−1`; realized `oos_returns` 250 bars spanning bar 234; paired totals 23.06431153659489 (`2·1.01^250−1`, diff 0.0 vs recompute, == single-run) and 11.032155768297445 (`1.01^250−1`). Follow-on: same list-branch pin for `out_of_sample_validation` (median split bar 468; `per_bench[0]` = 4.629280234398994 `n=104` == `2·1.01^104−1`; paired 4.518361174785799 / `1.01^102−1` over 102 realized bars).

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults; real data only for evaluations; tally stays 64/64.
