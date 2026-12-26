# Handoff — current session (2026-12-26)

## What changed

Executed the assigned fold-3-only task from `HANDOFF_SESSION_408.md` (follow-up #1 of `FIXED_SELECTION_ALL_CLASSES.md`). Four new files, no existing file modified:

- `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md` — dated pre-registration: fold-3-only stitch (periods 0,1,2,4,5,6,7 free selection; period 3 pinned at lookback 126), committed commodity fixtures only, Protocol C 24/12/12, book pricing, 3 bps round-trip, borrow = funding {0.00, 0.01, 0.03, 0.05}, deflation + PIT, `panel_warmup=False`. Strict c1–c5 semantics; F3 non-strict `<=`; classification requires F1/F2/F3/F4/F5 together.
- `audit_commodity_fold3_only.py` — new runner (does not touch the canonical runner `audit_commodity_fixed_selection.py`); writes `results/commodity_fixed_selection_fold3_only.json`; asserts selection-stability precondition (free periods != 3 reproduce frictionless selection at every level; fold 3 = 126 at 0.00, 63 at >= 0.01); raises unless the fold-3-only fixed Sharpe sequence is within 1e-9 of the canonical all-period-fixed sequence.
- `results/commodity_fixed_selection_fold3_only.json` — canonical artifact for this variant (8 rows, normal + fixed at 4 levels).
- `skills/quantitative-backtesting/tests/test_commodity_fold3_only_strict_monotonic_guard.py` — regression guard; pins pre-registration/runner/artifact SHAs.

## What was actually verified

- Fold-3-only fixed Sharpe sequence: −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295 — **identical** (max deviation 0.0 ≤ 1e-9) to the canonical all-period-fixed sequence in `results/commodity_fixed_selection_fold3.json`. Fold-3-only freezing is therefore sufficient to remove the 0.00 → 0.01 uptick; no need to freeze all periods.
- Fixed total return: −0.1133962320 → −0.1321297150 → −0.1684188121 → −0.2031921205 (strictly down). Classification: **selection-induced**.
- Normal (free-selection) rows reproduce the locked audit commodity rows within 1e-9, including the fold-3 switch (126 at 0.00 → 63 at >= 0.01).
- New guard: **7 passed** (`test_commodity_fold3_only_strict_monotonic_guard.py`, 18.01s, incl. subprocess re-run determinism check with `elapsed_s` excluded).
- Existing canonical guard unaffected: **7 passed** (`test_commodity_fixed_selection_strict_monotonic_guard.py`).
- `git status --short` shows only the 4 new untracked files; `git diff --check` exit 0; no existing file modified.

## What remains unresolved

- Carry data-blocked offline (no real point-in-time carry fields); 64/64 NOT SUPPORTED; V65/V66 not authored (data-blocked).
- Chronology-locked/blocked: resolution_floor code triage, §8.5 crypto funding-rate limitation, held-out `test_heldout_evaluation_top2_families.py`.
- Full 2781-test gate not re-run (explicitly deferred).
- Determinism double-run of the new runner to /tmp not yet performed (single re-run inside the guard is identical; a second independent run to /tmp remains optional).

## Next precise task (next agent)

1. (Optional, quick) Confirm determinism: `python3 audit_commodity_fold3_only.py --output /tmp/fs_fold3_only_2.json` and diff against `results/commodity_fixed_selection_fold3_only.json` excluding per-row `elapsed_s`; expect identical.
2. Continue fold-3-only follow-up from `FIXED_SELECTION_ALL_CLASSES.md` §6 follow-up #2 (short non-retroactive addendum to `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 referencing this variant, without altering its historical table) — or leave as-is if addendum risk is judged low value.
3. Run `git status --short && git diff --check`; commit only if explicitly authorized.
4. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, use synthetic carry, re-open the 64/64 chain, or edit canonical files (`audit_commodity_fixed_selection.py`, `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`, `results/commodity_fixed_selection_fold3.json`, `audit_cross_asset_borrow_cost_realism.py`, `results/cross_asset_borrow_cost_realism.json`).

(End of file)
