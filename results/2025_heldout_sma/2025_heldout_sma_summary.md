# 2025 Held-Out Result — Fixed SMA-Crossover Rule

Pre-registration: `PREREGISTRATION_2025_HELDOUT_SMA_CROSSOVER.md`
Primary 2025 held-out verdict: **NOT SUPPORTED**

## Split (date-defined)

| Split | Dates | Rows |
|---|---|---|
| Train | 2020-01-02..2023-12-29 | 1006 |
| Validation | 2024-01-02..2024-12-31 | 252 |
| Test (2025 OOS) | 2025-01-02..2025-12-30 | 249 |
| Total | 2020-01-02..2025-12-30 | 1507 |

## Primary criteria (2025 test slice, fixed rule)

| Criterion | Passed |
|---|---|
| oos_sharpe_gt_zero | PASS |
| oos_total_return_positive | PASS |
| deflated_alpha_ratio_gt_threshold | FAIL |
| capacity_gt_initial_capital | PASS |

## Metrics

Net test Sharpe: 0.2026190391091518
Net test total return: 0.04064942019758555
Benchmark total return: 0.11953272808369286
Alpha: 0.004322632483409334
Deflated alpha ratio: 0.453974025901309 (p=0.546025974098691, benchmarks=2, observations=248)
Capacity: 58073701.96943283
Test observations: 248
Minimum detectable alpha: 0.25582406246348305

## Integrity

2026 primary record SHA-256: `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`
Top-2 held-out dual-momentum SHA-256: `f351f019dfd31b6efbf421bed04dbf713b415a1d0aabaeb429383f40d22958c0`
Top-2 held-out z-score SHA-256: `4eb07703dc6ae01fece6441444eabea3b8ee9804f1d8cfed61a5f46c17419acf`

## Interpretation

Primary 2025 held-out verdict is the conjunction of the four fixed-rule criteria on the 2025 test slice. SUPPORTED means only that those criteria passed under the pre-registered price-only, single-pair, 2-benchmark, fixed-cost assumptions; it is not a profitability, robustness, or production-ready claim. NOT SUPPORTED means at least one primary criterion failed.

## Limitations

- price returns exclude dividends (matches committed 2020-2025 fixtures)
- single pair (AAPL vs MSFT), single ~1-year test window
- fixed costs/impact; no fill-latency or market-impact sweep in the primary run
- 2025 lies inside the 2026 validation window; no parameters were selected there, so the rule remains out-of-sample, but this is not an independent replication of the 2026 protocol and the windows share study history
- walk-forward is excluded from the primary verdict by design

## Reproduction

```
QUANT_ALLOW_HELDOUT=1 /tmp/quant_venv/bin/python run_2025_heldout_sma.py
```
