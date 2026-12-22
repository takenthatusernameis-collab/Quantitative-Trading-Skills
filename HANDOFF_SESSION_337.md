# Handoff — Session 337: non-vacuity pin extended to GOOGL and MSFT real-data guards

## What changed
- Extended the non-vacuity pin (commit `1a2d3b2` / `d0446ac` for AAPL) to the
  remaining two real single-name fixture guards:
  - `test_root_simple_momentum_real_googl.py` (+16 lines, pinned-metrics test)
  - `test_root_simple_momentum_real_msft.py` (+16 lines, pinned-metrics test)
- The pin asserts, after `smh.run_hypothesis_test(DATA)`:
  - `wf["n_periods"] > 0` (walk-forward produced OOS windows)
  - `wf["periods_with_position"] > 0` (walk-forward took actual OOS positions)
  - `wf["genuine_oos_activity"] is True` (criterion 5 cannot be vacuous)
- Production code (`simple_momentum_hypothesis.py`), thresholds, bounds, fixtures,
  and committed artifacts were NOT touched. `genuine_oos_activity` was already
  emitted by `simple_momentum_hypothesis.py:587` and the zero-position guard at
  `:551` already raises `RuntimeError`, so only the assertions were added.
- **Not committed** (standing constraint: no commits unless explicitly asked).
  Working tree: 2 modified files, +32 lines. See `git diff`.

## What was actually verified (evidence)
1. `python3 test_root_simple_momentum_real_googl.py` → **2/2 passed** WITH the
   new pin. Output shows `Windows: 31 (periods with a position: 31)` and
   `VERDICT: NOT SUPPORTED` (genuine falsification, not vacuous).
2. `python3 test_root_simple_momentum_real_msft.py` → **2/2 passed** WITH the
   new pin. Output shows `Windows: 31 (periods with a position: 31)` and
   `VERDICT: NOT SUPPORTED`.
3. `python3 test_root_simple_momentum_real_aapl.py` (sibling, unchanged) → **2/2
   passed**, confirming the pin pattern is consistent and the AAPL guard is
   unaffected.
4. `python3 -m py_compile` on both edited files → OK.
5. Non-vacuity is real, not trivially true: the zero-position guard at
   `simple_momentum_hypothesis.py:551` raises `RuntimeError` when
   `n_periods > 0 and periods_with_position == 0`, and the new assertions
   additionally require `periods_with_position > 0` and
   `genuine_oos_activity is True`. A silent regression to zero OOS positions
   would now fail loudly instead of producing a vacuous "NOT SUPPORTED".
6. `git status --short` → only the 2 edited test files modified.

## Why this task (methodological rationale)
- Criterion 5 is "walk-forward OOS Sharpe > 0". A "NOT SUPPORTED" verdict that
  stems from the walk-forward never taking any position is vacuous — it does not
  falsify the signal, it fails to exercise it. The AAPL guard already pinned
  this; GOOGL and MSFT (both `NOT SUPPORTED` here for a genuine reason:
  OOS Sharpe `-0.4274` and `-0.4376`) were the gap.
- This is honesty/robustness, not a new strategy falsification test, and does
  not touch thresholds/fixtures/verdicts — it only ensures any future vacuous
  failure is caught.

## What remains unresolved
- None blocking. The pin is now uniform across all three root real-data
  simple-momentum guards (AAPL/GOOGL/MSFT).
- Full quant gate not re-run this session (baseline pre-existing; unaffected by
  this isolated test-only change, but the two edited files plus AAPL sibling
  are green).
- `test_walk_forward.py` remains slow (>600s in prior sessions); not re-run.

## Approaches already failed / avoided (do not repeat)
- Re-running the cost sweep expecting a different result — deterministic.
- Re-extending the capacity glob — already done (deep glob, 42 pinned).
- Speculative edits to `walk_forward.py` / weakening validation / threshold /
  fixture / CLI-default changes — prohibited.
- Committing — not authorized; tree left clean except the 2 intended test edits.

## One precise next task
Optionally, run the focused regression slice from the prior handoff to lock the
baseline green (unrelated to this change, but re-affirms the suite):
```
python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short
```
Then select a NEW bounded methodological gap for the following session
(honesty/robustness/reproducibility — not another strategy falsification test),
per the repository mission. Suggested next candidates to investigate:
- Check whether the same non-vacuity concept (criterion 5 based on genuine OOS
  activity, not zero positions) is enforced for the *other* root real-data
  hypothesis scripts beyond `simple_momentum_hypothesis.py` (e.g. any root
  walk-forward script with a similar zero-position vacuity risk) — but only
  extend if a concrete gap exists; do not broaden speculatively.
- The slow whole-artifact determinism guard is byte-identical and green; do not
  reopen without a new evidence-based reason.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures
only; no live network; no V65; falsification tally unchanged; no validation
weakened; no threshold/pin/fixture/CLI-default changes; no commits unless
explicitly asked; all edited guards green.

(End of file)
