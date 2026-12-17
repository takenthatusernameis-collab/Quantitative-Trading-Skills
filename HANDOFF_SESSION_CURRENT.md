# Handoff — session complete (baseline re-verification passed; cost-cap experiment closed)

## What changed

No code changes. The committed cap-inert baseline (`time_series_momentum`, `max_impact=0.0005`, multi-grid config) was re-run and confirmed byte-identical to published numbers under the fixed code:

| Metric | Published | Verified |
|--------|-----------|----------|
| Total OOS Return | 0.22538494612811322 | 0.22538494612811322 |
| OOS Sharpe | 0.8989088625231337 | 0.8989088625231336 |
| Capacity Book | $9,547,472.26 | $9,547,472.26 |

All regression tests pass:
- `test_walk_forward_book_diagnostic_max_impact.py` + `test_walk_forward_benchmark_common_window.py` + `test_panel_reference_pinned.py`: 35 passed
- `test_walk_forward.py -k "book or capacity or max_impact or impact or walk_forward_book"`: 92 passed
- `git diff --check`: clean

The cost-cap diagnostic experiment is **closed** — the default/unset `max_impact` path is unchanged, no committed capped artifact needs regeneration.

## What was actually verified (evidence)

Environment: venv at `/home/runner/work/_temp/kilo-tmp/kilo/venv` (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0).
Run via `env -u QUANT_ALLOW_HELDOUT ...` from `skills/quantitative-backtesting/scripts`.

Output: `/tmp/verify_baseline/metrics.json` matches `COST_CAP_BINDINESS_EXPERIMENT.md` pre-registered baseline exactly.
All 127 focused tests green (pre-existing CrossSectionalMomentum quantile warnings only).

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but **chronology-locked** — do not re-open final-report lines.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no V65; tally stays 64/64.
- List-branch real-split benchmark pins for `out_of_sample_validation` (and `cpcv_analysis`) remain as documented follow-ons in `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 (sessions 246–247 completed walk-forward + CPCV single-benchmark; list-branch for out-of-sample is the remaining item).

## Approaches already failed / avoided (do not repeat)

- Multi-grid cap sweep: confounded by per-period parameter selection (selection drift, not a cap effect); use the fixed single-combo controlled sweep only.
- Regeneration of the 50 stale `Infinity` artifacts: rejected.
- Re-opening §8.5 funding-rate lines / authoring V65: rejected (chronology/chain protocol).
- Weakening validation, flipping `panel_warmup`, moving thresholds/pins/fixtures, changing CLI defaults: rejected.

## One precise next task

**Complete the list-branch real-split benchmark pin for `out_of_sample_validation`** (the last remaining follow-on from the §8.5 benchmark alignment series in `FALSIFICATION_CHAIN_FINAL_REPORT.md`).

**Scope:** The single-benchmark real-split pins exist for all three aggregate paths (OOS validation session 243, walk-forward session 244, CPCV session 245). The list-branch (multi-benchmark) real-split pins exist for walk-forward (session 246) and CPCV (session 247). **The list-branch real-split pin for `out_of_sample_validation` is the only one not yet implemented.**

**Task:**
1. Read `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 (lines ~634–760) for the exact pre-registered construction: synthetic benchmark with `splits=2.0` at a known interior bar, `close = 100 * 1.01^k`, list `[bench_split, bench_plain]`.
2. Locate the existing list-branch test pattern in `tests/test_walk_forward_benchmark_common_window.py` (e.g., `test_wf_list_real_split_benchmark_common_recomputes_from_helper`, `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`).
3. Implement the matching list-branch test for `out_of_sample_validation` — pinned recomputation of `per_benchmark[0]` (split helper) and `per_benchmark[1]` (plain helper) against the common-window diagnostic, plus paired `benchmark_metrics` totals over realized `test_returns`.
4. Add the test to `tests/test_walk_forward_benchmark_common_window.py` (or a dedicated OOS list-branch file if preferred) and run the full guard suite.
5. Verify all 23 regression guards stay green; no committed numbers change; no V65; `QUANT_ALLOW_HELDOUT` unset.

**Constraints (unchanged):**
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- No V65; tally 64/64 NOT SUPPORTED.
- Do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults.
- All 23 regression guards must remain green.
- No commits unless explicitly asked.
- Do not change the cap scaling formula without a separate pre-registered experiment.

**Why this task:** It completes the documented §8.5 benchmark alignment series, is a bounded verification task (not an evaluation), uses only committed fixtures, and improves the methodological rigor of the benchmark comparison infrastructure without touching strategy logic or evaluation verdicts.

(End of file)