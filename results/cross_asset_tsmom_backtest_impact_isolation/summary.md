# Cross-Asset TSMOM Backtest-Impact Isolation Sensitivity

Pre-registration: `PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md`
Base experiment: `results/cross_asset_tsmom_capacity_hypothesis.json`
Fixed backtest record: `results/cross_asset_tsmom_impact_sensitivity/record.json`
Grid: 9 impact arms x 3 classes = 27 arm-runs

## Design

The walk-forward backtest is recomputed per arm at that arm's `impact_coefficient` x `max_impact` (panel_pricing=`book`, max_impact cap active), unlike the completed fixed-backtest sensitivity which held the backtest at the committed base (0.10 / 5 bps) for all arms.

## Fixed parameters

- Strategy: `time_series_momentum` (TSMOM grid {"allow_short": [true, false], "lookback": [63, 126, 252]}, 6 combos)
- Costs: commission 0.0002, slippage 0.0001, borrow 0.03, funding 0.03, pricing `book`
- Capacity: linear impact, 20-bar ADV, 10% max participation, leverage 1.0, short exposure 0.5
- Walk-forward: 12/12/12 months (recomputed per arm)
- Participation sweep levels: [0.05, 0.1, 0.15, 0.2]
- Match tolerance: rtol=1e-12, atol=1e-06

## Arm results

| Class | Arm | coef | maxImp(bps) | final capacity | oos_min capacity | trend | binding | impact capacity | participation capacity | would support | impact binds | A5 matches fixed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sector_etf | A1 | 0.05 | 2.9999999999999996 | $22,732,954 | $13,248,273 | 0.790 | XLB | $22,734,308 | $378,905,126 | False | True |  |
| sector_etf | A2 | 0.05 | 5.0 | $37,888,257 | $22,080,456 | 0.790 | XLB | $37,890,513 | $378,905,126 | False | True |  |
| sector_etf | A3 | 0.05 | 10.0 | $75,776,515 | $44,160,911 | 0.790 | XLB | $75,781,025 | $378,905,126 | False | True |  |
| sector_etf | A4 | 0.1 | 2.9999999999999996 | $11,366,477 | $6,624,137 | 0.790 | XLB | $11,367,154 | $378,905,126 | False | True |  |
| sector_etf | A5 | 0.1 | 5.0 | $18,944,129 | $11,040,228 | 0.790 | XLB | $18,945,256 | $378,905,126 | False | True | True |
| sector_etf | A6 | 0.1 | 10.0 | $37,888,257 | $22,080,456 | 0.790 | XLB | $37,890,513 | $378,905,126 | False | True |  |
| sector_etf | A7 | 0.2 | 2.9999999999999996 | $5,683,239 | $3,312,068 | 0.790 | XLB | $5,683,577 | $378,905,126 | False | True |  |
| sector_etf | A8 | 0.2 | 5.0 | $9,472,064 | $5,520,114 | 0.790 | XLB | $9,472,628 | $378,905,126 | False | True |  |
| sector_etf | A9 | 0.2 | 10.0 | $18,944,129 | $11,040,228 | 0.790 | XLB | $18,945,256 | $378,905,126 | False | True |  |
| index_etf | A1 | 0.05 | 2.9999999999999996 | $11,817,845 | $11,200,503 | 0.692 | VNQ | $11,818,549 | $196,975,815 | False | True |  |
| index_etf | A2 | 0.05 | 5.0 | $19,696,409 | $18,667,505 | 0.692 | VNQ | $19,697,581 | $196,975,815 | False | True |  |
| index_etf | A3 | 0.05 | 10.0 | $39,392,818 | $37,335,010 | 0.692 | VNQ | $39,395,163 | $196,975,815 | False | True |  |
| index_etf | A4 | 0.1 | 2.9999999999999996 | $5,908,923 | $5,600,252 | 0.692 | VNQ | $5,909,274 | $196,975,815 | False | True |  |
| index_etf | A5 | 0.1 | 5.0 | $9,848,205 | $9,333,753 | 0.692 | VNQ | $9,848,791 | $196,975,815 | False | True | True |
| index_etf | A6 | 0.1 | 10.0 | $19,696,409 | $18,667,505 | 0.692 | VNQ | $19,697,581 | $196,975,815 | False | True |  |
| index_etf | A7 | 0.2 | 2.9999999999999996 | $2,954,461 | $2,800,126 | 0.692 | VNQ | $2,954,637 | $196,975,815 | False | True |  |
| index_etf | A8 | 0.2 | 5.0 | $4,924,102 | $4,666,876 | 0.692 | VNQ | $4,924,395 | $196,975,815 | False | True |  |
| index_etf | A9 | 0.2 | 10.0 | $9,848,205 | $9,333,753 | 0.692 | VNQ | $9,848,791 | $196,975,815 | False | True |  |
| largecap | A1 | 0.05 | 2.9999999999999996 | $95,427,692 | $34,343,002 | 0.603 | PG | $95,433,372 | $1,590,556,198 | False | True |  |
| largecap | A2 | 0.05 | 5.0 | $159,046,153 | $57,238,337 | 0.603 | PG | $159,055,620 | $1,590,556,198 | False | True |  |
| largecap | A3 | 0.05 | 10.0 | $318,092,306 | $114,476,675 | 0.603 | PG | $318,111,240 | $1,590,556,198 | True | True |  |
| largecap | A4 | 0.1 | 2.9999999999999996 | $47,713,846 | $17,171,501 | 0.603 | PG | $47,716,686 | $1,590,556,198 | False | True |  |
| largecap | A5 | 0.1 | 5.0 | $79,523,076 | $28,619,169 | 0.603 | PG | $79,527,810 | $1,590,556,198 | False | True | True |
| largecap | A6 | 0.1 | 10.0 | $159,046,153 | $57,238,337 | 0.603 | PG | $159,055,620 | $1,590,556,198 | False | True |  |
| largecap | A7 | 0.2 | 2.9999999999999996 | $23,856,923 | $8,585,751 | 0.603 | PG | $23,858,343 | $1,590,556,198 | False | True |  |
| largecap | A8 | 0.2 | 5.0 | $39,761,538 | $14,309,584 | 0.603 | PG | $39,763,905 | $1,590,556,198 | False | True |  |
| largecap | A9 | 0.2 | 10.0 | $79,523,076 | $28,619,169 | 0.603 | PG | $79,527,810 | $1,590,556,198 | False | True |  |

## Per-class verdicts

### `sector_etf` — ISOLATION_ROBUST

- Checks: `{"c1_baseline_reproduces_base_json": true, "c1b_a5_matches_fixed_record": true, "c2_impact_binds_every_arm": true, "c3_no_arm_would_support": true, "c4_monotonicity": true}`
- First failure: `None`
- Monotonicity: `{"c5_monotonicity": true, "details": [{"dimension": "impact_coefficient", "fixed": "max_impact=0.0003", "from": 0.05, "from_capacity": 22732954.396079026, "non_increasing": true, "to": 0.1, "to_capacity": 11366477.198039513}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0003", "from": 0.1, "from_capacity": 11366477.198039513, "non_increasing": true, "to": 0.2, "to_capacity": 5683238.599019757}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0005", "from": 0.05, "from_capacity": 37888257.32679838, "non_increasing": true, "to": 0.1, "to_capacity": 18944128.66339919}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0005", "from": 0.1, "from_capacity": 18944128.66339919, "non_increasing": true, "to": 0.2, "to_capacity": 9472064.331699595}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.001", "from": 0.05, "from_capacity": 75776514.65359676, "non_increasing": true, "to": 0.1, "to_capacity": 37888257.32679838}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.001", "from": 0.1, "from_capacity": 37888257.32679838, "non_increasing": true, "to": 0.2, "to_capacity": 18944128.66339919}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.05", "from": 0.0003, "from_capacity": 22732954.396079026, "non_decreasing": true, "to": 0.0005, "to_capacity": 37888257.32679838}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.05", "from": 0.0005, "from_capacity": 37888257.32679838, "non_decreasing": true, "to": 0.001, "to_capacity": 75776514.65359676}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.1", "from": 0.0003, "from_capacity": 11366477.198039513, "non_decreasing": true, "to": 0.0005, "to_capacity": 18944128.66339919}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.1", "from": 0.0005, "from_capacity": 18944128.66339919, "non_decreasing": true, "to": 0.001, "to_capacity": 37888257.32679838}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.2", "from": 0.0003, "from_capacity"`

### `index_etf` — ISOLATION_ROBUST

- Checks: `{"c1_baseline_reproduces_base_json": true, "c1b_a5_matches_fixed_record": true, "c2_impact_binds_every_arm": true, "c3_no_arm_would_support": true, "c4_monotonicity": true}`
- First failure: `None`
- Monotonicity: `{"c5_monotonicity": true, "details": [{"dimension": "impact_coefficient", "fixed": "max_impact=0.0003", "from": 0.05, "from_capacity": 11817845.431320295, "non_increasing": true, "to": 0.1, "to_capacity": 5908922.715660147}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0003", "from": 0.1, "from_capacity": 5908922.715660147, "non_increasing": true, "to": 0.2, "to_capacity": 2954461.3578300737}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0005", "from": 0.05, "from_capacity": 19696409.052200492, "non_increasing": true, "to": 0.1, "to_capacity": 9848204.526100246}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0005", "from": 0.1, "from_capacity": 9848204.526100246, "non_increasing": true, "to": 0.2, "to_capacity": 4924102.263050123}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.001", "from": 0.05, "from_capacity": 39392818.104400985, "non_increasing": true, "to": 0.1, "to_capacity": 19696409.052200492}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.001", "from": 0.1, "from_capacity": 19696409.052200492, "non_increasing": true, "to": 0.2, "to_capacity": 9848204.526100246}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.05", "from": 0.0003, "from_capacity": 11817845.431320295, "non_decreasing": true, "to": 0.0005, "to_capacity": 19696409.052200492}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.05", "from": 0.0005, "from_capacity": 19696409.052200492, "non_decreasing": true, "to": 0.001, "to_capacity": 39392818.104400985}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.1", "from": 0.0003, "from_capacity": 5908922.715660147, "non_decreasing": true, "to": 0.0005, "to_capacity": 9848204.526100246}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.1", "from": 0.0005, "from_capacity": 9848204.526100246, "non_decreasing": true, "to": 0.001, "to_capacity": 19696409.052200492}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.2", "from": 0.0003, "from_cap`

### `largecap` — ISOLATION_SENSITIVE

- Checks: `{"c1_baseline_reproduces_base_json": true, "c1b_a5_matches_fixed_record": true, "c2_impact_binds_every_arm": true, "c3_no_arm_would_support": false, "c4_monotonicity": true}`
- First failure: `c3_no_arm_would_support`
- Monotonicity: `{"c5_monotonicity": true, "details": [{"dimension": "impact_coefficient", "fixed": "max_impact=0.0003", "from": 0.05, "from_capacity": 95427691.68705146, "non_increasing": true, "to": 0.1, "to_capacity": 47713845.84352573}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0003", "from": 0.1, "from_capacity": 47713845.84352573, "non_increasing": true, "to": 0.2, "to_capacity": 23856922.921762865}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0005", "from": 0.05, "from_capacity": 159046152.81175244, "non_increasing": true, "to": 0.1, "to_capacity": 79523076.40587622}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.0005", "from": 0.1, "from_capacity": 79523076.40587622, "non_increasing": true, "to": 0.2, "to_capacity": 39761538.20293811}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.001", "from": 0.05, "from_capacity": 318092305.6235049, "non_increasing": true, "to": 0.1, "to_capacity": 159046152.81175244}, {"dimension": "impact_coefficient", "fixed": "max_impact=0.001", "from": 0.1, "from_capacity": 159046152.81175244, "non_increasing": true, "to": 0.2, "to_capacity": 79523076.40587622}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.05", "from": 0.0003, "from_capacity": 95427691.68705146, "non_decreasing": true, "to": 0.0005, "to_capacity": 159046152.81175244}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.05", "from": 0.0005, "from_capacity": 159046152.81175244, "non_decreasing": true, "to": 0.001, "to_capacity": 318092305.6235049}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.1", "from": 0.0003, "from_capacity": 47713845.84352573, "non_decreasing": true, "to": 0.0005, "to_capacity": 79523076.40587622}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.1", "from": 0.0005, "from_capacity": 79523076.40587622, "non_decreasing": true, "to": 0.001, "to_capacity": 159046152.81175244}, {"dimension": "max_impact", "fixed": "impact_coefficient=0.2", "from": 0.0003, "from_capacit`

## Overall

**ISOLATION_SENSITIVE** (first failure: `c3_no_class_arm_would_support`)

ISOLATION_ROBUST requires A5 reproduction, A5 match to the fixed record, impact binding in every arm, no arm would support the hypothesis, and monotonicity. ISOLATION_SENSITIVE reports the first failure. The committed NOT SUPPORTED verdict is not changed by this sensitivity.

## Isolation deltas vs fixed-backtest record

Non-A5 arms report OOS Sharpe / book-capacity / criteria deltas versus the completed fixed-backtest record. These deltas measure the isolation sensitivity (the backtest responds to impact parameters) and do not by themselves flip the verdict; the verdict rests on A5 reproduction, A5 fixed-record match, and the recomputed capacity checks (impact binds / no support / monotonicity).

## Scientific limits

Capacity/liquidity isolation robustness only. Not a profitability, capacity-threshold adequacy, or production-readiness result. No held-out evaluation, no new data, no carry proxy or fabricated data, and no V-number. An ISOLATION ROBUST capacity label is not a trading recommendation.
