# Decomposition: largecap A3 vs A5 book-capacity inflation

## Headline

- Largecap A3 (0.05 / 10 bps) final book capacity: $225,034,502.97.
- Largecap A5 (0.10 / 5 bps) final book capacity: $56,258,625.74.
- Observed ratio: 4; formula factor: 4; book factor: 1.
- Delta: $168,775,877.23 = formula $168,775,877.23 + book $0.00 + ADV $0.00 (residual $0.00).
- Verdict: **neither** the max_impact position cap binding nor a genuine ADV increase drives the A3 inflation. The entire gap is the linear capacity estimator's dependence on `max_impact / impact_coefficient` (factor 4), with a $0 book/ADV component.

## What was tested

The isolation record recomputes the walk-forward per arm at that arm's impact parameters with `panel_pricing="book"` and the max_impact cap active. The fixed-backtest record holds the walk-forward and book at the base (0.10 / 5 bps) for every arm. This script compares the two records and asks whether the A3 book-capacity increase comes from the cap binding (which would change the held book) or from ADV increasing (which would change ADV).

## Evidence

### 1. Capacity estimator linearity across all 27 arms

Every capacity measure is proportional to `max_impact / impact_coefficient` within each class; the participation-capacity control is constant.

| Class | Max relative spread (proportional keys) | Participation control spread | OK |
|---|---:|---:|:---:|
| sector_etf | 2.22044604925e-16 | 0 | yes |
| index_etf | 2.22044604925e-16 | 0 | yes |
| largecap | 2.22044604925e-16 | 0 | yes |

### 2. Implied basket turnover and constant ADV

For each arm, `max_impact * ADV / (coef * impact_capacity)` recovers the equal-weight basket turnover `1/n`. The binding asset and its ADV are identical across arms.

| Class | Binding asset(s) | ADV relative spread | Implied turnover constant | OK |
|---|---|---:|---:|:---:|
| sector_etf | XLB | 0 | yes | yes |
| index_etf | VNQ | 0 | yes | yes |
| largecap | PG | 0 | yes | yes |

### 3. OOS Sharpe invariance to max_impact

Within each impact-coefficient group, max OOS Sharpe difference across max_impact levels is exactly zero; across coefficients it is positive (the impact-cost effect of the coefficient).

| Class | Max within-coef Sharpe difference | Across-coef spread | OK |
|---|---:|---:|:---:|
| sector_etf | 0 | 0.000285137058582 | yes |
| index_etf | 0 | 0.000241353978744 | yes |
| largecap | 0 | 8.76335175287e-05 | yes |

### 4. Fixed-backtest record comparison

In the fixed record the book is held at base for every arm, so its A3 book equals its A5 book; its full-panel capacity still follows the estimator. In the isolation record the book is recomputed per arm, so A3 book equals the fixed A5 book times the A3/A5 formula factor. The gap between the two A3 book figures is exactly the formula component.

| Class | Fixed A3 book == fixed A5 book | Fixed full-panel == isolation | Isolation A3 book == fixed A5 x factor | Fixed Sharpe held | Isolation A3 Sharpe == A2 | Isolation A3 Sharpe != A5 | OK |
|---|---:|---:|---:|---:|---:|---:|:---:|
| sector_etf | yes | yes | yes | yes | yes | yes | yes |
| index_etf | yes | yes | yes | yes | yes | yes | yes |
| largecap | yes | yes | yes | yes | yes | yes | yes |

### 5. Cap-slack arithmetic

For the equal-weight basket, gross impact capacity equals `n * max_impact * ADV / coef`; at the walk-forward's initial capital the cap-allowed notional is that many times the actual basket notional. The book-capacity ratio to initial capital is a scale indicator; the final-equity-adjusted slack is book_capacity / final_equity, which the committed summary does not record. The exact proportionality and Sharpe invariance above are the direct evidence that the cap never binds.

| Class | Min basket slack at $100k | Max basket slack at $100k | A3 basket slack | A5 basket slack | A3 book capacity / $100k | A5 book capacity / $100k | OK |
|---|---:|---:|---:|---:|---:|---:|:---:|
| sector_etf | 56.8358 | 757.81 | 757.81 | 189.453 | 709.727 | 177.432 | yes |
| index_etf | 29.5464 | 393.952 | 393.952 | 98.4879 | 1210.81 | 302.702 | yes |
| largecap | 238.583 | 3181.11 | 3181.11 | 795.278 | 2250.35 | 562.586 | yes |

## Per-class decomposition

| Class | Key | A3 value | A5 value | Delta | Formula factor | Observed ratio | Book factor | Formula component | Book component | ADV component | Residual | OK |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| sector_etf | final_capacity_book | $70,972,666.03 | $17,743,166.51 | $53,229,499.52 | 4 | 4 | 1 | $53,229,499.52 | $0.00 | $0.00 | $0.00 | yes |
| sector_etf | final_capacity | $75,776,514.65 | $18,944,128.66 | $56,832,385.99 | 4 | 4 | 1 | $56,832,385.99 | $0.00 | $0.00 | $0.00 | yes |
| index_etf | final_capacity_book | $121,080,617.62 | $30,270,154.40 | $90,810,463.21 | 4 | 4 | 1 | $90,810,463.21 | $0.00 | $0.00 | $0.00 | yes |
| index_etf | final_capacity | $39,392,818.10 | $9,848,204.53 | $29,544,613.58 | 4 | 4 | 1 | $29,544,613.58 | $0.00 | $0.00 | $0.00 | yes |
| largecap | final_capacity_book | $225,034,502.97 | $56,258,625.74 | $168,775,877.23 | 4 | 4 | 1 | $168,775,877.23 | $0.00 | $0.00 | $0.00 | yes |
| largecap | final_capacity | $318,092,305.62 | $79,523,076.41 | $238,569,229.22 | 4 | 4 | 1 | $238,569,229.22 | $0.00 | $0.00 | $0.00 | yes |

## Checks

| Check | OK |
|---|:---:|
| estimator_linearity | yes |
| implied_basket_turnover | yes |
| sharpe_invariance | yes |
| decomposition | yes |
| fixed_record_consistency | yes |
| cap_slack_arithmetic | yes |

## Scientific limits

Read-only decomposition of committed artifacts. It does not re-run the backtest, change any verdict, or assert profitability, capacity-threshold adequacy, or production readiness. The capacity estimator's linearity is a property of the linear impact rule; the book/ADV component is zero only because the committed record shows identical books and ADV across arms.
