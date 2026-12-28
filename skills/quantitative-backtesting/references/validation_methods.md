# Validation Methods

This document describes the validation methodologies provided by
`scripts/walk_forward.py` for assessing strategy robustness.

## Walk-Forward Analysis

`walk_forward_analysis` splits the data into rolling training and testing
windows:

- **Training window**: Used to select optimal parameters via grid search.
- **Testing window**: Used to evaluate the selected parameters out-of-sample.

### Parameters

| Parameter       | Default | Description                                       |
| --------------- | ------- | ------------------------------------------------- |
| `train_months`  | 12      | Length of the training window in months           |
| `test_months`   | 3       | Length of the testing window in months            |
| `step_months`   | 3       | How far the window advances between iterations    |

### Algorithm

1. Start with `train_end = start_date + train_months`.
2. Define `test_start = train_end`, `test_end = test_start + test_months`.
3. For each parameter combination in `param_grid`, compute the Sharpe ratio
   on the training set.
4. Select the parameters with the highest training Sharpe.
5. Apply those parameters to the test window and record out-of-sample
   returns.
6. Advance `train_end` and `test_start` by `step_months` and repeat.

### Output

The result dictionary contains:

- `periods`: Per-period details including train/test boundaries, selected
  parameters, and test returns.
- `best_params_per_period`: List of optimal parameters for each period.
- `oos_returns`: Concatenated out-of-sample returns across all periods.
- `summary`: Aggregate metrics (total return, Sharpe, volatility, win rate).
  - `total_oos_return`: Compound OOS return across periods. `None` when no
    period produced a position (distinct from `0.0`, which means positions
    were taken but compounded to zero).
  - `periods_with_position`: Number of periods that produced an out-of-sample
    return (at least one parameter set took a position in that period).
  - `no_selection_diagnosis`: Why no period could select a parameter, when
    that happened (`{cause, message, details}`). Absent when at least one
    period selected a parameter. See "When No Parameter Can Be Selected".
  - `capacity` / `capacity_trend`: Market-impact capacity for the whole
    sample and the distribution of the per-period capacity readings inside
    it. `capacity` is a point-in-time reading (the last bar's ADV);
    `capacity_trend` carries `min_capacity` / `median_capacity` /
    `max_capacity` and the degradation ratios, so a liquidity squeeze inside
    the sample stays visible. `None` when impact is disabled or ADV is not
    estimable.
  - `oos_min_capacity`: The worst capacity seen in any out-of-sample period
    (the liquidity level that actually bound the strategy in the regimes it
    was traded in). `None` when no period produced a capacity trend.
  - `capacity_book` / `capacity_book_trend`: The capacity implied by the
    strategy's own trade sizes (the equity level at which one of its
    rebalances reaches the impact threshold) and the distribution of the
    per-period readings, reported in the `book` pricing mode next to the
    basket-based numbers above; `None` in the `net-exposure` mode. Each
    period also carries its own `period["capacity_book"]`.
  - `oos_min_capacity_book`: The worst book-based capacity seen in any
    out-of-sample period. `None` when no period produced a book capacity.
  - `book_diagnostic`: The panel book diagnostic aggregated over the
    out-of-sample periods: the per-asset book the strategy actually held
    (gross book, book net exposure vs the priced net exposure, book turnover
    vs the turnover the cost model charges) and the return gap between the
    engine's net-exposure pricing and the book P&L. Measurement only -- no
    return, cost, impact or capacity number changes. `None` for a single
    asset or a strategy that does not expose a book. Each period also carries
    its own `period["book_diagnostic"]`. See `cost_models.md`, "Panel book
    diagnostic (measurement only)".
  - The `impact_*` keys of the same diagnostic: the market-impact
    participation measurement (the impact the run charged, the impact the
    names that traded would have paid, the difference between them, the
    dollar-consistent notional-weighted cost and the participation ratio).
    All `None` when impact is disabled. See `cost_models.md`, "Market-impact
    participation (measurement only)".
  - `panel_pricing`: The pricing convention that produced the reported
    out-of-sample P&L: `"net-exposure"` (the default) or `"book"`. A panel
    return is not interpretable without it. In `book` mode the *costs* are
    charged on the book too (gross turnover, short legs, gross exposure,
    per-asset market impact), so the out-of-sample record is a costed book
    record. See `cost_models.md`, "Panel pricing modes (`--panel-pricing`)".
  - `benchmark_total_return`: Buy-and-hold benchmark return over this
    strategy's *realized* out-of-sample index (inner-joined to the priced
    records). Correct for the paired alpha/beta/Deflated Alpha alignment,
    but measured over a different window for every strategy class (lookback,
    warmup and NaN drops differ), so it is **not comparable across classes**.
  - `benchmark_total_return_common_window` (+ `benchmark_common_window_start`
    / `benchmark_common_window_end` / `benchmark_common_window_n`): The same
    benchmark return compounded over the *intended* out-of-sample calendar
    (union of test windows; see "Benchmark total return: paired vs
    common-window" below). Identical for every strategy run on the same
    windows, so it is the number to compare across classes. With 2+
    benchmarks it is reported per benchmark under
    `benchmark_total_return_common_window_per_benchmark` instead. Absent
    when no benchmark is given. Measurement only: no paired number changes.
    In `out_of_sample_validation`'s final-test reporting the
    single-benchmark keys sit in `test_performance` next to the paired
    stats (mirrored to the summary and `test_benchmark`, which carry the
    paired stats the same way), and the list branch carries the
    per-benchmark list in the summary next to `benchmark_metrics`.

### Benchmark total return: paired vs common-window

`_compute_benchmark_returns` inner-joins the benchmark return series to
each strategy's realized OOS index. That pairing is required for
alpha/beta/DSR (paired observations), but it makes the headline
`benchmark_total_return` a per-strategy-window number: a strategy whose
indicator warmup consumes the first 30 bars of every test window reports
the benchmark over a strictly shorter, later window than an always-long
strategy on the same windows. Cross-class comparisons of that headline
number (e.g. carry vs VRP benchmark returns in the falsification chain)
therefore partly compare windows, not benchmarks.

The walk-forward, CPCV and out-of-sample-validation summaries
consequently also carry a common-window
diagnostic, `_common_window_benchmark_diagnostic` in `walk_forward.py`:

- **Window**: the intended OOS calendar, `_intended_oos_index(periods)` --
  the union of every generated period's `test_data` index. The windows are
  generated before parameter selection, so this calendar is independent of
  any strategy's signals, flat bars or NaN drops. Two strategies run with
  the same `train_months`/`test_months`/`step_months` on the same data
  share it exactly. For `out_of_sample_validation`'s final test there is a
  single window: the intended calendar is that held-out test window's
  `test_data.index`, fixed by the chronological split before the selected
  strategy runs on it, so two strategies on identical splits share it
  exactly.
- **Series**: the benchmark returns computed exactly as for the paired
  number (total-return vs price-only per `total_return_benchmark`,
  split-adjusted when a `splits` column is present), subset to the intended
  calendar, with the same expense-ratio and commission/slippage treatment
  as `_benchmark_stats` (periodic deduction, or one round trip otherwise).
- **Keys**: `benchmark_total_return_common_window`,
  `benchmark_common_window_start`, `benchmark_common_window_end`,
  `benchmark_common_window_n` (the bars actually compounded; a benchmark
  missing a date inside the intended calendar simply contributes no bar
  there). For multiple benchmarks the same four fields per benchmark are
  reported under `benchmark_total_return_common_window_per_benchmark`.
- **Scope**: the aggregate `walk_forward_analysis` and `cpcv_analysis`
  summaries (for CPCV the intended calendar is the union of the folds'
  `test_data` indices), and `out_of_sample_validation`'s final-test
  benchmark reporting (single-benchmark keys in `test_performance`, next
  to the paired stats; the list branch's per-benchmark list in the summary
  next to `benchmark_metrics`). Per-period / per-fold benchmark stats
  remain paired.

Reading rules: compare `benchmark_total_return_common_window` **across**
strategies (same calendar, same benchmark series); keep using the paired
`benchmark_total_return` (and alpha/beta/DSR) **within** a strategy. Do
not subtract a strategy's realized-window `total_oos_return` from the
common-window benchmark return and call it alpha -- the windows still
differ; that subtraction is what the paired alpha already does correctly.
Neither number is a profitability claim. Guarded by
`tests/test_walk_forward_benchmark_common_window.py` (identical common
window for an immediate and a NaN-warmup-delayed strategy on the same
windows, paired total recomputed unchanged, cost-treatment parity with
`_benchmark_stats`; the same identical/paired-unchanged/multi-benchmark
checks on the CPCV path and on the out-of-sample-validation final-test
path, where the common window recomputes exactly from the helper over
the held-out test window's index).

### Boundary-bar convention (splits audit, session 241)

Audit of the boundary-bar convention for a split-bearing benchmark
(zero `splits` column; a real split is orthogonal to the boundary
handling). Reproduced with the helpers directly:

- paired, split-bearing path: `_benchmark_stats_with_splits` with
  `benchmark_data` (the split-adjusted recomputation, inner-aligned to
  the strategy's realized index, `dropna()`-ing only a genuine leading
  NaN);
- paired, non-splits path: `_benchmark_stats` on the aligned benchmark
  returns;
- common window: `_common_window_benchmark_diagnostic` over the
  intended index.

On aligned inputs (realized index == intended calendar), the three
agree for both window positions, with a `close = 100 * 1.01^k` series:

| intended window | paired (both paths) | common | common `n` |
| --- | --- | --- | --- |
| bars `[0:40]` (starts at the series head) | `1.01^39 - 1 = 0.474123` | same | 39 |
| bars `[10:50]` | `1.01^40 - 1 = 0.488864` | same | 40 |

Both paths drop a bar only where the benchmark return is undefined
there: the first bar of the benchmark series, where `pct_change()` is
NaN (so a window that starts at the series head loses that bar in
both paths; a window starting later keeps all of its bars). The
paired number and the common window therefore coincide on aligned
inputs; there is no code-path boundary-bar asymmetry.

The session-239 reported divergence (paired `0.474123` with `n=39`
vs common `0.488864` with `n=40`) is reproduced only when the
intended calendar passed to the common diagnostic is offset one bar
from the realized record (e.g. realized bars `[0:40]` with intended
bars `[0:41]` or `[1:41]`): the paired keeps 39 bars
(`0.474123`) while the common covers 40 bars (`0.488864`). That is
an input mismatch (intended calendar vs realized record), not a
code-path asymmetry; the common window is defined over the intended
calendar by design and may extend beyond any single strategy's
realized record (e.g. delayed strategies whose NaN warmup shortens
the realized record).

Guarded by `tests/test_walk_forward_benchmark_common_window.py`
(`test_split_benchmark_aligned_paired_equals_common` pins
paired-splits == paired-non-splits == common on aligned inputs for
both window positions; `test_session_239_numbers_reproduced_by_intended_offset`
reproduces the 239 numbers via the intended/realized offset; and
`test_oos_split_benchmark_common_recomputes_from_helper` recomputes
the out-of-sample-validation final-test common window from the
helper over a split-bearing benchmark).

**Real-split extension (session 242).** The pin is extended to a
benchmark with an actual split: `close = 100 * 1.01^k` with a
2-for-1 split recorded at bar 20 (`splits=2.0`), aligned
intended/realized windows. Split adjustment divides pre-split closes
by 2 (the split-date close is taken as already post-split), so in
this synthetic construction the split-date gross return is 2.02
against 1.01 elsewhere, while the plain no-splits path ignores the
column and compounds the continuous geometric close:

| intended window | paired-splits == common | paired-plain == common-plain | common `n` |
| --- | --- | --- | --- |
| bars `[25:45]` (after the split) | `1.01^20 - 1 = 0.2201900399` | same | 20 |
| bars `[0:40]` (spanning the split) | `2 * 1.01^39 - 1 = 1.9482450170` | `1.01^39 - 1 = 0.4741225085` | 39 |

Pinned by `test_real_split_benchmark_aligned_paired_equals_common`
(parametrized over the two windows; also asserts the split/plain
totals differ for the spanning window and coincide after it).

**Aggregate-path real-split pin (session 243).** The same
construction is pinned through `out_of_sample_validation`
(`test_oos_real_split_benchmark_common_recomputes_from_helper`):
benchmark built on `data.index` explicitly (`close = 100 * 1.01^k`
over `_make_data()`'s 520 bars, `splits=2.0` at bar 421, interior to
the held-out test window at positions 416–519). The common-window
total in `test_performance` recomputes from the helper over the
intended test index at `2 * 1.01^104 - 1 = 4.6292802344` (`n=104`),
while the plain (no-`splits`) helper over the same intended index
gives `1.01^104 - 1 = 1.8146401172`. The paired
`benchmark_total_return` recomputes via `_compute_benchmark_returns`
+ `_benchmark_stats_with_splits(..., benchmark_data=bench)` over the
realized `test_returns` at `2 * 1.01^102 - 1 = 4.5183611748` (plain
paired: `1.01^102 - 1 = 1.7591805874`): the realized record (102 bars)
is shorter than the intended window (104 bars) because execution
warmup drops the first test bars, so paired != common here by
window length, not by any boundary asymmetry — both still carry the
split factor 2 because the realized record spans bar 421.

**Aggregate-path real-split pin for `walk_forward_analysis` (session 244).**
The same construction is pinned through `walk_forward_analysis`
(`test_wf_real_split_benchmark_common_recomputes_from_helper`):
benchmark built on `data.index` explicitly (`close = 100 * 1.01^k`
over `_make_data()`'s 520 bars, `splits=2.0` at bar position 359,
strictly interior to the walk-forward intended OOS union at
positions 261–456). The common-window total in `summary`
recomputes from the helper over the intended OOS union (n=196) at
`2 * 1.01^196 - 1 = 13.0610987110`, while the plain (no-`splits`)
helper over the same intended index gives `1.01^196 - 1 =
6.0305493555`. The paired `benchmark_total_return` recomputes via
`_compute_benchmark_returns` + `_benchmark_stats_with_splits(...,
benchmark_data=bench)` over the realized `oos_returns` (190 bars:
execution warmup drops the first bars) at `2 * 1.01^190 - 1 =
12.2461910431` (plain paired: `1.01^190 - 1 = 5.6230955216`), so
paired != common by window length, not by any boundary asymmetry.

**Aggregate-path real-split pin for `cpcv_analysis` (session 245).**
The same construction is pinned through `cpcv_analysis`
(`test_cpcv_real_split_benchmark_common_recomputes_from_helper`; note
CPCV's result key is `folds`, not `periods`): benchmark built on
`data.index` explicitly (`close = 100 * 1.01^k` over `_make_data()`'s
520 bars, `splits=2.0` at bar 234, the median position of the CPCV
intended OOS union and strictly interior to it). The intended union
is 260 dates at positions 0–467, non-contiguous (208 gaps across the
5 fold test groups). The common-window total in `summary` recomputes
from the helper over the intended union; the helper `n` is 259, not
260, because the series-head intended bar at position 0 is NaN-dropped
by `pct_change` (helper start is the second intended bar,
2019-01-02 — assert start/end/`n` against the helper's own fields,
not against the intended first bar blindly), giving
`2 * 1.01^259 - 1 = 25.3187831249`, while the plain (no-`splits`)
helper over the same intended index gives
`1.01^259 - 1 = 12.1593915624`. The paired
`benchmark_total_return` recomputes via `_compute_benchmark_returns`
+ `_benchmark_stats_with_splits(..., benchmark_data=bench)` over the
realized `oos_returns` (250 unique dates spanning bar 234) at
`2 * 1.01^250 - 1 = 23.0643115366` (plain paired:
`1.01^250 - 1 = 11.0321557683`), so paired != common by window length
(250 vs 259), not by any boundary asymmetry — both still carry the
split factor 2 because the realized record spans the split bar. With
the session-243 (out-of-sample) and session-244 (walk-forward) pins,
all three aggregate paths now carry a single-benchmark real-split
pin; the multi-benchmark list branch has common-window pins without
splits (all three paths) but no real-split pin yet.

**Aggregate-path real-split pin for the `walk_forward_analysis`
multi-benchmark list branch (session 246).** The same construction is
pinned through the list branch
(`test_wf_list_real_split_benchmark_common_recomputes_from_helper`):
benchmarks built on `data.index` explicitly (`close = 100 * 1.01^k`
over `_make_data()`'s 520 bars; the split benchmark has `splits=2.0`
at bar 359, the median position of the walk-forward intended OOS
union derived in-test after a first plain run, strictly interior to
positions 261–456; the second benchmark is the same close with no
`splits` column), run as `[bench_split, bench_plain]`. Each entry of
`summary["benchmark_total_return_common_window_per_benchmark"]`
recomputes from the helper over the intended union (`n=196` for both:
entry 0 `2 * 1.01^196 - 1 = 13.0610987110`, entry 1
`1.01^196 - 1 = 6.0305493555`, entries differ) and entry 0 equals the
single-benchmark WF run's common total. The paired totals in
`summary["benchmark_metrics"]` recompute over the realized
`oos_returns` (190 bars spanning bar 359) at `2 * 1.01^190 - 1 =
12.2461910431` (split path, `[0]`, equal to the single-run paired
total) and `1.01^190 - 1 = 5.6230955216` (plain path, `[1]`), so
paired != common by window length (190 vs 196), not by any
boundary-bar asymmetry. The list-branch real-split pins for
`cpcv_analysis` and `out_of_sample_validation` remain follow-ons.

**Aggregate-path real-split pin for the `cpcv_analysis`
multi-benchmark list branch (session 247).** The same construction is
pinned through the CPCV list branch
(`test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`):
benchmarks built on `data.index` explicitly (`close = 100 * 1.01^k`
over `_make_data()`'s 520 bars; the split benchmark has `splits=2.0`
at bar 234, the median position of the CPCV intended OOS union
derived in-test after a first plain run via `folds`, strictly
interior; the second benchmark is the same close with no `splits`
column), run as `[bench_split, bench_plain]`. Each entry of
`summary["benchmark_total_return_common_window_per_benchmark"]`
recomputes from the helper over the intended union (260 dates at
positions 0–467, non-contiguous; helper `n=259` for both entries
because the series-head intended bar at position 0 is NaN-dropped by
`pct_change` — assert start/end/`n` against the helper's own fields,
not against the intended first bar: entry 0
`2 * 1.01^259 - 1 = 25.3187831249`, entry 1
`1.01^259 - 1 = 12.1593915624`, entries differ) and entry 0 equals the
single-benchmark CPCV run's common total. The paired totals in
`summary["benchmark_metrics"]` recompute over the realized
`oos_returns` (250 bars spanning bar 234) at `2 * 1.01^250 - 1 =
23.0643115366` (split path, `[0]`, equal to the single-run paired
total) and `1.01^250 - 1 = 11.0321557683` (plain path, `[1]`), so
paired != common by window length (250 vs 259), not by any
boundary-bar asymmetry. The list-branch real-split pin for
`out_of_sample_validation` remains the follow-on.

## Parameter Optimization

`parameter_optimization` performs a simpler grid search over the full dataset
using `n_splits`-style evaluation. Results are sorted by Sharpe ratio
(descending) and include total return and period count.

### Flat parameter sets

Both `walk_forward_analysis` and `parameter_optimization` skip parameter
combinations that take no position. The shared check is the module-level
`signals_active` helper:

- In `walk_forward_analysis`, a combo is skipped when
  `signals_active(test_signals)` is `False` in the test window (e.g.
  `slow_period=200` on a ~64-day window leaves every rolling indicator NaN,
  so the strategy stays flat). Without this guard the grid search would
  silently select such a combo as "optimal" and report a flat (zero)
  out-of-sample return for every period.
- In `parameter_optimization`, a combo is skipped when
  `signals_active(signals)` is `False` across the full dataset (e.g.
  `fast_period == slow_period`, which produces a flat signal everywhere).

Skipped combos are excluded from the returned results; they are never ranked.

Under the `book` panel pricing mode the check is **book-aware**
(`_window_takes_position`): a market-neutral book has a flat net exposure but
a positive gross exposure, so it *is* a position and the combo is not skipped.
A strategy that exposes no book falls back to the scalar `signals_active`
test. See `cost_models.md`, "Panel pricing modes (`--panel-pricing`)".

The same guard is applied by the `run_backtest` CLI entry point
(`scripts/run_backtest.py`), which raises `ValueError` when a strategy
never takes a position instead of producing a meaningless zero-return
backtest with a degenerate Sharpe ratio. Under the `book` mode the guard
asks the book (gross exposure) instead of the scalar signal.

## Deflated Sharpe Ratio (Multiple-Testing Correction)

Grid searches over parameter combinations are a multiple-testing
problem: with enough configurations, luck alone produces an
attractive in-sample Sharpe ratio. `deflated_sharpe_ratio`
implements the Deflated Sharpe Ratio (DSR, Bailey & Lopez de
Prado, 2014) to correct a reported Sharpe for selection bias and
for the non-normality of returns.

### Formula

All Sharpe quantities are in per-period (non-annualized) units:

```
DSR = Phi( (SR_hat - SR*) * sqrt(T - 1)
           / sqrt(1 - gamma3 * SR_hat + ((gamma4 - 1) / 4) * SR_hat^2) )
```

- `SR_hat`: estimated per-period Sharpe of the strategy
- `T`: number of return observations
- `gamma3`, `gamma4`: return skewness and kurtosis (kurtosis is
  the raw fourth moment, not excess kurtosis)
- `Phi`: standard normal CDF
- `SR*`: expected maximum Sharpe ratio under the null of no skill

`SR*` is estimated from the cross-sectional dispersion of the trial
Sharpe ratios when those are available (`SR* = std(SR_trials) *
sqrt(2 * ln(N))`), and otherwise from the i.i.d.-normal null
approximation (`SR* = sqrt(2 * ln(N) / T)`). Both estimators are
conservative: they materially overstate the Sharpe attainable from
luck, so the correction errs against claiming skill.

### Interpretation

- The DSR is the probability that the strategy's true Sharpe ratio
  exceeds the best Sharpe expected from luck alone across `N`
  trials. It is reported together with `p_value = 1 - DSR`.
- DSR close to 1: the edge is unlikely to be selection bias.
- DSR below roughly 0.95 (p-value above roughly 0.05): the result
  is consistent with luck given the size of the search.
- The DSR corrects the reported Sharpe for the number of trials;
  it does not validate the out-of-sample economics of a strategy,
  and it is not evidence of profitability on its own.

### DSR Parity Invariant (Cross-Path Consistency)

The Deflated Sharpe Ratio is computed by four analysis paths that consume the
same grid and data — `walk_forward_analysis`, `cpcv_analysis`,
`out_of_sample_validation`, and `parameter_optimization` (the grid search
behind `monte-carlo --n-trials`). The **parity invariant** is that a strategy's
reported DSR p-value must not depend on which analysis path reported it.

**Counting basis** (the `n_trials` that drives the correction):

- `walk_forward_analysis` and `cpcv_analysis` (aggregate): `n_trials` is the
  number of **actually-evaluated, finite-Sharpe** configurations summed across
  all periods/folds — the cross-period sum, not the raw grid size. Combos
  filtered out by `signals_active` (flat strategies) are never counted.
- `out_of_sample_validation`: reconciled to the same evaluated-combo count as
  walk-forward on the same grid (it reuses the walk-forward selection on the
  train slice), and it now shares the pooled SR* estimator.
- `parameter_optimization` (per-combo DSR): uses the **full evaluated combo
  count** from a single grid traversal — not the cross-period sum. This is
  the basis `monte-carlo --n-trials` deflates the base backtest Sharpe by
  (effective count = `max(--n-trials, evaluated combos)`).

**SR* estimator parity for the aggregate paths.** When pooled trial Sharpes
are available, the OOS aggregate's expected-max-Sharpe `SR*` must match the
walk-forward / CPCV aggregate's `SR*` basis: all three derive `SR*` from the
cross-sectional dispersion of the same evaluated trial Sharpes
(`SR* = std(SR_trials) * sqrt(2 * ln(N))`). The i.i.d.-null fallback
(`SR* = sqrt(2 * ln(N) / T)`) would produce a different `SR*` and a far higher
p-value, so the pooled estimator is the recommended one for any aggregate DSR.

**Degenerate parity.** On exactly-constant (zero-variance) returns, every
path that reaches deflation emits the conservative degenerate dict
(`DSR = 0`, `p_value = 1`, `z_score = None`) with `n_trials` preserved —
including under cost sweeps, where varying borrow / funding / commission /
slippage must not move the counting basis off the degenerate DSR (the grid is
unchanged, so the multiple-testing counting basis cannot drift).

This invariant is an executable guard, not a documentation note: it is
asserted by `test_deflated_sharpe_parity_across_all_four_analysis_paths`,
`test_cost_sweep_dsr_parity_across_paths`,
`test_non_impact_sweep_dsr_parity_across_paths`, and
`test_degenerate_constant_return_dsr_consistency` in
`tests/test_walk_forward.py`. A regression that made one path deflate by a
different trial count or a different SR* estimator fails those tests even
while the artifact still looks well-formed.

### Usage

`parameter_optimization`, `walk_forward_analysis` and `cpcv_analysis`
accept `apply_deflation=True`:

- `parameter_optimization` adds a `deflated_sharpe` dict to every
  result row, computed with `n_trials` equal to the number of ranked
  configurations and `SR*` estimated from the cross-sectional
  dispersion of all trial Sharpes.
- `walk_forward_analysis` and `cpcv_analysis` add a per-period
  (per-fold) `deflated_sharpe` dict deflating that period's
  in-sample selection Sharpe by the configurations compared in that
  period, plus an aggregate `summary["deflated_sharpe"]` on the
  combined out-of-sample returns with `n_trials` equal to the total
  number of configurations evaluated across all periods/folds. The
  aggregate uses the pooled cross-period (cross-fold) trial Sharpes
  for the cross-sectional `SR*` estimator (the recommended estimator);
  the between-period variation inflates `SR*`, which is conservative.
  The i.i.d. null approximation is used only when no trial Sharpes
  are available.
- `overfitting_check` surfaces the aggregate DSR in its diagnostics
  when the walk-forward run computed one.
- The main backtest entry point `run_backtest.py` also reports the
  DSR when the number of development trials behind the backtest is
  supplied (`--n-trials`). `run_backtest` records `n_trials` in the
  results config and `calculate_metrics` deflates the final backtest
  Sharpe by it, adding a `deflated_sharpe` dict to the metrics (with
  `SR*` from the i.i.d. null approximation, since the individual trial
  Sharpes are not available to a single backtest). The report and tear
  sheet surface the dict; without `--n-trials` no `deflated_sharpe`
  key is emitted, so the output is backward compatible.
- The `monte-carlo` subcommand of `scripts/walk_forward.py` reports
  the DSR for the base backtest Sharpe when the number of development
  trials is supplied (`--n-trials`). The base backtest results are
  passed through `calculate_metrics` (mirroring `run_backtest`), so
  the deflation logic is shared. When a parameter grid was searched,
  the optimization runs internally and its ranked trial Sharpes are
  recorded in the config, so `SR*` uses the cross-sectional
  dispersion estimator (the recommended estimator) instead of the
  i.i.d. null approximation. The effective trial count is
  `max(--n-trials, number of grid combinations evaluated)`, so the
  internal search is never understated while additional development
  trials beyond the grid can still be reported. The DSR is printed
  and written to `monte_carlo_results.json` as a top-level
  `deflated_sharpe` key (with the effective `n_trials` recorded in
  the config); without `--n-trials` no key is emitted, so the output
  is backward compatible.

Example:

```python
results = parameter_optimization(
    data=data,
    strategy_factory=strategy_factory,
    param_grid={"fast_period": [10, 20], "slow_period": [30, 50]},
    apply_deflation=True,
)
top = results[0]
print(top["sharpe_ratio"], top["deflated_sharpe"]["deflated_sharpe_ratio"])
```

### CLI

Pass `--deflate` to the `walk-forward`, `optimize` and `cpcv`
subcommands of `scripts/walk_forward.py`. The flag is recorded in
the saved summary JSON under `config.deflate` and the DSR is printed
alongside the OOS Sharpe.

```bash
python3 scripts/walk_forward.py optimize \
    --data data.csv \
    --strategy sma_crossover \
    --param-grid '{"fast_period": [10, 20], "slow_period": [30, 50]}' \
    --deflate
```

For a single backtest, pass `--n-trials` to `scripts/run_backtest.py`
with the number of parameter configurations considered during
development. The final backtest Sharpe is deflated by that many
trials and the DSR is printed, written to `metrics.json`, and
rendered in `report.txt` and `tear_sheet.html`.

```bash
python3 scripts/run_backtest.py \
    --data data.csv \
    --strategy sma_crossover \
    --params '{"fast_period": 10, "slow_period": 30}' \
    --n-trials 50
```

### Degenerate and edge cases

A strategy that takes active positions on a perfectly flat test window
(e.g. a cross-sectional momentum strategy ranking assets whose prices are
identical) produces out-of-sample returns with **zero variance**. This is a
degenerate case, not a reason to skip the multiple-testing correction.

`deflated_sharpe_ratio` handles it explicitly: when `returns.std() == 0` it
sets `z = -inf`, yielding the conservative dict

```python
{
    "deflated_sharpe_ratio": 0.0,
    "p_value": 1.0,
    "sharpe_ratio": 0.0,
    "expected_max_sharpe": <expected max under the null>,
    "z_score": None,
    "n_trials": ...,
    "n_observations": ...,
    "skewness": 0.0,
    "kurtosis": 3.0,
}
```

This is emitted consistently by every entry point that accepts an
`n_trials` / `apply_deflation` argument:

- `run_backtest --n-trials N`
- `monte-carlo --n-trials N`
- `walk_forward_analysis(apply_deflation=True)` (aggregate DSR)
- `cpcv_analysis(apply_deflation=True)` (aggregate DSR)
- `parameter_optimization(apply_deflation=True)` (per-combo DSR;
  see the ranking distinction below)

A previous guard (`oos_returns.std() > 0`) on the walk-forward and CPCV
aggregate paths silently **omitted** the `deflated_sharpe` key on constant
OOS returns, which was inconsistent with `run_backtest` and `monte-carlo`
and would have made downstream consumers (tear sheets, reports, CI checks
for the key) behave differently for degenerate data. The guard is now
`len(oos_returns) > 1` only; the degenerate dict is always emitted when
deflation is requested and there are at least two observations.

When no configuration takes an active position in any test window (all
combinations are filtered out by `signals_active`), the OOS return series is
empty. In that case no Sharpe or DSR can be computed and the key is omitted
from the summary — this is a genuine "no signal" outcome, not a degenerate
one, and is distinct from the zero-variance case above.

### Per-period and per-fold DSR on degenerate windows

The per-period (walk-forward) and per-fold (CPCV) DSRs are
**in-sample** deflations: each is computed on the period's
*training* returns — the in-sample Sharpe of the configuration
the grid search selected for that period — not on the test-window
returns. Two consequences:

- Constant *test* windows (a strategy that takes active positions
  on a flat test window) leave the per-period DSR **non-degenerate**:
  the training returns retain variance, so the per-period DSR carries
  a finite `z_score` rather than the degenerate dict above. Only the
  *aggregate* DSR on the combined OOS returns takes the degenerate
  dict.
- A flat *training* window leaves every configuration's in-sample
  Sharpe undefined (zero variance), so no configuration is selected:
  the period is skipped entirely (`best_params` is `None`, no
  `deflated_sharpe` key, no out-of-sample contribution). This is a
  genuine "no signal" outcome, distinct from the degenerate dict —
  there is no in-sample Sharpe to deflate.

`parameter_optimization(apply_deflation=True)` deflates each
*ranked* combination's own return series, and its Sharpe rule
defines the per-combo Sharpe as 0 when `returns.std() == 0`
(`walk_forward.py:352`). A zero-variance combo is therefore
**ranked** (at Sharpe 0) rather than skipped: every ranked combo
carries the degenerate dict above (`z_score = None`, DSR = 0,
p-value = 1) because its return series has zero variance. This is
distinct from the walk-forward/CPCV grid search, where a
zero-variance *training* series yields sharpe = -inf, so no
configuration is selected and the period is skipped — and from the
aggregate DSR, which emits a single degenerate dict on the combined
OOS returns.

The `monte-carlo` subcommand accepts the same `--n-trials` flag. It
first runs the parameter optimization implied by `--param-grid` to
select the base parameters, then deflates the base backtest Sharpe
before running the simulations. The effective trial count is
`max(--n-trials, number of grid combinations evaluated)`: the
internal search is always fully accounted for, and `--n-trials` can
still report additional development trials beyond the grid. The
optimization record's trial Sharpes are used for `SR*`. The DSR is
printed and saved to `monte_carlo_results.json`.

```bash
python3 scripts/walk_forward.py monte-carlo \
    --data data.csv \
    --strategy sma_crossover \
    --param-grid '{"fast_period": [10, 20], "slow_period": [30, 50]}' \
    --n-simulations 2000 \
    --n-trials 50
```

## Family-Wise Reality Check (White 2000 / Hansen 2005)

`utils.reality_check_test` is a family-level multiple-testing control for
comparing several strategies against a common benchmark. It is a third,
distinct control alongside the Deflated Sharpe Ratio (selection bias within
one grid) and the Benjamini-Hochberg FDR correction (the benchmark family).

Given per-period performance `f_{t,k} = r_{t,k} - b_t` for `K` strategies, it
tests:

```
H0: max_k E[f_{t,k}] <= 0        H1: max_k E[f_{t,k}] > 0
```

i.e. whether the *best* strategy in the family beats the benchmark by more than
luck. The statistic is the largest (optionally studentized) mean across the
family, and its null distribution is obtained by a **stationary block
bootstrap** (Politis-Romano) that resamples the *same* time indices for every
strategy, preserving the cross-sectional dependence of the family.

```python
from utils import reality_check_test

res = reality_check_test(
    performance,          # shape (T,) or (T, K); one column per strategy
    benchmark=bench,      # optional (T,) benchmark return
    n_bootstrap=2000,
    seed=0,               # reproducible
)
# res["p_value"] <= 0.05 rejects H0: the best strategy beats the benchmark.
```

Notes and limits:

- `studentize=True` (default) scales each mean by its Newey-West HAC standard
  error; `studentize=False` gives White's raw Reality Check statistic.
- The bootstrap is seeded for reproducibility and drops rows with any
  non-finite value (listwise), keeping the strategies aligned.
- Rejecting H0 says the best strategy beats the benchmark by more than luck; it
  does **not** by itself identify which strategy does so. That stepdown is
  available separately via `utils.romano_wolf_stepdown` (below).
- The test needs the per-period return *series* of every family member, not
  just their Sharpe ratios. It is also usable standalone. As an additive,
  opt-in, `walk_forward_analysis(..., family_returns=<DataFrame>, family_stepdown=True)`
  runs both controls on the supplied family matrix and records the result under
  `summary["family_reality_check"]` / `summary["family_stepdown"]`. The matrix is
  reindexed to the walk-forward OOS dates; the default (`family_returns=None`)
  leaves the summary byte-for-byte unchanged, and an unusable matrix is reported
  under `summary["family_reality_check_error"]` rather than raising. From the
  `walk-forward` CLI, pass `--family-returns <csv>` (first column a date index,
  one column per strategy), optionally `--family-stepdown`, `--family-seed`, and
  `--family-bootstrap`; the results are persisted in `walk_forward_summary.json`
  under the same `summary` keys, and omitting the flags leaves the summary
  unchanged.

- **The family matrix also carries a CSCV probability of backtest overfitting
  (`--family-pbo`).** The Reality Check and the Romano-Wolf stepdown ask whether
  the *best* strategy in the family beats the benchmark by more than luck; the
  CSCV PBO asks the complementary question -- how often does the configuration
  that wins in-sample rank at or below the out-of-sample median? Passing
  `--family-pbo` (together with `--family-returns`) runs `pbo_cscv` on the same
  OOS-aligned family matrix and records the reading under
  `summary["family_pbo"]`: `pbo`, `is_overfit`, `mean_oos_rank`, `n_trials`,
  `n_observations`, `n_splits`, `n_partitions`, `n_partitions_evaluated`,
  `n_logits` and `strategy_names`. `--family-pbo-splits` sets the even number of
  contiguous CSCV blocks `S` (>= 4, default 8). It is opt-in: without
  `--family-pbo` no `family_pbo` key is added, and an unusable matrix (too few
  rows, non-numeric) is reported under `summary["family_pbo_error"]` with
  `family_pbo` set to `null` rather than raising, so the diagnostic can never
  break the run. Like the other family controls it is a measurement: it changes
  no walk-forward return, cost, impact or capacity number, and a low PBO is a
  statement about the selection procedure generalizing, not a profitability
  claim. The `walk-forward` CLI prints it as a "Family CSCV probability of
  backtest overfitting" block and persists it in `walk_forward_summary.json`.
  Guarded by `tests/test_walk_forward.py`
  (`test_walk_forward_analysis_family_pbo_opt_in`,
  `test_walk_forward_analysis_family_pbo_defaults_off`,
  `test_walk_forward_analysis_family_pbo_too_short_records_error`,
  `test_print_family_pbo_surfaces_reading_and_caveat`).

### Romano-Wolf Stepdown (Romano & Wolf 2005)

`utils.romano_wolf_stepdown` extends the Reality Check to identify *which*
strategies drive a family-wise rejection while still controlling the
family-wise error rate (FWER). Strategies are ordered by their (optionally
studentized) statistic and tested sequentially; at each step the best
*remaining* strategy is tested against the largest bootstrap statistic over
the surviving set. Once a step fails to reject, testing stops, so rejections
form a prefix of the ordering.

```python
from utils import romano_wolf_stepdown

res = romano_wolf_stepdown(
    performance,          # shape (T,) or (T, K)
    benchmark=bench,      # optional (T,) benchmark return
    n_bootstrap=2000,
    seed=0,               # reproducible
)
# res["ordered_indices"] lists strategies best-first (original column index).
# res["adjusted_p_values"] are running-max FWER-adjusted p-values; res["rejected"]
# is a prefix of the ordering, so res["n_rejected"] strategies are identified.
# res["ci_lower"] / res["ci_upper"] give per-strategy *marginal* percentile
# confidence limits for the mean excess performance (aligned to the ordering).
# res["simultaneous_ci_lower"] / res["simultaneous_ci_upper"] give FWER-adjusted
# max-t simultaneous limits at 1 - alpha (aligned to the ordering).
```

Notes and limits:

- With `K=1` the procedure reduces exactly to `reality_check_test` (same
  statistic and p-value).
- Adjusted p-values are the running maximum of the stepdown p-values, so they
  are non-decreasing and rejections form a prefix of `ordered_indices`.
- The same seeded stationary bootstrap resamples are reused across strategies
  and steps, preserving serial and cross-sectional dependence.
- Rejection identifies the leading strategies as better than the benchmark; it
  is still a family-wise control, not a per-strategy effect-size estimate.
- `ci_lower` / `ci_upper` are *marginal* percentile bootstrap intervals for each
  strategy's mean excess performance, at `ci_level` (default 0.95). They
  quantify effect-size uncertainty per strategy but are **not** adjusted for
  multiplicity; use `adjusted_p_values` / `rejected` for the FWER-controlled
  decision. The intervals reuse the same bootstrap resamples as the test.
- `simultaneous_ci_lower` / `simultaneous_ci_upper` are the FWER-adjusted
  counterpart: a max-t band built from the same bootstrap resamples at
  `simultaneous_ci_level = 1 - alpha` (default 0.95). The critical value is
  the `1 - alpha` quantile of the maximum absolute studentized bootstrap
  statistic across the family, so the band covers every strategy's mean
  simultaneously with probability `1 - alpha` asymptotically (short samples or
  highly persistent returns can undercover; treat the band as approximate).
  It widens with the family size and is always at least as wide as the marginal
  interval for a given strategy under symmetric bootstrap distributions.
  `ci_level` controls only the marginal intervals; `alpha` controls both the
  stepdown decision and the simultaneous band coverage.

## Probability of Backtest Overfitting (CSCV / PBO)

`walk_forward.pbo_cscv` implements the Bailey, Borwein, López de Prado & Zhu
(2017) probability of backtest overfitting via combinatorially symmetric
cross-validation. It answers a question the Deflated Sharpe Ratio does not:
*given a search over N configurations, how often does the in-sample winner
rank at or below the out-of-sample median?*

```python
from walk_forward import pbo_cscv
# returns: (T, N) DataFrame, one column per candidate configuration
result = pbo_cscv(returns, n_splits=16, metric="sharpe")
# result["pbo"]           -> share of partitions where the IS winner is <= OOS median
# result["mean_oos_rank"] -> mean relative OOS rank of the IS winner (1=worst, N=best)
```

Algorithm:

1. Split the T return rows into `S` contiguous equal-length blocks
   (`S = n_splits`, even, ≥ 4). The remainder rows are discarded so every
   block is the same length.
2. For each of the `C(S, S/2)` ways of choosing half the blocks, rank all N
   configurations on the in-sample half by `metric` (`"sharpe"` per-period
   mean/std, or `"mean"`), and select the best.
3. Compute the selected configuration's out-of-sample relative rank
   `omega = rank / (N + 1)` (ties get the average rank) and
   `lambda = log(omega / (1 - omega))`.
4. `PBO = mean(lambda <= 0)`; `is_overfit` is `PBO > 0.5`.

Interpretation and limits:

- `PBO` near 0 means the selection procedure generalizes on this panel;
  `PBO` near 0.5 is what independent noise produces (the IS winner is random);
  `PBO` near 1 means the IS winner is systematically the OOS loser.
- PBO is a **diagnostic of the search**, not evidence of profitability. It does
  not report the sign or size of any out-of-sample edge, and a low PBO on a
  short or regime-homogeneous panel does not transfer to other markets.
- The estimate depends on `S` and block length; report both and check that the
  reading is stable across a couple of `n_splits` values rather than quoting a
  single number.
- Constant-return columns have no defined Sharpe and are excluded from ranking
  (a partition with no evaluable in-sample winner is omitted and reflected in
  `n_partitions_evaluated`).

## Out-of-Sample Validation Framework

`out_of_sample_validation` implements a three-phase validation framework
that prevents data leakage between parameter selection and final
evaluation:

1. **TRAIN**: Walk-forward analysis or CPCV on the training portion to
   select optimal parameters.
2. **VALIDATE**: Evaluate the selected parameters on the validation
   portion (confirmation).
3. **TEST**: Final evaluation on the held-out test set, which has never
   been used in any optimization or selection step.

### The split fractions and the parameter-selection method (`--validation-method`)

The framework carves the sample into three chronological splits and selects the
final parameters on the training split with one of two methods:

| Flag | Default | Meaning |
| --- | --- | --- |
| `--train-frac` | 0.6 | Fraction of the sample used as the training split |
| `--val-frac` | 0.2 | Fraction used as the validation split |
| `--test-frac` | 0.2 | Fraction held out as the final test split |
| `--validation-method` | `walk_forward` | Method used to select parameters on the training split: `walk_forward` or `cpcv` |

The three fractions must sum to 1.0 (within `1e-9`; a mismatch raises
`ValueError`), and the splits are verified pairwise disjoint and chronologically
ordered before any phase runs (see "Strict Train/Validation/Test Separation"
below). The held-out test split is never used in any selection or confirmation
step regardless of the method.

`--validation-method` chooses what runs *inside* the training split:

- `walk_forward` (default) runs `walk_forward_analysis` on the training split
  with the `--wf-train-months` / `--wf-test-months` / `--wf-step-months` window
  (resolved against the training split as described below);
- `cpcv` runs `cpcv_analysis` on the training split with the
  `--cpcv-n-splits`, `--cpcv-test-size`, `--cpcv-purge-size` and
  `--cpcv-embargo-size` settings.

The choice is recorded in the artifact under `summary["validation_method"]`, and
the selection-criterion, no-selection and partial-selection diagnoses all name
the flags the chosen method's own subcommand accepts. The shipped default
(`walk_forward`, 0.6/0.2/0.2) is unchanged; the `cpcv` method is exercised by
`tests/test_out_of_sample_window.py` (including the `--validation-method cpcv`
CLI path) and
`tests/test_out_of_sample_cpcv_time_series_momentum_real_triple_aapl_msft_googl.py`.

### The Walk-Forward Window Inside the Training Split

The validation phase of `out_of_sample_validation` runs **inside** the
training split, so the walk-forward window has to fit the training split: a
single period needs `train_months + test_months` of calendar span before it
can exist at all.

When the requested window does not fit, the validation phase produces
**zero** periods, no parameter can be selected, and the run aborts with
"No valid parameters selected from validation phase" — a message that hides
the real cause. The default window (12 + 3 months) does not fit the
one-year training split the CLI carves out of the shipped
`assets/example_data/sample_ohlcv.csv`, which is exactly how that path
failed.

The window is therefore resolved against the training split before the
validation phase runs (`_resolve_walk_forward_window`):

- a requested window that fits is used **unchanged** — the runs that already
  worked keep their methodology and their numbers;
- a requested window that does not fit is shortened **on the training side
  only**, to the largest value that still yields at least one period. The
  out-of-sample test window of the validation phase (`test_months`) and the
  validation / test splits of the out-of-sample framework are never touched,
  so the out-of-sample guarantee is unaffected;
- a training split too short for *any* window is reported, not guessed.

The resolution is a methodology choice, so it is never implicit: it is
printed by the CLI ("Walk-forward window adapted to the training split"),
and recorded in the result artifact under `summary["walk_forward_window"]`:

| Key | Meaning |
| --- | ------- |
| `requested` | The window the caller asked for |
| `effective` | The window the validation phase actually ran with |
| `adapted` | Whether the training window had to be shortened |
| `train_span_months` | Calendar span of the training split |
| `requested_periods` / `effective_periods` | Periods each window yields |
| `reason` | Why the window was adapted (or why it could not be) |

### When No Parameter Can Be Selected

"No valid parameters selected from validation phase" is a symptom, not a
diagnosis. The two usual causes need completely different remedies, so the
cause is reported explicitly (`summary["no_selection_diagnosis"]`, with a
`cause`, a human-readable `message` and a structured `details` dict):

| `cause` | Meaning | Remedy |
| ------- | ------- | ------ |
| `no_validation_windows` | The validation phase produced no out-of-sample window at all (the walk-forward window does not fit the training split) | Give the training split more history, or shorten `--wf-train-months` / `--wf-test-months` |
| `no_position_in_validation_window` | Windows were built, but every grid combination stayed flat over them (the indicator warm-up is longer than the window) | Shorten the indicator lookbacks in the grid, lengthen the test window, or raise the test-size fraction / lower the number of splits |

**Every path that can end up selecting nothing now reports it**, with the
same vocabulary and the same artifact key, so one reader handles all of them:

| Path | Recorded in | Notes |
| ---- | ----------- | ----- |
| `out-of-sample` | `summary["no_selection_diagnosis"]` (the failure summary) | The validation phase runs inside the training split |
| `cpcv` (standalone) | `summary["no_selection_diagnosis"]` | The whole sample is the data the selection ran on |
| `walk-forward` (standalone) | `summary["no_selection_diagnosis"]` | The whole sample is the data the selection ran on |

The diagnosis is recorded **only** when no period / fold selected a parameter
at all; a run that selected something carries no diagnosis. It is a
measurement: it changes no return, cost, impact, capacity or selection
number.

The CLI prints the diagnosis next to the fold / period count
(`No parameter could be selected: <message>`), so the console and the
artifact carry the same string.

#### When Only Some Windows Select a Parameter

"2 of 5 folds selected" is not a finding on its own. It is compatible with
"the other three folds were too short to trade" (a design problem) and with
"the strategy never triggers on 60% of the sample" (a finding about the
strategy), and the two call for completely different remedies. A run in
which **some** windows selected a parameter and others did not therefore
records its own diagnosis, under a separate key
(`summary["partial_selection_diagnosis"]`, the same
`{cause, message, details}` shape), and the categorical overfitting-risk
verdict keeps its value but gains an `overfitting_risk_reason` that states
how many windows it rests on.

The all-flat case is unchanged: it keeps using `summary["no_selection_diagnosis"]`,
and the partial key is only present when the run is in the partial state.

| Path | Recorded in | Notes |
| ---- | ----------- | ----- |
| `out-of-sample` | `summary["partial_selection_diagnosis"]` | The validation phase runs inside the training split, so the selected parameter was chosen from the windows that could select one |
| `cpcv` (standalone) | `summary["partial_selection_diagnosis"]` | The whole sample is the data the selection ran on |
| `walk-forward` (standalone) | `summary["partial_selection_diagnosis"]` | The whole sample is the data the selection ran on |

##### The cause is measured in the search, not inferred

A window that selected nothing looks the same from the outside whether the
strategy never traded in it or whether the training split made the ranking
impossible, and the two need opposite remedies. The grid search therefore
records a tally of what happened to every combination
(`selection_outcomes` on the period / fold record) and the diagnosis reports
the cause that tally attributes to each window:

| `cause` | Meaning | Remedy |
| ------- | ------- | ------ |
| `no_position_in_validation_window` | No combination took a position in the window, so the search had nothing to rank | Shorten the indicator lookbacks, lengthen the test window, or raise the test-size fraction / lower the number of splits — but only if the window is the short one (see below) |
| `no_estimable_training_sharpe` | Every combination took a position, but the training split produced a constant return series, so the in-sample Sharpe the selection ranks on is undefined | Give the training split more history (`--train-months` / `--n-splits`), or use a strategy that does not stay flat over it |
| `all_combinations_failed` | Every combination raised an error while it was evaluated | Check the values in the parameter grid |

`no_position_in_validation_window` is the vocabulary the "no parameter
could be selected" diagnosis already used. The other two are the causes
that diagnosis could not tell apart, because an empty result looks the
same for all three: a window in which nothing traded, a window whose
training split cannot be ranked, and a grid whose combinations all fail.

##### The per-window breakdown

`details["flat_windows"]` carries one record per flat window:

| Key | Meaning |
| --- | ------- |
| `window` / `fold` | The index of the flat fold / period |
| `cause` | The cause the search's tally attributes to the window |
| `reason` | `window_too_short`, `signal_never_triggered`, `training_sharpe_not_estimable` or `all_combinations_failed` |
| `bars` / `train_bars` | The length of the out-of-sample window and of its training split |
| `test_returns_bars` / `test_sharpe` | The empty out-of-sample record of the window (0 bars, no Sharpe) |
| `max_position_bars` | The most bars any combination could have held a position for in the window (0 when the strategy never traded in it) |
| `test_start` / `test_end` | The window's calendar boundaries |
| `outcome_tally` | How many combinations ended in each outcome |
| `text` | The one-line statement the CLI prints for this window |

`details["traded_windows"]` carries the same evidence for the windows the
verdict rests on, so the two can be read together.

##### "Too short" and "never triggered" are separated by a measurement

For a flat window whose cause is `no_position_in_validation_window`, the
diagnosis compares the window's length with the shortest window in which
the strategy did trade:

- the flat window is **shorter** than every traded window → the window
  length cannot be ruled out as the cause (`reason: window_too_short`);
- the flat window is **at least as long** as the shortest traded window →
  the length does not by itself explain the failure: the signal never
  triggered on it (`reason: signal_never_triggered`).

The comparison is a statement about the windows, not a claim about the
  strategy's warm-up, and it is bounded by what the run measured: the
  diagnosis also reports how many bars the strategy actually held a position
  in the windows that did trade
  (`details["min_traded_position_bars"]`), because a verdict measured on
  windows in which the strategy held a position for a single bar is a
  different statement from one measured on windows it traded throughout.

  #### How much evidence the verdict rests on

  "The strategy held a position for a single bar" is the sharper form of the
  same question, and it is not visible in any number the artifact already
  reports. The aggregate out-of-sample Sharpe and the parameter stability
  ratio are computed over the *returns* of the windows that selected a
  parameter, so they say nothing about how much of those windows the
  strategy actually traded in: a "low" overfitting-risk rating earned on two
  windows that each held a position for one bar out of twenty reads as a
  finding about the strategy when it is mostly a finding about the windows.

  When a run is in the partial state it records `summary[
  "thin_evidence_warning"]` -- a measurement, so it changes no number -- with
  a per-window breakdown of the windows the verdict rests on in which the
  strategy held a position for at most 20% of the **executable** bars. The
  fraction is of executable bars, not raw window bars, so it is stable across
  the two warmup conventions: the walk-forward path drops two leading bars
  from every window before the strategy can act on them, so a 20-bar window
  has 18 executable bars and a position held for one bar is 1/18 of them.

  | Key | Meaning |
  | --- | ------- |
  | `message` | The one-line statement the CLI prints |
  | `details.n_windows_with_selected_params` | How many windows the verdict rests on |
  | `details.n_thin_windows` | How many of those were thin |
  | `details.warmup_bars` | The warmup bars subtracted from each window |
  | `details.threshold` | The fraction at or below which a window is thin (0.2) |
  | `details.thin_windows` | One record per thin window |

  Each thin-window record carries the window's index, its length, its
  executable length, the bars it held a position, the fraction of executable
  bars that represents, the out-of-sample Sharpe of the selected combo in it,
  and the window's calendar boundaries -- the same evidence the
  `traded_windows` breakdown already carries, plus the fraction.

  A run in which every window the verdict rests on traded in at least that
  fraction of its executable bars carries no warning, and a run in which
  nothing was selected at all carries none either (that is the
  `no_selection_diagnosis`, which already says why). The CLI prints the
  warning next to the verdict, and the artifact carries the same message.

  #### The remedy names the flags the path actually accepts

The same setting is spelled differently on the different subcommands, so the
remedy names the flags of the path that produced the failure:

| Path | Flags in the remedy |
| ---- | ------------------- |
| `cpcv` (standalone) | `--test-size`, `--n-splits` |
| `walk-forward` (standalone) | `--train-months`, `--test-months`, `--step-months` |
| `out-of-sample` (CPCV) | `--cpcv-test-size`, `--cpcv-n-splits` |
| `out-of-sample` (walk-forward) | `--wf-train-months`, `--wf-test-months`, `--wf-step-months` |

#### The CPCV test window is a fraction of each group

`--test-size` is the fraction of **each group** that becomes the test set, so
the effective out-of-sample fraction is

```
effective_oos_fraction = test_size / n_splits
```

not the fraction the flag name suggests. At the default `--test-size 0.1
--n-splits 10` the effective out-of-sample fraction is **1%**: on the shipped
`assets/example_data/sample_ohlcv.csv` (504 bars) every fold's test window
holds **5 bars**, which is shorter than the indicator warm-up, so no
combination can take a position and no parameter can be selected. The
diagnosis states the effective fraction and the window length, so this is
never left to be guessed.

### The Overfitting-Risk Verdict When Nothing Could Be Selected

The risk classification is derived from the *parameter stability*, which
exists only when a parameter was selected in at least one period / fold. When
nothing could be selected there is no stability to classify, so the verdict
is **not applicable**, not "low" and not "high":

- CPCV: `summary["overfitting_risk"]` is `null` and
  `summary["overfitting_risk_reason"]` says why;
- walk-forward: `diagnostics["overfitting_risk"]` is `null` and
  `diagnostics["overfitting_risk_reason"]` says why;
- the CLI prints `Overfitting Risk: unknown` plus the reason, and the
  sensitivity-sweep tables print `unknown` in the risk column.

Before this change the two paths disagreed on the same state -- CPCV
reported `high` and walk-forward reported `low` for a run in which no
parameter could be selected -- which is a category error: a categorical
verdict on a run that could not trade reads as a finding about the strategy
when it is a fact about the window.

### Inert Parameter Grids

A grid key whose values all produce the **same** signals (and the same book)
on the data the path prices is inert: the "search" over it cannot change any
result, yet the artifact would still report it as a selected parameter. This
is a behavioural check, not a name check: it catches the common trap of a
grid over a parameter the strategy does not read (e.g. `lookback` for
`sma_crossover`, which reads `fast_period` and `slow_period`), and it does
not flag a parameter that is merely unused on one particular sample.

**Every analysis path detects it.** The measurement lives in
`_inert_param_grid_keys` and is reported by `_inert_grid_report`, which
returns the inert keys, the parameter names the strategy actually reads
(read from the strategy's own source, so the hint cannot drift away from the
implementation) and a human-readable message. The analysis functions only
*measure* — they never print and never change a return, cost, impact,
capacity or selection number — so the CLI decides where the warning appears
and the artifact and the console always say the same thing.

| Path | Recorded in | Scope of the measurement |
| ---- | ----------- | ------------------------ |
| `walk_forward_analysis` (`walk-forward`) | `summary["inert_grid_params"]`, `summary["inert_grid_message"]` | the full sample the path prices |
| `cpcv_analysis` (`cpcv`) | `summary["inert_grid_params"]`, `summary["inert_grid_message"]` | the full sample the path prices |
| `parameter_optimization` (`optimize`) | `parameter_optimization_inert_grid.json` (next to the ranked list) | the full sample the path prices |
| `out_of_sample_validation` (`out-of-sample`) | `summary["inert_grid_params"]`, `summary["inert_grid_message"]` | the training split, which is where the selection happens |

The ranking artifact of the optimization path is a plain ranked list, so the
finding is written next to it as a separate record
(`parameter_optimization_inert_grid.json`: the inert keys, the message, the
parameter names the strategy reads, the grid, the strategy and the number of
ranked combinations). The cost-sweep artifacts carry the same information in
their rows (`inert_grid_params`).

**A warning, not an error.** An entirely inert grid does not abort the run:
the same grid may be non-inert on other data (a parameter can change the
behaviour only in a particular regime), and the measurement is a screen over
the data the path prices. Consistency across the four paths matters more
than strictness, and the out-of-sample path has always warned rather than
failed.

The measurement is a **screen over the data the path prices**, not a proof
about the strategy. What it compares is exhaustive over the combinations: a
key is reported as inert only when its values produce the same behaviour in
**every** combination of the other grid keys' values. Varying one key while
holding the others at their first value is not enough: a key whose effect
appears only in *combination* with a non-first value of another key (a
parameter the strategy reads only inside a branch, say) would be accused of
being inert while it is live, and a false accusation is worse than no
accusation because it teaches the reader to ignore the warning. The check
therefore compares each key across every combination of the other keys'
values, and a key that changes the behaviour in *one* of them is never
reported. Read the strategy's parameter names before trusting a selection:
the parameter names the strategy reads are reported next to the warning
(`strategy_parameters`), and they are read from the strategy's own source, so
they cannot drift away from the implementation.

**The bound.** The exhaustive comparison costs `len(values) x
product(len(other values))` behavioural fingerprints per key, which is
unbounded in the size of the grid, so at most
`_INERT_GRID_MAX_COMBINATIONS` (16) combinations of the other values are
evaluated per key. A grid that fits in the bound is checked exhaustively; a
grid that does not falls back to the first combination (the other keys held
at their first value) **and the finding says so** — the message reports that
the check was bounded and may have missed an interaction between
parameters. The bound can only weaken an *inert* verdict: a key that shows
a behavioural difference is live whatever the bound, because one difference
is proof of liveness, so a bounded check never accuses a live key.

### Strict Train/Validation/Test Separation

The framework depends on the held-out test set having **never** been
used in any parameter selection or confirmation step. That guarantee is
enforced as an executable invariant rather than a documentation note:

- `_split_train_val_test` calls `_verify_split_separation` on the three
  splits before returning. The check asserts that the train, validation
  and test index sets are pairwise disjoint and chronologically ordered
  (`train_end < val_start` and `val_end < test_start`). Any overlap or
  ordering violation raises `ValueError`.
- The check result is recorded in the returned
  `train_val_test_split` dictionary under the `separation_check` key,
  exposing `disjoint`, `chronological`, the three pairwise overlap
  counts, and the split sizes for audit.
- `_verify_split_separation` is also a standalone helper
  (`walk_forward._verify_split_separation`) with a `strict` flag: in
  non-strict mode it returns the diagnostic dict without raising, so the
  invariant can be reused and tested independently of the full pipeline.

This catches the class of defect where an inclusive boundary (e.g. an
`<=` slice or an overlapping rolling window) silently leaks future
information into the training or validation phase. A leak there would
produce an in-sample-optimistic result that is indistinguishable from a
genuine out-of-sample one, so the check is a correctness guard, not a
cosmetic one.

### Evaluation-Protocol Sensitivity (Window-Length Degrees of Freedom)

The train/test/step window lengths are an **analyst degree of freedom**, not a
property of the strategy. Picking among them after seeing results is protocol-
selection bias: a protocol that happens to flatter a strategy can always be
found, so a single-protocol OOS verdict is *conditional* on that protocol.

`tests/test_walk_forward_time_series_momentum_protocol_sensitivity_real_triple.py`
quantifies this for standalone time-series momentum on the committed
AAPL/MSFT/GOOGL fixtures. It pre-registers a fixed lookback grid
(`{126, 189, 252}` days), fixed costs (2 bps commission + 1 bps slippage), the
three falsification criteria (OOS Sharpe > 0, OOS total return > 0, Deflated
Sharpe p < 0.10), and four equally-valid 12-month-test protocols
(`(24,12,12)`, `(36,12,12)`, `(18,12,12)`, `(30,12,12)`; the framework rejects
`step_months < test_months`). What it records:

- **Sign flips.** Every symbol's OOS Sharpe changes sign across the four
  protocols (AAPL -0.39 -> +1.06, MSFT -0.41 -> +1.22, GOOGL -0.21 -> +0.10).
  The widely-quoted 24/12/12 `NOT SUPPORTED` verdict is therefore
  protocol-conditional, not a property of the signal alone.
- **One nominal pass out of twelve.** Exactly 1 of the 12 informative
  (symbol x protocol) cells passes all three criteria (MSFT at 30/12/12). The
  other 11 fail, and the 24/12/12 baseline fails for every symbol.
- **The lone pass is noise-consistent.** The within-protocol Deflated Sharpe
  corrects for the 3 lookback values only; a Bonferroni correction for the four
  protocols tried on MSFT pushes its p-value from 0.0696 to 0.278 (> 0.10), and
  the other MSFT protocols fail. It is isolated, not a robust edge.
- **Short windows are uninformative.** 6-month test windows are shorter than the
  189/252-day lookbacks, so the strategy is flat for almost the whole window
  (`periods_with_position <= 1`). Such cells must not be read as a
  `NOT SUPPORTED` verdict.

**Implication.** Neither a `SUPPORTED` nor a `NOT SUPPORTED` claim is warranted
from any single protocol on these fixtures. Any future claim must pre-register
its protocol(s) on data not used to select them, and report the full protocol
matrix rather than the most favourable cell. This study is a regression guard
against silently dropping that caveat.

### Per-Period / Per-Fold `test_sharpe` (Out-of-Sample Test Sharpe)

Every walk-forward period and CPCV fold whose grid search selected a combo now
carries a `test_sharpe` key: the **annualized out-of-sample Sharpe of the
selected combo on that period/fold's test window** (net of the same cost model
used in the grid search; risk-free 2% annual; `None` when the test window is
too short or degenerate). This is distinct from `best_sharpe`, which is the
**in-sample training Sharpe** the grid search ranked by.

`_select_parameters` uses `test_sharpe` for the `best_oos_sharpe` and
`best_avg_sharpe` criteria, and the OOS summary exposes
`selected_params_avg_test_sharpe` (mean OOS test Sharpe of the selected combo
across the periods/folds that chose it). Selection on `best_sharpe` would pick
the combo that overfit its training window — the selection bias this framework
exists to avoid — so `best_sharpe` is deliberately not used for selection.

### Selection Criteria (`--selection-criterion`)

`out_of_sample_validation` selects the final parameters from the validation
phase via `--selection-criterion`, one of `best_oos_sharpe` (default),
`most_stable`, or `best_avg_sharpe`. The choice matters because it determines
what the selection is optimizing:

- **`most_stable`** selects on **in-sample** behavior: the combo the grid
  search most often selected across periods/folds. This is a property of the
  optimizer, not of the test data, so it is the only criterion that legitimately
  reads in-sample information.
- **`best_oos_sharpe`** selects the period/fold with the best **out-of-sample**
  test Sharpe.
- **`best_avg_sharpe`** selects the combo with the best **average out-of-sample**
  test Sharpe across the periods/folds where it was chosen.

`best_oos_sharpe` and `best_avg_sharpe` read each period/fold's
**`test_sharpe`** key (the OOS test Sharpe of the combo selected in that
period/fold), **never `best_sharpe`**, which is the **in-sample training
Sharpe** the grid search ranked by. Selecting on `best_sharpe` would pick the
combo that overfit its training window — the exact selection bias the
out-of-sample framework exists to avoid. Each walk-forward period and CPCV
fold now carries `test_sharpe` (`None` on degenerate/empty test windows), and
the OOS summary carries `selected_params_avg_test_sharpe` (mean OOS test Sharpe
of the selected combo across the periods/folds that chose it).

## Overfitting Detection

`overfitting_check` analyzes walk-forward results to flag overfitting risk:

### Parameter Stability

For each parameter, compute:

```
stability_ratio = 1 - unique_values / total_periods
```

A high stability ratio (close to 1.0) means the same parameter value is
selected across most periods, suggesting robustness. A low ratio indicates
the optimizer is chasing noise.

### Risk Classification

| Average Stability | Risk Level |
| ----------------- | ---------- |
| >= 0.5            | low        |
| 0.3 to 0.5        | medium     |
| < 0.3             | high       |

When no period selected a parameter at all there is no stability to
classify: the verdict is `null` ("not applicable") with an
`overfitting_risk_reason`, not a categorical level. See "When No Parameter
Can Be Selected".

### Out-of-Sample Metrics

The diagnostics also include OOS Sharpe, total return, and volatility
computed on the concatenated out-of-sample returns.

## Monte Carlo Simulation

`monte_carlo_simulation` performs bootstrap resampling on strategy returns to
generate synthetic equity curves and compute the distribution of performance
metrics. This helps assess the statistical significance and robustness of
backtest results.

The function lives in the standalone `scripts/monte_carlo.py` module and is
re-exported from `scripts/walk_forward.py` for backward compatibility, so it
can be imported either way:

```python
from monte_carlo import monte_carlo_simulation
# or
from walk_forward import monte_carlo_simulation
```

### Parameters

| Parameter            | Default  | Description                                              |
| -------------------- | -------- | -------------------------------------------------------- |
| `base_returns`       | (required) | Series of strategy returns from a backtest              |
| `n_simulations`      | 2000     | Number of Monte Carlo paths to generate                  |
| `confidence_levels`  | [0.90, 0.95, 0.99] | Confidence levels for percentile bands           |
| `block_size`         | None     | Block size for stationary block bootstrap (preserves autocorrelation). None = simple i.i.d. resampling. |

### Algorithm

1. Take the base strategy returns from a backtest.
2. For each simulation, resample the returns with replacement (optionally using block bootstrap).
3. Construct a synthetic equity curve from the resampled returns.
4. Compute performance metrics (total return, Sharpe, max drawdown, etc.) for each path.
5. Aggregate the metric distributions and compute confidence intervals.

### Output

The result dictionary contains:

- `simulated_equity_curves`: List of equity curve Series for each simulation
- `metric_distributions`: Dict mapping metric name to array of simulated values
- `confidence_intervals`: Dict of metric -> {confidence_level: (lower, upper)}
- `probability_of_ruin`: Fraction of simulations where equity falls below 50% of initial capital
- `summary`: Mean, std, median, min, max for each metric
- `n_simulations`: Number of simulations run
- `base_observations`: Number of observations in base returns

### Usage Example

```python
# After running a backtest
from monte_carlo import monte_carlo_simulation

mc_results = monte_carlo_simulation(
    base_returns=backtest_returns,
    n_simulations=2000,
    confidence_levels=[0.90, 0.95, 0.99],
    block_size=5,  # Optional: preserve autocorrelation
)

# Check probability of ruin
print(f"Probability of 50% drawdown: {mc_results['probability_of_ruin']:.2%}")

# Check Sharpe ratio confidence interval
sharpe_ci = mc_results['confidence_intervals']['sharpe_ratio'][0.95]
print(f"95% CI for Sharpe: [{sharpe_ci[0]:.2f}, {sharpe_ci[1]:.2f}]")
```

### Interpretation

- **Narrow confidence intervals** indicate stable, robust performance.
- **Wide intervals** suggest the strategy's performance is highly sensitive to the specific sequence of returns.
- **Probability of ruin** quantifies tail risk: the chance of a catastrophic drawdown under resampled conditions.
- If the observed Sharpe ratio falls outside the 95% confidence interval of the Monte Carlo distribution, the result may be statistically unusual (either positively or negatively).

### Multiple-Testing Correction (CLI)

The `monte_carlo_simulation` function itself knows nothing about
how the base backtest was produced. The `monte-carlo` CLI
subcommand does: it selects the base parameters via the
`--param-grid` optimization, so the base Sharpe carries the
selection bias of that search. Pass `--n-trials` with the
number of development trials to deflate the base backtest
Sharpe; the DSR is printed, saved as a top-level
`deflated_sharpe` key in `monte_carlo_results.json`, and
computed with `SR*` from the cross-sectional dispersion of the
optimization record's trial Sharpes (or the i.i.d. null
approximation when no grid was searched). The effective trial
count is `max(--n-trials, number of grid combinations
evaluated)`, so the internal search is never understated.
Without `--n-trials` no `deflated_sharpe` key is emitted.

## Combinatorially Purged Cross-Validation (CPCV)

`cpcv_analysis` implements Combinatorially Purged Cross-Validation (CPCV) as
described in Lopez de Prado's *Advances in Financial Machine Learning*. CPCV
addresses look-ahead bias and multiple-testing issues by:

1. Splitting data into `n_splits` sequential groups
2. For each fold, using `n_splits-1` groups for training, 1 group for testing
3. Purging (removing) observations around the test set from training to prevent
   look-ahead bias (e.g., due to overlapping rolling windows)
4. Adding an embargo period after the test set to prevent contamination

### Parameters

| Parameter       | Default | Description                                       |
| --------------- | ------- | ------------------------------------------------- |
| `n_splits`      | 10      | Number of sequential groups to split data into    |
| `test_size`     | 0.1     | Fraction of each group to use as test set         |
| `purge_size`    | 0.0     | Fraction of observations to purge from training   |
| `embargo_size`  | 0.0     | Fraction of observations to embargo after test    |

### Algorithm

1. Split the data into `n_splits` sequential groups of equal size.
2. For each group `i` (0 to `n_splits-1`):
   a. Define test set as first `test_size` fraction of group `i`.
   b. Define training set as all other groups, with:
      - **Purge**: Remove `purge_size` observations before test set from
        preceding groups' training data.
      - **Embargo**: Remove `embargo_size` observations after test set from
        following groups' training data.
   c. Grid search over `param_grid` on training set, select best params by Sharpe.
   d. Evaluate best params on test set, record out-of-sample returns.
3. Aggregate results across all folds.

### Output

The result dictionary contains:

- `folds`: Per-fold details including train/test boundaries, selected
  parameters, and test returns.
- `best_params_per_fold`: List of optimal parameters for each fold.
- `oos_returns`: Concatenated out-of-sample returns across all folds.
- `summary`: Aggregate metrics (total return, Sharpe, volatility, win rate,
  parameter stability, overfitting risk).
  - `total_oos_return`: Compound OOS return across folds. `None` when no fold
    produced a position (distinct from `0.0`, which means positions were taken
    but compounded to zero).
  - `folds_with_position`: Number of folds that produced an out-of-sample
    return (at least one parameter set took a position in that fold).
  - `no_selection_diagnosis`: Why no fold could select a parameter, when
    that happened (`{cause, message, details}`). Absent when at least one
    fold selected a parameter. See "When No Parameter Can Be Selected".
  - `capacity` / `capacity_trend`: Market-impact capacity for the whole
    sample and the distribution of the per-period capacity readings inside
    it. `capacity` is a point-in-time reading (the last bar's ADV);
    `capacity_trend` carries `min_capacity` / `median_capacity` /
    `max_capacity` and the degradation ratios, so a liquidity squeeze inside
    the sample stays visible. `None` when impact is disabled or ADV is not
    estimable.
  - `oos_min_capacity`: The worst capacity seen in any out-of-sample fold.
    `None` when no fold produced a capacity trend.
  - `capacity_book` / `capacity_book_trend`: The capacity implied by the
    strategy's own trade sizes, reported in the `book` pricing mode next to
    the basket-based numbers above (see the walk-forward `summary` above).
    Each fold also carries its own `fold["capacity_book"]`.
  - `oos_min_capacity_book`: The worst book-based capacity seen in any
    out-of-sample fold. `None` when no fold produced a book capacity.
  - `book_diagnostic`: The panel book diagnostic aggregated over the
    out-of-sample folds (see the walk-forward `summary` above). Each fold
    also carries its own `fold["book_diagnostic"]`. `None` for a single asset
    or a strategy that does not expose a book.
  - `panel_pricing`: The pricing convention that produced the reported
    out-of-sample P&L: `"net-exposure"` (the default) or `"book"`. In `book`
    mode the costs are charged on the book as well. See `cost_models.md`,
    "Panel pricing modes (`--panel-pricing`)".
- `param_stability`: Per-parameter stability analysis with `unique_values`,
  `most_common`, and `stability_ratio`.

### Parameter Stability

For each parameter, compute:

```
stability_ratio = 1 - unique_values / total_folds
```

A high stability ratio (close to 1.0) means the same parameter value is
selected across most folds, suggesting robustness. A low ratio indicates
the optimizer is chasing noise.

### Overfitting Risk Classification

| Average Stability | Risk Level |
| ----------------- | ---------- |
| >= 0.5            | low        |
| 0.3 to 0.5        | medium     |
| < 0.3             | high       |

When no fold selected a parameter at all there is no stability to classify:
the verdict is `null` ("not applicable") with an
`overfitting_risk_reason`, not a categorical level. See "When No Parameter
Can Be Selected".

### The Warmup Bars of a Window

Every window (train or test) that the framework prices loses its first
**`latency + 2`** bars to the execution warmup, and the number of usable bars
is part of the reported result:

- the position series is `signal.shift(1 + latency)`, so it is undefined
  (`NaN`) on the first `1 + latency` bars of a window;
- the cost term is `positions.diff().abs() * (commission + slippage)`, and
  `positions.diff()` inherits that `NaN` on the bar after that as well.

All of those bars are therefore dropped from the return series. The drop is
*explicit* rather than emergent: `_calculate_strategy_returns` marks the first
`EXECUTION_WARMUP_BARS` (2) bars of the cost term as `NaN` explicitly, so the
warmup does not depend on `NaN` propagating through the cost model. On the
second bar the strategy is flat (its signal is still warming up), so the bar's
return would be `0.0` and it multiplies the compounded return by `1.0`. The
*return* is therefore insensitive to the warmup convention, while the *number
of usable bars* and the *training sample* are not.

Consequences to keep in mind when reproducing a number:

- a 25-bar test window contributes 23 usable bars;
- the training Sharpe that drives parameter selection is computed on a
  series that is missing that one flat bar, so it is not exactly the Sharpe
  of the strategy's own (longer) return series;
- the bar count is what pins the convention, not the compounded return.

The count above is the *execution* warmup only. A strategy's own indicator
warmup (a moving average needs `lookback - 1` bars before it produces a
value) removes further bars on top of it, which is why the recorded
`execution_warmup_bars` is a lower bound on the bars a window actually
loses.

### Recording the Warmup Convention

The warmup is part of the methodology, so every result artifact records it
instead of leaving it in a docstring. Two stable keys are reported:

| Key | Meaning |
| --- | ------- |
| `warmup_convention` | Which convention the run applied |
| `execution_warmup_bars` | How many leading bars of a window that convention makes non-tradable (before any indicator warmup) |

The two conventions are:

| Convention | Entry points | Bars dropped |
| ---------- | ------------ | ------------ |
| `walk_forward_drop_undefined` | `walk_forward.py` (walk-forward, CPCV, out-of-sample, Monte Carlo) | `latency + 2` |
| `run_backtest_open_first_executable` | `run_backtest.py` | 1 |

They differ by exactly one bar, and the difference is intentional:

- `walk_forward.py` keeps the lagged position `NaN`, so the bar on which the
  position is opened has an undefined turnover and is dropped;
- `run_backtest.py` zero-fills the lagged position instead, so the strategy
  opens on the first executable bar and charges the entry cost there. Only the
  single bar whose turnover is undefined is dropped.

The two series are identical on every bar where both are defined, and the
one-bar difference is pinned by the cross-path parity tests in
`tests/test_run_backtest.py`.

Where the metadata appears:

- `results["config"]["warmup_convention"]` and
  `results["config"]["execution_warmup_bars"]` for `run_backtest()`;
- `summary["warmup_convention"]` and `summary["execution_warmup_bars"]` for
  `walk_forward_analysis()`, `cpcv_analysis()` and
  `out_of_sample_validation()`;
- the same two keys in the `config` block of every CLI artifact
  (`walk_forward_summary.json`, `cpcv_summary.json`,
  `out_of_sample_summary.json`, `monte_carlo_results.json`);
- the CLI stdout, next to the panel pricing mode.

`utils.execution_warmup_metadata(convention, latency)` is the single
definition of the counts, and `tests/test_execution_warmup.py` checks that
the recorded number is the number of bars that are actually missing from the
reported series -- so the metadata cannot drift away from the behaviour it
describes.

### Reproducing the Pinned CPCV Number

`tests/test_cpcv.py` pins one reference configuration -- a 5-asset panel of
504 bars (seed 42), `cross_sectional_momentum`, `lookback` in {15, 20, 30},
`top_quantile` 0.4, `bottom_quantile` 0.2, 4 splits, `test_size` 0.2 -- and
asserts:

- `summary["total_oos_return"] == 0.005399536978800024` (within a relative
  tolerance of `1e-9`);
- the selected `lookback` per fold, `[20, 15, 15, 15]`;
- 92 usable out-of-sample bars (4 folds x 23).

The reference is not a magic constant: `test_cpcv_pinned_number_is_reproducible_from_first_principles`
re-derives the whole pipeline independently -- its own CPCV fold construction
(group-based, with the other groups as training data), its own cross-sectional
signal, its own lag-1 execution, its own `mean of per-asset returns` pricing,
its own cost term, its own warmup handling and its own product -- and
requires the framework to agree with it. The conventions it re-derives are
listed in the docstring of `_independent_cpcv_oos_return` in that file.

Two different kinds of comparison are used, and they are not interchangeable:

| Comparison | Kind | Check |
| ---------- | ---- | ----- |
| default run vs. explicit `panel_pricing="net-exposure"` | same process, same code path | exact equality (must be bit-identical) |
| framework vs. the independent re-implementation | same process, independent code | `rel_tol=1e-12` |
| framework vs. the recorded reference | cross-run / cross-environment | `rel_tol=1e-9` |

A cross-run value is never compared with exact `==`: the last bits of a
compounded float move with the numpy/pandas build (summation order, pairwise
reduction), so an exact comparison fails on a 1-ULP difference while saying
nothing about the methodology. The tolerances above are three to five orders
of magnitude below any methodology change: a different pricing convention, a
different warmup convention, a different cost model or a different parameter
selection moves the number by percent, not by `1e-14`.

The walk-forward path has one pinned reference of the same kind
(`tests/test_walk_forward.py`, `test_walk_forward_normal_run_keeps_current_numbers`):
`total_oos_return == 0.042594435108365136` (within `1e-9`), the selected
`lookback` per period `[20, 20, 20]`, and 189 usable out-of-sample bars
(3 test windows of 62, 63 and 64 bars -- the window lengths differ because
the test windows are calendar-aligned and therefore not the same number of
trading days).

### Usage Example

```python
from walk_forward import cpcv_analysis
from strategy_builder import build_strategy
import json

def strategy_factory(params):
    return build_strategy("sma_crossover", json.dumps(params))

results = cpcv_analysis(
    data=ohlcv_data,
    strategy_factory=strategy_factory,
    param_grid={"fast_period": [5, 10, 20], "slow_period": [15, 30, 50]},
    n_splits=10,
    test_size=0.1,
    purge_size=0.02,  # Purge ~2% of group size
    embargo_size=0.02,  # Embargo ~2% of group size
)

print(f"OOS Sharpe: {results['summary']['oos_sharpe']:.2f}")
print(f"Parameter Stability: {results['summary']['avg_param_stability']:.2f}")
print(f"Overfitting Risk: {results['summary']['overfitting_risk']}")  # None when nothing could be selected
# Why nothing could be selected (absent when a parameter was selected):
print(results['summary'].get("no_selection_diagnosis", {}).get("message", ""))
```

### CLI Usage

```bash
python3 scripts/walk_forward.py cpcv \
    --data data.csv \
    --strategy sma_crossover \
    --param-grid '{"fast_period": [5, 10], "slow_period": [15, 20]}' \
    --n-splits 10 \
    --test-size 0.1 \
    --purge-size 0.02 \
    --embargo-size 0.02 \
    --output results/
```

## Statistical Uncertainty and Robustness

### Confidence Intervals

Monte Carlo simulation computes confidence intervals for performance metrics by
resampling historical returns. For each simulation path, metrics (total return,
Sharpe ratio, maximum drawdown, etc.) are computed on the bootstrapped equity
curve. Percentiles of the resulting distributions form confidence intervals for
a given confidence level (e.g., 90%, 95%, 99%).

Key considerations:
- **Narrow confidence intervals** indicate that performance is stable across
  resampled return sequences and suggests greater robustness.
- **Wide confidence intervals** indicate sensitivity to the specific sequence of
  returns observed; performance may not generalize well.
- The reliability of confidence intervals depends on the number of observations
  in the base returns (`base_observations`) and the number of simulations
  (`n_simulations`).

### Probability of Ruin

The Monte Carlo results include `probability_of_ruin`, defined as the fraction
of simulated paths where the equity curve falls below 50% of initial capital
(0.5 normalized equity). This quantifies tail risk—the likelihood of a severe
capital drawdown under resampled market conditions. A higher probability of
ruin indicates greater downside risk, even if average metrics appear attractive.

### Parameter Stability Interpretation

Parameter stability, as reported by `overfitting_check` and `cpcv_analysis`, measures
how consistently the optimizer selects the same parameter values across different
periods or folds:

```
stability_ratio = 1 - unique_values / total_periods
```

Interpretation:
- **High stability (>= 0.5)**: The same parameter values are selected across
  most periods/folds, suggesting the optimal parameters are driven by a
  persistent signal rather than noise. This is consistent with a more robust
  strategy.
- **Medium stability (0.3 to 0.5)**: Some parameter variation across periods,
  indicating moderate robustness. Further out-of-sample testing is warranted.
- **Low stability (< 0.3)**: Parameters change frequently across periods/folds,
  suggesting the optimizer is overfitting to noise in each training window.
  This is a strong indicator of poor robustness and potential overfitting.

Parameter stability should be considered alongside out-of-sample performance
metrics (OOS Sharpe, total return, volatility) and multiple-testing corrections
(Deflated Sharpe Ratio) to form a complete picture of strategy robustness.

### Fill rate: decided convention

`--fill-rate` (and the `--fill-rates` sweep) is described in the CLI help as
a position-scale limit, and the implementation matches that description:

```
positions = signals.shift(1 + latency) * fill_rate
```

The convention, now pinned by `tests/test_run_backtest.py`
(`test_run_backtest_fill_rate_scales_position_elementwise`) and by the
existing per-entry-point fill-rate tests, is:

- **`fill_rate` scales the achieved position.** The held position on each
  bar is ``fill_rate * target_position``, so every position-change-based
  cost (commission, slippage, market impact) and every exposure-based cost
  (borrow, funding) scales linearly with `fill_rate`. The parameter default
  is `1.0` (full fill, backward compatible), and `fill_rate=1.0` is bitwise
  identical to no fill modeling.
- **It is a position-size (leverage) lever, not a partial-fill execution
  model.** A real partial fill would converge the held position toward the
  target (``position_t = position_{t-1} + fill_rate * (target_t -
  position_{t-1})``); this framework instead resets the held position to
  ``fill_rate * target`` every bar. The unfilled part of the target order is
  not charged anything: there is no shortfall, priority or spread cost for
  the unexecuted portion.
- **A `fill_rate` sweep is therefore a leverage (de-risking) sweep, not an
  execution-realism sweep.** Measured on a deterministic 5-asset panel
  (`cross_sectional_momentum`, `lookback` 20, 498 usable bars,
  `commission=0.0002`, `slippage=0.0001`, `impact_coefficient=0.5`):
  - the per-bar return series is exactly `fill_rate` times the full-fill
    series (ratio `0.500000` on every bar at `fill_rate=0.5`);
  - total return falls to `0.48x` at `fill_rate=0.5` (`+13.851138%` ->
    `+6.706919%`) and the Sharpe falls from `3.1864` to `1.7935` -- because
    the risk-free rate (2%/yr) is subtracted from the *scaled* return and is
    not scaled with it, so the Sharpe is **not** scale-invariant;
  - `estimate_capacity()` has no `fill_rate` argument, so the reported
    capacity is the capacity at full fill.

So a reader who sweeps `--fill-rates 0.5 0.75 1.0` to test "what if only
half of my orders fill" is in fact measuring a de-risked version of the
strategy, and must not read the result as evidence of execution robustness.

**Not taken in this session:** re-implementing `fill_rate` as a true
partial-fill model. That is a number-changing change (the pinned CPCV and
walk-forward numbers, the `test_output/` snapshot and the sweep artifacts
would all move) and must be reported as a methodology change with
before/after numbers, not as a bug fix. The parameter name stays
`fill_rate`; renaming it would change the CLI contract, the sweep artifact
keys and every test that references it, and is deliberately out of scope.

## Test Resolution (Minimum Detectable Effect)

A significance test on a small sample can fail for reasons that have nothing
to do with the hypothesis. With `T` observations, the threshold "deflated
p < 0.10" requires the effect to exceed a certain size; when that size is
implausible, the criterion is not discriminating between hypotheses -- it is
measuring the sample size. Reporting the **minimum detectable effect** (MDE)
next to the verdict makes that visible instead of leaving the reader to
assume that a failed test is evidence.

### The helpers

`walk_forward.minimum_detectable_sharpe(deflated_sharpe, returns, target_p_value=0.10)`
and `walk_forward.minimum_detectable_alpha(deflated_alpha, returns, target_p_value=0.10)`
invert the Deflated Sharpe Ratio and the Deflated Alpha Ratio. They return the
smallest annualized Sharpe / annualized alpha whose deflated p-value reaches
the target at the realized sample size.

- They reuse the forward statistic's own components (`expected_max_sharpe` /
  `expected_max_alpha`, `n_observations`, `skewness`, `kurtosis`), so the
  reported resolution is exactly the resolution of the statistic that produced
  the verdict. The forward and inverse z-formulas live in one place
  (`walk_forward._deflation_z_score`) and are pinned against each other by
  `test_the_minimum_detectable_effect_helpers_mirror_the_forward_statistics`.
- At the reported MDE the forward statistic's p-value is the target
  (`test_the_minimum_detectable_sharpe_is_the_sharpe_that_reaches_the_target`,
  `test_the_minimum_detectable_alpha_is_the_alpha_that_reaches_the_target`).
- More observations resolve smaller effects
  (`test_the_minimum_detectable_sharpe_shrinks_as_the_sample_grows`).
- A statistic computed on a different return series, or on nothing, is
  reported as unattainable with a `reason` -- never as a number
  (`test_the_minimum_detectable_effect_helpers_degrade_gracefully`).

For the raw benchmark-alpha t-test (a Jensen's-alpha regression on the
aligned test window) the MDE is `t_crit * standard error of alpha`. The
critical value comes from `performance.t_critical_value`, the inverse of the
skill's own two-sided t p-value (`_t_two_sided_pvalue`), so the two agree
(`test_t_critical_value_inverts_the_two_sided_p_value`).

### Reading a verdict

The worked example
`examples/falsifiable_hypothesis_example.py` prints the resolution as its own
section and names the criteria the sample cannot resolve. On the shipped
sample data (504 daily bars, a 0.6/0.2/0.2 split, 100 test observations):

| Criterion | Statistic | Required to pass | Observed |
| --- | --- | --- | --- |
| 2 `deflated_sharpe_pvalue_lt_0.10` | Deflated Sharpe (N = 21 configurations) | annualized Sharpe >= 4.1950 | -0.3581 |
| 3 `benchmark_alpha_pvalue_lt_0.05` | raw alpha t-test (df = 98) | annualized alpha >= 38.02% | -2.43% |
| 5 `deflated_alpha_ratio_gt_0.90` | Deflated Alpha Ratio (N = 2 benchmarks) | annualized alpha >= 35.34% | -2.43% |

All three thresholds are beyond what a plausible strategy would produce, so
their failure is a statement about the size of the held-out sample rather
than evidence against the hypothesis. The verdict itself is unchanged: it is
the conjunction of the pre-registered criteria, and the resolution analysis is
reported beside it, never folded into it. Changing a decision rule after
seeing the result is the thing this framework exists to prevent.

Two rules keep the two p-values distinguishable, and both are pinned by
`tests/test_falsifiable_hypothesis_example.py`:

- **The raw and the corrected alpha p-value are different statistics.** The
  benchmark correction rewrites the primary benchmark's `alpha_pvalue` with
  the deflated p-value and keeps the raw one in `alpha_pvalue_original`.
  Criterion 3 reads the raw value and criterion 5 reads the corrected one.
  If both read the corrected value, criterion 5 is implied by criterion 3 and
  the benchmark-side data-mining control can never bind independently.
- **The held-out window is counted in observations, not periods.** The
  framework reports `test_n_observations` as the number of test *bars*
  (`len(test_returns)`), which is what the resolution arithmetic needs; the
  example reports the same number under the same name so that "100" is not
  read as 100 independent periods. The walk-forward *period* count is a
  different number and lives in `summary["n_periods"]`. The validation window
  was reported under the same mislabelled name (`val_n_periods`, also
  `len(val_returns)`) and is now `validation_performance["val_n_observations"]`;
  the rename is pinned as a key rename against a pre-rename baseline fixture
  (`tests/fixtures/validation_performance_pre_rename_baseline.json`), so the
  value under the old name equals the value under the new name and every
  other key and value of `validation_performance` is unchanged.

### The framework's own verdicts report their resolution

The resolution is not only a property of the worked example: the aggregate
significance statistics carried by the library's own verdicts are reported
with the resolution next to them.

`walk_forward_analysis`, `cpcv_analysis` and `out_of_sample_validation` each
attach a `summary["test_resolution"]` block:

| Key | Meaning |
| --- | --- |
| `n_test_observations` | the number of return observations the statistic was computed on (`T`) |
| `n_parameter_trials` | the number of configurations the search evaluated (`N` of the Deflated Sharpe) |
| `n_benchmarks` | the number of benchmarks the Deflated Alpha was corrected for |
| `min_detectable_sharpe` | smallest annualized Sharpe the Deflated Sharpe test could confirm at `target_p_value` |
| `min_detectable_alpha` | smallest annualized alpha the Deflated Alpha test could confirm at `target_p_value` |
| `observed_annualized_sharpe` / `observed_annualized_alpha` | the observed effect, for comparison with the two above |
| `sharpe_status` / `alpha_status` | `resolvable`, `not_resolvable` (with a `*_reason`) or `not_applicable` |
| `sharpe_beyond_plausible_bound` / `alpha_beyond_plausible_bound` | whether the required effect exceeds `PLAUSIBLE_MAX_ANNUALIZED_SHARPE` (2.0) / `PLAUSIBLE_MAX_ANNUALIZED_ALPHA` (0.10) |
| `realized_annualized_volatility` | the annualized standard deviation (ddof=1) of the very return series the statistic was computed on -- the conditioning quantity for the minimum detectable effects. Populated only when a statistic was actually resolved on that series; `null` when the series does not match the statistic or no statistic exists |
| `message` | the same statement the console prints |

The CLI prints it next to the Deflated Sharpe line, labelled *"measurement, not
a correction"*. Three properties are deliberate:

- **It changes no number.** The block is built from the statistics the
  verdict already rests on; no p-value, no verdict and no other reported
  number moves. `tests/test_test_resolution.py` pins that building the block
  leaves the summary it was built from untouched.
- **An unresolvable statistic is never reported as a number.** When the
  statistic and the return series do not match (for example a fold-level
  return series that is not the aggregate the statistic was computed on), the
  block reports `not_resolvable` with the reason (`returns_do_not_match_statistic`,
  `no_returns`, `target_unattainable`, ...) and a `null` effect.
- **A run without a significance test says so.** With no deflation requested
  (or no benchmark set to correct), both statuses are `not_applicable` and the
  message states that no significance test was run -- silence would be
  indistinguishable from a run that forgot to report the resolution.

- **The minimum detectable effect is conditional on the realized volatility of
  the test window.** The block now also carries
  `realized_annualized_volatility`: the annualized standard deviation (ddof=1)
  of the very return series the statistic was computed on. The alpha MDE is
  volatility-scaled (`alpha* = sr_star * strat_vol_ann * sqrt(ann_factor)`),
  so two runs at the same sample size can have different alpha MDEs purely
  because their test windows are more or less volatile. Compare the
  `realized_annualized_volatility` alongside the MDE before attributing a
  difference to sample size. Measured on the control fixture (seed 7, 5,000
  bars): the control's test window is 12.08% annualized against the null's
  10.98%, and the two fixtures' alpha MDEs differ at the same T. The Sharpe
  MDE is a ratio and looks scale-free, but its floor is estimated from trial
  alphas divided by the strategy's volatility, so the conditioning is reported
  rather than assumed away. The key is only populated when a statistic was
  actually resolved on that series: when the series does not match the
  statistic, or no statistic exists, the conditioning is unknown and the key
  stays `null` rather than carrying a volatility computed from the wrong
  series.

### Cost sweeps report the resolution of every point

A cost sweep is a table of Sharpes: one per cost level. Read on its own, the
table invites exactly the comparison the sample cannot support -- "Sharpe 1.42
at 2 bps" against "Sharpe 0.31 at 8 bps" reads as a difference, and a sweep
whose best point is below the sample's resolution is indistinguishable from a
sweep whose best point is a real difference. The resolution is therefore
reported for every sweep point, next to the Sharpe it belongs to.

`run_backtest.py`'s cost sweeps (`--commissions`, `--slippages`,
`--impact-coefficients`, `--borrow-costs`, `--funding-costs`, `--fill-rates`,
`--latencies`) each produce one `results` entry per swept value in their
artifact (`run_backtest_commission_sweep.json` and its siblings). Every entry
now carries:

| Key | Meaning |
| --- | --- |
| `test_resolution` | the same block the single-run path attaches, built by `walk_forward._build_test_resolution` from the statistics `calculate_metrics` produced **for that coefficient**, on the very return series the Deflated Sharpe Ratio was computed on |
| `sharpe_below_resolution` | `true` when that point's Sharpe is below the resolution of its own statistics, `false` when it is not, `null` when there is no resolution to judge it against |

The console table gains two columns:

```
Commission sweep:
comm	return	ann_ret	Sharpe	maxDD	minSR	note
0.000200	-0.2072	-0.1098	-0.7783	-0.2886	2.5064	below resolution
0.002000	-0.2366	-0.1265	-0.8976	-0.3039	2.5076	below resolution
0.004000	-0.2681	-0.1448	-1.0286	-0.3272	2.5090	below resolution

Test resolution (measurement, not a correction): With 503 test observation(s),
12 parameter trial(s), minSR is the smallest annualized Sharpe each sweep
point's own significance test could confirm at this sample size. A point
marked 'below resolution' has a Sharpe the sample cannot distinguish from
zero: its outcome measures the sample, not the strategy.
The threshold exceeds the stated plausibility bound (annualized Sharpe <=
2.00), so at this sample size it measures the sample, not the strategy.
```

(Reproduce with
`python3 scripts/run_backtest.py --data assets/example_data/sample_ohlcv.csv
--strategy sma_crossover --params '{"fast_period": 10, "slow_period": 30}'
--n-trials 12 --commissions 0.0002 0.002 0.004 --output <dir>`.)

Four properties are deliberate:

- **The flag compares magnitudes.** The minimum detectable effect is the
  smallest *magnitude* the test could have confirmed, so the comparison is
  `|Sharpe| < minSR`. A signed comparison would flag a Sharpe of -3.0 against a
  resolution of 2.5 and pass a Sharpe of +0.3 against the same resolution,
  which is backwards.
- **"below resolution" is not a negative result.** It says the sample cannot
  separate this point from zero. It does not say the point is a loss, that the
  cost assumption is wrong, or that the strategy has no edge; the swept
  numbers themselves are unchanged and the flag sits beside them.
- **No significance test means "unknown", not "fine".** A sweep run without
  `--n-trials` carries no Deflated Sharpe statistic, so `minSR` and `note` are
  `n/a`, `sharpe_below_resolution` is `null`, and the console says that no
  significance test was run rather than staying silent.
- **The sweep point is the single run.** The resolution is a measurement
  attached to a run, so it may not change the run: the sweep point for a
  coefficient and the single run at that coefficient report the same returns,
  Sharpe, drawdown and the same block
  (`test_the_sweep_point_reports_exactly_what_the_single_run_reports`). The
  single-run artifacts are unchanged by this.

What this does **not** establish: the resolution says nothing about whether a
cost assumption is realistic, and it does not turn a sweep into a test of the
strategy -- each point is still the same strategy on the same history, so the
sweep inherits the same look-ahead, survivorship and cost-model limitations the
single run has. It only states what the sample could have resolved at the
swept coefficient.

### The other analysis paths report the same resolution

The same defect -- a sweep that reports a Sharpe per cost level without the
resolution of the statistics that produced it -- existed in the other four
CLIs, and it is closed the same way:

| Path | Swept Sharpe | Resolution carried by each sweep point |
| --- | --- | --- |
| walk-forward | `oos_sharpe` | `summary["test_resolution"]`, built on the path's out-of-sample returns |
| out-of-sample | `test_sharpe` | `summary["test_resolution"]`, built on the path's held-out test returns |
| CPCV | `oos_sharpe` | `summary["test_resolution"]`, built on the path's pooled out-of-sample returns |
| monte-carlo | `sharpe_ratio` | a block built by `_build_test_resolution({"deflated_sharpe": dsr}, returns)` on the base returns the Deflated Sharpe was computed on (the path had no block at all) |
| parameter optimization | `top_sharpe` | none: `top_sharpe` is an in-sample selection statistic over the grid, and no held-out returns exist in the sweep helper to build one on, so the sweep reports it as explicitly unresolved -- `test_resolution: null`, `sharpe_below_resolution: null`, `n/a` in the table -- never a fabricated number |

Every sweep point of the first four paths carries the `test_resolution` block
of its own statistics plus `sharpe_below_resolution` (`true` / `false` /
`null`), with exactly the semantics of `run_backtest.py`'s sweeps: the
comparison is on magnitudes (`|Sharpe| < minSR`), no resolution means `null`
("unknown"), and the console prints `minSR` beside the swept Sharpe, a `note`
(`below resolution` / `resolvable` / `n/a`) and the shared "Test resolution
(measurement, not a correction)" note under each table. Monte Carlo's swept
Sharpe is the simulation mean while its resolution belongs to the base-series
Deflated Sharpe the correction was computed on -- the block and the flag
describe different objects, and the write-up states that instead of eliding the
distinction.

No swept number moves: returns, Sharpe, drawdown, Deflated Sharpe and every
pre-existing artifact key are unchanged, and the single-run artifacts and the
shipped `test_output/` snapshot are byte-identical. Guarded by
`tests/test_test_resolution.py` (the "The other CLIs' cost sweeps" checks:
each path's points carry their own resolution, the tables print the threshold
beside the Sharpe, parameter optimization is explicitly unresolved, and a sweep
without a significance test says so).

### What the resolution says on the shipped sample

The same measurement on the shipped 504-bar sample, with `--deflate`:

| Path | Test observations | Parameter trials | Smallest confirmable annualized Sharpe | Observed |
| --- | --- | --- | --- | --- |
| walk-forward (12/3/3 months) | 189 | 12 | 2.9145 | 1.1613 |
| CPCV (5 splits, test size 0.5) | 242 | 19 | 2.3573 | 0.1451 |
| out-of-sample (0.6/0.2/0.2, 2 benchmarks) | 100 | 4 | 2.2878 | 0.8809 |

Every one of these thresholds is an annualized Sharpe above the plausibility
bound of 2.0. The Deflated Sharpe p-values those runs report (0.5931, 0.8233
and 0.3427) are therefore statements about the size of the sample, not
evidence about the strategy: at these sample sizes the test could not have
confirmed any plausible effect. That is a statement about the design of the
evaluation (how many held-out observations a strategy needs before its
significance test can discriminate at all), and it is the reason the
resolution is reported next to every verdict.

The two-benchmark out-of-sample run also reports a Deflated Alpha resolution:
the smallest confirmable annualized alpha is **35.68%** (observed 17.29%),
which is likewise beyond the 10% plausibility bound.

### A positive control: the machinery can say yes

Everything above is a *can only fail* demonstration. On the shipped samples
the significance thresholds sit beyond the plausibility bound, so those runs
show that the pre-registered criteria reject an effect that is not there --
they cannot show that the same criteria accept one that is. The claim "the
test would have said yes to a large enough effect" is an inference from the
arithmetic, not an observation.

The positive control closes that gap. It is a **synthetic** series with a
known, injected effect, generated by
`scripts/generate_positive_control_data.py`, on which the worked example's
own criteria machinery must return `SUPPORTED` -- plus a no-effect control,
built from the identical draws with the effect removed, on which it must
return `NOT SUPPORTED`.

**This is a check on the test machinery, not on any strategy or market.** The
fixture is produced by a formula, carries no security identifier, and the
numbers it yields are properties of that formula and of the decision
machinery. Nothing about it is evidence about a real security.

#### The construction

| Parameter | Value |
| --- | --- |
| Bars | 5040 business days (~20 years) |
| Regime length | 126 bars (~6 months) -- also the length of the example's walk-forward training window |
| Injected drift | +/-0.4% per bar, alternating: regime `k` rises when `k` is even, falls when `k` is odd |
| Noise | independent `N(0, 1%)` per-bar log return |
| Price | `100 * exp(cumsum(log returns))` |
| Seeds | 7 (strategy series), 1007 (alternative benchmark) |

The regime length is not arbitrary: it equals the walk-forward training
window, so every validation window contains the same mix of one rising and
one falling regime and the trial Sharpes the deflation benchmark is
estimated from stay comparable with each other. The drift is the injected
effect; the no-effect control is the same construction with the drift
removed, so the two series share every noise draw and the pair differs by
exactly one thing.

#### What the framework says on it

Running the example's own `run_hypothesis_test` on the effect series
(`SUPPORTED`, all five criteria pass):

| Quantity | Value |
| --- | --- |
| Test observations / parameter trials | 1006 / 435 |
| Observed out-of-sample Sharpe | 3.1536 |
| Smallest confirmable annualized Sharpe (criterion 2) | 1.8334 |
| Observed annualized alpha | 40.77% |
| Smallest confirmable annualized alpha (criterion 5 / criterion 3) | 8.91% / 8.20% |
| Deflated Alpha Ratio | 1.000000 |
| Raw benchmark-alpha p-value | 1.5e-21 |
| Deflated Sharpe p-value | 2.5e-05 |
| Criteria beyond the sample's resolution | none |

Two properties make this a control rather than a lucky run:

- **The effect clears the reported resolution.** The observed Sharpe is above
  the smallest one the deflated test could have confirmed, and the observed
  alpha is above both alpha thresholds. The verdict is therefore a power
  statement: the test could have detected this effect, and did.
- **Every criterion is within the sample's resolution.** On the shipped
  samples the thresholds exceed the plausibility bounds; here they do not
  (1.83 < 2.0 and 8.91% < 10%), so this is the first case in the repository
  where the significance criteria are demonstrably informative rather than
  statements about the sample size.

The no-effect control -- identical draws, drift removed -- returns `NOT
SUPPORTED`: the out-of-sample Sharpe is negative, the Deflated Sharpe
p-value is 0.998 and the Deflated Alpha Ratio is 0.52. A control that only
asserted the positive case would pass even if the criteria always returned
`SUPPORTED`.

The verdict is not a property of one seed: on seeds 1, 3, 7, 11, 42 and 2024
the effect series is `SUPPORTED` and the no-effect series is `NOT SUPPORTED`
in every case (the test pins the documented seed plus two more).

#### What the control does not establish

The effect that makes the control pass is an annualized Sharpe of 3.15 and an
annualized alpha of 40.8% -- both outside the framework's own plausibility
bounds (2.0 and 10%). That is a deliberate test-machinery choice, not a
claim about what a strategy can earn: it is set where the framework's own
reported minimum detectable effect can be cleared. Two consequences are worth
stating plainly:

- **The pre-registered criteria are hard to satisfy at plausible effect
  sizes *on the samples measured*.** The smallest confirmable annualized
  Sharpe was 4.20 on the shipped example, 2.29-2.91 on the other shipped
  paths and 1.83 on the control. An annualized Sharpe of, say, 1.5 -- a
  plausible result for a good strategy -- is below every one of those
  thresholds, so criterion 2 would not confirm it at these configurations.
  An earlier reading of this paragraph concluded from the control alone that
  the criteria were unsatisfiable at plausible effect sizes *at any sample
  size*, on the ground that the trial-Sharpe dispersion the deflation
  benchmark is estimated from "does not shrink as the sample grows". The
  measurement below shows that conclusion to be wrong: the dispersion does
  shrink (the walk-forward training window expands, so the later trial
  Sharpes are estimated on more data), the resolution falls with the sample
  size, and criterion 2 *can* confirm a plausible effect once the sample is
  a few thousand bars. The statement above is therefore a statement about
  the samples it was measured on, and the control demonstrates that the
  machinery works -- it does not, on its own, say how the criteria scale
  with the sample.
- **The control says nothing about the shipped sample.** It is a separate
  fixture; the shipped example's output and verdict are unchanged by it.

#### Multi-benchmark list branch: positive control for the cross-benchmark correction

The single-benchmark control above exercises the walk-forward machinery with one
benchmark. The multi-benchmark (list) branch -- where `walk_forward_analysis`
receives a list of two or more benchmarks and applies a cross-benchmark Deflated
Alpha Ratio plus Benjamini-Hochberg FDR across the family -- is arithmetically
pinned separately (`test_walk_forward_benchmark_common_window.py`, the WF/CPCV/OOS
list-branch real-split pins), but it previously had no positive control: nothing
showed the list branch could still *detect* a genuine edge rather than only
recompute per-benchmark totals.

This extension reuses the same synthetic trending panel and injects the same
drift. It runs the list branch with the buy-and-hold asset plus a copy carrying
an interior `splits` bar (factor 2.0 at the median of the single-benchmark OOS
union, derived in-test rather than hardcoded). In list mode the summary does not
emit the single-benchmark top-level `alpha`/`alpha_pvalue`/
`benchmark_total_return` keys; the per-benchmark stats are in
`benchmark_metrics` (primary = entry 0, whose `alpha_pvalue` is already deflated
across the family) and the aggregate correction is `deflated_alpha`. The
extension therefore evaluates the four criteria from those list-mode fields.

With the injected effect, the list branch returns SUPPORTED: the primary
benchmark alpha is +16.09% with a deflated p-value of 5.9e-14, the aggregate
Deflated Alpha Ratio p-value is 5.9e-14, and the pooled DSR p-value is
0.0383. Without the effect (same draws, drift removed), the primary alpha is
-1.80% with a deflated p-value of 0.840, the aggregate Deflated Alpha Ratio
p-value is 0.840, and the DSR p-value is 0.9997, so the branch correctly returns
NOT SUPPORTED. The pinned-metrics test catches any silent change to the
cross-benchmark correction, including one that weakens it.

This is still a check on the test machinery, not on any strategy or market: the
panel is synthetic and carries no security identifier.

### How much data does criterion 2 need?

The shipped samples leave one question open. Their significance thresholds
sit beyond the plausibility bound, but is that a property of the
*criteria* -- so that no sample size would ever let them confirm a
plausible effect -- or of the *sample* -- so that a longer history would?
The resolution is a function of the sample, so the question is answerable by
measurement rather than by argument.

`scripts/measure_resolution_vs_sample_size.py` measures it. At the worked
example's configuration (the 16-combination grid, the 6-month walk-forward
training window with 2-month test and step windows, the 0.6/0.2/0.2
chronological split, daily bars) it rebuilds the synthetic control fixture
at each rung of a sample-size ladder and reports the framework's own
`summary["test_resolution"]` -- built by `walk_forward._build_test_resolution`,
the same builder the walk-forward, CPCV and out-of-sample paths attach to
their summaries. The script re-derives nothing, re-tunes nothing and changes
no threshold, no bound, no criterion and no verdict. `--data FILE` measures
the same curve on the *first N bars* of a real history instead of the
synthetic fixture.

#### The curve

The **no-effect** control is the null calibration: with the drift removed,
the trial Sharpes the deflation benchmark is estimated from are pure
estimation noise, which is what that benchmark is meant to measure. The
**effect** series is the positive control's own configuration. Seed 7, the
documented control seed:

| Bars | Test observations | Parameter trials | Smallest confirmable annualized Sharpe (no-effect / effect) | Deflation benchmark SR* (no-effect / effect) | Criterion 2 |
| --- | --- | --- | --- | --- | --- |
| 500 | 98 | 13 / 4 | 3.8311 / 2.8591 | 1.7356 / 0.7768 | beyond the bound |
| 1,000 | 198 | 50 / 53 | 3.1161 / 3.0915 | 1.6491 / 1.7752 | beyond the bound |
| 2,500 | 498 | 233 / 189 | 2.3975 / 2.4011 | 1.4403 / 1.4985 | beyond the bound |
| 5,000 | 998 | 510 / 434 | 1.9096 / 1.8373 | 1.2560 / 1.2135 | within the bound |
| 10,000 | 1,998 | 1,047 / 897 | 1.7136 / 1.6012 | 1.2557 / 1.1584 | within the bound |
| 25,000 | 4,998 | 2,641 / 2,210 | 1.3519 / 1.2037 | 1.0618 / 0.9208 | within the bound |
| 50,000 | 9,998 | 5,347 / 4,424 | 1.1012 / 1.0100 | 0.8975 / 0.8098 | within the bound |

#### The answer

**Yes -- there is a sample size at which criterion 2 can confirm an effect
of a plausible size.** The resolution falls with the sample size and crosses
below the framework's 2.0 bound at a few thousand daily bars:

- on seed 7 the crossing is between 4,000 bars (2.0366) and 4,500 bars
  (1.9555) on the no-effect series, and between 3,000 bars (2.1922) and
  4,000 bars (1.9476) on the effect series;
- on the other seeds measured the crossing is later -- between 5,000 and
  6,000 bars (seed 2024) and between 6,000 and 10,000 bars (seed 1);
- **by 10,000 bars every draw measured is inside the bound**: 1.52-1.82
  across the three seeds and both series;
- and it keeps falling: 1.10 (no-effect) and 1.01 (effect) at 50,000 bars.

So the shipped example's verdict is a statement about its 504 bars, not
about the criteria. On the shipped sample criterion 2 needs an annualized
Sharpe of 4.1950 to confirm anything -- more than twice the plausibility
bound -- and no verdict on that sample can distinguish "the strategy has no
edge" from "the sample is too small to see one".

#### How much of the data should be held out?

The ladder above answers "how long a history". The next question is the
split: the out-of-sample path prices criterion 2 on the *held-out* window,
so the held-out fraction is a lever on the resolution, and it pulls in two
directions at once. A larger held-out window gives the test more
observations (better resolution) but shortens the training window, which
raises the deflation floor SR* because the trial Sharpes it is estimated
from are then estimated on less data.

`measure_resolution_vs_sample_size.py --test-fracs` measures that
trade-off on the control fixture, sweeping `test_frac` with
`val_frac = 0.2` and `train_frac = 0.8 - test_frac` (the shipped
0.6/0.2/0.2 split is the `test_frac = 0.2` column). Each table names the
series it measured -- the no-effect series is the null calibration and the
effect series is the positive control -- because the two answer different
questions.

Measured at 10,000 bars (three seeds; ranges are over the draws):

| Series | Held-out | Test obs. | Smallest confirmable Sharpe | SR* | Smallest confirmable alpha | alpha* | Observed Sharpe | Observed alpha |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no-effect | 10% | 998 | 1.66 to 1.95 | 1.02 to 1.28 | 7.5% to 12.8% | 1.1% to 5.1% | -1.28 to 0.22 | -6.0% to 5.1% |
| no-effect | 20% | 1,998 | 1.52 to 1.81 | 1.06 to 1.35 | 5.5% to 8.6% | 0.5% to 3.5% | -0.63 to 0.34 | -4.2% to 1.7% |
| no-effect | 30% | 2,998 | 1.48 to 1.84 | 1.10 to 1.45 | 4.6% to 7.5% | 0.5% to 3.2% | -0.88 to 0.05 | -4.9% to -1.2% |
| effect | 10% | 998 | 1.75 to 1.95 | 1.12 to 1.32 | 7.9% to 14.0% | 0.5% to 6.1% | 2.70 to 3.65 | 38.5% to 44.5% |
| effect | 20% | 1,998 | 1.60 to 1.82 | 1.16 to 1.38 | 6.1% to 9.0% | 0.8% to 3.6% | 3.39 to 3.56 | 40.4% to 42.0% |
| effect | 30% | 2,998 | 1.54 to 1.82 | 1.18 to 1.45 | 5.4% to 7.4% | 1.0% to 3.0% | 3.18 to 3.45 | 39.1% to 41.3% |

And at 5,000 bars:

| Series | Held-out | Test obs. | Smallest confirmable Sharpe | Smallest confirmable alpha | Observed Sharpe | Observed alpha | Every draw inside the Sharpe bound? | Every draw inside the alpha bound? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no-effect | 10% | 498 | 2.17 to 2.59 | 10.8% to 13.4% | -2.04 to -0.21 | -9.2% to 1.1% | no | no |
| no-effect | 20% | 998 | 1.91 to 2.37 | 9.2% to 9.3% | -0.76 to -0.04 | -4.3% to 4.1% | no | yes |
| no-effect | 30% | 1,498 | 1.84 to 2.35 | 7.4% to 9.3% | -0.65 to -0.17 | -4.8% to 2.0% | no | yes |
| effect | 10% | 498 | 2.08 to 2.44 | 11.8% to 18.4% | 2.51 to 3.72 | 40.4% to 44.9% | no | no |
| effect | 20% | 998 | 1.84 to 2.18 | 9.5% to 10.4% | 2.83 to 3.65 | 36.4% to 45.0% | no | no (two of three) |
| effect | 30% | 1,498 | 1.76 to 2.18 | 7.1% to 10.0% | 2.75 to 3.50 | 37.0% to 41.1% | no | yes |

What the sweep shows:

- **The trade-off resolves in favour of holding out more, on this
  construction.** At 10,000 bars, moving the held-out fraction from 10% to
  30% cuts the minimum confirmable Sharpe from 1.75 to 1.95 down to 1.54
  to 1.82 (control) and from 1.66 to 1.95 down to 1.48 to 1.84 (null),
  while the floor SR* rises only slightly (1.12 to 1.32 against 1.18 to
  1.45 on the control). The extra test observations outweigh the shorter
  training window.
- **The two series' resolutions are nearly the same.** At every swept
  point the two minimum confirmable Sharpes are within 0.40 annualized
  points of each other and the two minimum confirmable alphas within 5.1
  percentage points. The resolution is a property of the *sample* -- its
  size, its trial count and its realized volatility -- not of whether the
  strategy has an edge.
- **What separates the series is the observed statistic.** The control's
  observed annualized Sharpe is 2.51 - 3.72 (above the framework's 2.0
  plausibility bound) and its observed annualized alpha is 36% - 45%
  (above the 10% bound), on every draw and at every swept fraction; the
  null's observed Sharpe never reaches 0.35 and its observed alpha never
  reaches 5.1%. This is the discrimination the positive control is for.
- **The alpha bound is the stricter of the two.** At 10,000 bars the
  Sharpe bound is already inside for every draw at a 10% held-out
  fraction, while the alpha bound needs 20%.

One number is a near-tie and is reported rather than pinned: at 5,000 bars
the effect series' seed-1 minimum confirmable alpha is 10.41% against the
10% bound at a 20% held-out fraction, and 9.99% at 30%. A pin that thin
would fail on a rounding difference rather than on a change of substance,
so `tests/test_resolution_vs_sample_size.py` pins the crossings that are
not near-ties and leaves this one to the numbers above.

The sweep is measured on the **out-of-sample path only**, and that is by
construction, not by oversight. The sweep varies `test_frac`, a fraction of
the sample, and the out-of-sample path is the only one of the three whose
split is expressed that way (the shipped 0.6/0.2/0.2 split). The
walk-forward path is configured in *months* -- a 6-month training window, a
2-month test window and a 2-month step (see "The three analysis paths
answer it differently" above) -- so its windows tile the sample in calendar
time and it has no held-out fraction to sweep. The CPCV path is configured
in a number of splits and a per-group test fraction (5 splits, 20% of each
group), which re-splits the whole sample combinatorially instead of holding
one window out, so it has no single held-out fraction either.
`test_frac` therefore has no meaning on either of them, and the framework
agrees: of the three analyses, only the out-of-sample one takes a
`test_frac` at all.

The sweep therefore establishes a statement about the **out-of-sample
path's split** -- how its held-out fraction trades test observations for
training data -- and says nothing about the walk-forward or CPCV paths,
whose resolutions are governed by their own configurations and are reported
separately in the three-path table below. It is also a statement about
*resolution*, not about the criteria or the verdict: no threshold, bound,
criterion or verdict moves with it.

#### How long should the walk-forward windows be?

The sweep above is measured on the out-of-sample path because that path is
the one whose split is expressed as fractions of the sample. The
walk-forward path is configured in *months*, so its own lever is the window
configuration -- how long the training window is and how long the test
window is -- and this sweep measures it.

`measure_resolution_vs_sample_size.py --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2`
sweeps `train_months:test_months` pairs at a fixed sample size on the
walk-forward path and reports the framework's own resolution block for each
configuration, exactly as the fraction sweep reports the out-of-sample path's
block for each fraction. The **step follows the test window**, so the
out-of-sample windows tile the sample without overlapping: the framework
refuses `step_months < test_months`, because overlapping windows
double-count bars in the pooled out-of-sample record and bias the aggregate
statistics. The sweep is measured on the same synthetic control fixture,
names the series it measured, and with `--data` measures prefixes of a real
history with benchmarks resolved from the file's directory (the same
pattern as the ladder).

The shipped configuration -- a 6-month training window, a 2-month test
window and a 2-month step -- is the `6:2` column, and it is unchanged by
the sweep: the ladder above still measures the walk-forward path at 6/2/2.

Measured at 10,000 bars (three seeds; the ranges are over the draws).

The **no-effect** series is the null calibration, and the **effect** series
is the positive control:

| Series | Train | Test | Windows | Windows with a position | Test obs. | Pooled trial Sharpes | Smallest confirmable Sharpe | SR* | Smallest confirmable alpha | alpha* | Observed Sharpe | Observed alpha |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no-effect | 3 | 2 | 228 | 210 to 215 | 8,709 to 8,929 | 1,646 to 1,808 | 1.3430 to 1.8497 | 1.1254 to 1.6250 | 2.12% to 2.43% | 0.35% to 1.09% | -0.58 to -0.19 | -2.9% to -0.03% |
| no-effect | 6 | 1 | 453 | 284 to 298 | 5,612 to 5,893 | 682 to 781 | 1.2026 to 1.4359 | 0.9294 to 1.1472 | 2.61% to 3.10% | 1.47% to 1.98% | -0.70 to -0.63 | -3.3% to -2.4% |
| no-effect | 6 | 2 | 226 | 214 | 8,870 to 8,882 | 1,752 to 1,870 | 1.1196 to 1.3732 | 0.8982 to 1.1562 | 2.15% to 2.41% | 0.36% to 1.06% | -0.55 to -0.39 | -2.7% to -1.6% |
| no-effect | 6 | 3 | 151 | 150 to 151 | 9,485 to 9,548 | 1,819 to 1,916 | 1.0906 to 1.3191 | 0.8811 to 1.1092 | 2.09% to 2.30% | 0.30% to 0.66% | -0.62 to -0.22 | -2.8% to -0.5% |
| no-effect | 6 | 6 | 75 | 75 | 9,635 | 1,093 to 1,103 | 1.0800 to 1.5083 | 0.8720 to 1.3005 | 2.41% to 2.99% | 0.33% to 0.96% | -0.42 to -0.12 | -1.5% to -0.03% |
| no-effect | 12 | 2 | 223 | 211 to 212 | 8,744 to 8,794 | 1,739 to 1,847 | 1.0442 to 1.2978 | 0.8214 to 1.0795 | 2.22% to 2.56% | 0.42% to 1.05% | -0.58 to -0.37 | -2.9% to -1.6% |
| no-effect | 24 | 2 | 217 | 205 to 206 | 8,507 to 8,545 | 1,702 to 1,796 | 0.7283 to 1.2230 | 0.5069 to 1.0016 | 2.22% to 2.82% | 0.38% to 0.99% | -0.61 to -0.37 | -2.9% to -2.0% |
| effect | 3 | 2 | 228 | 159 to 171 | 6,603 to 7,100 | 1,415 to 1,500 | 1.3442 to 1.5537 | 1.1110 to 1.3129 | 8.29% to 11.01% | 6.44% to 8.94% | 1.51 to 1.97 | 5.2% to 7.0% |
| effect | 6 | 1 | 453 | 240 to 259 | 4,740 to 5,120 | 680 to 715 | 1.1173 to 1.2720 | 0.8422 to 1.0043 | 6.72% to 7.40% | 5.39% to 6.10% | 0.68 to 0.84 | -1.9% to -1.5% |
| effect | 6 | 2 | 226 | 156 to 164 | 6,461 to 6,802 | 1,442 to 1,480 | 1.2674 to 1.4529 | 1.0287 to 1.2091 | 8.39% to 12.65% | 6.56% to 10.47% | 1.25 to 1.90 | 2.7% to 5.2% |
| effect | 6 | 3 | 151 | 120 to 128 | 7,588 to 8,094 | 1,439 to 1,530 | 1.2234 to 1.6032 | 0.9986 to 1.3779 | 8.31% to 10.16% | 6.15% to 7.83% | 2.14 to 2.66 | 13.9% to 18.6% |
| effect | 6 | 6 | 75 | 72 to 74 | 9,251 to 9,507 | 1,003 to 1,040 | 1.2088 to 1.5867 | 1.0055 to 1.3824 | 2.36% to 3.58% | 0.20% to 1.36% | 2.56 to 2.93 | 28.3% to 32.4% |
| effect | 12 | 2 | 223 | 155 to 163 | 6,420 to 6,760 | 1,441 to 1,475 | 1.2295 to 1.4541 | 0.9904 to 1.2095 | 8.49% to 12.95% | 6.66% to 10.76% | 1.28 to 1.91 | 2.7% to 5.0% |
| effect | 24 | 2 | 217 | 150 to 159 | 6,213 to 6,596 | 1,393 to 1,437 | 1.1143 to 1.4070 | 0.8713 to 1.1583 | 8.52% to 13.07% | 6.66% to 10.84% | 1.25 to 1.94 | 2.5% to 5.1% |

And at 5,000 bars, where the null calibration's resolution has not crossed
the bound under every configuration:

| Series | Train | Test | Smallest confirmable Sharpe | SR* | Smallest confirmable alpha | alpha* | Every draw inside the Sharpe bound? | Every draw inside the alpha bound? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no-effect | 3 | 2 | 1.5269 to 2.4452 | 1.2154 to 2.1098 | 2.59% to 3.20% | 0.37% to 0.79% | **no** | yes |
| no-effect | 6 | 1 | 1.3074 to 1.9203 | 0.9142 to 1.4865 | 3.08% to 3.33% | 1.45% to 1.67% | yes | yes |
| no-effect | 6 | 2 | 1.4311 to 1.7668 | 1.1026 to 1.4540 | 2.21% to 3.08% | 0.26% to 0.53% | yes | yes |
| no-effect | 6 | 3 | 1.3689 to 1.7158 | 1.0640 to 1.4157 | 2.61% to 3.27% | 0.38% to 0.69% | yes | yes |
| no-effect | 6 | 6 | 1.3412 to 1.7704 | 1.0431 to 1.4744 | 3.13% to 3.71% | 0.31% to 0.77% | yes | yes |
| no-effect | 12 | 2 | 1.3350 to 1.4799 | 1.0010 to 1.1654 | 2.19% to 3.24% | 0.44% to 0.65% | yes | yes |
| no-effect | 24 | 2 | 0.9438 to 1.3622 | 0.6205 to 1.0381 | 2.07% to 3.63% | 0.33% to 0.92% | yes | yes |
| effect | 3 | 2 | 1.6395 to 1.9639 | 1.3091 to 1.6237 | 7.92% to 13.35% | 5.47% to 10.22% | yes | **no** |
| effect | 6 | 1 | 1.2861 to 1.4723 | 0.8991 to 1.0844 | 7.47% to 8.58% | 5.55% to 6.55% | yes | yes |
| effect | 6 | 2 | 1.5104 to 1.8002 | 1.1798 to 1.4525 | 7.08% to 14.81% | 4.66% to 11.50% | yes | **no** |
| effect | 6 | 3 | 1.4420 to 1.9547 | 1.1253 to 1.6319 | 8.09% to 11.70% | 5.08% to 8.25% | yes | **no** |
| effect | 6 | 6 | 1.4187 to 1.9321 | 1.1325 to 1.6413 | 3.30% to 4.21% | 0.18% to 0.97% | yes | yes |
| effect | 12 | 2 | 1.3444 to 1.8035 | 0.9981 to 1.4533 | 7.23% to 15.50% | 4.81% to 12.15% | yes | **no** |
| effect | 24 | 2 | 1.1680 to 1.7587 | 0.8106 to 1.3964 | 7.20% to 15.91% | 4.72% to 12.41% | yes | **no** |

What the sweep shows:

- **The training window is a resolution lever, and it points one way.** The
  walk-forward path's training window is *expanding* -- every window trains
  on everything before it -- so a longer initial training window means
  every window's parameter selection is estimated on more data, and the
  trial Sharpes the deflation floor is estimated from are less dispersed.
  On the null calibration at 10,000 bars, going from 3 months of training
  to 24 months of training drops the worst draw's minimum confirmable
  Sharpe from 1.8497 to 1.2230 and the worst draw's floor SR* from 1.6250
  to 1.0016. The cost is that the walk-forward starts later: 228 windows
  become 217, and the pooled out-of-sample observations fall from 8,709 to
  8,929 into 8,507 to 8,545. On this construction the resolution gain is
  the larger of the two.
- **The training window decides the criterion-2 crossing at 5,000 bars.**
  With 3 months of training the null calibration's worst draw (2.4452) is
  outside the 2.0 plausibility bound; with 6, 12 or 24 months of training
  every draw measured is inside it. The same sample and the same strategy
  resolve a plausible Sharpe or not, depending on the window.
- **The test window is a lever on the record itself, not only on the
  resolution.** A test window shorter than the strategy's own indicator
  warmup leaves most windows unable to price the strategy at all: the
  grid's slowest moving average needs 50 bars and a month is about 21, so
  at a test window of 1 month only 240 to 259 of the 453 windows carry a
  position, against 214 of 226 at 2 months and 72 to 74 of 75 at 6 months.
  The framework reports that count itself (`periods_with_position`), and the
  sweep carries it in every row.
- **A short test window also truncates the position repeatedly, and the
  observed statistic shows it.** On the positive control at 10,000 bars the
  observed annualized Sharpe is 0.68 to 0.84 at a test window of 1 month
  against 1.25 to 1.90 at 2 months and 2.56 to 2.93 at 6 months, and the
  observed annualized alpha goes from -1.9% to -1.5% at 1 month to 28.3% to
  32.4% at 6 months. Each window restarts the strategy flat, so a short
  test window re-enters and re-exits more often; the edge is measured on
  what is left. The null calibration moves the same way (observed alpha
  -3.3% to -2.4% at 1 month against -1.5% to -0.03% at 6 months), so this
  is a property of the window configuration, not of the injected effect.
- **The alpha bound is the one that moves.** At 10,000 bars every
  configuration measured has every draw inside the 2.0 Sharpe bound, on
  both series -- the criterion-2 verdict is the same under all seven
  configurations. The alpha bound is not: on the positive control the
  minimum confirmable alpha is inside the 10% bound for every draw at test
  windows of 1 and 6 months and *above* the bound on the worst draw at
  every test window of 2 and 3 months (12.65% at the shipped 6/2 against
  the 10% bound), and at 5,000 bars the same split appears on the null
  calibration's side of the table.
- **The two series' resolutions are close; their observed statistics are
  not.** At 10,000 bars, on the same draw at the same configuration, the two
  series' minimum confirmable Sharpes are within 0.68 annualized points of
  each other and their minimum confirmable alphas within 10.8 percentage
  points. The control's observed Sharpe runs from 0.68 to 2.93 and its
  observed alpha from -1.9% to 32.4% across the draws measured, while the
  null's observed Sharpe runs from -0.70 to -0.12 and its observed alpha
  never rises above -0.03%. The resolution is a property of the sample and
  of the window configuration; the observed statistic is what carries the
  edge.

What this does not establish:

- These are properties of the synthetic control fixture and of the shipped
  configuration, not promises about a real history. A real history's
  volatility, its regime structure and its own indicator warmup would move
  every number here.
- The sweep covers the walk-forward path's windows only. It says nothing
  about the out-of-sample path's split (measured by the fraction sweep
  above) or about the CPCV path's number of splits and per-group test
  fraction, which is the remaining unmeasured configuration of the three
  paths.
- Seven configurations were measured. A configuration outside them is not
  covered, and the table above -- not the "first configuration" flags, which
  are ordered by (training window, test window) -- is the answer to which
  configuration to use.
- It is a statement about resolution and about the framework's own record
  of which windows could price the strategy. It is not a statement that any
  strategy is profitable: no threshold, bound, criterion or verdict moves
  with it, and the shipped 6/2/2 configuration stays the default.

The measured sweep is captured with its provenance -- command, environment,
fixture construction, script commit and bounds -- in
`results/resolution_floor/wf_window_sweep_10000.json`, and a trimmed
fixture in `tests/fixtures/wf_window_sweep_10000.json` is pinned by
`tests/test_resolution_vs_sample_size.py`.

#### How should the CPCV path be split?

The walk-forward path is configured in months and the out-of-sample path in
fractions of the sample, so neither of those sweeps applies to the CPCV
path. The CPCV path is configured in *splits* -- how many combinatorial
train/test folds are drawn -- and in a *per-group test fraction*, the share
of each group held out of a fold. That pair is the CPCV path's own lever,
and this sweep measures it.

`measure_resolution_vs_sample_size.py --cpcv-splits 3:0.2,5:0.1,5:0.2,5:0.3,10:0.1,10:0.2,20:0.2`
sweeps `n_splits:test_size` pairs at a fixed sample size on the CPCV path
and reports the framework's own resolution block for each configuration,
exactly as the fraction sweep reports the out-of-sample path's block for
each fraction. `test_size` is the fraction of *each group*, not of the
sample -- the effective out-of-sample fraction is `test_size / n_splits`
-- so the sweep is read in per-group terms. The sweep is measured on the
same synthetic control fixture, names the series it measured, and refuses
`--data` for the same reason the fraction sweep does.

The shipped configuration -- 5 splits and a 20% per-group test fraction
(`5:0.2`) -- is unchanged by the sweep: the ladder above still measures the
CPCV path at 5 splits and a 20% test size.

Measured at 10,000 bars (three seeds; the ranges are over the draws). The
**no-effect** series is the null calibration, and the **effect** series is
the positive control:

| Series | Splits | Test size | Folds | Test obs. | Trial Sharpes | Smallest confirmable Sharpe | SR* | Smallest confirmable alpha | alpha* | Observed Sharpe | Observed alpha |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| no-effect | 3 | 20% | 3 | 1,992 | 45 | 0.68 to 0.95 | 0.22 to 0.49 | 5.1% to 8.4% | 1.5% to 4.6% | -0.53 to -0.30 | -2.7% to -1.5% |
| no-effect | 5 | 10% | 5 | 990 | 75 | 0.86 to 0.96 | 0.21 to 0.31 | 6.6% to 9.4% | 2.4% to 4.3% | -0.44 to -0.27 | -2.9% to -1.9% |
| no-effect | 5 | 20% | 5 | 1,990 | 75 | 0.67 to 0.77 | 0.21 to 0.31 | 5.4% to 7.1% | 1.2% to 2.8% | -0.32 to -0.19 | -2.3% to -1.3% |
| no-effect | 5 | 30% | 5 | 2,990 | 75 | 0.59 to 0.69 | 0.21 to 0.31 | 4.6% to 6.0% | 1.0% to 2.4% | -0.23 to -0.14 | -1.7% to -1.0% |
| no-effect | 10 | 10% | 10 | 980 | 128 to 147 | 0.84 to 0.91 | 0.19 to 0.26 | 7.0% to 8.9% | 2.4% to 4.2% | -0.39 to -0.25 | -2.8% to -1.8% |
| no-effect | 10 | 20% | 10 | 1,980 | 150 | 0.64 to 0.72 | 0.19 to 0.27 | 5.7% to 7.0% | 1.3% to 3.0% | -0.29 to -0.17 | -2.2% to -1.3% |
| no-effect | 20 | 20% | 20 | 1,960 | 271 to 295 | 0.62 to 0.70 | 0.16 to 0.25 | 5.3% to 6.6% | 1.1% to 2.7% | -0.27 to -0.16 | -2.1% to -1.2% |
| effect | 3 | 20% | 3 | 1,992 | 45 | 0.93 to 2.92 | 0.48 to 2.48 | 7.5% to 23.4% | 4.3% to 19.9% | 2.30 to 3.58 | 37.3% to 41.5% |
| effect | 5 | 10% | 5 | 990 | 75 | 1.14 to 1.33 | 0.51 to 0.70 | 9.3% to 11.5% | 6.5% to 7.9% | 3.03 to 3.38 | 39.3% to 40.8% |
| effect | 5 | 20% | 5 | 1,990 | 75 | 0.96 to 1.15 | 0.51 to 0.70 | 7.3% to 9.0% | 5.1% to 6.2% | 3.31 to 3.55 | 40.4% to 41.9% |
| effect | 5 | 30% | 5 | 2,990 | 75 | 0.87 to 1.07 | 0.51 to 0.70 | 6.4% to 8.0% | 4.4% to 5.6% | 3.18 to 3.46 | 39.8% to 41.3% |
| effect | 10 | 10% | 10 | 980 | 150 | 1.14 to 1.42 | 0.51 to 0.78 | 9.5% to 12.1% | 6.6% to 8.2% | 2.98 to 3.38 | 39.2% to 40.7% |
| effect | 10 | 20% | 10 | 1,980 | 150 | 0.96 to 1.23 | 0.51 to 0.78 | 7.6% to 9.5% | 5.4% to 6.6% | 3.26 to 3.54 | 40.3% to 41.8% |
| effect | 20 | 20% | 20 | 1,960 | 292 to 300 | 0.99 to 1.25 | 0.54 to 0.80 | 8.0% to 9.9% | 5.5% to 6.8% | 3.24 to 3.53 | 40.1% to 41.6% |

What the sweep shows:

- **The CPCV path resolves a plausible Sharpe at smaller samples than the
  out-of-sample path prices it.** At 10,000 bars every measured split
  configuration has every draw inside the 2.0 plausibility bound on both
  series -- the shipped `5:0.2` configuration included -- while the
  out-of-sample path needs a full 10,000 bars for that at some fractions.
  Splitting the whole sample combinatorially pools more out-of-sample
  returns than holding one window out.
- **More splits buys more test observations but more trials.** Going from
  3 splits to 20 splits (both at 20% test size) folds the test-observation
  count up from 1,992 to 1,960 per draw (roughly flat because the test
  fraction is per-group) while the trial Sharpes grow from 45 to 271-295
  -- the parameter grid is re-fitted in every fold. The deflation floor SR*
  falls from 0.22-0.49 to 0.16-0.25 on the null calibration, so the larger
  search is more than offset by the sharper deflation estimate.
- **The test size is a lever on the record, not only on the resolution.** A
  smaller per-group test fraction leaves fewer out-of-sample returns pooled
  across folds: 990 test observations at 10% against 1,990 at 20% with 5
  splits, and the smallest confirmable Sharpe rises accordingly (0.86-0.96
  at 10% against 0.67-0.77 at 20% on the null calibration). Fewer folds
  with positions also means fewer windows price the strategy.
- **The two series' resolutions are close; their observed statistics are
  not.** At 10,000 bars, on the same draw at the same configuration, the
  two series' minimum confirmable Sharpes are within about 0.4 annualized
  points of each other. The control's observed Sharpe runs from 0.96 to 3.58
  across the draws and configurations measured (above the 2.0 bound on most
  of them), while the null's observed Sharpe never rises above -0.14. The
  resolution is a property of the sample and of the split configuration;
  the observed statistic is what carries the edge.
- **Every configuration crosses the Sharpe bound on the null calibration at
  10,000 bars**, so criterion 2 is inside this path's resolution at the
  shipped `5:0.2` configuration. Criterion 5 is tighter: on the positive
  control the alpha bound is crossed on every draw at 5 splits and a 20%
  test size, but not on the null calibration at any configuration measured,
  and never on every draw measured at 3 splits.

What this does not establish:

- These are properties of the synthetic control fixture and of the shipped
  configuration, not promises about a real history. A real history's
  volatility, its regime structure and its own indicator warmup would move
  every number here.
- The sweep covers the CPCV path's splits and per-group test fraction only.
  It says nothing about the out-of-sample path's held-out fraction (measured
  by the fraction sweep above) or about the walk-forward path's windows
  (measured by the window sweep above) -- those are separate configurations
  of the three paths.
- Seven configurations were measured. A configuration outside them is not
  covered, and the table above -- not the "first configuration" flags, which
  are ordered by (n_splits, test_size) -- is the answer to which
  configuration to use.
- It is a statement about resolution and about the framework's own record
  of which configurations could price the strategy. It is not a statement
  that any strategy is profitable: no threshold, bound, criterion or verdict
  moves with it, and the shipped 5-split / 20% test-size configuration stays
  the default.

The measured sweep is captured with its provenance -- command, environment,
fixture construction, script commit and bounds -- in
`results/resolution_floor/cpcv_sweep_10000.json`, and a trimmed fixture in
`tests/fixtures/cpcv_sweep_10000.json` is pinned by
`tests/test_resolution_vs_sample_size.py`.

#### The three analysis paths answer it differently

The curve above is the **out-of-sample path's** curve, because that is where
the pre-registered criteria live: criterion 2's Deflated Sharpe test is
evaluated on the *held-out test window*, which is a fifth of the sample. The
other two analysis paths price their own significance tests on different
out-of-sample series, so they have their own resolutions and their own
crossing points, and the measurement now reports all three:

- the **out-of-sample** path evaluates its test on the held-out test window
  (20% of the sample);
- the **walk-forward** path evaluates its test on the pooled out-of-sample
  returns of every walk-forward window (which together span the sample);
- the **CPCV** path evaluates its test on the pooled out-of-sample returns of
  every fold (also spanning the sample).

Each path is configured in the units of its own analysis, and the units are
what differ (the measurement's own configuration, as shipped):

- the **out-of-sample** path splits the sample into fractions -- the shipped
  0.6/0.2/0.2 train/validation/test split -- so its held-out window is a
  fraction of the sample;
- the **walk-forward** path steps calendar windows over the sample -- a
  6-month training window, a 2-month test window and a 2-month step -- so
  its windows tile the sample in calendar time;
- the **CPCV** path re-splits the sample into 5 splits and takes the first
  20% of each group as that group's test set, so it holds out no single
  window of the sample.

Measured on the same control fixture, over three seeds and both series
(the six draws at each rung):

| Path | Test observations at 2,500 bars | Smallest confirmable annualized Sharpe at 2,500 bars | Deflation floor SR* at 2,500 bars | Smallest confirmable annualized Sharpe at 10,000 bars | First rung at which *every* draw is inside the bound |
| --- | --- | --- | --- | --- | --- |
| out-of-sample (held-out test window) | 498 | 2.13 – 3.23 | 1.24 – 2.23 | 1.52 – 1.82 | 10,000 bars |
| walk-forward (pooled windows) | 1,441 – 2,201 | 1.74 – 2.26 | 1.25 – 1.82 | 1.12 – 1.45 | 5,000 bars |
| CPCV (pooled folds) | 490 | 1.41 – 1.95 | 0.45 – 1.04 | 0.67 – 1.15 | 2,500 bars |

The rung at which *some* draw is already inside the bound comes earlier still
(5,000 bars for the out-of-sample path, 2,500 for the walk-forward and CPCV
paths): a size at which the answer depends on the draw is reported as such
rather than as a crossing point.

Two things follow, and they are statements about *paths*, not about any
strategy:

- **The out-of-sample path is the binding constraint.** It prices criterion 2
  on the held-out window, so its test observations grow at a fifth of the
  rate the sample grows; the other two paths pool their out-of-sample
  returns across the whole sample and resolve a plausible effect with
  several times fewer bars. A study that only reports the held-out
  window's resolution understates what its own data can resolve.
- **The CPCV path's floor is the lowest of the three** (0.45 – 1.04 against
  1.24 – 2.23 for the out-of-sample path at 2,500 bars), because the floor
  is estimated from the dispersion of the trial Sharpes and the CPCV path
  evaluates far fewer configurations per fold than the out-of-sample path's
  internal walk-forward does (75 against 233 trials at 2,500 bars). A lower
  floor is a lower asymptote: the resolution cannot converge onto a level
  below it.

"Is there such a sample size at all?" is answered per path as well. At the
largest rung measured (50,000 bars) the Sharpe floor (SR*) is 0.93
(out-of-sample), 0.87 (walk-forward) and 0.66 (CPCV) -- all below the 2.0
plausibility bound, so all three paths can, in principle, confirm a
plausible effect given enough data. The summary prints the opposite
conclusion ("no sample size would let this path confirm a plausible
effect") only when the floor is above the bound at *every* measured rung.

**That conclusion is a statement about the measured range, and the
measurement says so.** The floor is estimated from trial Sharpes (criterion
2) or benchmark alphas (criterion 5) that are themselves estimated on more
data as the sample grows, so it falls with the sample size; a ladder that
stops before the crossing cannot settle the question, and a conclusion
phrased as "no sample size" claims more than the ladder supports. Measured
on the same fixture, over the same six draws at each rung (three seeds and
both series), the alpha floor (alpha*) of the walk-forward path is above
the 10% bound at every rung up to 10,000 bars and **under** it at 25,000:

| Path | alpha\* at 2,500 bars | at 5,000 | at 10,000 | at 25,000 | at 50,000 | First rung at which *every* draw is inside the alpha bound |
| --- | --- | --- | --- | --- | --- | --- |
| out-of-sample (held-out test window) | 0.0019 – 0.0133 | 0.0185 – 0.0334 | 0.0050 – 0.0361 | 0.0004 – 0.0065 | 0.0003 – 0.0108 | 10,000 bars |
| walk-forward (pooled windows) | 0.0011 – 0.1583 | 0.0026 – 0.1150 | 0.0036 – 0.1047 | 0.0038 – 0.0872 | 0.0047 – 0.0844 | 50,000 bars |
| CPCV (pooled folds) | 0.0106 – 0.4864 | 0.0048 – 0.1228 | 0.0050 – 0.0737 | 0.0024 – 0.0073 | 0.0006 – 0.0159 | 25,000 bars |

The range at each rung is over the six draws; the upper end is the worst
draw, and the flag that says "the floor was above the bound at every
measured rung" is set by that worst draw. So:

- **The absolute conclusion does not survive a larger sample.** On the
  2,500-10,000-bar ladder the walk-forward path's alpha floor is above the
  10% bound at every rung measured, and the summary said "no sample size
  would let this path confirm a plausible alpha". At 25,000 bars the floor
  is 0.0872 on the worst draw -- under the bound -- and at 50,000 bars the
  walk-forward path's minimum confirmable alpha is 0.0125 to 0.0936, under
  the bound on **every** draw. The tool now scopes that conclusion to the
  rungs measured and names the largest one ("no *measured* sample size
  would let this path confirm a plausible alpha (up to 10,000 bars)"), and
  it reports the case the old code dropped: a floor that has come under
  the bound no longer blocks the criterion, and the summary says so.
- **Criterion 5 crosses later than criterion 2 on every path.** The alpha
  floor sets the asymptote the alpha resolution converges onto, and a 10%
  annualized alpha is a much smaller effect than a 2.0 annualized Sharpe,
  so the resolution has to fall further before it clears the bound.
- **The CPCV path's alpha floor is the lowest of the three** and crosses
  first (25,000 bars); the walk-forward path's is the highest and crosses
  last (50,000 bars). The out-of-sample path crosses at 10,000 bars, the
  same rung at which it crosses criterion 2.

The measured ladder behind this table is captured with its provenance --
command, commit, environment and fixture construction -- in
`tests/fixtures/resolution_ladder_2500_to_50000_recapture.json`, and
`tests/test_resolution_vs_sample_size.py` re-measures the 25,000-bar rung
from scratch so the fixture is checked against a fresh run of the framework
rather than against itself.

That fixture is the **single source of truth** for the ladder. The ladder was
measured twice: the pre-driver capture
(`results/resolution_floor/ladder_2500_to_50000.json`) predates the driver
keys, so a summary built from its rows says the driver is "not measurable on
this ladder"; the re-capture is the same measurement carrying the driver's
own numbers with it, and it agrees with the pre-driver capture on every
shared value (max absolute difference 0.0 over 1,080 shared values in 90 path
blocks), so adding the driver moved no number. The pre-driver capture stays
committed as the historical baseline the re-capture is checked against, and
the re-capture's trimmed fixture is the only fixture for this ladder.

A second capture, `tests/fixtures/resolution_ladder_2500_to_10000.json`,
covers the cheap end of the same ladder (2,500 / 5,000 / 10,000 bars, seed
7, both series, all three paths) and **carries the alpha-floor driver** in
every per-path block. It is an independent capture of the cheap end, and it
agrees with the full ladder on every rung they share to floating-point noise
(worst relative difference 6.5e-14).

What this does **not** establish: the crossing points are properties of the
synthetic control fixture and of the shipped configuration, not promises
about a real history. What it does establish is the mechanism -- the paths
differ because they see different out-of-sample series, and the held-out
window is the smallest of them.

### The same curve on a real history

The `--data` path of `scripts/measure_resolution_vs_sample_size.py` measures
the same curve on the longest real history in the repository,
`skills/quantitative-backtesting/assets/example_data/sample_panel_ohlcv.csv`
(1,500 bars, with `sample_benchmark.csv` beside it for the two-benchmark
Deflated Alpha path), as prefixes of 500 / 1,000 / 1,500 bars on all three
paths at the shipped 0.6 / 0.2 / 0.2 split. The capture -- command,
environment, source file and script commit -- is committed in
`results/resolution_floor/ladder_real_500_to_1500.json`, and a trimmed
fixture in `tests/fixtures/resolution_ladder_real_500_to_1500.json` is pinned
by `test_the_real_history_ladder_reports_what_it_measured` in
`tests/test_resolution_vs_sample_size.py`.

| Bars | Path | Smallest confirmable annualized Sharpe | Criterion 2 resolvable? | Smallest confirmable annualized alpha | Criterion 5 resolvable? |
| --- | --- | --- | --- | --- | --- |
| 500 | out-of-sample | not resolvable | No | not resolvable | No |
| 500 | walk-forward | not resolvable | No | not resolvable | No |
| 500 | CPCV | 3.9696 | Yes | not resolvable | No |
| 1,000 | out-of-sample | 3.0586 | Yes | 5.9063 | Yes |
| 1,000 | walk-forward | 2.7493 | Yes | 4.3882 | Yes |
| 1,000 | CPCV | 3.2459 | Yes | 2.5756 | Yes |
| 1,500 | out-of-sample | 2.5806 | Yes | 2.3963 | Yes |
| 1,500 | walk-forward | 2.6348 | Yes | 2.6613 | Yes |
| 1,500 | CPCV | 3.2471 | Yes | 2.7527 | Yes |

At every size measured the smallest confirmable Sharpe is above the 2.0
plausibility bound on every path, and no measured size brought criterion 2
within the bound on every draw measured at that size: `first_size_all_within_bound`
is not set for any path. The mechanism is visible on real data -- the
resolution falls as the prefix grows (2.5806 at 1,500 bars against 3.0586 at
1,000 on the out-of-sample path) -- but the crossing is not reached.

The honest reading: the repository's data cannot settle "is there a sample
size at which criterion 2 can confirm a plausible effect?" on a real history.
The longest rung measured is 1,500 bars; the crossing needs at least
10,000 bars for criterion 2 and 25,000-50,000 bars for criterion 5, lengths
no real history in the repository reaches. The crossing points above are
properties of the synthetic control fixture, not of this history.

#### Why the resolution improves, and where it stops

The minimum detectable Sharpe inverts the Deflated Sharpe z-score, so to
first order

```
mde(annualized) = sqrt(annualization) * [ SR*(per period) + z_target / sqrt(T - 1) ]
```

with `SR*(per period) = std(trial Sharpes) * sqrt(2 ln N)` the framework's own
deflation benchmark, `T` the number of test observations, `N` the number of
parameter trials, and `z_target = 1.2816` the normal quantile for a
p-value of 0.10. Two things follow.

- **The floor is SR\* itself.** No sample size can make the test confirm an
  effect below the expected maximum Sharpe the parameter grid produces from
  luck alone. On this construction SR\* is 0.78-1.78 -- below the 2.0 bound
  -- so the floor is not what blocks criterion 2 here. On the *shipped*
  504-bar sample the floor is 2.0138 -- just above the bound -- so for that
  sample criterion 2 could not confirm a plausible effect at any sample
  size: the 21 configurations its search evaluated were, on their own,
  expected to produce an annualized Sharpe of 2.01 from luck alone. The
  floor is a property of the sample, and it is the number to read before
  asking for more data.
- **The sample size removes the `1 / sqrt(T)` term.** The trial count `N`
  grows with the sample, but only through `sqrt(2 ln N)` (3.5 at `N = 400`,
  4.1 at `N = 4,400`), which does not offset the fall. And the dispersion
  the deflation benchmark is estimated from *does* shrink as the sample
  grows, because the walk-forward training window expands: the trial
  Sharpes of the later windows are estimated on more data and are
  correspondingly more precise. Measured on the no-effect control, the
  pooled trial-Sharpe dispersion falls from 0.47 annualized at 2,000 bars
  to 0.34 at 10,000, while the dispersion of the *last* 25 windows alone is
  already 0.16 at that size.

That is why the curve falls, and why it flattens: the resolution converges
onto the floor rather than onto zero.

#### What sets the alpha floor (alpha*)

The Deflated Alpha floor is not a property of the parameter search; it is the
cross-sectional dispersion of the **benchmark** alphas scaled by the expected
maximum of N draws:

```
alpha* = std(benchmark alphas, ddof=1) * sqrt(2 * ln(N)),   N = number of benchmarks
```

With the shipped two-benchmark set (the strategy's own series as the primary
benchmark and the alternative benchmark) that is `alpha* = 0.8326 * |alpha_strategy - alpha_benchmark|`.

Verified exactly against the framework's own `expected_max_alpha` block (ratio
1.0000) on four measurements (walk-forward path, seed 7, synthetic
positive-control fixture): 10,000 and 50,000 bars, effect and no-effect series.
Measured: effect series at 50,000 bars, strategy alpha 4.70% against benchmark
alpha 13.53% (gap 8.82pp) -> floor 7.35%; no-effect series, -2.71% against
-1.49% (gap 1.23pp) -> floor 1.02%.

Two consequences:

- **The alpha floor tracks the strategy's own edge over the benchmark set, not
  the size of the parameter search.** The Deflated Sharpe floor is set by the
  dispersion of the trial Sharpes (the search); the Deflated Alpha floor is
  set by the spread of the *benchmark* alphas. A wider search does not raise
  it; a bigger edge does.
- **The floor does not go to zero with more data.** Only the estimation noise in
  the two alphas shrinks; the systematic gap survives. That is why the
  walk-forward path's criterion-5 crossing sits at 50,000 bars on this fixture:
  its floor plateaus at 0.084-0.087 rather than falling away, and the alpha
  bound (0.10) is close to it.

The practical reading for a researcher: a *high* alpha floor is not a sign of a
bigger search or a worse test -- it is a sign of a bigger gap between the
strategy and its benchmark set, and it is the number to read before asking for
more data. The fixture is a formula, not a market.

The report carries the driver, so a reader does not have to take the identity on
trust. The per-path block of the measurement reports the strategy's own alpha
(`strategy_alpha`), the benchmark alphas the floor was estimated from
(`benchmark_alphas`) and their dispersion (`benchmark_alpha_std`); the per-path
summary carries the same thing under `alpha_floor_driver`, with the identity
checked against the framework's own `expected_max_alpha` on every measured
draw. When the check fails the report says so: the framework then used its
i.i.d.-normal null fallback, and the floor is set by the sample size rather
than by the benchmark dispersion.

**Measured on the captured ladder.** The re-capture
(`tests/fixtures/resolution_ladder_2500_to_10000.json`) carries the driver
in every per-path block, so a summary built from it explains the floor at
every rung it measured instead of saying the driver cannot be measured.
At the largest rung of that capture (10,000 bars) the floor is set by the
worst of the two draws measured there:

| Path | strategy alpha | benchmark alpha | dispersion (ddof=1) | alpha\* from the dispersion | the framework's own alpha\* |
| --- | --- | --- | --- | --- | --- |
| out-of-sample | 0.4103 | 0.4392 | 0.0204 | 0.0240 | 0.0240 |
| walk-forward | 0.0266 | 0.1053 | 0.0557 | 0.0656 | 0.0656 |
| CPCV | 0.4500 | 0.5091 | 0.0418 | 0.0492 | 0.0492 |

The identity holds on all 18 row-and-path blocks of that capture (three
rungs x two series x three paths). The per-rung summary reports the
dispersion each rung's floor was estimated from
(`per_size_alpha[*].min_benchmark_alpha_std` /
`max_benchmark_alpha_std`), so the driver is readable at every rung and not
only at the largest one.

`tests/test_resolution_vs_sample_size.py` pins the identity against a live
measurement of the framework, so the documented formula and the estimator
cannot drift apart, and against the captured ladder, so the committed
record cannot quietly lose the driver.

**Measured on the full ladder.** The re-capture above stops at 10,000 bars,
so the rungs where the criterion-5 crossings happen -- 25,000 and 50,000
bars -- were still only in the pre-driver capture
(`results/resolution_floor/ladder_2500_to_50000.json`, whose per-path
blocks carry no `strategy_alpha` / `benchmark_alphas`). The whole ladder has
now been re-captured with the current tool, so every rung of it carries the
driver and the framework's own per-criterion status:

- the capture: `results/resolution_floor/ladder_2500_to_50000_recapture.json`
  (`provenance` + `rows` + `summary` -- the tool's own `--json` output);
- the trimmed fixture:
  `tests/fixtures/resolution_ladder_2500_to_50000_recapture.json`
  (`provenance` + `rows`), pinned by
  `test_the_full_ladder_re_capture_carries_the_driver_and_the_status`.

It is the SAME measurement, not a new one: every number the two captures
share is identical (max absolute difference 0.0 over 1,080 shared values in
90 path blocks), so no threshold, no bound, no crossing and no verdict moved
while the explanation was added. The pre-driver capture stays committed as
the numerical baseline.

**One measurement, one fixture.** The pre-driver capture's own trimmed
fixture (`tests/fixtures/resolution_ladder_2500_to_50000.json`) has been
removed. It measured the same ladder and carried neither the driver's
numbers nor the status fields, so a summary built from it reported the
driver as "not measurable on this ladder" -- a statement about that capture,
not about the ladder, and a second record of one measurement that a reader
could mistake for the current one. The pre-driver capture itself stays
committed (carrying the provenance the removed fixture held) and is still
what the re-capture is checked against, so no measurement and no provenance
was lost. `test_the_full_ladder_has_one_fixture` pins the arrangement:
exactly one fixture covers the full ladder, and it is the re-capture.

At the largest rung of the full ladder (50,000 bars) the floor is set by the
worst draw measured there, on each path:

| Path | strategy alpha | benchmark alphas | dispersion (ddof=1) | alpha\* from the dispersion | the framework's own alpha\* |
| --- | --- | --- | --- | --- | --- |
| out-of-sample | 0.3928 | 0.3928 / 0.4057 | 0.0092 | 0.0108 | 0.0108 |
| walk-forward | 0.0460 | 0.0460 / 0.1474 | 0.0717 | 0.0844 | 0.0844 |
| CPCV | -0.0050 | -0.0050 / -0.0241 | 0.0135 | 0.0159 | 0.0159 |

The identity holds on all 90 row-and-path blocks of the capture (five rungs x
three seeds x both series x three paths), and every one of them is a *priced*
draw: `sharpe_status` and `alpha_status` are `resolvable`, with no reason, on
every block. Every floor on this ladder is therefore a measurement, and none
of them is a placeholder zero.

The crossings are the measured ones, and they did not move: criterion 5
(`first_size_all_within_alpha_bound`) is crossed at 10,000 bars on the
out-of-sample path, at 25,000 on CPCV and at 50,000 on the walk-forward path;
criterion 2 (`first_size_all_within_bound`) at 10,000 / 2,500 / 5,000 bars
respectively. The short ladder's falsifiable verdict stands too: on the rungs
up to 10,000 bars the walk-forward alpha floor is still above the 10% bound
(`alpha_floor_beyond_plausible_bound` is `True`), which is exactly what the
longer ladder overturns.

#### A floor that was never measured is not a floor of zero

The floor above is a **measurement**: the framework priced the Deflated Alpha
criterion on that draw and estimated alpha* from the benchmark alphas it
reported. It is not always possible to price that criterion. The framework
records why (`alpha_status` / `alpha_reason` in the per-path block), and the
measurement carries that record instead of re-deriving it.

When the criterion could not be priced, the alpha numbers the block carries
are the degenerate output of the failed pricing, not measurements. On a
zero-volatility draw the strategy's alpha, every benchmark alpha and the
dispersion between them are all exactly zero, so the block's `expected_max_alpha`
is `0.0` -- a **placeholder**, not a measured floor of zero. Read as a
measurement it produces two false statements: that the floor is zero (it was
never estimated), and that the floor "does not block criterion 5" (criterion 5
was never evaluated on that draw).

So the report keeps the two apart:

| | floor measured | floor not measured |
| --- | --- | --- |
| `alpha_floor_at_largest_size` | the floor, at the largest rung whose floor was measured | `None` (never `0.0`) |
| `alpha_floor_beyond_plausible_bound` | `True` / `False` | `None` -- the question was not settled, not answered "no" |
| `alpha_floor_beyond_plausible_bound_at_largest_size` | `True` / `False` | `None` |
| `alpha_floor_measured` | `True` | `False` |
| `alpha_floor_unmeasured_rungs` / `alpha_floor_unmeasured_reason` | empty | the rungs, and the framework's own reason |
| `alpha_floor_driver` | the identity, the dispersion, the check against the framework's own floor | no driver: the identity is not checked on a placeholder draw |
| the printed conclusion | where the floor stands against the bound | "the floor was not measured on this path: the framework could not price the alpha criterion (<reason>)" |

**Measured.** The shipped 504-bar history
(`assets/example_data/sample_ohlcv.csv`, measured with `--data`) is the
reproducer: its CPCV path cannot price the Deflated Alpha criterion on 504
bars, and the framework's own reason is `zero_volatility`. The out-of-sample
and walk-forward paths on the same history price it normally, and their floors
(0.0159 and 0.0650) are reported with their drivers as before.

The rule the report follows is the framework's own status, not the size of the
number: a block whose criterion was priced is a measurement even when the
floor it carries is zero, and a block whose criterion was not priced is a
placeholder whatever it carries. `tests/test_resolution_vs_sample_size.py`
pins both sides.

#### A floor that was never measured is not a floor of zero (criterion 2)

The same distinction applies to the Deflated Sharpe floor (SR*): the framework
records whether it could price the Deflated Sharpe criterion on each draw
(`sharpe_status` / `sharpe_reason` in the per-path block), and the measurement
carries that record instead of re-deriving it.

When the criterion could not be priced, the Sharpe numbers the block carries
are the output of a failed pricing, not measurements. On a 500-bar prefix of
`sample_panel_ohlcv.csv` the out-of-sample and walk-forward paths cannot price
the Deflated Sharpe criterion (`sharpe_status` is `not_applicable`), so their
`expected_max_sharpe` is `None` -- a placeholder, not a measured floor. Read as
a measurement it produces two false statements: that there is a floor (it was
never estimated), and that the floor "does not block criterion 2" (criterion 2
was never evaluated on that draw).

So the report keeps the two apart:

| | floor measured | floor not measured |
| --- | --- | --- |
| `floor_at_largest_size` | the floor, at the largest rung whose floor was measured | `None` (never a number) |
| `floor_beyond_plausible_bound` | `True` / `False` | `None` -- the question was not settled, not answered "no" |
| `floor_beyond_plausible_bound_at_largest_size` | `True` / `False` | `None` |
| `sharpe_floor_measured` | `True` | `False` |
| `sharpe_floor_unmeasured_rungs` / `sharpe_floor_unmeasured_reason` | empty | the rungs, and the framework's own reason |
| the printed conclusion | where the floor stands against the bound | "the Sharpe (SR*) floor was not measured on this path: the framework could not price the Sharpe criterion (<reason>)" |

**Measured.** On the same 500-bar prefix the CPCV path *can* price the
Deflated Sharpe criterion (`sharpe_status` is `resolvable`), so its SR* floor
(1.1318) is still reported as a measurement, with the bound comparison intact.
The out-of-sample and walk-forward paths on the same prefix report their
Sharpe floor as not measured. `tests/test_resolution_vs_sample_size.py`
pins both sides.

The rule the report follows is the framework's own status, not the size of the
number: a block whose criterion was priced is a measurement even when the
floor it carries is below the bound, and a block whose criterion was not
priced is a placeholder whatever it carries.

#### What this does not establish

- **The floor is a property of the sample, not of the framework.** SR* is
  estimated from the dispersion of the trial Sharpes of *this* strategy on
  *this* sample. A strategy or a market whose trial Sharpes are more widely
  dispersed has a higher floor, and for it criterion 2 may never confirm a
  plausible effect. The framework already reports that floor -- it is the
  `expected_max_sharpe` key of the Deflated Sharpe block the summary carries
  under `summary["deflated_sharpe"]` -- so a reader can read it off their
  own run without repeating this measurement.
- **The ladder is measured on the synthetic control fixture.** The numbers
  are properties of a formula and of the decision machinery; the crossing
  point is a property of this construction, not a promise about a real
  history. `--data FILE` measures the same curve on real data.
- **The held-out-fraction sweep is measured on the same fixture, on both
  series.** The sweep's numbers (and the near-tie reported above) are
  properties of this construction too. The sweep measures the fixture, so
  it cannot be combined with `--data`: the combination is refused rather
  than reporting the fixture's numbers under a real history's name.
- **A path's resolution is that path's, not the study's.** The three paths
  are measured on the same sample with their own shipped configurations,
  and each one reports the resolution of the significance test it actually
  runs. The ordering of the crossing points is a statement about the
  mechanism (the held-out window is the smallest of the three
  out-of-sample series); the crossing points themselves are properties of
  this construction.
- **Nothing here changes a verdict.** The measurement is beside the
  pre-registered criteria, exactly like the resolution block itself: no
  threshold, bound, criterion or verdict moves, and the shipped sample's
  output is byte-identical. `tests/test_resolution_vs_sample_size.py` pins
  all three properties, including that the measurement agrees with the
  worked example's own shipped path (so it measures the shipped
  configuration and not a private copy of it), and that every path's block
  is the one the framework itself attaches to that path's summary.

### The primary backtest entry point reports it too

`run_backtest.py` is the framework's main entry point, and it reports the same
block under `metrics["test_resolution"]` -- so a reader of `metrics.json` sees
the resolution of the significance tests that `metrics.json` also carries, not
only the p-values.

The wiring is deliberately narrow: the block is built from the statistics
`calculate_metrics` already attached to the metrics (`deflated_sharpe`, and
`deflated_alpha` for a multi-benchmark run) and inverted on
`results["returns"]` -- **the same series `calculate_metrics` handed to
`deflated_sharpe_ratio`**. The resolution reported is therefore the
resolution of *that* statistic; a mismatch is not silently absorbed but
reported as `not_resolvable` with the reason
`returns_do_not_match_statistic`.

`tests/test_test_resolution.py` pins that the block's
`n_test_observations` is the Deflated Sharpe Ratio's own `n_observations`,
that its `observed_annualized_sharpe` is that statistic's `sharpe_ratio`, and
that a run without `--n-trials` says there is no resolution instead of
staying silent.

### The aggregate Deflated Alpha Ratio is printed next to its resolution

The alpha *resolution* is the resolution of a specific statistic: the
aggregate Deflated Alpha Ratio (the DAR over the benchmark set). The CLIs
printed the resolution but not the statistic it belongs to, so the reader
could not check it. All four CLIs now print the aggregate DAR next to the
resolution:

```
Deflated Alpha Ratio: 0.6329 (p-value 0.3671, expected max alpha 14.87%, 2 benchmarks)
```

The numbers are the ones the artifact already carries under
`summary["deflated_alpha"]`; nothing is recomputed and no reported number
changes. The per-benchmark corrected alpha p-value the CLIs also print is
that benchmark's own DAR p-value -- for the primary benchmark it coincides
with the aggregate's -- so what the aggregate line adds is the ratio itself,
the expected maximum alpha and the benchmark count, none of which the
per-benchmark print carries.


### Pin/criteria consistency guard for benchmark-aware tests

The benchmark-aware falsification tests pin two redundant things: an
`EXPECTED` dict of measured out-of-sample metrics and an `expected_criteria`
dict of boolean verdicts. Every criterion is a threshold comparison of a
metric in `EXPECTED` (`oos_sharpe > 0`, `total_return > benchmark_total_return`,
`deflated_sharpe_pvalue < 0.10`, `benchmark_alpha_pvalue < 0.05`). Refreshing
one without the other makes the test assert a verdict its own pinned evidence
refutes. `regenerate_pins.py` deliberately re-bases metric dicts and structural
counts but never verdict criteria, so this contradiction can reappear after a
re-baseline; it was reconciled by hand in session 116.

`tests/test_pin_criteria_consistency.py` is a static AST guard (standard
library only, no backtests) that checks the redundant pair in every
`test_*benchmark_aware*.py` file which pins both dicts. It also fails if the
statically checkable set drops below 15 files, so the guard cannot silently
become vacuous. Its scope is the `expected_criteria` pattern: tests that pin
metrics inline or build the criteria dict at runtime from the summary are
reported as skipped, not checked. The guard is a consistency check, not a
profitability claim: it never decides whether a strategy is good, only whether
the pinned verdict is the one the pinned numbers imply.

## Market-Impact and Regime Cost Controls

`walk_forward.py` exposes three cost-modeling flags on every panel-capable
subcommand (`walk-forward`, `cpcv`, `out-of-sample`, `monte-carlo`,
`optimize`) through the shared argument parser:

| Flag | Default | Meaning |
| --- | --- | --- |
| `--impact-aggregation` | `panel` | How per-asset market impacts are aggregated into the portfolio cost: `panel` charges the equal-weighted mean of the per-asset impact rates over the whole panel (a period in which only `k` of `n` names trade is charged `1/n` of its traded names' participation); `notional-weighted` uses the dollar-consistent notional-weighted aggregation. See `cost_models.md`, "Market-impact participation (measurement only)". |
| `--regime-cost-multipliers` | `None` | JSON mapping of regime names to multipliers applied to the per-trade commission + slippage cost in that regime (e.g. `{"bear_high_vol": 1.5}`). Regimes not in the mapping fall back to `1.0` (no change). Unset leaves every published number unchanged. |
| `--regime-impact-coefficients` | `None` | JSON mapping of regime names to impact coefficients for regime-aware impact modeling (e.g. `{"bull_high_vol": 0.5, "bear_high_vol": 1.0}`). Regimes not in the mapping fall back to `--impact-coefficient`. Unset leaves every published number unchanged. |

A related function-level parameter, `impact_model` (`"linear"` by default;
`IMPACT_MODEL_TYPES` is `("linear", "sqrt")`), selects the market-impact model
used to price each asset's turnover against its ADV. It is **not** exposed as
a CLI flag; it is set programmatically on the analysis functions. The CLI
only exposes `--impact-coefficient` (the coefficient magnitude) and
`--impact-aggregation` (how impacts are summed).

Regimes are resolved per bar from the strategy's regime series. A regime not
present in a mapping falls back to the neutral value (`1.0` for cost
multipliers, `--impact-coefficient` for impact coefficients), so an incomplete
mapping scales only the regimes it names and leaves the rest unchanged.

These flags change reported costs, capacity, and returns; they are not
measurement-only diagnostics. Default runs (all flags unset) are bit-identical
to runs without them, so they are opt-in and backward compatible.

Coverage:
- `--impact-aggregation` default `panel` is pinned by
  `tests/test_run_backtest.py` (`test_default_impact_aggregation_is_panel`)
  and `tests/test_panel_reference_pinned.py`.
- `--regime-cost-multipliers` default `None` is a bit-identical no-op, guarded
  by `tests/test_regime_cost_multiplier.py`.
- `--regime-impact-coefficients` parsing is covered by
  `tests/test_monte_carlo.py` (`test_monte_carlo_regime_impact_coefficients_parsing`)
  and applied end-to-end by `tests/test_strategy_cost_model.py`.

The CLI renders every flag under `--help` on the `walk-forward` (and
`cpcv`, `out-of-sample`, `monte-carlo`, `optimize`) subcommands.

## Point-in-Time Detector: Below-Threshold False-Negative Regime

`validate_point_in_time` (in `scripts/data_loader.py`) correlates signal
changes with next-period returns and flags a look-ahead violation when
`|corr| > lookahead_threshold` (default `0.3`). The gate is a hard cut: anything
at or below 0.3 passes; anything above aborts in strict mode.

This creates a **false-negative regime**: a look-ahead signal whose next-return
correlation is at or just below the threshold passes the PIT gate yet still
predicts next-period returns, so it can inflate an out-of-sample record when
the PIT gate is disengaged (`walk_forward_analysis(..., validate_pit=False)`)
or when the signal sits below the threshold.

Methodological implication:

- A passing PIT verdict does NOT establish point-in-time correctness. It only
  rules out look-ahead correlations above the threshold.
- Below-threshold look-ahead signals (approximately 0.28–0.30 correlation) can
  still produce materially inflated OOS Sharpe vs. a clean close[t]-based
  signal.
- Honest reporting must treat the PIT gate as a necessary but not sufficient
  control, and verify OOS claims out-of-sample independent of the detector
  verdict.

Evidence:

- `tests/test_pit_threshold_boundary_synthetic.py` — detector-level
  demonstration: PIT gate passes below the 0.3 threshold despite nonzero
  look-ahead correlation (4/4 pass).
- `tests/test_pit_below_threshold_inflates_oos_synthetic.py` — engine-level
  demonstration: on the same deterministic synthetic random-walk panel, a
  look-ahead signal with PIT correlation ≈0.28 (below threshold, gate passes)
  is run through `walk_forward_analysis(..., validate_pit=False)` alongside a
  clean close[t]-based signal; the look-ahead signal produces a higher
  out-of-sample Sharpe (positive inflation; ≈5.82 vs -0.25, ≈6.08 in the
  verified run). Both tests are deterministic (fixed seed), offline, and
  touch no engine, fixture, or pinned-hash file.

Falsifiability criterion: any claim that a strategy "passes PIT, therefore no
look-ahead bias" must report the measured PIT correlation against the threshold;
a passing verdict at ≤0.3 does not by itself support an out-of-sample
profitability claim.
