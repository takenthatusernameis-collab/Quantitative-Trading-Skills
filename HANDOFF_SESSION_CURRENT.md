# Handoff — session 442: V70 correction pre-registration drafted; baseline green; execution still authorization-gated

## What changed

- Added `NEXT_DIRECTION_PREREGISTRATION_V70.md`: correction pre-registration superseding the two V69 text slips without editing the frozen V69 pre-registration. It pins the ascending `T` cell order (250, 500, 1000, 2500 outer; 5, 20, 100, 1000 inner; 16 rows), the corrected C3 formula `p = 1 - Phi(SR_annualized)^N` with rejection equivalence `SR_annualized > Phi^{-1}(0.90^(1/N))`, and states that it reports no measurement and does not authorize execution. §4 reconciles the session 441 handoff's "locked 500-first cell order" phrase, which conflicts with `V69_COMPLETION_RECORD.md` (V69 executed ascending; 500-first was the slip).
- Added `skills/quantitative-backtesting/tests/test_v70_preregistration_correction_contract.py` (4 tests): no-measurement/no-execution wording, exact 16-row ascending cell order, corrected C3 equation and invalid `sqrt(T)` form, and frozen V69 artifact hashes.
- No V69 locked file, metric, threshold, grid, fixture, CLI default, or committed JSON artifact was edited. No commit. HEAD unchanged (`e8164b4`).

## Verified (this session, `/tmp/quant_venv/bin/python`, Python 3.14.4)

- Four-guard set → **36 passed** (2.08s)
- Regression guards + `test_2026_oos_sma_crossover` → **24 passed** (21.52s)
- V70 contract + V66–V69 focused set → **26 passed** (54.34s)
- 2026 OOS + data-loader set → **116 passed** (50.82s)
- `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (78 real-market, 0 with carry; 52 synthetic, 27 with carry)
- `git diff --check`: exit 0; working tree has only the V70 doc, new V70 test, and this updated CURRENT (plus untracked `HANDOFF_SESSION_442.md`); no code/metric/threshold/grid/fixture/JSON change.

Full-gate evidence remains `results/gate_serial_384/SUMMARY.md` (568 files, 2800 tests, 0 failures/errors, 13 skipped; consolidated batches 354/383, not one continuous run). The new V70 test is not in that manifest.

## Unresolved (standing constraints)

- V70 execution is not authorized. The §4 ambiguity must be resolved first: the session 441 handoff says "locked 500-first cell order", while the V69 record and runner say V69 executed ascending and 500-first was the text slip. If 500-first is deliberately wanted for a new study, it is a design change requiring a separate new pre-registration and authorization, not a V69 correction.
- Carry data-blocked offline (no `annualized_carry` in committed fixtures); do not fabricate.
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict).
- `resolution_floor` bisect terminal in this shallow clone (completed earlier in a full clone, pinned to `4d09a205f`).
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66 authorized.
- 2026 OOS SMA crossover NOT SUPPORTED on criterion 3 (DAR 0.2597434247268515 < 0.5); sensitivity records preserve that verdict.
- Full ~2781-test gate not re-run this session; `results/gate_serial_384/SUMMARY.md` remains the consolidated manifest.
- V69 completion record still documents the two slips by design; it was not edited. V69 locked artifacts were not re-run with different seeds/estimators.

## One precise next task (next agent)

1. Read `HANDOFF_SESSION_442.md`, `NEXT_DIRECTION_PREREGISTRATION_V70.md`, and `skills/quantitative-backtesting/tests/test_v70_preregistration_correction_contract.py`; confirm the §4 reconciliation and that V70 withholds execution authorization.
2. If explicit authorization plus methodology review are **not** granted: do not execute V70. Re-run the V70+V66–V69 set (expect 26), the four-guard set (36), the regression set (24), the 2026 OOS set (116), the carry probe (`gap_confirmed: true`, `real_carry_paths: []`), and `git diff --check` (exit 0). Report the baseline green and V70 as a completed documentation correction.
3. If explicit authorization plus methodology review **are** granted: first resolve §4 — ascending order for a deterministic V69 reproduction (master seed `20261228`, same grid/M/alpha/distribution/variants) or a separate new pre-registration if 500-first is deliberately adopted. Then execute only the chosen design, write a new completion record with provenance hashes, verify the V70 contract and V69 provenance guard, and re-run the focused set. Do not edit frozen V69 files, change seeds/`M`/`T`/`N`/`alpha`/variants, or tune to nominal or SUPPORT.

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.
