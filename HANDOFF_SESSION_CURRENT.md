Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed.
Completed (this session): executed the Resolution Floor Extrapolation pre-registered in METHODOLOGICAL_PREREGISTRATION_RESOLUTION_FLOOR_EXTRAPOLATION.md (§8.1 of final report).

## What changed

- `results/resolution_floor/extrapolation_20261211.json` created: extrapolation artifact from the committed ladder `ladder_2500_to_50000_recapture.json` (5 rungs × 3 seeds × 2 series × 3 paths).
- CLI `--extrapolate` flag on `measure_resolution_vs_sample_size.py` exercised; produces dated JSON artifact and human-readable table.

## Evidence verified by inspection

- Pre-registration locked before measurement: form `mde(T) = a + c / sqrt(T)`, fitting range 2,500–50,000 bars, accuracy tolerance 30% relative error, two held-out checks (fit {2500,5000,10000} → predict {25000,50000}; fit {2500,5000,10000,25000} → predict {50000}).
- Ladder source: `results/resolution_floor/ladder_2500_to_50000_recapture.json` (synthetic positive-control fixture; numbers are properties of a formula and the decision machinery, never evidence about a security).
- All three analysis paths measured separately (they do not share a sample).
- No threshold, bound, criterion, or verdict changed; tally stays 64/64.

## Extrapolation results (point-fit crossings; may lie inside the measured ladder)

| Path | Criterion | Bound | Asymptote (a) | Decay (c) | Crossing T* | Band lower | Band upper | Accuracy (30% tol) |
|------|-----------|-------|---------------|-----------|-------------|------------|------------|-------------------|
| out-of-sample | Sharpe (c2) | 2.0 | 0.753 | 87.28 | **4,897** | 3,369 | 8,136 | **FAIL** (worst 31.1% at 50k) |
| out-of-sample | Alpha (c5) | 0.10 | 0.0106 | 5.21 | **3,396** | 3,082 | 4,598 | **FAIL** (worst 94.2% at 50k) |
| walk-forward | Sharpe (c2) | 2.0 | 0.598 | 69.14 | **2,431** | 1,945 | 3,582 | PASS |
| walk-forward | Alpha (c5) | 0.10 | 0.0519 | **-0.0118** | **n/a** | 115 | 26,058 | PASS |
| CPCV | Sharpe (c2) | 2.0 | 0.216 | 64.57 | **1,311** | 1,239 | 2,340 | PASS |
| CPCV | Alpha (c5) | 0.10 | -0.0730 | 16.96 | **9,609** | 2,476 | 15,277 | **FAIL** (worst 323.7%) |

Key findings:
- **Walk-forward alpha**: floor (a = 0.0519) already below 0.10 bound, but decay coefficient is negative (-0.0118) → no crossing estimate from point fit; band crossings span 115–26,058 bars. The resolution is flat (~0.05) across all rungs, so the `a + c/√T` form with positive `c` does not fit.
- **Out-of-sample alpha**: crossing estimate at 3,396 bars but accuracy check fails badly (94% rel error) → extrapolation unreliable; treat as directional only.
- **CPCV alpha**: crossing at 9,609 but accuracy fails (324% rel error) due to negative asymptote fit; the true floor is near zero but the form fits a negative `a` from the spread.

## Verification (actually run)

- `python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py --extrapolate` executed; artifact written.
- Core regression guards: `test_falsification_chain_inventory_regression.py` (4/4 passed).
- Resolution tests: `test_the_resolution_improves_with_the_sample_size`, `test_the_crossing_is_not_a_property_of_one_random_draw` passed.
- `git diff --check` clean; only new untracked file is the dated artifact.

## Remaining unresolved

- Walk-forward alpha floor: the fitted form cannot produce a meaningful crossing estimate (non-positive decay). The ladder shows the minimum detectable alpha is already below the 0.10 bound at all rungs (2,500–50,000), so the question "when does it cross?" is ill-posed for this path — it crossed before the smallest rung measured. A different functional form or a direct statement "below bound at all measured sizes" would be more honest.
- Out-of-sample and CPCV alpha extrapolations fail accuracy checks → crossing estimates are unreliable; reported honestly with failures noted.
- §8.2 Panel Warmup Asymmetry Documentation, §8.3 Capacity Estimation Refinement (liquidity-event validation, regime-dependent participation), §8.4 Regime-Conditioned Falsification, §8.5 Cost Realism Audit (crypto funding rates, benchmark total-return alignment) remain as future methodological work.

## Approaches tried (do not repeat unchanged)

- (Worked) Using the pre-registered locked form `mde(T) = a + c / sqrt(T)` with median/band fits and held-out accuracy checks.
- (Worked) Running on the committed synthetic ladder — no new measurement, no tuning.
- (Caution) The `a + c/√T` form assumes monotonic decay toward a positive asymptote; it fails when the floor is already below the bound (walk-forward alpha) or when the asymptote fit goes negative (CPCV alpha). Do not force a crossing estimate where the model says "no crossing".

## One precise next task

**Address the walk-forward alpha floor reporting**: the extrapolation correctly reports "no crossing: non-positive decay coefficient" for walk-forward criterion 5, but the ladder itself shows the minimum detectable alpha is ~0.05 at all rungs — already below the 0.10 plausibility bound. The next agent should either (a) document this directly in the final report (replacing the "50,000 bars" statement with "below bound at all measured sizes 2,500–50,000"), or (b) implement an alternative reporting mode for paths where the floor is already resolved. Do not re-fit with a different form post-hoc; the pre-registration locks the form.

Constraints (unchanged): `QUANT_ALLOW_HELDOUT` stays unset (no SUPPORTED verdict exists); do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations.

(End of file - total 75 lines)