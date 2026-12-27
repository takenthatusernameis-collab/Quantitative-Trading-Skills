# Handoff — session 413 (2026-12-27): held-out precondition guard made fail-closed; fast suite green

## What changed

- Hardened `skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py`
  against a fail-open hole found by inspection: the verdict scanner silently
  skipped any unparseable JSON. Added:
  - `NON_JSON_ALLOWLIST` for the two known ASCII diagnostic-log placeholders
    under `results/n_trials_diag/` (misnamed `.json`, prose/tracebacks, not data);
  - `iter_unparseable_json(roots)` helper;
  - four tests: committed roots parse except exactly those placeholders; the
    placeholders exist; a temp corrupt JSON outside the allowlist is detected;
    a valid temp tree is not flagged. The module docstring now states the
    fail-closed behavior.
- Added the fail-closed parseability audit to
  `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md`: 72 JSON files under the two
  results roots, 70 parse, 2 known log placeholders, 0 unexpected.
- Restored the closed-line status in `HANDOFF_SESSION_CURRENT.md`: carry remains
  data-blocked offline, **64/64 NOT SUPPORTED**, V65/V66 not authored; added
  the session 413 section with verification and the next task.
- No metric, threshold, grid, fixture, CLI-default, or JSON artifact change.

## What was actually verified

- `test_heldout_training_precondition_guard.py`: **12 passed in 0.33s**
  (was 8; the 4 new tests pass, including positive/negative controls).
- Fast guard/doc suite (nondeterminism, precondition, durable verdicts,
  benchmark-alpha sign, falsification inventory, panel-warmup doc freshness):
  **88 passed in 199.58s** (previously 83 passed + 1 failed on the missing
  64/64 tally).
- Four-guard set alone: **36 passed**; with the inventory tally test: **40 passed**.
- Inventory recount unchanged: 36 exact `SUPPORTED` records in 2 sector-ETF
  CSMOM files, 0 for `dual_momentum` / `zscore_mean_reversion`.
- `git diff --check`: exit 0. `git status --short`: 3 modified files, no
  untracked artifacts.

## What remains unresolved

- Carry is data-blocked offline: 64/64 NOT SUPPORTED; V65/V66 not authored.
  Do not reopen offline.
- Full 2781-test gate not re-run (~2h deterministic blocker; explicitly
  deferred, low information; not evidence of failure).
- resolution_floor bisect not runnable in this 5-commit shallow clone;
  §8.5 crypto funding-rate limitation is chronology/data-locked. Do not retry
  fetch-by-SHA or re-run without a full mirror.
- Changes are uncommitted (no commit authorization was given).

## Approaches already failed / do not repeat

- Re-running the full 2781-test gate unchanged (~2h, low information).
- Carry sourcing offline / synthetic carry (no real PIT carry fields; synthetic
  inadmissible).
- Re-opening closed falsifications (64/64), V65/V66, resolution_floor, §8.5, or
  the held-out evaluation (closed/gated).
- Silent skipping of unparseable JSON in the precondition guard (fixed this
  session; do not reintroduce).

## Next precise task (next agent)

1. **With explicit commit authorization:** commit the three modified files
   (`test_heldout_training_precondition_guard.py`,
   `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md`,
   `HANDOFF_SESSION_CURRENT.md`) with a message referencing the fail-closed
   parseability fix and the 88-pass fast suite. Then re-run the fast suite
   (expect 88 passed) and confirm `git status --short` is clean.
2. **Without commit authorization:** leave the working tree as-is, re-run the
   fast suite (expect 88 passed), and hand off the diff plus this file.
3. **Conditional higher-value path (only if real data/network becomes
   reachable):** acquire real point-in-time carry/ETF provenance with a
   documented source, survivorship controls, and chronological
   train/validation/test separation; author a V66+ pre-registration with
   explicit falsification criteria and cost/slippage/borrow assumptions BEFORE
   any code change; then run only focused tests. Do not tune to force SUPPORT.
4. Do not re-run the full gate unchanged; do not re-open carry sourcing offline,
   §8.5, V65/V66, the resolution_floor bisect, or committed-artifact
   regeneration; do not edit held-out metrics/thresholds/grids/JSON artifacts;
   do not weaken validation.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  skills/quantitative-backtesting/tests/test_falsification_chain_inventory_regression.py \
  skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py \
  -q -p no:cacheprovider --tb=short
# observed: 88 passed in 199.58s

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  -q -p no:cacheprovider --tb=short
# observed: 12 passed in 0.33s

git diff --check && git status --short
# observed: exit 0; 3 modified files
```

## Constraints

`QUANT_ALLOW_HELDOUT` unset in standard suites; offline/committed fixtures only;
no synthetic/live data; no threshold/pin/fixture/CLI-default moves; no weakened
validation; serial pytest only; commit only if explicitly authorized; do not
re-open carry sourcing, §8.5, V65/V66, or the resolution_floor bisect without a
full-history mirror.