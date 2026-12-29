# 2026 OOS Cost-Sensitivity Result — Pre-registered

Pre-registration: `PREREGISTRATION_2026_OOS_COST_SENSITIVITY.md`
Primary 2026 record: `results/2026_oos/2026_oos_record.json` (unchanged)
Panel: AAPL vs MSFT, 2020-01-02..2026-12-24 (1754 rows), 2 benchmarks, impact 0.1, date-defined split.

## Ladder (round-trip costs)

| Level | Multiple | Comm bps | Slip bps | Round-trip bps | Sharpe | Total return | Deflated alpha ratio | Capacity | C1 | C2 | C3 | C4 | Primary rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | 1x | 2 | 1.00 | 3 | 0.7959 | 16.7526% | 0.2597 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L5 | 5x | 10 | 5.00 | 15 | 0.7465 | 15.6375% | 0.2437 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L10 | 10x | 20 | 10.00 | 30 | 0.6845 | 14.2567% | 0.2245 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L25 | 25x | 50 | 25.00 | 75 | 0.4974 | 10.2006% | 0.1730 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L50 | 50x | 100 | 50.00 | 150 | 0.1873 | 3.7199% | 0.1078 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |

## Pre-registered checks

- **P1 Reproduction (L1 == committed primary):** SUPPORTED (verdict `NOT SUPPORTED`; all four pinned metrics close: {'sharpe_ratio': True, 'total_return': True, 'deflated_alpha_ratio': True, 'capacity': True}; criterion names match: True).
- **P2 Cost-robustness through 25x:** SUPPORTED (levels checked: L5, L10, L25; status changes: none).
- **P3 First C1/C2 flip:** not reached within 50x.
- **P4 Primary record unmodified:** SUPPORTED (SHA-256 `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`).

## Interpretation

Primary 2026 verdict remains NOT SUPPORTED. P2_SUPPORTED means every criterion status is unchanged from L1 through L25, i.e. cost assumptions up to 25x are not the binding constraint; P2_FALSIFIED means at least one criterion status changed at or below 25x, which is reported as a falsification of that claim. C3's failure is the underpowering/min-detectable-alpha result already documented for the primary; C1/C2 flips at higher cost are descriptive breakeven findings and do not alter any committed verdict.

## Limitations

- single pair (AAPL vs MSFT), single 2026 window, price returns only (dividends excluded)
- fixed impact coefficient 0.1; no fill latency or market-impact sweep
- ladder varies modeled per-round-trip commission/slippage, not liquidity/market impact
- capacity is invariant to commission/slippage by construction (ADV/impact model)
- not evidence of profitability, post-selection significance, or production readiness
