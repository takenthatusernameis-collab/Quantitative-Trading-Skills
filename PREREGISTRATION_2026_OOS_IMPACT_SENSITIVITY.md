# Pre-registration — 2026 OOS impact-coefficient (market-impact) sensitivity of the fixed SMA-crossover rule

- Status: PRE-REGISTRATION (frozen before the sensitivity run).
- Date: 2026-12-29.
- Scope: one pre-registered market-impact sensitivity analysis on the committed
  2026 OOS panel. It does not modify, re-run, or replace the primary 2026 record.
  Per the primary pre-registration §6, a different-impact variant is a separate
  pre-registration and is not folded into the primary verdict.

## 1. Question

This session's cost-sensitivity showed commission/slippage up to 50x (150 bp
round trip) are not the binding constraint on the 2026 `NOT SUPPORTED` verdict
(criterion 3, multiple-benchmark deflated-alpha underpowering, already fails at
the advertised cost). The other side of trading-cost realism is market impact,
which moves both net returns and the capacity estimate (C4). Is the primary
verdict attributable to the advertised impact assumption (coefficient 0.1), or
does the binding constraint remain criterion 3 at every impact level?

## 2. Data and rule (frozen, identical to the primary run)

- Panel: AAPL 2020-01-02..2026-12-24 (1754 rows), built by
  `run_2026_oos._build_panels` from the committed 2020-2025 fixtures plus the
  snapshotted 2026 CSVs; snapshot and fixture SHA-256 hashes are verified by
  `run_2026_oos._verify_snapshot_hashes` / `_verify_committed_fixtures`.
- Benchmark set: AAPL (strategy universe) + MSFT (second benchmark), i.e. two
  benchmarks, matching the primary's deflated-alpha setup.
- Strategy: `sma_crossover`, `fast_period=10`, `slow_period=30`, long-only.
- Split: date-defined train 2020-01-02..2023-12-29 (1006 rows),
  validation 2024-01-02..2025-12-30 (501 rows), test 2026-01-02..2026-12-24
  (247 rows). Fractions are realized by
  `run_2026_oos._fractions_for_boundaries`, as in the primary.
- Costs: fixed at the advertised 2 bps commission + 1 bps slippage per round
  trip (3 bp round trip), commission:slippage 2:1, applied per round trip.
- Impact coefficient: ladder below (0.05 / 0.1 / 0.2 / 0.5), linear model
  (engine default), panel aggregation (engine default).
- Initial capital: 100,000. Engine flags: `--run-split test`,
  `--validate-point-in-time`, symbol label `SPY` (the same label the primary
  uses for its AAPL data file).
- Impact model: `linear` (engine default). Impact rate
  `=(position_notional / ADV) * impact_coefficient`.

## 3. Impact ladder (coefficient)

| Level | Impact coefficient | Round-trip cost |
|---|---|---|
| I05 | 0.05 | 3 bp (fixed) |
| I10 | 0.1 | 3 bp (fixed) — equals the primary's advertised impact |
| I20 | 0.2 | 3 bp (fixed) |
| I50 | 0.5 | 3 bp (fixed) |

All four levels use the same data, rule, split, cost, and benchmark set. Order
is fixed as listed. The primary run used impact 0.1, so I10 is the reproduction
level.

## 4. Computed criteria (per level)

Using the engine's `metrics.json` for the test slice:

- C1: `sharpe_ratio > 0`
- C2: `total_return > 0`
- C3: `deflated_alpha.deflated_alpha_ratio > 0.5` (2-benchmark deflated alpha)
- C4: `capacity > 100000`

Impact-aware expectation (descriptive, recorded, not a pass/fail gate): capacity
is non-increasing in the impact coefficient (higher impact → lower or equal
capacity), because the estimated per-trade impact cost rises with participation
and the capacity estimate is impact-adjusted.

Reproduction check (P1): the I10 row must equal the committed primary record
(`results/2026_oos/2026_oos_record.json`) on `sharpe_ratio`,
`total_return`, `deflated_alpha.deflated_alpha_ratio`, and `capacity` within a
relative tolerance of 1e-9, and its verdict must be `NOT SUPPORTED`.

## 5. Pre-registered decision rule

- **P1 Reproduction.** If I10 fails to reproduce the committed primary within
  tolerance, or its verdict is not `NOT SUPPORTED`, the sensitivity is
  invalid: report the failure and make no impact-robustness claim.
- **P2 Impact-robustness across the ladder.** At I05, I20, and I50, each of
  C1..C4 has the same pass/fail status as at I10. If true, the pre-registered
  claim "impact assumptions across 0.05..0.5 are not the binding constraint on
  the primary verdict" is SUPPORTED. If false, report which criterion and
  status changed and at which level; the claim is FALSIFIED. The primary
  verdict remains `NOT SUPPORTED` either way.
- **P3 Descriptive breakeven/first flip.** Report the smallest ladder level at
  which C1 or C2 flips relative to I10, if any; otherwise report `not reached
  within 0.5`. This is descriptive and does not alter the primary verdict,
  any threshold, or any pin.
- **P4 Non-alteration.** This analysis writes only
  `results/2026_oos_impact_sensitivity/*` and this pre-registration. It does not
  modify `results/2026_oos/*`, `results/2026_oos_cost_sensitivity/*`, any
  threshold, pin, fixture, or CLI default. The script asserts the primary
  record's SHA-256 is unchanged at exit.
- **Capacity scaling.** Capacity at each level is recorded; the expected
  non-increasing relationship with impact is checked descriptively and reported
  as supported or contradicted by the observed ladder (it does not gate P1-P4).

## 6. Interpretation limits

- Single pair (AAPL vs MSFT), single 2026 calendar window, price returns only
  (dividends excluded), fixed 3 bp round-trip cost, linear impact model,
  panel aggregation.
- The ladder varies the engine's market-impact coefficient, not commission or
  slippage. Capacity is impact-adjusted by construction and is reported as such.
- C3 is a sample-size/power measure as well as an effect measure; its movement
  with impact is expected and does not by itself indicate a profitable strategy.
- A `SUPPORTED` P2 means the verdict is robust to impact assumptions across
  0.05..0.5 on this one test slice. It is not evidence of profitability,
  statistical significance after all looks, or production readiness.

## 7. Outputs

- `results/2026_oos_impact_sensitivity/2026_oos_impact_sensitivity_record.json`
  — ladder rows, P1/P2/P3/P4 status, first-flip/breakeven description, capacity
  scaling observation, and the pinned I10 reproduction.
- `results/2026_oos_impact_sensitivity/2026_oos_impact_sensitivity_summary.md`.
- Regression guard:
  `skills/quantitative-backtesting/tests/test_2026_oos_impact_sensitivity.py`.

## 8. Stopping conditions

If the 2026 data cannot be rebuilt offline, or P1 fails, the run is reported as
an inconclusive/failed sensitivity and no result is invented. The pre-registered
ladder is not extended, reordered, or re-thresholded after seeing results.
