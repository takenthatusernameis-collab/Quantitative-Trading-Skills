# Handoff — CURRENT: session 447 — carry MultiIndex schema ambiguity fixed and committed (aacdee0); 445 baseline re-confirmed green

Session 445 completed and verified the task assigned by session 444 (run the 41 slow files
from `results/gate_serial_384/` fresh and merge into a continuous `results/gate_serial_445/`
manifest). HEAD was `798cd33`; staged files (gate-443 tree + gate-445 tree + sweep
artifacts + handoff docs + the two carry-schema files) were committed as `aacdee0`
("Enforce exactly-one MultiIndex carry field in CarryStrategy"). Working tree clean.

This session re-confirmed the green baseline: four-guard set **36 passed**, regression
guards + `test_2026_oos_sma_crossover.py` **24 passed**, `git diff --check` exit 0
(no source edits; only `results/*` + handoff docs changed), carry probe
`gap_confirmed: true` with `real_carry_paths: []`.

## What changed (session 445)

No source, metric, threshold, grid, fixture, CLI-default, or results JSON was changed.
Completed `results/gate_serial_445/`:
- `manifest.tsv` — 41 rows, one per slow file from `gate_serial_384`, columns
  `file mode rc tests failed errors skipped file_seconds junit`, matching the 384 format.
- `SUMMARY.md` — totals, coverage, and limitations.
- `logs/` + `junit/` — per-file logs and JUnit XML for all 41 fresh runs.

## What was actually verified

- Identified the 41 slow files as the top-41 slowest rows of `gate_serial_384/manifest.tsv`
  (cumulative historical sum ~5103s, ~1.4h serial); 30 were already present in the staged
  `gate_serial_445/` tree but 4 had empty logs and 2 were script-mode runs with unconfirmed rc,
  and 11 were missing entirely.
- Re-ran all 41 fresh with `/tmp/quant_venv/bin/python` (Python 3.14.4), committed fixtures,
  offline: **41/41 rc=0** (38 pytest = 620 tests, 0 failed/errors/skipped; 3 script = exit 0).
- `git diff --check`: exit 0. No source edits; only `results/gate_serial_445/*` artifacts.
- Four-guard set: **36 passed** in 1.92s.
- Regression guards + `test_2026_oos_sma_crossover.py`: **24 passed** in 22.04s.
- Carry probe `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`,
  `real_carry_paths: []` (78 real-market / 0 with carry; 52 synthetic / 27 with carry).

## What remains unresolved (standing constraints)

- Panel-warmup default: `panel_warmup=False` locked; no sign-safe effect → no default
  change, re-pin, or profitability claim.
- V70 not authorized; carry data-blocked offline (`real_carry_paths: []`); held-out
  2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset); `resolution_floor` bisect
  terminal in shallow clone; falsification chain 64/64 NOT SUPPORTED; 2026 OOS SMA NOT
  SUPPORTED (DAR 0.2597 < 0.5); 384 manifest remains historical for its non-slow rows.

## One precise next task (next agent)

Re-confirm the green baseline and document standing state (no bounded research task is
available under current constraints — carry blocked, held-out gated, V70 not authorized,
bisect terminal):

1. Run the four-guard set (expect 36 passed) and the four regression guards plus
   `test_2026_oos_sma_crossover.py` (expect 24 passed) with
   `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`.
2. Confirm `git diff --check` exit 0 and that the only changes are staged/untracked
   `results/*` + handoff docs (no source edits).
3. Re-confirm carry prerequisite absent via
   `python3 results/carry_data_gap_356/probe.py` (expect `gap_confirmed: true`,
   `real_carry_paths: []`).
4. Report: baseline green, `gate_serial_445` complete (41/41 slow files rc=0), **no bounded
   research task available under current constraints**. A new task becomes available only if
   carry sourcing is resolved, `QUANT_ALLOW_HELDOUT` is set with a SUPPORTED verdict, V70 is
   authorized after resolving §4, or a full clone enables the `resolution_floor` bisect.

Verification commands:
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short   # 36 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short   # 24 passed
git diff --check                      # exit 0
/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py   # gap_confirmed: true, real_carry_paths: []
```

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed
falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.

---

## Session 446 (this handoff) — carry schema ambiguity fixed; baseline re-confirmed

### What changed

- `skills/quantitative-backtesting/scripts/strategy_builder.py:3051-3060`
  (`_resolve_multiindex_carry`): now enforces the documented "exactly one" contract.
  When both `annualized_carry` and `carry` first-level columns are present it raises
  `ValueError` naming both instead of silently preferring `annualized_carry`. Missing
  both still raises as before.
- `strategy_builder.py:2975-2979` (class docstring): removed the stale claim that a
  missing `annualized_carry` implicitly falls back to price momentum; now states the
  call raises unless `allow_momentum_proxy=true` is passed explicitly.
- `skills/quantitative-backtesting/tests/test_carry_strategy_requires_explicit_carry.py:165-215`:
  added `_multiindex_panel_both_fields` and two regression tests
  (`test_multiindex_both_carry_fields_raises_in_signals`,
  `test_multiindex_both_carry_fields_raises_in_target_weights`) asserting the ambiguous
  input raises with a message naming both fields.
- Both files committed as `aacdee0` ("Enforce exactly-one MultiIndex carry field in
  CarryStrategy"); no results JSON, threshold, grid, fixture, CLI default, or pinned value
  changed; no other source file touched. Working tree clean.

### What was actually verified

- Updated carry test file: **22 passed** in 2.30s (20 pre-existing + 2 new).
- All `-k carry` skills tests: **46 passed**, 3131 deselected (41.97s).
- `test_run_backtest.py`: **140 passed** (25.00s).
- Post-commit re-run (session 447, `aacdee0` checked out): focused carry slice **22 passed**
  (2.28s); `test_run_backtest.py` **140 passed** (25.40s); full `-k carry` subset **46
  passed**, 3131 deselected (37.53s). `git status` clean.
- Four-guard set: **36 passed** (1.85s). Regression set +
  `test_2026_oos_sma_crossover.py`: **24 passed** (22.69s).
- Scoped `git diff --cached --check` on the three changed files (two source/test files
  + this handoff): exit 0. The full staged check still flags CRLF line endings in the
  pre-existing `results/gate_serial_443/manifest.tsv` (36 lines, 9 fields, data
  unchanged) — not introduced by this session and left untouched. `git status`: the
  carry files and this handoff staged; no unstaged source edits.
- Before/after behavior: a MultiIndex panel with both levels previously returned
  `annualized_carry` silently; now raises in both `generate_signals` and
  `generate_target_weights`. Single-level panels and the documented `carry` alias are
  unchanged (covered by the existing alias tests).

### What remains unresolved (standing constraints)

- Real-market carry data still absent offline (`real_carry_paths: []`); the ETF carry
  test stays DATA-BLOCKED. Do not fabricate.
- V70 execution not authorized (§4 ambiguity); V69 frozen.
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset).
- `resolution_floor` bisect terminal in this shallow clone (11 commits, squashed).
- Falsification chain 64/64 NOT SUPPORTED; 2026 OOS SMA NOT SUPPORTED (DAR 0.2597 < 0.5).
- Evidence ledger coverage verified: **603/603** current test files appear in
  384 ∪ 443 ∪ 445 (568 historical + 38 new + 41 fresh deltas); no stale entries. A
  single continuous fresh pass of all 603 has not been run (~3h historical sum).
- Minor doc nit (not changed, to avoid post-hoc prereg edits):
  `PANEL_WARMUP_PROTOCOL_SWEEP_PREREG.md` says "4 families × 6 protocols × 2" while the
  executed design is 17 family-protocol cells × 2 settings (17/17 reproduced in 444).

### Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline (blocked).
- Editing locked V69/V70 artifacts, thresholds, pins, fixtures, or CLI defaults to force SUPPORT.
- Re-running V66–V69 with different seeds/estimators; re-opening the 64/64 falsification.
- Treating handoff/doc-only commits as project progress.

### One precise next task (next agent)

Re-confirm the green baseline and document standing state (no bounded research task is
available under current constraints — carry blocked, held-out gated, V70 not authorized,
bisect terminal):

1. Run the four-guard set (expect 36 passed) and the four regression guards plus
   `test_2026_oos_sma_crossover.py` (expect 24 passed) with
   `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`.
2. Confirm `git diff --check` exit 0 and that the working tree is clean (no source edits
   beyond committed `aacdee0`).
3. Re-confirm carry prerequisite absent via
   `python3 results/carry_data_gap_356/probe.py` (expect `gap_confirmed: true`,
   `real_carry_paths: []`).
4. Report: baseline green, commit `aacdee0` durable, **no bounded research task available
   under current constraints**. A new task becomes available only if carry sourcing is
   resolved, `QUANT_ALLOW_HELDOUT` is set with a SUPPORTED verdict, V70 is authorized after
   resolving §4, or a full clone enables the `resolution_floor` bisect.

Verification commands:
```
 /tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short   # 36 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short   # 24 passed
git diff --check                      # exit 0
/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py   # gap_confirmed: true, real_carry_paths: []
```

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed
falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.
