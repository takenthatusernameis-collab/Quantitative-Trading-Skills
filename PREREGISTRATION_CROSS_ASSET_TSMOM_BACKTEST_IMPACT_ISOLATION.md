# Pre-registration: Cross-Asset TSMOM Backtest-Impact Isolation

Locked before measurement. This is the backtest-impact-isolation follow-up to
`PREREGISTRATION_CROSS_ASSET_TSMOM_IMPACT_SENSITIVITY.md` (the completed
fixed-backtest impact sensitivity). It does not re-open, retune, or change the
committed measurement or its NOT SUPPORTED verdict, and it is not a
profitability or production-readiness test.

## Question

The completed fixed-backtest sensitivity held the walk-forward backtest at the
committed base impact parameters (0.10 coefficient / 5 bps max impact) for all
nine arms, varying impact only in `estimate_capacity` and the participation
sweep. That isolates the capacity estimate but leaves one isolation assumption
untested: the walk-forward itself (OOS Sharpe, book capacity, book trend) was
not recomputed at each arm's impact parameters.

Is the committed capacity conclusion (impact-binding, no arm would support,
monotonic, ROBUST capacity label) still robust when the walk-forward backtest
is recomputed at each arm's impact parameters, rather than held fixed? This is
a capacity/liquidity isolation sensitivity only.

## Scope and data

- Three committed real panels with observable volume: sector_etf (9 ETFs),
  index_etf (6 ETFs), largecap (10 single names). FX is excluded (no volume).
- Strategy: time-series momentum, pre-registered grid lookback in
  {63, 126, 252} x allow_short in {true, false} (6 combos).
- Walk-forward: train 12 / test 12 / step 12 months, `panel_pricing="book"`,
  point-in-time validation on, deflation applied. **Unlike the fixed-backtest
  sensitivity, the walk-forward is recomputed per arm at that arm's
  `impact_coefficient` and `max_impact`, so the book-mode `max_impact`
  position cap is active in the backtest.**
- Costs: 2 bps commission + 1 bps slippage, 3%/yr borrow, 3%/yr funding,
  leverage 1.0, short exposure 0.5, max borrow cost drag 5%/yr, max funding
  cost drag 3%/yr.
- Capacity: linear impact model, 20-bar ADV window, 10% max participation,
  3%/yr borrow, 3%/yr funding. The impact grid varies `impact_coefficient` and
  `max_impact` in both the walk-forward and `estimate_capacity`/participation
  sweep.
- Comparison reference: the completed fixed-backtest record at
  `results/cross_asset_tsmom_impact_sensitivity/record.json` (committed,
  unmodified).

## Grid

- impact_coefficient in {0.05, 0.10, 0.20}
- max_impact in {3, 5, 10} bps (0.0003, 0.0005, 0.0010)
- 9 impact arms: A1 (0.05/3), A2 (0.05/5), A3 (0.05/10), A4 (0.10/3),
  A5 (0.10/5), A6 (0.10/10), A7 (0.20/3), A8 (0.20/5), A9 (0.20/10)
- 3 asset classes x 9 arms = 27 arm-runs. Each arm's walk-forward runs at
  that arm's impact parameters.
- Base arm per class is A5 (0.10 / 5 bps), equal to the committed base
  impact parameters.
- Each arm also runs a participation sweep at 5/10/15/20% (fixed across
  arms) to document impact vs participation binding.

## Baseline reproduction contract (A5 must reproduce the committed JSON)

Because A5 runs at the committed base impact parameters (0.10 / 5 bps), its
recomputed walk-forward and capacity must reproduce
`results/cross_asset_tsmom_capacity_hypothesis.json` per class within float
tolerance (rtol=1e-12, atol=1e-6), and must match the fixed-backtest
record's A5 arm within the same tolerance. This validates that recomputing at
base parameters equals holding the backtest fixed at base parameters.

Per class, the A5 arm must match
`results/cross_asset_tsmom_capacity_hypothesis.json`:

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

Per arm (walk-forward recomputed at that arm's impact parameters), record:

- c2: impact binds, i.e. impact_capacity < participation_capacity (both finite).
- c3: final capacity is at or below the class final threshold (NOT SUPPORTED on final).
- c4: oos_min capacity is at or below the class oos_min threshold.
- c5: trend min_to_median_ratio > 0.5.
- c6: book final capacity is at or below the class book final threshold.
- c7: book oos_min capacity is at or below the class book oos_min threshold.
- c8: would support all five committed criteria (not c3, not c4, c5, not c6, not c7).

Per class, ISOLATION ROBUST only if all of:

1. c1: A5 reproduces the committed base JSON (baseline reproduction contract).
2. c1b: A5's recomputed walk-forward (OOS Sharpe, final book capacity,
   oos_min book capacity, book trend periods) matches the fixed-backtest
   record's A5 arm within tolerance (rtol=1e-12, atol=1e-6).
3. c2: impact binds in every arm.
4. c3: no arm would support the hypothesis (no arm clears all five criteria).
5. c4: monotonicity holds — final capacity is non-increasing in
   impact_coefficient at fixed max_impact, and non-decreasing in max_impact
   at fixed impact_coefficient.

Otherwise SENSITIVE, with the first failure named (c1, c1b, c2, c3, or c4).
Overall ISOLATION ROBUST only if all three classes are ISOLATION ROBUST.

Non-A5 arms' OOS Sharpe / book capacity / criteria versus the fixed-backtest
record are reported as measured isolation deltas (expected to differ because
the backtest responds to impact parameters); they document the sensitivity
under study and do not by themselves flip the verdict, which rests on (1)-(5).

The committed NOT SUPPORTED verdict is never changed by this sensitivity; an
ISOLATION SENSITIVE label reports where the conclusion is
configuration-sensitive to recomputing the backtest.

## Outputs

- `results/cross_asset_tsmom_backtest_impact_isolation/record.json`
  (machine-readable, deterministic; relative paths only so a clean-cwd re-run
  is byte-identical).
- `results/cross_asset_tsmom_backtest_impact_isolation/summary.md`
  (human-readable, including per-arm isolation deltas vs the fixed record).
- Regression guard:
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py`.

## Scientific limits

Capacity/liquidity isolation robustness only. Not evidence of profitability,
capacity-threshold adequacy, or production readiness. No held-out evaluation
(`QUANT_ALLOW_HELDOUT` is unset), no new data, no carry proxy or fabricated
data, and no V-number. An ISOLATION ROBUST capacity label is not a trading
recommendation.
