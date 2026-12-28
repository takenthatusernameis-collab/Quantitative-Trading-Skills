# V67 Pre-registration (definitive; supersedes the 3-line stub)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V67 (V66 — DSR size calibration under a known null — is COMPLETE; prior chain V1–V64 is 64/64 NOT SUPPORTED)
**Authored:** 2026-12-28, **before the valid V67 measurement**
**Status:** PRE-REGISTERED — the design, seeds, per-cell replication counts, and decision rule below are locked before the runner is executed for the recorded result. Any change after seeing a valid result requires a new pre-registration and must be reported as a deviation.

---

## 0. Status of the stub and the prior pilot (read before anything else)

The committed stub `NEXT_DIRECTION_PREREGISTRATION_V67.md` (three lines) and the committed pilot runner
`skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py` were a **failed pilot, not a valid measurement**:

- The stub specified only `T in {250,500,1000,2500}`, `N in {5,20,100,1000}`, `M=200`, `normal`, `E1`, and a
  "falsify if the Wilson 95% interval excludes 0.10" rule. It did not define the replication unit, the
  estimator, the seeds, the artifacts, or the treatment of N=1000.
- The pilot runner computed **one p-value per (T,N) cell** by comparing a single best-trial Sharpe with
  `M=200` simulated null maxima, then aggregated the **16 (T,N) cells** into a binomial "size" of 4/16.
  It did not call `walk_forward.deflated_sharpe_ratio`, and its unit of analysis was cells, not independent
  replications. Its `M=200` was the null-simulation size, not the number of size replications.
- Therefore the committed `4/16` result is **void**. It is not evidence for or against conservatism and
  must not be cited as a V67 finding. This document is the first valid V67 pre-registration.

This correction is made before any valid measurement. The pilot artifacts remain on disk as a failed
implementation record, but no result derived from them is used in the decision rule.

---

## 1. Question

Does the empirical size (false-positive rate) of the repository's Deflated Sharpe Ratio (DSR) at
`alpha = 0.10` approach the nominal 0.10 as `T` and `N` grow, or does it remain far below nominal
(i.e. strongly conservative)? Does the cross-sectional-dispersion estimator (E2) change that direction?

This is a **methodology calibration**, not a strategy evaluation. It uses simulated i.i.d. null data.
It produces no strategy, no universe, no economic result, and no profitability claim. It cannot and
must not be reported as evidence that any strategy is profitable, robust, or production-ready.

---

## 2. Why it matters

V66 measured size of 0.0015–0.0035 at `T=500`, `N in {5,20,100}` (and 0/500 at `N=1000`), i.e. the DSR
is far below nominal at that point. V66's locked rule tested only for **inflation** (Wilson upper > 0.12)
and therefore could not test **closeness** to nominal. V67 asks the complementary question: as `T` and
`N` grow, does the DSR's size move toward 0.10, stay far below it, or cross above it? E2 is checked for
a different direction because it conditions on the realized cross-sectional dispersion of the trial
Sharpe ratios rather than using the i.i.d.-normal expected-max approximation.

If size stays far below 0.10 across the grid, the DSR's `p < 0.10` bar is much stricter than nominal
(a power loss, not a validity threat) and existing DSR-based `NOT SUPPORTED` verdicts are conservative
in this dimension. If size rises toward 0.10, the conservatism is finite-`T`/finite-`N`-specific. If any
cell inflates, the nominal calibration claim is falsified for that cell.

---

## 3. Pre-registered hypotheses and decision rule

Let `k` be the number of rejections at `alpha = 0.10` in `M` independent replications for a cell, and
let `[L, U]` be the 95% Wilson score interval (no continuity correction) for `k/M`.

**Per-cell E1 classification (applies to every E1 cell, primary or exploratory):**
- `CONSERVATIVE` if `U < 0.10` (the entire interval lies below nominal);
- `INFLATED` if `L > 0.10` (the entire interval lies above nominal);
- `CONSISTENT_WITH_NOMINAL` otherwise (`L <= 0.10 <= U`).

**Overall primary claim (12 primary E1 cells: `T in {250,500,1000,2500}` x `N in {5,20,100}`):**
- `ANY_INFLATION` if any primary E1 cell is `INFLATED`;
- else `UNIFORMLY_CONSERVATIVE` if all 12 primary E1 cells are `CONSERVATIVE`;
- else `MIXED`.

The four `N=1000` E1 cells are **exploratory** (M=500, wider interval) and are reported with the same
per-cell classification but do **not** affect the overall primary claim. E2 is computed on the same
replications for all 16 cells and is **exploratory**: it is reported with counts, size, and Wilson
interval, but it is never classified pass/fail and cannot change the overall claim.

**Descriptive (no pass/fail):** report E1 size by `T` within each `N` and by `N` within each `T` for
the primary cells; report the maximum E1 size and its Wilson upper bound; state whether the largest
`T`/largest `N` primary cells are closer to 0.10 than the smallest. Report the E2−E1 size difference
per cell descriptively.

---

## 4. Locked design

**Grid and replication counts**
- `T in {250, 500, 1000, 2500}` business-day observations.
- `N in {5, 20, 100, 1000}` trials.
- `M = 2000` for `N in {5, 20, 100}`; `M = 500` for `N = 1000` (matches V66; the stub's `M=200`
  was the pilot's null-simulation size, not a replication count, and is not used).
- 16 cells total. Primary E1 cells: 12 (N in {5,20,100}). Exploratory E1 cells: 4 (N=1000).
- E2 is computed for all 16 cells on the same replications as E1 (exploratory).

**Fixed cell order (indices 0–15; seeds depend on this order)**
| Index | T | N | E1 role | M |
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

Indices 0–3 are ordered to reproduce V66's E1 cells at T=500, N=5/20/100/1000 exactly (same master
seed, T, N, M, and `SeedSequence` pattern), giving a cross-line consistency check.

**Return process and scaling**
- Daily observations on a business-day `DatetimeIndex` (so `_annualization_factor` returns 252).
- Target annualized volatility 0.10; risk-free 0; per-period sd = 0.10 / sqrt(252).
- Each replication draws N independent standard-normal series of length T, then scales the pooled
  matrix (using its `std(ddof=1)`) so the realized matrix volatility is exactly 0.10 annualized.
  This preserves each series' shape and sets the scale once per replication, as in V66.

**Selection and estimators**
- Annualized Sharpe of each trial: `mean / std(ddof=1) * sqrt(252)` (rf=0).
- Best trial: maximum annualized Sharpe.
- **E1 (primary):** `deflated_sharpe_ratio(sharpe_ratio=best_sharpe, returns=best_series, n_trials=N)`
  with `trial_sharpes=None` (i.i.d.-normal expected-max approximation).
- **E2 (exploratory):** the same call with `trial_sharpes` = the annualized Sharpes of all N trials
  (cross-sectional dispersion estimator).
- The DSR and p-value come from the repository implementation
  (`skills/quantitative-backtesting/scripts/walk_forward.py::deflated_sharpe_ratio`), not from a
  substitute simulation.

**Seeds and determinism**
- Master seed `20261228` (same as V66).
- Cell index is the fixed position in the table above. Replication index `r in [0, M)`.
- Per-replication RNG: `numpy.random.default_rng(numpy.random.SeedSequence([20261228, cell_index, r]))`.
- No re-runs with different seeds, no optional stopping, no post-hoc exclusions, no changes to M
  after seeing a valid result.

**Library versions** are recorded in the JSON at execution time (Python, numpy, pandas).

---

## 5. Artifacts and reproduction

- Pre-registration: this file.
- Runner: `skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py`
- Results: `skills/quantitative-backtesting/results/v67_dsr_size_calibration.json`
- Guard: `skills/quantitative-backtesting/tests/test_v67_dsr_size_calibration.py`
- Completion record: `V67_COMPLETION_RECORD.md`

Reproduce with:

```
python3 skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py
```

The runner writes the results JSON and prints a per-cell table. The locked run uses no
`--max-replications` and no `--indices` subset. The guard validates the committed JSON, recomputes
every Wilson interval from counts, re-applies the classification and overall rule, asserts that
cells 0–3 reproduce V66's E1 cells 0–3 exactly, and reruns a locked subset with locked seeds to
`1e-12`.

---

## 6. What this study cannot show (stated up front)

- Synthetic null data only; no strategy, asset class, capacity, transaction-cost, or borrow realism.
- Only the i.i.d. normal null and the E1/E2 estimator variants. No serial correlation, cross-correlation,
  or other distributions.
- The `N=1000` E1 cells use M=500 and have wider intervals; they are exploratory and do not drive the
  overall claim.
- A size result validates the DSR's null behavior under these conditions only. It does not validate any
  backtest and does not make any V1–V65 verdict positive. It says nothing about economic significance.
- The study cannot detect selection beyond the N-trial maximum simulated (e.g. data snooping across
  many datasets or protocol selection), which is out of scope.

---

## 7. No post-hoc changes

No threshold, alpha, M, T, N, seed, distribution, or estimator may be changed after the locked run.
If an implementation defect is found before the locked run, fix it, re-run from the locked seeds, and
record the deviation and both result sets in the completion record. The pre-registered rule is applied
to the locked run, not to a re-selected run. The stub/pilot in section 0 is documented as void and is
not re-used.
