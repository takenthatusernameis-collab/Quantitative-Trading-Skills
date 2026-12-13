Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 248 — aggregate-path real-split pin through the `out_of_sample_validation` multi-benchmark list branch)

- **Executed the task assigned in session 247's handoff:** `test_oos_list_real_split_benchmark_common_recomputes_from_helper` now exists in `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py` (now 29 tests). No production code, paired number, pin, or fixture changed.
  - Construction (mirrors `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`, session 247, and `test_wf_list_real_split_benchmark_common_recomputes_from_helper`, session 246, but through `_run_oos`): benchmarks on `data.index` explicitly (`close = 100·1.01^k` over `_make_data()`'s 520 bars); split benchmark `splits=0` except `2.0` at the median intended position derived in-test after a first plain run via `_run_oos` (bar 468, positions 416–519 — derived, NOT hardcoded; differs from the single OOS pin's hardcoded bar 421) plus a plain second benchmark with the same close and no `splits` column, run via `_run_oos(_ImmediateLong, data, [bench_split, bench_plain])` plus a single-benchmark `_run_oos(_ImmediateLong, data, bench_split)` reference. Intended OOS window: `data.loc[test_start:test_end].index`, 104 dates at positions 416–519.
  - (a/b) `summary["benchmark_total_return_common_window_per_benchmark"]` is a 2-list, each entry carrying all `COMMON_KEYS`; entry 0 recomputes from `_common_window_benchmark_diagnostic(bench_split, intended)` (`rel=1e-12` for the total, exact for start/end/`n` against the helper's own fields — NOT start == intended first bar, though here they coincide because intended starts at bar 416) and equals the single-benchmark OOS run's common total and `2·1.01^104−1 = 4.6292802344`, while entry 1 recomputes from the plain helper and equals `1.01^104−1 = 1.8146401172` — entries differ asserted, both helpers share `n=104` (== len(intended); intended starts at bar 416, so no series-head `pct_change` drop, unlike CPCV).
  - (c) `summary["benchmark_metrics"][0]["benchmark_total_return"]` (list-branch paired) recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over `results["test_performance"]["test_returns"]` (`rel=1e-12`, diff exactly `0.0` in probe) and equals the single-run paired `2·1.01^102−1 = 4.5183611748`, while `[1]` equals the plain paired `1.01^102−1 = 1.8146401172`; asserts `len(test_returns) < n0` (102 < 104), paired != plain paired, paired != entry-1 paired, paired != common, and paired parity with the single-benchmark run. The realized record is 102 bars spanning bar 468, so paired != common by window length (102 vs 104), not boundary asymmetry — both carry the split factor 2.
- Surface shape confirmed by probe (probe kept outside the repo at `/home/runner/work/_temp/kilo-tmp/kilo/probe_248_oos_list.py`): in the OOS list branch, `benchmark_metrics` and `benchmark_total_return_common_window_per_benchmark` live only on `summary` (keys `benchmark_count`, `benchmark_metrics`, `benchmark_total_return_common_window_per_benchmark`, `multiple_benchmarks`); `test_performance` carries neither; `test_benchmark` is a list of 2 dicts. Do not assert per-benchmark/paired metrics on `test_performance` for OOS list.

## Verified (actually run)

- Independent reproduction probe first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`, Python 3.14.4, numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1; system python lacks numpy; probe kept outside the repo): intended window 104 dates at positions 416–519, derived split bar 468 (2020-10-16); `per_bench[0]` = `4.629280234398992` (`n=104`, start 2020-08-05) == split helper == `2·1.01^104−1` == single-run common (exact), `per_bench[1]` = `1.8146401171994961` == plain helper == `1.01^104−1`; realized `test_returns` 102 bars, `benchmark_metrics[0]` = `4.518361174786` recomputes via the splits path with diff exactly `0.0` and == single-run paired (exact) == `2·1.01^102−1`, `[1]` = `1.759180587393` == plain paired == `1.01^102−1`.
- `test_walk_forward_benchmark_common_window.py`: **29 passed** (28 pre-existing + 1 OOS list real-split test).
- Guards `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` + `test_final_report_resolution_table_regression.py`: **10 passed** (39 total with the focused file). `QUANT_ALLOW_HELDOUT` unset (checked). `git diff --check` clean.

## Approaches tried / failed — do not repeat

- (Session 242, carried forward) **Index-misaligned aggregate probe:** building the benchmark via `_growth_bench(len(data), split_at=<window bar>)` masks the split effect — `_growth_bench` dates start 2020-01-01 while `_make_data` starts 2019-01-01. Build the benchmark on `data.index` explicitly.
- (Sessions 240–241, carried forward) Aligned zero-`splits` inputs: no boundary asymmetry; the session-239 numbers reproduce only via an intended/realized one-bar offset. Do not "fix" either path based on the 239 numbers alone.
- (Sessions 243–248, carried forward) Do not describe aggregate paired != common as a boundary-bar asymmetry: it is fully accounted for by realized vs helper window length.
- (Sessions 244–248, carried forward) Do not assert common-window start == intended first bar blindly: assert start/end/n against the helper's own fields.
- (Sessions 244–248, carried forward) OOS list branch: `benchmark_metrics`/per-benchmark list live only on `summary`; `test_performance` carries neither; `test_benchmark` is a list. Do not assert these on `test_performance` or treat `test_benchmark` as a scalar.
- Do not hardcode the OOS split bar (421 is the single-pin value; the list pin derives 468 in-test).
- Orphan-commit pattern (sessions 244–246): probe any partial work independently rather than assuming it.

## What remains unresolved

- The §8.5 aggregate-pin series is now complete: all three aggregate paths (out-of-sample, walk-forward, CPCV) carry both single-benchmark and multi-benchmark list-branch real-split pins. No further pin in this series.
- Full single-invocation quant gate still cannot complete in-session (~60+ min); chunked per-file evidence stands as the substitute.
- Open methodological items (choose the next task fresh from `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.1–§8.4; §8.1 and §8.2 are COMPLETED):
  - §8.3 Capacity Estimation Refinement (Medium): validation against known liquidity events; regime-dependent participation rates — both remain future work.
  - §8.4 Regime-Conditioned Falsification (Medium): extend walk-forward to report falsification criteria conditional on market regime (bull/bear/sideways via returns-based regime detector).
  - §8.5 Cost Realism Audit (Medium, per `AUDIT_BORROW_COST_REALISM.md`): borrow-cost audit and crypto funding-rate limitation (Yahoo spot lacks funding rates) remain open.
- Per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §12: produce a pre-registration for a methodological task, not an evaluation. Do not author V65; tally stays 64/64.

## One precise next task

Select one bounded methodological refinement from `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 (§8.3 capacity-validation against a known liquidity event, or regime-dependent participation), §8.4 (regime-conditioned falsification criteria), or §8.5 (borrow-cost / crypto funding-rate realism audit), write a pre-registration for it (hypothesis + falsification criteria + data/provenance + cost assumptions), and implement the smallest verifiable slice. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; do not weaken validation or change any CLI default.

(End of file)
