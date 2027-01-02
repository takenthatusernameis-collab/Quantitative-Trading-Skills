# Pre-registration: family-wise max-t bootstrap across the six tail-window warm-minus-cold differences

**Date:** 2027-01-02 (written before any measurement for this pre-registration)
**Status:** PRE-REGISTERED. This document contains no measured result values.
**Companion analysis:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
**Source measurement:** `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_PERIODS.json`
**Paired measurement (per-protocol, unadjusted):** `skills/quantitative-backtesting/WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json`
**Measurement script:** `skills/quantitative-backtesting/scripts/measure_sma_warmup_paired_familywise_maxt_tail_window.py`

## 1. Question

The six committed SMA-crossover walk-forward protocols each have a warm-minus-cold
tail-window Sharpe difference, where the tail window is the bars after the first
`W_i` bars of each test period and `W_i` is the committed count of leading exact
zeros in that period's cold test returns. The paired bootstrap in
`WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json` reports a descriptive 95% percentile
interval for each difference separately, with no multiplicity adjustment. One
protocol is `DISTINGUISHABLE_FROM_ZERO` at the per-protocol 5% level; the other
five are `INCONCLUSIVE`. The six protocols share data, parameters, and overlapping
test periods.

This pre-registration asks: after a max-t family-wise adjustment across the six
tail-window differences, is the global null that all six differences are zero
rejected at the 5% level, and does the one per-protocol distinguishable result
survive the family-wise adjustment?

The question is descriptive and multiplicity-adjusted uncertainty-only. It is not
a test that warmup helps or hurts, not a test of the early window, and not a
profitability or production-readiness claim. This pre-registration does not
assert either outcome in advance. In particular, it does not assume that the
per-protocol distinguishable result is a false positive or a true effect.

## 2. Data and sample

- Data: committed `skills/quantitative-backtesting/assets/example_data/real_market_data`
  AAPL/MSFT/GOOGL triple panel, priced with `book`.
- Strategy/parameters: `sma_crossover` fast 20 / slow 50, one combination.
- Costs: commission 0.0002, slippage 0.0001 (0.0003 per unit target-weight
  turnover), as in the source and tail-window measurements.
- Protocols: the same six `(train_months, test_months, step_months)` combinations
  in `WARMUP_SMA_CROSSOVER_PERIODS.json`: 24/12/12, 36/12/12, 18/12/12,
  30/12/12, 12/12/12, 12/6/6.
- Modes: cold (`panel_warmup=False`) and warm (`panel_warmup=True`), rebuilt exactly
  as in the tail-window measurement, offline, committed fixtures only.
- Window: for each test period, the tail slice starts after the first `W_i` bars,
  where `W_i` is the committed count of leading exact zeros in that period's cold
  test returns. The cold tail slice is the non-degenerate part of the same period.
  Periods keep their original order; the pooled tail is the concatenation of the
  per-period tail slices. No new data, no look-ahead, no parameter search, no
  default or pin changes.

For each protocol and each test period, the cold and warm tail slices have the same
dates and lengths. The protocol tail sample is the concatenation of the per-period
tail slices in period order. The warm tail pooled series must equal the tail-window
measurement's `tail` metric block for that protocol. The paired difference statistic
and the paired bootstrap scheme are exactly those of
`PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW.md`: same fixed annualization factor
(252), 2% annual cash rate, same within-period circular block indices applied to
cold and warm, periods fixed in order, blocks never crossing period boundaries,
and leading zeros excluded from the tail slice by construction. The per-protocol
point difference is
`D_k = Sharpe(warm tail) - Sharpe(cold tail)` with the same formula and `ann`.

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
5% level when `p_k < 0.05` and its simultaneous interval excludes zero. The
global test rejects when `p_global < 0.05`.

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
paired circular moving-block bootstrap from the tail-window pre-registration:
`B = 10,000`, seed `20270101` (PCG64), one generator per protocol/block-length
computation, 95% two-sided percentiles, no bias correction, no studentization in
the per-protocol percentile intervals. The new measurement reuses that exact
per-protocol scheme and regenerates the same `D_b^(k)` draws; a guard must show
the regenerated per-protocol point differences, 12-bar standard errors, and
unadjusted percentile intervals match the committed tail-window JSON.

The joint construction aligns the six per-protocol bootstrap streams by draw
index `b`, using one independent generator stream per protocol/block-length
computation in committed protocol order and block-length order. Cross-protocol
dependence is not modeled: the protocols share data, parameters, and overlapping
test periods, but they are not resampled jointly from a common panel. The max-t
critical value and adjusted p-values are therefore a descriptive multiplicity
adjustment under the bootstrap approximation, not a guaranteed exact family-wise
coverage statement.

## 5. Decision rule and reporting

- Primary block length `L = 12`. The family-wise classification is
  `FAMILY_WISE_DISTINGUISHABLE` when `global_adjusted_p < 0.05`; otherwise
  `INCONCLUSIVE`. Per-protocol classification is `FAMILY_WISE_DISTINGUISHABLE`
  when `p_k < 0.05` and the simultaneous interval excludes zero; otherwise
  `INCONCLUSIVE` (or `INSUFFICIENT_DATA` under the degenerate rule).
- The `L = 1/6/24` results are sensitivity only and cannot override the primary.
- The committed per-protocol descriptive percentile intervals and the
  `WARMUP_SMA_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.json` classifications remain
  reported for comparison; they are unadjusted and are not overridden by this
  analysis.
- No default, threshold, pin, fixture, grid, CLI default, or committed verdict is
  changed. This is an additive measurement artifact.

## 6. Non-goals

- Does not flip `panel_warmup` or change any default, threshold, pin, fixture,
  grid, or verdict.
- Does not test the early-window difference or either Sharpe alone in the paired
  sense; it uses the already-defined tail slices.
- Does not attribute the tail difference to warmup versus the cold-start artifact,
  exposure differences, or the walk-forward-selected parameter path.
- Does not redo parameter/model selection or represent selection uncertainty.
- Does not model cross-protocol dependence; the six per-protocol bootstrap streams
  are independent and aligned by draw index.
- Does not establish profitability, robustness, exact family-wise coverage, or
  production readiness.
- The warm-only companion and the full-sample analysis are not pooled with or
  used to upgrade this tail-window family-wise result.