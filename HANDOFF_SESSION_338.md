# Handoff — Session 338: assigned §8.5 CPCV list pin verified green; final-report §8.5 staleness corrected

## State of play

The task assigned in `HANDOFF_TC_REGENERATION_COMPLETE.md` / `HANDOFF_NEXT.md` §8.5 — add
`test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` — was **already present and
green** in the tree at session start (it is the session-247 test; the handoff was stale on this
point). I did not duplicate it. I independently probed it, re-ran the focused slice, found one
contradiction in the durable record, and corrected that record. No production code, thresholds,
pins, fixtures, CLI defaults, or committed measurement artifacts were changed. The only
working-tree changes are an uncommitted append to `FALSIFICATION_CHAIN_FINAL_REPORT.md` and
this untracked handoff file (no commit; standing constraint).

## What changed

1. **Verified the assigned CPCV list-branch pin** (`skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py::test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`):
   - standalone and in the full file: **29 passed** (file total), including the CPCV list pin and the session-248 OOS list pin;
   - independently reproduced its values via a trace probe (no test edits): helper `n=259` (intended 260 dates, series-head bar dropped by `pct_change`), realized `oos_returns` 250 bars, `per_bench[0] = 25.31878312486221`, `per_bench[1] = 12.159391562431106`, paired `23.06431153659489` / `11.032155768297445`; all assertions green.
2. **Fixed a real durable-record defect:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 ended the session-247 paragraph with "The list-branch real-split pin for `out_of_sample_validation` remains the follow-on," but the session-248 test existed and passed. Appended a dated session-248 paragraph with the independently probed numbers (helper `n=104`, realized 102 bars, `per_bench[0] = 4.629280234398992`, `per_bench[1] = 1.8146401171994961`, paired `4.5183611747858` / `1.7591805873928998`) and stated the §8.5 aggregate-pin series is complete. This is an append/correction, not a rewrite of the session-247 record.
3. **No other changes.** The three other §8.5 aggregate paths (single-benchmark and list-branch) were confirmed present and green.

## What was actually verified (evidence)

- `python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py -q` → **29 passed** (11.02s).
- Focused slice (capacity guards + CPCV records/SMA + reporting + AAPL real + PIT controls + resolution-floor head + report guard) → **112 passed, 11 skipped** (37.09s), plus the report/resolution guard and the full benchmark file → **31 passed** (10.99s).
- Independent OOS-list trace probe: `n0=104`, `len(test_returns)=102`, `per_bench[0]=4.629280234398992`, `per_bench[1]=1.8146401171994961`, `bm[0]=4.5183611747858`, `bm[1]=1.7591805873928998` — matches `HANDOFF_SESSION_248.md` to last bit.
- `git diff --check` clean; `git status --short` shows only the report edit.

## What remains unresolved

1. **§8.3 intermediate lines.** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 still contains superseded "remain future work" sentences (lines ~439-441, ~488-489) for `run_backtest.py`, Monte-Carlo, and `parameter_optimization` threading, while later bullets in the same section (sessions 258/259/270) document those as implemented, and `_calculate_strategy_returns` / `run_backtest.py` already apply participation-rate position scaling. The authoritative remaining §8.3 item is the last bullet (regime caps affect the reported capacity estimate only; backtest-loop participation scaling recorded as flat-only) — **verify that last bullet before acting**; it may also be stale. I did not edit §8.3 to avoid churn.
2. **§8.5 borrow-cost audit / crypto funding-rate limitation** remain open and chronology-locked (Yahoo spot lacks funding rates). Do not re-open the final-report lines without a pre-registered restore/experiment.
3. **No full quant gate** re-run this session (would exceed a reasonable session); focused slices and the assigned test file are green.
4. The report edit is **uncommitted**. Commit only if explicitly authorized.

## Approaches already failed / do not repeat

- Do not re-add or duplicate the CPCV list test; it exists and passes.
- Do not re-run the cost sweep or the capacity glob — both already pinned/green.
- Do not re-open resolution_floor, held-out, §8.5 funding-rate, or V65.
- Do not "fix" the stale §8.3 intermediate lines without first verifying the authoritative last bullet; the risk is editing superseded text into a false claim.

## One precise next task

**Extend the §8.4 regime-conditioned falsification measurement to `run_parameter_optimization` per-combo results** (walk_forward.py:12049), which the §8.4 text does not list (it covers walk-forward, CPCV, out-of-sample-validation, and Monte-Carlo only; the key appears at walk_forward.py:1810, 6433, 9218 but not in the parameter-optimization path).

1. Write a dated pre-registration addendum (e.g. `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION_V2.md`) before any measurement: hypothesis (does per-combo regime-conditioned Sharpe-support differ from the pooled OOS verdict for the same combo?), falsification criteria (default parity when unset; key present and independently recomputable when the regime series is available; no change to rankings, selected params, or locked results), data/provenance (committed fixtures only), and cost assumptions (none — measurement-only).
2. Probe first: inspect `run_parameter_optimization`'s per-combo result structure and whether the selection OOS returns / causal regime series are in scope at that point. If they are not, record the exact blocker and stop rather than threading the key through the selection path.
3. If in scope: add a measurement-only per-combo key (or a separate sweep-level record), default `None`/unchanged when no regime data, preserving ranking and all published numbers; pin with a focused test that recomputes the key independently and asserts default parity.
4. Verify: the new test passes; `test_regime_conditioned_falsification.py` stays green; focused slice stays at or above the current baseline; `git diff --check` clean.
5. Leave uncommitted unless explicitly authorized; report the exact diff. Do not author V65, change thresholds/pins/fixtures/CLI defaults, weaken validation, or run held-out (`QUANT_ALLOW_HELDOUT` unset).

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; falsification tally 64/64; no validation weakened; no `panel_warmup` flip; no threshold/pin/fixture/CLI-default changes; no commits unless explicitly asked.