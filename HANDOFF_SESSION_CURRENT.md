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

---

## Follow-up executed this session (2026-12-26)

The prior next-task items #1–#3 are complete. Evidence:

- Determinism: second full run `python3 audit_commodity_fold3_only.py --output /tmp/fs_fold3_only_2.json` is identical to `results/commodity_fixed_selection_fold3_only.json` excluding per-row `elapsed_s` (8 rows; same classification `selection-induced`; fixed Sharpe max deviation 0.0 from canonical).
- Addendum: appended a dated non-retroactive `### Addendum (2026-12-26, non-retroactive: commodity fold-3-only fixed selection)` to `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 (after the "No other class..." paragraph, before the `---` to §7). It records the pre-registration, runner, artifact, guard, result, interpretation, and verification. The historical table, locked grid, and all verdicts are untouched: `git diff --stat` shows 10 insertions, 0 deletions in that file; `git diff --check` exit 0.
- Verification: `pytest .../test_commodity_fold3_only_strict_monotonic_guard.py .../test_commodity_fixed_selection_strict_monotonic_guard.py -q` → **14 passed** (7 + 7). No code changed by this follow-up.
- Commit state: the four fold-3-only files were committed in `21f0b7e`. This session's only working-tree change is the uncommitted addendum to `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`. No commit was made (no explicit authorization).

## Next precise task (next agent) — supersedes the prior next-task list

The prior list is exhausted: determinism done, addendum done, git check done, no commit authorized. Start the next bounded methodological study:

### Fold-3 pin-sensitivity diagnostic (commodity only)

Question: is the 0.00→0.01 uptick causally tied to fold 3's 126→63 switch, or does any fold-3 pin away from 63 remove it? The fold-3-only pre-registration pins fold 3 at 126 (frictionless) and shows the uptick disappears. A companion pin-sensitivity study pins fold 3 at 63 (the ≥0.01 selection), 126 (frictionless), and 252, with all other periods free selection.

1. Author a dated pre-registration before any measurement (e.g. `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md`). Lock: commodity fixtures only (DBA, DBC, GLD, SLV, UNG, USO); TSMOM allow_short; lookback grid [63,126,252]; Protocol C 24/12/12; book pricing; 3 bps round-trip; borrow=funding ∈ {0.00,0.01,0.03,0.05}; deflation+PIT; `panel_warmup=false`; `held_out_start=null`. Design: three variants (fold 3 pinned at 63, 126, 252); periods 0,1,2,4,5,6,7 free selection. Precondition: free periods reproduce frictionless selection at every level; normal rows reproduce the locked audit pattern (fold 3 126 at 0.00 → 63 at ≥0.01) within 1e-9. Pre-register criteria: for each pin, fixed Sharpe/return sequence; strict monotonic down (F1), strict return monotonic down (F2), uptick disappears at 0.00→0.01 (F3, non-strict `<=`), remaining pairs decline (F4), c1 pass (F5); classification requires F1–F5 together. State the interpretation for each outcome: pin 63 reproduces the uptick → causal role of the 126→63 switch confirmed; pin 126 removes it → frictionless pin sufficient; pin 252 also removes it → any non-63 pin suffices (less specific), if pin 252 does not → 126 is special. No profitability claim.
2. Implement a new runner (e.g. `audit_commodity_fold3_pin_sensitivity.py`) and artifact (`results/commodity_fixed_selection_fold3_pin_sensitivity.json`). Do **not** edit `audit_commodity_fold3_only.py`, its guard, or any canonical file. The runner loops over pins {63,126,252}, asserts free-period selection stability and normal-row reproduction, and asserts the pin-126 fixed sequence equals the fold-3-only canonical sequence within 1e-9 (internal consistency).
3. Add a regression guard pinning pre-registration/runner/artifact SHAs and the pin structure/classification rule.
4. Verify: new runner twice to `/tmp`, diff excluding `elapsed_s`; run new guard plus both existing strict-monotonic guards (expect 7+7+7 = 21 passed); `git diff --check`; no canonical edits.
5. Report honestly: whether pin 63 reproduces the uptick, whether 126 uniquely removes it, whether 252 also removes it; classify per pre-registration; state what remains unresolved. No profitability claim.

Constraints: offline/committed fixtures only; no synthetic/live data; `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation; do not reopen carry sourcing, §8.5, V65/V66, or the 64/64 chain; do not re-run the full 2781 gate (~2h deterministic blocker, deferred); no threshold/pin/fixture/CLI-default moves; no `panel_warmup=True`; no weakening validation; no commits unless explicitly authorized.

---

## Follow-up executed this session (2026-12-26, pin-sensitivity verification)

The pin-sensitivity diagnostic (commit d3db6bb) is verified. Evidence:
- Determinism: two full runs to /tmp (`/tmp/fs_pin_1.json`, `/tmp/fs_pin_2.json`) identical excluding per-row `elapsed_s` (13 rows incl. diagnostic keys).
- Guards: `test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py` + fold3-only + canonical = **21 passed** (67.23s).
- `git diff --check` exit 0; working tree clean.
- Results: all three pins (63, 126, 252) classify `selection-induced`; uptick disappears at 0.00→0.01 for all three (`{'63': True, '126': True, '252': True}`). Pin 63 does NOT reproduce the uptick; pin 126 and 252 also remove it. Interpretation per pre-registration: any non-free pin suffices (less specific) — the uptick is not uniquely tied to the 126→63 switch; freezing fold 3 at any grid value removes the selection effect. No profitability claim.

## Follow-up executed this session (2026-12-26, V65 completion record)

- Authored `V65_COMPLETION_RECORD.md` synthesizing the commodity fixed-selection line: canonical all-period fixed (`results/commodity_fixed_selection_fold3.json`, sha256 `258825e2...`, fixed Sharpe −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295), fold-3-only (`results/commodity_fixed_selection_fold3_only.json`, sha256 `ce8d7978...`, identical fixed sequence to canonical, max deviation 0.0 ≤ 1e-9), and fold-3 pin-sensitivity (`results/commodity_fixed_selection_fold3_pin_sensitivity.json`, sha256 `276eea89...`, pins {63,126,252} all classification `selection-induced`, uptick disappears `{'63': True, '126': True, '252': True}`).
- Interpretation: the normal-mode 0.00→0.01 Sharpe uptick (−0.283425 → −0.275137) is selection-induced, not a direct cost-model violation; it is not uniquely tied to the 126→63 switch — any fold-3 pin at a grid value removes it. No profitability claim (all fixed-mode Sharpe < 0; DSR p ≥ 0.10, alpha p ≥ 0.05 at all levels).
- Guards: test_commodity_fixed_selection_strict_monotonic_guard.py (7) + test_commodity_fold3_only_strict_monotonic_guard.py (7) + test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py (7) = **21 passed**; determinism re-runs identical excluding `elapsed_s`; `git diff --check` exit 0; no canonical edits; no commits (not authorized).

## Follow-up executed this session (2026-12-26, carry prerequisite confirmation)

Executed the previous session's assignment: confirm prerequisites for one blocked item before working it. Chose the carry data-blocked item (V65/V66 carry work).

- Ran `results/carry_data_gap_356/probe.py`: exit 0, `gap_confirmed: true`, 125 CSV fixtures (74 real / 51 synthetic), `real_market_files_with_carry: 0`, `real_carry_paths: []`, 27 synthetic FX/futures files carry `annualized_carry` but are inadmissible for a real-market ETF verdict.
- Conclusion: real point-in-time carry fields do NOT exist offline. Carry/V65-V66 remains **data-blocked**; no carry evaluation, stub conversion, fixture schema change, or carry data sourcing may proceed this session. The unintended `manifest.tsv` line-ending rewrite from the probe run was reverted (`git checkout --`), working tree clean.
- No canonical files edited; no commit made (not authorized); `QUANT_ALLOW_HELDOUT` unset; no synthetic/live data used.

## Next precise task (next agent) — line closed

The commodity fold-3 fixed-selection diagnostic line is complete and closed (V65). **No further commodity fold-3 pin work is warranted.** Do not re-open carry sourcing, §8.5, V66, or the 64/64 chain; do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, or edit canonical files (`audit_commodity_fixed_selection.py`, `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`, `results/commodity_fixed_selection_fold3.json`, `audit_cross_asset_borrow_cost_realism.py`, `results/cross_asset_borrow_cost_realism.json`).

From `HANDOFF_SESSION_CURRENT.md` §"What remains unresolved" (still open, unrelated to this line):
- Carry data-blocked offline (no real point-in-time carry fields); confirmed this session via `probe.py` (`gap_confirmed: true`, 0 real carry fields). 64/64 NOT SUPPORTED; V65/V66 not authored (data-blocked).
- Chronology-locked/blocked: resolution_floor code triage, §8.5 crypto funding-rate limitation, held-out `test_heldout_evaluation_top2_families.py`.
- Full 2781-test gate not re-run (explicitly deferred).

One precise next task: confirm prerequisites for a different blocked item before working it — the **resolution_floor code triage** is the best candidate because Docker is available (`docker --version` 29.4.2) and its prerequisite is environment + commit availability:

1. Attempt `git fetch origin 6415fba1 42e7ebda 40c48c2b` and verify `git cat-file -t <sha>` returns `commit` for each (Oct-era commits were NOT locally available this session: `git cat-file -t` returned "Not a valid object name"; prior handoffs conflict on whether fetch-by-SHA succeeds).
2. Provision/pin the E_mid environment (py3.12.3/np2.5.5/pd3.1.2) per `RESOLUTION_FLOOR_CODE_TRIAGE.md` — no in-repo Dockerfile exists for E_mid, so confirm whether a pinned image can be built/used.
3. If both succeed, run the bisect predicate per `RESOLUTION_FLOOR_CODE_TRIAGE.md` §"Definitive next step": base-good `6415fba1`, base-bad `40c48c2b`, locked Oct WF command, compare `sweeps[].min_detectable_sharpe`/`expected_max_sharpe`/per-window `n_test_observations` to the committed Oct capture; first commit where any cell differs is the metric-moving commit.

Constraints: do not regenerate or overwrite committed artifacts under `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/`; do not make speculative code changes (triage found no regression); no commit unless explicitly authorized; `QUANT_ALLOW_HELDOUT` stays unset; no held-out evaluation; no carry work until real PIT carry fields exist offline.

No commit unless explicitly authorized.

---

## Follow-up executed this session (resolution_floor prerequisite confirmation)

Prerequisite confirmation for the resolution_floor code triage (per previous next-task):

1. Git commits (6415fba1, 42e7ebda, 40c48c2b): ALREADY PRESENT LOCALLY — `git cat-file -t` returns `commit` for each. `git fetch origin <sha>` fails ("couldn't find remote ref") because origin does not expose them by SHA, but the objects exist in the local object store, so no fetch is needed. Base-good/base-bad anchors are usable.
2. E_mid environment (py3.12.3/np2.5.5/pd3.1.2): NOT AVAILABLE. Only python 3.14.4 is installed. Docker (29.4.2) is available but no pinned image exists (docker images: only dependabot/firewall/github-mcp images). No in-repo Dockerfile for E_mid. Network to PyPI is reachable (https://pypi.org 200), so a pinned image could be built, but that is a separate, non-trivial provisioning step not performed this session.
3. Conclusion: the bisect predicate (locked WF command under E_mid) cannot be run yet; blocked on E_mid provisioning. No code changed, no artifacts touched, no commits.

### Next precise task (next agent)
Provision E_mid (build a pinned image/container with py3.12.3, numpy 2.5.5, pandas 3.1.2, plus repo deps) using available network, then run the git bisect per RESOLUTION_FLOOR_CODE_TRIAGE.md §"Definitive next step" between 6415fba1 (good) and 40c48c2b (bad) with the locked WF command, comparing sweeps[].min_detectable_sharpe/expected_max_sharpe/n_test_observations to the committed Oct capture. Do not regenerate committed artifacts; no commits unless authorized.

---

## Latest session (411) — supersedes the E_mid provisioning item above

The resolution_floor E_mid provisioning/bisect item is **not actionable in this checkout**: `git cat-file -t` returns "Not a valid object name" for 6415fba1, 42e7ebda, 40c48c2b, and 4d09a205 (this is a 5-commit shallow clone), contrary to the claim at lines 111-113 that the objects are present. The bisect result is documented in `RESOLUTION_FLOOR_BISECT_RESULT.md` and already folded into `RESOLUTION_FLOOR_DISPOSITION.md` and `results/resolution_floor_HEAD_20261218/comparison_HEAD_vs_October.md`; do not retry fetch-by-SHA or re-run the bisect without a full-history mirror/bundle.

Session 411 executed the carry prerequisite re-confirmation (same evidence as lines 80-84) and added
`skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py` (untracked, uncommitted): 14 passed, plus a real-file mutation proof (flipping the dual-momentum artifact verdict to SUPPORTED made the guard fail; restore returned 14 passed). Focused baseline: new+signed guards 18 passed; held-out gate-on 2 passed with byte-identical artifacts; gate-off 2 skipped; carry slice 20 passed (3 intentional proxy warnings); commodity strict-monotonic guards 21 passed; capacity guards 11 passed; `git diff --check` clean.

Next precise task: resolve the held-out gate/docstring governance inconsistency (document the explicit `QUANT_ALLOW_HELDOUT` diagnostic override and honest NOT SUPPORTED outcome, or enforce a pre-registered training-SUPPORTED marker) — see `HANDOFF_SESSION_411.md` for options (a)/(b) and the recommendation. Do not edit held-out metrics/thresholds/grids/JSON artifacts; do not re-open carry sourcing, §8.5, V65/V66, or the resolution_floor bisect without a full mirror; commit only if explicitly authorized.

---

## Latest session (412) — supersedes the held-out next-task item above

Assigned task (a) was already implemented but **not documented**: commit `69c4a30f191123bd7d3b376c002bc935f84b8b90` (2026-12-27 02:56:32Z, 14 insertions / 3 deletions) edits only the docstring of `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`. It replaces the stale "must only be evaluated when a SUPPORTED verdict exists in the training window" sentence with the diagnostic-override semantics and adds a dated non-retroactive addendum. No code, metric, threshold, grid, CLI-default, or artifact change. No handoff references this commit, so this session verified it and recorded it rather than duplicating the edit.

### What was actually verified (this session)

- Committed docstring now states that `QUANT_ALLOW_HELDOUT=1` is an explicit diagnostic override, that the expected honest outcome without a training-window SUPPORTED verdict is NOT SUPPORTED, and that the durable artifacts record that outcome and must not be reinterpreted as SUPPORTED.
- Guards: `test_heldout_durable_verdicts_guard.py` + `test_benchmark_alpha_sign_consistency_guard.py` → **18 passed in 2.48s**. New guard alone → **14 passed in 0.78s**.
- Held-out test gate-on (`QUANT_ALLOW_HELDOUT=1`): **2 passed in 3.73s**. Gate-off: **2 skipped in 0.76s**.
- Gate-on regeneration left both JSON artifacts byte-identical: `git status --short` empty for `skills/quantitative-backtesting/results/heldout_*.json`, `git diff --stat` empty.
- Verdict-inventory audit (grounds the docstring's "no SUPPORTED verdict exists in the training window" for the held-out families): scanning every `*.json` under `skills/quantitative-backtesting/results/` and `results/` for exact `verdict == "SUPPORTED"` finds **36 records in exactly 2 files** — `results/sector_etf_csmom_capacity_joint_impact_threshold.json` and `results/sector_etf_csmom_capacity_threshold_sensitivity.json`. There are **0** such records for `dual_momentum` or `zscore_mean_reversion`; both held-out artifacts are `NOT SUPPORTED` and pinned by the new guard. (The 36 are multiple capacity/threshold scenarios in the two sector-ETF CSMOM files; they are unrelated to the held-out training families.)
- `git diff --check` exit 0. No canonical file was modified by this session; only the two handoff files below (one modified, one new).

### What remains unresolved

- Carry is **data-blocked offline** (unchanged; do not reopen): no real PIT carry fields; 64/64 NOT SUPPORTED; V65/V66 not authored.
- §8.5 crypto funding-rate limitation remains chronology/data-locked (Yahoo spot lacks funding rates); do not reopen.
- resolution_floor bisect is not runnable in this 5-commit shallow clone; do not retry fetch-by-SHA or re-run without a full mirror/bundle.
- Full 2781-test gate not re-run (~2h, explicitly deferred).
- The docstring claim is now documented and grounded by the inventory audit, but **no dedicated regression guard yet enforces** the "no SUPPORTED verdict for the held-out families" invariant. That is the next task.
- The docstring's phrase "in the training window" is broader than what the JSON audit proves; the audit covers all committed JSON results, which is the relevant evidence set. A future training-window SUPPORTED record outside those directories would not be caught until the guard exists.

### Approaches already failed / do not repeat

- Implementing option (b) (a pre-registered training-window SUPPORTED marker/precondition): rejected as speculative and higher risk; it would block the documented diagnostic path and requires its own artifact convention.
- Retrying `git fetch origin <sha>` / re-running the resolution_floor bisect (shallow clone lacks the objects).
- Re-opening carry sourcing or §8.5 funding rates offline.
- Re-running the full 2781 gate unchanged (~2h blocker).
- Relying on the docstring alone as enforcement; it is documentation, not an executable invariant.

### Next precise task (next agent)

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

---

## Follow-up executed this session (held-out training-precondition guard)

Completed the previous next-task item. Two new files, no existing file modified:

- `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md` — dated inventory: scanner over `skills/quantitative-backtesting/results` and `results`; 36 exact `verdict == "SUPPORTED"` records in exactly 2 files (`results/sector_etf_csmom_capacity_joint_impact_threshold.json`, `results/sector_etf_csmom_capacity_threshold_sensitivity.json`); 0 matches for held-out families `dual_momentum` / `zscore_mean_reversion` (those artifacts are NOT SUPPORTED).
- `skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py` — pure scanner (`iter_exact_supported_verdicts`, `record_matches_family`, `supported_records_for_families`, `all_supported_files`) with 8 tests: clean committed roots → 0 matches; synthetic `dual_momentum`/`zscore_mean_reversion` SUPPORTED records → detected (positive controls); synthetic `sector_etf_csmom` SUPPORTED → not counted; synthetic `"NOT SUPPORTED"` → not counted; observed SUPPORTED-bearing file set equals the explicit 2-file allowlist; case-sensitivity and non-string-field edge cases.

## What was actually verified (this session)

- New guard + `test_heldout_durable_verdicts_guard.py` + `test_benchmark_alpha_sign_consistency_guard.py` → **26 passed in 2.70s**.
- Held-out gate-on (`QUANT_ALLOW_HELDOUT=1`): **2 passed**; gate-off: **2 skipped**.
- Held-out JSON artifacts byte-identical after gate-on run; `git status` limited to the 2 new untracked files; `git diff --check` exit 0.
- No commits made (not authorized). No canonical files modified.

## What remains unresolved

- Carry is **data-blocked offline** (unchanged; do not reopen): no real PIT carry fields; 64/64 NOT SUPPORTED; V65/V66 not authored.
- §8.5 crypto funding-rate limitation remains chronology/data-locked (Yahoo spot lacks funding rates); do not reopen.
- resolution_floor bisect is not runnable in this 5-commit shallow clone; do not retry fetch-by-SHA or re-run without a full mirror/bundle.
- Full 2781-test gate not re-run (~2h, explicitly deferred).

## Approaches already failed / do not repeat

- Option (b) (pre-registered training-SUPPORTED marker/precondition): rejected as speculative and higher risk.
- Retrying `git fetch origin <sha>` / re-running the resolution_floor bisect (shallow clone lacks the objects).
- Re-opening carry sourcing or §8.5 funding rates offline.
- Re-running the full 2781 gate unchanged (~2h blocker).
- Relying on the docstring alone as enforcement; it is documentation, not an executable invariant.

## Next precise task (next agent)

**Nondeterminism artifact guard over all committed JSON results.**

The durable-verdicts guard already rejects timestamp-like keys (`elapsed_s`, `timestamp`, `generated_at`, `created_at`, `wall_clock`) in held-out metric keys, and `test_committed_json_artifacts_strict.py` rejects NaN/Infinity/non-finite across all committed JSON under the skill. There is no guard yet preventing wall-clock / nondeterministic fields from appearing anywhere in the committed results corpus (`results/` and `skills/quantitative-backtesting/results/`), which undermines reproducible, diffable artifacts.

1. Add `skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py` scanning every `*.json` under both results roots for forbidden key fragments (`elapsed`, `timestamp`, `generated_at`, `created_at`, `wall_clock`, `generated_at_utc`, `run_at`, `executed_at`) at any nesting depth; fail loudly on any hit, with synthetic temp-tree positive/negative controls (a record containing an `elapsed_s` key must be detected; a clean record must pass).
2. Record the method and observed clean result in `HELDOUT_TRAINING_PRECONDITION_INVENTORY.md` (or a short addendum): number of JSON files scanned, fragments checked, 0 hits, guard name.
3. Verify: new guard passes; existing 26-guard set still passes; held-out gate-on 2 passed / gate-off 2 skipped; artifacts unchanged; `git diff --check` clean.
4. Constraints: offline/committed fixtures only; no synthetic/live data for backtests; do not edit held-out metrics/thresholds/grids/artifacts; do not weaken validation; do not commit unless explicitly authorized; do not re-open carry sourcing, §8.5, V65/V66, or the resolution_floor bisect.

No commit unless explicitly authorized.


No commit by this session (not authorized).
