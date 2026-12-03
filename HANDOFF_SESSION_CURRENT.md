# Handoff — Session (2026-12-03): Short-capable TSMOM borrow-cost fix VERIFIED

## Prior assignment executed
The assigned task (fix the vacuous-pass lookback/window bug in the short-capable
TSMOM borrow-cost sweep, then re-run to validate the directional claim with real
numbers) is **COMPLETE and VERIFIED** this session.

Important: the fix was **already present in the code** at session start
(`_run_walk_forward_short_capable` already defaults to
`{**PARAM_GRID, "allow_short": [True]}`, lookback 126/189/252; non-vacuity guards
already in both sweeps and both tests). The handoff described it as pending, so this
session's job was to verify it actually works rather than re-implement it.

## What was verified (evidence)
Ran offline on committed fixtures only (`assets/example_data/real_market_data/
{AAPL,MSFT,GOOGL}.csv`), `panel_warmup=False` unchanged, `/tmp/venv` deps:

- `tests/test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py`
  → exit 0 / prints OK (1.8s). Real, non-NaN, monotonically degrading metrics:
  - Borrow 0/1/3/5%: Sharpe 1.4026 → 1.3899 → 1.3645 → 1.3390;
    Return 0.7975 → 0.7844 → 0.7584 → 0.7329; DSR p ∈ [0.45, 0.49]; all NOT SUPPORTED.
- `tests/test_walk_forward_time_series_momentum_regime_cost_sweep_short_capable_real_triple_aapl_msft_googl.py`
  → exit 0 / prints OK (1.8s). Regime mult 1/2/5/10x (borrow 3%):
  Sharpe 1.3645 → 1.3576 → 1.3371 → 1.3026; all NOT SUPPORTED.
- Numbers exactly match `examples/short_capable_sweeps_corrected_results.json` and
  the corrected table in `AUDIT_BORROW_COST_REALISM.md`.
- Related non-regression spot checks pass:
  `test_walk_forward_time_series_momentum_borrow_funding_cost_sweep_real_triple_aapl_msft_googl.py`
  and `test_bollinger_bands_borrow_cost_sweep_real_aapl.py` both print OK.

## What changed
- `AUDIT_BORROW_COST_REALISM.md`: added a `Status: RESOLVED & VERIFIED (2026-12-03)`
  banner with the reproduced numbers; relabelled "Files Requiring Fix" as historical.
  No code/test/fixture changes. `git status` shows only this one modified file.
  No commits made (none requested).

## What remains unresolved (background)
- `results/` stale omega regeneration — blocked offline.
- `panel_warmup` default change — needs regression-repin + explicit user approval.
- Full 1930-test gate not re-run this session (too heavy); affected files + direct
  dependents are green.

## Approaches that already failed / are settled (do not repeat)
- The "fixed lookback=252 → all-NaN → vacuous pass" defect is FIXED and guarded;
  do not re-audit it as open.
- Capacity sweeps already carry "silent-vacuous" `periods_with_position` guards;
  no action needed there.

## One precise next task (bounded, evidence-based, this tree)
Test whether the corrected short-capable TSMOM **positive raw OOS Sharpe (~1.4) is
protocol-robust**, or a single-split artifact — a direct walk-forward robustness /
out-of-sample check (the DSR criterion already fails, so the open question is the
raw signal, not profitability).

Concretely:
- File: `skills/quantitative-backtesting/examples/time_series_momentum_hypothesis.py`
- Refactor `_run_walk_forward_short_capable` (line ~524) to accept optional
  `train_months`/`test_months`/`step_months` parameters defaulting to the module
  constants (`TRAIN_MONTHS=24`, `TEST_MONTHS=12`, `STEP_MONTHS=12`) so defaults are
  unchanged. Do NOT alter the defaults or the committed-fixture set.
- Add a test (new file under `skills/quantitative-backtesting/tests/`) that runs the
  short-capable frictionless sweep under at least two alternate chronological splits
  (e.g. train=18/test=12/step=6 and train=24/test=6/step=6), asserting non-NaN
  metrics at every level and reporting whether raw Sharpe stays > 0 and whether the
  DSR criterion still fails. Honest outcomes allowed; no profitability claim.
- Verify with `python3 tests/<new_file>.py` (offline, `/tmp/venv`, generous timeout).

Constraints: offline; committed fixtures only; minimal reversible change; defaults
unchanged; no commits unless asked; keep `panel_warmup=False`.

(End of file)