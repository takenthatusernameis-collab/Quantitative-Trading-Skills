# Handoff — CURRENT: pre-registration for cross-asset TSMOM impact sensitivity written; runner not yet implemented

## What changed
- Added `PREREGISTRATION_CROSS_ASSET_TSMOM_IMPACT_SENSITIVITY.md` (grid, fixed params, decision rule).
- Copied sector_etf impact-sensitivity example as a starting template at `skills/quantitative-backtesting/examples/cross_asset_tsmom_capacity_impact_sensitivity.py`; it still contains CSMOM/sector_etf logic and needs adaptation to TSMOM + 3 asset classes.

## What remains
- Adapt the runner: replace CSMOM with TSMOM (6 combos), loop over 3 asset classes, base row must reproduce committed JSON (sector $18.94M/$11.04M, index $9.85M/$9.33M, largecap $79.52M/$28.62M), write to results/cross_asset_tsmom_impact_sensitivity/.
- Add guard + verify.

## Next task
Implement and run the adapted runner; add regression guard; verify base reproduction and monotonicity.
