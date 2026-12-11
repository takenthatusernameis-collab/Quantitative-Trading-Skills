Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed.

COMPLETED (session 233): audited regeneration provenance of every committed
JSON in `skills/quantitative-backtesting/results/` per session 232's assigned
task; wrote `RESULTS_PROVENANCE.md` there and §18 of
`FALSIFICATION_CHAIN_FINAL_REPORT.md`. No committed number changed.

## What changed

- NEW `skills/quantitative-backtesting/results/RESULTS_PROVENANCE.md`:
  per-file status with exact commands and normalized fields (below).
- `FALSIFICATION_CHAIN_FINAL_REPORT.md`: new §18 (locked §13/§17 kept).
- Handoffs (`HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_233.md`,
  `HANDOFF_NEXT.md`): this file + next task.

## Findings (actually measured this session)

- **Walk-forward group REPRODUCIBLE.** `walk_forward.py walk-forward`
  (cross_sectional_momentum, SPY label, multi-symbol triple panel,
  24/12/12, grid lookback {10,20} × top 0.4 × bottom 0.2, `--panel-pricing
  book --deflate`) on a `<2025-01-03` truncation of `triple_panel.csv`:
  `metrics.json`, `survivorship_bias.json`, `report.txt`, `tear_sheet.html`,
  all 3 PNGs **byte-identical**; both summaries numerically identical
  (747 obs, Sharpe −0.7956966106824311). Only diffs: 8 schema keys added
  since capture (`config.data/panel_pricing/impact_aggregation/max_impact/
  regime_*`, `summary.max_impact/regime_*` — defaults). Truncation needed
  because current `triple_panel.csv` runs to 2025-12-30 (would add a 4th
  window) and window generation requires data reaching `test_end`
  2025-01-02; the boundary bar contributes no 2025 return. Untruncated
  pre-2025 run gave 2 periods/497 obs — window-emission rule, not drift.
- **`single_asset_power_assessment.json` byte-identical** via
  `scripts/assess_single_asset_power.py` (15 rows; pair-zscore row all-null,
  no `*_runs` runner). Trap: `single_asset_power_assessment.py` is a
  different generator writing the repo-root file.
- **`data_provenance.json`/`benchmark_provenance.json` DATED (dead input):**
  describe 2010–2019 AAPL (2,515 rows, 118,482 B, checksum `3a4067b4…`);
  current `AAPL.csv` = 1,507 rows 2020–2025, checksum `98a93b7b…` (measured
  via `load_data(return_provenance=True)`). Only diff between the pair:
  `symbol_filter`/`name`. Kept unchanged, labelled; never regenerate in place.
- **`resolution_floor/wf_window_sweep_real_504.json` DATED CAPTURE:** rerun
  of its embedded command at HEAD (twice, relative + absolute `--data`;
  identical modulo recorded source path) does NOT reproduce — 187 leaves
  differ (3:2 window: 415→332 obs, 91→30 trials). Its `script_commit`
  `6415fba…` is absent from this repo's history; repo-root capture has a
  different `sweeps` schema despite the same stamp.
- **`resolution_floor/cost_sweep_2500_5000_10000.json` DATED CAPTURE:**
  byte-identical to repo-root capture; source of the `tests/fixtures/` trim
  (`regenerate_cost_sweep_fixture.py`) — do not overwrite. Not rerun
  (multi-hour-class sweep; HEAD rerun would be a new capture, not a check).

## Verification (actually run)

- Core guards + held-out (env var unset): **35 passed, 2 skipped**
  (anti-vacuous 4, inventory 4, normalization 19, extrapolation 8;
  held-out 2 skipped). `git diff --check` clean (re-checked after handoffs).
- `git status` clean after all regens except intended doc changes
  (regenerated `single_asset_power_assessment.json` is byte-identical, so
  no diff). No held-out evaluation run; `QUANT_ALLOW_HELDOUT` never set.
- Deliberately kept committed files byte-unchanged for all stale items:
  regenerating a dead-input provenance or a pre-drift capture in place
  would falsify its embedded provenance / fixture chain.

## Remaining unresolved (pre-existing)

- 29 V-numbers without completion records (§2.1 excludes them).
- §8.3 ("notional-weighted impact" as future work) is partially stale:
  opt-in `--impact-aggregation notional-weighted` already exists in
  `run_backtest.py`/`walk_forward.py`/`utils.py` (default `panel`
  unchanged); committed `walk_forward_summary.json` already carries
  `capacity_notional_weighted*` fields. See next task.
- Test files run walk-forward windows into calendar 2025 on current
  fixtures (e.g. SMA-cross AAPL asserts `n_periods == 4`), while the gated
  held-out file defines Jan–Dec 2025 as held-out. Pre-existing protocol
  tension; untouched this session (no thresholds/fixtures moved).

## Approaches tried (do not repeat unchanged)

- (Worked) Group artifacts by shared in-file config/metrics before rerunning:
  the 7 walk-forward artifacts are one CLI run; provenance pair is one
  `run_backtest` CLI vintage; this avoided 7 separate hunts.
- (Worked) Truncation-to-vintage + boundary-bar test: `<2025-01-01` gave
  2 periods; `<2025-01-03` gave exact committed 3 periods/747 obs — proved
  the emission rule empirically instead of guessing the original end date.
- (Failed, stopped after 2 identical attempts) Reproducing the 504-bar
  sweep via relative vs absolute `--data`: path was not the cause; engine
  drift since the October capture is. Do not retry path variants.
- (Caution) Two same-named generators write `single_asset_power_assessment.json`
  to different directories with different schemas — always check the schema,
  not the filename.

## One precise next task

**Correct §8.3's stale capacity prose against the shipped opt-in**
(documentation-only; no code, default, or pin touched):

1. Verify by inspection: `--impact-aggregation {panel,notional-weighted}`
   in `run_backtest.py` (parser) and `walk_forward.py` (common parser),
   implementation in `utils.py`, and `capacity_notional_weighted*` fields
   in `walk_forward_analysis` summaries (already present in the committed
   `results/walk_forward_summary.json`). Confirm default remains `panel`
   (equal-weighted) in both CLIs.
2. Rewrite §8.3 in `FALSIFICATION_CHAIN_FINAL_REPORT.md`: notional-weighted
   aggregation = implemented opt-in, default unchanged; the remaining open
   items (validation against known liquidity events, regime-dependent
   participation rates) stay listed as future work. Preserve locked
   history (§13) verbatim; this is living-text correction, in the style
   of §18.
3. Verify: grep shows no remaining "currently equal-weighted mean over
   panel" future-work claim for aggregation; core guards 35 passed +
   2 skipped; `git diff --check` clean.

Constraints (unchanged): do not run held-out (no SUPPORTED verdict exists);
do not author V65; do not weaken validation, flip `panel_warmup=True`, move
thresholds, or change any CLI default; real data only for evaluations.
