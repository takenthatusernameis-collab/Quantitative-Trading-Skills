# Next Methodological Direction — Pre-Registration: `resolution_floor/` HEAD Recapture

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-17
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `REGENERATION_PLAN.md` §18 / `HANDOFF_SESSION_NEXT.md` — the Oct-captured `results/resolution_floor/` artifacts do not reproduce at current HEAD (187 differing leaves); a `capture_resolution_floor.py` HEAD recapture is a separate task, not an overwrite.
**Chronology:** Authored before any measurement; grid, cost regimes, seeds, series, windows, bounds, and pass/fail criteria are locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The falsification chain is closed: V1–V64 all NOT SUPPORTED, no V65, `QUANT_ALLOW_HELDOUT` unset. The `results/resolution_floor/` skill copies (October captures: `cost_sweep_2500_5000_10000.json`, `wf_window_sweep_real_504.json`, and the dated ladder/extrapolation captures) are self-provenanced measurements recorded at `script_commit` values that predate current HEAD. `REGENERATION_PLAN.md` §18 documents that they do not reproduce at HEAD (187 differing leaves across the skill copies).

This pre-registration scopes a **re-capture of the two resolution_floor captures at current HEAD** using the skill's own entry point `skills/quantitative-backtesting/scripts/capture_resolution_floor.py`, with the exact same parameters as the committed captures. The new captures go to a **new path** (`results/resolution_floor_HEAD_20261217/`); the existing October captures remain untouched as historical reference. This is a provenance/measurement task beside the verdict: no threshold, plausibility bound, criterion, or verdict is changed by it, and no profitability or edge claim is made.

---

## 1. Chosen direction

**Re-capture, at current HEAD, the two committed `resolution_floor/` measurements.**

| Capture | Source (committed) | New path (HEAD recapture) | Data basis |
|---|---|---|---|
| Cost sweep | `results/resolution_floor/cost_sweep_2500_5000_10000.json` | `results/resolution_floor_HEAD_20261217/cost_sweep_2500_5000_10000.json` | Synthetic positive-control fixture (`generate_positive_control_data.py`), shipped cost regime + five swept cost regimes |
| Walk-forward window sweep | `results/resolution_floor/wf_window_sweep_real_504.json` | `results/resolution_floor_HEAD_20261217/wf_window_sweep_real_504.json` | Real history: first 504 bars of `skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv`, benchmarks resolved from the data file's directory |

Both captures are produced by `capture_resolution_floor.py`, which forwards every flag verbatim to `measure_resolution_vs_sample_size.py` and wraps the tool's `--json` output in a provenance block (command, environment, fixture construction, measured block, plausibility bounds, script commit, measured_at_utc).

**Not in scope:** overwriting any existing capture, touching `data_provenance.json`/`benchmark_provenance.json` (dead 2010–2019 AAPL vintage, labelled per §18), regenerating the dated ladder `ladder_2500_to_50000_recapture.json`, the extrapolation captures, or any other `results/resolution_floor/` artifact. A re-capture of those is a separate pre-registration.

---

## 2. Locked measurement grid (fixed before measurement)

### Capture A — cost sweep (same parameters as the committed capture)

Command forwarded to the measurement tool (recorded verbatim in the provenance block):

```
--sizes 2500,5000,10000 --seeds 7,1,2024 --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 --series both --json
```

- **Sample sizes (rungs):** 2,500 / 5,000 / 10,000 bars
- **Seeds:** 7, 1, 2024 (3 draws per series)
- **Series:** both (`no_effect` null calibration + `effect` positive control) → 6 draws per rung
- **Cost regimes (locked):** `shipped` (worked example's own 2 bps commission / 1 bps slippage), `commissions_10bps`, `slippage_5bps`, `impact_0_0005`, `borrow_200bps`, `funding_50bps`
- **Paths measured:** `out_of_sample` (primary), `walk_forward`, `cpcv` (all three, default)
- **Split:** train 0.6 / val 0.2 / test 0.2 (locked literals in `measure_resolution_vs_sample_size.py`)
- **Draws per rung:** 3 seeds × 2 series = 6

### Capture B — walk-forward window sweep on real history (same parameters as the committed capture)

Command forwarded to the measurement tool (recorded verbatim in the provenance block):

```
--sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
```

- **Sample size:** 504 bars (first N bars of the real history)
- **Seed:** 7 (real-history path carries no synthetic draw; seed recorded for provenance parity)
- **Series:** `real_history_prefix`
- **Data:** `skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv`; benchmarks resolved from the file's directory (`sample_benchmark.csv`)
- **Walk-forward windows (train_months:test_months):** 3:2, 6:1, 6:2, 6:3, 6:6, 12:2, 24:2 (7 configurations; step = test month, non-overlapping OOS windows)
- **Paths measured:** walk-forward only (this capture measures the walk-forward path across its own window configurations)
- **Split:** not applicable (walk-forward path uses its own windows)

No level, regime, seed, size, window, series, or path may be added, removed, or changed after seeing any result.

---

## 3. Pre-registered plausibility bounds (read from the framework, not chosen)

The capture script reads these from `walk_forward` at capture time and records them in the provenance block:

| Quantity | Bound | Source |
|---|---|---|
| Plausible max annualized Sharpe (criterion 2 deflation floor) | 2.0 | `PLAUSIBLE_MAX_ANNUALIZED_SHARPE` |
| Plausible max annualized alpha (criterion 5 deflation floor) | 0.10 | `PLAUSIBLE_MAX_ANNUALIZED_ALPHA` |

These bounds are reported with every capture; they are not thresholds the recapture must satisfy — they are the levels the measured resolution converges toward/falls away from. No criterion pass/fail depends on them.

---

## 4. Pass/fail criteria for reproduction (locked before measurement)

The HEAD recapture **reproduces** the committed October capture if and only if all of the following hold, per capture:

| # | Criterion | Threshold |
|---|------|---|
| R1 | The capture runs to exit code 0 and writes valid JSON with a `provenance` block whose `command` matches the locked command above (modulo the absolute path to `measure_resolution_vs_sample_size.py`). | PASS/FAIL |
| R2 | `script_commit` in the new provenance equals current HEAD (`git rev-parse HEAD`). | PASS/FAIL |
| R3 | `measured.sizes`, `measured.seeds`, `measured.series`, `measured.cost_regimes` (capture A) / `measured.windows` + `data_source` + `benchmark_source` (capture B) match the committed capture exactly. | PASS/FAIL |
| R4 | `plausibility_bounds` match the framework bounds (Sharpe 2.0, alpha 0.10). | PASS/FAIL |
| R5 | Per corresponding rung/path/series/draw: absolute divergence of `min_detectable_sharpe` ≤ **0.05** annualized and absolute divergence of `expected_max_sharpe` ≤ **0.05** annualized. Divergence beyond this threshold on any draw is a documented discrepancy, not a silent pass. | PASS/FAIL (with per-draw exception log) |
| R6 | Per corresponding rung/path/series/draw: absolute divergence of `min_detectable_alpha` ≤ **0.002** annualized and absolute divergence of `expected_max_alpha` ≤ **0.002** annualized. | PASS/FAIL (with per-draw exception log) |
| R7 | `first_size_all_within_bound`, `first_size_any_within_bound`, `first_size_all_within_alpha_bound`, `first_size_any_within_alpha_bound`, `floor_at_largest_size`, `alpha_floor_at_largest_size`, and `floor_beyond_plausible_bound`/`alpha_floor_beyond_plausible_bound` flags match the committed capture exactly (None ↔ None). | PASS/FAIL |

**Reproduction verdict:** The recapture is "reproduced" when R1–R4 and R7 pass and R5/R6 hold on every compared draw (zero exceptions). Any exception under R5/R6 is logged with the rung/path/series/seed and both values; the recapture still completes (measurement beside the verdict) and the discrepancy is reported honestly — the task does not tune anything to erase it.

Divergence is expected to be possible because the script commit changed between the October captures and HEAD; the 187 differing leaves documented in §18 are the evidence this recapture exists to quantify. A non-reproduction is a valid, honest outcome and is not retuned.

---

## 5. Chronology note (honesty disclosure)

This pre-registration is authored before either HEAD capture is run. The grid, cost regimes, seeds, series, windows, bounds, and R1–R7 criteria are adopted from the committed October captures' own provenance blocks (which record exactly what they measured) and are not tuned to any HEAD measurement. No HEAD number is known at authoring time.

---

## 6. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed fixtures only; no live network; the cost sweep uses the synthetic control fixture (a formula, never market evidence); the window sweep uses the committed real example data only.
- No V65; do not extend the falsification evaluation chain.
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Real data only for evaluations; no profitability claim.
- All regression guards must remain green; do not commit unless explicitly asked.
- Existing `results/resolution_floor/` October captures remain untouched; new captures go to `results/resolution_floor_HEAD_20261217/`.

---

## 7. Deliverable

1. This pre-registration (grid + criteria locked before measurement).
2. Two new captures at `results/resolution_floor_HEAD_20261217/` produced by `capture_resolution_floor.py` with the locked commands.
3. A comparison report (`results/resolution_floor_HEAD_20261217/HEAD_vs_October_comparison.md`) tabulating R1–R7 per capture: which criteria pass, which diverge, per-draw exceptions under R5/R6 with both values, and an honest reproduction verdict scoped to the measured range. This pre-registration is the execution boundary: measurement happens against this locked grid and criteria.

(End of file)
