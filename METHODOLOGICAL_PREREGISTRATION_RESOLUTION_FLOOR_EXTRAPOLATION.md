# Methodological Pre-Registration — Resolution Floor Extrapolation (§8.1)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-10
**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md` (session 225 → 226); `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.1 (Resolution Floor Extrapolation, High Priority).
**Implements:** final report §8.1 — extend `skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py` to project at what sample size the alpha floor (and the Sharpe floor) crosses the plausibility bound for each analysis path.

---

## 0. Why this direction is genuinely distinct

V1–V64 complete, 64/64 NOT SUPPORTED. Evaluative work on current fixtures is exhausted (`crypto_real_expanded` 7/7, all NOT SUPPORTED; final report §10/§12). No V65 will be authored. This is a **methodological refinement**, not an evaluation: it projects where the test's resolution *would* enter the pre-registered plausibility bounds given more data, and reports how accurately that projection can be made from the measured ladder. It answers the final report's question — "How much data would be needed to *have a chance* of confirming a plausible alpha?" — without testing any strategy, universe, or parameter grid.

**Pre-registration precedes measurement:** this document is authored before any extrapolation run. The functional form, fitting range, accuracy check and tolerance below are locked now; nothing in them is tuned to any result produced after this file's date. The extrapolation is beside the verdict: it moves no threshold, no bound, no criterion and no verdict.

---

## 1. Chosen Direction

**Extrapolation of the resolution floor from the measured sample-size ladder.**

- Subject: `skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py` — the shipped resolution measurement, additive extension only.
- Data: the committed re-captured ladder `results/resolution_floor/ladder_2500_to_50000_recapture.json` (five sample sizes × three seeds × both series, all three analysis paths). No new measurement is required for the pre-registered fit; the extension may optionally measure fresh rungs only as an honesty check, and any such measurement must be named in the artifact.
- Paths covered (all three, measured separately — they do not share a sample):
  - `out_of_sample` — held-out test window (where the pre-registered criteria are evaluated; the primary path).
  - `walk_forward` — pooled out-of-sample windows over the whole sample.
  - `cpcv` — pooled out-of-sample folds over the whole sample.
- Criteria covered, each with its own plausibility bound read from the framework (Section 2):
  - Criterion 2 (Deflated Sharpe): minimum confirmable annualized Sharpe vs. the Sharpe plausibility bound.
  - Criterion 5 (Deflated Alpha): minimum confirmable annualized alpha vs. the alpha plausibility bound.
- Question answered (per path, per criterion): at what sample size beyond 50,000 bars does the projected minimum confirmable effect cross the plausibility bound, if ever; with what confidence band; and how accurately does the fitted form predict ladder points it was not fit on.

---

## 2. Locked Definitions (verbatim from the repository — not re-derived)

**Plausibility bounds** (the framework's own, read from `walk_forward` and asserted by `tests/test_resolution_vs_sample_size.py`):

| Symbol | Value | Meaning |
|---|---|---|
| `PLAUSIBLE_MAX_ANNUALIZED_SHARPE` | 2.0 | Criterion 2 bound: annualized Sharpe above which an effect is implausible |
| `PLAUSIBLE_MAX_ANNUALIZED_ALPHA` | 0.10 | Criterion 5 bound: 10% annualized alpha above which an effect is implausible |

The measurement compares against these bounds; the extension never changes them.

**Existing ladder (the fitting data), verbatim from its provenance block:**

- File: `results/resolution_floor/ladder_2500_to_50000_recapture.json`
- Command: `python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py --sizes 2500,5000,10000,25000,50000 --paths out_of_sample,walk_forward,cpcv --series both --seeds 7,1,2024 --json`
- Sizes: 2500, 5000, 10000, 25000, 50000 bars
- Seeds: 7, 1, 2024
- Series: `effect` (positive control) and `no_effect` (null calibration) — both measured; the resolution is a property of the sample, never of whether the strategy has an edge
- Paths: out_of_sample, walk_forward, cpcv
- Split: train_frac 0.6 / val_frac 0.2 / test_frac 0.2
- Fixture: synthetic positive control (`generate_positive_control_data.py`), 5040-bar base construction, regenerated per rung at the requested length — a formula, not a market; **never evidence about a security or market**
- Cost regime: **shipped** = 2 bps commission + 1 bps slippage per trade, other levers zero (the worked example's own costs, read from `falsifiable_hypothesis_example.py`)
- Benchmarks: 2 (strategy series + alternative benchmark series); `expected_max_alpha` (alpha*) estimated as `std(benchmark alphas, ddof=1) * sqrt(2 * ln(N))`, N = 2 benchmarks
- Shared numbers between the pre-driver capture (`ladder_2500_to_50000.json`) and the re-capture are identical (max absolute difference 0.0 over 1,080 shared values in 90 path blocks); the re-capture adds the alpha-floor driver and per-criterion status fields and moves no number.

**Per-rung quantities used by the fit (each is the framework's own `summary["test_resolution"]` block read by the measurement script):**

- `min_detectable_sharpe` / `min_detectable_alpha` — the minimum confirmable effect at that sample size (the resolution)
- `expected_max_sharpe` / `expected_max_alpha` — the deflation floor (SR* / alpha*) the resolution converges to
- `sharpe_status` / `alpha_status` — whether the criterion could be priced ("resolvable" or not); placeholder floors are not measurements and are excluded from fits

---

## 3. Extrapolation Design (LOCKED)

**Functional form (locked):**

    mde(T) = a + c / sqrt(T)

where T is the sample size in bars, `mde` is the minimum confirmable effect (minimum detectable Sharpe for criterion 2, minimum detectable alpha for criterion 5), `a` is the asymptote (the floor the resolution converges to — SR* / alpha*, which no sample size can undercut) and `c` is the decay coefficient. Fit by ordinary least squares of `mde` on `x = 1/sqrt(T)` over the fitted rungs: `a = intercept`, `c = slope`. This is the only functional form used; no alternative form is fit after seeing results.

**Why this form:** the measurement's own docstring states the resolution is the floor plus a `1/sqrt(T)` estimation-noise term on top of it; the fit recovers that structure from the ladder without assuming the floor equals any single measured rung's value.

**Fitting range (locked):** rungs 2,500–50,000 bars (all five measured sizes), per path, per criterion. No rung is dropped after seeing results; a rung whose criterion could not be priced (status not "resolvable", or floor missing) is excluded from the fit and reported as excluded.

**Draws and bands:** at each rung there are six draws (3 seeds × 2 series). Point estimate = median of the draws' `min_detectable_*`. Confidence band edges = min and max across the six draws (the spread across draws is the only uncertainty quantified; no bootstrap, no parametric assumption). The fit is run three times per path per criterion: point-estimate curve, lower-edge curve, upper-edge curve. Band crossing estimates come from the edge fits and are reported as lower/upper bounds on the crossing, never as a probability.

**Crossing rule (locked):** with fitted `a` (asymptote) and `c`:

- if `a >= bound`: no finite crossing — the floor itself is at or beyond the plausibility bound, so no sample size can let this path confirm a plausible effect (on the model). Report `crossing = None`, reason "floor at or beyond bound".
- if `c <= 0`: the resolution does not decay toward the floor on the fitted form; report `crossing = None`, reason "non-positive decay coefficient".
- otherwise `T* = (c / (bound - a))^2`, rounded up to the next whole bar. Report `T*` plus lower/upper band crossings from the edge fits, and the measured range's largest rung (50,000) so the extrapolation is always read as "beyond 50,000 bars".

**Both sides reported separately:** criterion 2 (Sharpe, bound 2.0) and criterion 5 (alpha, bound 0.10) cross at different sample sizes; they are never merged into one number.

---

## 4. Accuracy Check (LOCKED, pre-set tolerance)

The extrapolation's honesty condition: it must predict ladder points it was not fit on, within a pre-set tolerance.

**Check 1 (hold out 25,000 and 50,000):** fit on rungs {2500, 5000, 10000}; predict `min_detectable_*` at 25,000 and 50,000; compare against the measured values.

**Check 2 (hold out 50,000):** fit on rungs {2500, 5000, 10000, 25000}; predict at 50,000; compare against the measured value.

**Pre-set tolerance (locked):** relative error `|predicted - measured| / |measured| <= 0.30` (30%) at each held-out rung, per path per criterion. The check passes or fails per rung; it is reported as measured vs predicted with the relative error, never summarized into a pass/fail verdict on the extrapolation itself. No re-fit and no tolerance change after seeing the held-out points. If the check fails, the crossing estimates are reported with the failure noted and labelled "extrapolation inaccurate on the held-out rungs — treat as directional only".

The accuracy check uses only the committed recapture ladder; no new measurement is run for it. If a fresh rung is later measured as an honesty check, its size and result are recorded in the artifact before the fit that uses it.

---

## 5. Deliverables (LOCKED)

1. **JSON artifact** at `results/resolution_floor/extrapolation_<YYYYMMDD>.json` carrying: provenance (command, script commit, environment, ladder source file and its commit); per path per criterion — fit parameters (`a`, `c`), fitted rungs, excluded rungs and reasons, crossing estimate `T*` or `None` with reason, lower/upper band crossings, accuracy-check results (measured vs predicted at each held-out rung, relative error vs the 30% tolerance), and the largest measured rung (50,000).
2. **Human-readable table** printed by the tool's `--extrapolate` mode: one row per path per criterion with asymptote, decay coefficient, bound, crossing estimate, band crossings, accuracy result.
3. **Required-sample-size table per path:** criterion 2 crossing and criterion 5 crossing (or "no crossing: floor at/above bound"), with band crossings, scoped to "beyond the 50,000-bar measured ladder".

No curves are rendered as graphics: the fitted form plus the table lets any reader reproduce the curves; plotting is explicitly out of scope for this pre-registration.

---

## 6. Constraints & Guardrails (LOCKED)

| Constraint | Enforcement |
|---|---|
| Additive change only | New functions and a `--extrapolate` flag in `measure_resolution_vs_sample_size.py`; no existing function, threshold, bound, criterion or verdict is altered |
| No bound/threshold change | `PLAUSIBLE_MAX_ANNUALIZED_ALPHA == 0.10`, `PLAUSIBLE_MAX_ANNUALIZED_SHARPE == 2.0` stay as defined in `walk_forward` |
| Pre-registration before measurement | This file dated before the first `--extrapolate` run; form/range/tolerance locked above |
| No held-out evaluation | Held-out periods (e.g. 2024-12-31..2025-12-31) are never run; no SUPPORTED verdict exists |
| Tally stays 64/64 | No new evaluation; inventory guard and all guards must remain green |
| Synthetic fixture only | The ladder is the committed synthetic positive control; numbers are properties of a formula and the decision machinery, never evidence about a security |
| Honest reporting | Crossing estimates reported even when inaccurate; accuracy failures reported, not hidden; "no measured sample size" reported when the fit does not yield a crossing |
| Real-data limitation unchanged | No new real-data fetch; Yahoo crypto funding-rate limitation stays documented where relevant |

---

## 7. Next Steps (for implementation)

1. Author this pre-registration **DONE** (this file, before any extrapolation run).
2. Implement `--extrapolate` in `measure_resolution_vs_sample_size.py` per Sections 3–5 (additive; existing tests must keep passing).
3. Run the extension on the committed recapture ladder; write the dated JSON artifact and print the table; report numbers honestly even if the accuracy check fails.
4. Verify `tests/test_resolution_vs_sample_size.py` and `tests/test_falsification_chain_inventory_regression.py` stay green; tally stays **64/64**.
5. Hand off to the next agent with the artifact path, the honest crossing estimates, the accuracy-check outcome, and any unresolved methodological question.

---

## Sign-Off

**Prepared by:** Automated session executing `HANDOFF_SESSION_CURRENT.md` (session 225 → 226), one precise task: §8.1 Resolution Floor Extrapolation pre-registration.
**Status:** PRE-REGISTRATION COMPLETE — FORM, FITTING RANGE, ACCURACY CHECK, TOLERANCE AND DELIVERABLES LOCKED BEFORE MEASUREMENT. NO THRESHOLD, BOUND, CRITERION OR VERDICT CHANGED. NO V65. NO MEASUREMENT RUN YET.
