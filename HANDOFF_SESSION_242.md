Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 242 — real-split pin for the §8.5 splits-boundary convention)

- **Executed the task assigned in session 241's handoff:** extended the splits-boundary-convention pin to a benchmark with an actual split, in `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py` (now 23 tests):
  - `_growth_bench` gains an optional `split_at` parameter (backward-compatible; sets `splits=2.0` at that bar, default `None` preserves all prior calls).
  - New parametrized `test_real_split_benchmark_aligned_paired_equals_common` (`close = 100·1.01^k`, 2-for-1 split at bar 20, aligned intended/realized windows):
    - after the split, bars `[25:45]`: paired-splits (`_benchmark_stats_with_splits`) == paired-plain == common-split == common-plain == `1.01^20−1 = 0.2201900399`, `n=20`;
    - spanning the split, bars `[0:40]`: paired-splits == common-split == `2·1.01^39−1 = 1.9482450170`, `n=39` (series-head bar NaN-dropped), while paired-plain == common-plain == `1.01^39−1 = 0.4741225085`; asserts split != plain for the spanning window (and == after it), plus common start/end for both paths.
  - Semantic note recorded in the test comment and docs: split adjustment divides pre-split closes by 2 (split-date close taken as already post-split), so in this synthetic construction the split-date gross return is 2.02 (product `2·1.01^39`); the plain path ignores the `splits` column and compounds the continuous geometric close. Do not describe the plain spanning total for this fixture as an "artificial split drop" — the fixture's `close` does not drop at bar 20.
- **Docs:** `validation_methods.md` boundary-bar subsection gained a "Real-split extension (session 242)" paragraph with the probe table; `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 gained the session-242 real-split pin note. No production code, paired number, pin, or fixture changed.

## Verified (actually run)

- Reproduction probe first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`, numpy 2.5.4 / pandas 3.1.1; system python lacks numpy): after-split paired-split == paired-plain == common-split == common-plain == 0.2201900399479666 (`n=20`); spanning paired-split == common-split == 1.9482450170063759 (`n=39`, start `dates[1]`) vs plain 0.47412250850318793 (`n=39`) — exactly the session-241 handoff numbers, before pinning.
- `test_walk_forward_benchmark_common_window.py`: **23 passed** (21 pre-existing + 2 parametrized real-split cases).
- Guards `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` + `test_final_report_resolution_table_regression.py`: **10 passed** (33 total with the focused file). `QUANT_ALLOW_HELDOUT` unset (checked). `git diff --check` clean.

## Approaches tried / failed — do not repeat

- (This session, discarded probe) **Index-misaligned aggregate probe:** building the OOS benchmark via `_growth_bench(len(data), split_at=<test-window bar>)` masks the split effect — `_growth_bench` dates start 2020-01-01 while `_make_data` starts 2019-01-01, so the split-adjusted and plain helpers spuriously agree (1.8146401172 = `1.01^104−1`, `n=104`) on the shifted overlap. Do not reuse that construction for an aggregate real-split pin; build the benchmark on `data.index` explicitly (helper-level numbers on an aligned index were re-verified: split-adjusted `2·1.01^104−1 = 4.6292802344` vs plain `1.01^104−1` over bars 416–519).
- (Sessions 240–241, carried forward) Aligned zero-`splits` inputs: no boundary asymmetry (paired-splits == paired-plain == common); the session-239 numbers reproduce only via an intended/realized one-bar offset. Do not "fix" either path based on the 239 numbers alone.

## One precise next task (§8.5: aggregate-path real-split pin through `out_of_sample_validation`)

Add `test_oos_real_split_benchmark_common_recomputes_from_helper` to `tests/test_walk_forward_benchmark_common_window.py`: build the benchmark on `data.index` explicitly (`close = 100·1.01^k` over `_make_data()`'s 520 bars, `splits=0` except `2.0` at bar 421 — verified this session: the `_make_data` held-out test window is 2020-08-05..2020-12-28, positions 416–519, strictly interior start), run `_run_oos(_ImmediateLong, data, bench)`, and assert: (a) `test_performance` carries all `COMMON_KEYS`; (b) the common total recomputes from `_common_window_benchmark_diagnostic(bench, intended)` (`rel=1e-12`, `n=104`, start/end = intended first/last) and equals `2·1.01^104−1` while the plain (no-`splits`) helper over the same intended index gives `1.01^104−1` — assert aggregate common != plain helper; (c) the paired `benchmark_total_return` recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench)` over `test_returns`. Probe the aggregate numbers first (aligned-index helper values above are verified; aggregate paired was only probed on the misaligned construction) and pin only what reproduces; if the aggregate path diverges from the helper, stop and report the root cause rather than adjusting the helper.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
