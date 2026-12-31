# Pre-registration: dimension attribution of the largecap A3 book-capacity flip

Locked before measurement. This is a read-only attribution of the committed
largecap A3-vs-A5 book-capacity difference in the cross-asset TSMOM
backtest-impact isolation. It does not re-run the backtest, change any
committed verdict, threshold, grid, fixture, engine, or CLI default, or assert
profitability, capacity-threshold adequacy, or production readiness.

## Question

The committed isolation record shows largecap A3 (0.05 / 10 bps) recomputing to
a final book capacity of $225,034,502.97 versus $56,258,625.74 for A5
(0.10 / 5 bps), a delta of $168,775,877.23. The prior decomposition established
that this is the linear capacity estimator's dependence on
`max_impact / impact_coefficient` (factor 4) with a $0 book/ADV component, and
that A3 is the only largecap arm with `c8_would_support_all_five = true`.

This analysis answers two remaining questions:

1. **Dimension attribution.** Of the factor 4, how much comes from the
   impact-coefficient dimension and how much from the max-impact dimension? Is
   the A3-vs-A5 delta split evenly, and is any additive dollar split privileged?
2. **Label semantics.** Is the largecap A3 "would support" label a joint
   reparameterization artifact, or does either single-dimension step (A2 or A6)
   already carry it? If the label requires both dimensions jointly, which
   committed criterion is the marginal one?

## Scope and data

- Read-only analysis of committed records:
  - `results/cross_asset_tsmom_backtest_impact_isolation/record.json` (walk-forward recomputed per arm at that arm's impact parameters, `panel_pricing="book"`, max_impact cap active).
  - `results/cross_asset_tsmom_impact_sensitivity/record.json` (fixed-backtest sensitivity; book and walk-forward held at base 0.10 / 5 bps for every arm).
  - `results/cross_asset_tsmom_impact_isolation_decomposition/record.json` (prior decomposition, used only as a consistency cross-check).
- No new data, no re-run, no held-out (`QUANT_ALLOW_HELDOUT` unset), no edits to
  committed JSON, thresholds, grid, fixtures, engine, or CLI defaults.
- Largecap is the attribution class (10 single names; binding asset PG;
  ADV $1,590,556,198.446579; final-book threshold $100M; book OOS-min threshold
  $50M). sector_etf and index_etf are included only as consistency checks for
  the same factor structure and for the global "only one arm would support"
  claim.

## Design: the dimension rectangle

The grid has 9 impact arms per class. The four-arm rectangle used for
dimension attribution is:

| Arm | impact_coefficient | max_impact | `max_impact / coef` |
|---|---:|---:|---:|
| A5 (base) | 0.10 | 5 bps | 0.005 |
| A6 | 0.10 | 10 bps | 0.01 |
| A2 | 0.05 | 5 bps | 0.01 |
| A3 (sensitive) | 0.05 | 10 bps | 0.02 |

- **Coefficient dimension**, fixed at max_impact = 10 bps: A6 (0.10) -> A3
  (0.05). Both share max_impact = 0.001.
- **Max-impact dimension**, fixed at coef = 0.05: A2 (5 bps) -> A3 (10 bps).
  Both share coef = 0.05.
- Base-to-A3 paths: A5 -> A6 (max-impact only) -> A3 (coef only), and
  A5 -> A2 (coef only) -> A3 (max-impact only).

For each of the four committed capacity keys (`final_capacity`,
`final_capacity_book`, `oos_min_capacity`, `oos_min_capacity_book`) and for the
OOS Sharpe, the analysis reports:

- the arm values and the total A3 - A5 delta;
- the per-dimension multiplicative factor (expected 2 and 2 under the linear
  estimator);
- the order-invariant log shares of the total factor ratio (expected 0.5 / 0.5);
- both sequential additive paths and their residual against the total delta;
- the Sharpe delta for each single-dimension step;
- ADV, binding asset, implied turnover, and the capacity-book scaling across the
  rectangle;
- the five committed support criteria per largecap arm and which criterion is
  marginal for the single-dimension arms.

## Frozen decision rule (applied before accepting any result)

The attribution is accepted as **JOINT_REPARAMETRIZATION** only if all of the
following hold:

1. `D1` Dimension isolation: A6 and A3 share max_impact = 0.001 and differ
   only in coef; A2 and A3 share coef = 0.05 and differ only in max_impact; A5
   and A6 share coef = 0.10 and differ only in max_impact; A5 and A2 share
   max_impact = 0.0005 and differ only in coef.
2. `D2` Dimension factors: coef factor (A3/A6) = 2.0 and max-impact factor
   (A3/A2) = 2.0, and total factor (A3/A5) = 4.0, for every capacity key.
3. `D3` Sequential reconciliation: both paths (A5->A6->A3 and A5->A2->A3)
   sum exactly to the A3-A5 delta for every capacity key, with residual within
   `atol=1e-6` or `rtol=1e-12`.
4. `D4` Order-invariant shares: log shares of the total factor ratio are 0.5
   and 0.5 within `1e-12`; the additive dollar split is reported for both paths
   and explicitly marked path-dependent (no privileged split).
5. `D5` Sharpe: every max-impact-only step (A5->A6 and A2->A3) has OOS Sharpe
   delta exactly 0.0; every coef-only step (A5->A2 and A6->A3) has the same
   positive delta, equal to the committed largecap coef-only effect
   (expected `2.9211116567062767e-05` from the isolation record) within
   `1e-15`.
6. `D6` Held book/ADV invariance: ADV and binding asset are identical across
   all 27 arms per class; implied turnover equals `1/n` in every arm; and in
   the largecap rectangle `final_capacity_book(A3) = 2 * final_capacity_book(A2)
   = 2 * final_capacity_book(A6) = 4 * final_capacity_book(A5)`.
7. `D7` Joint-only label: largecap A3 is the only arm among all 27 with
   `c8_would_support_all_five = true`; A2 and A6 are the single-dimension arms
   and both have `c8 = false`; for each of A2/A6 the only failing support
   criterion is the book OOS-min criterion (book OOS-min capacity < $50M), while
   A3 passes all five and its book OOS-min capacity ($58,518,249.15) lies above
   the $50M threshold whereas A2/A6 ($29,259,124.58) lie below it. The
   A3-vs-A2/A6 book OOS-min ratio is 2.0.
8. `D8` Fixed-record consistency: in the fixed record, every arm's book and OOS
   Sharpe equal the A5 base for largecap and for all classes; the fixed largecap
   A3 book equals the fixed A5 book, while the isolation A3 book equals the
   fixed A5 book times the factor 4 and differs from it by the formula
   component exactly.
9. `D9` Prior-decomposition cross-check: the recomputed largecap A3-A5
   `final_capacity_book` decomposition has formula component $168,775,877.2290344,
   book component $0.00, ADV component $0.00, residual $0.00, and matches the
   committed decomposition record.
10. `D10` Committed verdict unchanged: the isolation record's
    `overall_verdict` remains `ISOLATION_SENSITIVE` with
    `overall_first_failure = c3_no_class_arm_would_support`; the committed
    capacity hypothesis verdict remains NOT SUPPORTED.

If any of `D1`-`D10` fails, the result is recorded as `unresolved` with the
failing check named; the analysis does not tune tolerances, thresholds, or the
grid after seeing results. P2/P3 outcomes are results, not errors.

## Reporting

The record will contain the per-arm metrics, the dimension factors and log
shares, both sequential additive paths with residuals, the Sharpe delta matrix,
the held-book/ADV invariance checks, the per-largecap-arm criteria table with
the marginal criterion, the fixed-record consistency checks, and the prior
decomposition cross-check. The summary will state:

- the total delta and its factor decomposition (4 = 2 x 2);
- the order-invariant 50/50 log attribution and the two path-dependent additive
  splits, with the path-dependence caveat;
- that max-impact-only steps change capacity by the factor 2 with zero Sharpe
  change, while coef-only steps change capacity by the factor 2 and change OOS
  Sharpe by the committed coef-only effect;
- that the held book and ADV are invariant and the capacity-book series is an
  estimator output scaling with `max_impact / coef`, not a change in the traded
  book;
- that the A3 would-support label is a joint-reparameterization artifact: it
  requires both dimensions, neither single-dimension arm carries it, and the
  marginal criterion is the book OOS-min threshold, which the joint factor 4
  crosses and the single-dimension factor 2 does not;
- the explicit limits: this is not profitability, capacity-threshold adequacy,
  or production readiness, and the committed verdicts are unchanged.

## Constraints

- Offline/committed fixtures only; no new data; no held-out.
- Do not change thresholds, committed verdicts, JSON, grid, fixtures, engine, or
  CLI defaults.
- Do not tune tolerances or the grid after seeing results.
- Do not commit unless explicitly authorized.
- P2/P3 outcomes are results, not errors.
