## Session 404 addendum (authoritative for current HEAD `70f51ae`; supersedes the header above)
- Commit `70f51ae` (reproducibility guard for `PANEL_WARMUP_FAMILY_IMPACT`) verified: 2 passed in 140.53s; only stale TSMOM cells changed; no stale values outside the intentional sentinel.
- Ran the read-only panel warmup-dilution probe and found `PANEL_WARMUP_DILUTION_PROBE.md` stale for TS keep/drop and pooled keep/drop across all four protocols. Updated those rows/lines and corrected interpretation points 3–4 (old text overgeneralized and used +0.14/+0.82; 30/12/12 decline is due to negative real warmup signals, not zeros preserving performance).
- Added `skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py`: full four-protocol probe (~111s), 48 passed; existing cold-start test 3 passed. Working tree has M doc + ?? new test; no commit (not authorized).
- Full handoff: `HANDOFF_SESSION_404.md`. Next task: maintain baseline; run the new doc test (48 passed) and cold-start test (3 passed) after changes; do not re-run the full 2781 gate unchanged; do not reopen carry/closed falsifications/V65/V66/chronology-locked items; commit only if explicitly authorized.

# Handoff — current session: baseline re-verification at HEAD `32ea081` (working tree clean)

## What changed
- None. No source/test/threshold/pin/fixture/CLI-default changes. Working tree clean; `git status --short` empty; `git diff --check` clean (exit 0).
- Confirmed the REGENERATION_PLAN.md is fully executed already: all TSMOM artifacts carry normalized-book values (e.g. `results_capacity/time_series_momentum/walk_forward_summary.json` `capacity_book` = $9,547,472, `total_oos_return` = +22.54%, `oos_sharpe` = 0.8989), matching the plan's expected post-regeneration figures exactly; all 36 live-doc lines and all 6 historical handoffs carry the `[STALE — see REGENERATION_PLAN.md]` annotation.
- Confirmed prior session's sma_crossover syntax repair and `test_examples_compile_guard.py` are in place (44/44 example modules compile).
- Corrected stale HEAD reference: prior handoff cited `de87360`/`c263885`, neither of which exists in this history; actual HEAD is `32ea081` (full `32ea08129232e1519e4bc609a725b9840c095d8a`).

## What was actually verified (this session)
- `python3 skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py`: **4/4 passed** (standalone).
- `pytest` on the three capacity guards: **12 passed in 0.20s**.
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py`: **3/3 passed**.
- `pytest skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q -p no:cacheprovider --tb=short`: **19 passed** (1 expected warning re: symmetric-quantile flat CSMOM signal, documented convention).
- Discovery count = **42 exactly** across `results_*/**/walk_forward_summary.json`.
- No held-out data read or evaluated; `QUANT_ALLOW_HELDOUT` remains unset.
- `git status --short`: empty; `git diff --check`: exit 0.

## What remains unresolved
- No bounded code task available under current constraints (offline/committed fixtures only; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized). Do not fabricate one.
- Full 2781-test gate still not re-run (deterministic ~2h blocker); do not re-run unchanged.
- Carry remains data-blocked offline; 64/64 NOT SUPPORTED and the exhausted committed-fixture space unchanged.
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum remains documented-only (option a).
- Chronology-locked / blocked (do NOT reopen): resolution_floor code triage; §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py` (gated); no V65/V66.

## Next precise task (next agent)
1. Do not fabricate a bounded code task; do not re-run the full 2781-test gate unchanged; do not re-open carry sourcing offline, closed falsifications (64/64), V65/V66, or regenerate committed artifacts (already normalized).
2. Maintain the verified baseline: re-run the consolidated capacity guards after any change; check `git status`/`git diff --check` before any commit; commit only if explicitly authorized.
3. If network/data access arrives: acquire real carry/ETF provenance and author a V66+ pre-registration with explicit falsification criteria before any code change.
4. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, re-open closed falsifications, re-open carry sourcing offline, or re-run the full 2781-test gate unchanged.

## Verification commands
```
python3 skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py  # expect 4/4
python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py -q -p no:cacheprovider --tb=short  # expect 12 passed
python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py  # expect 3/3
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q -p no:cacheprovider --tb=short  # expect 19 passed
git status --short
git diff --check
```

## Session 399 addendum (latest, authoritative for the bug fix)
Fixed a real statistical bug this session and did NOT commit (commit only if
explicitly authorized): the multiplicity-control studies passed `K * benchmark`
to `romano_wolf_stepdown` instead of one config-independent benchmark, inflating
Romano-Wolf adjusted p-values (overly conservative). Fixed in
`tests/_multiplicity_control_harness.py` + 7 local `*_multiplicity_control_*`
files; added `tests/test_multiplicity_romano_wolf_single_benchmark_guard.py`
(static + dynamic). All 13 studies still 0 rejections / NOT SUPPORTED; combined
58/58 pass; capacity guards 12/12; `git diff --check` clean. No committed
artifact encoded the buggy RW p-values. See `HANDOFF_SESSION_399.md` for
before/after numbers and next steps. Do not re-run the full 2781 gate unchanged.

## Session 400 addendum (authoritative status; supersedes the header above)
HEAD is `99e1ac9`, NOT `de87360`. The session-399 Romano-Wolf single-benchmark fix
AND this session's verification are committed in `99e1ac9` (11 files, +244/−19 vs
`e8a2d98`). The 399 addendum's "did NOT commit" note is superseded by that commit.

Verification this session: focused multiplicity/Romano-Wolf set **79/79 passed**;
commodity CSMR real-data test **5/5 passed** with pinned alpha=-0.08035,
alpha_p=0.04031 (significant but negative → signed criterion FAILS, 0/4,
NOT SUPPORTED); 15-family triple suite runner **ALL NOT SUPPORTED, exit 0** (closest
margins: Dual Momentum DSR p=0.1002; CSOM alpha p=0.0859). No source changes this
session; working tree clean before doc additions. See `HANDOFF_SESSION_400.md` for
the full handoff and next task. Do not re-run the full 2781 gate unchanged; commit
only if explicitly authorized.

## Current session addendum (authoritative for current HEAD)
Actual HEAD is `07760cc` (2026-12-26 14:15:42), ahead of `99e1ac9`; working tree
clean (`git status --short` empty; `git diff --check` exit 0). Commit `07760cc`
added cross-family Romano-Wolf single-benchmark guards to
`skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py`
(+68/−1): `CROSS_FAMILY_FILES` (4 reality-check/protocol-C files) and
`NO_BENCHMARK_ALLOWLIST` (2 intentional no-benchmark sites in
`test_cpcv_protocol_c_cross_family_comparison.py:226,407`).
Verified this session (system python 3.14.4 / numpy 2.5.4 / pandas 3.1.1 /
scipy 1.18.1): guard test **4 passed**; cross-family `romano_wolf_stepdown`
end-to-end **4 passed** (15.37s). The one precise next task: run the focused
multiplicity/Romano-Wolf set under system python for environment parity with
session 400's `/tmp/quant_venv` run (79 passed). Command in
`HANDOFF_SESSION_401.md` / see constraints below. Do not re-run the full 2781
gate unchanged. Commit only if explicitly authorized.

## Session 403 addendum (authoritative for current HEAD; supersedes the header above)
Actual HEAD is `c9630db` (2 commits ahead of `07760cc`: `558e1ac` committed
HANDOFF_SESSION_402.md, `c9630db` amended this file's pointer). Both commits are
documentation-only; the code baseline is identical to `07760cc`. Working tree clean
before this addendum; `git diff --check` exit 0.
Verification this session (system python 3.14.4): focused multiplicity/Romano-Wolf
set re-run → **81 passed, 111 warnings in 153.44s**, matching session 402. `/tmp/quant_venv`
does not exist here; system python used. Yahoo still returns HTTP 429, so data
access remains blocked and the V66+ path is not executable.
Full handoff: see `HANDOFF_SESSION_403.md`. Do not re-run the full 2781 gate
unchanged; commit only if explicitly authorized.
