# Outcome — `resolution_floor/` HEAD recapture (2026-12-18)

**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`
(HEAD `da90510`; grid, seeds, windows, cost regimes, tolerances, and pass/fail
thresholds were locked there before any measurement at this HEAD.)

**Status:** Both pre-registered captures were executed at current HEAD. The
pre-registered binary gate is **DIVERGED for both**. No committed artifact was
overwritten, no validation/pin/fixture/CLI default was changed, and nothing was
committed. The new captures are HEAD measurements for investigation, not
replacements for the October captures.

---

## 1. What was run

Commands exactly as locked in the pre-registration §2, from the repo root, with
`QUANT_ALLOW_HELDOUT` unset:

```bash
# WF window sweep (completed ~00:21 UTC)
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json \
  --sizes 504 --seeds 7 \
  --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv \
  --json

# Cost sweep (completed ~00:47 UTC; multi-hour-class)
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
  --out results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json \
  --sizes 2500,5000,10000 --seeds 7,1,2024 \
  --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
  --series both --json
```

New artifacts (untracked, mode 644, directory 755):

- `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json` (21,362 B)
- `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json` (892,642 B)

Environment for both new captures: Python `3.14.4`, numpy `2.5.5`, pandas
`3.1.2`. The committed captures used Python `3.12.3`, numpy `2.5.4`, pandas
`3.0.6` (WF) / `3.1.0` (cost sweep). The skill pins
`numpy==2.5.4` / `pandas==3.1.1`; the new environment is also off those pins.
Original script commits (`6415fba…`, `42e7ebda…`) are absent from this shallow
history (`git cat-file` fails); HEAD is `da90510efb445b8b2c05260a94a28d82ac3fcd3f`.

---

## 2. Walk-forward window sweep result

Seven locked configurations. The new capture reports `rows[*].paths.walk_forward`
(metrics) and `sweep.stats`; the original reports `sweeps.real_history_prefix.rows`.
Both contain the same seven `(train_months, test_months)` configurations.

Per-config comparison with the pre-registered tolerances
(≤ max(0.05, 2% relative) for the two Sharpe metrics; ≤ max(0.005, 2% relative)
for the two alpha metrics; a config passes only if all four metrics pass):

| Config | Original measurable | New measurable | All-four pass | Note |
|---|---|---|---|---|
| 3:2 | yes | yes | **FAIL** | min Sharpe Δ0.466, exp-max Sharpe Δ0.561, alpha Δ≥0.026 |
| 6:1 | yes (14 positions) | **no** (0 positions, null) | excluded | additional non-reproduction outside the aggregate denominator |
| 6:2 | yes | yes | **FAIL** | min Sharpe Δ0.168, exp-max Sharpe Δ0.299 |
| 6:3 | yes | yes | **FAIL** | min Sharpe Δ0.293, exp-max Sharpe Δ0.291 |
| 6:6 | yes | yes | **FAIL** | min/exp-max Sharpe Δ≈0.29 |
| 12:2 | yes | yes | **FAIL** | min Sharpe Δ0.148, exp-max Sharpe Δ0.080 |
| 24:2 | null | null | excluded | cannot fill training window in either capture |

**Aggregate: 0/5 measurable configs pass all four (0.00%, need ≥95%) → DIVERGED.**
If the original-measurable/new-null 6:1 were counted as a failure instead of
being excluded, it is still a non-reproduction; the gate is DIVERGED either way.

Ad hoc leaf count (four metrics + `n_test_observations`/`n_parameter_trials`/
`n_windows` + `n_periods`/`periods_with_position`, excluding schema keys,
provenance, and the recorded `source` path): **38/63 leaves differ**. The
pre-registration's verification step 1 also found a provenance defect: the new
WF `measured.draws_per_configuration` is **0**, although the real-data capture
is a single draw (should be 1). The cost sweep's `measured`, `fixture_construction`,
and `plausibility_bounds` blocks are equal to the original exactly.

---

## 3. Cost sweep result

108 records in each capture (2 series × 3 sizes × 6 regimes × 3 paths), with
identical keys. 324 measurable rung-path combinations (no nulls). Applying the
pre-registered "all four metrics must pass" rule per rung-path:

- **13/324 = 4.01% pass all four** (need ≥95%) → **DIVERGED**.
- Metric-level (each of the four metrics separately): 420/1296 = 32.41% pass.

By series / path / size (all-four pass counts):

| Slice | Pass/total |
|---|---|
| `no_effect` | 13/162 |
| `effect` | 0/162 |
| `out_of_sample` | 8/108 |
| `walk_forward` | 0/108 |
| `cpcv` | 5/108 |
| size 2500 | 0/108 |
| size 5000 | 2/108 |
| size 10000 | 11/108 |
| each of the six cost regimes | 2–3/54 |

The 13 passing combinations are all `no_effect`, mostly size 10000/5000, and are
OOS or CPCV rows; every `effect` row and every `walk_forward` row fails at least
one metric. The `effect` series is the positive control, so a 0/162 result is
the clearest signal that the divergence is systematic rather than a few noisy
rungs.

### 3.1 Primary root-cause evidence: `n_parameter_trials` is ~3× lower at HEAD

Across all 324 comparable rung-paths, the new `n_parameter_trials` is
**0.250–0.354×** the original (median **0.327**), e.g.:

| Series | Size | Path | Original trials | New trials |
|---|---|---|---|---|
| effect | 2500 | OOS | 189 | 62 |
| no_effect | 2500 | OOS | 233 | 78 |
| effect | 10000 | OOS | 897 | 301 |
| no_effect | 10000 | OOS | 1047 | 343 |

The trial count feeds the Deflated Sharpe/Alpha floors
(`walk_forward.py:3505`, `deflated_sharpe.n_trials`), so a ~3× reduction
mechanically lowers `expected_max_sharpe` / `expected_max_alpha` and shifts
`min_detectable_sharpe` / `min_detectable_alpha`; the observed effect-series
Sharpe is close (2500/shipped OOS: 3.2712 → 3.2530), while the no_effect
observed Sharpe moves more (-1.3942 → -0.9861). The capture does not record the
strategy/param grid or the OOS validation windows, and the original script
commits are absent from history, so the exact config change is not recoverable
from the capture alone.

**Static code observation (not a new measurement):** the current measurement
script uses `sma_crossover` with `PARAM_GRID = {fast_period: [10,20],
slow_period: [30,40]}` and `panel_warmup` defaults to `False`
(`measure_resolution_vs_sample_size.py:205,311`; `walk_forward.py:662`).
The pre-registration §3 instead states a time-series-momentum factory with
lookbacks {20,60,120} and `allow_short` {true,false}; that line does not match
the current tool and should not be used as the grid description. This also
explains the 6:1 result: a 1-month test window is ~21 bars, shorter than the
maximum `slow_period` 40, and with `panel_warmup=False` the signal is generated
on the test window alone, so the slow SMA is flat and no combination selects a
position — hence 0 positions / null resolution, versus 14 positions in the
October capture. This is a code/window-size inference, not a new backtest.

---

## 4. Decision and constraints preserved

- Pre-registered binary gate: **DIVERGED** for both the WF sweep and the cost
  sweep. The October captures remain historical reference; the new HEAD
  captures are not replacements and must not be copied over them.
- No validation weakening, no `panel_warmup` flip, no threshold/pin/fixture/CLI
  default changes, no V65, no held-out evaluation, no profitability claim.
- No commits. `git status` shows the untracked
  `results/resolution_floor_HEAD_20261218/` directory and this outcome note.
- This is consistent with the already-documented 2026-12-11 HEAD rerun
  (`skills/quantitative-backtesting/results/RESULTS_PROVENANCE.md` §4,
  `HANDOFF_SESSION_233.md`): 187 differing leaves, 3:2 415→332 observations and
  91→30 trials, 6:1 14→0 positions. This recapture reproduces that known
  non-reproduction rather than revealing a new one.

---

## 5. What remains unresolved

1. The cause of the systematic ~3× `n_parameter_trials` reduction and the 6:1
   warmup/grid difference between the original (commits absent from history)
   and current HEAD. Candidate factors: strategy/param grid, the OOS validation
   window default, and `panel_warmup`; the capture does not record them.
2. Whether the divergence is also environment-driven (Python 3.14.4 / numpy
   2.5.5 / pandas 3.1.2 vs the original 3.12.3 / 2.5.4 / 3.0.6–3.1.0). The
   synthetic cost sweep is the better test for this because the fixture
   construction is identical and seeded.
3. The correct disposition of the non-reproducing captures: keep as dated
   snapshots, refresh the pinned test fixture/docs, or pre-register an explicit
   grid/warmup/validation change. No overwrite decision should be made before
   the cause is isolated.
4. A fix for `capture_resolution_floor.py:_measured_block`, which reports
   `draws_per_configuration: 0` for a real-data `--data`/`--wf-windows` capture
   (should be 1). Re-capturing the WF artifact after the fix would not change
   the measured payload (deterministic), but it would correct provenance.

---

## 6. One precise next task

**Isolate the cause of the systematic ~3× `n_parameter_trials` reduction and the
6:1 warmup/grid difference between the original captures (script commits absent
from history) and HEAD, using a small follow-up pre-registration for a minimal
diagnostic rather than the full multi-hour cost sweep.** Concretely: author a
short pre-registration for a 2500-bar / `shipped` / seed 7 / both-series /
OOS-only diagnostic (or, if a matching environment is available, re-run the full
locked command under the original environment Python 3.12.3 / numpy 2.5.4 /
pandas 3.1.0), compare its `n_parameter_trials` and floors with the committed
values, and inspect the current OOS validation-window default and
strategy/param grid against the pre-registration's stated tsm grid and the
capture's trial counts. Then fix `_measured_block`'s `draws_per_configuration`
for real-data WF captures and re-capture that artifact. Do not overwrite the
October captures, do not re-run the full cost sweep until the cause is isolated,
and do not change the locked grid/warmup/defaults without a separate
pre-registration.

---

**End of outcome note.**