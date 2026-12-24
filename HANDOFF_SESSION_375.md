# Session 375 Handoff — corrected vacuous CPCV CLI order-invariance test; verified API test

## What changed
- Corrected `skills/quantitative-backtesting/tests/test_cpcv_cli_benchmark_order_invariance.py` (test-only, one file):
  - Replaced the two uniformly scaled benchmarks (return-identical; uniform scaling preserves percentage returns) with two deterministic distinct price paths (seeds 99/7; drifts 0.0003/-0.0002; vols 0.01/0.015) so the primaries have genuinely different Deflated Alpha values.
  - Replaced the old aggregate-order-invariance assertion with the documented primary-based contract: each ordering's aggregate `deflated_alpha` equals that ordering's primary benchmark row (`deflated_alpha_ratio`/`deflated_alpha`, `p_value`/`alpha_pvalue`, `alpha`, `expected_max_alpha`), aggregate `n_benchmarks == 2`, and the two aggregates differ across orderings (so the test cannot pass vacuously).
  - Kept the per-benchmark multiset assertion and the list-mode surface (`benchmark_count == 2`, `multiple_benchmarks is True`).
  - Added the `numpy` import and an `_assert_aggregate_matches_primary` helper; updated the module docstring to record why uniform scaling was vacuous and what the primary-based contract is.
- No production code, thresholds, pins, fixtures, CLI defaults, or API changes. Left uncommitted (repo convention: no commit without explicit authorization).

## What was actually verified
- New test from the repo root: `1 passed in 2.07s`; together with the API order test: `2 passed in 2.64s`; script mode `PASS ... OK`; `py_compile` clean; `git diff --check` clean.
- Broad CLI multi-benchmark slice (CPCV order, API order, CPCV list, OOS list, WF list, MC list, MC surface): `7 passed in 8.58s`.
- Mutation proof 1 (load-bearing primary contract): copied the skill tree to `/tmp/mut_cli`, changed the aggregate primary from `per_benchmark[0]` to `per_benchmark[-1]` in an isolated `walk_forward.py`; the new CPCV CLI test FAILS with `forward: aggregate deflated_alpha_ratio=0.011569230978673017 does not match primary benchmark deflated_alpha=0.0297369024663785`. This pins the primary-based aggregate and catches an order-dependent aggregate.
- Mutation proof 2 (fixture is load-bearing): copied the new test and swapped the distinct benchmarks for uniform scales 1.0/1.05 (return-identical); it FAILS with `primaries have identical aggregate DARs; order invariance is not exercised`. This proves the old scaled fixture could not have exercised order dependence and the new distinct fixture is required.
- API-level test `test_cpcv_api_benchmark_order_invariance.py` (already committed in `4d1d346`, from session 366/372) passes; mutation proof: changing the aggregate primary to `per_benchmark[-1]` in an isolated `/tmp/mut_api` copy makes it FAIL with `aggregate deflated_alpha_ratio disagrees with primary benchmark's per-benchmark value`. So the API test is present, correct, and load-bearing; session 374's statement that it was "not yet added" is stale.
- A distinct-benchmark CLI probe (seeds 99/7) showed the real behavior: forward aggregate DAR 0.03306172813923591 / p 0.9669382718607641, reverse aggregate DAR 0.015283149444885735 / p 0.9847168505551143, while the per-benchmark rows are the same multiset. This is the evidence behind correcting the assertion to primary-based semantics.

## What remains unresolved
- Whether the aggregate Deflated Alpha should be primary-based (current documented API behavior, now pinned by the CLI test) or a property of the whole benchmark set (order-invariant). The API docstring and API test currently assert primary-based; changing that is a production contract decision plus docstring/API test updates, not a test-only tweak. If the team decides order-invariant aggregate, implement it in `_benchmark_list_alpha_correction`, update the docstring and API test, and rerun the CPCV CLI test.
- The corrected test is uncommitted; commit only with explicit authorization. No tracked production changes.
- Real ETF carry data remains DATA-BLOCKED (offline; `results/carry_data_gap_356/`). Do not retry or fabricate carry from OHLCV.
- No real-data `SUPPORTED` claim is made; all coverage is synthetic/committed-fixture machinery.

## Approaches already failed / do not repeat
- The old CLI order-invariance test with uniformly scaled benchmarks: vacuous (return-identical); do not restore it. A scaled-fixture variant of the new test fails on the distinctness assertion, confirming this.
- Treating the API test as absent (session 374 handoff): it is committed in `4d1d346`; check git history before re-adding it.
- Patching production code to make the old aggregate-invariance assertion pass: the aggregate is intentionally primary-based; do not change production to satisfy a stale assertion without a contract decision.
- Re-opening carry sourcing offline or the session-350 MC `...000846` "defect"; both remain unsupported/not actionable.
- Monolithic `pytest ... -n 4` deadlocks (xdist); serial per-file only. No pytest `--timeout` plugin; use shell `timeout`.

## One precise next task
Extend the corrected order-invariance coverage to the `walk_forward` CLI multi-benchmark list branch: add a distinct-benchmark (non-uniform-scaling) test or extend `test_walk_forward_cli_multi_benchmark_list.py` so swapping two genuinely different benchmarks preserves the per-benchmark multiset and each ordering's aggregate equals its primary row, with an assertion that distinct primaries make the aggregates differ. Probe the WF summary surface first (`benchmark_metrics` and `deflated_alpha` are present per the session-246 handoff); do not change production code, thresholds, or pins. If the team instead decides the aggregate should be order-invariant, make the production change in `_benchmark_list_alpha_correction`, update the API docstring and API test, and rerun the CPCV CLI test — do not merely relax the primary-based assertion.

## Constraints / do not repeat
- `QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default moves; no commits without explicit authorization.
- Serial pytest only (monolithic `-n 4` deadlocks); use shell `timeout` (no pytest-timeout plugin).
- Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and do not use synthetic FX/futures carry for a real ETF verdict.
- Do not re-open resolution_floor / held-out / §8.5 / V65; do not amend pushed commits without authorization.
- Do not use uniform-scaled benchmark pairs to test order invariance; they are return-identical. (The older MC probe's near-identical scaled copies are a fixture artifact, not an engine defect.)