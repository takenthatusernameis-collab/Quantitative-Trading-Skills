Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 289)

Added a directly executable common-OOS-window parity check for the futures benchmark-aware suite, plus a fast unit test for its pure logic. The runner itself was **not** modified (it already contained the inline common-window gate and exited 0).

New files (working tree only; no commit, per the task's "no commits unless asked"):

- `skills/quantitative-backtesting/tests/verify_futures_common_window_benchmark_parity.py` (236 lines)
  - `load_runner()` (line 33) loads `run_benchmark_aware_futures_suite.py` without running its `main`.
  - `run_all_classes()` (line 45) loads/executes the same five class modules via the runner's `CLASS_MODULES` / `extract_class_name` / `load_module` / `run_class_test`.
  - `compute_common_window()` (line 59) intersects every class's realized `oos_returns` index; returns an empty index if any window is missing/empty.
  - `compute_common_window_benchmark_returns()` (line 78) reindexes each class's benchmark returns to the common window, drops NaNs (mirroring the runner), and compounds.
  - `evaluate_parity()` (line 102) returns a structured report: execution errors, missing classes, empty window, non-finite values, max pairwise spread vs `TOLERANCE = 1e-12` (line 30), and non-NOT-SUPPORTED verdicts. It never raises.
  - `main()` (line 170) prints the common window, a per-class `BM Own` / `BM Common` table, the max pairwise spread, and exits 0 only on full pass (all executed, all NOT SUPPORTED, parity within 1e-12); exit 1 otherwise with specific issues.
- `skills/quantitative-backtesting/tests/test_verify_futures_common_window_parity_logic.py` (141 lines): 9 pytest cases for `evaluate_parity` using synthetic returns (identical pass, >tolerance divergence fail, within-tolerance pass, missing class fail, empty OOS window fail, execution error fail, SUPPORTED verdict fail, non-finite/inf fail, empty registry fail). It never runs the five expensive backtests (~0.2 s).
- `skills/quantitative-backtesting/tests/README.md`: added the new script to the long-running table (~4.5 min) and to the direct-execution commands, with a note that it is intentionally standalone rather than a pytest test.

No changes to `run_benchmark_aware_futures_suite.py`, any class module, fixtures, thresholds, pins, or CLI defaults.

## What was actually verified (evidence)

- Baseline before this session (runner unchanged): `env -u QUANT_ALLOW_HELDOUT /tmp/quant-venv/bin/python skills/quantitative-backtesting/tests/run_benchmark_aware_futures_suite.py` → **EXIT 0**, all 5 classes NOT SUPPORTED, common window 2017-03-31 to 2022-12-30 (866 bars), common-window benchmark return 0.170640. Runtime ≈4m22s.
- Final new check, same environment and constraints:
  `env -u QUANT_ALLOW_HELDOUT /tmp/quant-venv/bin/python skills/quantitative-backtesting/tests/verify_futures_common_window_benchmark_parity.py` → **EXIT 0**.
  Output: common window 2017-03-31 to 2022-12-30 (866 bars); all five classes NOT SUPPORTED; `BM Common = 0.170640` for every class; `Max pairwise spread: 0.000e+00` (tolerance 1.0e-12); prints `ALL NOT SUPPORTED` and `PARITY OK`.
  Runtime ≈4m22s. Stderr: 7412 lines, but **0** lines matching `Traceback|Error` (warnings only, mainly the carry single-asset fallback).
- Unit tests: `/tmp/quant-venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_verify_futures_common_window_parity_logic.py -q` → **9 passed in 0.21s**.
- Synthetic one-off controls (same cases, before encoding them in the committed test): positive identical → pass; divergence 1.1e-9 → fail with `differ by`; missing class → fail; empty OOS window → fail with `common OOS window is empty`; SUPPORTED verdict → fail; within-tolerance 1e-13 → pass; non-finite (inf) → fail with `non-finite`; empty registry → fail; execution error → fail.
- `python -m py_compile` on both new files → OK; `git diff --check` → OK; no lines >88 chars in the new files after wrapping.
- Working tree: `README.md` modified; two new untracked test/verify files; runner and all class modules untouched.

## What remains unresolved

- The full end-to-end parity check is a standalone ~4.5-minute direct-execution gate, not a pytest test. Only its pure logic is unit-tested. Whether to run the full check in CI/pytest is a separate runtime/timeout decision; it was not added to CI.
- `TOLERANCE = 1e-12` in the new script duplicates the runner's inline `1e-12`. If the runner's tolerance changes, both must be updated; a shared constant would require modifying the verified runner and rerunning it (~4.5 min).
- The new script couples to the runner's helpers (`CLASS_MODULES`, `extract_class_name`, `load_module`, `run_class_test`). Refactoring those helpers would require updating the check.
- The new files are uncommitted in the working tree. The task explicitly said no commits unless asked; the next agent should commit only if explicitly authorized.
- A real-pipeline negative control was not run (only synthetic logic controls plus a real positive run). Optional: wrap the runner's `run_class_test` to perturb one class's `benchmark_returns` by ~1e-9 and assert the check exits 1 with the divergence issue, then restore and confirm the unperturbed check still exits 0.
- §8.5 crypto funding-rate limitation remains open (Yahoo spot lacks funding rates); chronology-locked — do not re-open final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset. Tally stays 64/64.

## Approaches already considered/rejected (do not repeat unchanged)

- Modifying `run_benchmark_aware_futures_suite.py`: rejected — it already had the inline common-window computation and `ALL NOT SUPPORTED` gate, and it was verified exit 0; changing verified code for a duplicate check added risk without new information.
- Duplicating the runner's class registry/execution in the new script: rejected — importing the runner's registry and `run_class_test` guarantees the check exercises the same five classes and the same run path.
- A second full 4.5-minute real-data negative run: not done — the pure `evaluate_parity` failure modes are covered by fast synthetic tests, and the real run proves integration. A real-pipeline negative control remains optional (see unresolved).
- Adding parity checks to other suites without first diagnosing whether their classes have heterogeneous realized OOS windows: deferred — a no-op check would add maintenance without catching anything.

## One precise next task

Extend the common-OOS-window parity gate to the crypto suite, but only after a diagnostic:

1. Run `skills/quantitative-backtesting/tests/run_benchmark_aware_crypto_suite.py` with `QUANT_ALLOW_HELDOUT` unset (offline/committed fixtures) and capture each class's realized OOS window and per-class `benchmark_total_return`. If all five realized windows are identical, record that the futures-style benchmark-window misalignment does not apply to crypto and stop; do not add a no-op check.
2. If the windows differ, add `skills/quantitative-backtesting/tests/verify_crypto_common_window_benchmark_parity.py` mirroring the futures check: load the crypto runner's five class modules, intersect their realized OOS indexes, compound each class's benchmark over the common window, require all five verdicts NOT SUPPORTED and agreement within 1e-12, and exit 0 only on pass. Add a fast synthetic-logic pytest analogous to the futures one. Re-run the crypto runner and the new check; expect the runner's `ALL NOT SUPPORTED` gate and the new check's exit 0 if crypto verdicts remain NOT SUPPORTED.

Evidence for why this is worth checking: the crypto class modules use different grids/lookbacks (carry 21/63/126, cross-sectional/TSMOM 63/126/252, macro regime 63/126, VRP 63/126) and the same 24/12/12 protocol, so their realized OOS windows can differ via warmup/NaN drops just as they did for futures; the crypto/ETF runners currently expose only per-class `benchmark_total_return` computed by `_compute_benchmark_returns`, which inner-joins to each strategy's own window (`skills/quantitative-backtesting/scripts/walk_forward.py:10809`), so cross-class BM returns are not directly comparable unless the windows coincide.

Constraints: `QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; verdicts remain NOT SUPPORTED; tally stays 64/64; no commits unless asked.

(End of file)