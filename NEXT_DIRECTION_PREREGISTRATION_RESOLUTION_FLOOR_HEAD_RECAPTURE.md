# Next Methodological Direction — Pre-Registration: Resolution Floor HEAD Recapture

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `HANDOFF_SESSION_NEXT.md` / `REGENERATION_PLAN.md` §18
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.
**Target HEAD commit:** `0b8f43e16ee3df07a3684256b12f8bed52fd6481`

---

## 0. Why this direction is genuinely distinct

The `results/resolution_floor/` directory contains committed captures of the resolution-floor measurement machinery (`measure_resolution_vs_sample_size.py` wrapped by `capture_resolution_floor.py`) measured at historical commits. Per `REGENERATION_PLAN.md` §18, the Oct-captured artifacts (`cost_sweep_2500_5000_10000.json` and `wf_window_sweep_real_504.json`) do not reproduce at current HEAD — 187 differing leaves were documented. This is a known, documented gap: the measurement code, fixtures, or environment have evolved since the original captures.

This pre-registration scopes a **HEAD recapture** — re-running the exact same measurement commands at current HEAD to produce new captures that reflect the current codebase state. The existing Oct captures remain as historical reference; the new captures go to a new directory (e.g., `results/resolution_floor_HEAD_20261218/`). This is a measurement-reproducibility task, not a falsification evaluation, and no profitability claim is made.

---

## 1. Chosen Direction

**Recapture the two resolution-floor measurement sweeps at current HEAD using the exact same parameters as the committed captures.**

- **In-scope measurements (two sweeps, identical parameters to committed captures):**
  1. **Cost-regime sweep on synthetic control fixture** — matching `results/resolution_floor/cost_sweep_2500_5000_10000.json` (commit `42e7ebda6f5c78582e9cb066c85ae61d6064c2dc`, measured 2026-10-23).
  2. **Walk-forward window sweep on real history prefix** — matching `results/resolution_floor/wf_window_sweep_real_504.json` (commit `6415fba193513fc7890ef14dede858937bd69271`, measured 2026-10-22).

- **Out of scope:** All other `resolution_floor/` captures (ladder sweeps, CPCV sweeps, extrapolation captures). Those are separate artifacts; if they need recapture, a separate pre-registration is required.

- **Measurement tool:** `skills/quantitative-backtesting/scripts/capture_resolution_floor.py` (the single entry point that wraps `measure_resolution_vs_sample_size.py` and writes the provenance block).

- **Output location:** New directory `results/resolution_floor_HEAD_20261218/` (created by the capture script). Do NOT overwrite `results/resolution_floor/`.

- **Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline only; no validation weakening; no threshold/pin/fixture/CLI default changes; real data only for the real-history sweep; synthetic control fixture for the cost-regime sweep.

---

## 2. Pre-Registered Reproduction Criteria

All criteria must be reported honestly for both sweeps. The criteria define what constitutes "successful reproduction" — they do NOT define a profitability or SUPPORTED/NOT SUPPORTED verdict. This is a reproducibility check on measurement machinery.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | **Provenance block captures the exact command** | The `provenance.command` field in the new capture must match the command executed (verbatim forward of tool args). |
| 2 | **Script commit recorded** | `provenance.script_commit` must equal `0b8f43e16ee3df07a3684256b12f8bed52fd6481` (current HEAD). |
| 3 | **Plausibility bounds unchanged** | `provenance.plausibility_bounds` must equal `{"plausible_max_annualized_sharpe": 2.0, "plausible_max_annualized_alpha": 0.1}`. |
| 4 | **Fixture construction identical** | `provenance.fixture_construction` must match the committed capture (same periods, regime_bars, drift, volatility, seeds, start_date, initial_price). |
| 5 | **Measured block structure identical** | `provenance.measured` must have the same keys: `sizes`, `seeds`, `series`, `cost_regimes` (sweep 1) or `windows`/`step`/`data_source`/`benchmark_source` (sweep 2), `path`, `paths`, `draws_per_rung` or `draws_per_configuration`, `split` (sweep 1 only). |
| 6 | **Divergence tolerance on key metrics (per rung, per draw, per path)** | For each corresponding row (matched by size/seed/series/cost_regime for sweep 1; by window/series for sweep 2), the following fields must not diverge beyond the tolerance:<br/>- `min_detectable_sharpe`: ≤ 0.05 absolute difference<br/>- `expected_max_sharpe`: ≤ 0.05 absolute difference<br/>- `min_detectable_alpha`: ≤ 0.005 absolute difference<br/>- `expected_max_alpha`: ≤ 0.005 absolute difference<br/>- `observed_annualized_sharpe`: ≤ 0.10 absolute difference<br/>- `observed_annualized_alpha`: ≤ 0.01 absolute difference<br/>Divergence beyond tolerance is reported honestly; it does not "fail" the recapture — it documents what changed. |
| 7 | **Structural equivalence** | The new capture must have the same top-level keys (`provenance`, `sweeps`), same sweep keys (`no_effect`/`effect` for sweep 1; `real_history_prefix` for sweep 2), and same per-row structure. Missing or extra rows is a structural divergence and is reported. |

**Verdict semantics:** The recapture produces two new JSON files. A comparison report (generated separately, not part of this pre-registration) will document all divergences against the committed captures. No single PASS/FAIL verdict is issued; the deliverable is the pair of new captures plus an honest divergence summary.

---

## 3. Locked Commands (fixed before measurement)

The commands below are the **exact commands** that will be executed. They are copied from the `provenance.command` fields of the committed captures, with the output path redirected to the new HEAD recapture directory. The capture script forwards everything after its own flags (`--out`, `--description`, `--note`) verbatim to `measure_resolution_vs_sample_size.py`, so the recorded provenance command is exactly what ran.

### Sweep 1: Cost-regime sweep on synthetic control fixture

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json \
  --description "HEAD recapture of cost-regime sweep on synthetic control fixture at commit 0b8f43e" \
  --note "Recapture per NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md; original capture at 42e7ebda (2026-10-23)" \
  --sizes 2500,5000,10000 --seeds 7,1,2024 \
  --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
  --series both --json
```

**Parameters (locked from committed capture):**
- Sample sizes: `2500, 5000, 10000` (business-day bars)
- Seeds: `7, 1, 2024` (three draws per size)
- Series: `both` (measures `no_effect` and `effect` series)
- Cost regimes (6 regimes):
  1. `shipped` — worked example's own costs (commission=2bps, slippage=1bps)
  2. `commissions_10bps` — commission=10bps, slippage=5bps
  3. `slippage_5bps` — commission=0bps, slippage=5bps
  4. `impact_0_0005` — impact_coefficient=0.0005
  5. `borrow_200bps` — borrow_cost=200bps
  6. `funding_50bps` — funding_cost=50bps
- Paths measured: `out_of_sample`, `walk_forward`, `cpcv` (all three, default)
- Split: `train_frac=0.6, val_frac=0.2, test_frac=0.2` (shipped default)
- Fixture: synthetic control fixture (5040 periods, 126 regime_bars, drift=0.004, vol=0.01, strategy_seed=7, benchmark_seed=1007, start_date=2000-01-03, initial_price=100.0)

### Sweep 2: Walk-forward window sweep on real history prefix

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json \
  --description "HEAD recapture of walk-forward window sweep on real history prefix at commit 0b8f43e" \
  --note "Recapture per NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md; original capture at 6415fba1 (2026-10-22)" \
  --sizes 504 --seeds 7 \
  --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
```

**Parameters (locked from committed capture):**
- Sample size: `504` (bars, first N of real history)
- Seeds: `7` (single seed; real data has no seed variation)
- Series: `real_history_prefix` (implicit from `--data` flag)
- Walk-forward windows (7 configurations, train:test months):
  1. `3:2` (step=2)
  2. `6:1` (step=1)
  3. `6:2` (step=2)
  4. `6:3` (step=3)
  5. `6:6` (step=6)
  6. `12:2` (step=2)
  7. `24:2` (step=2) — expected to have 0 periods (training window cannot be filled)
- Step: follows test window (non-overlapping out-of-sample windows)
- Data source: `skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv`
- Benchmark source: `skills/quantitative-backtesting/assets/example_data/sample_benchmark.csv` (resolved from data file's directory)
- Paths measured: `walk_forward` only (the `--wf-windows` flag restricts to this path)
- Cost regime: `shipped` (implicit, no `--cost-regimes` flag passed)

---

## 4. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any HEAD recapture measurement, per the chain constraint that pre-registration must precede measurement. The commands, parameters, and reproduction criteria are copied from the committed captures' provenance blocks and the `REGENERATION_PLAN.md` §18 documentation — no number is tuned to any HEAD measurement. The existing Oct captures remain as historical reference in `results/resolution_floor/`; the new captures go to `results/resolution_floor_HEAD_20261218/`. The `data_provenance.json`/`benchmark_provenance.json` files (dead 2010–2019 AAPL vintage, labelled per §18) are NOT modified.

---

## 5. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed fixtures only; no live network.
- No V65; falsification chain tally unchanged (64/64 NOT SUPPORTED).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Real data only for the real-history sweep; synthetic control fixture for the cost-regime sweep.
- No commits unless explicitly asked; keep results directory as evidence.
- All 22+ regression guards must remain green.

---

## 6. Deliverable

Two new capture files in `results/resolution_floor_HEAD_20261218/`:
1. `cost_sweep_2500_5000_10000.json` — HEAD recapture of the cost-regime sweep
2. `wf_window_sweep_real_504.json` — HEAD recapture of the walk-forward window sweep

Plus (in a subsequent session, not this pre-registration) a divergence comparison report documenting all per-row metric differences against the committed captures, with explicit notation of which divergences exceed the tolerances in §2 criterion 6. The existing `results/resolution_floor/` captures are not modified or deleted.

(End of file)