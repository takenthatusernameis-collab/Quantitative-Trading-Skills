# Pre-registration: Cross-Asset TSMOM Capacity Impact-Model Sensitivity

Locked before measurement. Base row (0.10 / 5 bps) must reproduce `results/cross_asset_tsmom_capacity_hypothesis.json`.

## Grid
- impact_coefficient ∈ {0.05, 0.10, 0.20}
- max_impact ∈ {3, 5, 10} bps (0.0003, 0.0005, 0.0010)
- 9 arms: (0.05,3), (0.05,5), (0.05,10), (0.10,3), (0.10,5), (0.10,10), (0.20,3), (0.20,5), (0.20,10)
- Base arm = (0.10, 5 bps) must reproduce committed JSON (sector $18.94M/$11.04M, index $9.85M/$9.33M, largecap $79.52M/$28.62M).

## Fixed parameters
- participation 10%, 20-bar ADV, 2 bps commission + 1 bps slippage, 3%/yr borrow, 3%/yr funding, book pricing, 12/12/12 walk-forward, 6 TSMOM combos (lookback 63/126/252 × allow_short T/F).
- Absolute thresholds per class unchanged (sector $50M/$25M, index $100M/$50M, largecap $100M/$50M).

## Decision rule
- ROBUST if base row reproduces committed JSON AND impact binds in every arm for every class AND no arm clears absolute thresholds for any class AND monotonicity holds.
- Otherwise SENSITIVE; report first failure. Do not change committed verdict.
