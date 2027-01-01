# Pre-registration: descriptive family-wise max-t minimum-effect / power analysis

Measurement-only. This pre-registration adds a descriptive minimum-effect and
normal-approximation power analysis on top of the committed
`WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json` 12-bar primary results. It
does NOT re-run the bootstrap, re-estimate any interval, change any default,
threshold, pin, fixture, grid, CLI default, or published verdict, and it does
not convert statistical distinguishability into profitability, robustness, or
production-readiness.

This is the family-wise counterpart of the completed per-protocol
full-sample minimum-effect analysis
(`WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`) and the completed
tail-window minimum-effect analysis. It does not re-open or re-interpret those
results, does not pool them, and does not upgrade any per-protocol verdict.

## Deliverables

- Output artifact: `WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json`.
- Generator: `scripts/analyze_sma_warmup_paired_familywise_minimum_effect.py`.
- Regression guard: `tests/test_sma_warmup_paired_familywise_maxt_minimum_effect.py`.
- The guard recomputes the analysis from the committed family-wise JSON and
  fails on any difference greater than `1e-12`, on tampered analysis values,
  and on tampered input standard errors or simultaneous critical values. It
  also pins the SHA-256 and byte count of the related full-sample per-protocol
  minimum-effect JSON so that file cannot silently change without the guard
  failing.

## Inputs

- Primary input: the committed family-wise max-t bootstrap JSON, unchanged.
  The analysis uses `family_wise.primary.per_protocol_standard_errors` (which
  must equal each protocol's `full.blocks["12"].standard_error`),
  `family_wise.primary.per_protocol_point_differences`,
  `family_wise.primary.per_protocol_adjusted_p`,
  `family_wise.primary.simultaneous_critical_value`, and each protocol's
  `full.blocks["12"].simultaneous_ci` and `classification`.
- Sibling reference: the committed per-protocol full-sample
  minimum-effect JSON. The generator records its SHA-256 and byte count but
  does not use it to compute any family-wise value; the guard cross-checks the
  six standard errors, point differences, per-protocol MDEs, and powers and
  asserts that the family-wise MDEs are larger and that the two analyses are
  not pooled.
- No bootstrap is re-run and no block length, seed, confidence level,
  multiplicity construction, critical value, or degenerate rule is changed.

## Definitions (fixed before reading results)

Let `c` be the committed single-step max-t simultaneous critical value
(`family_wise.primary.simultaneous_critical_value`, currently 2.7022011904205048),
`se_k` the committed 12-bar paired bootstrap standard error for protocol `k`,
`d_k` the committed point difference, and
`z_80 = 0.8416212335729143` (standard normal 80th percentile).

- `mde_sim_95_50pct_power = c * se_k`: the half-width of the committed
  single-step max-t simultaneous 95% interval, i.e. the smallest difference the
  simultaneous interval would exclude zero with 50% power under a normal
  approximation. This is a descriptive approximation to the single-step
  max-t simultaneous interval, not a bootstrap power simulation.
- `mde_sim_95_80pct_power = (c + z_80) * se_k`: the same minimum detectable
  difference at 80% power under the same normal approximation.
- `power_sim_0_005 = Phi((0.005 - c * se_k) / se_k) +
  Phi((-0.005 - c * se_k) / se_k)`, with `Phi` the standard normal CDF and
  `delta = 0.005`. This is the normal approximation to the probability that
  the single-step max-t simultaneous interval excludes zero for a true
  difference of 0.005 Sharpe. It is a descriptive approximation, not a
  bootstrap power simulation.
- `ci_lower` and `ci_upper` are the committed simultaneous interval bounds
  `d_k +/- c * se_k`.
- `distinguishable_from_zero` is the committed
  `simultaneous_excludes_zero` flag (equivalently `ci_lower > 0 or ci_upper < 0`).
- `economic_threshold_sharpe = 0.005`.
- `compatible_with_economic_threshold` is
  `ci_lower < 0.005 < ci_upper`, i.e. the simultaneous interval is compatible
  with both economically trivial and economically meaningful effects.
- `adjusted_p` is the committed single-step adjusted p-value, included for
  reconciliation only; this analysis does not test or rank hypotheses.
- `economic_reading` states whether the protocol is statistically
  distinguishable from zero and whether the simultaneous interval is at, above,
  or below the 0.005 threshold, or spans it.

## Reading rules (fixed before reading results)

1. Statistical distinguishability from zero is not economic meaningfulness.
2. The family-wise intervals are wide under the pre-registered paired scheme,
   so the simultaneous minimum detectable differences are expected to be far
   above 0.005 and the power to detect a 0.005 effect is expected to be close
   to the single-step max-t size. That is a power/design limitation, not a
   finding that every difference is zero, and it is not evidence of
   profitability, robustness, or production readiness.
3. A result is reported as inconclusive versus zero when the simultaneous
   interval contains zero; it must not be rewritten as evidence of a zero or
   non-zero effect.
4. These are descriptive single-step max-t simultaneous summaries. The six
   per-protocol bootstrap streams are independent and aligned by draw index;
   cross-protocol dependence from shared data/parameters/overlapping periods is
   not modeled. The adjustment is therefore a descriptive approximation, not
   an exact family-wise coverage guarantee, and no family-wise significance
   claim is made.
5. The power expressions are normal approximations using committed standard
   errors and the committed critical value. They are not a bootstrap power
   simulation and are not substitutes for the committed percentile or
   simultaneous intervals.
6. The per-protocol full-sample minimum-effect analysis uses `z_975` in place
   of `c`. This analysis does not average, pool, or select between the two; the
   per-protocol result remains per-protocol and this one remains family-wise
   descriptive. The sibling JSON is referenced only to assert that the
   family-wise MDEs are larger and that no pooling occurred.

## Expected direction (not a result)

All six point differences are negative (warm full-sample Sharpe below cold
full-sample Sharpe). All six primary 12-bar intervals are expected to be
`INCONCLUSIVE`, and all six simultaneous intervals are expected to include zero
and to span the 0.005 threshold. With standard errors in the committed range
of roughly 0.226-0.349, the simultaneous MDEs are expected to be roughly
0.61-0.94 at 50% power and 0.82-1.21 at 80% power, and the power to detect a
0.005 Sharpe difference is expected to be approximately the single-step max-t
size (about 0.007) for every protocol. These are expectations for
interpretation; they are not substituted for the computed values and they do
not imply any interval should be edited toward zero.

## Falsification of this analysis

If any recomputed value differs from the committed analysis JSON by more than
`1e-12` in absolute value, or if the set of protocols, primary block length,
critical value, confidence level, threshold, or classification rule differs,
the guard fails. The analysis must not be edited to make a verdict, threshold,
or classification appear more favorable, and the related per-protocol JSON
must not be edited to change this analysis.