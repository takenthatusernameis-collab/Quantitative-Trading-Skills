# Handoff — session complete (capacity_book now reflects the capped execution book)

## What changed

Resolved session 291 step 4 for `capacity_book`, option (b) (make `capacity_book` reflect the capped book):

`skills/quantitative-backtesting/scripts/walk_forward.py`:
- `_window_book_capacity` (walk_forward.py:4939) now accepts `max_impact: Optional[float] = None`; an unset cap resolves to the structural 0.0005 (5 bps) reference so default/unset runs are byte-identical to before (no published-number movement without a binding cap). A set cap scales capacity linearly (`max_impact * ADV_i / (|dw_i| * impact_coefficient)`, linear model), so a binding cap shrinks `capacity_book`.
- Threaded `max_impact`/`impact_model` through all 6 `_window_book_capacity` call sites: walk-forward period (1345), CPCV fold (5969), out-of-sample validation window (8552) and test window (8671), and the two Monte Carlo CLI paths (12829, 13491).

`skills/quantitative-backtesting/tests/test_walk_forward_book_diagnostic_max_impact.py`:
- Replaced `test_capacity_book_structural_identical_across_caps` (option (a)) with `test_capacity_book_reflects_run_max_impact` (option (b)): `capacity_book(None)` unchanged/deterministic (structural reference); `capacity_book(1e-6)` positive, smaller than, and different from `capacity_book(None)`, deterministic across runs.

## What was actually verified (evidence)

Environment: venv at /home/runner/work/_temp/kilo-tmp/kilo/venv (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0). Run via `env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python` from repo root.

Probe on `assets/example_data/sample_panel_ohlcv.csv` (cross_sectional_momentum, book pricing, impact_coefficient=1.0):
- max_impact=None: capacity_book=1,125,607.9835417233 (structural, UNCHANGED); gross_book=0.419048
- max_impact=1e-6: capacity_book=2,251.2159670834467 (binding cap SHRANK it); gross_book=0.022193 (differs)
→ capacity_book now DIFFERS across caps; unset stays at the structural reference; binding cap shrinks it.

Controlled cost-cap sweep (assigned next task, COMPLETE this session) on `assets/example_data/real_market_data/triple_panel.csv` (time_series_momentum, multi-symbol, book pricing, QUANT_ALLOW_HELDOUT unset), outputs under /tmp/fixedtrue_<LEVEL>:
- max_impact=0.0005 (5 bps, the structural reference): gross_book=1.0000, net_exposure=0.3675, gross_turnover=0.2308, capacity_book=11,200,064.75, OOS return=8.0361%
- max_impact=0.000005 (0.05 bps, binding): gross_book=0.8685, net_exposure=0.2940, gross_turnover=0.2007, capacity_book=112,000.65, OOS return=7.7377%
→ All four book_diagnostic/capacity fields DIFFER across caps (previously identical — the defect is fixed end-to-end). capacity_book under 0.05 bps is the capped-execution value (112,000.65 ≤ uncapped 11,200,064.75). OOS return difference = 0.2984 pp (monotonic: lower cap → lower return), ≤ ~0.30 pp matching COST_CAP_BINDINESS_EXPERIMENT.md.

Checks:
- `py_compile skills/quantitative-backtesting/scripts/walk_forward.py` → OK
- `test_walk_forward_book_diagnostic_max_impact.py` + `test_walk_forward_benchmark_common_window.py` + `test_panel_reference_pinned.py`: **35 passed** in 23.23s
- `test_walk_forward.py -k "book or capacity or max_impact or impact or walk_forward_book"`: **92 passed, 0 failed** (pre-existing CrossSectionalMomentum quantile warnings only)
- `git diff --check` clean; 2 files, 42 insertions / 11 deletions; working tree has edits only, **no commits**

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open final-report lines.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no V65; tally stays 64/64.

## Approaches already failed / avoided (do not repeat)

- Option (a): leave `capacity_book` structural (fixed internal cap) and document book_diagnostic carries the capped reading. Rejected — HANDOFF_SESSION_NEXT.md requires capacity_book to DIFFER across caps to validate the cost-cap fix end-to-end; option (a) leaves the defect (capacity_book blind to the run's cap).
- Computing capacity from the capped held book (duplicating `_window_book_diagnostic` capping logic): rejected as non-minimal; the proportional `max_impact` scaling in `book_capacity_estimate` already makes capacity_book responsive to a binding cap while keeping unset runs unchanged.
- Regeneration of the 50 stale `Infinity` artifacts: rejected (no invalid tokens present; risks value drift).
- Re-opening §8.5 funding-rate lines / authoring V65: rejected (chronology/chain protocol).

## One precise next task

Add `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` to `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py` (the §8.5 multi-benchmark list-branch real-split pin through `cpcv_analysis`, the next unpinned cell):

Construction: build the split benchmark exactly as in `test_cpcv_real_split_benchmark_common_recomputes_from_helper` (on `data.index`, `close = 100·1.01^k`, `splits=0` except `2.0` at the median intended position derived in-test after a first plain run via `_run_cpcv`/`folds` — do not hardcode bar 234, re-derive it), plus a plain second benchmark (same close, no `splits` column), run `_run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])` plus a single-benchmark reference run, and assert:
(a) `summary["benchmark_total_return_common_window_per_benchmark"]` is a 2-list whose entries each carry all `COMMON_KEYS`;
(b) entry 0 recomputes from `_common_window_benchmark_diagnostic(bench_split, intended)` (`rel=1e-12` for the total, exact for start/end/`n` against the helper's own fields — NOT start == intended first bar, the CPCV head-drop), equals the single-benchmark CPCV run's common total, and equals `2·1.01^n−1` for the helper `n`, while entry 1 recomputes from the plain helper and equals `1.01^n−1` — assert entries differ and both helpers share the same `n`;
(c) `summary["benchmark_metrics"][0]["benchmark_total_return"]` recomputes via `_compute_benchmark_returns` + `_benchmark_stats_with_splits(..., benchmark_data=bench_split)` over `oos_returns` and equals the single-run paired `2·1.01^250−1`, while `[1]` equals the plain paired `1.01^250−1`; assert `len(oos_returns) < n_helper`, paired != plain paired, and paired != common.

Scoping evidence probed in session 246 (re-probe independently before pinning; pin only what reproduces; probe at `/home/runner/work/_temp/kilo-tmp/kilo/probe_246_next.py`): with median split bar 234 (intended union 260 dates at positions 0–467, non-contiguous), `per_bench[0]` = `25.31878312486221` (`n=259`, start 2019-01-02) == split helper == `2·1.01^259−1` == single-run common (exact), `per_bench[1]` = `12.159391562431106` == plain helper == `1.01^259−1`, realized `oos_returns` 250 bars spanning bar 234, `benchmark_metrics` paired totals `23.06431153659489` (`2·1.01^250−1`, diff `0.0` vs recompute, == single-run paired) and `11.032155768297445` (`1.01^250−1`) — identical to the single-benchmark CPCV pin's numbers. If the list branch diverges from the single-benchmark path, stop and report the root cause rather than adjusting the helper. Follow-on after this: the same list-branch pin for `out_of_sample_validation` (median-derived split bar 468).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only (triple_panel.csv for the sweep; CPCV uses `_make_data` fixtures); no V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64; no commits unless explicitly asked; do not change the cap scaling formula without a separate pre-registered experiment.
