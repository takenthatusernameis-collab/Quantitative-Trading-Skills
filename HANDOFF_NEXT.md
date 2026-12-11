# Handoff — Next Session: audit `results/*.json` regeneration provenance

Chain tally: **64/64 NOT SUPPORTED (V1–V64), chain closed** per
`FALSIFICATION_CHAIN_FINAL_REPORT.md` (now §17). No held-out evaluation was
run (`QUANT_ALLOW_HELDOUT` never set; no SUPPORTED verdict exists).

## What changed (this session)

- Verified the held-out gate was **already in HEAD** (previous handoff's
  next task): `test_heldout_evaluation_top2_families.py` collects 2 tests,
  both skip without `QUANT_ALLOW_HELDOUT=1`; script mode exits 0 gated.
  Do not re-implement it. Check HEAD before executing carried-forward tasks.
- Measured DualMomentum's documented book/signal exception on the synthetic
  guard panel (gross==net∈{0,1}, net==𝟙[signal>0], signal==n_selected/N,
  equal-weight selected, single-asset book `None`, MultiIndex≡dict) and
  pinned it: `test_panel_book_normalization_regression.py` 15 → **19/19**.
  No strategy code, grids, pins, or thresholds changed.
- `FALSIFICATION_CHAIN_FINAL_REPORT.md` §17 added. Core guards:
  **35 passed, 2 skipped** (anti-vacuous 4, inventory 4, normalization 19,
  extrapolation 8; held-out 2 skipped).

## One precise next task

**Audit regeneration provenance of committed `results/*.json` snapshots**
(`skills/quantitative-backtesting/results/`, excluding the already-regenerated
`protocol_soundness_probe.json` and `walk_forward_cross_family_comparison*.json`):

1. For each remaining JSON (`walk_forward_summary`, `tear_sheet_summary`,
   `single_asset_power_assessment`, `metrics`, `survivorship_bias`,
   `data_provenance`, `benchmark_provenance`): find its generator, re-run it
   into a temp dir, diff vs the committed copy. Normalize explicitly-named
   nondeterministic fields first (e.g. `load_timestamp` in provenance JSONs).
2. Reproducible → record the exact command in a new `RESULTS_PROVENANCE.md`.
   Stale → regenerate deterministically if supported, else label as dated
   snapshot with inputs/limitations there. Never hand-edit numbers.
   (Precedent: `protocol_soundness_probe.json` was stale pre-normalization.)
3. Verify: diff clean modulo stated normalized fields; core guards 35 passed;
   held-out still 2 skipped without the env var.

Constraints: do not run held-out (no SUPPORTED verdict); do not author V65;
do not weaken validation, flip `panel_warmup=True`, or move thresholds.
Note: §8.3 notional-weighted impact already exists as opt-in
`--impact-aggregation` — do not re-implement blindly.
