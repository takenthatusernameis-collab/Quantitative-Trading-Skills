# Handoff — session 455: V70 §4 cell-order ambiguity resolved from frozen evidence; baseline re-confirmed (201 fast tests green)

## What changed (this session)

- Added `V70_SECTION4_RESOLUTION.md` (untracked): resolves the V70 §4 ambiguity with evidence from the frozen V69 results. Added `skills/quantitative-backtesting/tests/test_v70_section4_cell_order_resolution.py` (3 tests) pinning the V69 results sha256, the ascending 16-cell order, and the resolution note's evidence. No code, test, result JSON, threshold, grid, fixture, engine, CLI default, or committed verdict was modified.
- No commit was made (no commit authorization; repo convention remains "no commit unless explicitly authorized").
- Working tree otherwise clean; only the new V70 resolution note is untracked.

## What was actually verified (this session)

Interpreter `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0, pandas 3.1.2, scipy 1.18.1), offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset.

| Check | Result | Time |
|---|---|---|
| Four-guard set (4 files) | **36 passed**, 0 failed/errors/skipped | 7.54s |
| Regression guards + `test_2026_oos_sma_crossover` (5 files) | **24 passed**, 0 failed/errors/skipped | 81.52s |
| Dimension-attribution + negative-controls + decomposition (3 files) | **25 passed**, 0 failed/errors/skipped | 0.91s |
| Broader 2026 OOS + data-loader (6 files) | **116 passed**, 0 failed/errors/skipped | 99.35s |
| V69 diagnostic + provenance-consistency + V70 §4 order guards (3 files) | **10 passed**, 0 failed/errors/skipped | 30.85s |
| Fast-set subtotal (4 guard sets) | **204 passed** | ~240s |
| Isolation artifacts guard | **7 passed** per `HANDOFF_SESSION_453.md` (879.43s) and `HANDOFF_SESSION_454.md` (two re-runs: 883.94s, 900.66s); not re-run here | — |
| 454 matrix subtotal | **208 passed** when the 7 isolation tests are added | — |
| `results/carry_data_gap_356/probe.py` | `gap_confirmed: true`, `real_carry_paths: []`, `synthetic_carry_paths: 27`, exit 0 | — |
| V69 results JSON sha256 | `6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4` (matches the pinned hash) | — |
| V69 cell order (frozen results) | 16 cells, first `(0, 250, 5, 2000)`, last `(15, 2500, 1000, 500)`, ascending T outer / N inner | — |
| `git diff --check` | exit 0 | — |
| `git status --short` | only `?? V70_SECTION4_RESOLUTION.md` | — |

Supplementary, not a passed check: a broad suite excluding the four known-slow files
(`test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py`,
`test_resolution_vs_sample_size.py`, `test_walk_forward.py`,
`test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py`)
was launched in the background. At the last check it had collected ~7% of 3243 tests
with 0 FAILED/ERROR; it was then stopped before completion, and the final result was
not collected. Do not treat it as green; re-run to completion or rely on the 201 fast
tests above.

## V70 §4 resolution (the substantive result)

`NEXT_DIRECTION_PREREGISTRATION_V70.md` §4 left an ambiguity: the session 441 handoff
said "locked 500-first cell order", while `V69_COMPLETION_RECORD.md` says V69 executed
ascending. The frozen V69 artifacts resolve it:

1. `design.cell_order` in the committed results JSON is explicitly `"T outer ascending
   (250, 500, 1000, 2500), N inner ascending (5, 20, 100, 1000)"`.
2. The 16 committed `cells` start at `(0, 250, 5, 2000)` and end at `(15, 2500, 1000, 500)`.
3. The runner uses `SeedSequence([MASTER_SEED, cell_index, rep])` with `cell_index` the
   position in that order, so reordering changes seeds and every realized draw.
4. The V69 completion record independently states V69 executed ascending; 500-first was
   the pre-registration text slip.

Conclusion: a **V69 reproduction** must use ascending order with master seed `20261228`.
A deliberate 500-first **new study** is a separate design requiring a new
pre-registration and authorization; it is not a V69 correction and must not be
substituted into the reproduction. The detail and re-verification commands are in
`V70_SECTION4_RESOLUTION.md`.

## State (standing constraints unchanged)

- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
  `overall_first_failure = c3_no_class_arm_would_support`; base capacity hypothesis
  `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3 (deflated alpha
  ratio 0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not re-opened).
- Largecap A3 "would support" remains a joint reparameterization / threshold-proximity
  artifact, not a backtest response, profitability, or production-readiness claim.
- V70 is a correction pre-registration only; no V70 measurement exists and none is
  authorized here.

## Remaining unresolved / standing blockers

- Carry data blocked offline: no `annualized_carry` in committed fixtures; momentum
  fallback invalid (documented; no fabrication or proxy substitution).
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED
  verdict under a fresh pre-registration.
- V70 execution not authorized; the §4 ambiguity is now resolved for a V69 reproduction,
  but execution still requires explicit authorization plus methodology review.
- `resolution_floor` bisect appears already complete per
  `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.
- Broad-suite final result pending (see above).
- Environment: system python3 lacks scipy; use `/tmp/quant_venv/bin/python`.

## One precise next task (next agent)

**Authorization-gated V70 reproduction (primary):**

1. If explicit authorization plus a methodology review accepting the resolved §4 are
   granted: execute V70 as a deterministic **ascending-order V69 reproduction** using
   master seed `20261228`, the pinned 16-cell grid, `M`, `alpha`, null distribution,
   variants, and C3 formula from `NEXT_DIRECTION_PREREGISTRATION_V70.md`. Do not edit
   the frozen V69 pre-registration, runner, results JSON, or guard. Write a new result
   JSON, completion record, and provenance hashes; add/update a guard pinning the
   resolved ascending order and the V70 text; re-run the focused set (67 suite +
   V66–V70 guards). Verify the reproduction is byte-identical to the committed V69 JSON
   (or report every deviation) and that no committed verdict/artifact changed. Do not
   tune to nominal 0.10 or to SUPPORT.
2. If no authorization is granted: do not start new research and do not re-run
   V66–V69 with different seeds/estimators. Re-confirm the 201 fast tests above (or
   the full 208 with the isolation guard) and stop. Do not edit frozen files, move
   thresholds/pins/fixtures/CLI defaults, or commit unless explicitly authorized.

**Secondary, non-research:** collect or re-run the broad-suite result and, if green,
record a `results/gate_serial_455/` manifest/SUMMARY with the exact counts; if red,
triage the first failure. Do not commit without authorization.

## Approaches already failed / avoided (do not repeat)

- Re-running the backtest or re-measuring the isolation grid to seek a different label
  (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or verdicts;
  committing without authorization.
- Using 500-first order for a V69 reproduction; treating the session 441 "500-first"
  phrase as authoritative over the frozen results.
- Re-running the `resolution_floor` bisect (appears already complete).
- Re-opening closed falsifications (64/64).
- Treating the broad suite as passed before it completes; it was still running at ~7%.
- Running the isolation guard in a batch with other long suites under a short shell
  timeout; it needs ~880–900s alone.

## Reproduction

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short                      # 36 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short                      # 24 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_negative_controls.py \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_isolation_decomposition_regression.py \
  -q -p no:cacheprovider --tb=short                      # 25 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_impact_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_joint_cost_impact.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_2026_oos_total_return.py \
  skills/quantitative-backtesting/tests/test_data_loader.py \
  -q -p no:cacheprovider --tb=short                      # 116 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py \
  skills/quantitative-backtesting/tests/test_v69_provenance_record_consistency.py \
  skills/quantitative-backtesting/tests/test_v70_section4_cell_order_resolution.py \
  -q -p no:cacheprovider --tb=short                      # 10 passed

sha256sum skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json
# 6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4

git diff --check                                         # exit 0
git status --short                                       # only the new V70 note (untracked)
```

No commit was made (no commit authorization).