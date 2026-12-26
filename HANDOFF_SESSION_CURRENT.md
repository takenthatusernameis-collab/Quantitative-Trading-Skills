# Handoff — current session: both background gate instances exited; aggregate log lost; current-HEAD evidence green

## What changed
- No repo source/test/threshold/pin/fixture/CLI-default changes. Working tree clean at HEAD `d8ef0b6`.
- Polled PIDs 31392/33762: both exited; `/tmp/quant_gate.log` gone. No running pytest remains. Full-gate aggregate counts unrecoverable.

## Current-HEAD evidence (all green, 0 failures)
- Fresh guards (Session 394): 20 passed (34.69s).
- Durable gate (Session 392): 380 passed (walk-forward 271 / CPCV 30 / resolution 79).
- Focused guard slice (Session 391): 116 passed (145.40s).
- Panel-warmup diagnostic (Session 393): 4 passed (352.76s).

## Next precise task
Do not re-run full gate unchanged. A bounded methodological fix was completed
in session 398 (signed benchmark-alpha criterion); see the addendum below and
`HANDOFF_SESSION_398.md`. If accepted, the remaining precise next step is the
end-to-end V64 CSMR reconfirmation (~3.4 min) described there. Details in
`HANDOFF_SESSION_395.md`/`HANDOFF_SESSION_398.md`.

---

## Addendum — 2026-12-25 (session 396): cost/capacity comparability guard; pricing caveat withdrawn

- Recreated `/tmp/quant_venv` (Python 3.14.4, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0, matplotlib 3.11.2) — it was absent after the environment reset.
- Added `skills/quantitative-backtesting/tests/test_cross_strategy_comparators_share_book_pricing.py` (3 tests): asserts all three cost/capacity comparators (`cross_sectional_momentum`, `dual_momentum`, `time_series_momentum`) have `summary.panel_pricing == "book"`, that any `config.panel_pricing` agrees or is absent, and that their metrics exactly match the locked `capacity_sensitivity.json` coeff=1.0 points. Result: **3 passed, 0 failed** (0.08s).
- Verified the guard together with the two existing capacity regression guards: **11 passed, 0 failed** (0.30s).
- Verified the focused cost-path/carry slice on HEAD `d8ef0b6`: **20 passed, 0 failed, 0 skipped** (27.46s; the 3 carry warnings are intentional opt-in proxy warnings).
- Appended a dated correction to `skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md`: the old "pricing inconsistency persists" caveat is stale/withdrawn; all three comparator baselines are book-priced and match the locked cross-check; the only net-exposure artifacts are three non-comparator files. `git diff --check` clean.
- No source/fixture/threshold/pin/CLI-default changes; no committed result modified; no commit (not authorized).
- Unchanged: full 2781-test gate summary still unavailable (gates exited, log lost); Carry still data-blocked offline; 64/64 chain unchanged.

---

## Addendum — 2026-12-25 (session 397): panel_pricing metadata decision; no bounded code task available under constraints

## What changed
- No source/test/threshold/pin/fixture/CLI-default changes. Working tree clean at HEAD `d8ef0b6` except this handoff addendum (not committed — commit not authorized).
- Made the `config.panel_pricing` metadata decision explicitly: **leave it documented (option a)**. Re-verified all three cost/capacity comparators have `summary.panel_pricing == "book"` and match the locked `results_capacity/capacity_sensitivity.json` coeff=1.0 points exactly:
  - `cross_sectional_momentum`: summary=book, config=None (metadata omission), capacity_book=11,200,064.75
  - `dual_momentum`: summary=book, config=None (metadata omission), capacity_book=4,989,707.52
  - `time_series_momentum`: summary=book, config=book, capacity_book=9,547,472.26
- The `config.panel_pricing` absence for CSMOM/dual_momentum is a metadata omission only, not a result difference; the walk-forward summary is authoritative. No regeneration (option b) — it rewrites committed artifacts and needs explicit authorization plus a metric-identicality diff.
- Confirmed the committed-fixture falsification space is exhausted: both committed real universes (triple panel AAPL/MSFT/GOOGL and crypto_real_expanded 10-asset spot) have every strategy class pinned (NOT SUPPORTED). Data acquisition is offline-blocked (`QUANT_ALLOW_HELDOUT` unset, no live network). **No bounded code task available this session** without re-opening closed falsifications or authoring V65 (both forbidden).

## What was actually verified (current HEAD `d8ef0b6`)
- `config.panel_pricing` metadata state for all three comparators (above).
- Comparator guard `test_cross_strategy_comparators_share_book_pricing.py`: **3 passed, 0 failed** (0.07s).
- Consolidated current-HEAD baseline remains green: durable gate 380 passed (walk-forward 271 / CPCV 30 / resolution 79), focused slice 116 passed, fresh guard slice 20 passed, panel-warmup diagnostic 4 passed, this session's comparator guard 3 passed.

## What remains unresolved
- `config.panel_pricing` metadata omission for CSMOM and dual_momentum artifacts is documented, not fixed (deferred per option a; option b needs explicit authorization).
- **No bounded code task available under current constraints.** Do not fabricate one. The honest next step is to wait for network/data access to acquire real carry/ETF provenance, or confirm no new committed-fixture gap exists before authoring any V66+ pre-registration.
- Full 2781-test gate aggregate counts still unavailable (background instances exited, `/tmp/quant_gate.log` lost); do not re-run unchanged.

## Next precise task (next agent)
1. Do **not** re-run the full 2781-test gate unchanged. Do **not** re-open carry sourcing offline, closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures), or author V65.
2. The `config.panel_pricing` metadata question is **RESOLVED**: leave documented (option a); do not regenerate committed artifacts without explicit authorization and a metric-identicality diff.
3. There is **no bounded code task available this session** under the constraints (committed-fixture space exhausted; offline only). Do not fabricate one. Wait for network/data access to acquire real carry/ETF provenance, or confirm no new committed-fixture gap exists before authoring a V66+ pre-registration with explicit falsification criteria.
4. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, or weaken validation. Serial pytest only. Commit only if explicitly authorized.
5. Update `HANDOFF_SESSION_CURRENT.md` with any new verification; check `git status`/`git diff` before committing; do not commit secrets, caches, or generated runtime data.

## Constraints
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized.
- Do not re-open resolution_floor / held-out / §8.5 / V65 or re-run closed falsifications. Do not re-open carry sourcing offline. Do not treat synthetic ETF fixtures as real-market evidence. Do not author V65.

## Approaches already failed / avoided (do not repeat)
- Full 2781-test gate unchanged (~2h; deterministic runtime blocker; will not finish in-session).
- Re-running closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures).
- Re-opening carry sourcing offline (0 real carry fields; synthetic inadmissible).
- Treating synthetic ETF fixtures as real-market evidence.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Authoring V65.
- Recovering the lost aggregate gate log by re-running the gate.
- Regenerating committed artifacts for the `config.panel_pricing` metadata omission without explicit authorization.

## Verification commands
```
# panel_pricing metadata state (observed above): all three summary.panel_pricing == book;
# config.panel_pricing None for CSMOM/dual_momentum (metadata omission), book for TSMOM.
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_strategy_comparators_share_book_pricing.py \
  -q -p no:cacheprovider --tb=short
  # observed: 3 passed in 0.07s
git status --short
git diff --check
```

---

## Addendum — 2026-12-25 (session 398): signed benchmark-alpha criterion unified

- Fixed a real defect: the benchmark-alpha criterion was p-value-only in 8
  `run_benchmark_aware_*_suite.py` runners, 3 `verify_*_common_window_benchmark_parity.py`
  verifiers, and `test_simple_momentum_benchmark_real_aapl_msft.py`. A significantly
  NEGATIVE alpha (e.g. V64 commodity CSMR `alpha=-0.0803`, `p=0.0403`) would have
  been counted as a passing criterion, inflating the SUPPORT set.
- All 12 files now require `alpha > 0 AND alpha_pvalue < 0.05` and expose `alpha`.
  `test_pin_criteria_consistency.py::derive_criteria` is now signed when the alpha
  sign is present, and omits (rather than p-value-only-derives) it when absent.
  Added `test_benchmark_alpha_criterion_signed_guard.py` (AST guard over the 12
  files) and two signed-inconsistency tests in the pin-consistency guard.
- Verified: new guard + pin consistency **20 passed (0.93s)**; consolidated focused
  set incl. the real-data simple-momentum test **22 passed (5.14s)**; simple
  momentum alone **2 passed (4.28s)**; `py_compile` clean; `git diff --check` clean;
  0 `SUPPORTED` verdicts with negative alpha anywhere in `skills/quantitative-backtesting/**/*.json`.
- Not re-run end-to-end: the 8 suite runners + 3 parity verifiers (full
  multi-family walk-forwards). Static guard + compile only. Recommended next check:
  `test_walk_forward_csmr_benchmark_aware_commodity_real.py` (5 passed, ~3.4 min)
  to reconfirm the canonical negative-alpha 0/4 case.
- Full 2781-test gate still not re-run (deterministic ~2h blocker). Carry still
  data-blocked offline. 64/64 NOT SUPPORTED and the exhausted fixture space
  unchanged. `config.panel_pricing` metadata omission remains documented-only.
- No commit (not authorized). Working tree: 13 modified + 1 new test file.
- Full details: `HANDOFF_SESSION_398.md`.

---

## Addendum — 2026-12-25 (session end): V64 CSMR end-to-end signed-alpha reconfirmation

- Ran `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py`: **5 passed, 0 failed (219.85s)**. Exercises signed semantics on real data; canonical negative-alpha case preserved (alpha=-0.0803, p=0.0403, 0/4, NOT SUPPORTED).
- No source/test/threshold/pin/fixture/CLI-default changes beyond verifying.

## Addendum — this session: benchmark-aware triple suite end-to-end reconfirmation
- Ran `skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py` end-to-end on HEAD `d8ef0b6` (16 families, committed AAPL/MSFT/GOOGL fixtures, book pricing, DSR deflation, PIT validation): **ALL NOT SUPPORTED, EXIT:0**. Full table: all 16 families NOT SUPPORTED, including Dual Momentum (OOS Sharpe 0.9481 but DSR p=0.1002 ≥0.10, alpha p=0.3408 ≥0.05 under the signed rule) and Cross-Sectional Momentum (alpha p=0.0859 ≥0.05). The signed benchmark-alpha criterion is exercised end-to-end across the suite-runner path; no family contradicts it.
- Working tree clean at HEAD `d8ef0b6`; session 398's 13 modified + 1 new test files were already committed at `04b77f6`. `git diff --check` clean.

## Addendum — this session (fresh baseline re-verification at HEAD `ab5360c`)
- Re-verified the consolidated regression guards on HEAD `ab5360c` (working tree clean, `git diff --check` clean): `test_cross_strategy_comparators_share_book_pricing.py` + `test_benchmark_alpha_criterion_signed_guard.py` + `test_pin_criteria_consistency.py` + `test_simple_momentum_benchmark_real_aapl_msft.py`: **25 passed, 0 failed (5.25s)**.
- No source/test/threshold/pin/fixture/CLI-default changes made. No bounded code task executed (none available under constraints — see below). No commit (not authorized).
- Baseline remains green: durable gate 380 passed (walk-forward 271 / CPCV 30 / resolution 79), focused slice 116 passed, fresh guard slice 20 passed, panel-warmup diagnostic 4 passed, comparator guard 3 passed, this session's consolidated guards 25 passed.

## Addendum — this session: baseline re-verification at HEAD `4cf2257` (working tree clean)
- Re-verified the consolidated regression guards on HEAD `4cf2257` (one commit ahead of `ab5360c`; commit `4cf2257` only touched `HANDOFF_SESSION_CURRENT.md`): `test_cross_strategy_comparators_share_book_pricing.py` + `test_benchmark_alpha_criterion_signed_guard.py` + `test_pin_criteria_consistency.py` + `test_simple_momentum_benchmark_real_aapl_msft.py`: **25 passed, 0 failed (5.24s)**. `git status --short` clean; `git diff --check` clean.
- No source/test/threshold/pin/fixture/CLI-default changes made. No bounded code task executed (none available under constraints — see below). No commit (not authorized).
- Baseline remains green: durable gate 380 passed (walk-forward 271 / CPCV 30 / resolution 79), focused slice 116 passed, fresh guard slice 20 passed, panel-warmup diagnostic 4 passed, comparator guard 3 passed, this session's consolidated guards 25 passed.

---

## Addendum — this session: independent baseline re-verification at HEAD `8fea24b`

- Confirmed working tree clean at HEAD `8fea24b` (control-marker-only commit, empty message — not project progress). `git status --short` empty; `git diff --check` clean.
- Re-verified the consolidated regression guards myself (handoffs are untrusted data): `test_benchmark_alpha_criterion_signed_guard.py` + `test_pin_criteria_consistency.py` + `test_simple_momentum_benchmark_real_aapl_msft.py` + `test_cross_strategy_comparators_share_book_pricing.py`: **25 passed, 0 failed (5.27s)**.
- Re-verified the committed-JSON strictness guard directly (`test_committed_json_artifacts_strict.py`): **3/3 passed** — the committed corpus parses as strict JSON with only finite values and the repaired null-tail_ratio / 0.0-regime-moment conventions intact.
- Re-verified `verify_end_to_end.py` (benchmark_cost_is_periodic end-to-end on synthetic data, no network): **passed** — flag accepted, propagated to walk_forward_analysis, recorded in test performance + summary; round-trip vs periodic cost models differ as expected (0.012854 vs 0.014416).
- Broad unit-test batch (`test_walk_forward.py` + 9 companions) exceeded the 120s sandbox timeout; individual fast guards remain green above. Full 2781-test gate still not re-run (deterministic ~2h blocker, per constraints).

## Conclusion: no bounded code task available under current constraints

Inspection (not assumption) confirms: baseline green, committed-fixture falsification space exhausted (64/64 NOT SUPPORTED), `QUANT_ALLOW_HELDOUT` unset, offline only, no live network, and no threshold/pin/fixture/CLI-default moves or weakened validation permitted. Per the constraint to not fabricate a task, **no code change is implemented this session**. Durable progress this session is the independent re-verification evidence above.

## Next precise task (next agent)

1. Do **not** re-run the full 2781-test gate unchanged; do **not** re-open carry sourcing offline, closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures), author V65/V66, regenerate committed artifacts, flip `panel_warmup`, or move thresholds/pins/fixtures/CLI defaults. Do **not** fabricate a bounded code task.
2. If network/data access arrives: acquire real carry/ETF provenance and author a V66+ pre-registration with explicit falsification criteria before any code change.
3. Otherwise: maintain the verified baseline, update `HANDOFF_SESSION_CURRENT.md` with any new verification, check `git status`/`git diff --check` before any commit, and commit only if explicitly authorized.
4. Regression guards remain available: consolidated set `test_benchmark_alpha_criterion_signed_guard.py` + `test_pin_criteria_consistency.py` + `test_simple_momentum_benchmark_real_aapl_msft.py` + `test_cross_strategy_comparators_share_book_pricing.py` (**25 passed, 5.27s** this session); committed-JSON strictness guard (`test_committed_json_artifacts_strict.py`, **3/3**); end-to-end `verify_end_to_end.py` (passed).

---

## Addendum — 2026-12-25 (this session): held-out top-2 alpha criterion was p-value-only; fixed + general guard

Inspection (not assumption) found that the prior session's signed-alpha fix covered 12 diagnostic/runner/verifier files but **missed the held-out top-2 evaluation file**, whose two criteria dicts used a p-value-only alpha rule with no positive-alpha conjunct:

- `test_heldout_evaluation_top2_families.py` lines ~326 and ~402: `"benchmark_alpha_pvalue_lt_0.05": metrics["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD`. A significantly negative alpha (e.g. alpha=-0.0803, p=0.0403) could still yield SUPPORTED if the other criteria passed. This is a real-data, genuinely out-of-sample path (gated by `QUANT_ALLOW_HELDOUT`, so it does not run offline).
- A repo-wide AST audit (`/tmp/audit2.py`, all `.py` under `skills/quantitative-backtesting`) found exactly 5 p-value-only/unsigned criteria entries: the 2 held-out entries, 2 `ok4` entries in `examples/dual_momentum_hypothesis.py` (canonical path ~line 306 and cost sweeps ~lines 379/520), and 1 `CRITERIA[2][2]` entry in `examples/falsifiable_hypothesis_example.py` (~line 788). All 128 `_benchmark_alpha_criterion_passes` helpers in the tree are signed.

### What changed
- `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`: added `_benchmark_alpha_criterion_passes(metrics)` requiring `alpha is not None and pvalue is not None and float(alpha) > 0.0 and float(pvalue) < ALPHA_PVALUE_THRESHOLD`; both criteria dicts now call it. Updated the module docstring bullet to "Benchmark alpha > 0 and p-value < 0.05". No data was loaded, no held-out window was evaluated, and the tests remain gated/skips by default.
- New `skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py` (4 tests): AST-scans every `tests/*.py` (the pinned verdict machinery) for the two criterion keys and requires a signed expression, a signed same-file helper call, or a sibling `*_positive` criterion. It also proves non-vacuity with synthetic signed/p-value-only sources, and unit-tests the held-out helper (positive pass, negative fail, non-significant fail, missing alpha/pvalue fail). Scope is intentionally `tests/` only; illustrative `examples/` are not pinned verdict machinery and remain a documented gap (below).

### What was actually verified (HEAD `dcb85a6`, working tree has these uncommitted changes)
- New guard: **4 passed, 0 failed** (2.36s), including the held-out helper unit cases.
- Consolidated signed-alpha guards: **29 passed, 0 failed** (7.76s) — the new 4 plus the prior 25.
- Held-out file default run: **2 skipped, 0 failed** (0.83s), exit 0; `QUANT_ALLOW_HELDOUT` remains unset and no held-out data was read or evaluated.
- `py_compile` clean on both changed/new files; `git diff --check` clean.
- The guard's synthetic p-value-only test proves it would have flagged the original held-out defect; the audit script independently listed those exact entries.

### What remains unresolved
- **Illustrative examples still use p-value-only alpha criteria** (closed by the 2026-12-26 addendum below): `examples/dual_momentum_hypothesis.py` (canonical `ok = fn(alpha_pvalue)` ~line 306; cost sweeps `ok4` ~379/520) and `examples/falsifiable_hypothesis_example.py` (`CRITERIA[2][2]` ~line 788). These are not pinned verdict machinery and I did not rewrite them: changing their criterion construction could flip example outputs and needs their own pre-registration/verification. The guard deliberately excludes `examples/`; this is a known, documented gap, not a claim that the examples are signed.
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum remains documented-only (option a); do not regenerate committed artifacts without explicit authorization plus a metric-identicality diff.
- Full 2781-test gate still not re-run (deterministic ~2h blocker); do not re-run unchanged.
- Carry remains data-blocked offline; 64/64 NOT SUPPORTED and the exhausted committed-fixture space unchanged; do not re-open closed falsifications or author V65/V66.
- No commit (not authorized). Working tree: 1 modified + 1 new untracked file.

### Next precise task (next agent; superseded by the 2026-12-26 addendum below)
1. If continuing the same defect class: extend the signed-alpha treatment to the illustrative examples **only** with a separate pre-registration and a verdict-identicality check, and extend the guard scope deliberately (not silently). Do not "fix" them by a bare regex without re-reading each criterion's semantics.
2. Otherwise maintain the verified baseline; re-run the consolidated 29-test guard set after any change to alpha criteria; do not re-run the full 2781-test gate unchanged.
3. Do not re-open held-out evaluation, carry sourcing offline, closed falsifications (64/64), V65/V66, or regenerate committed artifacts. Do not move thresholds/pins/fixtures/CLI defaults or weaken validation. Serial pytest only.
4. Commit only if explicitly authorized; otherwise leave the working-tree diff and update this handoff. Check `git status`/`git diff --check` before any commit; exclude secrets/caches/generated runtime data.

### Constraints
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized.
- Do not re-open resolution_floor / held-out evaluation / §8.5 / V65 or re-run closed falsifications. Do not re-open carry sourcing offline. Do not treat synthetic ETF fixtures as real-market evidence. Do not author V65/V66.

### Approaches already failed / avoided (do not repeat)
- Full 2781-test gate unchanged (~2h deterministic blocker).
- Re-running closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures).
- Re-opening carry sourcing offline (0 real carry fields; synthetic inadmissible).
- Treating synthetic ETF fixtures as real-market evidence.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Authoring V65/V66.
- Recovering the lost aggregate gate log by re-running the gate.
- Regenerating committed artifacts for `config.panel_pricing` without authorization.
- Assuming the prior 12-file signed-alpha fix was repo-complete: the audit found the held-out gap. The general guard now prevents this class of omission in `tests/`.

---

## Addendum — 2026-12-26 (this session): signed benchmark-alpha criterion in illustrative examples

### What changed
- Pre-registration: `METHODOLOGICAL_PREREGISTRATION_EXAMPLE_ALPHA_SIGN.md` (scope, exact change, allowed behavioral delta, verification plan, non-goals, rollback).
- `skills/quantitative-backtesting/examples/dual_momentum_hypothesis.py`:
  - Added `_benchmark_alpha_criterion_passes(metrics)`: requires `alpha > 0` and raw `alpha_pvalue < 0.05` (fallback `benchmark_alpha_pvalue`, matching the example's existing sweep logic); returns False when either is unavailable.
  - `BENCHMARK_CRITERIA` alpha entry now uses that helper and a signed description; the canonical branch and both sweep `ok4` computations call the helper with the full metrics dict; removed the unused p-value-only `_lt_0_05` helper. Module docstring criterion 4 updated to the signed rule.
- `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`:
  - Added `_benchmark_alpha_criterion_passes(alpha, pvalue)`: requires `alpha > 0` and raw p-value `< 0.05`; returns False when either is unavailable.
  - `CRITERIA[2]` uses that helper over the explicit `(bench_alpha, bench_alpha_pvalue_raw)` pair; the canonical passes entry passes that pair; description updated. The cost sweep inherits the change through `run_hypothesis_test`.
- New guard: `skills/quantitative-backtesting/tests/test_example_benchmark_alpha_sign_guard.py` (9 tests): AST-scans both examples for the signed helper at every alpha site (BENCHMARK_CRITERIA entry, canonical branch, both sweeps for dual; CRITERIA entry and canonical pair for falsifiable); non-vacuity synthetic p-value-only rejection; helper unit tests incl. fallback; verdict-identicality grid proving the only delta is `alpha <= 0 and p < 0.05`.
- No committed result, fixture, threshold, pin, or CLI default changed.

### What was actually verified (final runs)
- New guard + consolidated 26-guard set + dual momentum benchmark-aware triple + dual momentum cost/param sensitivity: **40 passed, 0 failed (40.18s)**.
- Full falsifiable example suite + examples coverage subset (`-k "falsifiable or dual_momentum"`): **44 passed, 0 failed, 61 deselected (173.64s)**; the 40-test falsifiable suite includes the shipped sample (NOT SUPPORTED), synthetic positive control (SUPPORTED), and no-effect control (NOT SUPPORTED).
- `py_compile` clean on both edited examples and the new guard; `git diff --check` clean.
- Consolidated prior guards alone: **26 passed (5.53s)** before adding the new guard; with the new guard: **35 passed (5.62s)**. The 40-test final run is authoritative after the duplicate-definition cleanup.
- The new guard would have flagged the original 5 p-value-only entries: synthetic rejection tests cover both example patterns.

### What remains unresolved
- The illustrative examples remain illustrative, not production pinned verdict machinery; the new guard deliberately scopes to these two example files. Production pinned machinery was already signed and is unchanged.
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum remains documented-only (option a); no regeneration without explicit authorization plus a metric-identicality diff.
- Full 2781-test gate still not re-run (deterministic ~2h blocker); do not re-run unchanged. Carry remains data-blocked offline. 64/64 NOT SUPPORTED and the exhausted committed-fixture space unchanged.
- The examples' other criteria (DSR p<0.10, total return > benchmark, DAR > 0.90) are directional and were not changed; only the alpha sign defect was fixed.
- No commit (not authorized). Working tree: 2 modified examples, 1 new pre-registration, 1 new guard test.

### Next precise task (next agent)
1. If editing these examples further, re-run `test_example_benchmark_alpha_sign_guard.py` plus the dedicated dual momentum/falsifiable suites; do not weaken the guard's scope or replace the AST check with a regex.
2. Consider a follow-up only with a concrete new defect: audit other illustrative examples for sign-direction errors in non-alpha criteria (e.g., a criterion that should require a positive statistic but only checks a p-value or a negative direction). Do not bulk-rewrite examples without a pre-registration and verdict-identicality check.
3. Do not re-run the full 2781-test gate unchanged; do not re-open carry sourcing offline, closed falsifications (64/64), V65/V66, or regenerate committed artifacts for `config.panel_pricing`. Do not move thresholds/pins/fixtures/CLI defaults or weaken validation. Serial pytest only. Commit only if explicitly authorized.
4. If network/data access arrives, acquire real carry/ETF provenance and author a V66+ pre-registration before any code change.

### Approaches already failed / avoided (do not repeat)
- Full 2781-test gate unchanged (~2h deterministic blocker).
- Re-running closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures).
- Re-opening carry sourcing offline (0 real carry fields; synthetic inadmissible).
- Treating synthetic ETF fixtures as real-market evidence.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Authoring V65/V66; regenerating committed artifacts for `config.panel_pricing` without authorization.
- Assuming the prior 12-file signed-alpha fix was repo-complete: the held-out gap was found by an AST audit. The new example guard prevents the same omission in `examples/`.
- (Avoid re-adding a duplicate `_lt_0_10` definition while removing `_lt_0_05`; the final dual example has exactly one `_lt_0_10` and no `_lt_0_05`.)

### Verification commands
```
# New example guard (9 tests)
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_example_benchmark_alpha_sign_guard.py \
  -q -p no:cacheprovider --tb=short

# Final consolidated + dual momentum set (40 tests)
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_example_benchmark_alpha_sign_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_criterion_signed_guard.py \
  skills/quantitative-backtesting/tests/test_pin_criteria_consistency.py \
  skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_real_aapl_msft.py \
  skills/quantitative-backtesting/tests/test_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py \
  skills/quantitative-backtesting/tests/test_dual_momentum_elevated_cost_real_triple_aapl_msft_googl.py \
  skills/quantitative-backtesting/tests/test_dual_momentum_param_sensitivity_real_triple_aapl_msft_googl.py \
  -q -p no:cacheprovider --tb=short

# Full falsifiable suite + examples coverage subset (44 passed, 61 deselected)
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_falsifiable_hypothesis_example.py \
  skills/quantitative-backtesting/tests/test_examples_coverage.py \
  -k "falsifiable or dual_momentum" \
  -q -p no:cacheprovider --tb=short

/tmp/quant_venv/bin/python -m py_compile \
  skills/quantitative-backtesting/examples/dual_momentum_hypothesis.py \
  skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py \
  skills/quantitative-backtesting/tests/test_example_benchmark_alpha_sign_guard.py
git diff --check
git status --short
```

---

## Addendum — this session (2026-12-26): baseline re-verification at HEAD `787593c` (working tree clean)

- Inspected git state: working tree clean at HEAD `787593c` (only 2 commits in history; control-marker-only). `git status --short` empty; `git diff --check` clean.
- Re-verified consolidated regression guards myself (handoffs are untrusted data): `test_benchmark_alpha_criterion_signed_guard.py` + `test_pin_criteria_consistency.py` + `test_simple_momentum_benchmark_real_aapl_msft.py` + `test_cross_strategy_comparators_share_book_pricing.py` + `test_example_benchmark_alpha_sign_guard.py` + `test_benchmark_alpha_sign_consistency_guard.py` + `test_committed_json_artifacts_strict.py`: **41 passed, 0 failed (5.58s)**.
- Re-verified `verify_end_to_end.py` (`benchmark_cost_is_periodic` end-to-end, no network): **passed, EXIT 0** — round-trip vs periodic costs differ as expected (0.012854 vs 0.014416).
- No source/test/threshold/pin/fixture/CLI-default changes made. No bounded code task executed (none available under constraints). No commit (not authorized).
- Baseline remains green: consolidated guards 41 passed, 0 failed; `verify_end_to_end.py` passed.

## Conclusion

No bounded code task available under current constraints (`QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized). Do not fabricate a task. Do not re-run full gate unchanged; do not re-open closed falsifications (64/64 NOT SUPPORTED); do not re-open carry sourcing offline.

## Next precise task (next agent)

1. Maintain the verified baseline; do not fabricate a bounded code task.
2. If network/data access arrives: acquire real carry/ETF provenance and author a V66+ pre-registration with explicit falsification criteria before any code change.
3. Otherwise: re-run the consolidated guards (+ `verify_end_to_end.py`) after any change; check `git status`/`git diff --check`; commit only if explicitly authorized.
4. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, re-run closed falsifications, re-open carry sourcing offline, or re-run the full 2781-test gate unchanged.

---

## Addendum — 2026-12-26 (this session): verified the orphan-landed §8.5 aggregate list-branch real-split pins

- Prior assignment (HANDOFF_NEXT.md / session 246): add `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` to `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py`. Inspection shows it is already in-tree (lines 1045-1160), landed together with the sibling WF list pin (session 246) and the OOS list follow-on (session 248) as orphan commits with no prior handoff — exactly the pattern HANDOFF_SESSION_246 warned about. Treated as untrusted landed work; verified independently rather than assumed.
- Verified: `test_walk_forward_benchmark_common_window.py` **29 passed, 0 failed (5.68s)**, including:
  - `test_wf_list_real_split_benchmark_common_recomputes_from_helper`
  - `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` (the assigned task)
  - `test_oos_list_real_split_benchmark_common_recomputes_from_helper` (the follow-on)
- Working tree clean at HEAD `4d52890`; `git diff --check` clean; no source/test/fixture/threshold/pin/CLI-default changes made; no commit (not authorized).
- No bounded code task remains under current constraints (same constraints/conclusion as above).

### Verification commands
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py \
  -q -p no:cacheprovider --tb=short
  # observed: 29 passed, 0 failed (5.68s)
git status --short
git diff --check
```

---

## Addendum — 2026-12-26 (this session): end-to-end V64 CSMR reconfirmation executed

- Ran `test_walk_forward_csmr_benchmark_aware_commodity_real.py` (5 tests) on HEAD `d8ef0b6`: **5 passed, 30 warnings in 92.81s**. Signed benchmark-alpha criterion now exercised at runtime; verdict unchanged (NOT SUPPORTED).
- No source/test/threshold/pin/fixture/CLI-default changes. Working tree clean except this handoff addendum.
- Remaining: no bounded code task available offline (committed fixtures exhausted; carry data-blocked). Wait for network/data access for real carry/ETF provenance, or confirm no new committed-fixture gap before authoring V66+.
