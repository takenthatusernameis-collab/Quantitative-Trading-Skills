# Methodological Pre-registration: V69 — corrected expected-max estimator diagnostic for the Deflated Sharpe Ratio

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V69 (V68 — DSR mechanism decomposition — is COMPLETE; prior chain V1–V68 is 64/64 NOT SUPPORTED plus V66/V67/V68 methodology calibrations)
**Authored:** 2026-12-28, **before any measurement for this line**
**Status:** PRE-REGISTERED — the design, seeds, sample size, variants, and decision rule below are locked before the runner is executed. Any change after seeing results requires a new pre-registration and must be reported as a deviation.

---

## 1. Question and why it matters

V66 measured the Deflated Sharpe Ratio (DSR) size (empirical false-positive rate at `alpha = 0.10`) under a known i.i.d. normal null and found it far below nominal (0.0000–0.0035). V67 confirmed uniform conservatism across `T in {250, 500, 1000, 2500}` and `N in {5, 20, 100}`. V68 decomposed the mechanism: the repo DSR's expected-max benchmark `SR* = sqrt(2 * ln(N) / T)` (the i.i.d.-normal approximation) and the variance-shrinkage term both push size below nominal.

The `sqrt(2 * ln(N) / T)` expected-max is itself an approximation to `E[max of N standard normals] / sqrt(T)`. For finite `N` it is known to overstate `E[M_N]`, which would make the DSR conservative. V69 asks: if we replace that approximation with the **exact** expected maximum `E[M_N]` (and, in one variant, standardize by the exact `sd[M_N]`), does the empirical size move toward the nominal 0.10 without inflating above it?

This is a **methodology diagnostic**, not a strategy evaluation. It uses simulated i.i.d. null data with a known null. It produces no strategy, no universe, no economic result, and no profitability claim. It cannot and must not be reported as evidence that any strategy is profitable, robust, or production-ready. No change to `walk_forward.py::deflated_sharpe_ratio`, to any V1–V68 line, or to any verdict follows from this line without a separate methodology review and explicit authorization.

---

## 2. Pre-registered hypotheses (descriptive; no pass/fail claim)

Because the direction of the effect is not known up front and the purpose is diagnostic, V69 registers **no accept/reject rule**. It registers a **classification and reporting rule** (section 4) applied descriptively:

- For each variant (C1, C2, C3) and each cell, classify the empirical size at `alpha = 0.10` as `CONSERVATIVE` (Wilson 95% upper < 0.10), `INFLATED` (Wilson 95% lower > 0.10), or `CONSISTENT_WITH_NOMINAL` (otherwise).
- Report, per variant: the count in each class, the maximum empirical size and its Wilson upper bound across the 16 cells, and whether any cell is `INFLATED`.
- Report whether size moves toward 0.10 as `T` and `N` grow (largest vs smallest `T` within each `N`; largest vs smallest `N` within each `T`), and how each variant compares to the repo's `sqrt(2 * ln(N) / T)` estimator (E1) measured in V66/V67.
- State explicitly whether any variant moves size toward 0.10 without inflating above it — this is the criterion for whether a follow-up estimator/documentation review might be warranted (outside this line).

---

## 3. Locked design

**Return process (all cells).**
- Daily observations, `T in {250, 500, 1000, 2500}` business-day observations on a business-day `DatetimeIndex` (so `_annualization_factor` returns 252).
- Target annualized volatility = 0.10; risk-free = 0; per-period sd = 0.10 / sqrt(252).
- Each replication draws `N` independent standard-normal series of length `T`, then scales the pooled matrix (using its `std(ddof=1)`) so the realized matrix volatility is exactly 0.10 annualized. This preserves each series' shape and sets the scale once per replication, as in V66/V67.
- Annualized Sharpe of each trial: `mean / std(ddof=1) * sqrt(252)` (rf = 0). Best trial: maximum annualized Sharpe.

**Expected-max constants (exact).**
For `N` i.i.d. standard normals, let `M_N = max(X_1, ..., X_N)`. Its density is `f_N(x) = N * Phi(x)^(N-1) * phi(x)`. Locked values:
- `E[M_N] = integral x * f_N(x) dx`
- `sd[M_N] = sqrt(integral x^2 * f_N(x) dx - E[M_N]^2)`
Both are computed by deterministic numerical integration (`scipy.integrate.quad`) over a fixed finite window that contains the mass for all locked `N` (see runner). No Monte Carlo is used for these constants; the same integration code runs in the runner and the guard.

**Variants (locked).** All three variants are evaluated on the **same** replications within each cell.
- **C1 (exact expected max, repo z formula):** `sr_star = E[M_N] / sqrt(T)` (per-period). `z = (sr - sr_star) * sqrt(T - 1) / sqrt(1 - skew*sr + ((kurt - 1) / 4) * sr^2)`, `DSR = Phi(z)`. Identical to the repo DSR except `SR*` is the exact `E[M_N]/sqrt(T)` instead of `sqrt(2 * ln(N) / T)`.
- **C2 (exact expected max + sd standardization):** `z = (sr - E[M_N] / sqrt(T)) * sqrt(T) / sd[M_N]` = `(sr - E[M_N]/sqrt(T)) / (sd[M_N] / sqrt(T))`. No skew/kurtosis denominator; the max's own sampling dispersion standardizes the distance.
- **C3 (exact max-of-N p-value):** `p_value = 1 - Phi(sr * sqrt(T))^N` = `1 - Phi(SR_annualized)^N` (each trial's annualized null Sharpe ~ N(0, 1)); `DSR = Phi(SR_annualized)^N`. Exact under the i.i.d. normal null; no skew/kurtosis correction, no `sqrt(T - 1)`.

**Grid and replication counts.**
- `T in {250, 500, 1000, 2500}` × `N in {5, 20, 100, 1000}` = 16 cells.
- `M = 2000` replications for `N in {5, 20, 100}`; `M = 500` for `N = 1000` (matches V66/V67/V68; wider interval at N=1000).
- All three variants computed on the same `M` replications per cell.
- `alpha = 0.10` for all cells.

**Fixed cell order (indices 0–15; seeds depend on this order).**
`T` is the outer loop (ascending: 250, 500, 1000, 2500), `N` is the inner loop (ascending: 5, 20, 100, 1000):

| Index | T | N | M |
|---|---|---|---|
| 0 | 250 | 5 | 2000 |
| 1 | 250 | 20 | 2000 |
| 2 | 250 | 100 | 2000 |
| 3 | 250 | 1000 | 500 |
| 4 | 500 | 5 | 2000 |
| 5 | 500 | 20 | 2000 |
| 6 | 500 | 100 | 2000 |
| 7 | 500 | 1000 | 500 |
| 8 | 1000 | 5 | 2000 |
| 9 | 1000 | 20 | 2000 |
| 10 | 1000 | 100 | 2000 |
| 11 | 1000 | 1000 | 500 |
| 12 | 2500 | 5 | 2000 |
| 13 | 2500 | 20 | 2000 |
| 14 | 2500 | 100 | 2000 |
| 15 | 2500 | 1000 | 500 |

**Seeds and determinism.**
- Master seed = 20261228 (same as V66/V67/V68).
- Cell index is the fixed position in the table above. Replication index `r in [0, M)`.
- Per-replication RNG: `numpy.random.default_rng(numpy.random.SeedSequence([20261228, cell_index, r]))`.
- No re-runs with different seeds, no optional stopping, no post-hoc exclusions, no changes to M after the locked run.

**Metric and interval.**
- Empirical false-positive rate (size) = (# replications with variant `p_value < 0.10`) / M.
- 95% Wilson score interval (no continuity correction, z = 1.959963984540054) for the binomial proportion.

**Library versions** are recorded in the JSON at execution time (Python, numpy, pandas, scipy).

---

## 4. Pre-registered classification and reporting rule (descriptive)

For every variant block in every cell, with Wilson 95% interval `[L, U]` at `alpha = 0.10`:
- `CONSERVATIVE` if `U < 0.10`;
- `INFLATED` if `L > 0.10`;
- `CONSISTENT_WITH_NOMINAL` otherwise (`L <= 0.10 <= U`).

Per variant, report: `n_conservative`, `n_inflated`, `n_consistent`, `max_empirical_size`, `max_wilson_high`, `any_inflated`, and the size at the smallest vs largest `T` (within each `N`) and smallest vs largest `N` (within each `T`) to describe movement toward 0.10.

No cell is classified pass/fail, no overall claim is accepted or rejected, and the result does not override any V1–V68 verdict. The pre-registration is applied to the locked run, not to a re-selected run.

---

## 5. Artifacts and reproduction

- Pre-registration: this file (sha256 recorded in the completion record).
- Runner: `skills/quantitative-backtesting/scripts/v69_dsr_expected_max_diagnostic.py`
- Results: `skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json`
- Guard: `skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py`
- Completion record: `V69_COMPLETION_RECORD.md`

Reproduce:
```
python3 skills/quantitative-backtesting/scripts/v69_dsr_expected_max_diagnostic.py
```
(writes the JSON; deterministic given the pinned seeds and library versions).

Dev subset (guard only): `--indices i,j,...` runs a locked subset of cell indices with `subset: true` and `overall: null`; used by the guard to assert 1e-12 reproduction without re-running all 16 cells.

The runner records: library versions, the master seed, per-cell T/N/M/variant, the exact `E[M_N]` and `sd[M_N]` used, rejections, empirical rate, Wilson interval, and the locked classification. It must not write any file outside the results path above.

---

## 6. What this study cannot show (stated up front)

- Synthetic i.i.d. normal null data only; no strategy, asset class, capacity, transaction-cost, or borrow realism.
- Only the normal null and the three expected-max variants. Serial correlation, cross-correlation, fat tails, and the E2 (cross-sectional dispersion) estimator are out of scope (separate pre-registration required).
- `N = 1000` uses M = 500 and has a wider interval; it is reported descriptively.
- A size result validates the DSR's null behavior under these conditions only. It does not validate any backtest, does not make any V1–V68 verdict positive, and says nothing about economic significance.
- The study cannot detect selection beyond the N-trial maximum it simulates (e.g. data snooping across many datasets or protocol selection), which is out of scope.
- `sd[M_N] = 0` cannot occur for the locked `N` (N ≥ 5), so C2 is well defined on the whole grid.

---

## 7. No post-hoc changes

No threshold, alpha, M, T, N, seed, variant, window, or classification rule may be changed after the runner first executes. If an implementation defect is found before the locked run, fix it, re-run from the locked seeds, and record the deviation plus both result sets in the completion record. The pre-registered classification is applied to the locked run, not to a re-selected run.
