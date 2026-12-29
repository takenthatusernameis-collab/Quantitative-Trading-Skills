# 2026 OOS Joint Cost × Market-Impact Sensitivity Result — Pre-registered

Pre-registration: `PREREGISTRATION_2026_OOS_JOINT_COST_IMPACT.md`
Primary 2026 record: `results/2026_oos/2026_oos_record.json` (unchanged)
Panel: AAPL vs MSFT, 2020-01-02..2026-12-24 (1754 rows), 2 benchmarks, date-defined split.

## Grid (20 cells: 5 cost levels x 4 impact levels)

Cost ladder (round-trip bps, commission:slippage 2:1):

- L1 (1x): commission 2 bps, slippage 1.00 bps, round trip 3 bps
- L5 (5x): commission 10 bps, slippage 5.00 bps, round trip 15 bps
- L10 (10x): commission 20 bps, slippage 10.00 bps, round trip 30 bps
- L25 (25x): commission 50 bps, slippage 25.00 bps, round trip 75 bps
- L50 (50x): commission 100 bps, slippage 50.00 bps, round trip 150 bps

Impact ladder (cost fixed at 3 bp round trip per cell):

- I05: impact coefficient 0.05
- I10: impact coefficient 0.1
- I20: impact coefficient 0.2
- I50: impact coefficient 0.5

## Cell table (cost levels outer, impact levels inner)

| Cost | Impact | Comm bps | Slip bps | Round-trip bps | Sharpe | Total return | Deflated alpha ratio | Capacity | C1 | C2 | C3 | C4 | Primary rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | I05 | 2 | 1.00 | 3 | 0.7959 | 16.7529% | 0.2597 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L1 | I10 | 2 | 1.00 | 3 | 0.7959 | 16.7526% | 0.2597 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L1 | I20 | 2 | 1.00 | 3 | 0.7959 | 16.7519% | 0.2597 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L1 | I50 | 2 | 1.00 | 3 | 0.7958 | 16.7497% | 0.2597 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L5 | I05 | 10 | 5.00 | 15 | 0.7465 | 15.6378% | 0.2437 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L5 | I10 | 10 | 5.00 | 15 | 0.7465 | 15.6375% | 0.2437 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L5 | I20 | 10 | 5.00 | 15 | 0.7465 | 15.6368% | 0.2437 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L5 | I50 | 10 | 5.00 | 15 | 0.7464 | 15.6346% | 0.2437 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L10 | I05 | 20 | 10.00 | 30 | 0.6845 | 14.2571% | 0.2245 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L10 | I10 | 20 | 10.00 | 30 | 0.6845 | 14.2567% | 0.2245 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L10 | I20 | 20 | 10.00 | 30 | 0.6844 | 14.2560% | 0.2245 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L10 | I50 | 20 | 10.00 | 30 | 0.6843 | 14.2539% | 0.2245 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L25 | I05 | 50 | 25.00 | 75 | 0.4974 | 10.2009% | 0.1730 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L25 | I10 | 50 | 25.00 | 75 | 0.4974 | 10.2006% | 0.1730 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L25 | I20 | 50 | 25.00 | 75 | 0.4973 | 10.1999% | 0.1730 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L25 | I50 | 50 | 25.00 | 75 | 0.4972 | 10.1979% | 0.1730 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L50 | I05 | 100 | 50.00 | 150 | 0.1873 | 3.7202% | 0.1078 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L50 | I10 | 100 | 50.00 | 150 | 0.1873 | 3.7199% | 0.1078 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L50 | I20 | 100 | 50.00 | 150 | 0.1872 | 3.7193% | 0.1078 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| L50 | I50 | 100 | 50.00 | 150 | 0.1871 | 3.7173% | 0.1078 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |

## Capacity observations (descriptive, non-gating)

- Capacity cost-independence (identical across cost levels at each fixed impact): SUPPORTED.
- Capacity non-increasing as impact rises (for each fixed cost): SUPPORTED.

## Pre-registered checks

- **P1 Reproduction ((L1,I10) == committed primary):** SUPPORTED (verdict `NOT SUPPORTED`; all four pinned metrics close: {'sharpe_ratio': True, 'total_return': True, 'deflated_alpha_ratio': True, 'capacity': True}; criterion names match: True).
- **P2 C3 remains binding (FAIL at all 20 cells):** SUPPORTED (C3 PASS cells: none).
- **P3 First C1/C2 flip:** not reached within the grid.
- **P4 Primary record unmodified:** SUPPORTED (SHA-256 `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`).

## Interpretation

Primary 2026 verdict remains NOT SUPPORTED. P2_SUPPORTED means C3 FAILs at every cost × impact cell, i.e. neither cost nor impact, nor their joint extreme, resolves the deflated-alpha underpowering; P2_FALSIFIED means at least one cell flips C3 to PASS and is reported as a falsification of that claim with the cell's DAR and min-detectable alpha. C1/C2 flips are descriptive breakeven findings and do not alter any committed verdict. Capacity is invariant to cost by construction and impact-adjusted by construction; both observations are reported descriptively.

## Limitations

- single pair (AAPL vs MSFT), single 2026 window, price returns only (dividends excluded)
- fixed engine linear impact model with panel aggregation; no fill latency
- capacity is invariant to commission/slippage by construction and impact-adjusted by construction
- 20 cells share one rebuilt panel and one split; not independent out-of-sample draws
- not evidence of profitability, post-selection significance, or production readiness
