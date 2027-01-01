# Pre-registration: early-window warm-minus-cold difference and its degenerate paired bootstrap

**Date:** 2027-01-01 (written before any measurement for this pre-registration)
**Status:** PRE-REGISTERED. This document contains no measured result values.
**Companion analysis:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
**Source measurement:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_PERIODS.json`
**Companion uncertainty measurement:** `skills/quantitative-backtesting/WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`
**Measurement script:** `skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_early_window.py`

## 1. Question

For each of the six committed SMA-crossover walk-forward protocols, what is the
warm-minus-cold **early-window** Sharpe difference, and can a paired bootstrap
provide a usable interval for it? The early window is defined from the committed
per-period cold-start zero count, so this measurement tests the boundary of the
cold-start artifact: the first bars of each test period, before any post-warmup
tail is included.

The question is descriptive and uncertainty-only. It is not a test that warmup
helps or hurts, not a full-sample test, and not a profitability or
production-readiness claim. This pre-registration does not assert either
outcome in advance. It does pre-commit to the degenerate rule below, which is a
consequence of how the early window is defined and not an empirical prediction
about the data.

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

### Early-window definition and the cold/warm pairing

For each protocol and each non-empty test period, let `W_i` be the number of
leading exact zeros in that period's cold `test_returns`. This is the
committed `leading_zero_bars_per_period` value and the same `W` used by the
source decomposition's early window. The early sample for a mode is the first
`W_i` bars of that period's `test_returns`, concatenated across periods in the
original period order:

- early cold = `cold_returns.iloc[:W_i]` for each period;
- early warm = `warm_returns.iloc[:W_i]` for each period.

By construction the early cold series contains only exact zeros, because `W_i`
is defined as a run of leading zeros. The early warm series contains the warm
strategy's returns on the same dates. The two slices are aligned period by
period by index and date; they are never reordered independently, and no
period is dropped or resampled across periods.

The **early** sample for a mode is the concatenation of its per-period early
slices. The full sample is not truncated and is not used for the early point
estimates. The full warm pooled index from the companion full-sample
measurement supplies one fixed annualization factor (252) for every early
Sharpe, so early and full-sample measurements share the same annualization
basis. The full warm pooled index also supplies the 2% annual cash rate used
by the source measurement.

## 3. Statistic

For a return vector `r` with the fixed annualization factor `ann = 252` taken
from the original warm pooled full-sample `DatetimeIndex`, the statistic is the
annualized Sharpe with a 2% annual cash rate:

```
excess = r - 0.02 / ann
Sharpe = mean(excess) / std(excess, ddof=1) * sqrt(ann)
```

This is the same formula used by `_period_sharpe` in the source measurement and
by the companion bootstrap. A sample with zero or non-finite excess standard
deviation is degenerate: the measurement convention returns a Sharpe of `0.0`
and records `degenerate: true`; it is never reported as a finite estimated
Sharpe in the paired inference.

The point estimate for each protocol is:

```
D_early = Sharpe(early warm) - Sharpe(early cold)
```

with the same fixed `ann`. The early-window difference is therefore, under the
measurement convention, exactly the early warm Sharpe when the early cold leg
is degenerate. The bootstrap interval is for `D_early`, not for either Sharpe
individually.

## 4. Bootstrap schemes and pairing

**Primary paired scheme (two-level, within-period paired circular moving block
bootstrap).** For each protocol and block length, a single generator draws,
within each period, `ceil(n_i / L)` circular blocks of length `L` with start
indices uniform on `0..n_i-1`, concatenates them, and truncates to `n_i`. The
same index matrix is applied to the early cold and early warm returns of that
period. Per-period resampled blocks are concatenated in the original period
order to form one paired resample of the same total length. Periods keep their
original order and are not resampled; blocks never cross period boundaries.

- Block length: **primary = 12 bars**.
- Sensitivity block lengths: **1, 6, 12, 24** bars. `1` is the i.i.d. limit and
  is diagnostic, not the primary interval.
- Resamples: `B = 10,000`, two-sided **95% percentile interval**
  (2.5th/97.5th percentiles), no bias correction, no studentization.
- RNG: `numpy.random.default_rng(20270101)` (PCG64), one generator per
  protocol/block-length computation, advanced only through the block draws
  described above. The seed and order are fixed so the artifact is reproducible.
- Degenerate rule: if fewer than half of the bootstrap differences have finite
  and positive excess variance for both legs, report `INSUFFICIENT_DATA` with
  the finite count and do not substitute another block length or method for the
  primary paired decision.

Because the early cold leg is defined as a run of exact zeros, its excess
variance is zero in every draw. The pre-registered degenerate rule therefore
applies to the paired scheme whenever `W_i > 0` for every period. No
warm-only or tail-only resampling may be substituted for the paired decision.

**Descriptive warm-only companion (not paired, not primary).** To report the
uncertainty of the early warm Sharpe under the deterministic cold leg, a
warm-only circular moving-block bootstrap is run on the same per-period early
warm slices with the same block lengths, `B`, seed, confidence, and fixed
`ann`. Its index matrices are the same as the paired scheme's warm indices, so
the warm resamples are identical; only the cold leg is omitted. This companion
reports the percentile interval for the warm early Sharpe and, under the
deterministic cold leg, for `D_early`. It is descriptive, is not a paired
stochastic comparison, and cannot override the paired classification.

## 5. Decision rule (pre-registered)

Primary paired decision uses the **12-bar block** interval for each protocol,
with the pre-registered degenerate rule applied first:

- If the cold early leg is degenerate in every draw (as it is by construction):
  `INSUFFICIENT_DATA`, regardless of any warm-only interval.
- If the paired 95% interval excludes 0 (`lower > 0` or `upper < 0`):
  `DISTINGUISHABLE_FROM_ZERO (descriptive)`, with the sign of the point
  estimate indicating the direction of the difference.
- If the paired interval includes 0: `INCONCLUSIVE`. This is not evidence that
  the difference is zero; it means the data are insufficient to distinguish it
  from zero at this interval level.
- If the sample or resamples are degenerate: `INSUFFICIENT_DATA`.

The 1/6/24-bar paired intervals are sensitivity and cannot override the primary
decision. The warm-only companion's classification is reported descriptively
and cannot override the paired decision. If the paired interval is
`INSUFFICIENT_DATA`, a warm-only interval that excludes zero is reported as a
descriptive uncertainty statement about the warm early Sharpe, not as evidence
that the early cold-start difference is statistically distinguishable.

There is no multiplicity adjustment across the six protocols. The protocols
share data/parameters and overlap, so these are descriptive per-protocol
intervals, not a family-wise test.

## 6. Non-goals and prohibitions

- This measurement does not flip `panel_warmup` or change any default,
  threshold, pin, fixture, grid, CLI default, or committed verdict.
- It does not attribute the early-window difference to warmup versus the
  cold-start artifact beyond defining the early window by the committed cold
  leading-zero count; it does not decompose the difference into exposure,
  signal, or cost components.
- It does not test the full-sample difference, either Sharpe alone in the
  paired sense, or any tail/early distinction beyond the committed early
  definition.
- It does not redo parameter/model selection or represent selection uncertainty.
- It does not establish profitability, robustness, family-wise significance, or
  production readiness.
- No result from this measurement may be described as profitable, robust, or
  production-ready merely because code runs or a point estimate is large.
- If data or computation are unavailable, the exact limitation is recorded and
  no value is fabricated or proxied.