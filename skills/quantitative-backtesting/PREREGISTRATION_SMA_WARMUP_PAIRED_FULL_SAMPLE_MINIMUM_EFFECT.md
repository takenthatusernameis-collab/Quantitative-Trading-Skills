# Pre-registration: descriptive minimum-effect / power analysis for the committed full-sample paired bootstrap

Measurement-only. This pre-registration adds a descriptive minimum-effect and
normal-approximation power analysis on top of the committed
`WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`. It does NOT re-run the bootstrap,
re-estimate any interval, change any default, threshold, pin, fixture, grid,
CLI default, or published verdict, and it does not convert statistical
distinguishability into profitability, robustness, or production-readiness.

This is the full-window counterpart of the completed tail-window minimum-effect
analysis. It does not re-open or re-interpret the tail-window result.

## Deliverables

- Output artifact: `WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`.
- Generator: `scripts/analyze_sma_warmup_paired_full_sample_minimum_effect.py`.
- Regression guard: `tests/test_sma_warmup_paired_full_sample_minimum_effect.py`.
- The guard recomputes the analysis from the committed full-sample paired
  bootstrap JSON and fails on any difference greater than `1e-12`, on tampered
  analysis values, and on tampered input standard errors.

## Inputs

- Input: the committed full-sample paired bootstrap JSON, unchanged.
- Analysis unit: the six walk-forward protocols and their primary 12-bar paired
  intervals (`full.paired.primary` and the committed 12-bar block entry in
  `full.paired.block_lengths["12"]`).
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
2. The full-sample intervals are wide under the pre-registered paired scheme, so
   the minimum detectable differences are expected to be far above 0.005 and the
   power to detect a 0.005 effect is expected to be near zero. That is a
   power/design limitation, not a finding that every difference is zero, and it
   is not evidence of profitability, robustness, or production readiness.
3. A result is reported as inconclusive versus zero when the interval contains
   zero; it must not be rewritten as evidence of a zero or non-zero effect.
4. The six protocols share data/parameters and overlap. No multiplicity
   adjustment is applied. These are descriptive per-protocol intervals, not a
   family-wise test, and no claim of family-wise significance is made.
5. The normal approximations are used only because the analysis consumes
   committed standard errors; the percentile intervals themselves are not
   symmetric and are not replaced by normal intervals.

## Expected direction (not a result)

All six point differences are negative (warm full-sample Sharpe below cold
full-sample Sharpe), and all six primary 12-bar intervals are expected to be
`INCONCLUSIVE`. The six standard errors are expected to be roughly 0.23-0.35,
so the 95% minimum detectable differences at 50% and 80% power are expected to
be roughly 0.44-0.68 and 0.69-1.06 respectively. The power to detect a 0.005
Sharpe difference is expected to be negligible for every protocol. These are
expectations for interpretation; they are not substituted for the computed
values and they do not imply any of the intervals should be edited toward zero.

## Falsification of this analysis

If any recomputed value differs from the committed analysis JSON by more than
`1e-12` in absolute value, or if the set of protocols, primary block length,
confidence level, threshold, or classification rule differs, the guard fails.
The analysis must not be edited to make a verdict, threshold, or classification
appear more favorable.