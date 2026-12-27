# Handoff — session 412 (2026-12-27): held-out gate semantics resolved and verified; precondition inventory prepared as next task

## What changed

- No code, metric, threshold, grid, CLI-default, or JSON artifact change by this session.
- The assigned option (a) was already implemented but undocumented in commit `69c4a30f191123bd7d3b376c002bc935f84b8b90` (2026-12-27 02:56:32Z; 14 insertions / 3 deletions): it edits only the docstring of `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`, replacing the stale "must only be evaluated when a SUPPORTED verdict exists in the training window" sentence with the explicit diagnostic-override semantics and adding a dated non-retroactive addendum. No handoff referenced that commit.
- This session verified the committed change, ran the focused checks, audited the docstring's "no SUPPORTED verdict" premise, and updated `HANDOFF_SESSION_CURRENT.md` and this file. No canonical file was touched.

## What was actually verified

- Committed docstring now states that `QUANT_ALLOW_HELDOUT=1` is an explicit diagnostic override, that the expected honest outcome without a training-window SUPPORTED verdict is NOT SUPPORTED, and that the durable artifacts record that outcome and must not be reinterpreted as SUPPORTED.
- Guards: `test_heldout_durable_verdicts_guard.py` + `test_benchmark_alpha_sign_consistency_guard.py` → **18 passed in 2.48s**; new guard alone → **14 passed in 0.78s**.
- Held-out test gate-on (`QUANT_ALLOW_HELDOUT=1`): **2 passed in 3.73s**; gate-off: **2 skipped in 0.76s**.
- Gate-on regeneration left both JSON artifacts byte-identical: `git status --short` empty for `skills/quantitative-backtesting/results/heldout_*.json`; `git diff --stat` empty.
- Verdict-inventory audit (grounds the docstring premise): scanning every `*.json` under `skills/quantitative-backtesting/results/` and `results/` for exact `verdict == "SUPPORTED"` finds **36 records in exactly 2 files** — `results/sector_etf_csmom_capacity_joint_impact_threshold.json` and `results/sector_etf_csmom_capacity_threshold_sensitivity.json`. **0** such records for `dual_momentum` or `zscore_mean_reversion`; both held-out artifacts are `NOT SUPPORTED` and pinned by the guard. The 36 are multiple capacity/threshold scenarios in the two sector-ETF CSMOM files.
- `git diff --check` exit 0. Working tree before this session's handoff edits was clean; after them only `HANDOFF_SESSION_CURRENT.md` (modified) and `HANDOFF_SESSION_412.md` (new) differ. No commit made (not authorized).

## What remains unresolved

- Carry is **data-blocked offline** (do not reopen): no real PIT carry fields; 64/64 NOT SUPPORTED; V65/V66 not authored.
- §8.5 crypto funding-rate limitation remains chronology/data-locked (Yahoo spot lacks funding rates); do not reopen.
- resolution_floor bisect is not runnable in this 5-commit shallow clone; do not retry fetch-by-SHA or re-run without a full mirror/bundle.
- Full 2781-test gate not re-run (~2h, explicitly deferred).
- The docstring claim is documented and grounded by the inventory audit, but **no dedicated regression guard yet enforces** the "no SUPPORTED verdict for the held-out families" invariant.
- The docstring says "in the training window"; the audit covers all committed JSON results, which is the relevant evidence set. A SUPPORTED training record outside those directories would not be caught until the guard exists.

## Approaches already failed / do not repeat

- Option (b) (pre-registered training-SUPPORTED marker/precondition): rejected as speculative and higher risk; it would block the documented diagnostic path and needs its own artifact convention.
- Retrying `git fetch origin <sha>` / re-running the resolution_floor bisect (shallow clone lacks the objects).
- Re-opening carry sourcing or §8.5 funding rates offline.
- Re-running the full 2781 gate unchanged (~2h blocker).
- Relying on the docstring alone as enforcement; it is documentation, not an executable invariant.

## Next precise task (next agent)

**Held-out training-precondition inventory + regression guard.**

Question: convert the docstring's "no SUPPORTED verdict exists in the training window" claim for the two held-out families into an executable invariant.

1. Add `skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py` with a pure scanner (e.g. `iter_exact_supported_verdicts(roots)` / `has_supported_for(records, family_substrings)`) and tests:
   - clean committed roots (`skills/quantitative-backtesting/results`, `results`) → 0 exact SUPPORTED records whose family/name matches `dual_momentum` or `zscore_mean_reversion`;
   - synthetic temp tree with a SUPPORTED `dual_momentum` record → scanner detects it (positive control);
   - synthetic temp tree with a SUPPORTED `zscore_mean_reversion` record → detected;
   - synthetic temp tree with an exact SUPPORTED `sector_etf_csmom` record → correctly not counted (family filter);
   - synthetic temp tree with `"NOT SUPPORTED"` → not counted (exact-match guard);
   - optional: assert the observed SUPPORTED file set is exactly the two known sector-ETF CSMOM capacity files, with an explicit allowlist so an unrelated new SUPPORTED record fails loudly.
2. Record the audit method and result in a short dated `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md` (or a non-retroactive addendum to the held-out test docstring): 36 exact SUPPORTED records / 2 files / 0 held-out-family matches, and the guard name.
3. Verify: new guard passes; existing 18-guard set still passes; held-out gate-on 2 passed / gate-off 2 skipped; artifacts unchanged; `git diff --check` clean.
4. Do not edit held-out metrics, thresholds, grids, or the two JSON artifacts; do not weaken validation; do not commit unless explicitly authorized; do not re-open carry sourcing, §8.5, V65/V66, or the resolution_floor bisect.

## Evidence / commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short
# observed: 18 passed in 2.48s

cd skills/quantitative-backtesting
QUANT_ALLOW_HELDOUT=1 /tmp/quant_venv/bin/python -m pytest \
  tests/test_heldout_evaluation_top2_families.py -q -p no:cacheprovider
# observed: 2 passed in 3.73s

/tmp/quant_venv/bin/python -m pytest \
  tests/test_heldout_evaluation_top2_families.py -q -p no:cacheprovider
# observed: 2 skipped in 0.76s

git diff --check
# observed: exit 0
```

Inventory scan (exact match, case-insensitive): 36 SUPPORTED records, 2 files, 0 held-out-family matches.

## Constraints

`QUANT_ALLOW_HELDOUT` unset in standard suites; offline/committed fixtures only; no synthetic/live data; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized; do not re-open carry sourcing, §8.5, V65/V66, or the resolution_floor bisect without a full-history mirror.