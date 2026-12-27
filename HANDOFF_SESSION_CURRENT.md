# Handoff — session (2026-12-27): stale nondeterminism allowlist fixed; assigned guard/inventory task verified complete

## What changed

- Executed the task assigned by session 412 (held-out training-precondition inventory + regression guard). Both pieces were already present and committed: `test_heldout_training_precondition_guard.py` (b6b8f7d) and `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md` + `test_committed_json_artifacts_nondeterminism_guard.py` (ab18962). Verified present and green.
- Fixed one deterministic blocker: the nondeterminism guard's `ALLOWLISTED_NONDETERMINISTIC` still contained
  `("results/commodity_fixed_selection_fold3_pin_sensitivity.json", "normal_rows.[].elapsed_s")`,
  a key that no longer exists in the committed JSON (removed by 8b38b22). The guard failed on committed roots
  with 1 stale allowlisted entry. Removed the stale entry so the allowlist equals the observed set exactly:
  20 entries / 9 files / 111 raw hits, 0 new, 0 stale.
- Updated `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md` audit counts to match: 111 hits / 9 files / 20 distinct
  (file, key-path) entries; removed the `normal_rows.[].elapsed_s` bullet. No metric, threshold, grid, fixture,
  CLI-default, or JSON artifact change. Only the guard allowlist line and this inventory's counts changed.
- Changes are **uncommitted** (no commit authorization was given): 2 files modified.

## What was verified

- Four guards together:
  `test_committed_json_artifacts_nondeterminism_guard.py`,
  `test_heldout_training_precondition_guard.py`,
  `test_heldout_durable_verdicts_guard.py`,
  `test_benchmark_alpha_sign_consistency_guard.py`
  → **32 passed in 3.04s** (the nondeterminism guard was red before the fix; green after).
- `test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py` + the three capacity regression guards
  → **19 passed in 32.05s**.
- Held-out gate (`skills/quantitative-backtesting`): `QUANT_ALLOW_HELDOUT=1` → **2 passed in 4.02s**;
  gate-off → **2 skipped in 0.82s**.
- Independent regeneration check: re-ran `audit_commodity_fold3_pin_sensitivity.py --output /tmp/fold3_pin_repro.json`
  (30.3s, 16 rows); after stripping `elapsed_s`/timestamp keys, the semantic content is byte-identical
  (JSON-equal) to `results/commodity_fixed_selection_fold3_pin_sensitivity.json`. The strict monotonic guard
  already performs this re-run and asserts `strip(repro) == strip(canonical)` (line 291), so determinism is
  enforced by the suite, not just by this manual check.
- `git diff --check`: exit 0. `git diff --stat`: 2 files changed, 2 insertions(+), 3 deletions(-).

## What remains unresolved

- The guard fix is uncommitted; commit only with explicit authorization.
- Full 2781-test gate not run (~2h, deferred by prior handoff); do not re-run unchanged as busywork.
- Carry is data-blocked offline; §8.5 funding rates are chronology/data-locked; the resolution_floor bisect is
  not runnable in this shallow clone; V65/V66 are off-limits.
- Held-out 2024-12-31..2025-12-31 never evaluated (correct: only triggered on SUPPORTED; no SUPPORTED verdict
  exists for the held-out families).
- No new bounded research task is available under current constraints (offline/committed fixtures only; no
  V65/V66; no carry sourcing; no held-out evaluation trigger).

## Next precise task (next agent)

1. **With explicit commit authorization**, commit the two-line allowlist fix and the inventory count update with a
   message referencing the stale allowlist entry and the 32-pass verification. Then re-run the four guards
   (expect 32 passed) and confirm `git status --short` is clean.
2. **Without commit authorization**, leave the working tree as-is, re-run the four guards (expect 32 passed),
   and hand off the uncommitted diff (`git diff`) plus the inventory update.
3. Do not re-run the full gate unchanged; do not re-open carry sourcing, §8.5, V65/V66, or the resolution_floor
   bisect; do not edit held-out metrics, thresholds, grids, or the two held-out JSON artifacts.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short
# observed after fix: 32 passed in 3.04s

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  -q -p no:cacheprovider --tb=short
# observed: 19 passed in 32.05s

git diff --check
git diff --stat
# observed: exit 0; 2 files, 2 insertions(+), 3 deletions(-)
```

## Session 413 update (2026-12-27): fail-closed JSON parseability; handoff tally restored

Full detail: `HANDOFF_SESSION_413.md`.

### What changed

- Hardened the held-out training-precondition guard against a fail-open hole:
  its scanner silently skipped any unparseable JSON. Added an explicit
  allowlist for the two known ASCII diagnostic-log placeholders under
  `results/n_trials_diag/` (misnamed `.json`, not data), an
  `iter_unparseable_json` helper, and four tests: committed roots parse except
  exactly those placeholders; the placeholders exist; a temp corrupt JSON is
  detected; a valid temp tree is clean. The guard now fails if a new or corrupt
  JSON appears outside the allowlist.
- Added the fail-closed parseability audit to
  `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md`: 72 JSON files under the two
  results roots, 70 parse, 2 known log placeholders.
- Restored the closed-line status in this handoff: carry remains data-blocked
  offline, **64/64 NOT SUPPORTED**, V65/V66 not authored.

### What was verified

- `test_heldout_training_precondition_guard.py`: **12 passed in 0.33s** (was 8).
- `test_falsification_chain_inventory_regression.py`: **4 passed** after this
  handoff update (the tally check now sees 64/64).
- Four-guard set (nondeterminism, precondition, durable verdicts, benchmark
  alpha sign): **36 passed in ~3s** (was 32).
- `git diff --check`: exit 0.

### What remains unresolved

- Carry is data-blocked offline: 64/64 NOT SUPPORTED; V65/V66 not authored.
  Do not reopen.
- Full 2781-test gate not re-run (~2h deterministic blocker; deferred, not
  evidence of failure).
- resolution_floor bisect not runnable in the shallow clone; §8.5 funding-rate
  limitation is chronology-locked; do not retry.
- Changes are uncommitted (no commit authorization given).

### Next precise task (next agent)

1. With explicit commit authorization, commit the guard hardening, inventory
   addendum, and this handoff update with a message referencing the fail-closed
   parseability fix and the 12-pass guard. Then re-run the four-guard set
   (expect 36 passed) and confirm `git status --short`.
2. Without commit authorization, leave the working tree as-is, re-run the
   four-guard set (expect 36 passed), and hand off the diff.
3. Do not re-run the full gate unchanged; do not re-open carry sourcing, §8.5,
   V65/V66, or the resolution_floor bisect; do not edit held-out
   metrics/thresholds/grids/JSON artifacts; do not weaken validation.
