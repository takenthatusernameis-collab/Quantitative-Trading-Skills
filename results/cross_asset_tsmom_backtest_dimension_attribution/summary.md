# Dimension attribution: largecap A3 vs A5 book-capacity flip

## Headline

- Largecap A3 (0.05 / 10 bps) final book capacity: $225,034,502.97.
- Largecap A5 (0.10 / 5 bps) final book capacity: $56,258,625.74.
- Delta: $168,775,877.23; observed ratio 4; formula factor 4; book factor 1.
- Dimension factors: coef 2, max-impact 2, total 4 (4 = 2 x 2). Log shares: coef 0.5, max-impact 0.5.
- Classification: **joint_reparameterization_threshold_artifact**. The A3 would-support label requires both dimensions jointly; neither single-dimension arm carries it.

## What was tested

The isolation record recomputes the walk-forward per arm at that arm's impact parameters with `panel_pricing="book"` and the max_impact cap active; the fixed-sensitivity record holds the walk-forward and book at base (0.10 / 5 bps) for every arm. The four-arm rectangle A5/A6/A2/A3 isolates the coefficient dimension at fixed 10 bps (A6 -> A3) and the max-impact dimension at fixed 0.05 coefficient (A2 -> A3). The analysis reads committed records only; it does not re-run the backtest.

## Evidence

### 1. Dimension isolation and factors

A6 and A3 share max_impact = 0.001 and differ only in coef; A2 and A3 share coef = 0.05 and differ only in max_impact; A5/A6 share coef 0.10 and differ only in max_impact; A5/A2 share max_impact = 0.0005 and differ only in coef. For every capacity key the observed ratios are 2 (coef), 2 (max-impact), and 4 (total).

| Class | Key | Coef factor | Max-impact factor | Total factor | OK |
|---|---|---:|---:|---:|:---:|
| sector_etf | final_capacity | 2 | 2 | 4 | yes |
| sector_etf | final_capacity_book | 2 | 2 | 4 | yes |
| sector_etf | oos_min_capacity | 2 | 2 | 4 | yes |
| sector_etf | oos_min_capacity_book | 2 | 2 | 4 | yes |
| index_etf | final_capacity | 2 | 2 | 4 | yes |
| index_etf | final_capacity_book | 2 | 2 | 4 | yes |
| index_etf | oos_min_capacity | 2 | 2 | 4 | yes |
| index_etf | oos_min_capacity_book | 2 | 2 | 4 | yes |
| largecap | final_capacity | 2 | 2 | 4 | yes |
| largecap | final_capacity_book | 2 | 2 | 4 | yes |
| largecap | oos_min_capacity | 2 | 2 | 4 | yes |
| largecap | oos_min_capacity_book | 2 | 2 | 4 | yes |

### 2. Sequential additive attribution and path dependence

Both paths reconcile to the total delta. The dimension applied first contributes $56,258,625.74 and the second $112,517,251.49, so the additive split is path-dependent: it swaps which dimension receives which amount, while the multiplicative 2 x 2 and the 50/50 log shares are order-invariant. No additive split is privileged.

| Class | Key | Total delta | Max-then-coef: max / coef / sum / residual | Coef-then-max: coef / max / sum / residual | OK |
|---|---|---:|---:|---:|---:|:---:|
| sector_etf | final_capacity | $56,832,385.99 | $18,944,128.66 / $37,888,257.33 / $56,832,385.99 / $0.00 | $18,944,128.66 / $37,888,257.33 / $56,832,385.99 / $0.00 | yes |
| sector_etf | final_capacity_book | $53,229,499.52 | $17,743,166.51 / $35,486,333.02 / $53,229,499.52 / $0.00 | $17,743,166.51 / $35,486,333.02 / $53,229,499.52 / $0.00 | yes |
| sector_etf | oos_min_capacity | $33,120,683.50 | $11,040,227.83 / $22,080,455.67 / $33,120,683.50 / $0.00 | $11,040,227.83 / $22,080,455.67 / $33,120,683.50 / $0.00 | yes |
| sector_etf | oos_min_capacity_book | $13,494,788.24 | $4,498,262.75 / $8,996,525.49 / $13,494,788.24 / $0.00 | $4,498,262.75 / $8,996,525.49 / $13,494,788.24 / $0.00 | yes |
| index_etf | final_capacity | $29,544,613.58 | $9,848,204.53 / $19,696,409.05 / $29,544,613.58 / $0.00 | $9,848,204.53 / $19,696,409.05 / $29,544,613.58 / $0.00 | yes |
| index_etf | final_capacity_book | $90,810,463.21 | $30,270,154.40 / $60,540,308.81 / $90,810,463.21 / $0.00 | $30,270,154.40 / $60,540,308.81 / $90,810,463.21 / $0.00 | yes |
| index_etf | oos_min_capacity | $28,001,257.62 | $9,333,752.54 / $18,667,505.08 / $28,001,257.62 / $0.00 | $9,333,752.54 / $18,667,505.08 / $28,001,257.62 / $0.00 | yes |
| index_etf | oos_min_capacity_book | $17,183,493.90 | $5,727,831.30 / $11,455,662.60 / $17,183,493.90 / $0.00 | $5,727,831.30 / $11,455,662.60 / $17,183,493.90 / $0.00 | yes |
| largecap | final_capacity | $238,569,229.22 | $79,523,076.41 / $159,046,152.81 / $238,569,229.22 / $0.00 | $79,523,076.41 / $159,046,152.81 / $238,569,229.22 / $0.00 | yes |
| largecap | final_capacity_book | $168,775,877.23 | $56,258,625.74 / $112,517,251.49 / $168,775,877.23 / $0.00 | $56,258,625.74 / $112,517,251.49 / $168,775,877.23 / $0.00 | yes |
| largecap | oos_min_capacity | $85,857,506.12 | $28,619,168.71 / $57,238,337.41 / $85,857,506.12 / $0.00 | $28,619,168.71 / $57,238,337.41 / $85,857,506.12 / $0.00 | yes |
| largecap | oos_min_capacity_book | $43,888,686.86 | $14,629,562.29 / $29,259,124.58 / $43,888,686.86 / $0.00 | $14,629,562.29 / $29,259,124.58 / $43,888,686.86 / $0.00 | yes |

### 3. OOS Sharpe by dimension

Max-impact-only steps have exactly zero Sharpe delta at both coefficient levels. Coef-only steps have the same positive delta at both max-impact levels; for largecap that is +2.9211116567062767e-05, the committed coef-only effect.

| Class | Max-only @0.05 | Max-only @0.10 | Coef-only @5bps | Coef-only @10bps | OK |
|---|---:|---:|---:|---:|:---:|
| sector_etf | 0 | 0 | 9.50457460158e-05 | 9.50457460158e-05 | yes |
| index_etf | 0 | 0 | 8.04513350213e-05 | 8.04513350213e-05 | yes |
| largecap | 0 | 0 | 2.92111165671e-05 | 2.92111165671e-05 | yes |

### 4. Held book and ADV invariance

Across all 27 arms the binding asset and ADV are identical within each class, and implied turnover equals 1/n. In the largecap rectangle the capacity-book series scale as A3 = 2 x A2 = 2 x A6 = 4 x A5 for both final and OOS-min book capacity. The capacity-book series is an estimator output scaling with max_impact / coef; it is not a change in the traded book.

| Class | Binding asset(s) | ADV relative spread | Turnover relative spread | Rectangle scaling OK | OK |
|---|---|---:|---:|---:|:---:|
| sector_etf | XLB | 0 | 0 | n/a | yes |
| index_etf | VNQ | 0 | 2.22044604925e-16 | n/a | yes |
| largecap | PG | 0 | 1.11022302463e-16 | yes | yes |

### 5. Would-support label: joint-only and the marginal criterion

Largecap A3 is the only arm among all 27 with `c8_would_support_all_five = true`. A2 and A6, the single-dimension arms, both fail only the book OOS-min criterion at $29,259,124.58 (< $50,000,000.00); A3 passes all five at $58,518,249.15 (> threshold). The A3/A2/A6 book OOS-min ratio is 2. The label is therefore a joint reparameterization and threshold-proximity artifact.

| Class | Arm | Coef | Max impact | Final | OOS min | Trend | Book final | Book OOS min | Failed criteria | Would support | OK |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|:---:|---:|
| sector_etf | A1 | 0.05 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A2 | 0.05 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A3 | 0.05 | 0.001 | yes | yes | yes | yes | no | book_oos_min | no | yes |
| sector_etf | A4 | 0.1 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A5 | 0.1 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A6 | 0.1 | 0.001 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A7 | 0.2 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A8 | 0.2 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| sector_etf | A9 | 0.2 | 0.001 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A1 | 0.05 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A2 | 0.05 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A3 | 0.05 | 0.001 | no | no | yes | yes | no | final, oos_min, book_oos_min | no | yes |
| index_etf | A4 | 0.1 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A5 | 0.1 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A6 | 0.1 | 0.001 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A7 | 0.2 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A8 | 0.2 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| index_etf | A9 | 0.2 | 0.001 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| largecap | A1 | 0.05 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| largecap | A2 | 0.05 | 0.0005 | yes | yes | yes | yes | no | book_oos_min | no | yes |
| largecap | A3 | 0.05 | 0.001 | yes | yes | yes | yes | yes | none | yes | yes |
| largecap | A4 | 0.1 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| largecap | A5 | 0.1 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| largecap | A6 | 0.1 | 0.001 | yes | yes | yes | yes | no | book_oos_min | no | yes |
| largecap | A7 | 0.2 | 0.0003 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| largecap | A8 | 0.2 | 0.0005 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |
| largecap | A9 | 0.2 | 0.001 | no | no | yes | no | no | final, oos_min, book_final, book_oos_min | no | yes |

### 6. Fixed-record consistency

In the fixed record every arm's book and OOS Sharpe equal the A5 base for all three classes. The fixed largecap A3 book equals the fixed A5 book; the isolation A3 book equals the fixed A5 book times the factor 4, and the gap equals the formula component exactly.

| Class | Fixed A2/A3/A6 book == base | Fixed A2/A3/A6 Sharpe == base | Fixed A3 book == fixed A5 book | Isolation gap == formula component | OK |
|---|---|---:|---:|---:|:---:|
| sector_etf | yes | yes | yes | yes | yes |
| index_etf | yes | yes | yes | yes | yes |
| largecap | yes | yes | yes | yes | yes |

### 7. Prior-decomposition cross-check

The recomputed largecap A3-A5 `final_capacity_book` decomposition is formula $168,775,877.23, book $0.00, ADV $0.00, residual $0.00, and it matches the committed decomposition record: yes.

## Checks

| Check | OK |
|---|:---:|
| d1_dimension_isolation | yes |
| d2_dimension_factors | yes |
| d3_sequential_reconciliation | yes |
| d4_log_shares_50_50 | yes |
| d5_sharpe_dimensions | yes |
| d6_held_book_adv_invariance | yes |
| d7_joint_only_would_support | yes |
| d8_fixed_record_consistency | yes |
| d9_prior_decomposition_cross_check | yes |
| d10_committed_verdict_unchanged | yes |

## Conclusion

The largecap A3 'would support' label is a joint-reparameterization artifact: it requires both the coefficient halving (A6 -> A3) and the max-impact doubling (A2 -> A3). Neither single-dimension arm (A2 or A6) would support; both fail only the book OOS-min criterion at $29,259,124.58, below the $50M threshold, while the joint A3 value of $58,518,249.15 crosses it. The $168,775,877.23 delta is fully the linear capacity estimator's dependence on max_impact / impact_coefficient (factor 4 = 2 x 2); the held book and ADV are invariant, max-impact-only steps have zero OOS Sharpe delta, and coef-only steps have the committed coef-only Sharpe delta of +2.9211116567062767e-05. This is not profitability, capacity-threshold adequacy, or production readiness, and the committed NOT SUPPORTED / ISOLATION_SENSITIVE labels are unchanged.

## Scientific limits

Read-only attribution of committed artifacts. It does not re-run the backtest, change any verdict, threshold, grid, fixture, engine, or CLI default, or assert profitability, capacity-threshold adequacy, or production readiness. The capacity estimator's linearity and the zero book/ADV component are properties of the committed linear impact rule and the identical ADV/held book across arms; the A3 label is a joint reparameterization and threshold-proximity artifact, not a backtest response. The additive dollar split is path-dependent; only the multiplicative factors and log shares are order-invariant.
