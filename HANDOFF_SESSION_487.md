# Handoff — session 487: 486 example-output reproducibility fix verified; broad gate 487 relaunch

## What changed

No source, test, fixture, threshold, pin, grid, CLI default, research JSON, verdict, or example-output change was made by this session.

- Commit `4d92e96` (present at session start, auto-commit with an **empty message**) regenerated 6 example artifacts under the pinned environment:
  `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`,
  `.../example_reproducible_output/{data_provenance.json,tear_sheet.html,tear_sheet_summary.json,equity_curve.png,returns_distribution.png}`.
  I did not create or amend it; it was already HEAD after `2004eac` at 11:13:35Z.
- This handoff only.
- Broad gate `487` relaunched as a persistent background job (see below).

## What was actually verified

Environment: clean `/tmp/qv2` venv from `skills/quantitative-backtesting/requirements.txt` — Python 3.14.4, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2, pytest 9.2.0, pytest-xdist 3.8.0. System `python3` has the same numpy/pandas/matplotlib/pytest versions (xdist 3.8.0 also present).

- The three previously failing example-output reproducibility tests now pass, twice in a row under `/tmp/qv2`:
  - `test_reproducible_backtest_example.py` (3 tests) + `test_trading_costs_sensitivity_json_reproducible.py` (2) + `test_trading_costs_sensitivity_json_whole_artifact_determinism.py` (1) — **6 passed in 56.68 s**, then **6 passed in 56.84 s**.
  - The Monte Carlo reproducibility file (2 tests, including the metadata/default check) under system `python3` — **2 passed in 1.19 s**.
- Four-guard set (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`) — **36 passed in 2.89 s**.
- `test_2026_oos_sma_crossover` — **5 passed in 8.25 s**.
- Numeric diff of `trading_costs_sensitivity.json` from `0420b51` to `4d92e96`: **453 float values**, max absolute change **6.661338147750939e-15**, max relative change **6.258059518847439e-11** (near-zero denominators), **zero non-float or structural differences**. No semantic change.
- Regenerated PNGs: old vs new dimensions identical (`600x1800` and `600x1500`), **pixel arrays identical** (`mean_abs_diff = 0.0`); only PNG metadata bytes differ. A fresh regeneration is byte-identical to the committed PNGs (covered by the passing full-artifact test).
- `data_provenance.json` / `tear_sheet.html` / `tear_sheet_summary.json` diff is only `load_timestamp` (`2026-12-26T08:59:55.634808Z` → `2027-01-02T10:02:20.937139Z`), which the reproducibility test normalizes.
- `git diff --check`: exit 0. `git status --porcelain`: clean at session start (before this handoff).

## Broad gate 487 (relaunched)

The previous broad job `bgp_2d470db1a001eECO9jXu7C2646` (gate 484) is dead: its log is frozen at ~4% since `2027-01-02T03:28:16Z` with no pytest process and no `summary.txt`.

Launched persistent job **`bgp_2d622a3c4001Uqgm3fjGMGq36L`** at `2027-01-02T11:22:04Z`, HEAD `4d92e966c288185534d05d1176c2ee1eaec4f3e7`:

```
/tmp/qv2/bin/python -m pytest skills/quantitative-backtesting/tests -q -p no:cacheprovider --tb=short -n 4 \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward.py \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py \
  --ignore=skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
  --ignore=skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py
```

3023 tests collected. The runner (`/tmp/qv2/run_gate_487.sh`, persistent) snapshots SHA-256 of every file in both example-output directories before/after, then writes `results/gate_serial_487/{start.txt,before.sha256,after.sha256,watcher.diff,pytest.log,summary.txt,counts.txt,git_status_after.txt,git_status_example_dirs.txt,SUMMARY.md}`.

- Pass criteria: `watcher.diff` empty, `git_status_example_dirs.txt` empty, `PYTEST_EXIT: 0`, counts show no failures/errors (skips allowed).
- The gate directory is locally excluded via `.git/info/exclude` so the whole-repo status stays clean; the files are on disk and are the job records. If you want them tracked, remove that exclude and commit after collection.
- The job was launched at HEAD `4d92e96`; if this handoff is committed while it runs, `head_end` may be this docs-only commit. No code/artifact changes are involved.

## What remains unresolved

- Commit `4d92e96` has an empty message (auto-commit). **Do not amend it.** It is a snapshot regenerated under numpy 2.5.4 / matplotlib 3.11.2. If the environment changes, the whole-artifact determinism guard will fail; the correct response is a documented regeneration under the pinned interpreter, not tolerance edits or committed-artifact edits.
- Broad gate 487 is still running. Collect when it finishes; do not block on a 3 h shell call.
- Standing blockers unchanged: carry data blocked offline (no real `annualized_carry` fixture); held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); shallow clone blocks the `resolution_floor` bisect (disposition accepts the HEAD recaptures as current measurement); no V65/V66 authorization; falsification tally 64/64 NOT SUPPORTED; 2026 OOS SMA crossover NOT SUPPORTED on criterion 3 (deflated alpha ratio 0.259743 < 0.5).
- The 2026 OOS multiplicity diagnostic is complete and does **not** re-vote: `ROBUSTNESS_SUPPORTED` that the C3 failure is robust to any multiplicity adjustment with N >= 2 (DAR crossing is 1.0009/1.0010; all 31 committed N=2 DARs < 0.5; 28 unique configurations). Primary verdict remains NOT SUPPORTED.
- V70 is a correction pre-registration (cell order / C3 formula text), not a new measurement and not authorization for one. Any new study requires explicit authorization plus methodology review.

## Approaches already failed / avoided (do not repeat)

- Running the broad suite as a blocking 120 s shell call; use a persistent background job with a log and a separate collector.
- Editing example outputs, research JSON, verdicts, thresholds, pins, fixtures, grids, or CLI defaults to force green; weakening byte-identity or adding tolerances.
- Re-opening carry sourcing offline; re-opening the closed 64/64 falsifications; re-running the `resolution_floor` bisect; re-running 2026 OOS to seek a different label.
- Treating ULP-level differences or low statistical power as evidence of zero/non-zero effects or profitability.
- Committing substantive changes without authorization; this session made none (only this docs handoff, if committed).

## One precise next task (next agent)

1. Collect gate 487 when it finishes (or check `background_process status`/`logs` for `bgp_2d622a3c4001Uqgm3fjGMGq36L` and `results/gate_serial_487/`). Record `PYTEST_EXIT`, counts, `head_start`/`head_end`, `watcher.diff` bytes, `git_status_example_dirs.txt`, and the last 40 log lines in `results/gate_serial_487/SUMMARY.md` (the job already writes these).
2. If `watcher.diff` is empty and `git_status_example_dirs.txt` is clean: close the gate-459 write-watcher item as **not reproduced post-481/482** with this evidence; the broad suite is the regression check for the 486 regeneration.
3. If `watcher.diff` is non-empty: identify the writer from the diff (it names the four gate-459 paths), reproduce that specific test against a temp/scratch output, and move only that writer to a scratch dir. Do not weaken assertions or edit committed artifacts.
4. If failures are unrelated to the watcher: triage against the committed state; do not re-open closed falsifications or re-run the `resolution_floor` bisect.
5. If the job is still running when you start and cannot wait: preserve the partial log/job, do not kill it unless it is provably dead; hand off the job ID and partial counts. Do not re-run the broad suite as a blocking 3 h call.
6. No new quant experiment is authorized by this handoff. If a new bounded study is wanted, propose a preregistration and obtain explicit authorization before execution.

## Commit status

This handoff is a docs-only commit (no source/test/artifact changes); the exact SHA is `HEAD` after the commit. The broad job's `head_end` may equal this commit if it commits during the run.