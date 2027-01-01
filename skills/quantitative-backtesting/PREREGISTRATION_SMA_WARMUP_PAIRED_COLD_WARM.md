# Pre-registration: paired block-bootstrap CI for the warm-minus-cold full-sample Sharpe difference

**Date:** 2027-01-01 (written before any measurement for this pre-registration)
**Status:** PRE-REGISTERED. This document contains no measured result values.
**Companion analysis:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
**Source measurement:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_PERIODS.json`
**Companion uncertainty measurement:** `skills/quantitative-backtesting/WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json`
**Measurement script:** `skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_cold_warm.py`

## 1. Question

For each of the six committed SMA-crossover walk-forward protocols, is the
warm-minus-cold **full-sample Sharpe difference** statistically distinguishable
from zero, and how uncertain is that difference? The companion bootstrap
(`WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json`) reports uncertainty for each Sharpe
separately and explicitly states in analysis section 11.3 that it is not a
cold-vs-warm paired test. This pre-registration closes that specific gap by
resampling cold and warm segments jointly within each test period, so the
paired difference keeps the period's realized pairing.

The question is descriptive and uncertainty-only. It is not a test that
warmup helps or hurts, not a test of the early window, and not a profitability
or production-readiness claim. This pre-registration does not assert either
outcome in advance.

## 2. Data and sample

- Data: committed `skills/quantitative-backtesting/assets/example_data/real_market_data`
  AAPL/MSFT/GOOGL triple panel, priced with `book`.
- Strategy/parameters: `sma_crossover` fast 20 / slow 50, one combination.
- Costs: commission 0.0002, slippage 0.0001 (0.0003 per unit target-weight
  turnover), as in the source measurement.
- Protocols: the six `(train_months, test_months, step_months)` combinations in
  `WARMUP_SMA_CROSSOVER_PERIODS.json`: 24/12/12, 36/12/12, 18/12/12,
  30/12/12, 12/12/12, 12/6/6.
- Modes: cold (`panel_warmup=False`) and warm (`panel_warmup=True`), run exactly
  as in the source measurement, offline, committed fixtures only.
- No new data, no look-ahead, no parameter search, no default or pin changes.

### Full samples and the cold/warm pairing

For each protocol and each test period, the cold and warm cells have the same
number of test bars and the same test dates (verified by the source
measurement). The **full** sample for a mode is all of that mode's per-period
test returns concatenated in period order, including any leading exact-zero
bars (the full sample is not truncated; the early window is not used here).
The protocol-level warm full sample is the decomposition's `full_returns`; the
cold full sample is the concatenation of the per-period cold full segments in
period order. The two series are aligned period by period by index, never
reordered independently, and never resampled across periods.

The statistic is the difference of the two full-sample Sharpes computed with
the same annualization factor and the same cash rate, not a per-period
difference averaged across periods.

## 3. Statistic

For a return vector `r` with annualization factor `ann` taken from the original
warm pooled full-sample `DatetimeIndex`, the statistic is the annualized Sharpe
with a 2% annual cash rate:

```
excess = r - 0.02 / ann
Sharpe = mean(excess) / std(excess, ddof=1) * sqrt(ann)
```

This is the same formula used by `_period_sharpe` in the source measurement and
by the companion bootstrap. The bootstrap uses the **same fixed `ann`** computed
once from the original warm pooled full index; it does not re-infer a frequency
from resampled or synthetic indices. A sample with zero or non-finite excess
standard deviation is reported as degenerate (no interval), never as a finite
interval.

Per draw `b`, the paired difference is:

```
D_b = Sharpe_warm(r_warm_resampled_b) - Sharpe_cold(r_cold_resampled_b)
```

The point estimate is `D = Sharpe_warm(original warm full) - Sharpe_cold(original
cold full)`, using the same `ann`. The bootstrap interval is for `D`, not for
either Sharpe individually.

## 4. Bootstrap scheme and pairing

**Two-level, within-period paired circular moving block bootstrap.** The unit of
resampling is a test period, but periods are not resampled. Within each period,
a circular block bootstrap resample is drawn once per bootstrap iteration, and
the **same block indices are applied to both the cold and the warm returns of
that period**. The per-period resampled blocks are concatenated in the original
period order to form one paired resample of the same total length. This preserves
(a) within-period serial dependence, (b) the period boundaries, (c) the
cold/warm pairing within each period, and (d) the full-sample construction used
by the source measurement.

- Block length: **primary = 12 bars** (about one month of daily bars).
- Sensitivity block lengths: **1, 6, 12, 24** bars. `1` is the i.i.d. limit
  (no blocks); it is diagnostic, not the primary interval.
- For a period of length `n_i` and block length `L`, draw
  `ceil(n_i / L)` circular blocks of length `L` with start indices uniform on
  `0..n_i-1`, concatenate, and truncate to `n_i`.
- The same index matrix is used for cold and warm in every draw. Periods keep
  their original order and are not resampled. Blocks never cross period
  boundaries.
- Resamples: `B = 10,000`, two-sided **95% percentile interval**
  (2.5th/97.5th percentiles), no bias correction, no studentization.
- RNG: `numpy.random.default_rng(20270101)` (PCG64), one generator per
  protocol/block-length computation, advanced only through the block draws
  described above. The seed and order are fixed so the artifact is reproducible.
- Degenerate rule: if fewer than half of the bootstrap differences are finite
  and non-zero-variance, report `INSUFFICIENT_DATA` with the finite count and
  do not substitute another block length or method for the primary decision.

Why resample jointly rather than independently: independent resampling of cold
and warm would break the within-period pairing and overstate or understate the
variance of the difference depending on the realized correlation between the
two paths. Why resample periods: each protocol has only 2-9 test periods, so
period-level resampling would be too coarse and would conflate period selection
with return volatility. The two-level paired scheme avoids both problems and
keeps the statistic the same pooled full-sample difference.

## 5. Decision rule (pre-registered)

Primary interval is the **12-bar block** interval for each protocol.

- If the 95% interval excludes 0 (`lower > 0` or `upper < 0`):
  `DISTINGUISHABLE_FROM_ZERO (descriptive)`, with the sign of the point
  estimate indicating the direction of the difference.
- If the interval includes 0: `INCONCLUSIVE`. This is not evidence that the
  difference is zero; it means the data are insufficient to distinguish it
  from zero at this interval level.
- If the sample or resamples are degenerate: `INSUFFICIENT_DATA`.

The primary decision uses the 12-bar interval only. The 1/6/24-bar intervals
are reported as sensitivity and cannot override the primary decision. If the
12-bar interval includes 0 but a sensitivity interval excludes 0, the primary
decision remains `INCONCLUSIVE`, and the sensitivity is reported as a
robustness caveat, not a reversal.

There is no multiplicity adjustment across the six protocols. The protocols
share data, parameters, and overlapping periods and are not independent; the
six intervals are therefore descriptive per-protocol intervals, not a
family-wise test. Any family-wise claim would require a separate
pre-registration with a joint/max-statistic bootstrap.

A significant difference is not evidence that warmup improves returns. It only
says the realized full-sample Sharpe difference is not resolved at zero under
this scheme. The difference can arise from the warm path's different exposure
after the cold-start boundary, from the walk-forward-selected parameter path,
or from other path differences; this measurement does not attribute the cause.

## 6. Non-goals and limitations

- Does not test the early-window difference, the early-window Sharpe, or the
  warm Sharpe alone; those are reported by the companion measurement.
- Does not attribute the difference to warmup versus the cold-start artifact,
  to the warm path's different exposure, or to the walk-forward-selected
  parameter path. It is a joint uncertainty statement for the realized
  difference.
- Conditional on the walk-forward-selected parameter path and the realized
  test periods. Does not redo parameter selection, model selection, or the
  cold/warm split, and does not represent parameter- or model-selection
  uncertainty.
- Does not account for regime shifts, non-stationarity beyond preserved
  within-period blocks, data revisions, or multiple testing across the six
  protocols.
- Does not establish profitability, robustness, statistical significance in a
  family-wise sense, or production readiness.
- The full samples include leading exact-zero bars; the statistic is specific
  to the pre-registered full-sample definition.
- No default, threshold, pin, fixture, grid, CLI default, or committed verdict
  is changed. This is an additive measurement artifact.

## 7. Reproduction

From the repository root:

```bash
python3 skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_cold_warm.py
```

This writes `skills/quantitative-backtesting/WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`.
The committed JSON must equal a fresh build. The guard test rebuilds the
artifact and compares it to the committed JSON. Expected runtime is on the order
of tens of seconds; the exact runtime is not part of the pre-registered result.

## 8. What would count as a failed or falsifying result

- A bootstrap harness error, degenerate interval, or non-reproducibility
  (committed JSON != fresh build) is a failed measurement; report it and stop
  that line rather than silently changing the method or seed.
- The claim that warmup materially improves the full-sample Sharpe is falsified
  as "clearly positive" if the primary 12-bar interval includes 0; the claim
  that warmup materially reduces it is falsified as "clearly negative" under
  the same condition. Conversely, a primary interval that excludes 0 with a
  consistent sign supports a descriptive, paired, out-of-sample-realized
  difference, not profitability, robustness, or production readiness.
- No result here may be described as profitable, robust, or production-ready.