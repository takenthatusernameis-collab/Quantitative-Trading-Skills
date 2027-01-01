# Pre-registration: block-bootstrap confidence intervals for the SMA-warmup early-window Sharpe

**Date:** 2027-01-01 (written before any measurement for this pre-registration)
**Status:** PRE-REGISTERED. This document contains no measured result values.
**Companion analysis:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
**Source measurement:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_PERIODS.json`
**Measurement script:** `skills/quantitative-backtesting/scripts/measure_sma_warmup_bootstrap_ci.py`

## 1. Question

For each of the six committed SMA-crossover walk-forward protocols, is the
early-window Sharpe (the bars the cold path leaves flat, taken from the warm
path) statistically distinguishable from zero, and how uncertain is the
full-sample warm Sharpe? This quantifies the statistical-uncertainty limitation
documented in analysis section 6, where the early windows are only 96-479 bars
and the per-protocol early/full differences are not individually significant.

The question is descriptive and uncertainty-only. It is not a test that
warmup helps or hurts, not a test of the cold-vs-warm difference, and not a
profitability or production-readiness claim.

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

### Early and full samples

For each protocol and each test period, let `W_i` be the number of leading
exact-zero returns in the corresponding **cold** period, as in the source
decomposition. The warm period's early segment is its first `W_i` test returns;
its full segment is all of its test returns. The protocol-level early sample
is the concatenation of the per-period early segments in period order; the
full sample is the concatenation of the per-period full segments in period
order. Zero-return and flat bars are retained; nothing is dropped or winsorized.

The split is definitional and uses the cold path only to locate the artifact
boundary `W_i`; it does not use the warm outcome to choose `W_i`.

## 3. Statistic

For a return vector `r` with annualization factor `ann` taken from the original
pooled `DatetimeIndex`, the statistic is the annualized Sharpe with a 2% annual
cash rate:

```
excess = r - 0.02 / ann
Sharpe = mean(excess) / std(excess, ddof=1) * sqrt(ann)
```

This is the same formula used by `_period_sharpe` in the source measurement.
The bootstrap uses the **same fixed `ann`** computed once from the original
pooled index; it does not re-infer a frequency from resampled or synthetic
indices. A sample with zero or non-finite excess standard deviation is
reported as degenerate (no interval), never as a finite interval.

## 4. Bootstrap scheme

**Two-level, within-period circular moving block bootstrap.** The unit of
resampling is a test period, but periods are not resampled. Within each
period, a circular block bootstrap resample of that period's segment is drawn;
the per-period blocks are then concatenated in the original period order to
form one pooled resample of the same total length. This preserves (a) within-
period serial dependence, (b) the period boundaries, and (c) the pooled
early/full construction used by the source measurement.

- Block length: **primary = 12 bars** (about one month of daily bars).
- Sensitivity block lengths: **1, 6, 12, 24** bars. `1` is the i.i.d. limit
  (no blocks); it is diagnostic, not the primary interval.
- For a period of length `n_i` and block length `L`, draw
  `ceil(n_i / L)` circular blocks of length `L` with start indices uniform on
  `0..n_i-1`, concatenate, and truncate to `n_i`.
- Resamples: `B = 10,000`, two-sided **95% percentile interval**
  (2.5th/97.5th percentiles), no bias correction, no studentization.
- RNG: `numpy.random.default_rng(20270101)` (PCG64), one generator per
  protocol/window/block-length computation, advanced only through the block
  draws described above. The seed and order are fixed so the artifact is
  reproducible.
- Degenerate rule: if fewer than half of the bootstrap Sharpe values are finite
  and non-zero-variance, report `INSUFFICIENT_DATA` with the finite count and
  do not substitute another block length or method for the primary decision.

Why not resample periods: each protocol has only 2-9 test periods, so
period-level resampling would be too coarse and would conflate period selection
with return volatility. Why not a single-series bootstrap over the pooled
concatenation: the concatenation contains artificial boundaries between test
windows, and a single-series block bootstrap could place blocks across those
boundaries. The two-level scheme avoids both problems and keeps the statistic
the same pooled early/full Sharpe.

## 5. Decision rule (pre-registered)

Primary interval is the **12-bar block** interval for each window and protocol.

- If the 95% interval excludes 0 (`lower > 0` or `upper < 0`):
  `DISTINGUISHABLE_FROM_FLAT (descriptive)`.
- If the interval includes 0: `INCONCLUSIVE`. This is not evidence that the
  Sharpe is zero; it means the data are insufficient to distinguish it from
  zero at this interval level.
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

## 6. Non-goals and limitations

- Conditional on the walk-forward-selected parameter path and the realized
  test periods. The bootstrap does not redo parameter selection, model
  selection, or the cold/warm split, and it does not represent parameter-
  or model-selection uncertainty.
- Does not account for regime shifts, non-stationarity beyond preserved
  within-period blocks, data revisions, or multiple testing across the six
  protocols.
- Does not establish profitability, robustness, statistical significance in a
  family-wise sense, or production readiness.
- The early sample includes zero-return/flat bars and is not a clean
  return-only sample; the result is specific to the pre-registered early
  definition.
- No default, threshold, pin, fixture, grid, CLI default, or committed verdict
  is changed. This is an additive measurement artifact.

## 7. Reproduction

From the repository root:

```bash
python3 skills/quantitative-backtesting/scripts/measure_sma_warmup_bootstrap_ci.py
```

This writes `skills/quantitative-backtesting/WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json`.
The committed JSON must equal a fresh build. Expected runtime is on the order
of tens of seconds for the 12 walk-forward cells plus the bootstrap; the exact
runtime is not part of the pre-registered result. The guard test rebuilds the
artifact and compares it to the committed JSON.

## 8. What would count as a failed or falsifying result

- A bootstrap harness error, degenerate interval, or non-reproducibility
  (committed JSON != fresh build) is a failed measurement; report it and stop
  that line rather than silently changing the method or seed.
- The early-window result is falsified as "the negative early Sharpe is a
  sampling artifact that the data clearly resolve" only if the 12-bar interval
  excludes 0 with a consistent sign across block lengths. Conversely, the
  claim that the early Sharpe is "clearly negative" is not supported if the
  primary interval includes 0. This pre-registration does not assert either
  outcome in advance.
- No result here may be described as profitable, robust, or production-ready.