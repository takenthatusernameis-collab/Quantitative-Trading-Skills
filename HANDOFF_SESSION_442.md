# Handoff — session 442: V70 correction pre-registration drafted; baseline green; execution still authorization-gated

## What changed

- Added `NEXT_DIRECTION_PREREGISTRATION_V70.md` (107 lines): a correction pre-registration that supersedes the two text slips in the frozen V69 pre-registration without editing it. It pins the ascending `T` cell order (250, 500, 1000, 2500 outer; 5, 20, 100, 1000 inner; 16 rows), the corrected C3 formula `p = 1 - Phi(SR_annualized)^N` with rejection equivalence `SR_annualized > Phi^{-1}(0.90^(1/N))`, and explicitly states that it reports no measurement and does not authorize execution. It includes a §4 reconciliation of the session 441 handoff's "locked 500-first cell order" phrase, which is inconsistent with `V69_COMPLETION_RECORD.md` (V69 executed ascending; 500-first was the slip).
- Added `skills/quantitative-backtesting/tests/test_v70_preregistration_correction_contract.py` (4 tests): asserts the no-measurement/no-execution wording, the exact 16-row ascending cell order, the corrected C3 equation and the invalid `sqrt(T)` form, and that the four frozen V69 artifact hashes are unchanged.
- No V69 pre-registration, runner, results JSON, guard, metric, threshold, grid, fixture, CLI default, or committed JSON artifact was edited. No commit was made. HEAD unchanged (`e8164b4`).

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python`, Python 3.14.4)

| Set | Result | Time |
|---|---|---|
| Four-guard set (4 files) | **36 passed** | 2.08s |
| Regression guards + `test_2026_oos_sma_crossover` (5 files) | **24 passed** | 21.52s |
| V70 contract + V66–V69 focused set (7 files) | **26 passed** | 54.34s |
| 2026 OOS + data-loader set (6 files) | **116 passed** | 50.82s |
| `results/carry_data_gap_356/probe.py` | `gap_confirmed: true`, `real_carry_paths: []` (78 real-market, 0 with carry; 52 synthetic, 27 with carry) | — |
| `git diff --check` | exit 0 | — |
| `git status --short` | only the two new files above (V70, new test); no other changes | — |

The V66–V69 focused set is 22 tests; the V70 contract adds 4, for 26. The 2026 OOS set, four-guard set, and regression set were re-run this session and match session 441's counts.

## What remains unresolved (standing constraints)

- **V70 execution is not authorized.** Only the documentation correction exists. The §4 ambiguity must be resolved before any execution: the session 441 handoff says "locked 500-first cell order", while the V69 record and runner say V69 executed ascending and 500-first was the slip. If 500-first is deliberately wanted for a new study, it is a design change requiring a separate new pre-registration and authorization, not a V69 correction.
- Carry data-blocked offline: no `annualized_carry` in committed fixtures; `real_carry_paths: []`. Do not fabricate.
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict to trigger it.
- `resolution_floor` bisect not runnable in this shallow clone (terminal; completed earlier in a full clone, pinned to `4d09a205f`).
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66 authorized.
- 2026 OOS SMA crossover NOT SUPPORTED on criterion 3 (DAR 0.2597434247268515 < 0.5); sensitivity records preserve that verdict.
- Full ~2781-test gate not re-run this session; `results/gate_serial_384/SUMMARY.md` remains the consolidated manifest (568 files, 2800 tests, 0 failures/errors, 13 skipped, from batches 354/383, not one continuous run). The new V70 test is not in that manifest.
- V69's completion record still documents the two slips by design; it was not edited. V69 locked artifacts were not re-run with different seeds/estimators.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing locked V69 pre-registration/runner/results/guard — prohibited (would break the record).
- Re-running V66–V69 with different seeds/estimators or re-running V69 to chase nominal — prohibited/closed.
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT or nominal — prohibited.
- Re-running the full ~2781-test gate unchanged — ~2h deterministic blocker, not a session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Retrying the `resolution_floor` bisect — terminal in this checkout.

## One precise next task (next agent)

1. Read `NEXT_DIRECTION_PREREGISTRATION_V70.md` and `skills/quantitative-backtesting/tests/test_v70_preregistration_correction_contract.py`; confirm the §4 reconciliation and that V70 still withholds execution authorization.
2. If explicit authorization plus a methodology review are **not** granted: do not execute V70. Re-run the focused V66–V70 set (expect 26 passed), the four-guard set (36), the regression set (24), the 2026 OOS set (116), the carry probe (`gap_confirmed: true`, `real_carry_paths: []`), and `git diff --check` (exit 0). Report the baseline green and V70 as a completed documentation correction. If a future task is needed, it must be one of: an `annualized_carry` fixture appearing, `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict, V70 execution authorization, or a full (non-shallow) clone enabling the `resolution_floor` bisect.
3. If explicit authorization plus methodology review **are** granted: first resolve §4 — choose ascending order for a deterministic V69 reproduction (master seed `20261228`, same grid/M/alpha/distribution/variants) or create a separate new pre-registration if 500-first is deliberately adopted. Then execute only the chosen design, write a new completion record with provenance hashes, verify the V70 contract and V69 provenance guard, and re-run the focused set. Do not edit the frozen V69 files, do not change seeds/`M`/`T`/`N`/`alpha`/variants, and do not tune to nominal or SUPPORT.

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.
