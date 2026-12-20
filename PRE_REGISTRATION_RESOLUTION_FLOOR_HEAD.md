# Pre-registration — resolution_floor HEAD recapture

**Status:** pre-registration (grid + criteria locked BEFORE any measurement).
**Date:** 2026-12-20
**HEAD:** bb2541bf8a551516bf0cf7a811efaea49b059bbc

## 1. Objective

Re-capture the committed `results/resolution_floor/` measurements at current HEAD using
`skills/quantitative-backtesting/scripts/capture_resolution_floor.py`, so the framework's
resolution floors (minimum detectable Sharpe / alpha per sample-size rung, per analysis path,
per cost regime) can be compared against the October 2026 captures. The October captures remain
the historical reference; they are NOT overwritten. The new capture is written to a new path
`results/resolution_floor_HEAD_<date>/`.

This is a measurement beside the verdict: no threshold, plausibility bound, criterion, or
verdict is changed. No profitability or capacity claim is made.

## 2. Scope (bounded)

Two committed captures are re-measured at HEAD with identical parameters:

| Capture | File (historical reference) | New path template |
|---|---|---|
| Cost-sweep ladder | `results/resolution_floor/cost_sweep_2500_5000_10000.json` | `results/resolution_floor_HEAD_<date>/cost_sweep_2500_5000_10000.json` |
| Walk-forward window sweep (real data) | `results/resolution_floor/wf_window_sweep_real_504.json` | `results/resolution_floor_HEAD_<date>/wf_window_sweep_real_504.json` |

Out of scope: `cpcv_sweep_10000.json`, `ladder_*`, `extrapolation_*`, any other
`results/resolution_floor/` artifact; `data_provenance.json`/`benchmark_provenance.json` (dead
2010–2019 AAPL vintage, labelled — do not regenerate or touch); any `results_capacity*`,
`results_tsmom`, or `REGENERATION_PLAN.md` TSMOM overwrite work (separate strand).

## 3. Exact commands (run from repository root)

Environment: offline, committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, system `python3`
(numpy 2.5.5, pandas 3.1.2) or a venv with those packages. `capture_resolution_floor.py`
wraps the measurement tool and appends the provenance block (command, environment, fixture
construction, measured block, plausibility bounds, script commit, measured_at_utc).

### 3.1 Cost-sweep ladder (synthetic control fixture)

```bash
OUT=results/resolution_floor_HEAD_<date>
mkdir -p "$OUT"
python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out "$OUT/cost_sweep_2500_5000_10000.json" \
  --description "HEAD recapture of the October 2026 cost_sweep_2500_5000_10000 resolution capture; measurement beside the verdict, no criterion or bound changed." \
  --note "HEAD recapture; compare against results/resolution_floor/cost_sweep_2500_5000_10000.json (Oct 2026). Do not overwrite the historical file." \
  --sizes 2500,5000,10000 \
  --seeds 7,1,2024 \
  --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
  --series both \
  --json
```

Parameters locked here: sizes {2500, 5000, 10000} bars; seeds {7, 1, 2024}; series {no_effect,
effect}; 6 cost regimes ({shipped, commissions_10bps, slippage_5bps, impact_0_0005,
borrow_200bps, funding_50bps}); path out_of_sample plus reported paths {out_of_sample,
walk_forward, cpcv}; split 0.6/0.2/0.2 (train/val/test). draws_per_rung = 3 seeds × 2 series =
6 per rung; rungs = 3 sizes × 6 regimes × 2 series = 36 measured rows per path reported.

### 3.2 Walk-forward window sweep (real data)

```bash
python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out "$OUT/wf_window_sweep_real_504.json" \
  --description "HEAD recapture of the October 2026 wf_window_sweep_real_504 resolution capture; measurement beside the verdict, no criterion or bound changed." \
  --note "HEAD recapture; compare against results/resolution_floor/wf_window_sweep_real_504.json (Oct 2026). Do not overwrite the historical file." \
  --sizes 504 \
  --seeds 7 \
  --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv \
  --json
```

Parameters locked here: size {504} bars; seed {7}; series {real_history_prefix}; data
`skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv`; benchmark resolved from
the file's directory (`sample_benchmark.csv`); 7 walk-forward windows
{3:2, 6:1, 6:2, 6:3, 6:6, 12:2, 24:2} (train_months:test_months, step follows the test window);
path walk_forward.

## 4. Plausibility bounds (locked)

Read from the framework at capture time and recorded in the provenance block:
- `plausible_max_annualized_sharpe` = 2.0
- `plausible_max_annualized_alpha` = 0.1

These bounds must be unchanged between the October capture and the HEAD recapture. Any change
is a pre-registration violation (do not adjust bounds to force a match).

## 5. Pass / fail criteria for reproduction (locked before measurement)

A "rung" = one row keyed by (series, size or window, cost regime, analysis path). The two
captures are compared rung-by-rung on the fields reported by the measurement tool's
`summary["test_resolution"]` block:

| Field | Criterion | Tolerance |
|---|---|---|
| `min_detectable_sharpe` | recaptured within tolerance of October value | ±5% relative |
| `min_detectable_alpha` | recaptured within tolerance of October value | ±5% relative |
| `expected_max_sharpe` (SR* floor) | recaptured within tolerance of October value | ±2% relative |
| `expected_max_alpha` (alpha* floor) | recaptured within tolerance of October value | ±2% relative |
| `sharpe_beyond_plausible_bound` | must equal October value exactly | exact match |
| `alpha_beyond_plausible_bound` | must equal October value exactly | exact match |
| `plausible_max_annualized_sharpe` / `plausible_max_annualized_alpha` | must remain 2.0 / 0.1 | exact match |
| `n_benchmarks` (real-data capture only) | must be >= 2 (benchmarks resolved) | exact minimum |

A rung PASSES if every applicable criterion above passes. A capture PASSES if every rung
passes. Otherwise the recapture is DIVERGED: record the per-rung divergence (field, October
value, HEAD value, relative difference) and stop — do NOT overwrite or adjust the October
capture, and do not tune tolerances after seeing the HEAD values.

Rationale for tolerances (pre-registered, not fitted to HEAD): min_detectable values carry
`1/sqrt(T)` estimation noise so a small relative band is allowed; expected_max floors are
derived from trial/benchmark dispersion and are more stable, hence the tighter band; the
beyond-bound booleans and plausibility bounds are classification / policy quantities and must
match exactly.

## 6. What "reproduction" means here

The October captures were produced at script commits `42e7ebda...` (cost sweep) and
`6415fba1...` (wf window sweep), which are not current HEAD. Some divergence at HEAD is
therefore expected if the measurement code paths changed between those commits and HEAD.
The pre-registration's job is to (a) quantify that divergence against fixed tolerances and
(b) decide PASS vs DIVERGED — not to declare the October capture wrong. If DIVERGED, the
HEAD capture is published alongside the October capture as a new dated artifact and the
divergence is documented; no claim is made about which is "correct" without further analysis.

## 7. Constraints (preserve)

- `QUANT_ALLOW_HELDOUT` unset; offline, committed fixtures only; no live network.
- No V65; falsification chain tally stays 64/64 NOT SUPPORTED; no held-out evaluation.
- No validation weakened, `panel_warmup` not flipped, no thresholds/pins/fixtures/CLI defaults
  moved, no `scripts/walk_forward.py` edits, no verdict changes.
- All regression guards remain green (the capture script touches no test files).
- Real data only for the real-data capture (`sample_ohlcv.csv` + its directory benchmark).
- No profitability, capacity, or strategy-performance claims.
- Do not modify `data_provenance.json`/`benchmark_provenance.json` (dead vintage, labelled).
- Do not commit unless explicitly asked.

## 8. Open items / evidence gap (for the next agent)

- Handoffs and `REGENERATION_PLAN.md` reference a "187 differing leaves" divergence between the
  October `results/resolution_floor/` captures and current HEAD, "documented in
  `REGENERATION_PLAN.md` §18". `REGENERATION_PLAN.md` contains no §18 about resolution_floor
  (it covers TSMOM stale-artifact overwrite), and no diff evidence for the 187-leaves claim was
  found in-repo. The next agent should verify the divergence claim by running both captures
  and diffing the JSON before interpreting any PASS/DIVERGED outcome, and should record where
  the evidence lives (or close the gap if none exists).
- After the recapture runs, compare rung-by-rung per Section 5 and write the result as a short
  outcome note (PASS or DIVERGED with per-rung table) next to the new capture — a separate
  task from this pre-registration.

## 9. Deliverable for this session

This pre-registration document only (grid + criteria locked, no measurement). The next agent
executes the two commands in Section 3, applies the Section 5 criteria, and records PASS or
DIVERGED.
