# Pre-registration: family-wise max-t bootstrap across the six paired warm-minus-cold differences

**Date:** 2027-01-01 (written before any measurement for this pre-registration)
**Status:** PRE-REGISTERED. This document contains no measured result values.
**Companion analysis:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
**Source measurement:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_PERIODS.json`
**Paired measurement (per-protocol, unadjusted):** `skills/quantitative-backtesting/WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`
**Measurement script:** `skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_familywise_maxt.py`

## 1. Question

The six committed SMA-crossover walk-forward protocols each have a warm-minus-cold
full-sample Sharpe difference, and the paired bootstrap in
`WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json` reports a descriptive 95% percentile
interval for each difference separately. Those intervals have **no multiplicity
adjustment**, and the six protocols share data, parameters, and overlapping test
periods. This pre-registration asks: after a max-t family-wise adjustment across
the six protocols, is the global null that all six differences are zero rejected
at the 5% level, and if so, which protocols are distinguishable from zero?

The question is descriptive and multiplicity-adjusted uncertainty-only. It is
not a test that warmup helps or hurts, not a test of the early window, and not a
profitability or production-readiness claim. This pre-registration does not
assert either outcome in advance.

## 2. Data and sample

- Data: committed `skills/quantitative-backtesting/assets/example_data/real_market_data`
  AAPL/MSFT/GOOGL triple panel, priced with `book`.
- Strategy/parameters: `sma_crossover` fast 20 / slow 50, one combination.
- Costs: commission 0.0002, slippage 0.0001 (0.0003 per unit target-weight
  turnover), as in the source and paired measurements.
- Protocols: the same six `(train_months, test_months, step_months)` combinations
  in `WARMUP_SMA_CROSSOVER_PERIODS.json`: 24/12/12, 36/12/12, 18/12/12,
  30/12/12, 12/12/12, 12/6/6.
- Modes: cold (`panel_warmup=False`) and warm (`panel_warmup=True`), rebuilt exactly
  as in the paired measurement, offline, committed fixtures only.
- No new data, no look-ahead, no parameter search, no default or pin changes.

For each protocol and each test period, the cold and warm test returns have the
same dates and lengths. The protocol full sample is the concatenation of the
per-period test returns in period order, including leading exact-zero bars; the
warm full series must equal the source decomposition's `full_returns`. The
paired difference statistic and the paired bootstrap scheme are exactly those of
`PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md`: same fixed annualization
factor (252 from the original warm pooled full-sample index), 2% annual cash
rate, same within-period circular block indices applied to cold and warm, periods
fixed in order, blocks never crossing period boundaries, and leading zeros
retained. The per-protocol point difference is
`D_k = Sharpe(warm full) - Sharpe(cold full)` with the same formula and `ann`.

## 3. Statistic and family-wise adjustment

Let `D_b^(k)`, `b = 1..B`, be the paired bootstrap difference draws for protocol
`k` at the primary block length `L = 12`, and let `D_k` be the point difference.
Let

```
SE_k = sample standard deviation (ddof=1) of {D_b^(k)}
```

**Centered max-t (simultaneous intervals).** For each draw,

```
t_b^(k)   = (D_b^(k) - D_k) / SE_k
T_b       = max_k |t_b^(k)|
c         = 95th percentile of {T_b}
```

The simultaneous 95% interval for protocol `k` is

```
[D_k - c * SE_k, D_k + c * SE_k]
```

`c` is a single critical value shared by all six protocols, so the intervals
have an approximate joint 95% coverage under the bootstrap approximation.

**Null max-t (adjusted p-values).** The paired bootstrap draws are centered at
the observed difference, so the null max-t uses the centered draws

```
E_b^(k)   = D_b^(k) - D_k
T_b^0     = max_k |E_b^(k)| / SE_k
T_obs     = max_k |D_k| / SE_k
p_global  = (1 + #{b : T_b^0 >= T_obs}) / (B + 1)
p_k       = (1 + #{b : T_b^0 >= |D_k| / SE_k}) / (B + 1)
```

Using raw `D_b^(k)` would center the null distribution at the observed
difference and would not test the global null; the centered form is used here.
The null max-t distribution is the same centered distribution used for the
simultaneous critical value `c`, so `c` and the adjusted p-values share one null
distribution. `p_k` is a single-step max-t adjusted p-value for protocol `k`;
the global p is `min_k p_k`, which equals the directly computed `p_global` up to
Monte Carlo tie handling. A protocol is called distinguishable at the family-wise
5% level when `p_k < 0.05` and its simultaneous interval excludes zero.

**Sensitivity block lengths.** The same max-t construction is repeated for
`L = 1, 6, 24` and reported as sensitivity. The 12-bar intervals remain the
primary decision; a sensitivity result cannot override the primary.

**Degenerate rule.** If any protocol has `SE_k` zero or non-finite, or fewer than
half of its `B` difference draws are finite with non-zero variance, that protocol
is `INSUFFICIENT_DATA`. For the joint max-t construction, any protocol with
fewer than the full `B` finite draws also makes the block `INSUFFICIENT_DATA`,
because the six streams must share draw index `b`. If any protocol is
`INSUFFICIENT_DATA`, the overall family-wise result is `INSUFFICIENT_DATA` and
no global p is reported. The measurement does not substitute another block length
or method for a degenerate primary.

## 4. Bootstrap scheme and joint construction

The per-protocol paired bootstrap is the pre-registered two-level, within-period
paired circular moving-block bootstrap from the paired pre-registration: `B =
10,000`, seed `20270101` (PCG64), one generator per protocol/block-length
computation, 95% two-sided percentiles, no bias correction, no studentization in
the per-protocol percentile intervals. The new measurement reuses that exact
per-protocol scheme and regenerates the same `D_b^(k)` draws; a guard must show
the regenerated per-protocol point differences and 12-bar percentile intervals
equal the committed paired artifact.

For the family-wise statistic, the six protocols' draws are aligned by draw
index `b` (the same `b` indexes each protocol's stream). This makes the max
statistic a function of a joint vector of six draws. The six per-protocol RNG
streams are independent: the protocols are not resampled jointly from a common
panel, and cross-protocol dependence from shared data, parameters, and
overlapping test periods is not modeled. The max-t critical value and adjusted
p-values are therefore a descriptive multiplicity adjustment under the
bootstrap approximation, not a guaranteed exact family-wise coverage statement.
This limitation is explicit and is not repaired by relabeling the result.

RNG order is fixed: for each protocol in the committed order and each block
length in `1, 6, 12, 24`, one `numpy.random.default_rng(20270101)` stream drives
only that protocol/block-length computation. The family-wise statistics are
computed after the per-protocol draws are generated and do not consume random
numbers.

## 5. Decision rule (pre-registered)

Primary block length is **12 bars**.

- Compute `p_global` and the six `p_k` from the null max-t distribution.
- If any protocol is `INSUFFICIENT_DATA`, the overall result is
  `INSUFFICIENT_DATA`.
- Else if `p_global < 0.05`: `FAMILY_WISE_DISTINGUISHABLE`. Report the protocols
  with `p_k < 0.05` and simultaneous intervals excluding zero as the
  distinguishable subset. Report `p_global` and every `p_k` with their Monte Carlo
  resolution `1/(B+1)`.
- Else (`p_global >= 0.05`): `INCONCLUSIVE`. This is not evidence that every
  difference is zero; it means the family-wise data do not resolve any difference
  from zero at this adjustment level.
- Sensitivity block lengths `1, 6, 24` use the same rule and are reported as
  sensitivity only. They cannot override the 12-bar primary decision.

There is no post-hoc choice of block length, seed, statistic, or threshold after
seeing results. The committed per-protocol paired artifact is not modified; this
is an additive family-wise layer.

## 6. Non-goals and limitations

- Does not attribute any difference to warmup versus the cold-start artifact,
  exposure differences, or the walk-forward-selected parameter path.
- Does not test the early-window difference or either Sharpe alone.
- Does not redo parameter/model selection or represent selection uncertainty.
- Does not account for regime shifts, non-stationarity beyond preserved
  within-period blocks, data revisions, or cross-protocol dependence (the six
  per-protocol streams are independent by construction).
- The max-t adjustment is a bootstrap approximation; it does not guarantee exact
  family-wise coverage under the true dependence among protocols.
- Does not establish profitability, robustness, family-wise significance in any
  stronger sense than the pre-registered max-t test, or production readiness.
- No default, threshold, pin, fixture, grid, CLI default, or committed verdict is
  changed.

## 7. Reproduction and falsification

From the repository root:

```bash
python3 skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_familywise_maxt.py
```

This writes
`skills/quantitative-backtesting/WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json`.
The committed JSON must equal a fresh build. The expected runtime is on the order
of tens of seconds for the six protocols across four block lengths; exact runtime
is not part of the pre-registered result.

A harness error, non-reproducibility (committed JSON != fresh build), or a
degenerate primary is a failed measurement; report it and stop that line rather
than silently changing the method, seed, or block length.

Falsification / outcome boundaries:

- The claim "the family-wise data resolve at least one warm-minus-cold difference
  from zero" is supported only if `p_global < 0.05` and at least one `p_k < 0.05`
  with a simultaneous interval excluding zero.
- The claim "the family-wise data resolve no difference from zero" is **not**
  established by `p_global >= 0.05`; that outcome is `INCONCLUSIVE`, not a
  proven null.
- No result here may be described as profitable, robust, or production-ready.

## 8. Files

- Pre-registration: this document.
- Measurement: `scripts/measure_sma_warmup_paired_familywise_maxt.py`.
- Artifact: `WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json`.
- Guard: `tests/test_sma_warmup_paired_familywise_maxt.py`, pinning the committed
  JSON to a fresh build, the per-protocol reconciliation with the paired artifact,
  the max-t formulas and decision rule, the independence limitation, and
  negative controls for tampered bounds/p-values/hashes.