# Cross-Sectional Momentum: Panel Composition Changes Falsification Outcome

Worked example. Anchor: `skills/quantitative-backtesting/examples/cross_sectional_momentum_hypothesis.py` (FIXTURES list) and its test outputs.

## Hypothesis

A cross-sectional momentum strategy on a committed real-market panel produces positive out-of-sample risk-adjusted returns (Sharpe > 0) and positive out-of-sample total return, net of 3 bps round-trip costs, on the held-out test split.

## Panels compared (committed fixtures only)

- MSFT / GOOGL (pair)
- AAPL / MSFT / GOOGL (triple)

Both run with the same pre-registered parameters (lookback=20, top_quantile=0.5, bottom_quantile=0.5), commission 2 bps + slippage 1 bps, chronological 0.6/0.2/0.2 split, panel pricing "book", point-in-time validation.

## Result: adding AAPL flips the baseline verdict

| Panel | Verdict | Sharpe | Total Return |
|---|---|---|---|
| MSFT/GOOGL | SUPPORTED | 0.7699 | +16.04% |
| AAPL/MSFT/GOOGL | NOT SUPPORTED | -0.0609 | +1.03% |

## Sensitivity summary

- Cost sweep: pair stable SUPPORTED across all levels (frictionless..60bps); triple SUPPORTED only frictionless/1bp, flips to NOT SUPPORTED at advertised 3bps.
- Elevated cost: pair stable SUPPORTED (3/10/30/60bps); triple stable NOT SUPPORTED.
- Parameter sensitivity (6 pre-registered settings): pair stable SUPPORTED across all; triple flips (advertised fails; lookback=10 and lookback=30 pass — not pre-registered as primary).
- Borrow/funding (0..5%/yr): pair stable SUPPORTED; triple stable NOT SUPPORTED, degrades further.
- Benchmark-aware (4 criteria vs MSFT buy-and-hold, 6 trials): both NOT SUPPORTED; pair passes Sharpe only, triple fails all four.

## Lesson

Falsification outcomes are sensitive to panel composition. Adding a third asset (AAPL) whose buy-and-hold strength differs from the existing pair can collapse a passing Sharpe to negative. Robustness must be demonstrated across panels, not asserted from a single universe. A SUPPORTED verdict on one panel does not generalize.

## Reproduce

```bash
python3 skills/quantitative-backtesting/examples/cross_sectional_momentum_hypothesis.py
```

Offline only: committed fixtures under `skills/quantitative-backtesting/assets/example_data/real_market_data/`. No fabricated data. Verdicts are falsification outcomes, not profitability claims.
