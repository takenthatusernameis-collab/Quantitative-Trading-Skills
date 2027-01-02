# Gate serial 460 — stale committed trading-costs example artifact repaired

## Result
- Regenerated and tree-updated one synthetic example JSON with the
  documented interpreter; both slow/fast determinism guards now pass.
- Old SHA-256: `ae2a5495e9babdfbf9ef11e5f2513d2ff9aedc2aefa545cb6ccf0580ab9acb36`
- New SHA-256: `58e818d6f137ff52d2c21917ecf0118f961a72e4c239aac12e7f8103a6eaa97f`
- Change: 453 numeric leaves only; 0 key/path, list-length, type, or structural
  differences; max absolute difference 6.661338147750939e-15; max relative
  difference 6.258059519239073e-11; zero differences > 1e-9.
- File: `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`

## Environment
- System `python3` 3.14.4, numpy 2.6.0, scipy 1.18.1, pandas 3.1.2.
- Offline/committed fixtures only; `QUANT_ALLOW_HELDOUT` unset.
- `/tmp/quant_venv/bin/python` does not exist in this environment.

## Pre-change verification (evidence of the defect)
- `test_trading_costs_sensitivity_json_reproducible.py`: **1 failed, 1 passed**
  (1.56 s); Monte Carlo block differs at ~1e-15 relative (e.g.
  `-0.1747691090623409` vs `-0.17476910906234214`).
- `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`: **1 failed**
  in 72.79 s; full regeneration differs from the committed file.
- Root cause: the committed artifact was generated under a different numeric
  environment. A fresh regeneration is deterministic (two runs byte-identical,
  SHA `58e818d6...`, same under 1/4/4 threads) but differs from the committed
  file in 453 numeric leaves with zero structural changes. The file carries no
  toolchain/version metadata, so the original environment cannot be recovered
  locally.
- Reversible proof: replacing the committed file with the fresh regeneration
  made both guards pass (`2 passed`, `1 passed in 71.98 s`) while the fast
  baseline stayed green; the original was restored, then the regeneration was
  kept deliberately for this gate.

## Post-change verification (this gate)
- `test_trading_costs_sensitivity_json_reproducible.py`: **2 passed** in 1.51 s.
- `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`: **1 passed**
  in 71.94 s (full production-grid regeneration, byte-identity and deep equality).
- Four-guard baseline: **36 passed** in 4.13 s.
- Regression + 2026 OOS baseline: **24 passed** in 38.97 s.
- Power-curve sensitivity guard: **15 passed** in 0.33 s.
- Carry prerequisite `python3 results/carry_data_gap_356/probe.py`:
  `gap_confirmed: true`, `real_carry_paths: []` (78 real-market files, 0 with
  carry; 52 synthetic, 27 admissible with carry; manifest unmodified).
- `git diff --check`: exit 0. Diff: 1 file, 453 insertions, 453 deletions.
- No research JSON, verdict, threshold, pin, fixture, grid, CLI default, or
  metadata changed. No strategy/profitability claim is made or implied.

## Remaining unresolved / lower priority
- Gate-459 write-watcher: a full 3 h suite previously modified four tracked
  example-output artifacts, but the modification was not reproduced in focused
  runs. If it recurs, identify the writer with a pre/post `git status` watcher
  and redirect that test to a temp copy; do not weaken assertions. The current
  candidate files are clean.
- No bounded research task is available under current constraints (carry data
  blocked offline, held-out window gated, no V65/V66 authorization, resolution
  floor bisect complete). This gate is a reproducibility repair, not research.

## Next task (next agent)
When commit authorization is available, commit together:
1. the regenerated `trading_costs_sensitivity.json` (SHA `58e818d6...`),
2. `results/gate_serial_460/SUMMARY.md` and `manifest.tsv`,
3. the next `HANDOFF_SESSION_481.md`.
Do not weaken the whole-artifact byte-identity guard with tolerances, and do
not edit research JSONs, verdicts, thresholds, pins, fixtures, grids, or CLI
defaults.

## Approaches already failed / avoided
- Editing committed research JSON, thresholds, pins, fixtures, engine, or CLI
  defaults to make a guard pass.
- Weakening the whole-artifact byte-identity guard with tolerances; the correct
  fix is regenerating the artifact with the documented interpreter.
- Re-running backtests or re-measuring grids to seek a different label
  (violates pre-registration; unnecessary).
- Re-opening closed falsifications (64/64 NOT SUPPORTED) or the completed
  power-curve analysis.
- Treating ULP-level differences or low power as evidence of zero/non-zero
  effects or profitability.

## Commit status
No commit made. Working tree has the regenerated example JSON, this gate record,
and the next handoff (written separately); all uncommitted. Commit authorization
remains pending per the prior handoff constraint.