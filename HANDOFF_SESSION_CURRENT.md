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

## This session (additional verified work)

- Re-verified `test_panel_warmup_default_locked_regression.py` → **3/3 passed** (guard still locks `panel_warmup=False`; pinned deltas intact).
- Ran bounded regression sweep of walk-forward benchmark-aware + multiplicity-control falsification tests directly with `python3` (offline, committed fixtures, seconds each), all **exit 0 / pass**, all verdicts **NOT SUPPORTED**:
  - sma_crossover benchmark (OK) + multiplicity (2/2)
  - time_series_momentum benchmark (OK) + multiplicity (2/2)
  - dual_momentum benchmark (OK, benign pre-existing `walk_forward.py:884` UserWarning in per-asset PIT validation only; main panel run unaffected) + multiplicity (2/2)
  - zscore_mean_reversion multiplicity (2/2) — benchmark-aware triple test file is MISSING
  - cross_sectional_momentum benchmark (OK) + multiplicity (2/2)
- Working tree clean (`git status --short` empty); nothing committed.
- Observed: `walk_forward.py:884` dual_momentum single-asset fallback warning occurs only inside the per-asset PIT validation loop, not the panel run — benign, pre-existing, no change needed.

## One precise next task

Add the missing
`skills/quantitative-backtesting/tests/test_walk_forward_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`
benchmark-aware triple-panel falsification test, mirroring
`test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`
(committed fixtures only, `panel_pricing="book"`, pre-registered grid, Deflated Sharpe multiple-testing correction, MSFT buy-and-hold benchmark, 3 bps round-trip cost, chronological train/test walk-forward). Then run it directly with `python3`, confirm it passes and reports `NOT SUPPORTED`. Do NOT commit unless explicitly asked. Template evidence: existing SMA crossover benchmark test; zscore multiplicity-control sibling already exists. Constraint: do not tune to force SUPPORT; honest NOT SUPPORTED verdict is the target.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign flip;
  SMA crossover warmup lowers Sharpe; non-uniform deltas across families).