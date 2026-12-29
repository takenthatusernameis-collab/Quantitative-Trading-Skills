# Pre-registration — 2026 OOS joint cost × market-impact sensitivity of the fixed SMA-crossover rule

- Status: PRE-REGISTRATION (frozen before the sensitivity run).
- Date: 2026-12-29.
- Scope: one pre-registered joint cost × market-impact sensitivity on the committed 2026 OOS
  panel. It does not modify, re-run, or replace the primary 2026 record.
- Per the primary pre-registration §6, cost/impact variants are separate pre-registrations
  and are not folded into the primary verdict.

## 1. Question

The single-axis cost sweep (up to 150 bp round trip, impact fixed at 0.1) and the
single-axis impact sweep (up to 0.5, cost fixed at 3 bp round trip) each leave C3
(deflated-alpha-ratio > 0.5) FAIL at every level, so neither cost nor impact alone is
the binding constraint on the 2026 `NOT SUPPORTED` verdict. The untested corner is the
joint extreme (150 bp round trip × impact 0.5), plus any cost × impact interaction.

Is the primary 2026 `NOT SUPPORTED` verdict still attributable to criterion 3 under the
joint cost × impact grid, or does any grid cell flip C3 (or C1/C2)?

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
- Initial capital: 100,000. Engine flags: `--run-split test`,
  `--validate-point-in-time`, symbol label `SPY` (the same label the primary uses for
  its AAPL data file).
- Linear market-impact model with panel aggregation (engine defaults); no fill latency.
- Panel rows: built once per run (identical panels across all cells), split fractions
  reused identically across all cells.

## 3. Joint cost × impact ladder (fixed order)

Cost levels (round-trip bps, commission:slippage = 2:1):

| Cost level | Multiple | Commission | Slippage | Round trip |
|---|---|---|---|---|
| L1 | 1x | 2 bps | 1 bps | 3 bps |
| L5 | 5x | 10 bps | 5 bps | 15 bps |
| L10 | 10x | 20 bps | 10 bps | 30 bps |
| L25 | 25x | 50 bps | 25 bps | 75 bps |
| L50 | 50x | 100 bps | 50 bps | 150 bps |

Impact coefficients:

| Impact level | Impact coefficient |
|---|---|
| I05 | 0.05 |
| I10 | 0.1 |
| I20 | 0.2 |
| I50 | 0.5 |

Grid cells: every (cost level × impact level) pair = 20 cells. Fixed order: cost
levels outer (L1, L5, L10, L25, L50), impact levels inner (I05, I10, I20, I50).
Each cell uses the same rebuilt panel, split fractions, benchmark set, and seedless
engine invocation. Cell (L1, I10) is the reproduction anchor: cost 3 bp round trip
and impact 0.1 equal the primary's advertised cost and impact.

## 4. Computed criteria (per cell)

Using the engine's `metrics.json` for the test slice:

- C1: `sharpe_ratio > 0`
- C2: `total_return > 0`
- C3: `deflated_alpha.deflated_alpha_ratio > 0.5` (2-benchmark deflated alpha)
- C4: `capacity > 100000`

Reproduction check (P1): cell (L1, I10) must equal the committed primary record
(`results/2026_oos/2026_oos_record.json`) on `sharpe_ratio`,
`total_return`, `deflated_alpha.deflated_alpha_ratio`, and `capacity` within a
relative tolerance of 1e-9, and its verdict must be `NOT SUPPORTED`.

## 5. Pre-registered decision rules

- **P1 Reproduction.** If cell (L1, I10) fails to reproduce the committed primary
  within tolerance, or its verdict is not `NOT SUPPORTED`, the sensitivity is
  invalid: report the failure and make no robustness claim. This cell is the anchor
  against which all other cells are compared.
- **P2 C3 remains binding (gating).** At all 20 cells, C3 has status FAIL. If true,
  the pre-registered claim "joint cost/impact extremes (3 bp..150 bp round trip ×
  0.05..0.5 impact) do not resolve the deflated-alpha underpowering; criterion 3
  remains the binding constraint" is SUPPORTED. If any cell flips C3 to PASS,
  report the cell, its DAR and min-detectable alpha, and call the claim FALSIFIED.
  The primary verdict remains `NOT SUPPORTED` either way; P2 is descriptive of the
  grid, not a re-vote on the primary.
- **P3 Descriptive first C1/C2 flip.** Report the smallest grid cell (in fixed order)
  at which C1 or C2 flips relative to cell (L1, I10), if any; otherwise report
  `not reached within the grid`. This is descriptive and does not alter the primary
  verdict, any threshold, or any pin.
- **P4 Cost-independence of capacity (descriptive, non-gating).** For each fixed
  impact level, capacity is identical across all 5 cost levels within 1e-9
  (commission/slippage do not move capacity). Across impact levels, capacity is
  non-increasing as impact rises (capacity scales as K/impact under the linear
  panel-aggregation model). Report supported/contradicted descriptively; do not gate
  P1-P3 on it.
- **P5 Non-alteration.** This analysis writes only
  `results/2026_oos_joint_cost_impact/*` and this pre-registration. It does not
  modify `results/2026_oos/*`, `results/2026_oos_cost_sensitivity/*`,
  `results/2026_oos_impact_sensitivity/*`, any threshold, pin, fixture, or CLI
  default. The script asserts the primary record's SHA-256 is unchanged at exit.

## 6. Interpretation limits

- Single pair (AAPL vs MSFT), single 2026 calendar window, price returns only
  (dividends excluded), fixed engine impact model, no fill latency.
- Capacity is invariant to commission/slippage by construction and impact-adjusted by
  construction; C4 movements reflect only impact level, not cost level.
- C3 is a sample-size/power measure as well as an effect measure; a C3 flip at a
  grid cell would be a breakeven/power finding on that cell only, not evidence of
  profitability or production readiness.
- A `SUPPORTED` P2 means criterion 3 remains FAIL across the full joint grid on this
  one test slice; it is not evidence of profitability, statistical significance after
  all looks, or production readiness. A `FALSIFIED` P2 would flag a specific cell and
  its DAR/min-detectable-alpha for follow-up.

## 7. Outputs

- `results/2026_oos_joint_cost_impact/2026_oos_joint_cost_impact_record.json` —
  all 20 grid cells, C1-C4 statuses per cell, P1/P2/P3/P4/P5 status,
  first-flip description, capacity scaling observation, and the pinned (L1, I10)
  reproduction.
- `results/2026_oos_joint_cost_impact/2026_oos_joint_cost_impact_summary.md`.
- Regression guard:
  `skills/quantitative-backtesting/tests/test_2026_oos_joint_cost_impact.py`.

## 8. Stopping conditions

If the 2026 data cannot be rebuilt offline, or P1 fails, the run is reported as an
inconclusive/failed sensitivity and no result is invented. The pre-registered grid
(5 × 4 = 20 cells, fixed order) is not extended, reordered, or re-thresholded after
seeing results.
