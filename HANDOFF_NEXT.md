Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 246 — aggregate-path real-split pin through the `walk_forward_analysis` multi-benchmark list branch)

- **Executed the task assigned in session 245's handoff:** `test_wf_list_real_split_benchmark_common_recomputes_from_helper` now exists in `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py` (now 27 tests). Note: HEAD (`fff38f9`, empty commit message) had already landed this test (96 lines) with no handoff; this session probed the WF-list numbers independently, confirmed every claimed value, and strengthened the landed test to parity with the WF/CPCV single-benchmark pins (added `expected1.n == n0`, the `len(realized) < n0` assert, paired != plain-paired / paired != entry-1-paired / paired != common asserts for `benchmark_metrics[0]`, and session-246 comments explaining helper `n=196` vs realized `n=190`; also reformatted one compressed call to sibling style). No production code, paired number, pin, or fixture changed.
  - Construction: benchmarks on `data.index` explicitly (`close = 100·1.01^k` over `_make_data()`'s 520 bars; split benchmark `splits=0` except `2.0` at the median intended position derived in-test after a first plain run — bar 359, date 2020-05-18 — plus a plain second benchmark with the same close and no `splits` column), run via `_run(_ImmediateLong, data, [bench_split, bench_plain])` with a single-benchmark `_run(_ImmediateLong, data, bench_split)` reference. Intended OOS union: 196 dates at positions 261–456 (2020-01-01..2020-09-30).
  - (a/b) `summary["benchmark_total_return_common_window_per_benchmark"]` is a 2-list, each entry carrying all `COMMON_KEYS`; entry 0 recomputes from `_common_window_benchmark_diagnostic(bench_split, intended)` (`rel=1e-12` for the total, exact for start/end/`n`) and equals the single-benchmark WF common total and `2·1.01^196−1 = 13.0610987110`, while entry 1 recomputes from the plain helper and equals `1.01^196−1 = 6.0305493555` — entries differ asserted. Here helper `n=196 == len(intended)` (intended starts at bar 261, so no series-head `pct_change` drop, unlike CPCV).
  - (c) `summary["benchmark_metrics"][0]["benchmark_total_return"]` (list-branch paired) recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over `oos_returns` (`rel=1e-12`, diff exactly `0.0` in probe) and equals the single-run paired `2·1.01^190−1 = 12.2461910431`, while `[1]` equals the plain paired `1.01^190−1 = 5.6230955216` via `_benchmark_stats`; asserts paired == split closed form, paired != plain paired, paired != entry-1 paired, paired != common, and paired parity with the single-benchmark run. The realized record is 190 bars spanning bar 359, so paired != common by window length (190 vs 196), not boundary asymmetry — both carry the split factor 2 because the realized record spans bar 359.
- **Docs:** `validation_methods.md` boundary-bar subsection gained an "Aggregate-path real-split pin for the `walk_forward_analysis` multi-benchmark list branch (session 246)" paragraph; `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 gained the session-246 note. Both record that the WF list branch now carries a real-split pin and that the CPCV/OOS list-branch pins remain follow-ons.

## Verified (actually run)

- Independent reproduction probes first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`, numpy 2.5.4 / pandas 3.1.1; system python lacks numpy; probes kept outside the repo at `/home/runner/work/_temp/kilo-tmp/kilo/probe_246_list.py` and `/home/runner/work/_temp/kilo-tmp/kilo/probe_246_next.py`, plus session 245's `probe_245_list.py` rerun this session): intended union 196 dates at positions 261–456, median split bar 359 (2020-05-18); `per_bench[0]` = `13.061098710987936` (`n=196`, 2020-01-01..2020-09-30) == split helper == `2·1.01^196−1` == single-run common (exact), `per_bench[1]` = `6.030549355493968` == plain helper == `1.01^196−1`; realized `oos_returns` 190 bars (first 2020-01-03, split bar in realized index), `benchmark_metrics[0]` = `12.246191043125263` recomputes via the splits path with diff exactly `0.0` and == single-run paired (exact) == `2·1.01^190−1`, `[1]` = `5.6230955215626315` == plain paired == `1.01^190−1`.
- `test_walk_forward_benchmark_common_window.py`: **27 passed** (26 pre-existing + 1 WF list real-split test).
- Guards `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` + `test_final_report_resolution_table_regression.py`: **10 passed** (37 total with the focused file). `QUANT_ALLOW_HELDOUT` unset (checked). `git diff --check` clean.

## Approaches tried / failed — do not repeat

- (Session 242, carried forward) **Index-misaligned aggregate probe:** building the benchmark via `_growth_bench(len(data), split_at=<window bar>)` masks the split effect — `_growth_bench` dates start 2020-01-01 while `_make_data` starts 2019-01-01. Build the benchmark on `data.index` explicitly. (The older zero-splits `test_oos_split_benchmark_common_recomputes_from_helper` still uses `_growth_bench(len(data), ...)`; it is not a real-split pin — do not cite it as one.)
- (Sessions 240–241, carried forward) Aligned zero-`splits` inputs: no boundary asymmetry (paired-splits == paired-plain == common); the session-239 numbers reproduce only via an intended/realized one-bar offset. Do not "fix" either path based on the 239 numbers alone.
- (Sessions 243–246, carried forward) Do not describe aggregate paired != common (here `12.2461910431` vs `13.0610987110`) as a boundary-bar asymmetry: it is fully accounted for by realized `n=190` vs helper `n=196`.
- (Sessions 244–245, carried forward) Do not assert CPCV common-window start == intended first bar: the helper drops the series-head bar, so start is the second intended bar. Assert against the helper's own fields. (The WF-list construction differs: intended starts at bar 261, helper `n=196 == len(intended)`, helper start == intended first bar — do not generalize either way without probing.)
- Orphan-commit pattern (sessions 244–246): a test landed in an empty-message commit (`868efe2`, `51a7e67`, `fff38f9`) with no handoff. If you find partial work landed that way, probe it independently and strengthen/verify it (as done here) rather than assuming it or redoing it blindly.

## One precise next task (§8.5: multi-benchmark list-branch real-split pin through `cpcv_analysis` — next unpinned cell)

Add `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`
to `tests/test_walk_forward_benchmark_common_window.py`. Construction:
build the split benchmark exactly as in
`test_cpcv_real_split_benchmark_common_recomputes_from_helper` (on
`data.index`, `close = 100·1.01^k`, `splits=0` except `2.0` at the
median intended position derived in-test after a first plain run via
`_run_cpcv`/`folds` — do not hardcode bar 234, re-derive it), plus a
plain second benchmark (same close, no `splits` column), run
`_run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])` plus a
single-benchmark reference run, and assert:
(a) `summary["benchmark_total_return_common_window_per_benchmark"]`
is a 2-list whose entries each carry all `COMMON_KEYS`;
(b) entry 0 recomputes from
`_common_window_benchmark_diagnostic(bench_split, intended)`
(`rel=1e-12` for the total, exact for start/end/`n` against the
helper's own fields — NOT start == intended first bar, the CPCV
head-drop), equals the single-benchmark CPCV run's common total, and
equals `2·1.01^n−1` for the helper `n`, while entry 1 recomputes from
the plain helper and equals `1.01^n−1` — assert entries differ and
both helpers share the same `n`;
(c) `summary["benchmark_metrics"][0]["benchmark_total_return"]`
recomputes via `_compute_benchmark_returns` +
`_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over
`oos_returns` and equals the single-run paired `2·1.01^250−1`, while
`[1]` equals the plain paired `1.01^250−1`; assert
`len(oos_returns) < n_helper`, paired != plain paired, and
paired != common.
Scoping evidence probed this session (re-probe independently before
pinning; pin only what reproduces; probe at
`/home/runner/work/_temp/kilo-tmp/kilo/probe_246_next.py`): with
median split bar 234 (intended union 260 dates at positions 0–467,
non-contiguous), `per_bench[0]` = `25.31878312486221` (`n=259`, start
2019-01-02) == split helper == `2·1.01^259−1` == single-run common
(exact), `per_bench[1]` = `12.159391562431106` == plain helper ==
`1.01^259−1`, realized `oos_returns` 250 bars spanning bar 234,
`benchmark_metrics` paired totals `23.06431153659489`
(`2·1.01^250−1`, diff `0.0` vs recompute, == single-run paired) and
`11.032155768297445` (`1.01^250−1`) — identical to the single-benchmark
CPCV pin's numbers. If the list branch diverges from the
single-benchmark path, stop and report the root cause rather than
adjusting the helper. Follow-on after this: the same list-branch pin
for `out_of_sample_validation` (also probed this session, same probe
file: median-derived split bar 468 — note this differs from the single
OOS pin's hardcoded bar 421, but the totals are identical because any
strictly interior split gives the same closed forms — `per_bench[0]`
= `4.629280234398994` (`n=104`) == `2·1.01^104−1`, `per_bench[1]` =
`1.814640117199497` == `1.01^104−1`, paired `4.518361174785799` /
`1.01^102−1` pair over 102 realized bars; surfaces differ there:
`benchmark_metrics` and the per-benchmark list live only on
`summary`/`test_benchmark`, not `test_performance`).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
