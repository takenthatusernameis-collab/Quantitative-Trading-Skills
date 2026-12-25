# Handoff — Session 398 (2026-12-25): signed benchmark-alpha criterion unified; p-value-only rule removed

## What changed

Fixed a real methodological defect: the benchmark-alpha criterion was
p-value-only in 8 consolidated suite runners, 3 common-window parity verifiers,
and the simple-momentum pair test. A significantly NEGATIVE alpha (e.g. commodity
CSRM `alpha = -0.0803`, `p = 0.0403`) would have been counted as a passing
criterion, inflating the SUPPORT set.

- `tests/run_benchmark_aware_{crypto,crypto_real,etf,futures,fx,fx_real,sector_etf,triple}_suite.py`
  - now require `alpha is not None and alpha_pvalue is not None and float(alpha) > 0.0 and float(alpha_pvalue) < 0.05`;
  - expose `alpha` in the returned result dict; updated the criterion comment.
- `tests/verify_{crypto,etf,futures}_common_window_benchmark_parity.py`
  - same signed rule; expose `alpha` in the returned dict.
- `tests/test_simple_momentum_benchmark_real_aapl_msft.py`
  - same signed rule; updated the criterion description to "positive and significant".
- `tests/test_pin_criteria_consistency.py`
  - `derive_criteria` now uses the signed rule when `benchmark_alpha`/`alpha` is present;
  - when the sign is absent it omits the alpha criterion instead of silently
    downgrading to p-value-only;
  - added `test_derive_criteria_requires_positive_alpha` and
    `test_guard_detects_injected_signed_alpha_inconsistency`;
  - updated the two synthetic fixtures to carry a signed alpha.
- New `tests/test_benchmark_alpha_criterion_signed_guard.py`
  - AST-parses the 12 edited files and asserts the alpha entry requires
    `float(alpha) > 0.0` and `float(alpha_pvalue) < 0.05`;
  - fails if the old p-value-only expression returns.

No thresholds, pins, fixtures, CLI defaults, or committed results changed.
No verdict was re-tuned. No commit made (not authorized).

## What was actually verified (current HEAD `d8ef0b6` + working tree)

- New signed guard + pin-consistency guard: **20 passed, 0 failed (0.93s)**
  (13 new-guard tests incl. parametrization + 7 pin-consistency tests).
- Consolidated focused set (new guard + pin consistency + simple-momentum
  real-data test): **22 passed, 0 failed (5.14s)**.
- `test_simple_momentum_benchmark_real_aapl_msft.py` alone: **2 passed (4.28s)**
  on committed AAPL/MSFT fixtures. Pinned `alpha=0.02416`, `p=0.8786`
  (positive but not significant) → alpha criterion still False, verdict
  NOT SUPPORTED unchanged.
- `py_compile` clean on all 13 modified/new Python files; `git diff --check` clean.
- Static scan: **0 `SUPPORTED` verdicts with negative alpha** anywhere under
  `skills/quantitative-backtesting/**/*.json`, so the signed rule cannot
  contradict a committed positive result.
- Canonical real-data negative-alpha case (V64 commodity CSMR:
  `alpha=-0.0803`, `p=0.0403`, 0/4, NOT SUPPORTED; 5 passed, sessions 224/397)
  is now also derived signed by the pin-consistency guard, which still passes.
- The 8 suite runners + 3 parity verifiers were **not** executed end-to-end
  (they run full multi-family walk-forwards, tens of minutes to hours); they
  are covered by the new AST guard and `py_compile`.

## What remains unresolved

- An end-to-end runtime smoke of at least one edited runner/verifier is still
  advisable: the static guard proves syntax/expression shape, not full execution.
  Recommended: `test_walk_forward_csmr_benchmark_aware_commodity_real.py`
  (5 tests, ~3.4 min) or one suite runner with a generous timeout.
- Full 2781-test gate still not re-run (deterministic ~2h blocker; do not
  re-run unchanged).
- Carry remains data-blocked offline; 64/64 NOT SUPPORTED and the exhausted
  fixture space are unchanged; do not author V65 or re-open closed falsifications.
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum remains
  documented-only (option a); do not regenerate committed artifacts without authorization.

## Next precise task (next agent)

1. Run `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py`
   (5 tests, ~3.4 min) to reconfirm the canonical negative-alpha case:
   0/4, NOT SUPPORTED, `alpha=-0.0803`, `p=0.0403`. This exercises the signed
   semantics on real data and is the cheapest end-to-end check of the fix.
2. If time permits, run one modified runner (e.g. `run_benchmark_aware_triple_suite.py`)
   with a generous timeout and confirm it still prints ALL NOT SUPPORTED. Do not
   re-run the full 2781-test gate.
3. Do not re-open carry sourcing offline, closed falsifications (64/64), V65, or
   the `config.panel_pricing` regeneration. Do not move thresholds/pins/fixtures/
   CLI defaults or weaken validation. Serial pytest only.
4. Commit only if explicitly authorized; otherwise leave the working-tree diff
   (13 modified + 1 new test) and update this handoff.

## Constraints

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network;
  no threshold/pin/fixture/CLI-default moves; no weakened validation; serial
  pytest only; commit only if explicitly authorized.
- Do not re-open resolution_floor / held-out / §8.5 / V65 or re-run closed
  falsifications. Do not re-open carry sourcing offline. Do not treat synthetic
  ETF fixtures as real-market evidence.

## Approaches already failed / avoided (do not repeat)

- Full 2781-test gate unchanged (~2h deterministic blocker).
- Re-running closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures).
- Re-opening carry sourcing offline (0 real carry fields; synthetic inadmissible).
- Authoring V65.
- Regenerating committed artifacts for the `config.panel_pricing` metadata omission.
- Treating the p-value-only alpha rule as correct (it was the defect fixed here).

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_criterion_signed_guard.py \
  skills/quantitative-backtesting/tests/test_pin_criteria_consistency.py \
  skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_real_aapl_msft.py \
  -q -p no:cacheprovider --tb=short
# observed: 22 passed in 5.14s

git diff --check
git status --short
```