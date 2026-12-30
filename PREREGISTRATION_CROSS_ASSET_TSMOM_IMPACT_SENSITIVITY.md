# Pre-registration: Cross-Asset TSMOM Capacity Impact-Model Sensitivity

Locked before measurement. This supersedes the earlier CSMOM/sector_etf draft
that was mislabeled with this filename; that draft measured a different
hypothesis (CSMOM on the 9-asset sector ETF panel) and is not used here.

## Question

Is the committed cross-asset class TSMOM result
(`results/cross_asset_tsmom_capacity_hypothesis.json`, overall NOT SUPPORTED)
robust to impact-model tightness, or is the recorded capacity an artifact of
the 0.10 impact coefficient / 5 bps max-impact cap? This is a
capacity/liquidity sensitivity only. It does not re-open, retune, or change
the committed measurement or its verdict, and it is not a profitability or
production-readiness test.

## Scope and data

- Three committed real panels with observable volume: sector_etf (9 ETFs),
  index_etf (6 ETFs), largecap (10 single names). FX is excluded (no volume).
- Strategy: time-series momentum, pre-registered grid lookback in
  {63, 126, 252} x allow_short in {true, false} (6 combos).
- Walk-forward: train 12 / test 12 / step 12 months, `panel_pricing="book"`,
  point-in-time validation on, deflation applied.
- Costs: 2 bps commission + 1 bps slippage, 3%/yr borrow, 3%/yr funding,
  leverage 1.0, short exposure 0.5, max borrow cost drag 5%/yr, max funding
  cost drag 3%/yr.
- Capacity: linear impact model, 20-bar ADV window, 10% max participation,
  3%/yr borrow, 3%/yr funding. The impact grid varies only
  `impact_coefficient` and `max_impact` in `estimate_capacity` and the
  participation sweep. The walk-forward backtest is held at the committed base
  impact parameters (0.10 / 5 bps) for every arm, so the OOS Sharpe and
  book-based capacity are fixed and the grid isolates the capacity estimate.
  Rationale: the engine's book-mode `max_impact` position cap is expensive
  (~6.6x walk-forward time) and was verified non-binding at the base case
  (passing 0.10 / 5 bps to the backtest leaves OOS Sharpe and all base book
  capacity metrics bit-identical). Holding the backtest fixed is the cleaner
  isolation for a capacity-estimate sensitivity. This choice was finalized
  before the 27-arm grid run; base-only reproduction was verified first.

## Grid

- impact_coefficient in {0.05, 0.10, 0.20}
- max_impact in {3, 5, 10} bps (0.0003, 0.0005, 0.0010)
- 9 impact arms: A1 (0.05/3), A2 (0.05/5), A3 (0.05/10), A4 (0.10/3),
  A5 (0.10/5), A6 (0.10/10), A7 (0.20/3), A8 (0.20/5), A9 (0.20/10)
- 3 asset classes x 9 arms = 27 arm-runs.
- Base arm per class is A5 (0.10 / 5 bps).
- Each arm also runs a participation sweep at 5/10/15/20% (fixed across
  arms) to document impact vs participation binding.

## Baseline reproduction contract (A5 must reproduce the committed JSON)

Per class, the A5 arm must match
`results/cross_asset_tsmom_capacity_hypothesis.json` within float tolerance:

| Class | final capacity | oos_min capacity | trend min/median | binding | impact capacity | participation capacity | OOS Sharpe | WF periods | book final / book oos_min / book trend periods |
|---|---|---|---|---|---|---|---|---|---|
| sector_etf | 18,944,128.66339919 | 11,040,227.833068822 | 0.7904602608446366 | XLB | 18,945,256.290105343 | 378,905,125.80210686 | 0.10113978862546957 | 9 | 17,743,166.508083723 / 4,498,262.74579525 / 350 |
| index_etf | 9,848,204.526100246 | 9,333,752.540032282 | 0.6916010905697475 | VNQ | 9,848,790.728750609 | 196,975,814.57501224 | 0.19844286992984236 | 9 | 30,270,154.404035572 / 5,727,831.299454117 / 258 |
| largecap | 79,523,076.40587622 | 28,619,168.707373656 | 0.6026379112281315 | PG | 79,527,809.92232895 | 1,590,556,198.446579 | 0.7985598835991359 | 9 | 56,258,625.74301147 / 14,629,562.288227078 / 376 |

If A5 does not reproduce these, the runner stops before the grid and reports
the mismatch; no grid result is accepted.

## Pre-registered thresholds (per class, from the committed hypothesis)

- sector_etf: final > $50M, oos_min > $25M, trend > 0.5, book final > $50M,
  book oos_min > $25M.
- index_etf: final > $100M, oos_min > $50M, trend > 0.5, book final > $100M,
  book oos_min > $50M.
- largecap: final > $100M, oos_min > $50M, trend > 0.5, book final > $100M,
  book oos_min > $50M.

An arm "would support" the hypothesis only if all five committed criteria
pass (final, oos_min, trend, book final, book oos_min).

## Decision rule (frozen)

Per arm, record:

- c2: impact binds, i.e. impact_capacity < participation_capacity (both finite).
- c3: final capacity is at or below the class final threshold (NOT SUPPORTED on final).
- c4: oos_min capacity is at or below the class oos_min threshold.
- c5: trend min_to_median_ratio > 0.5.
- c6: book final capacity is at or below the class book final threshold.
- c7: book oos_min capacity is at or below the class book oos_min threshold.
- c8: would support all five committed criteria (not c3, not c4, c5, not c6, not c7).

Per class, ROBUST only if all of:

1. c1: A5 reproduces the committed JSON (baseline reproduction contract);
2. c2: impact binds in every arm;
3. c3: no arm would support the hypothesis (no arm clears all five criteria);
4. c4: monotonicity holds — final capacity is non-increasing in
   impact_coefficient at fixed max_impact, and non-decreasing in max_impact at
   fixed impact_coefficient.

Otherwise SENSITIVE, with the first failure named. Overall ROBUST only if all
three classes are ROBUST. The committed NOT SUPPORTED verdict is never changed
by this sensitivity; a SENSITIVE label reports where the conclusion is
configuration-sensitive.

## Outputs

- `results/cross_asset_tsmom_impact_sensitivity/record.json` (machine-readable,
  deterministic; relative paths only so a clean-cwd re-run is byte-identical).
- `results/cross_asset_tsmom_impact_sensitivity/summary.md` (human-readable).
- Regression guard:
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_sensitivity_artifacts_regression.py`.

## Scientific limits

Capacity/liquidity robustness only. Not evidence of profitability,
capacity-threshold adequacy, or production readiness. No held-out evaluation
(`QUANT_ALLOW_HELDOUT` is unset), no new data, no carry proxy or fabricated
data, and no V-number. A ROBUST capacity label is not a trading recommendation.