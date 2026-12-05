# Handoff — Session: Added regression guard locking `panel_warmup=False` default

## What changed

- Updated `skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py`
  (direct `python3` runnable, offline, committed fixtures only, writes nothing).
  This test replaces the previous version that depended on `/tmp/wf_warmup_sweep/results.json`
  with a self-contained version that pins the warm-vs-cold OOS Sharpe deltas directly.

## What was actually verified

`python3 tests/test_panel_warmup_default_locked_regression.py` → **3/3 passed**:

1. `test_panel_warmup_default_is_false`: Default `panel_warmup` records `False` in summary.
2. `test_pinned_baseline_deltas`: Warm-vs-cold OOS Sharpe deltas match pinned values at each
   family's baseline protocol (tolerance 1e-3):
   - sma_crossover (24/12/12): delta = -0.07133 (warm LOWERS Sharpe)
   - time_series_momentum (24/12/12): delta = +0.55342 (sign FLIP: cold -0.124 → warm +0.429)
   - dual_momentum (12/12/12): delta = -0.20039 (warm LOWERS Sharpe)
   - multi_pair_zscore_mean_reversion (24/12/12): delta = +0.11389 (warm raises Sharpe)
   Non-vacuity: all cells have `periods_with_position > 0` and finite `oos_sharpe`.
3. `test_sign_flip_documented`: Explicitly documents the TSMOM sign flip that prevents
   a blanket default flip.

All existing regression guards still pass:
- `test_walk_forward_cold_start_dilution.py` (4/4)
- `test_panel_warmup_default_locked_regression.py` (3/3) — this file
- `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5)
- `test_warmup_asymmetry_documented_numbers.py` (OK)
- `test_cpcv_protocol_c_cross_family_comparison.py` (8/8)

`git status --short` shows only the updated test file.

## What remains unresolved

- `panel_warmup` default remains `False` (opt-in). The TSMOM sign flip at 24/12/12
  (-0.124 → +0.429) means a blanket default change would flip a published OOS verdict.
  Keep opt-in pending a per-family, per-protocol repin plan (if ever).
- No profitability/capacity claim; all committed verdicts remain NOT SUPPORTED.

## Approaches already tried / failed

- Previous version of this test depended on `/tmp/wf_warmup_sweep/results.json`
  which is not persistent across sessions. New version is self-contained.

## One precise next task

None required for this guard — it is complete and verified. Future sessions
should reference the pinned deltas and the TSMOM sign flip when evaluating
any `panel_warmup` protocol change, and must not flip the default without
re-running this guard and re-examining the sign-flip evidence.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign flip;
  SMA crossover warmup lowers Sharpe; non-uniform deltas across families).