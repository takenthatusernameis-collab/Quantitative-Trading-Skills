# Handoff — resolution_floor HEAD recapture executed; recaptures do NOT reproduce

## What changed

- **Pre-registration locked** (before any measurement): `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` — grid, commands, seeds, cost regimes, series, walk-forward windows, plausibility bounds, and pass/fail criteria (5% relative tolerance on key metrics, bound agreement, measured-status agreement).
- **Two recaptures executed at current HEAD** (`eaba986`, numpy 2.5.5, pandas 3.1.2, python 3.14.4) written to `results/resolution_floor_HEAD_20261218/`:
  1. `cost_sweep_2500_5000_10000.json` — 3 sizes × 3 seeds × 2 series × 6 cost regimes × 3 paths (25 min runtime)
  2. `wf_window_sweep_real_504.json` — 7 walk-forward window configurations on real history prefix (1 min runtime)
- **October captures remain untouched** in `results/resolution_floor/` (historical reference).

## What was actually verified (evidence)

### Capture 2: WF window sweep on real history (504 bars, 7 window configs)

| Window | periods_with_pos (Oct→HEAD) | min_detectable_sharpe (Oct→HEAD) | expected_max_sharpe (Oct→HEAD) | observed_sharpe (Oct→HEAD) |
|--------|----------------------------|-----------------------------------|--------------------------------|---------------------------|
| 3:2    | 10 → 8                     | 3.19 → 2.73 (-14%)                | 2.16 → 1.60 (-26%)             | **−0.53 → +0.56 (sign flip)** |
| 6:1    | 14 → **0**                 | 3.37 → null (all null)            | 1.70 → null                    | −1.95 → null              |
| 6:2    | 8 → 7                      | 2.86 → 2.69 (-6%)                 | 1.66 → 1.36 (-18%)             | −1.51 → −1.30             |
| 6:3    | 5 → 5                      | 3.03 → 2.74 (-10%)                | 1.87 → 1.58 (-15%)             | **−0.36 → +0.26 (sign flip)** |
| 6:6    | 2 → 2                      | 3.38 → 3.10 (-8%)                 | 2.07 → 1.79 (-14%)             | −1.02 → −0.32             |
| 12:2   | 5 → 4                      | 2.66 → 2.81 (+6%)                 | 1.16 → 1.08 (-7%)              | −0.69 → −0.88             |
| 24:2   | 0 → 0                      | null → null                       | null → null                    | null → null               |

**Verdict:** FAILS pre-registration criteria 1 (5% tolerance violated on multiple metrics), criterion 2 (bound agreement — min_detectable_sharpe crosses 2.0 bound at 3:2 in both but observed Sharpe flips sign), criterion 3 (measured-status: 6:1 goes from "resolvable" to "not_applicable").

### Capture 1: Cost sweep ladder (effect series, shipped regime, out_of_sample path)

| Size | min_detectable_sharpe | expected_max_sharpe | min_detectable_alpha | expected_max_alpha | observed_sharpe | observed_alpha |
|------|----------------------|---------------------|---------------------|-------------------|----------------|----------------|
| 2500 | 2.40 → 2.27 (-5.6%) **FAIL** | 1.50 → 1.37 (-8.7%) **FAIL** | 0.121 → 0.117 (-3.2%) **PASS** | 0.0097 → 0.0077 (-20.5%) **FAIL** | 3.27 → 3.25 (-0.6%) **PASS** | 0.413 → 0.405 (-1.9%) **PASS** |
| 5000 | 1.84 → 1.74 (-5.3%) **FAIL** | 1.21 → 1.11 (-8.6%) **FAIL** | 0.095 → 0.097 (+1.8%) **PASS** | 0.0185 → 0.0190 (+2.5%) **PASS** | 3.38 → 3.02 (-10.7%) **FAIL** | 0.450 → 0.411 (-8.7%) **FAIL** |
| 10000| 1.60 → 1.48 (-7.8%) **FAIL** | 1.16 → 1.03 (-11.0%) **FAIL** | 0.078 → 0.078 (-0.0%) **PASS** | 0.0240 → 0.0238 (-1.0%) **PASS** | 3.48 → 3.20 (-8.0%) **FAIL** | 0.410 → 0.378 (-8.0%) **FAIL** |

**Bound agreement (criterion 2):** Holds for all three sizes (min_detectable_sharpe > 2.0 at 2500, < 2.0 at 5000/10000 in both; min_detectable_alpha > 0.10 at 2500, < 0.10 at 5000/10000 in both).
**Measured-status (criterion 3):** Holds ("resolvable" in both for all compared rows).

### Capture 1: Cost sweep — no_effect series, shipped, out_of_sample

| Size | min_detectable_sharpe | expected_max_sharpe | min_detectable_alpha | expected_max_alpha | observed_sharpe | observed_alpha |
|------|----------------------|---------------------|---------------------|-------------------|----------------|----------------|
| 2500 | 2.40 → 2.21 (-7.8%) **FAIL** | 1.44 → 1.27 (-11.9%) **FAIL** | 0.106 → 0.102 (-3.4%) **PASS** | 0.0019 → 0.0009 (-56%) **FAIL** | −1.39 → −0.99 (-29%) **FAIL** | −0.137 → −0.089 (-35%) **FAIL** |
| 5000 | 1.91 → 1.85 (-2.9%) **PASS** | 1.26 → 1.20 (-4.3%) **PASS** | 0.093 → 0.093 (-0.1%) **PASS** | 0.0219 → 0.0220 (+0.2%) **PASS** | −0.045 → −0.065 (-44%) **FAIL** | 0.041 → 0.039 (-5.2%) **FAIL** |
| 10000| 1.71 → 1.69 (-1.1%) **PASS** | 1.26 → 1.24 (-1.5%) **PASS** | 0.069 → 0.068 (-0.8%) **PASS** | 0.0174 → 0.0172 (-0.9%) **PASS** | **−0.18 → +0.12 (sign flip)** **FAIL** | −0.022 → +0.012 (sign flip) **FAIL** |

**Pattern:** Resolution metrics converge within 5% at larger sizes (5000/10000) for no_effect series, but observed statistics show large divergence and sign flips even at 10000 bars.

### Capture 1: Cost sweep — effect series, walk_forward path, shipped

| Size | min_detectable_sharpe | expected_max_sharpe | min_detectable_alpha | expected_max_alpha |
|------|----------------------|---------------------|---------------------|-------------------|
| 2500 | 1.74 → 1.67 (-4.1%) **PASS** | 1.25 → 1.14 (-8.9%) **FAIL** | 0.061 → 0.086 (+41%) **FAIL** | 0.031 → 0.055 (+78%) **FAIL** |
| 5000 | 1.51 → 1.43 (-5.6%) **FAIL** | 1.18 → 1.06 (-10.1%) **FAIL** | 0.071 → 0.074 (+4.4%) **PASS** | 0.047 → 0.054 (+15%) **FAIL** |
| 10000| 1.27 → 1.16 (-8.4%) **FAIL** | 1.03 → 0.90 (-12.7%) **FAIL** | 0.084 → 0.059 (-30%) **FAIL** | 0.066 → 0.046 (-30%) **FAIL** |

### Capture 1: Cost sweep — effect series, cpcv path, shipped

| Size | min_detectable_sharpe | expected_max_sharpe | min_detectable_alpha | expected_max_alpha |
|------|----------------------|---------------------|---------------------|-------------------|
| 2500 | 1.53 → 1.40 (-8.6%) **FAIL** | 0.63 → 0.50 (-21.5%) **FAIL** | 0.507 → 0.535 (+5.5%) **FAIL** | 0.393 → 0.417 (+6.2%) **FAIL** |
| 5000 | 1.18 → 1.06 (-10.8%) **FAIL** | 0.55 → 0.42 (-23.7%) **FAIL** | 0.204 → 0.206 (+0.7%) **PASS** | 0.123 → 0.123 (+0.1%) **PASS** |
| 10000| 0.955 → 0.831 (-13.0%) **FAIL** | 0.507 → 0.381 (-24.8%) **FAIL** | 0.103 → 0.103 (-0.5%) **PASS** | 0.049 → 0.048 (-1.6%) **PASS** |

**CPCV pattern:** Alpha resolution metrics (min_detectable_alpha, expected_max_alpha) reproduce within 5% at 5000/10000; Sharpe-side metrics fail at all sizes.

## Overall pre-registration verdict

**FAIL** — The recaptures do NOT reproduce the October measurements within the locked 5% relative tolerance on key metrics. The divergence is systematic across:
- All three analysis paths (out_of_sample, walk_forward, cpcv)
- Both synthetic series (effect, no_effect)
- All sample sizes (2500, 5000, 10000)
- Both resolution metrics (min_detectable, expected_max) and observed statistics
- Both the cost-sweep ladder and the WF window sweep on real data

The magnitude of divergence (6-25% on resolution floors, 30-165% on observed statistics, sign flips on observed Sharpe/alpha) far exceeds the 5% tolerance designed to absorb environment drift (numpy 2.5.4→2.5.5, pandas 3.1.0→3.1.2, python 3.12.3→3.14.4). This indicates a **real code/framework change** between the October commits (cost sweep: `42e7ebda`; WF sweep: `6415fba`) and current HEAD (`eaba986`).

## What remains unresolved

- **Root cause of divergence unknown.** The 187 differing leaves noted in prior handoffs are confirmed as real behavioral changes, not environment noise. The exact code change(s) responsible have not been traced.
- **Which specific commit introduced the divergence?** The October captures used script_commits `42e7ebda` (cost sweep) and `6415fba` (WF sweep). Current HEAD is `eaba986`. The divergence could have been introduced anywhere in that range.
- **Whether the framework's decision machinery (falsification criteria, verdicts) is affected.** The resolution-floor measurements are "beside the verdict" — but if parameter selection or out-of-sample performance changed, the verdicts could also change.
- **No commit made.** Working tree clean except for the new `results/resolution_floor_HEAD_20261218/` directory (scratch, not committed). Pre-registration document is in repo root.

## Approaches already failed / avoided (do not repeat)

- Assuming environment drift (numpy/pandas/python version bump) would explain the differences — it does not; divergence is 2-10× the 5% tolerance.
- Treating the October captures as reproducible at HEAD without verification — they are not.
- Overwriting the historical October captures — they remain as reference; new captures in dated directory.
- Running the recaptures without a locked pre-registration — the grid and criteria were locked before any measurement.

## One precise next task

**Trace the code change(s) between the October commits and HEAD that caused the resolution-floor divergence.**

Suggested approach:
1. Identify the commit range: `git log 42e7ebda..eaba986 --oneline` (cost sweep reference) and `git log 6415fba..eaba986 --oneline` (WF sweep reference).
2. Binary search (or targeted inspection) on commits touching `skills/quantitative-backtesting/scripts/walk_forward.py`, `scripts/measure_resolution_vs_sample_size.py`, `scripts/generate_positive_control_data.py`, or the `data_loader` / benchmark resolution.
3. Focus on changes affecting: parameter selection (`SELECTION_CRITERION`), walk-forward window logic, out-of-sample return computation, benchmark alpha calculation, or Deflated Sharpe/Alpha trial distribution estimation.
4. Once the causal commit is identified, assess whether the change was intentional (methodological improvement) or unintentional (regression). If intentional, a new pre-registration for the updated behavior is needed; if unintentional, a fix is needed.

**Constraints (preserve):**
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only
- No V65; falsification tally 64/64 unchanged
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- October captures in `results/resolution_floor/` untouched
- New captures in `results/resolution_floor_HEAD_20261218/` are scratch (not committed)
- No commits unless explicitly asked

## Files produced this session

- `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` — locked pre-registration
- `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json` — HEAD recapture of cost sweep
- `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json` — HEAD recapture of WF window sweep on real data
