# Pre-registration: Cross-Asset TSMOM Backtest-Impact Isolation

Locked before measurement. This supersedes the fixed-walk-forward assumption of
`PREREGISTRATION_CROSS_ASSET_TSMOM_IMPACT_SENSITIVITY.md` for the question below.
The completed fixed-backtest sensitivity is treated as a committed artifact and
is not modified, retuned, or reinterpreted.

## Question

The completed sensitivity varied `impact_coefficient` and `max_impact` only in
the capacity estimate and participation sweep, holding the walk-forward
backtest at the committed base parameters (0.10 / 5 bps) for all 27 arm-runs.
That isolation assumption has not itself been tested.

Does recomputing the walk-forward at each arm's own impact parameters change
any arm's OOS Sharpe, OOS total return, PIT result, book-based final/oos-minimum
capacity, book capacity trend, or committed criteria relative to the fixed
backtest record? In other words, is the fixed-backtest sensitivity's arm-level
book capacity and OOS Sharpe an artifact of holding the backtest fixed?

This is a capacity/liquidity and walk-forward sensitivity only. It is not a
profitability, capacity-threshold adequacy, or production-readiness test, and
it does not reopen, retune, or change the committed measurement or its
`NOT SUPPORTED` verdict.

## Scope and data

- Same three committed real panels with observable volume: sector_etf (9 ETFs),
  index_etf (6 ETFs), largecap (10 single names). FX is excluded (no volume).
- Same strategy and TSMOM grid: `time_series_momentum`, lookback in
  {63, 126, 252} x `allow_short` in {true, false} (6 combos).
- Same walk-forward: train 12 / test 12 / step 12 months,
  `panel_pricing="book"`, point-in-time validation on, deflation applied.
- Same costs: 2 bps commission + 1 bps slippage, 3%/yr borrow, 3%/yr funding,
  leverage 1.0, short exposure 0.5, max borrow cost drag 5%/yr, max funding
  cost drag 3%/yr.
- Same capacity grid: linear impact model, 20-bar ADV window, 10% max
  participation, 3%/yr borrow, 3%/yr funding, plus the fixed 5/10/15/20%
  participation sweep.
- Same 9 impact arms and 3 asset classes: 27 arm-runs. Arm A5 (0.10 / 5 bps)
  is the committed base arm per class.
- The only behavioral change from the fixed sensitivity is that the walk-forward
  is computed per arm at that arm's `(impact_coefficient, max_impact)` instead
  of at the committed base parameters. The non-book capacity analysis and
  participation sweep are also recomputed at the arm's own parameters through
  the shared sensitivity helpers, so each isolation arm is self-contained.

## A5 base-reproduction contract (frozen before the grid)

For each class, the A5 arm must reproduce
`results/cross_asset_tsmom_capacity_hypothesis.json` within float tolerance:

| Class | final capacity | oos_min capacity | trend min/median | binding | impact capacity | participation capacity | OOS Sharpe | WF periods | book final / book oos_min / book trend periods |
|---|---|---|---|---|---|---|---|---|---|
| sector_etf | 18,944,128.66339919 | 11,040,227.833068822 | 0.7904602608446366 | XLB | 18,945,256.290105343 | 378,905,125.80210686 | 0.10113978862546957 | 9 | 17,743,166.508083723 / 4,498,262.74579525 / 350 |
| index_etf | 9,848,204.526100246 | 9,333,752.540032282 | 0.6916010905697475 | VNQ | 9,848,790.728750609 | 196,975,814.57501224 | 0.19844286992984236 | 9 | 30,270,154.404035572 / 5,727,831.299454117 / 258 |
| largecap | 79,523,076.40587622 | 28,619,168.707373656 | 0.6026379112281315 | PG | 79,527,809.92232895 | 1,590,556,198.446579 | 0.7985598835991359 | 9 | 56,258,625.74301147 / 14,629,562.288227078 / 376 |

A5 must also equal the fixed sensitivity record's A5 arm on every compared field.
If A5 does not satisfy this contract, the runner stops before the grid and
reports the mismatch; no grid result is accepted and no grid is tuned.

## Compared fields and tolerance (frozen)

Per arm, the isolation record is compared with the fixed sensitivity record on
exactly these paths (nested paths included):

- `walk_forward.n_periods`, `walk_forward.oos_observations`,
  `walk_forward.oos_sharpe`, `walk_forward.oos_total_return`,
  `walk_forward.pit_passed`
- `capacity_analysis.final_capacity`, `capacity_analysis.oos_min_capacity`,
  `capacity_analysis.capacity_trend` (full object),
  `capacity_analysis.final_capacity_book`,
  `capacity_analysis.oos_min_capacity_book`,
  `capacity_analysis.capacity_book_trend` (full object)
- `checks.c1_baseline_reproduces_base_json` through
  `checks.c8_would_support_all_five` (all eight criteria)

Tolerance, fixed before measurement:

- Finite floats: `math.isclose(..., rel_tol=1e-12, abs_tol=1e-9)`.
- Integers, strings, booleans, and nulls: exact equality; `None == None` only,
  and `None` vs any numeric value is a mismatch.
- Missing keys or list lengths: mismatch.

The tolerance is deliberately tight. A5 must be bit-identical (same engine,
same parameters, same fixtures); any non-base difference is treated as a
material consequence of recomputing the walk-forward, not as a rounding
artifact. Tolerances, the grid, and the decision rule are not changed after
seeing results.

## Decision rule (frozen)

Per arm, `isolation_match` is true iff every compared path is equal within the
frozen tolerance and the recomputed criteria are identical to the fixed record's
criteria (criteria are themselves compared paths).

Per class, `ISOLATION ROBUST` only if all of the following hold, in order:

1. `c1_a5_reproduces_base_json`: the class A5 arm reproduces the committed base
   JSON per the A5 contract.
2. `c2_impact_binds_every_arm`: `c2_impact_binds` is true for every arm.
3. `c3_no_arm_would_support`: no arm has
   `c8_would_support_all_five == true`.
4. `c4_monotonicity`: final capacity is non-increasing in
   `impact_coefficient` at fixed `max_impact`, and non-decreasing in
   `max_impact` at fixed `impact_coefficient`.
5. `c5_all_arms_match_fixed_record`: every arm's `isolation_match` is true.

Otherwise the class is `ISOLATION SENSITIVE`, with the first failing check
named in the order above. Overall `ISOLATION ROBUST` only if all three classes
are `ISOLATION ROBUST`; otherwise overall `ISOLATION SENSITIVE`, with the first
failure named as `<class>:<check>`.

The fixed sensitivity's `ROBUST` capacity label and the committed `NOT
SUPPORTED` verdict are recorded separately and are never changed by this
isolation. A class or overall `ISOLATION SENSITIVE` caused by check 5 (an
isolation mismatch) means the fixed-backtest isolation assumption is material;
it does not by itself change the committed `NOT SUPPORTED` verdict. A
`ISOLATION SENSITIVE` caused by checks 1-4 means the isolation run's own
capacity/result checks failed; the first failure is reported.

Outputs are written only under a new
`results/cross_asset_tsmom_backtest_impact_isolation/` directory
(`record.json` and `summary.md`). The committed base JSON, the fixed sensitivity
record/verdict, all thresholds, grids, fixtures, the engine, and the fixed
sensitivity CLI defaults are not modified. No commit is made unless explicitly
authorized.

## Outputs

- `results/cross_asset_tsmom_backtest_impact_isolation/record.json`
  (machine-readable, deterministic; relative paths only so a clean-cwd re-run
  is byte-identical).
- `results/cross_asset_tsmom_backtest_impact_isolation/summary.md`
  (human-readable).
- Regression guard:
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py`.

The guard pins the isolation record's structure, locked grid/parameters,
comparison contract and tolerance, all 27 arm comparisons (including the first
mismatch path), A5 reproduction of the committed base JSON, recomputed criteria,
per-class/overall decision logic, and CLI byte-for-byte reproducibility in a
clean temporary working directory.

## Scientific limits

Capacity/liquidity and walk-forward sensitivity only. Not evidence of
profitability, capacity-threshold adequacy, or production readiness. No
held-out evaluation (`QUANT_ALLOW_HELDOUT` is unset), no new data, no carry
proxy or fabricated data, and no V-number. A ROBUST isolation label is not a
trading recommendation.

## Execution notes

- Walk-forward recomputation is sequential over 27 arm-runs; each arm-walk-forward
  is expensive (roughly 25s per class-panel in this environment), so the full
  run is expected to take on the order of 10-15 minutes plus capacity estimates.
- P2/P3 outcomes are results, not errors. A deterministic runner/engine defect
  is fixed only if it is a defect in the isolation runner, never to change the
  measured outcome.
- No new data, no held-out evaluation, no fabricated values, and no tuning of
  tolerances, grid, or decision rule after measurement.