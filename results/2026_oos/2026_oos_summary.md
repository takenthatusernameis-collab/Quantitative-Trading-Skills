# 2026 Out-of-Sample Result — Fixed SMA-Crossover Rule

Generated: 2026-12-27T14:55:51.755223Z
Pre-registration: `PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md`
Primary 2026 OOS verdict: **NOT SUPPORTED**

| Split | Dates | Rows |
|---|---|---|
| Train | 2020-01-02..2023-12-29 | 1006 |
| Validation | 2024-01-02..2025-12-30 | 501 |
| Test (2026 OOS) | 2026-01-02..2026-12-24 | 247 |

## Primary criteria (2026 test slice, fixed rule)

| Criterion | Passed | Observed |
|---|---|---|
| oos_sharpe_gt_zero | PASS |  |
| oos_total_return_positive | PASS |  |
| deflated_alpha_ratio_gt_threshold | FAIL |  |
| capacity_gt_initial_capital | PASS |  |

Net test Sharpe: 0.7959094130553022
Net test total return: 0.1675257727571
Deflated alpha ratio: 0.2597434247268515
Capacity: 74609839.14400864

## Secondary whole-sample walk-forward (not part of primary verdict)

OOS Sharpe: -0.2505569755126071; total OOS return: -0.10188569960677374; periods: 37

This layer re-selects parameters per window across the full 2020-2026 sample; it is a robustness reading only and is not a pure 2026 OOS estimate.

## Limitations

- price returns exclude dividends (matches committed 2020-2025 fixtures)
- single pair (AAPL vs MSFT), single ~1-year test window
- fixed costs/impact; no fill-latency or market-impact sweep in the primary run
- walk-forward is whole-sample with in-window selection (secondary only)
