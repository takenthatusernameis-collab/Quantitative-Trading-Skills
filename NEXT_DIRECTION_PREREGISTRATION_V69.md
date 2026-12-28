# V69 Pre-registration — corrected expected-max estimator diagnostic

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V69 (V68 — mechanism decomposition, PARTIAL_MECHANISM — is COMPLETE; prior chain V1–V64 is 64/64 NOT SUPPORTED)
**Authored:** 2026-12-28, **before any V69 measurement**
**Status:** PRE-REGISTERED — the design, seeds, replication counts, variants, and decision rule below are locked before the runner is executed for any recorded result. Any change after seeing a valid result requires a new pre-registration and must be reported as a deviation.

**sha256 of this file at authoring:** recorded in the session log (HANDOFF_SESSION_CURRENT.md session 462) and in V69_COMPLETION_RECORD.md after the locked run.

---

## 0. Prior work and scope

V66 measured the Deflated Sharpe Ratio (DSR) empirical size under a synthetic i.i.d. normal null and found it far below nominal (0.0015–0.0035 at `T=500`; 0/500 at `N=1000`), with a locked rule that tested only for inflation. V67 measured conservatism across `T x N` and found 12/12 primary cells CONSERVATIVE (sizes 0.0000–0.0060), without identifying the cause. V68 decomposed the conservatism into (A) asymptotic expected-max `SR*` bias and (B) max-of-N variance shrinkage; H1 and H2 held, H3 failed only as a zero-count finite-sample artifact at `N=1000` (overall PARTIAL_MECHANISM), and V68 explicitly did not implement a corrected estimator, deferring any such study to a new pre-registration.

This V69 is that diagnostic study. It is **not** a strategy evaluation and **not** a change to the repository's methodology. It does not modify `walk_forward.deflated_sharpe_ratio` (`skills/quantitative-backtesting/scripts/walk_forward.py:2850`), any threshold, pin, fixture, CLI default, or canonical `results/*.json`. It tests three corrected expected-max estimators (C1–C3) under the same synthetic null as V66–V68 and reports whether any moves the empirical size at `alpha = 0.10` toward nominal without inflating above it. No V1–V68 verdict is changed and no estimator is adopted by this study.

## 1. Question

Does replacing the repository's asymptotic `SR* = sqrt(2 ln N / T)` with the exact expected maximum `E[M_N]/sqrt(T)`, and/or standardizing by `sd[M_N]`, move the DSR's false-positive rate at `alpha = 0.10` toward nominal? Does the exact max-of-N p-value calibrate at nominal? All results are simulated under an i.i.d. normal null; no strategy, universe, or economic result is produced, and nothing here may be reported as evidence about any trading strategy.

## 2. Why it matters

The 64/64 NOT SUPPORTED chain relies on DSR `p < 0.10` gates. V67/V68 show those gates are conservative in this design (a power loss, not a validity threat). If a corrected estimator is materially closer to nominal without inflation, that is a methodology finding that could inform a future, separately pre-registered estimator review; if all variants remain conservative or any inflates, no estimator change is supported. This study only quantifies; it does not adopt, and it cannot change any V1–V68 line without a separate methodology review and explicit authorization.

## 3. Estimators and decision rule

Let `k_v` be the number of rejections for variant `v` in `M` independent replications of a cell, and `[L_v, U_v]` the 95% Wilson score interval (no continuity correction) for `k_v/M`.

**Baseline (reference only):** repo DSR E1 (`trial_sharpes=None`), rejection rate computed from the same replications as an uncontrolled reference (V67/V68 already measured it). It is not classified and cannot change any conclusion.

**Variants (all in per-period units; `SR_hat` = best trial's per-period Sharpe = annualized best Sharpe / sqrt(252)):**

- **C1 — exact expected max, DSR standardization:**
  `z = (SR_hat - E[M_N]/sqrt(T)) * sqrt(T-1) / sqrt(variance_term)`,
  where `variance_term = 1 - skew * SR_hat + ((kurt - 1) / 4) * SR_hat^2` is computed from the best-return series exactly as `deflated_sharpe_ratio` does (skew raw; kurt = excess + 3), and `E[M_N]` is the exact expected maximum of N i.i.d. standard normals. Reject if `z > Phi^{-1}(0.90)` (equivalently variant-DSR > 0.90, p < 0.10).
- **C2 — exact expected max, exact max standard deviation:**
  `z = (SR_hat - E[M_N]/sqrt(T)) * sqrt(T) / sd[M_N]`.
  Reject if `z > Phi^{-1}(0.90)`.
- **C3 — exact max-of-N p-value:**
  `p = 1 - Phi(SR_hat * sqrt(T))^N`.
  Reject if `p < 0.10`, equivalently `SR_hat * sqrt(T) > Phi^{-1}(0.90^(1/N))`.

`M_N` = maximum of N i.i.d. standard normals. `E[M_N]` and `sd[M_N]` are computed by numerical integration of the max density `N * phi(x) * Phi(x)^(N-1)` over `[-10, 10]` (split at 0), with a fine-grid cross-check; the two must agree to `1e-8` or the run fails and is not recorded.

**Per-cell classification (each variant, each cell):**
- `CONSERVATIVE` if `U < 0.10` (entire interval below nominal);
- `INFLATED` if `L > 0.10` (entire interval above nominal);
- `CONSISTENT_WITH_NOMINAL` otherwise (`L <= 0.10 <= U`).

**Decision rule (informational; changes nothing):**
- Report per variant per cell: rejection count, size, Wilson interval, classification.
- State whether any variant has no `INFLATED` cell and at least one primary cell `CONSISTENT_WITH_NOMINAL`, and descriptively whether any variant moves size toward 0.10 relative to the repo DSR reference.
- If no variant approaches nominal without inflation, record that no corrected estimator is supported by this design.
- No overall pass/fail gate, no optional stopping, no `M`/seed changes after a valid run, no cell exclusion.

## 4. Locked design

Identical grid and counts to V67/V68 so results sit on the same footing:

- `T in {250, 500, 1000, 2500}` business-day observations; `N in {5, 20, 100, 1000}` trials; 16 cells in the fixed order below.
- `M = 2000` for `N in {5, 20, 100}`, `M = 500` for `N = 1000`.
- Primary cells: 12 (`N in {5, 20, 100}`); exploratory: 4 (`N = 1000`, wider intervals, reported but not driving the conclusion).

**Fixed cell order (indices 0–15; seeds depend on this order):**

| Index | T | N | Role | M |
|---|---|---|---|---|
| 0 | 500 | 5 | primary | 2000 |
| 1 | 500 | 20 | primary | 2000 |
| 2 | 500 | 100 | primary | 2000 |
| 3 | 500 | 1000 | exploratory | 500 |
| 4 | 250 | 5 | primary | 2000 |
| 5 | 250 | 20 | primary | 2000 |
| 6 | 250 | 100 | primary | 2000 |
| 7 | 250 | 1000 | exploratory | 500 |
| 8 | 1000 | 5 | primary | 2000 |
| 9 | 1000 | 20 | primary | 2000 |
| 10 | 1000 | 100 | primary | 2000 |
| 11 | 1000 | 1000 | exploratory | 500 |
| 12 | 2500 | 5 | primary | 2000 |
| 13 | 2500 | 20 | primary | 2000 |
| 14 | 2500 | 100 | primary | 2000 |
| 15 | 2500 | 1000 | exploratory | 500 |

**Return process:**
- Business-day `DatetimeIndex` (annualization factor 252).
- Target annualized volatility 0.10; risk-free 0; per-period sd = 0.10 / sqrt(252).
- Each replication draws N independent standard-normal series of length T, then scales the pooled matrix by its `std(ddof=1)` so realized annualized volatility is exactly 0.10, preserving each series' shape and setting scale once per replication (same as V66/V67).

**Per-replication statistics:**
- Annualized Sharpe of each trial: `mean / std(ddof=1) * sqrt(252)` (rf=0); best trial = maximum annualized Sharpe.
- `SR_hat` per-period = best annualized Sharpe / sqrt(252); skew and kurtosis (excess + 3) of the best series via pandas.
- All four statistics (repo-DSR reference, C1, C2, C3) are computed from the same replication; `E[M_N]`/`sd[M_N]` are computed once per N.

**Seeds and determinism:**
- Master seed `20261228` (same as V66/V67/V68).
- Per-replication RNG: `numpy.random.default_rng(numpy.random.SeedSequence([20261228, cell_index, r]))`, `r in [0, M)`.
- No re-runs with different seeds, no optional stopping, no post-hoc exclusions, no changes to M/T/N/alpha after a valid run.
- Library versions (Python, numpy, pandas, scipy) recorded in the results JSON at execution time.

---

## 5. Artifacts and reproduction

- Pre-registration: this file.
- Runner: `skills/quantitative-backtesting/scripts/v69_dsr_expected_max_diagnostic.py` (created only when measurement is authorized; not part of this pre-registration).
- Results: `skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json`.
- Guard: `skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py`.
- Completion record: `V69_COMPLETION_RECORD.md`.

Reproduction (future, after the runner exists): `python3 skills/quantitative-backtesting/scripts/v69_dsr_expected_max_diagnostic.py` with no subset/max-replication flags for the locked run. The guard validates the committed JSON, recomputes every Wilson interval and classification from counts, recomputes `E[M_N]`/`sd[M_N]`, and reruns a locked subset of cells with locked seeds.

---

## 6. What this study cannot show (stated up front)

- Synthetic i.i.d. normal null only; no fat tails, serial correlation, cross-correlation, strategy, asset class, capacity, transaction-cost, or borrow realism.
- Only variants C1–C3 versus the repo-DSR reference. No corrected estimator is implemented or adopted here.
- `N = 1000` cells use `M = 500` (exploratory, wider intervals).
- Validates null behavior under these conditions only; it says nothing about any backtest, makes no V1–V68 verdict positive, and says nothing about economic significance.

---

## 7. No post-hoc changes

No variant, `T`, `N`, `M`, seed, alpha, distribution, variance-term handling, or classification threshold may be changed after the locked run. If an implementation defect is found before the locked run, fix it, re-run from the locked seeds, and record the deviation and both result sets in the completion record. The pre-registered rule is applied to the locked run, not to a re-selected run.
