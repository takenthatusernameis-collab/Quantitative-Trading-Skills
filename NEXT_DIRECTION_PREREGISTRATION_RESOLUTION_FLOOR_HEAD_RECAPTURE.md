# Next Methodological Direction — Pre-Registration: resolution_floor/ HEAD Recapture

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `HANDOFF_SESSION_NEXT.md` §32–40 ("Produce a methodological pre-registration for the resolution_floor/ HEAD recapture")
**Chronology:** Authored before any measurement; grid, commands, and reproduction criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The `skills/quantitative-backtesting/results/resolution_floor/` directory contains two committed captures that do not reproduce at current HEAD (187 differing leaves documented in `REGENERATION_PLAN.md` §18). The Oct-captured artifacts remain as historical reference; this pre-registration scopes a HEAD recapture using the *same parameters* as the committed captures, written to a new path (`results/resolution_floor_HEAD_<date>/`). This is a methodological measurement task: it verifies whether the resolution-floor machinery produces identical results at HEAD, not an evaluation of any trading hypothesis. No profitability claim is made.

---

## 1. Chosen Direction

**Re-capture the two resolution-floor measurements at current HEAD using `capture_resolution_floor.py` with the exact parameters of the committed captures.**

- **Target captures to re-capture:**
  1. `skills/quantitative-backtesting/results/resolution_floor/cost_sweep_2500_5000_10000.json` (synthetic control fixture, cost sweep)
  2. `skills/quantitative-backtesting/results/resolution_floor/wf_window_sweep_real_504.json` (real history prefix, walk-forward window sweep)

- **Output location:** New directory `results/resolution_floor_HEAD_<YYYYMMDD>/` (date of recapture run) — **NOT** an overwrite of the existing skill copies.
- **Measurement tool:** `skills/quantitative-backtesting/scripts/capture_resolution_floor.py` → forwards to `measure_resolution_vs_sample_size.py`.
- **Environment:** `/tmp/qbtvenv` interpreter, `env -u QUANT_ALLOW_HELDOUT`, offline, committed fixtures only.

---

## 2. Locked Commands (fixed before measurement)

### Capture A — Cost Sweep (synthetic control fixture)

Exact command recorded in the committed capture's provenance (`script_commit`: `42e7ebda6f5c78582e9cb066c85ae61d6064c2dc`):

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python \
  skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_<DATE>/cost_sweep_2500_5000_10000.json \
  --sizes 2500,5000,10000 \
  --seeds 7,1,2024 \
  --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
  --series both \
  --json
```

**Parameters locked from committed provenance:**
- Sample sizes: `[2500, 5000, 10000]` (business-day bars)
- Seeds: `[7, 1, 2024]`
- Series: `both` (measures `no_effect` and `effect` series)
- Cost regimes (6): `shipped`, `commissions_10bps` (10 bps commission, 5 bps slippage), `slippage_5bps` (0 commission, 5 bps slippage), `impact_0_0005` (impact coefficient 0.0005), `borrow_200bps` (200 bps borrow), `funding_50bps` (50 bps funding)
- Paths measured: `out_of_sample`, `walk_forward`, `cpcv` (all three, default when `--paths` not specified)
- Train/val/test split: `0.6 / 0.2 / 0.2` (shipped default)
- Fixture: synthetic control fixture (`generate_positive_control_data.py`), 5040 periods, regime_bars=126, drift=0.004, volatility=0.01, strategy_seed=7, benchmark_seed=1007

### Capture B — Walk-Forward Window Sweep (real history prefix)

Exact command recorded in the committed capture's provenance (`script_commit`: `6415fba193513fc7890ef14dede858937bd69271`):

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
env -u QUANT_ALLOW_HELDOUT /tmp/qbtvenv/bin/python \
  skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_<DATE>/wf_window_sweep_real_504.json \
  --sizes 504 \
  --seeds 7 \
  --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv \
  --json
```

**Parameters locked from committed provenance:**
- Sample size: `504` bars (fixed, single rung)
- Seed: `7` (single seed; real data has no seed variation)
- Walk-forward windows (7 configurations): `(3,2)`, `(6,1)`, `(6,2)`, `(6,3)`, `(6,6)`, `(12,2)`, `(24,2)` — train_months:test_months, step_months = test_months
- Data source: `skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv` (first 504 bars)
- Benchmark source: `skills/quantitative-backtesting/assets/example_data/sample_benchmark.csv` (first 504 bars)
- Series: `real_history_prefix` (single series, real data)
- Path measured: `walk_forward` only (window sweep only measures walk-forward path)
- Note: The 24-month training window cannot be filled on 504 bars; that configuration returns `null` resolution with `n_windows=0` — this is expected and must reproduce.

---

## 3. Pre-Registered Reproduction Criteria

**All criteria must be reported honestly. Any divergence beyond the tolerances below is reported as a reproduction FAIL; no criterion may be cherry-picked.**

For each capture, compare the new HEAD recapture against the committed Oct capture **per rung / per window configuration / per series / per seed / per cost regime / per path**. The comparison metrics are the four resolution-floor summary statistics:

| Metric | Definition |
|--------|------------|
| `min_detectable_sharpe` | Smallest annualized Sharpe the Deflated Sharpe test could confirm (criterion 2 resolution) |
| `expected_max_sharpe` | Deflation benchmark SR* — the floor resolution converges to |
| `min_detectable_alpha` | Smallest annualized alpha the Deflated Alpha test could confirm (criterion 5 resolution) |
| `expected_max_alpha` | Deflation benchmark alpha* — the floor resolution converges to |

### Tolerances (locked before measurement)

| Metric | Max Allowable Absolute Divergence | Rationale |
|--------|-----------------------------------|-----------|
| `min_detectable_sharpe` | ≤ 0.02 | Resolution is ~1/sqrt(T) sensitive; 0.02 ≈ 1% of plausible range at these sample sizes |
| `expected_max_sharpe` | ≤ 0.015 | SR* is a floor estimated from trial Sharpes; small drift expected from numerical precision |
| `min_detectable_alpha` | ≤ 0.005 (50 bps) | Alpha resolution in annualized units; tighter because alpha bound is 10% |
| `expected_max_alpha` | ≤ 0.003 (30 bps) | Alpha* estimated from benchmark alpha dispersion; very stable |

**Additional reproduction checks (exact match required):**
- `provenance.measured` block: sizes, seeds, series, cost_regimes, windows, paths, source_file, benchmark_source — **must match exactly** (these are command parameters, not measurements).
- `provenance.plausibility_bounds`: `plausible_max_annualized_sharpe=2.0`, `plausible_max_annualized_alpha=0.1` — must match exactly.
- `provenance.fixture_construction` (Capture A only): all fields must match exactly.
- `script_commit`: will differ (current HEAD vs. Oct commit) — this is EXPECTED and not a failure.
- `measured_at_utc`: will differ — this is EXPECTED and not a failure.
- `environment` (numpy/pandas/python versions): may differ — report but do not fail on version drift alone.

### Per-Capture Aggregation

**Capture A (cost sweep):** 3 sizes × 3 seeds × 2 series × 6 cost regimes × 3 paths = **324 measurement cells**. Each cell has 4 metrics. Reproduction passes if **≥ 95% of cells** (308/324) are within tolerance on all 4 metrics. The remaining ≤ 5% cells may be flagged for inspection but do not fail the recapture if the divergence is isolated and explained.

**Capture B (wf window sweep):** 1 size × 1 seed × 1 series × 7 windows × 1 path = **7 measurement cells** (one per window config). Each cell has 4 metrics. Reproduction passes if **all 7 cells** are within tolerance on all 4 metrics (small N, exact match expected for real-data prefix). The 24-month window returns `null` — must reproduce `null` exactly.

---

## 4. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any HEAD recapture measurement. The commands, parameters, and tolerances are copied verbatim from the committed captures' provenance blocks; no number is tuned to any HEAD result. The Oct captures remain as historical reference in `skills/quantitative-backtesting/results/resolution_floor/`; the new captures go to `results/resolution_floor_HEAD_<DATE>/` and are **not** committed unless explicitly asked.

---

## 5. Constraints (unchained from the chain)

- `QUANT_ALLOW_HELDOUT` unset throughout.
- Offline, committed fixtures only; no live network.
- No V65; falsification chain 64/64 unchanged.
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Real data only for evaluations (Capture B uses real history prefix); synthetic control fixture for Capture A.
- No profitability claims; this is a methodological reproduction check.
- All 22+ regression guards must remain green.
- Do not modify `data_provenance.json`/`benchmark_provenance.json` (dead vintage, labelled per `REGENERATION_PLAN.md` §18).

---

## 6. Deliverable

Two new capture files in `results/resolution_floor_HEAD_<YYYYMMDD>/`:
1. `cost_sweep_2500_5000_10000.json`
2. `wf_window_sweep_real_504.json`

A comparison report (markdown) documenting:
- Per-cell divergence table for the 4 metrics (Capture A: 324 rows; Capture B: 7 rows).
- Pass/fail summary against the ≥95% / 100% thresholds.
- Any systematic divergence patterns (e.g., all walk-forward cells drift one way).
- `script_commit` of the new captures (current HEAD SHA).
- Explicit statement: "Reproduction PASSED / FAILED" against the locked criteria.

This pre-registration is the execution boundary: measurement happens only in a subsequent session, against these locked commands and criteria.

---

(End of file)