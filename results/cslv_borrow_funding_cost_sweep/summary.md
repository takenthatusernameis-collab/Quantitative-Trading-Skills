# CSLV borrow/funding cost sensitivity — result

Signal: `cross_sectional_low_volatility` on the committed `AAPL+MSFT+GOOGL` triple, book-priced.
Lookbacks: [20, 60, 126]; quantiles 0.2/0.35; rebalance M.
Walk-forward: 12/12/12 months, 4 folds.
Risk-free rate used for Sharpe: 2.00% annual.

| rung | borrow/yr | funding/yr | Sharpe | total return | positioned periods | drag vs base (return) | drag vs base (Sharpe) | K1 | K3 |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| 0 | 0.0000 | 0.0000 | -1.2995 | -31.89% | 925 | 0.00% | 0.0000 | PASS | PASS |
| 1 | 0.0100 | 0.0100 | -1.3552 | -33.19% | 925 | 1.30% | 0.0557 | PASS | PASS |
| 2 | 0.0300 | 0.0300 | -1.4666 | -35.71% | 925 | 3.82% | 0.1670 | PASS | PASS |
| 3 | 0.0500 | 0.0500 | -1.5779 | -38.13% | 925 | 6.24% | 0.2783 | PASS | PASS |

## Pre-registered criteria

- K1 non-vacuity: PASS
- K2 discriminating power: PASS
- K3 directional non-improvement: PASS
- K4 advertised-level sign: FAIL
- **Verdict: NOT SUPPORTED**
- First failure: rung 0 / K4_advertised_level_sign

## Per-lookback secondary metrics

| fold | lookback | Sharpe | total return | positioned periods |
|---:|---:|---:|---:|---:|
| 0 | 20 | -2.4890 | -20.45% | 232 |
| 0 | 60 | -1.7874 | -11.02% | 192 |
| 0 | 126 | -1.3631 | -6.14% | 126 |
| 1 | 20 | 0.5577 | 8.90% | 231 |
| 1 | 60 | 0.1838 | 3.51% | 191 |
| 1 | 126 | 0.4214 | 5.68% | 125 |
| 2 | 20 | -1.1961 | -12.08% | 230 |
| 2 | 60 | -1.2267 | -11.04% | 190 |
| 2 | 126 | -1.4185 | -8.76% | 124 |
| 3 | 20 | -3.1963 | -28.86% | 232 |
| 3 | 60 | -2.0063 | -17.65% | 192 |
| 3 | 126 | -1.0736 | -5.98% | 126 |
| 0 | 20 | -2.5513 | -20.93% | 232 |
| 0 | 60 | -1.8547 | -11.46% | 192 |
| 0 | 126 | -1.4181 | -6.45% | 126 |
| 1 | 20 | 0.5121 | 8.23% | 231 |
| 1 | 60 | 0.1414 | 2.99% | 191 |
| 1 | 126 | 0.3868 | 5.33% | 125 |
| 2 | 20 | -1.2474 | -12.61% | 230 |
| 2 | 60 | -1.2734 | -11.48% | 190 |
| 2 | 126 | -1.4608 | -9.06% | 124 |
| 3 | 20 | -3.2513 | -29.29% | 232 |
| 3 | 60 | -2.0547 | -18.07% | 192 |
| 3 | 126 | -1.1185 | -6.29% | 126 |
| 0 | 20 | -2.6759 | -21.89% | 232 |
| 0 | 60 | -1.9892 | -12.36% | 192 |
| 0 | 126 | -1.5280 | -7.07% | 126 |
| 1 | 20 | 0.4210 | 6.93% | 231 |
| 1 | 60 | 0.0568 | 1.96% | 191 |
| 1 | 126 | 0.3177 | 4.64% | 125 |
| 2 | 20 | -1.3499 | -13.66% | 230 |
| 2 | 60 | -1.3670 | -12.36% | 190 |
| 2 | 126 | -1.5452 | -9.65% | 124 |
| 3 | 20 | -3.3613 | -30.15% | 232 |
| 3 | 60 | -2.1514 | -18.89% | 192 |
| 3 | 126 | -1.2082 | -6.91% | 126 |
| 0 | 20 | -2.8004 | -22.84% | 232 |
| 0 | 60 | -2.1236 | -13.24% | 192 |
| 0 | 126 | -1.6377 | -7.68% | 126 |
| 1 | 20 | 0.3299 | 5.63% | 231 |
| 1 | 60 | -0.0278 | 0.94% | 191 |
| 1 | 126 | 0.2486 | 3.96% | 125 |
| 2 | 20 | -1.4525 | -14.70% | 230 |
| 2 | 60 | -1.4605 | -13.24% | 190 |
| 2 | 126 | -1.6295 | -10.24% | 124 |
| 3 | 20 | -3.4713 | -31.00% | 232 |
| 3 | 60 | -2.2481 | -19.71% | 192 |
| 3 | 126 | -1.2979 | -7.52% | 126 |

## Interpretation

Mechanics/robustness check on the committed three-asset sample. Not a profitability, capacity, or market claim. Borrow applies to short legs; funding applies to gross exposure above 1x. With long_quantile 0.2 / short_quantile 0.35 on three assets the book is 1 long / 2 short at 1/3 notional each, so gross exposure is 1x and funding is inert while borrow is live.

The verdict is a recorded pre-registered outcome, not a profitability or robustness claim. A NOT SUPPORTED or NOT DISCRIMINATING result is not suppressed and is not converted by changing the ladder, thresholds, or fixtures.

## Reproduce

```bash
/tmp/quant_venv/bin/python run_cslv_borrow_funding_cost_sweep.py
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_cslv_borrow_funding_cost_sweep_guard.py -q -p no:cacheprovider --tb=short
git diff --check
git status --short
```
