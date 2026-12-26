# Handoff — session 401: independent re-verification of the committed Romano-Wolf single-benchmark fix; no source changes

## What changed
- No source/test/threshold/pin/fixture/CLI-default changes. Working tree was clean at HEAD `e6fa07e` before this session and remains clean except for this new documentation file.
- This `HANDOFF_SESSION_401.md` is documentation-only and is left uncommitted (session 400's rule: commit only if explicitly authorized). No code was modified.

## What was actually verified (commands and results)
1. **Repo state:** HEAD `e6fa07e` (parent `99e1ac9`, which contains the 399 Romano-Wolf single-benchmark fix). `git status --short` empty before this handoff; `git diff --check` exit 0.
2. **Prior results regeneration is metrics-preserving:** `git show e8a2d98` touches only `generated_at`/`load_timestamp` in
   `results/simple_momentum_hypothesis.json` and
   `skills/quantitative-backtesting/examples/example_reproducible_output/{data_provenance.json,tear_sheet.html,tear_sheet_summary.json}`.
   No metric/value changed; the 13:05 regeneration is provenance-only.
3. **The 99e1ac9 bug never leaked into committed outputs:** recursive grep for `romano_wolf_by_fold`/`romano_wolf` under `results*/**/*.json` returns **0 files**. The K× bug was test-only; no committed artifact encodes stale adjusted p-values.
4. **Focused guard set (new guard + RW + protocol + Holm + determinism + reality-check example):**
   `79 passed, 111 warnings in 131.12s` for the full set; the narrower guard+RW+protocol subset is `32 passed in 9.80s`.
5. **Canonical commodity CSMR real-data test (end-to-end signed-alpha path):**
   `5 passed, 30 warnings in 124.71s`. Committed pinned metrics reproduced/asserted:
   `oos_sharpe=-1.0789308854236537`, `total_oos_return=-0.41821329152704423`,
   `benchmark_total_return=0.17340333363212723`, DSR `p=0.9999745717370752`,
   `alpha=-0.08034999644061716`, `alpha_p=0.040310836486307136`,
   `n_periods=6`, `n_trials=12`; criteria `0/4`, **NOT SUPPORTED**
   (the significant but negative alpha is correctly not counted as passing).
6. **Audit of every `romano_wolf_stepdown` call site** (13 multiplicity studies + cross-family/reality-check/CPCV):
   - 13 studies: 7 local corrected implementations + 6 harness-based, all pass ONE config-independent benchmark built from each fold's `test_data` only. No `bench_ref.add`/K× accumulation remains.
   - Cross-family: `test_walk_forward_cross_family_cpcv_reality_check_5family_real_triple.py` (calls ~323/377),
     `test_walk_forward_cross_family_reality_check_5family_real_triple.py` (~354/420), and
     `test_walk_forward_cross_family_reality_check_real_triple.py` (~345/412) pass a single constant `RF_DAILY` benchmark;
     `test_cpcv_protocol_c_cross_family_comparison.py` (~226/407) intentionally omits `benchmark` (family-vs-family null);
     `test_walk_forward_cross_family_meta_analysis_real_triple.py` mentions RW only in a docstring.
   - **Coverage gap found (preventive only, current code correct):** the guard's static glob is
     `*multiplicity_control*.py`, so it covers the harness + 13 studies (14 files) but NOT the three cross-family files above, which also pass a benchmark to RW.
7. **Network/data availability:** Yahoo chart endpoint returns HTTP 429; Stooq CSV times out (8 s). Effectively offline/rate-limited; the "real data available" branch of the prior handoff is NOT executable now.
8. **`config.panel_pricing` item:** a scan of all result artifacts under `results*/` that contain a `strategy` dict for the named families found 4, and all 4 include `strategy.panel_pricing`. The documented "omission" is not in those 4 (likely schema-level or in an artifact not matching the simple scan). Not reopened; no change made.

## What remains unresolved
- Full 2781-test gate not re-run on `e6fa07e`; the last full manifest (`results/gate_serial_350`) predates `99e1ac9`. It is a deterministic ~2 h cost and per sessions 398/400 was judged low-information because the fix changes p-values but not verdicts. Deferred, not evidence of failure.
- Carry remains data-blocked offline (0 real carry fields; 64/64 NOT SUPPORTED; exhausted committed-fixture space).
- V65/V66 not authored (no data/pre-registration basis; offline).
- Chronology-locked/blocked items unchanged: resolution_floor code triage; §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py` (gated).
- Guard coverage gap for the three cross-family RW call sites (preventive; current code correct).

## Approaches already tried / failed (do not repeat unchanged)
- Full 2781-test gate unchanged: ~2 h deterministic blocker with low information gain. Do not repeat unchanged.
- Carry sourcing offline: Yahoo 429 / Stooq timeout; synthetic numbers inadmissible. Do not retry without a real source.
- Re-opening closed falsifications (64/64), V65/V66, resolution_floor, §8.5, held-out: closed/gated; re-opening risks retuning and breaking pre-registration.
- Regenerating committed artifacts: changes provenance/timestamps and needs authorization; metrics are stable, so not worth the churn.
- (399) Passing `K * benchmark` to `romano_wolf_stepdown` in the 13 studies: real statistical bug, fixed and guarded. Do not revert.

## One precise next task (next agent)
**Primary (no data needed, bounded):** close the guard-coverage gap by extending
`skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py` to the cross-family/reality-check call sites:
- Target files: `test_walk_forward_cross_family_cpcv_reality_check_5family_real_triple.py` (RW calls ~323/377), `test_walk_forward_cross_family_reality_check_5family_real_triple.py` (~354/420), `test_walk_forward_cross_family_reality_check_real_triple.py` (~345/412).
- Add a static scan asserting (a) no `bench_ref.add`/ternary accumulation idiom in those files, and (b) every `romano_wolf_stepdown(...)` call passes at most one `benchmark=` argument (or omits it), with an explicit allow-list for the two intentional no-benchmark calls in `test_cpcv_protocol_c_cross_family_comparison.py` if included. Do not change any numbers, thresholds, or methodology.
- Note: extend the existing guard file rather than adding a new file whose name contains `multiplicity_control` (the existing static glob would then require it to contain `romano_wolf_stepdown(`/`run_family`).
- Verify: run the extended guard plus the focused multiplicity set, e.g.
  `/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py skills/quantitative-backtesting/tests/test_romano_wolf_stepdown.py skills/quantitative-backtesting/tests/test_protocol_multiplicity.py -q -p no:cacheprovider --tb=short` (expect green; the full 79-set takes ~131 s).
  Then `git diff --check` and `git status --short`. Commit only if explicitly authorized; otherwise leave the diff and this handoff.
- **Conditional higher-value path (only if a real data source becomes reachable):** acquire real carry/ETF provenance with a documented source, point-in-time correctness, and survivorship controls; author V66 with explicit falsification criteria, cost/slippage/borrow assumptions, and chronological train/validation/test separation BEFORE any code change; then run only focused tests. Do not tune to force SUPPORT.

## Constraints honored
No threshold/pin/fixture/CLI-default moves; no weakened validation; no full-gate re-run unchanged; no carry sourcing offline; no reopening closed falsifications; no committed-artifact regeneration; serial pytest only; commit only if explicitly authorized (not authorized this session).

## Verification commands
```
git status --short && git diff --check && git log --oneline -1
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/*multiplicity_control*.py \
  skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py \
  skills/quantitative-backtesting/tests/test_romano_wolf_stepdown.py \
  skills/quantitative-backtesting/tests/test_protocol_multiplicity.py \
  skills/quantitative-backtesting/tests/test_holm_stepdown.py \
  skills/quantitative-backtesting/tests/test_statistical_engine_determinism_regression.py \
  skills/quantitative-backtesting/tests/test_reality_check_family_example.py \
  -q -p no:cacheprovider --tb=short          # 79 passed, ~131 s
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py \
  -q -p no:cacheprovider --tb=short          # 5 passed, ~125 s
grep -rln "romano_wolf_by_fold\|romano_wolf" --include=*.json results results_capacity results_capacity_impact_cost 2>/dev/null | wc -l   # 0
```