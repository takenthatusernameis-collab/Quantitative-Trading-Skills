Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 247 — aggregate-path real-split pin through the `cpcv_analysis` multi-benchmark list branch)

- **Executed the task assigned in session 246's handoff:** `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` now exists in `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py` (now 28 tests). No production code, paired number, pin, or fixture changed.
  - Construction (mirrors the session-246 WF-list pin, adapted to CPCV): benchmarks on `data.index` explicitly (`close = 100·1.01^k` over `_make_data()`'s 520 bars); split benchmark `splits=0` except `2.0` at the median intended position derived in-test after a first plain run via `_run_cpcv`/`folds` (bar 234 in the probed construction — derived, not hardcoded) plus a plain second benchmark with the same close and no `splits` column, run via `_run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])` with a single-benchmark `_run_cpcv(_ImmediateLong, data, bench_split)` reference. Intended OOS union: 260 dates at positions 0–467 (non-contiguous across the 5 fold test groups).
  - (a/b) `summary["benchmark_total_return_common_window_per_benchmark"]` is a 2-list, each entry carrying all `COMMON_KEYS`; entry 0 recomputes from `_common_window_benchmark_diagnostic(bench_split, intended)` (`rel=1e-12` for the total, exact for start/end/`n` against the helper's own fields — NOT start == intended first bar, the CPCV series-head `pct_change` drop) and equals the single-benchmark CPCV common total and `2·1.01^259−1 = 25.3187831249`, while entry 1 recomputes from the plain helper and equals `1.01^259−1 = 12.1593915624` — entries differ asserted, both helpers share `n=259`. Here helper `n=259 < len(intended)=260` (intended starts at bar 0, so the head bar is dropped, unlike WF).
  - (c) `summary["benchmark_metrics"][0]["benchmark_total_return"]` (list-branch paired) recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over `oos_returns` (`rel=1e-12`, diff exactly `0.0` in probe) and equals the single-run paired `2·1.01^250−1 = 23.0643115366`, while `[1]` equals the plain paired `1.01^250−1 = 11.0321557683` via `_benchmark_stats`; asserts `len(oos_returns) < n_helper`, paired != plain paired, paired != entry-1 paired, paired != common, and paired parity with the single-benchmark run. The realized record is 250 bars spanning bar 234, so paired != common by window length (250 vs 259), not boundary asymmetry — both carry the split factor 2 because the realized record spans bar 234.
- **Docs:** `validation_methods.md` boundary-bar subsection gained an "Aggregate-path real-split pin for the `cpcv_analysis` multi-benchmark list branch (session 247)" paragraph (and the session-246 paragraph's follow-on sentence now reads that the OOS list pin remains); `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 gained the session-247 note. Both record that the CPCV list branch now carries a real-split pin and that the OOS list-branch pin remains the follow-on.

## Verified (actually run)

- Independent reproduction probe first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`, Python 3.14.4, numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1 / pytest 9.2.0 — note system python lacks numpy/scipy; probe kept outside the repo at `/home/runner/work/_temp/kilo-tmp/kilo/probe_247_cpcv_list.py`): intended union 260 dates at positions 0–467 (non-contiguous), median split bar 234 (2019-11-25); `per_bench[0]` = `25.31878312486221` (`n=259`, start 2019-01-02) == split helper == `2·1.01^259−1` == single-run common (exact), `per_bench[1]` = `12.159391562431106` == plain helper == `1.01^259−1`; realized `oos_returns` 250 bars (2019-01-03..2020-10-15, split bar in realized index), `benchmark_metrics[0]` = `23.06431153659489` recomputes via the splits path with diff exactly `0.0` and == single-run paired (exact) == `2·1.01^250−1`, `[1]` = `11.032155768297445` == plain paired == `1.01^250−1`. Every session-246 claimed value reproduced.
- `test_walk_forward_benchmark_common_window.py`: **28 passed** (27 pre-existing + 1 CPCV list real-split test).
- Guards `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` + `test_final_report_resolution_table_regression.py`: **10 passed** (38 total with the focused file). `QUANT_ALLOW_HELDOUT` unset (checked, exit 1 on grep). `git diff --check` clean.

## Approaches tried / failed — do not repeat

- (Session 242, carried forward) **Index-misaligned aggregate probe:** building the benchmark via `_growth_bench(len(data), split_at=<window bar>)` masks the split effect — `_growth_bench` dates start 2020-01-01 while `_make_data` starts 2019-01-01. Build the benchmark on `data.index` explicitly. (The older zero-splits `test_oos_split_benchmark_common_recomputes_from_helper` still uses `_growth_bench(len(data), ...)`; it is not a real-split pin — do not cite it as one.)
- (Sessions 240–241, carried forward) Aligned zero-`splits` inputs: no boundary asymmetry (paired-splits == paired-plain == common); the session-239 numbers reproduce only via an intended/realized one-bar offset. Do not "fix" either path based on the 239 numbers alone.
- (Sessions 243–247, carried forward) Do not describe aggregate paired != common (here `23.0643115366` vs `25.3187831249`) as a boundary-bar asymmetry: it is fully accounted for by realized `n=250` vs helper `n=259`.
- (Sessions 244–247, carried forward) Do not assert CPCV common-window start == intended first bar: the helper drops the series-head bar, so start is the second intended bar. Assert against the helper's own fields. (The WF-list construction differs: intended starts at bar 261, helper `n=196 == len(intended)` — do not generalize either way without probing.)
- Orphan-commit pattern (sessions 244–246): a test landed in an empty-message commit with no handoff. If you find partial work landed that way, probe it independently and strengthen/verify it rather than assuming it or redoing it blindly. (No orphan found this session; HEAD `ac5c10a` empty-message commit contained none of this session's work — the CPCV list test did not pre-exist.)

## One precise next task (§8.5: multi-benchmark list-branch real-split pin through `out_of_sample_validation` — last unpinned aggregate list cell)

Add `test_oos_list_real_split_benchmark_common_recomputes_from_helper`
to `tests/test_walk_forward_benchmark_common_window.py`, mirroring
`test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`
(session 247) and `test_wf_list_real_split_benchmark_common_recomputes_from_helper`
(session 246) but through `_run_oos`. Construction: build the split
benchmark exactly as in
`test_oos_real_split_benchmark_common_recomputes_from_helper` (on
`data.index`, `close = 100·1.01^k`, `splits=0` except `2.0` at one
strictly interior bar) — but derive the split bar in-test rather
than hardcoding 421: first plain run via `_run_oos`, intended index
from `results["train_val_test_split"]`
(`data.loc[split["test_start"]:split["test_end"]].index`, as the
existing OOS pins do), split at the median intended position. Plus
a plain second benchmark (same close, no `splits` column), run
`_run_oos(_ImmediateLong, data, [bench_split, bench_plain])` plus a
single-benchmark reference run, and assert:
(a) `summary["benchmark_total_return_common_window_per_benchmark"]`
is a 2-list whose entries each carry all `COMMON_KEYS`;
(b) entry 0 recomputes from
`_common_window_benchmark_diagnostic(bench_split, intended)`
(`rel=1e-12` for the total, exact for start/end/`n` against the
helper's own fields), equals the single-benchmark OOS run's common
total (`test_performance`/`summary`/`test_benchmark` surfaces — pin
which surfaces the list branch actually populates by probing first,
see below), and equals `2·1.01^n−1` for the helper `n`, while entry
1 recomputes from the plain helper and equals `1.01^n−1` — assert
entries differ and both helpers share the same `n`;
(c) the list-branch paired total recomputes via
`_compute_benchmark_returns` +
`_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over
the realized test record and equals the single-run paired
`2·1.01^102−1`, while entry 1 equals the plain paired
`1.01^102−1`; assert `len(test_returns) < n_helper`, paired != plain
paired, and paired != common.
Scoping evidence probed this session (re-probe independently before
pinning — pin only what reproduces; probe at
`/home/runner/work/_temp/kilo-tmp/kilo/probe_247_cpcv_list.py`,
second half; median-derived split bar 468, positions 416–519):
`per_bench[0]` = `4.629280234398994` (`n=104`) == split helper ==
`2·1.01^104−1` == single-run common, `per_bench[1]` =
`1.814640117199497` == plain helper == `1.01^104−1`, paired
`4.518361174785799` / `1.7591805873928998` (`2·1.01^102−1` /
`1.01^102−1`) over 102 realized test bars, recompute diff `0.0`.
Note this differs from the single OOS pin's hardcoded bar 421, but
the totals are identical because any strictly interior split gives
the same closed forms. **Surface warning (probed):** in the OOS
list branch, `benchmark_metrics` and the per-benchmark list live
only on `summary` (keys `benchmark_count`, `benchmark_metrics`,
`benchmark_total_return_common_window_per_benchmark`,
`multiple_benchmarks`); `test_performance` carries neither — do not
assert `per_bench`/`benchmark_metrics` there. The probe's surface
loop crashed at `test_benchmark` (a list in the list branch), so
verify `test_benchmark`'s exact shape by probing before asserting
anything about it. If the list branch diverges from the
single-benchmark path, stop and report the root cause rather than
adjusting the helper. After this pin, all three aggregate paths
carry both single-benchmark and list-branch real-split pins — the
§8.5 aggregate-pin series is complete; the next methodological task
should be chosen fresh from `FALSIFICATION_CHAIN_FINAL_REPORT.md`
§8.1–§8.4 (do not author V65).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
