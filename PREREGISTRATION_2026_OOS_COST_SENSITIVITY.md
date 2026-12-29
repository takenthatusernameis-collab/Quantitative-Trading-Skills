# Pre-registration — 2026 OOS cost-sensitivity of the fixed SMA-crossover rule

- Status: PRE-REGISTRATION (frozen before the sensitivity run).
- Date: 2026-12-29.
- Scope: one pre-registered cost-sensitivity analysis on the committed 2026 OOS
  panel. It does not modify, re-run, or replace the primary 2026 record.
  Per the primary pre-registration §6, a different-cost variant is a separate
  pre-registration and is not folded into the primary verdict.

## 1. Question

Is the primary 2026 `NOT SUPPORTED` verdict attributable to the advertised cost
assumptions (2 bps commission + 1 bps slippage per round trip), or is the
binding constraint the multiple-benchmark deflated-alpha underpowering
(criterion 3) that already fails at the advertised cost?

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
- Impact coefficient: `0.1` fixed at every level. Initial capital: 100,000.
  Engine flags: `--run-split test`, `--validate-point-in-time`, symbol label
  `SPY` (the same label the primary uses for its AAPL data file).
- Costs vary only as commission:slippage = 2:1, applied per round trip.

## 3. Cost ladder (round-trip bps)

| Level | Multiple | Commission | Slippage | Round trip |
|---|---|---|---|---|
| L1 | 1x | 2 bps | 1 bps | 3 bps |
| L5 | 5x | 10 bps | 5 bps | 15 bps |
| L10 | 10x | 20 bps | 10 bps | 30 bps |
| L25 | 25x | 50 bps | 25 bps | 75 bps |
| L50 | 50x | 100 bps | 50 bps | 150 bps |

All five levels use the same data, rule, split, impact coefficient, and
benchmark set. Order is fixed as listed.

## 4. Computed criteria (per level)

Using the engine's `metrics.json` for the test slice:

- C1: `sharpe_ratio > 0`
- C2: `total_return > 0`
- C3: `deflated_alpha.deflated_alpha_ratio > 0.5` (2-benchmark deflated alpha)
- C4: `capacity > 100000`

Reproduction check (P1): the L1 row must equal the committed primary record
(`results/2026_oos/2026_oos_record.json`) on `sharpe_ratio`,
`total_return`, `deflated_alpha.deflated_alpha_ratio`, and `capacity` within a
relative tolerance of 1e-9, and its verdict must be `NOT SUPPORTED`.

## 5. Pre-registered decision rule

- **P1 Reproduction.** If L1 fails to reproduce the committed primary within
  tolerance, or its verdict is not `NOT SUPPORTED`, the sensitivity is
  invalid: report the failure and make no robustness claim.
- **P2 Cost-robustness through 25x.** At L5, L10, and L25, each of C1..C4 has
  the same pass/fail status as at L1. If true, the pre-registered claim
  "cost assumptions up to 25x are not the binding constraint on the primary
  verdict" is SUPPORTED. If false, report which criterion and status changed
  and at which level; the claim is FALSIFIED. The primary verdict remains
  `NOT SUPPORTED` either way.
- **P3 Descriptive breakeven/first flip.** Report the smallest ladder level at
  which C1 or C2 flips relative to L1, if any; otherwise report `not reached
  within 50x`. This is descriptive and does not alter the primary verdict,
  any threshold, or any pin.
- **P4 Non-alteration.** This analysis writes only
  `results/2026_oos_cost_sensitivity/*` and this pre-registration. It does not
  modify `results/2026_oos/*`, any threshold, pin, fixture, or CLI default.
  The script asserts the primary record's SHA-256 is unchanged at exit.

## 6. Interpretation limits

- Single pair (AAPL vs MSFT), single 2026 calendar window, price returns only
  (dividends excluded), fixed impact 0.1, no fill latency or market-impact
  sweep.
- The ladder varies the engine's modeled per-round-trip commission/slippage,
  not a liquidity/market-impact study. Capacity is expected to be invariant to
  commission/slippage and is reported as such, not treated as a cost lever.
- C3 is a sample-size/power measure as well as an effect measure; its movement
  with cost is expected and does not by itself indicate a profitable strategy.
- A `SUPPORTED` P2 means the verdict is robust to cost assumptions up to 25x on
  this one test slice. It is not evidence of profitability, statistical
  significance after all looks, or production readiness.

## 7. Outputs

- `results/2026_oos_cost_sensitivity/2026_oos_cost_sensitivity_record.json` —
  ladder rows, P1/P2/P3/P4 status, first-flip/breakeven description, and the
  pinned L1 reproduction.
- `results/2026_oos_cost_sensitivity/2026_oos_cost_sensitivity_summary.md`.
- Regression guard:
  `skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py`.

## 8. Stopping conditions

If the 2026 data cannot be rebuilt offline, or P1 fails, the run is reported as
an inconclusive/failed sensitivity and no result is invented. The pre-registered
ladder is not extended, reordered, or re-thresholded after seeing results.