# Handoff — session 486: baseline re-confirmed; 3 example-output reproducibility failures found

## What changed

Nothing. Baseline re-confirmed only at git level. No code, metric, threshold, grid, fixture, CLI default, JSON artifact, or example output changed. No commit made. HEAD `0420b51`.

## What was actually verified

Environment: system `python3` 3.14.4 (numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2, pytest 9.2.0); `/tmp/quant_venv` was absent, so a clean venv `/tmp/qv2` was created from `skills/quantitative-backtesting/requirements.txt` with the pinned versions and used for verification.

- Four-guard set (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`): **36 passed in 2.85 s**.
- Regression + 2026 OOS set (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`, `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`, `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`): **24 passed in 30.02 s**.
- New tail-window family-wise max-t guard (`test_sma_warmup_paired_familywise_maxt_tail_window`): **8 passed in 17.16 s**; committed JSON reproduces a fresh build; family-wise classification remains `INCONCLUSIVE`, global adjusted p `0.1040895910408959`, `distinguishable_protocols = []`.
- Carry prerequisite probe `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []`.
- `git diff --check`: exit 0. `git status --short`: empty.

## New finding (not previously recorded)

Under the pinned requirements, 3 example-output reproducibility tests fail deterministically (fail on every run, including in the clean `/tmp/qv2` venv):

- `test_trading_costs_sensitivity_json_reproducible.py::test_committed_trading_costs_monte_carlo_matches_seeded_recomputation` — fresh Monte Carlo `mean_sharpe` differs from the committed artifact at ~1e-15 (e.g. `-0.11778190223295489` vs `-0.11778190223295365`), for all four Monte Carlo rows. Deterministic across runs (2/2 failed).
- `test_trading_costs_sensitivity_json_whole_artifact_determinism.py` — 1 failed (same floating-point drift).
- `test_reproducible_backtest_example.py` — 1 failed, 2 passed; the PNG bytes differ (binary diff in the PNG stream / IEND chunk).

None of these modified the 4 tracked example-output files (hashes unchanged before/after each run); the failures are committed-artifact vs fresh-build mismatches, not writer-induced writes. Gate 459 previously reported 0 failed at V69 sha `6dd50e3`; the divergence is environment/build-related (numpy 2.5.4 vs the 2.6.0 reported by session 484, matplotlib rendering), not a source change at HEAD.

## What remains unresolved

Standing blockers unchanged: carry data blocked offline (no real `annualized_carry` fixture); held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); shallow clone blocks the `resolution_floor` bisect (but disposition accepts the HEAD recaptures as current measurement); no V65/V66 authorization; falsification tally 64/64 NOT SUPPORTED; 2026 OOS SMA crossover NOT SUPPORTED on criterion 3 (deflated alpha ratio 0.2597 < 0.5).

New: the 3 example-output reproducibility failures above; broad gate 484 (`bgp_2d470db1a001eECO9jXu7C2646`) is dead — its log has been stuck at ~4% since 2027-01-02T03:28:16Z with no pytest process and no `summary.txt`.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts or example outputs to force a green guard — prohibited.
- Re-running the full 2781-test gate as a blocking 3 h call — deferred; use a persistent background job.
- Re-opening closed falsifications (64/64) — closed.
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORTED — prohibited.

## One precise next task (next agent)

Fix the 3 example-output reproducibility failures, then verify:

1. Diagnose each mismatch:
   - Monte Carlo: determine whether the drift is a numpy/BLAS aggregation-order issue in the generation script (search `generate_multi_asset_data` / Monte Carlo in `run_trading_costs_sensitivity` or the example writer) and make the seeded recomputation bitwise stable under numpy 2.5.4, OR regenerate `examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json` under the pinned requirements and commit the regenerated artifact with a note.
   - PNG: determine whether `reproducible_backtest_example.py` embeds a non-deterministic timestamp/metadata in `tear_sheet.html`/`tear_sheet_summary.json`/PNG and make the writer deterministic (fixed metadata, sorted keys, no wall-clock time).
2. Apply the smallest reversible change. Do not weaken assertions, do not edit research JSON/verdicts/thresholds/pins/fixtures/grids/CLI defaults. Example output artifacts may be regenerated only if the generation is made deterministic and the regeneration is documented.
3. Re-run the 3 tests plus the hash watcher on `examples/example_output/` and `examples/example_reproducible_output/` (before/after SHA256 + `git status --porcelain`); expect all 3 passing and a clean watcher.
4. If the broad suite is still desired, relaunch it as a persistent background job (`python3 -m pytest skills/quantitative-backtesting/tests -q -p no:cacheprovider --tb=short` with the 4 known-slow files ignored; `-n 4` is acceptable) and collect `results/gate_serial_487/summary.txt`, `watcher.diff`, `git_status_after.txt`, and `SUMMARY.md` when it finishes. Do not block the session on it.
