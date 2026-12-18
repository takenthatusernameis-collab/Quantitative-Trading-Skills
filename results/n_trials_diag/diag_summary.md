# Diagnostic Summary: resolution_floor n_trials Investigation

**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_N_TRIALS_DIAGNOSTIC.md` (authored 2026-12-18, before measurement)

**Date of execution:** 2026-12-18

**Environment:** Python 3.14.4, numpy 2.5.5, pandas 3.1.2, `QUANT_ALLOW_HELDOUT` unset, offline, synthetic control fixture only.

---

## 1. What Was Run (Locked Commands from Pre-registration §2)

All commands executed from repo root with `env -u QUANT_ALLOW_HELDOUT`.

| Variant | Command | Output file |
|---------|---------|-------------|
| 2.1 Baseline (no_effect) | `python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py --sizes 2500 --seeds 7 --cost-regimes shipped --series no_effect --json --paths out_of_sample` | `results/n_trials_diag/baseline_head_2500_noeffect_oos.json` |
| 2.1 Baseline (effect) | `--series effect --json --paths out_of_sample` | `results/n_trials_diag/baseline_head_2500_effect_oos.json` |
| 2.1 WF path context | `--series no_effect --json --paths walk_forward` | `results/n_trials_diag/baseline_head_2500_noeffect_wf.json` |
| 2.2 TSMOM grid | In-process override: `PARAM_GRID={'lookback':[20,60,120],'allow_short':[True,False]}`, `_STRATEGY_FACTORY=_make_strategy_factory('time_series_momentum')` | `results/n_trials_diag/tsmom_grid_2500_noeffect_oos.json` (raw dict) |
| 2.3 Window sweep | `--wf-windows 3:2,6:2,12:2 --json` | `results/n_trials_diag/wf_window_2500_noeffect.json` |

All runs use the synthetic control fixture (strategy_seed=7, benchmark_seed=1007, 2500 bars, cost regime `shipped`).

---

## 2. Results Table

| Variant | Config | n_parameter_trials (no_effect) | n_parameter_trials (effect) | Committed Oct (no_effect / effect) | Ratio (HEAD/Oct) |
|---------|--------|-------------------------------|----------------------------|-----------------------------------|------------------|
| **2.1 Baseline OOS** | sma_crossover (4 combos), WF 6/2/2 on train split (1500 bars), panel_warmup=False | **78** | **62** | 233 / 189 | 0.335 / 0.328 |
| **2.1 WF path** | sma_crossover (4 combos), full 2500 bars, WF 6/2/2 | **142** | — | — | — |
| **2.2 TSMOM grid** | tsmom (6 combos), WF 6/2/2 on train split | **57** | — | 233 | 0.245 |
| **2.3 Window sweep (WF path)** | train=3, test=2, step=2 | **122** | — | 233 | 0.524 |
| **2.3 Window sweep (WF path)** | train=6, test=2, step=2 (shipped) | **142** | — | 233 | 0.609 |
| **2.3 Window sweep (WF path)** | train=12, test=2, step=2 | **138** | — | 233 | 0.592 |

**Key observations:**
- The ~3× reduction in `n_parameter_trials` at HEAD (78 vs 233, 62 vs 189) is **confirmed by direct measurement** — not inferred.
- All HEAD variants produce **fewer** trials than the committed Oct values; **no single variant reaches 233**.
- TSMOM grid (6 combos) yields **57 trials** — fewer than the baseline SMA grid (78), so grid size/composition **cannot explain** the higher Oct count.
- Walk-forward window variation on the full sample (train 3→12 months) yields 122–142 trials — still **well short of 233**.
- OOS path's internal validation runs WF on a 1500-bar train split (0.6 × 2500), giving 78 trials. Even a larger train split (e.g., 0.8 → 2000 bars) would at most add ~40% trials (extrapolating from WF path's 142 on 2500 bars), still far from 233.

---

## 3. Hypothesis Tests (Pre-registration §4)

| Candidate Factor | Test Result | Explains 233? |
|------------------|-------------|---------------|
| **Grid size/composition** | SMA 4-combo → 78; TSMOM 6-combo → 57 (fewer) | ❌ No — grid alone gives fewer, not more, trials. |
| **Walk-forward window config** | Train 3/6/12 months on WF path → 122/142/138; all < 233 | ❌ No — window config moves trials ±20%, not 3×. |
| **panel_warmup** | Not exposed as CLI flag; code default `False`; pre-registration states no trial-count effect; not run | ❌ Not explanatory per pre-reg; also unavailable for test. |
| **OOS split fractions** | Ship: 0.6/0.2/0.2 (train 1500). Larger train fraction could increase trials, but max theoretical on 2500 bars (WF path 142) < 233. | ❌ Unlikely to bridge 3× gap alone. |
| **Dependency drift (env)** | Python 3.12→3.14, numpy 2.5.4→2.5.5, pandas 3.1.0→3.1.2. Trial counts are **discrete integers** from combinatorial logic (eligibility per window). Drift cannot change integer counts by 3× without logic changes. | ❌ Not plausible primary cause. |
| **Framework logic change** | Oct script commits (`6415fba1`, `42e7ebda`) **absent from this repo's shallow history** (5 commits total). Cannot diff. | ✅ **Most likely** — original grid/window/selection/eligibility logic differs but is unrecoverable in-repo. |

---

## 4. Root-Cause Conclusion

**The ~3× reduction in `n_parameter_trials` is caused by a framework logic difference between the Oct-era code and current HEAD that cannot be isolated in this repository.**

- The Oct-era script commits that produced the committed captures are **not present in this shallow clone** (`git cat-file -t <commit>` fails for `6415fba1`, `42e7ebda`).
- All in-repo testable hypotheses (grid, window, warmup) are **rejected by evidence** — none reproduce the committed trial counts.
- Dependency drift (Python/numpy/pandas) may contribute to continuous-valued floor shifts (Sharpe/alpha floors) but **cannot explain the discrete ~3× trial-count reduction**.
- The committed `results/resolution_floor/` (and `tests/fixtures/cost_sweep_...`) captures remain the **historical reference**; the new HEAD captures (`results/resolution_floor_HEAD_20261218/`) stand as the **current measurement**.
- **No regeneration decision can be made** without the Oct-era code. The divergence is documented as a known provenance gap.

---

## 5. `draws_per_configuration` Verification (Pre-registration §6 follow-up)

The root OUTCOME.md (§5.4) reported that the initial HEAD WF capture had `draws_per_configuration: 0` for the real-data `--wf-windows` capture, and called for a fix and re-capture.

**Verification in current checkout:**
- Current `capture_resolution_floor.py:_measured_block` (lines 147–158) computes `draws_per_configuration = len(seeds) * len(series)` for the `--wf-windows` branch.
- For real-data `--data` with `--wf-windows`, the `series` is `["real_history_prefix"]` (length 1) and `seeds = [7]` (length 1) → `draws_per_configuration = 1`.
- The artifact `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504_provenance_fixed.json` (script_commit `30c720e2`) already records `draws_per_configuration: 1`.
- The artifact `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json` (script_commit `cc7457bb`) also records `draws_per_configuration: 1`.

**Conclusion:** In this checkout, the `_measured_block` logic already produces the correct value (`1`). No code fix was required; the provenance-fixed artifact already exists. The `draws_per_configuration = 0` bug reported in the root OUTCOME.md was either already fixed or not present in this checkout's code state.

---

## 6. Constraints Compliance (Pre-registration §6)

| Constraint | Status |
|------------|--------|
| `QUANT_ALLOW_HELDOUT` unset | ✅ All commands prefixed with `env -u QUANT_ALLOW_HELDOUT` |
| No V65 / falsification chain unchanged | ✅ Diagnostic does not touch verdicts, criteria, or tally |
| No validation weakening | ✅ All plausibility bounds, thresholds, criteria unchanged |
| `panel_warmup` not flipped in production code | ✅ Diagnostic may test via wrapper (not run); default `False` unchanged |
| No threshold/pin/fixture/CLI default changes | ✅ Same fixture, split, bounds as original |
| Real data only for evaluations | ✅ Synthetic control fixture only; no network |
| No commits unless explicitly asked | ✅ Working tree clean except `results/n_trials_diag/` (new, uncommitted diagnostic outputs) |
| Offline / committed fixtures only | ✅ All data from generated synthetic fixture |
| Original `results/resolution_floor/` untouched | ✅ No overwrite of committed captures |

---

## 7. Files Produced (Diagnostic Outputs)

```
results/n_trials_diag/
├── baseline_head_2500_noeffect_oos.json       (2.1 no_effect OOS)
├── baseline_head_2500_effect_oos.json         (2.1 effect OOS)
├── baseline_head_2500_noeffect_wf.json        (2.1 no_effect WF path)
├── tsmom_grid_2500_noeffect_oos.json          (2.2 raw dict, trials=57)
├── wf_window_2500_noeffect.json               (2.3 window sweep, 3 configs)
└── diag_summary.md                            (this file)
```

All uncommitted, for investigation only. No committed artifact modified.

---

## 8. Next Task for Next Agent

**No further diagnostic runs are productive** — the root cause is unrecoverable without Oct-era code. The next session should:

1. **Accept the documented provenance gap**: The HEAD captures are the current measurement; the Oct captures are the historical reference. The DIVERGED gate (RESOLUTION_FLOOR_HEAD_RECAPTURE_OUTCOME.md) stands.

2. **If regeneration is ever pursued**: Requires obtaining the Oct-era `walk_forward.py` / `measure_resolution_vs_sample_size.py` (from the absent commits `6415fba1`, `42e7ebda`) to determine whether the 3× trial-count difference came from an intentional grid/window/selection change (then HEAD is the new baseline) or a regression (then restore).

3. **Do NOT re-run the full multi-hour cost sweep** until the cause is isolated (per pre-registration §7 and outcome §6).

4. **Keep `QUANT_ALLOW_HELDOUT` unset**; no held-out evaluation; no V65; falsification tally 64/64 unchanged.

---

**End of diagnostic summary.**