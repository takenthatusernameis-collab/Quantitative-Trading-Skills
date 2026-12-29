# 2026 OOS Impact-Coefficient Sensitivity Result — Pre-registered

Pre-registration: `PREREGISTRATION_2026_OOS_IMPACT_SENSITIVITY.md`
Primary 2026 record: `results/2026_oos/2026_oos_record.json` (unchanged)
Panel: AAPL vs MSFT, 2020-01-02..2026-12-24 (1754 rows), 2 benchmarks, fixed cost 3 bp round trip (2 bps commission + 1 bps slippage), linear impact model, panel aggregation, date-defined split.

## Ladder (market-impact coefficient, cost fixed at 3 bp round trip)

| Level | Impact coeff. | Comm bps | Slip bps | Round-trip bps | Sharpe | Total return | Deflated alpha ratio | Capacity | C1 | C2 | C3 | C4 | Primary rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| I05 | 0.05 | 2 | 1.00 | 3 | 0.7959 | 16.7529% | 0.2597 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| I10 | 0.1 | 2 | 1.00 | 3 | 0.7959 | 16.7526% | 0.2597 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| I20 | 0.2 | 2 | 1.00 | 3 | 0.7959 | 16.7519% | 0.2597 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| I50 | 0.5 | 2 | 1.00 | 3 | 0.7958 | 16.7497% | 0.2597 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |

## Capacity scaling with impact (descriptive, non-gating)

- Non-increasing capacity as impact rises: SUPPORTED.
  Levels: ['I05', 'I10', 'I20', 'I50']; capacities: ['149,219,678', '74,609,839', '37,304,920', '14,921,968'].
  I05 -> I10: 149,219,678 -> 74,609,839 (non-increasing).
  I10 -> I20: 74,609,839 -> 37,304,920 (non-increasing).
  I20 -> I50: 37,304,920 -> 14,921,968 (non-increasing).

## Pre-registered checks

- **P1 Reproduction (I10 == committed primary):** SUPPORTED (verdict `NOT SUPPORTED`; all four pinned metrics close: {'sharpe_ratio': True, 'total_return': True, 'deflated_alpha_ratio': True, 'capacity': True}; criterion names match: True).
- **P2 Impact-robustness across 0.05..0.5:** SUPPORTED (levels checked: I05, I20, I50; status changes: none).
- **P3 First C1/C2 flip:** not reached within 0.5.
- **P4 Primary record unmodified:** SUPPORTED (SHA-256 `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`).

## Interpretation

Primary 2026 verdict remains NOT SUPPORTED. P2_SUPPORTED means every criterion status is unchanged from I10 across I05/I20/I50, i.e. impact assumptions across 0.05..0.5 are not the binding constraint; P2_FALSIFIED means at least one criterion status changed, reported as a falsification of that claim. C3's failure is the underpowering/min-detectable-alpha result already documented for the primary; C1/C2 flips at higher impact are descriptive breakeven findings and do not alter any committed verdict.

## Limitations

- single pair (AAPL vs MSFT), single 2026 window, price returns only (dividends excluded)
- fixed advertised cost 3 bp round trip (2 bps commission + 1 bps slippage); ladder varies only impact coefficient
- linear impact model with panel aggregation (engine defaults); no fill latency
- capacity is impact-adjusted by construction and reported descriptively
- not evidence of profitability, post-selection significance, or production readiness
