# 2026 Total-Return Out-of-Sample Result — Fixed SMA-Crossover Rule

Generated: 2026-12-27T16:50:21.842868Z
Pre-registration: `PREREGISTRATION_2026_OOS_TOTAL_RETURN.md`
Primary total-return 2026 OOS verdict: **NOT SUPPORTED**

| Split | Dates | Rows |
|---|---|---|
| Train | 2020-01-02..2023-12-29 | 1006 |
| Validation | 2024-01-02..2025-12-30 | 501 |
| Test (2026 OOS) | 2026-01-02..2026-12-24 | 247 |

## Primary criteria (2026 test slice, total-return basis)

| Criterion | Passed | Observed |
|---|---|---|
| oos_sharpe_gt_zero | PASS | 0.8092810294836369 |
| oos_total_return_positive | PASS | 0.1704979482024811 |
| deflated_alpha_ratio_gt_threshold | FAIL | 0.25830879501770343 |
| capacity_gt_initial_capital | PASS | 74609839.14400864 |

Net test Sharpe (total return): 0.8092810294836369
Net test total return (total return): 0.1704979482024811
Deflated alpha ratio: 0.25830879501770343
Capacity (raw-price basis): 74609839.14400864
Capacity cross-check (total-return run): 74609839.14400864

## Secondary whole-sample walk-forward (not part of primary verdict)

OOS Sharpe: -0.2589186194900959; total OOS return: -0.10808783137720068; periods: 37

This layer re-selects parameters per window across the full 2020-2026 total-return sample; it is a robustness reading only and is not a pure 2026 OOS estimate.

## Price-only reference

Price-only 2026 verdict: NOT SUPPORTED (Sharpe 0.7959094130553022, total return 0.1675257727571, capacity 74609839.14400864). This record is not modified.

## Limitations

- total returns include dividends; price-only returns exclude them
- single pair (AAPL vs MSFT), single ~1-year test window
- fixed costs/impact; no fill-latency or market-impact sweep in the primary run
- walk-forward is whole-sample with in-window selection (secondary only)
- Yahoo adj_close uses the dividend/split history available at fetch time
- capacity is point-in-time at the window end and is cross-checked on the raw price basis
