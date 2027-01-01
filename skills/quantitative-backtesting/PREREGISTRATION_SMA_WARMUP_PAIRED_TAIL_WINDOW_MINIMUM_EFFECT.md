# Pre-registration: descriptive minimum-effect / power analysis for the committed tail-window paired bootstrap

Measurement-only. This pre-registration adds a descriptive minimum-effect and
normal-approximation power analysis on top of the committed
`WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json`. It does NOT re-run the
bootstrap, re-estimate any interval, change any default, threshold, pin,
fixture, grid, CLI default, or published verdict, and it does not convert
statistical distinguishability into profitability, robustness, or
production-readiness.

## Deliverables

- Output artifact: `WARMUP_SMA_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.json`.
- Generator: `scripts/analyze_sma_warmup_paired_tail_minimum_effect.py`.
- Regression guard: `tests/test_sma_warmup_paired_tail_minimum_effect.py`.
- The guard recomputes the analysis from the committed bootstrap JSON and
  fails on any difference greater than `1e-12`, on tampered analysis values,
  and on tampered input standard errors.

## Inputs

- Input: the committed tail-window paired bootstrap JSON, unchanged.
- Analysis unit: the six walk-forward protocols and their primary 12-bar paired
  intervals (`tail.paired.primary` and the committed 12-bar block entry in
  `tail.paired.block_lengths["12"]`).
- No bootstrap is re-run and no block length, seed, confidence level, or
  degenerate rule is changed.

## Definitions (fixed before reading results)

Let `se_12` be the committed 12-bar paired bootstrap standard error and
`z_975 = 1.9599639845400536` (standard normal 97.5th percentile).

- `mde_95_50pct_power = z_975 * se_12`: the smallest difference a 95% two-sided
  interval would exclude zero with 50% power under a normal approximation
  (the interval half-width). This is the "smallest difference the interval could
  distinguish at 95%" in the descriptive sense.
- `mde_95_80pct_power = (z_975 + z_80) * se_12`, where
  `z_80 = 0.8416212335729143`: the same minimum detectable difference at 80%
  power under the same normal approximation.
- `power_detect_0_005 = Phi(delta/se_12 - z_975) + Phi(-delta/se_12 - z_975)`
  with `delta = 0.005` and `Phi` the standard normal CDF. This is the normal
  approximation to the probability of excluding zero at 95% two-sided for a
  true difference of 0.005 Sharpe. It is a descriptive approximation, not a
  bootstrap power simulation.
- `ci_lower` and `ci_upper` are the committed percentile interval bounds.
- `distinguishable_from_zero` is `ci_lower > 0 or ci_upper < 0`, matching the
  committed classification rule.
- `economic_threshold_sharpe = 0.005`.
- `compatible_with_economic_threshold` is
  `ci_lower < 0.005 < ci_upper`, i.e. the 95% interval is compatible with both
  economically trivial and economically meaningful effects.

## Reading rules (fixed before reading results)

1. Statistical distinguishability from zero is not economic meaningfulness.
2. The single non-zero interval may be statistically distinguishable while its
   interval still spans the 0.005 threshold; that is a finding, not a failure,
   and it does not imply profitability or robustness.
3. An interval whose upper bound is below 0.005 is inconclusive versus zero but
   is inconsistent (at the stated 95% level) with an effect of at least 0.005
   Sharpe under the same approximation.
4. The six protocols share data/parameters and overlap. No multiplicity
   adjustment is applied. These are descriptive per-protocol intervals, not a
   family-wise test, and no claim of family-wise significance is made.
5. The normal approximations are used only because the analysis consumes
   committed standard errors; the percentile intervals themselves are not
   symmetric and are not replaced by normal intervals.

## Expected direction (not a result)

The five zero-lower-bound intervals are expected to be inconclusive versus zero.
The single non-zero interval is expected to be statistically distinguishable
from zero while its interval spans economically trivial differences and may or
may not cross the 0.005 threshold. All six minimum detectable differences are
expected to be below 0.005 under the normal approximation, so the design is
expected to be adequately powered for a 0.005 effect even though the observed
point differences are smaller. These are expectations for interpretation; they
are not substituted for the computed values.

## Falsification of this analysis

If any recomputed value differs from the committed analysis JSON by more than
`1e-12` in absolute value, or if the set of protocols, primary block length,
confidence level, threshold, or classification rule differs, the guard fails.
The analysis must not be edited to make a verdict, threshold, or classification
appear more favorable.