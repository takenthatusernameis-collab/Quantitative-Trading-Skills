# Methodological pre-registration: signed benchmark-alpha criterion in illustrative examples

Date: 2026-12-26
Scope: `skills/quantitative-backtesting/examples/dual_momentum_hypothesis.py`
       and `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`

## Motivation

The production pinned verdict machinery already requires
`alpha > 0 AND alpha_pvalue < 0.05` for the benchmark-alpha criterion. Two
illustrative examples still used a p-value-only rule, so a significantly
negative alpha could have been displayed as `SUPPORTED` if the other criteria
passed. That is the same defect class previously found and fixed in the
production runners, held-out evaluator, and pin-consistency guard. This
pre-registration closes the remaining illustrative gap without changing any
threshold, pin, fixture, CLI default, or committed result.

## Change (pre-specified)

1. `dual_momentum_hypothesis.py`
   - Add `_benchmark_alpha_criterion_passes(metrics)`: requires
     `metrics["alpha"] > 0` and the raw benchmark-alpha p-value `< 0.05`;
     returns False when either value is unavailable. It reads `alpha_pvalue`,
     falling back to `benchmark_alpha_pvalue` exactly as the example's existing
     sweep code did.
   - Change the `BENCHMARK_CRITERIA` entry
     `benchmark_alpha_pvalue_lt_0.05` to use that helper, and change the
     canonical evaluation branch and both sweep `ok4` computations to call
     the helper with the full metrics dict.
   - Remove the now-unused p-value-only `_lt_0_05` helper.
   - Keep the criterion key name unchanged; update the description/module
     docstring to state the signed rule.
2. `falsifiable_hypothesis_example.py`
   - Add `_benchmark_alpha_criterion_passes(alpha, pvalue)`: requires
     `alpha > 0` and the raw benchmark-alpha p-value `< 0.05`; returns False
     when either value is unavailable.
   - Change `CRITERIA[2]` to use that helper over the explicit
     `(bench_alpha, bench_alpha_pvalue_raw)` pair, and update the canonical
     evaluation call to pass that pair.
   - Keep the criterion key name unchanged; update the description.
   - The cost sweep calls `run_hypothesis_test`, so it inherits the change
     without a separate code path.

## Expected behavioral delta (the only allowed one)

The new rule is the old rule conjuncted with `alpha > 0`. The only non-sign
behavior is that the helper now applies the example's pre-existing
`alpha_pvalue or benchmark_alpha_pvalue` sweep fallback on the canonical path
when `alpha_pvalue` is absent; it does not change the sign rule. Therefore a
verdict can change from `SUPPORTED` to `NOT SUPPORTED` only when the old rule
passed and `alpha <= 0` while `p < 0.05` — i.e. a statistically significant
negative alpha. Every other combination of alpha and p-value must produce the
same criterion/verdict as before. No fixture, threshold, or committed result is
changed. A significant negative alpha must never count as support.

## Non-goals

- No changes to production pinned verdict machinery, thresholds, pins,
  fixtures, CLI defaults, or committed JSON/results.
- No re-opening of closed falsifications (64/64 NOT SUPPORTED), carry sourcing
  offline, V65/V66 authoring, or `config.panel_pricing` regeneration.
- No claim that any illustrative example is evidence about a real market.

## Verification plan (pre-specified)

1. New guard
   `tests/test_example_benchmark_alpha_sign_guard.py`:
   - AST-scans both examples and requires the signed helper at every alpha
     criterion/evaluation site (canonical, sweeps, CRITERIA entry).
   - Proves non-vacuity by flagging synthetic p-value-only sources and
     accepting signed sources.
   - Unit-tests both helpers: positive alpha/significant p passes;
     negative or zero alpha/significant p fails; positive alpha/non-significant
     p fails; missing values fail.
   - Verdict-identicality check: over a grid of alpha/p-value pairs, the new
     criterion equals the old p-value-only criterion except exactly when
     `alpha <= 0 and p < 0.05`.
2. Existing tests:
   - `test_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
     (pins NOT SUPPORTED; alpha +0.0629, p 0.4017, so no flip expected).
   - `test_falsifiable_hypothesis_example.py` (shipped sample NOT SUPPORTED;
     synthetic positive control SUPPORTED; no-effect control NOT SUPPORTED).
   - The consolidated signed-alpha guards (26 passed baseline).
3. `py_compile` clean and `git diff --check` clean.

## Success criteria

All verification commands pass; the only expected verdict delta is the
negative-alpha/significant-p case demonstrated by the guard's synthetic grid;
no existing pinned verdict changes.

## Rollback

Revert the two example files, the new guard, and this pre-registration. No
committed artifact depends on the illustrative examples' criterion text.