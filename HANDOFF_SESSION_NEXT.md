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

## Per-asset attribution (comparison evidence for the next task)
- MSFT / GOOGL pair: Sharpe 0.7699, Return +16.04% → SUPPORTED, stable across cost sweep.
- AAPL / GOOGL pair: Sharpe -1.3643, Return -21.89% → NOT SUPPORTED, stable across cost sweep.
- AAPL / MSFT / GOOGL triple: Sharpe -0.0609, Return +1.03% → NOT SUPPORTED.
- Interpretation: the triple's outcome is dominated by the weak AAPL/GOOGL leg; adding GOOGL to the SUPPORTED MSFT/GOOGL pair flips the verdict to NOT SUPPORTED.

## One precise next task
Investigate per-asset attribution and whether a regime-conditional variant rescues the triple:
1. Run `examples/cross_sectional_momentum_hypothesis.py --no-benchmark --data <triple-csv>` on the committed triple panel and on each pair (MSFT/GOOGL, AAPL/GOOGL, AAPL/MSFT) to confirm per-asset Sharpe/return attribution.
2. Inspect `cross_sectional_momentum_hypothesis.py` (e.g., PARAMS, book-pricing, cost sweep) and `run_backtest.py` to identify where the weak leg drags the long/short book.
3. Consider a regime-conditional variant (e.g., gate entries on a trend/volatility regime, or drop the weakest leg) and record whether any pre-registered variant flips the triple to SUPPORTED net of costs.
4. Update HANDOFF_SESSION_NEXT.md with attribution findings; do not claim profitability — verdicts remain falsification outcomes on committed fixtures.

Anchor: `skills/quantitative-backtesting/examples/cross_sectional_momentum_hypothesis.py`.

## Constraints honored
- No live network; committed fixtures only under `skills/quantitative-backtesting/assets/example_data/real_market_data/`.
- No modifications to existing tests, fixtures, or engine code.
- No commits made (per instructions).
- `pytest` unavailable; direct `python3` execution confirmed as the working convention.

(End of file)
