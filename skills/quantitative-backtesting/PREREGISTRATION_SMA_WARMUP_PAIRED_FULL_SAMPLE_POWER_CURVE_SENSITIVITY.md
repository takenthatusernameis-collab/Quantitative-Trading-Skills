# Pre-registration: full-sample per-protocol effect-size / power-curve sensitivity (12-bar design)

Measurement-only. This pre-registration adds a descriptive power curve and exact
50%/80% crossing analysis on top of the committed
`WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`. It consumes the committed
12-bar paired standard errors from
`WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`, re-estimates nothing, re-runs no
bootstrap, simulates no bootstrap power, and changes no default, threshold,
pin, fixture, grid, CLI default, or published verdict. It does not convert
statistical power into profitability, robustness, or production-readiness.

This is a design-resolution / sensitivity analysis, not a new test of the
warm-versus-cold difference. The six protocols share data and parameters and
overlap, so the results are descriptive and per-protocol; no multiplicity
adjustment and no pooling are applied. It does not re-open or upgrade the
tail-window or family-wise max-t results.

## Deliverables

- Output artifact: `WARMUP_SMA_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.json`.
- Generator: `scripts/analyze_sma_warmup_paired_full_sample_power_curve_sensitivity.py`.
- Regression guard: `tests/test_sma_warmup_paired_full_sample_power_curve_sensitivity.py`.
- The guard recomputes the analysis from the committed bootstrap JSON, pins the
  committed 12-bar sibling JSON hash/bytes and the 0.005 column against the
  sibling, includes negative controls for tampered standard errors, analysis
  values, and sibling inputs, asserts strict grid monotonicity per protocol,
  pins the summary counts, and asserts that no bootstrap is re-run and that no
  multiplicity adjustment or pooling is applied.

## Inputs

- Input: the committed `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`, unchanged.
  For each protocol, the analysis reads
  `full.block_lengths["12"].standard_error`, `full.point_difference`,
  `full.n_periods`, `full.n_bars`, and the protocol's window/period metadata.
- Sibling (cross-check only, not an input to the power computation): the
  committed `WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`. The generator
  checks the 12-bar standard error, point difference, interval bounds,
  classification, and `power_detect_0_005` against this sibling within `1e-12`
  and raises if any differ.
- No bootstrap is re-run and no block length, seed, confidence level, or
  degenerate rule is changed. The committed 12-bar entry is used only as the
  source of the standard error and as the cross-check target.

## Definitions (fixed before reading results)

Let `se_12` be the committed 12-bar paired bootstrap standard error,
`z_975 = 1.9599639845400536`, and `z_80 = 0.8416212335729143`. Let `Phi` be
the standard normal CDF.

- `power(delta; se_12) = Phi(delta/se_12 - z_975) + Phi(-delta/se_12 - z_975)`.
  This is the normal approximation to two-sided 95% power for a true difference
  of `delta` Sharpe. It is descriptive, not a bootstrap power simulation.
- `power_grid_deltas = {0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.10, 0.25,
  0.40, 0.50, 0.75, 1.00}`. The grid is fixed before reading results. It spans
  sub-threshold effects, the economic threshold, the committed MDE range, and
  large effects so the curve is visible; every grid point is descriptive and no
  grid point is a verdict.
- `delta_at_power_0_50` is the unique `delta >= 0` solving
  `power(delta; se_12) = 0.50`. `delta_at_power_0_80` is the unique
  `delta >= 0` solving `power(delta; se_12) = 0.80`. Power is strictly
  increasing for `delta > 0`, so each root is unique. Both are computed by
  deterministic bisection on the fixed bracket `[0, 10]` to `1e-15`, with a
  fixed iteration cap; there is no RNG and no bootstrap draw.
- `mde_95_50pct_power = z_975 * se_12` and
  `mde_95_80pct_power = (z_975 + z_80) * se_12` are the committed 11.8 MDE
  half-widths. They are reference values, not the exact crossing points: the
  exact 0.50 crossing is at or below `mde_95_50pct_power` by less than `1e-4`,
  and the exact 0.80 crossing is at or below `mde_95_80pct_power` by less than
  `1e-5`, because the normal approximation's power at the half-width is slightly
  above the nominal level. Both quantities are reported, and the signed
  differences are recorded.
- `power_at_0_005 = power(0.005; se_12)` is the grid value at the economic
  threshold. It must equal the committed 11.8 `power_detect_0_005` within `1e-12`.
- `power_monotone_on_grid` is true iff the 12 grid powers are strictly
  increasing for that protocol.
- `economic_threshold_sharpe = 0.005`.
- `ci_lower` and `ci_upper` are the committed percentile block bounds; they are
  not symmetric and are not replaced by normal intervals.
- `classification` is the committed 12-bar classification. This analysis adds
  no new classification and makes no distinguishability claim.

## Reading rules (fixed before reading results)

1. Statistical power is not economic meaningfulness. A high power at a large
   `delta`, or a low power at 0.005, is a property of the design and standard
   error, not evidence of profitability, robustness, or production readiness.
2. The 0.005 power is expected to be near the 5% false-positive rate and is not
   evidence that the true difference is zero or non-zero. The curve is a
   design-resolution description.
3. The six protocols share data/parameters and overlap. No multiplicity
   adjustment is applied and no protocol is pooled, averaged, or combined into a
   family-wise statistic. No family-wise claim is made.
4. The exact crossings and the committed MDE half-widths are reported separately
   and must not be conflated. The MDE half-widths remain the committed 11.8
   reference values.
5. Results are reported per protocol and per grid point. No result is rewritten
   to make a verdict, threshold, or classification appear more favorable.
6. This analysis is not evidence of profitability, robustness, or
   production-readiness, and it does not re-open or upgrade any closed result.

## Expected direction (not a result)

All 72 grid entries (12 deltas x 6 protocols) are expected to be strictly
increasing in `delta` within each protocol. The 0.005 power is expected to be
approximately 0.05 for every protocol and to match the committed 11.8
`power_detect_0_005` within `1e-12`. The exact 0.50 and 0.80 crossings are
expected to lie just below the committed MDE_95 50% and 80% half-widths, with
absolute differences below `1e-4` and `1e-5` respectively, and all six crossings
are expected to be above the 0.005 economic threshold. All six protocols are
expected to be marked `power_monotone_on_grid = true` and
`power_at_0_005_matches_committed = true`. These are expectations for
interpretation; they are not substituted for the computed values and they do not
imply any interval, standard error, or threshold should be edited.

## Falsification of this analysis

If any recomputed value differs from the committed analysis JSON by more than
`1e-12` in absolute value, if the protocol set, grid, confidence level, threshold,
z-values, root definitions, or bisection tolerance differs, if the 0.005 column
disagrees with the committed 11.8 `power_detect_0_005` by more than `1e-12`, if
any 12-bar sibling standard error, point difference, interval bound, or
classification disagrees by more than `1e-12`, if any grid is not strictly
increasing per protocol, or if the pinned input/sibling/output hashes or bytes
change, the guard fails. The analysis must not be edited to make a verdict,
threshold, or crossing appear more favorable.