Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed.

COMPLETED: verified the held-out gate already in HEAD (the previous
handoff's "next task" was already done — do not redo it), measured the
DualMomentum book/signal exception, and pinned it with an executable guard;
added §17 to `FALSIFICATION_CHAIN_FINAL_REPORT.md`.

## What changed

- `skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py`:
  15 → **19 tests**. New: `test_dual_momentum_book_is_documented_exception`
  (×2 param sets: default, lookback=20/top_quantile=0.5),
  `test_dual_momentum_single_asset_book_is_none`,
  `test_dual_momentum_multiindex_book_matches_dict_book`. Module docstring
  updated: DualMomentum is now covered *as a documented exception*, pinning
  long-only book, gross == net ∈ {0,1}, net == 1{signal>0},
  signal == n_selected/n_assets, equal weight 1/n_selected among selected,
  gross <= 1. No strategy code, grid, pin, or threshold touched.
- `FALSIFICATION_CHAIN_FINAL_REPORT.md`: new §17 (held-out gate verified;
  DualMomentum guard; normalization count 15/15 → 19/19 superseded).
- Handoffs (`HANDOFF_SESSION_CURRENT.md`, `HANDOFF_NEXT.md`): this file.

## Verification (actually run, without QUANT_ALLOW_HELDOUT set)

- Held-out: `--collect-only` lists 2 tests; `pytest <file>` → **2 skipped**;
  running it as a script prints the gate reason and exits 0 without
  evaluating. No held-out data was evaluated.
- Normalization guard: **19/19 passed** (was 15/15). Core guards together
  (anti-vacuous + inventory + normalization + extrapolation + held-out):
  **35 passed, 2 skipped**.
- Pre-change measurement (probe on the guard's synthetic 10-asset panel,
  both param sets): gross==net ∈ {0,1} exactly, net−1{signal>0} max 0.0,
  max|net−signal| = 0.9, equal-weight rows, single-asset book `None`,
  MultiIndex-vs-dict max diff 0.0. Invariants were measured before encoding.
- `git diff --check` clean (re-check after handoff edits).

## Remaining unresolved (pre-existing)

- 29 V-numbers without completion records (§2.1 excludes them as unverifiable).
- Committed `results/*.json` snapshots other than the regenerated
  protocol/cross-family ones (`walk_forward_summary`, `tear_sheet_summary`,
  `single_asset_power_assessment`, `metrics`, `survivorship_bias`,
  `data_provenance`, `benchmark_provenance`) have no verified regeneration
  provenance; precedent: `protocol_soundness_probe.json` was stale in
  exactly this way (previous session). See next task.
- §8.3's "notional-weighted impact" recommendation is partially stale:
  opt-in `--impact-aggregation notional-weighted` already exists in
  `run_backtest.py`/`utils.py`; do not re-implement it blindly.

## Approaches tried (do not repeat unchanged)

- (Worked) Measure-once probe of DualMomentum invariants before writing the
  guard, on the guard's own synthetic panel.
- (Resolved) Held-out gate task re-dispatched after completion: HEAD
  (fcdb8ee..e26d4b5) already gates both tests + `__main__`; this session
  only verified it. Check HEAD before executing any carried-forward task.

## One precise next task

**Audit regeneration provenance of committed `results/*.json` snapshots**
(methodological reproducibility; no strategy/pin/threshold changes):

1. For each JSON in `skills/quantitative-backtesting/results/` excluding
   `protocol_soundness_probe.json` and `walk_forward_cross_family_comparison*.json`
   (already regenerated): identify its generator (`walk_forward.py` summary,
   `reporting.py` tear sheet, `single_asset_power_assessment.py`, etc.),
   re-run that generator into a temp output dir, and diff against the
   committed copy. Normalize known-nondeterministic fields before diffing
   (e.g. `load_timestamp` in the provenance JSONs) and state them explicitly.
2. Where the committed copy reproduces: record the exact command in a new
   `RESULTS_PROVENANCE.md` next to the artifacts. Where it is stale
   (pre-normalization numbers or dead inputs): regenerate deterministically
   if the generator supports it, else label the file a dated snapshot with
   its inputs/limitations in `RESULTS_PROVENANCE.md`. Do not hand-edit numbers.
3. Verify: re-run the diff → byte-identical (modulo the stated normalized
   fields); core guards still 35 passed (the 4 guard files above);
   held-out still 2 skipped without the env var.

Constraints (unchanged): do not run held-out (no SUPPORTED verdict exists);
do not author V65; do not weaken validation, flip `panel_warmup=True`, or
move thresholds; real data only for evaluations.
