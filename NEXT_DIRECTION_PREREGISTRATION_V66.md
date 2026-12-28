# Methodological Pre-registration: V66 — empirical size calibration of the Deflated Sharpe Ratio under a known null

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V66 (V65 — commodity fixed-selection — is COMPLETE; prior chain V1–V64 is 64/64 NOT SUPPORTED)
**Authored:** 2026-12-28, **before any measurement for this line**
**Status:** PRE-REGISTERED — the design, seeds, sample size, and decision rule below are locked before the runner is executed. Any change after seeing results requires a new pre-registration and must be reported as a deviation.

---

## 1. Question and why it matters

Every `NOT SUPPORTED` verdict in this repository (V1–V65) uses the Deflated Sharpe Ratio (DSR) p-value with the bar `p < 0.10` (multiple-testing corrected) alongside `p < 0.05` benchmark-alpha bars. If the DSR implementation does not control the false-positive rate near its nominal level under a true null, then the multiple-testing bar used by the whole verdict chain is too weak (or needlessly conservative), and the verdicts' statistical justification is misstated — even if each individual backtest is correctly implemented.

This line measures the **size** (empirical false-positive rate) of the DSR as implemented in
`skills/quantitative-backtesting/scripts/walk_forward.py::deflated_sharpe_ratio` when it is applied to the output of a search over `N` configurations on data with no skill.

**This is a methodology calibration, not a strategy evaluation.** It uses simulated data with a known null. It produces no strategy, no universe, no economic result, and no profitability claim. It cannot and must not be reported as evidence that any strategy is profitable, robust, or production-ready.

## 2. Pre-registered hypotheses

- **H0 (size control holds).** For i.i.d.-normal null returns, N ∈ {5, 20, 100}, and the i.i.d.-null DSR estimator (E1), the empirical false-positive rate at alpha = 0.10 has a 95% Wilson upper bound ≤ 0.12. Equivalently: DSR rejects at the nominal 10% rate no more than 2 percentage points too often in each primary cell.
- **H1 (size inflation).** For at least one primary cell, the 95% Wilson upper bound > 0.12. This would falsify the size-control claim for that cell.
- **Exploratory (no pass/fail claim).** The cross-sectional-dispersion estimator (E2, `trial_sharpes` supplied), the Student-t(5) null (fat tails / excess kurtosis), and N = 1000 (small M) are reported with point estimates and 95% Wilson intervals. They are not used to accept or reject H0.

## 3. Locked design

**Return process (both distributions).**
- Daily observations, T = 500, on a business-day `DatetimeIndex` (so `_annualization_factor` returns 252).
- Target annualized volatility = 0.10; risk-free = 0; per-period sd = 0.10 / sqrt(252).
- Each trial series is mean-zero. Realized matrix volatility is scaled to exactly 0.10 annualized (the scale is set once per replication from the pooled matrix, preserving each series' shape).
- **Normal null:** i.i.d. standard normal, rescaled as above.
- **t(5) null:** i.i.d. standard Student-t with 5 df, rescaled as above (fat tails; excess kurtosis 6).

**Search and selection.**
- N ∈ {5, 20, 100, 1000} trials per replication.
- Each replication generates N independent null series of length T.
- The annualized Sharpe of each trial is `mean/std * sqrt(252)` (rf = 0).
- The best trial is the one with the maximum annualized Sharpe; DSR is evaluated on that trial's Sharpe and that trial's return series.

**DSR estimator variants.**
- **E1 (primary):** `deflated_sharpe_ratio(sharpe_ratio=max_sharpe, returns=best_series, n_trials=N)` — i.i.d.-null expected-max approximation (`trial_sharpes=None`).
- **E2 (exploratory):** same call but `trial_sharpes` = the annualized Sharpes of all N trials (cross-sectional dispersion estimator).

**Replications and cells.**
- Primary cells (used for H0/H1): normal null × E1 × N ∈ {5, 20, 100}. M = 2000 replications each.
- Exploratory cells: normal × E2 × N ∈ {5, 20, 100, 1000} (M = 2000 for N ≤ 100, 500 for N = 1000); t(5) × E1 × N ∈ {20, 100} (M = 1000); t(5) × E2 × N ∈ {20, 100} (M = 1000); normal × E1 × N = 1000 (M = 500, exploratory because M is small).
- All cells use the same T and volatility; only N, M, distribution, and estimator vary as listed.
- Alpha = 0.10 for all cells.

**Seeds (deterministic).**
- Master seed = 20261228. Each cell draws a `numpy.random.SeedSequence` spawned from the master with the cell's stable index, so results are reproducible without order dependence. Replication index `r` in `[0, M)` is the per-replication seed entropy.
- No re-runs with different seeds, no optional stopping, no post-hoc exclusions, and no changes to M after seeing results.

**Metric and interval.**
- Empirical false-positive rate (size) = (# replications with DSR `p_value < 0.10`) / M.
- 95% Wilson score interval for the binomial proportion, computed with the standard continuity-free Wilson formula.

## 4. Pre-registered decision rule

For each **primary** cell (normal, E1, N ∈ {5, 20, 100}):
- If the Wilson 95% **upper** bound ≤ 0.12 → the size-control claim is **SUPPORTED** for that cell (empirical size is consistent with nominal 0.10 within 2 pp).
- If the Wilson 95% **upper** bound > 0.12 → the size-control claim is **FALSIFIED** for that cell.
- The overall primary claim is SUPPORTED only if all three primary cells are SUPPORTED; otherwise FALSIFIED for the failing cell(s).

Exploratory cells are reported with counts, rates, and Wilson intervals; they are not classified as pass/fail and must not be used to overturn the primary decision.

## 5. Artifacts and reproduction

- Pre-registration: this file (sha256 recorded in the completion record).
- Runner: `skills/quantitative-backtesting/scripts/v66_dsr_size_calibration.py`
- Results: `skills/quantitative-backtesting/results/v66_dsr_size_calibration.json`
- Guard: `skills/quantitative-backtesting/tests/test_v66_dsr_size_calibration.py` (reruns the primary cells with the same fixed seeds and asserts equality with the committed JSON; validates Wilson intervals from counts; asserts the primary classification from the locked rule).
- Completion record: `V66_COMPLETION_RECORD.md`
- Reproduce with:
  `python3 skills/quantitative-backtesting/scripts/v66_dsr_size_calibration.py`
  (writes the JSON; deterministic given the pinned seeds and library versions).

The runner must record: library versions (numpy, pandas, scipy), the master seed, per-cell M/N/distribution/estimator, rejections, empirical rate, Wilson interval, and the locked classification for primary cells. It must not write any file outside the results path above.

## 6. What this study cannot show (stated up front)

- It does not test any real strategy, asset class, capacity, transaction-cost realism, or economic significance. All returns are synthetic and mean-zero by construction.
- It tests only two null shapes (normal and t(5)) and one DSR estimator variant pair. Other distributions, serial correlation, or cross-correlation structure are out of scope.
- N = 1000 uses M = 500 and is exploratory; its interval is wide.
- A "SUPPORTED" size result validates the DSR's null behavior under these conditions only. It does not validate any backtest, and it does not make any `NOT SUPPORTED` verdict positive.
- The study cannot detect a problem in the *selection* procedure beyond the N-trial maximum it simulates (e.g., data snooping across many datasets, or protocol selection), which is outside this design.

## 7. No post-hoc changes

No threshold, alpha, M, T, seed, distribution, or estimator may be changed after the runner first executes. If an implementation defect is found, it must be fixed, the runner re-run from the locked seeds, and the deviation plus both result sets recorded in the completion record. The pre-registered decision rule is applied to the locked run, not to a re-selected run.