# Handoff — Session Next — Cross-sectional momentum on real AAPL/MSFT/GOOGL triple: NOT SUPPORTED

## What changed (this session)

- Executed `skills/quantitative-backtesting/tests/test_cross_sectional_momentum_hypothesis_real_triple_aapl_msft_googl.py` → PASS (test asserts).
- Ran the underlying hypothesis directly to capture full output.

## Quantitative research result

Cross-sectional momentum on committed real AAPL/MSFT/GOOGL 10-year panel (3 bps round-trip costs):

| Criterion | Result | Detail |
|-----------|--------|--------|
| oos_sharpe_gt_zero | FAIL | Sharpe -0.0609 < 0 |
| oos_total_return_positive | PASS | Total return 1.03% > 0 |

**VERDICT: NOT SUPPORTED** (1 of 2 criteria failed).

Cost sweep: SUPPORTED only at 0bp and 1bp cost levels; NOT SUPPORTED at 2bp/1bp, 5bp/2.5bp, 10bp/5bp. Sharpe degrades from 0.0405 to -0.4687. Sensitivity demonstrated.

Methodology controls: Chronological True, Disjoint True, Point-in-time True. Train/val/test = 904/301/302. Panel pricing book; periods with book 281/301.

## What remains unresolved

1. Reporting test failures (11 fail + 1 error): matplotlib/backend, pre-existing.
2. Data provenance for real_market_data CSVs (blocked offline).
3. No SUPPORTED verdicts on committed fixtures — correct methodological behavior.

## One precise next task

Run and document the cross-sectional momentum hypothesis test on the two-asset panel (MSFT/GOOGL) for direct comparison with the triple result:

1. `python3 skills/quantitative-backtesting/tests/test_cross_sectional_momentum_hypothesis_real_msft_googl.py` (and capture `run_hypothesis_test` output).
2. Record verdict and per-criterion pass/fail.
3. Compare to triple result: does adding AAPL change falsification outcome?

Anchor: `skills/quantitative-backtesting/tests/test_cross_sectional_momentum_hypothesis_real_msft_googl.py`; `examples/cross_sectional_momentum_hypothesis.py`.

Constraints: offline committed fixtures only; no network; do not commit unless asked; do not weaken validation.