# Handoff — next task: extend real-data PIT test to multi-asset panel case

## Baseline verified
- `test_walk_forward_pit_violation_real_triple_aapl_msft_googl.py`: 3 passed.
- Focused regression slice (PIT single-asset) green.

## Precise next task
Extend `skills/quantitative-backtesting/tests/test_walk_forward_pit_violation_real_triple_aapl_msft_googl.py` to a multi-asset panel case using the committed AAPL/MSFT/GOOGL panel (dict -> MultiIndex via `_dict_to_multiindex`), exercising the panel branch of `walk_forward_analysis` PIT validation (lines ~855-895). Requirements:
- Build a panel dict from the three committed CSVs (AAPL/MSFT/GOOGL).
- Clean signal factory: per-asset close[t]-based signal (no look-ahead).
- Look-ahead factory: per-asset close[t+1]-based signal.
- Assert strict PIT aborts on panel look-ahead, passes on clean.
- Assert `validate_point_in_time` flags the look-ahead per asset.
- Do not weaken multiplicity/cost criteria; reuse existing COMMISSION/SLIPPAGE.

## Constraints
- Offline, committed fixtures only.
- Do not modify engine unless a demonstrable defect is found; report API mismatch as blocker.
