# Pre-registration: full-sample per-protocol block-length sensitivity (L=1/6/24) minimum-effect / power

Measurement-only. This pre-registration adds a descriptive minimum-effect and
normal-approximation power analysis for the committed full-sample paired
bootstrap at sensitivity block lengths L=1, 6, and 24. It does NOT re-run the
bootstrap, re-estimate any interval, change any default, threshold, pin,
fixture, grid, CLI default, or published verdict, and it does not convert
statistical distinguishability into profitability, robustness, or
production-readiness.

The primary 12-bar full-sample analysis is already committed in
`WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`. This analysis covers only
L=1, 6, and 24 and cross-checks the committed 12-bar values; it does not
recompute or replace them. It is per-protocol descriptive, not a family-wise
max-t analysis and not a multiplicity-adjusted test.

## Deliverables

- Output artifact: `WARMUP_SMA_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_SENSITIVITY_MINIMUM_EFFECT.json`.
- Generator: `scripts/analyze_sma_warmup_paired_full_sample_block_length_sensitivity_minimum_effect.py`.
- Regression guard: `tests/test_sma_warmup_paired_full_sample_block_length_sensitivity_minimum_effect.py`.
- The guard recomputes the analysis from the committed paired bootstrap JSON,
  pins the committed 12-bar sibling JSON hash/bytes, fails on any difference
  greater than `1e-12`, on tampered analysis values, on tampered input standard
  errors or block classifications, and asserts that no bootstrap is re-run and
  that the 12-bar sibling values are cross-checked rather than trusted.

## Inputs

- Input: the committed `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`, unchanged.
- Sibling (cross-check only, not an input to the sensitivity computation): the
  committed `WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`.
- Analysis unit: the six walk-forward protocols at each sensitivity block
  length L in {1, 6, 24}, using
  `protocols[name].full.block_lengths[str(L)].standard_error`,
  `...lower`, `...upper`, `...classification`, `...n_valid`,
  `...n_bootstrap`, `...bootstrap_mean_difference`, and `...bias`, plus
  `protocols[name].full.point_difference` (the observed statistic, common to
  all L) and `protocols[name].full.n_periods` / `n_bars`.
- No bootstrap is re-run and no block length, seed, confidence level, or
  degenerate rule is changed. The committed L=12 entry is read only for the
  cross-check.

## Definitions (fixed before reading results)

Let `se_L` be the committed standard error for block length L, and
`z_975 = 1.9599639845400536` and `z_80 = 0.8416212335729143`.

- `mde_95_50pct_power_L = z_975 * se_L`: the smallest difference a 95% two-sided
  interval would exclude zero with 50% power under a normal approximation (the
  interval half-width).
- `mde_95_80pct_power_L = (z_975 + z_80) * se_L`: the same at 80% power under
  the same approximation.
- `power_detect_0_005_L = Phi(0.005/se_L - z_975) + Phi(-0.005/se_L - z_975)`
  with `Phi` the standard normal CDF. This is the normal approximation to the
  probability of excluding zero at 95% two-sided for a true difference of 0.005
  Sharpe. It is a descriptive approximation, not a bootstrap power simulation.
- `ci_lower` and `ci_upper` are the committed percentile block bounds for that L;
  they are not symmetric and are not replaced by normal intervals.
- `distinguishable_from_zero` is `ci_lower > 0 or ci_upper < 0`, matching the
  committed classification rule.
- `economic_threshold_sharpe = 0.005`.
- `compatible_with_economic_threshold` is `ci_lower < 0.005 < ci_upper`.
- `economic_reading` uses the same four-way reading as the committed 12-bar
  analysis: distinguishable and spanning / distinguishable and above /
  distinguishable and below / inconclusive and spanning / inconclusive and
  below / inconclusive and at or above.
- The L=12 rows are cross-checked against the committed 12-bar analysis JSON
  for point difference, standard error, interval bounds, classification,
  distinguishable flag, both MDEs, power, and the compatible flag. The sibling
  is a fingerprint and cross-check only; the sensitivity computation never
  reads the sibling's MDEs or power as inputs.

## Reading rules (fixed before reading results)

1. Statistical distinguishability from zero is not economic meaningfulness.
2. Sensitivity block lengths are reported separately. Results are not pooled
   across L, averaged, or used to upgrade the L=12 primary analysis. A
   difference between L=1/6/24 and L=12 is a block-length sensitivity
   observation, not a new verdict and not a family-wise result.
3. The six protocols share data/parameters and overlap. No multiplicity
   adjustment is applied. These are descriptive per-protocol intervals, not a
   family-wise test, and no claim of family-wise significance is made.
4. The normal approximations are used only because the analysis consumes
   committed standard errors; the percentile intervals themselves are not
   symmetric and are not replaced by normal intervals.
5. A result is reported as inconclusive versus zero when the interval contains
   zero; it must not be rewritten as evidence of a zero or non-zero effect.
6. This analysis is not evidence of profitability, robustness, or
   production-readiness, and it does not re-open or upgrade the tail-window or
   family-wise max-t results.

## Expected direction (not a result)

All 18 rows (3 lengths x 6 protocols) are expected to be `INCONCLUSIVE` with no
distinguishable protocols, and all intervals are expected to span the 0.005
economic threshold. Shorter blocks tend to have larger committed standard
errors, but the ordering across L is not assumed to be monotone: some
protocols have a larger L=12 or L=6 standard error than their L=1 or L=24
counterpart. Each L is therefore reported separately, and no L-ordering or
pooled statistic is asserted. The power to detect a 0.005 difference is
expected to remain near the 5% false-positive rate for every L and protocol,
and both MDEs are expected to remain far above 0.005. These are expectations
for interpretation; they are not substituted for the computed values and they
do not imply any interval should be edited toward zero.

## Falsification of this analysis

If any recomputed value differs from the committed analysis JSON by more than
`1e-12` in absolute value, if the set of block lengths or protocols, the
confidence level, threshold, or classification rule differs, if the L=12 rows
disagree with the committed 12-bar sibling beyond `1e-12`, or if the pinned
sibling JSON hash/bytes change, the guard fails. The analysis must not be
edited to make a verdict, threshold, or classification appear more favorable.