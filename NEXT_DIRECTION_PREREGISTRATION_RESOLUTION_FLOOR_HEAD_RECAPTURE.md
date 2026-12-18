# Methodological Pre-registration: resolution_floor HEAD Recapture

**Authored:** 2026-12-18 (before any measurement at current HEAD)
**Scope:** Re-capture the two committed `resolution_floor` artifacts at current repository HEAD using the same parameters, to assess whether the measurements reproduce. The existing Oct-2026 captures remain as historical reference; new captures go to a new dated directory.

---

## 1. Target Artifacts to Re-capture

| Artifact | Original Capture Date | Original Script Commit | Description |
|----------|----------------------|------------------------|-------------|
| `results/resolution_floor/cost_sweep_2500_5000_10000.json` | 2026-10-23T04:02:01Z | 42e7ebda6f5c78582e9cb066c85ae61d6064c2dc | Synthetic control fixture: sample size ladder (2500, 5000, 10000) × 3 seeds × 6 cost regimes × both series (no_effect, effect); all three paths (out_of_sample, walk_forward, cpcv) |
| `results/resolution_floor/wf_window_sweep_real_504.json` | 2026-10-22T02:55Z | 6415fba193513fc7890ef14dede858937bd69271 | Real history prefix (first 504 bars of shipped example data): 7 walk-forward window configurations × 1 seed; walk_forward path only |

---

## 2. Exact Commands to Run (Locked Before Measurement)

All commands run from repo root with `env -u QUANT_ALLOW_HELDOUT` and the repo's Python interpreter. The capture script forwards arguments verbatim to `measure_resolution_vs_sample_size.py` and wraps the JSON output in a provenance block.

### 2.1 Cost Sweep (Synthetic Control Fixture)

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json \
  --sizes 2500,5000,10000 --seeds 7,1,2024 \
  --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
  --series both --json
```

**Parameters (explicitly locked):**
- Sample sizes: 2500, 5000, 10000 bars
- Seeds: 7, 1, 2024 (3 seeds per rung)
- Cost regimes (6): `shipped`, `commissions_10bps`, `slippage_5bps`, `impact_0_0005`, `borrow_200bps`, `funding_50bps`
- Series: `both` → `no_effect` and `effect` (2 series)
- Paths: all three (`out_of_sample`, `walk_forward`, `cpcv`) — implicit when `--paths` not specified
- Split: train_frac=0.6, val_frac=0.2, test_frac=0.2 (fixed in measurement tool)
- Total draws per rung: 3 seeds × 2 series = 6
- Total configurations: 3 sizes × 6 cost regimes × 2 series = 36 measured blocks

### 2.2 Walk-Forward Window Sweep (Real History Prefix)

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json \
  --sizes 504 --seeds 7 \
  --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv \
  --json
```

**Parameters (explicitly locked):**
- Sample size: 504 bars (fixed)
- Seed: 7 (single seed)
- Walk-forward windows (7 configurations): `3:2`, `6:1`, `6:2`, `6:3`, `6:6`, `12:2`, `24:2` (train_months:test_months)
- Step: follows test window (non-overlapping OOS windows)
- Data source: `skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv`
- Benchmark source: resolved from same directory (`sample_benchmark.csv`)
- Series: `real_history_prefix` (implicit when `--data` provided without `--series`)
- Path: `walk_forward` only (implicit when `--wf-windows` specified)
- Total draws: 1 seed × 1 series = 1 per window configuration
- Total configurations: 7 window configurations

---

## 3. Fixed Environmental Constants (Locked)

| Constant | Value | Source |
|----------|-------|--------|
| `PLAUSIBLE_MAX_ANNUALIZED_SHARPE` | 2.0 | `walk_forward.py:3416` |
| `PLAUSIBLE_MAX_ANNUALIZED_ALPHA` | 0.10 | `walk_forward.py:3417` |
| Fixture construction (synthetic) | periods=5040, regime_bars=126, drift=0.004, volatility=0.01, strategy_seed=7, benchmark_seed=1007, start=2000-01-03, initial_price=100.0 | `generate_positive_control_data.py` |
| Strategy factory | Time-series momentum with lookback ∈ {20,60,120}, allow_short ∈ {true,false} | Shipped example configuration |
| Benchmarks | Strategy's own series + equal-weight benchmark | Shipped example configuration |
| Commission | 2 bps (0.0002) | Shipped example |
| Slippage | 1 bps (0.0001) | Shipped example |

These constants are read from the framework at capture time via `_plausibility_bounds()` and `_fixture_construction()` in `capture_resolution_floor.py` and recorded in the provenance block. They are not parameters to be tuned.

---

## 4. Pass/Fail Reproduction Criteria

For each measured rung (size × cost regime × series × path combination in the cost sweep; window configuration in the WF sweep), the following metrics are compared between the **original committed capture** and the **new HEAD capture**:

| Metric | Symbol in JSON | Pass Criterion |
|--------|----------------|----------------|
| Minimum detectable Sharpe | `min_detectable_sharpe` | \|new − original\| ≤ 0.05 (absolute) OR ≤ 2% (relative), whichever is larger |
| Expected maximum Sharpe (floor) | `expected_max_sharpe` | \|new − original\| ≤ 0.05 (absolute) OR ≤ 2% (relative), whichever is larger |
| Minimum detectable alpha | `min_detectable_alpha` | \|new − original\| ≤ 0.005 (absolute) OR ≤ 2% (relative), whichever is larger |
| Expected maximum alpha (floor) | `expected_max_alpha` | \|new − original\| ≤ 0.005 (absolute) OR ≤ 2% (relative), whichever is larger |

**Rationale for tolerances:**
- The synthetic control fixture uses deterministic seeds; numerical differences can only arise from dependency version changes (numpy, pandas) or framework logic changes.
- Sharpe values ~1–3 scale: 0.05 absolute ≈ 2–5% relative; alpha values ~0.01–0.1 scale: 0.005 absolute ≈ 5–50% relative (wider relative tolerance because alpha floor is noisier).
- The "whichever is larger" rule prevents false failures on very small values while still catching meaningful drift.

**Aggregate pass criteria:**
- **Cost sweep**: ≥ 95% of all measurable rung-path combinations pass all four metric criteria. (Non-measurable rungs — e.g., CPCV with 0 windows — are excluded from denominator.)
- **WF window sweep**: ≥ 95% of the 7 window configurations pass all four metric criteria. (Configurations with `null` resolution — e.g., 24:2 which cannot fill training window — are excluded from denominator.)

**Binary reproducibility gate:**
- If aggregate pass criteria are met → **REPRODUCED**
- If aggregate pass criteria are NOT met → **DIVERGED** (requires investigation before any overwrite decision)

---

## 5. Output Location (No Overwrite)

New captures written to:
```
results/resolution_floor_HEAD_20261218/
├── cost_sweep_2500_5000_10000.json
└── wf_window_sweep_real_504.json
```

The existing `results/resolution_floor/` directory is **not modified**. The Oct-2026 captures remain as historical reference with their original provenance (including original script commits).

---

## 6. Constraints (Must Be Preserved)

| Constraint | Enforcement |
|------------|-------------|
| `QUANT_ALLOW_HELDOUT` unset | `env -u QUANT_ALLOW_HELDOUT` in all commands |
| No V65 / falsification chain unchanged | Pre-registration does not touch verdicts, criteria, or tally (64/64 NOT SUPPORTED) |
| No validation weakening | All plausibility bounds, thresholds, criteria unchanged |
| `panel_warmup` not flipped | Default (False) preserved |
| No threshold/pin/fixture/CLI default changes | Commands use exact same flags as original captures |
| Real data only for evaluations | Synthetic fixture for cost sweep; shipped example data for WF sweep |
| No commits unless explicitly asked | Working tree changes (new directory) remain uncommitted |
| Offline / committed fixtures only | No network calls; all data from repo assets |

---

## 7. Verification Steps (After Capture)

1. **Provenance validation**: Confirm each new capture's provenance block records:
   - Current HEAD commit (via `script_commit`)
   - Current numpy/pandas/python versions (via `environment`)
   - Identical `fixture_construction` to original
   - Identical `plausibility_bounds` to original
   - Identical `measured` block parameters to original

2. **Metric comparison**: Run a comparison script (ad hoc, not committed) that loads both original and new captures, computes per-rung divergences for the four metrics, and produces a pass/fail table.

3. **Aggregate decision**: Apply the aggregate pass criteria in §4. Record result as REPRODUCED or DIVERGED.

4. **Document outcome**: Append a one-page outcome note to this pre-registration (or a sibling document) with the per-rung divergence table and aggregate decision. Do not overwrite this pre-registration.

---

## 8. What This Pre-registration Does NOT Do

- Does not overwrite or modify any committed artifact in `results/resolution_floor/`
- Does not change any threshold, criterion, plausibility bound, or verdict
- Does not run any held-out evaluation (`QUANT_ALLOW_HELDOUT` remains unset)
- Does not author V65 or modify the 64/64 falsification tally
- Does not modify `data_provenance.json` / `benchmark_provenance.json` (dead vintage per REGENERATION_PLAN.md §18)
- Does not commit any changes

---

## 9. Next Steps After This Pre-registration

1. Execute the two commands in §2.1 and §2.2.
2. Run the comparison and record outcome per §7.
3. If REPRODUCED: no further action needed; the HEAD measurements confirm the Oct captures remain valid at current HEAD.
4. If DIVERGED: open a follow-up investigation (dependency drift? framework logic change?) before any decision about regenerating the committed artifacts.

---

**End of pre-registration.** Grid and criteria locked as of 2026-12-18. No measurements have been run at HEAD for this recapture.