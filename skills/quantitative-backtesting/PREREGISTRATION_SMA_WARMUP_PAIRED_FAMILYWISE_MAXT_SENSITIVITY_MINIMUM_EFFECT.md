# Pre-registration: family-wise max-t sensitivity (L=1/6/24) minimum-effect / power

Measurement-only. This pre-registration adds a descriptive minimum-effect and
normal-approximation power analysis for the committed family-wise max-t
bootstrap's sensitivity block lengths L=1, 6, and 24. It does NOT re-run the
bootstrap, re-estimate any interval, change any default, threshold, pin,
fixture, grid, CLI default, or published verdict, and it does not convert
statistical distinguishability into profitability, robustness, or
production-readiness.

The primary 12-bar family-wise result is already committed in
`WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json`. This analysis covers
only the sensitivity block lengths L=1, 6, and 24 and cross-checks the committed
12-bar values; it does not recompute or replace them.

## Deliverables

- Output artifact: `WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_SENSITIVITY_MINIMUM_EFFECT.json`.
- Generator: `scripts/analyze_sma_warmup_paired_familywise_maxt_sensitivity_minimum_effect.py`.
- Regression guard: `tests/test_sma_warmup_paired_familywise_maxt_sensitivity_minimum_effect.py`.
- The guard recomputes the analysis from the committed family-wise max-t
  bootstrap JSON and fails on any difference greater than `1e-12`, on tampered
  analysis values, on tampered family-wise standard errors or critical values,
  and on tampered sibling inputs. It also pins the 12-bar sibling JSON
  hash/bytes and asserts that no bootstrap is re-run.

## Inputs

- Input: the committed
  `WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json`, unchanged.
- Analysis unit: the six walk-forward protocols at each sensitivity block
  length L in {1, 6, 24}, using
  `family_wise.sensitivity[str(L)].per_protocol_standard_errors` and
  `...per_protocol_point_differences`, plus that entry's
  `simultaneous_critical_value`, `global_adjusted_p`,
  `family_wise_classification`, and `distinguishable_protocols`.
- No bootstrap is re-run and no block length, seed, confidence level, or
  degenerate rule is changed. The committed L=12 primary entry is read only for
  the cross-check.

## Definitions (fixed before reading results)

Let `se_L` be the committed standard error for block length L, `c_L` the
committed simultaneous critical value for that L, and
`z_80 = 0.8416212335729143`.

- `mde_sim_95_50pct_power = c_L * se_L`: the smallest difference a 95% two-sided
  simultaneous max-t interval would exclude zero with 50% power under the same
  normal approximation (the simultaneous interval half-width).
- `mde_sim_95_80pct_power = (c_L + z_80) * se_L`: the same at 80% power under
  the same approximation.
- `power_sim_0_005 = Phi((0.005 - c_L*se_L)/se_L) + Phi((-0.005 - c_L*se_L)/se_L)`
  with `Phi` the standard normal CDF. This is the normal approximation to the
  probability of excluding zero at 95% two-sided for a true difference of 0.005
  Sharpe. It is a descriptive approximation, not a bootstrap power simulation.
- `ci_lower` and `ci_upper` are the committed symmetric simultaneous bounds
  `point_difference -/+ c_L * se_L`; the committed JSON's percentile intervals
  are not replaced by normal intervals.
- `distinguishable_from_zero` is `ci_lower > 0 or ci_upper < 0`, matching the
  committed classification rule.
- `economic_threshold_sharpe = 0.005`.
- `compatible_with_economic_threshold` is
  `ci_lower < 0.005 < ci_upper`.
- `family_wise_classification` and `global_adjusted_p` are inherited from the
  committed sensitivity entry; they are not recomputed.

## Reading rules (fixed before reading results)

1. Statistical distinguishability from zero is not economic meaningfulness.
2. Sensitivity block lengths are reported separately. Results are not pooled
   across L, averaged, or used to upgrade the L=12 primary analysis.
3. The six protocols share data/parameters and overlap. The single-step max-t
   construction uses the committed critical values; the six per-protocol
   bootstrap streams are independent and aligned by draw index, so cross-protocol
   dependence is not modeled. This is not a family-wise significance claim and
   not an exact family-wise coverage guarantee.
4. The normal approximations are used only because the analysis consumes
   committed standard errors; the percentile intervals themselves are not
   symmetric and are not replaced by normal intervals.
5. A result is reported as inconclusive versus zero when the interval contains
   zero; it must not be rewritten as evidence of a zero or non-zero effect.
6. This analysis is not evidence of profitability, robustness, or
   production-readiness.

## Expected direction (not a result)

All six sensitivity block lengths are expected to be `INCONCLUSIVE` with no
distinguishable protocols, all 18 per-protocol rows (3 lengths x 6 protocols)
expected to be `INCONCLUSIVE`, and all simultaneous intervals expected to span
the 0.005 economic threshold. Because the shorter block lengths have larger
committed standard errors, the family-wise minimum detectable differences are
expected to be largest at L=1 and smallest at L=24, while the power to detect a
0.005 difference is expected to remain near the single-step size for every L
and protocol. These are expectations for interpretation; they are not
substituted for the computed values and they do not imply any interval should be
edited toward zero.

## Falsification of this analysis

If any recomputed value differs from the committed analysis JSON by more than
`1e-12` in absolute value, if the set of block lengths, protocols, confidence
level, threshold, or classification rule differs, or if the pinned sibling
12-bar analysis hash/bytes change, the guard fails. The analysis must not be
edited to make a verdict, threshold, or classification appear more favorable.