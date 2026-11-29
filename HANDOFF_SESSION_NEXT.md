# Handoff — Session Next — Cross-sectional momentum on real MSFT/GOOGL pair: SUPPORTED

## What changed (this session)

- Executed `skills/quantitative-backtesting/tests/test_cross_sectional_momentum_hypothesis_real_msft_googl.py` → PASS (test asserts).
- Ran the underlying hypothesis directly to capture full output.

## Quantitative research result

Cross-sectional momentum on committed real MSFT/GOOGL two-asset panel (3 bps round-trip costs):

| Criterion | Result | Detail |
|-----------|--------|--------|
| oos_sharpe_gt_zero | PASS | Sharpe 0.7699 > 0 |
| oos_total_return_positive | PASS | Total return 16.04% > 0 |

**VERDICT: SUPPORTED** (2 of 2 criteria passed).

Cost sweep: SUPPORTED at all cost levels (0bp..10bp); Sharpe degrades 0.8408 -> 0.4837. Sensitivity demonstrated but verdict stable.

Methodology controls: Chronological True, Disjoint True, Point-in-time True. Train/val/test = 904/301/302. Panel pricing book; periods with book 281/301.

## Comparison with triple panel result

- Two-asset (MSFT/GOOGL): SUPPORTED — Sharpe 0.7699, return 16.04%.
- Three-asset (AAPL/MSFT/GOOGL): NOT SUPPORTED — Sharpe -0.0609, return 1.03%.
- Adding AAPL changes falsification outcome: hypothesis SUPPORTED on the pair, falsified on the triple. Likely AAPL dilutes cross-sectional signal; warrants investigation of per-asset contribution and universe selection.

## What remains unresolved

1. Reporting test failures (11 fail + 1 error): matplotlib/backend, pre-existing.
2. Data provenance for real_market_data CSVs (blocked offline).
3. Why adding AAPL flips verdict — next candidate: per-asset contribution / universe-sensitivity analysis.

## One precise next task

Investigate universe sensitivity: run cross-sectional momentum on single-asset-pair subsets (AAPL/MSFT, AAPL/GOOGL) and/or per-asset contribution to determine whether AAPL specifically degrades the signal; record verdicts and compare.

Anchor: `skills/quantitative-backtesting/examples/cross_sectional_momentum_hypothesis.py`; `skills/quantitative-backtesting/assets/example_data/real_market_data/`.

Constraints: offline committed fixtures only; no network; do not commit unless asked; do not weaken validation.
