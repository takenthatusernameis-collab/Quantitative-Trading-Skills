# Handoff — Session Next — Cross-sectional momentum triple hypothesis executed

## Prior assignment executed
- Ran `skills/quantitative-backtesting/tests/test_cross_sectional_momentum_hypothesis_real_triple_aapl_msft_googl.py` → exit 0 (PASS).
- Captured full output via a driver calling `run_hypothesis_test(...)` on the built AAPL/MSFT/GOOGL triple panel (committed fixtures only, offline).

## Results (evidence)
- Verdict: **NOT SUPPORTED** (hypothesis falsified).
- Criteria: `oos_sharpe_gt_zero` FAIL (Sharpe -0.0609 < 0); `oos_total_return_positive` PASS (1.03% > 0).
- OOS total return 1.03%, annualized 0.86%, max drawdown -9.75%.
- Methodology controls: Chronological True, Disjoint True, Point-in-time validation True. Panel pricing: book (281/301 periods with a book).
- Cost sensitivity: SUPPORTED only at 0bp/1bp (Sharpe 0.0405 / 0.0067); flips to NOT SUPPORTED at 2bp+1bp baseline and above. Directional degradation Sharpe 0.0405 → -0.4687, Return 2.28% → -3.86%.

## Per-asset attribution (verified this session, committed fixtures only, offline)
Driver called `run_hypothesis_test(...)` (baseline criteria: oos_sharpe>0, oos_total_return>0, net of 2bp comm + 1bp slip, book panel pricing, 0.6/0.2/0.2 chronological disjoint split, point-in-time validation) on each committed panel:

| Panel | Sharpe | Total return | Verdict |
|---|---|---|---|
| TRIPLE AAPL/MSFT/GOOGL | -0.0609 | +1.03% | NOT SUPPORTED (sharpe FAIL, return PASS) |
| PAIR MSFT/GOOGL | 0.7699 | +16.04% | SUPPORTED |
| PAIR AAPL/MSFT | 0.5770 | +11.31% | SUPPORTED |
| PAIR AAPL/GOOGL | -1.3643 | -21.89% | NOT SUPPORTED (both criteria FAIL) |

Drag mechanism (strategy_builder.py:_cross_sectional_weight_frame): with top_quantile=bottom_quantile=0.5 on 3 assets, n_long=n_short=2, so the middle-ranked asset is long-and-short and nets to zero; the book reduces to long-best/short-worst at 1/3 each, return (r_best − r_worst)/3 per period. MSFT momentum beats both GOOGL and AAPL (both MSFT pairs SUPPORTED), but the AAPL<->GOOGL cross-sectional relation is strongly anti-predictive in this window (-21.89%, Sharpe -1.364), which dilutes/contaminates the triple into flat (Sharpe -0.061, +1.03%). The triple's NOT SUPPORTED verdict is dominated by the weak AAPL/GOOGL leg.

## Regime-conditional variant (step 3 of the assigned task)
No pre-registered regime-conditional variant for cross-sectional momentum exists in the codebase, so there is no pre-registered variant to run. Dropping the weakest leg post-hoc (e.g., drop GOOGL -> AAPL/MSFT SUPPORTED, or drop AAPL -> MSFT/GOOGL SUPPORTED) is cherry-picking after seeing the out-of-sample results, i.e. data mining / look-ahead, and is NOT a valid rescue of the triple. Verdicts stand as falsification outcomes on committed fixtures, not profitability claims; no post-hoc variant was presented as evidence.

## One precise next task
Run the broader walk-forward family regression (non-protocol-sensitivity) directly with `python3` and confirm no regressions, per the candidate targets in HANDOFF_SESSION_NEXT_EXECUTED.md:
- test_walk_forward_sma_crossover_real_triple_aapl_msft_googl.py
- test_walk_forward_cross_sectional_momentum_real_triple.py
- test_walk_forward_time_series_momentum_real_triple.py
- test_walk_forward_dual_momentum_real_triple_aapl_msft_googl.py
- test_walk_forward_zscore_mean_reversion_real_triple.py
Each must print PASS for every module-level test and exit 0; every recorded verdict must remain NOT SUPPORTED (no cell flips to SUPPORTED). Record results and update HANDOFF_SESSION_NEXT.md.

## Constraints honored
- No live network; committed fixtures only under skills/quantitative-backtesting/assets/example_data/real_market_data/.
- No modifications to existing tests, fixtures, or engine code (this session added no code; only this handoff document was edited).
- No commits made (per instructions).
- pytest unavailable; direct python3 execution confirmed as the working convention.

(End of file)
