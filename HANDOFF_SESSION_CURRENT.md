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

## This session — completed next task (protocol robustness / alternate splits)
Executed the pending next task from the prior handoff: tested whether the
short-capable TSMOM positive raw OOS Sharpe (~1.4 at default 24/12/12) is
protocol-robust or a single-split/train-length artifact.

Changes:
- `skills/quantitative-backtesting/examples/time_series_momentum_hypothesis.py`:
  `_run_walk_forward_short_capable` now accepts optional `train_months` /
  `test_months` / `step_months` parameters defaulting to the module constants
  (TRAIN_MONTHS=24, TEST_MONTHS=12, STEP_MONTHS=12). Defaults and all existing
  callers unchanged (borrow-cost and regime-cost sweeps still print identical
  numbers: Sharpe 1.4026 → 1.3390 across borrow 0/1/3/5%).
- **New** `skills/quantitative-backtesting/tests/test_walk_forward_time_series_momentum_short_capable_protocol_robustness_real_triple_aapl_msft_googl.py`
  runs the frictionless short-capable sweep under two alternate chronological
  splits (engine requires `step_months >= test_months` and ~12-month OOS windows
  so the 252-day lookback stays defined):
  - train 18 / test 12 / step 12 (shorter train)
  - train 24 / test 12 / step 24 (coarser OOS sampling)

Honest result (captured by running first, never tuned):
| split (tr/te/st) | oos_sharpe | total_oos_return | DSR p_value | Sharpe > 0 | DSR criterion fails |
|---|---|---|---|---|---|
| 18/12/12 | -0.1745 | -0.4226 | 0.8990 | False | True |
| 24/12/24 | 1.1250 | 0.3503 | 0.5394 | True | True |

The positive raw Sharpe is **NOT protocol-robust**: it collapses to -0.1745
when the train window is shortened from 24 to 18 months, so the ~1.4 default
result is at least partly a single-split / train-length artifact, not a stable
edge. The DSR multiplicity criterion fails at every split (p >= 0.10) in all
cases. No profitability claim; verdict remains NOT SUPPORTED.

Verified:
- `python3 tests/test_walk_forward_time_series_momentum_short_capable_protocol_robustness_real_triple_aapl_msft_googl.py` → OK, exit 0 (offline, /tmp/venv).
- Existing short-capable tests still green and byte-identical numbers:
  `test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py` → OK.
  `test_walk_forward_time_series_momentum_regime_cost_sweep_short_capable_real_triple_aapl_msft_googl.py` → OK.
- `python3 -m py_compile` on both touched files → OK.
- `git status` shows only the modified example + the new test file. No commits made.

## What remains unresolved (background, unchanged)
- `results/` stale omega regeneration — blocked offline.
- `panel_warmup` default change — needs regression-repin + explicit user approval.
- `HANDOFF_SESSION_NEXT.md` thread (real_googl / real_msft variants for
  bollinger / rsi / sma_crossover / simple_momentum): those single-asset
  variant files do not exist in the tree (only real_aapl exists for those four
  families; tsmom real_googl/real_msft already exist), so that task is blocked
  without creating new files, which that handoff forbids.

## Approaches already failed / settled (do not repeat)
- The fixed-lookback=252 all-NaN vacuous-pass defect is FIXED and guarded;
  do not re-audit it as open.
- The example alternate splits (18/12/6 and 24/6/6) suggested in the prior
  handoff are INVALID: the engine rejects `step_months < test_months`
  (walk_forward.py:924) and 6-month OOS windows go all-NaN for the 252-day
  lookback. Used valid splits (18/12/12 and 24/12/24) instead.

## One precise next task (bounded, evidence-based, this tree)
Confirm the train-length artifact finding is not a low-trade-count fluke: report
`periods_with_position` / `n_periods` for the default (24/12/12) and the
short-train (18/12/12) splits from `test_walk_forward_time_series_momentum_short_capable_protocol_robustness_real_triple_aapl_msft_googl.py` and, if both show real position-taking, the finding stands (raw Sharpe collapses with shorter train). Then decide whether to decompose the default result by lookback (126/189/252) to see if a single lookback drives the ~1.4.

(End of file)