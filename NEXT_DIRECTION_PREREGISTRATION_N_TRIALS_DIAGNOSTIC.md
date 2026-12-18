# Methodological Pre-registration: resolution_floor n_trials Diagnostic

**Authored:** 2026-12-18 (before any measurement for this diagnostic)
**Scope:** Isolate the cause of the systematic ~3x `n_parameter_trials` reduction
between the committed October 2026 `resolution_floor` captures and current HEAD,
using a small synthetic-control diagnostic at 2500 bars / `shipped` / seed 7.
No committed artifact is modified, no threshold/pin/fixture/CLI default is
changed, and nothing is committed.

---

## 1. Problem Statement

The HEAD recapture (`RESOLUTION_FLOOR_HEAD_RECAPTURE_OUTCOME.md`) found that
`n_parameter_trials` at current HEAD is 0.250–0.354× the original committed
values (median 0.327) across all 324 cost-sweep rung-paths, e.g.:

| Series | Size | Path | Original trials | HEAD trials | Ratio |
|---|---|---|---|---|---|
| no_effect | 2500 | OOS | 233 | 78 | 0.335 |
| effect | 2500 | OOS | 189 | 62 | 0.328 |
| no_effect | 10000 | OOS | 1047 | 343 | 0.327 |
| effect | 10000 | OOS | 897 | 301 | 0.336 |

The `n_parameter_trials` feeds the Deflated Sharpe/Alpha floors
(`walk_forward.py:3505`, `deflated_sharpe.n_trials`), so a ~3x reduction
mechanically lowers `expected_max_sharpe` / `expected_max_alpha` and shifts
`min_detectable_sharpe` / `min_detectable_alpha`. This is the primary driver
of the DIVERGED gate result.

Static code observation at HEAD:
- `PARAM_GRID = {"fast_period": [10, 20], "slow_period": [30, 40]}` (4 combos,
  `sma_crossover` factory, from `falsifiable_hypothesis_example.py:219`)
- `panel_warmup=False` (default)
- OOS validation uses walk-forward on the training split with
  `train_months=6, test_months=2, step_months=2`
- Original script commits (`6415fba…`, `42e7ebda…`) are absent from shallow
  history; the original grid/warmup/validation config is not recoverable from
  the capture alone.

Pre-registration §3 states the original used "Time-series momentum with
lookback ∈ {20,60,120}, allow_short ∈ {true,false}" (6 combos), but that line
does not match the current tool and should not be used as the current grid
description.

A focused diagnostic at HEAD (`sma_crossover`, `panel_warmup=False`,
`train=6/test=2/step=2`) on 2500 bars / seed 7 / no_effect OOS gives
`n_parameter_trials=78` (31 walk-forward periods, 10 with 0 eligible combos).
A tsmom grid (6 combos) at the same window gives 57 trials — fewer, not more —
so grid size alone cannot explain the higher original count. `panel_warmup`
(True vs False) does not change trial counts for either strategy on this data.

---

## 2. Exact Commands to Run (Locked Before Measurement)

All commands run from repo root with `env -u QUANT_ALLOW_HELDOUT`.

### 2.1 Baseline: HEAD config at 2500 bars, OOS path only

```bash
env -u QUANT_ALLOW_HELDOUT python3 \
  skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
  --sizes 2500 --seeds 7 --cost-regimes shipped --series no_effect --json \
  --paths out_of_sample
> results/n_trials_diag/baseline_head_2500_noeffect_oos.json
```

Records: `n_parameter_trials`, `expected_max_sharpe`, `n_test_observations`,
`walk_forward_periods`, per-period `trial_sharpes` counts, selection outcomes.

### 2.2 TSMOM grid at same window (tests grid-size hypothesis)

Same as 2.1 but with `--param-grid` override via a small wrapper that sets
`PARAM_GRID = {"lookback": [20, 60, 120], "allow_short": [True, False]}` and
`_STRATEGY_FACTORY = _make_strategy_factory("time_series_momentum")`.

Records same fields as 2.1.

### 2.3 Different walk-forward windows (tests window-config hypothesis)

Same as 2.1 but with `--wf-train-months 3 --wf-test-months 2 --wf-step-months 2`
and `--wf-train-months 12 --wf-test-months 2 --wf-step-months 2` variants.

Records same fields as 2.1.

### 2.4 Panel warmup on/off (tests warmup hypothesis)

Same as 2.1 but with `--panel-warmup` flag added (if supported) or via wrapper
setting `panel_warmup=True`.

Records same fields as 2.1.

---

## 3. Fixed Environmental Constants (Locked)

| Constant | Value |
|---|---|
| Sample size | 2500 bars |
| Seed | 7 |
| Series | no_effect |
| Cost regime | shipped |
| Path | out_of_sample (2.1–2.3), walk_forward (for comparison) |
| Split | train_frac=0.6, val_frac=0.2, test_frac=0.2 |
| Fixture | Synthetic control, periods=2500, strategy_seed=7, benchmark_seed=1007 |
| `PLAUSIBLE_MAX_ANNUALIZED_SHARPE` | 2.0 |
| `PLAUSIBLE_MAX_ANNUALIZED_ALPHA` | 0.10 |
| `QUANT_ALLOW_HELDOUT` | unset |

---

## 4. Pass/Fail Criteria (Diagnostic, Not a Gate)

This is a diagnostic, not a reproduction gate. Success means the diagnostic
identifies which candidate factor(s) explain the ~3x `n_parameter_trials`
reduction. For each variant, record:

- `n_parameter_trials` (OOS path)
- `expected_max_sharpe` (OOS path)
- Number of walk-forward periods
- Number of periods with `best_params=None` (0 trials)
- Per-period trial sharpe counts (distribution)
- Selection outcome counts (`_COMBO_ELIGIBLE`, `_COMBO_FLAT`,
  `_COMBO_DEGENERATE_TRAINING`, `_COMBO_FAILED`)

A variant "explains" the reduction if its `n_parameter_trials` matches the
committed value (233 for no_effect 2500 OOS) within ±5%, or if combining
multiple variants (e.g., grid + window) reproduces it.

---

## 5. Output Location

```
results/n_trials_diag/
├── baseline_head_2500_noeffect_oos.json      (2.1)
├── tsmom_grid_2500_noeffect_oos.json          (2.2)
├── wf_window_train3_2500_noeffect_oos.json    (2.3 variant A)
├── wf_window_train12_2500_noeffect_oos.json   (2.3 variant B)
├── panel_warmup_true_2500_noeffect_oos.json   (2.4)
└── diag_summary.md                            (hand-written summary of findings)
```

No committed artifact is modified. The `results/resolution_floor/` directory
is untouched.

---

## 6. Constraints (Must Be Preserved)

| Constraint | Enforcement |
|---|---|
| `QUANT_ALLOW_HELDOUT` unset | `env -u QUANT_ALLOW_HELDOUT` in all commands |
| No V65 / falsification chain unchanged | Diagnostic does not touch verdicts, criteria, or tally |
| No validation weakening | All plausibility bounds, thresholds, criteria unchanged |
| `panel_warmup` not flipped in production code | Diagnostic may test `panel_warmup=True` as a variant but does not change the default |
| No threshold/pin/fixture/CLI default changes | Commands use the same fixture, split, and bounds as the original |
| Real data only for evaluations | Synthetic control fixture only; no real market data |
| No commits unless explicitly asked | Working tree changes remain uncommitted |
| Offline / committed fixtures only | No network calls; all data from generated synthetic fixture |

---

## 7. What This Pre-registration Does NOT Do

- Does not overwrite or modify any committed artifact in `results/resolution_floor/`
- Does not change any threshold, criterion, plausibility bound, or verdict
- Does not run any held-out evaluation (`QUANT_ALLOW_HELDOUT` remains unset)
- Does not author V65 or modify the falsification tally
- Does not change `panel_warmup` default or any shipped default
- Does not re-run the full multi-hour cost sweep

---

## 8. Next Steps After This Pre-registration

1. Execute the commands in §2 (each takes seconds on synthetic fixture).
2. Record `n_parameter_trials` and supporting fields for each variant.
3. Identify which variant(s) reproduce the committed ~233 trials.
4. If a single variant explains the reduction: document the root cause and
   propose a fix (e.g., restore the original grid/window/warmup via a separate
   pre-registration).
5. If no single variant explains it: combine variants or conclude the original
   configuration is unrecoverable from available evidence, and preserve the
   HEAD captures as dated reference with a documented provenance gap.

---

**End of pre-registration.** Grid, seeds, windows, and criteria locked as of
2026-12-18. No measurements have been run for this diagnostic.
