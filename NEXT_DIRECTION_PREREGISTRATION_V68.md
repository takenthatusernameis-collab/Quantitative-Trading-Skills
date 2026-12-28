# V68 Pre-registration — mechanism decomposition of DSR conservatism

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V68 (V67 — DSR conservatism calibration — is COMPLETE; prior chain V1–V64 is 64/64 NOT SUPPORTED)
**Authored:** 2026-12-28, **before the locked V68 measurement**
**Status:** PRE-REGISTERED — the design, seeds, replication counts, tolerances, and decision rule below are locked before the runner is executed for the recorded result. Any change after seeing a valid result requires a new pre-registration and must be reported as a deviation.

---

## 0. Prior work, design-check disclosure, and scope

V66 and V67 measured the empirical size of the repository's Deflated Sharpe Ratio (DSR) at
`alpha = 0.10` under a synthetic i.i.d. normal null across `T in {250,500,1000,2500}` and
`N in {5,20,100,1000}`. V67 found **12/12 primary E1 cells CONSERVATIVE** (sizes 0.0000–0.0060;
no cell near nominal) and explicitly stated that the cause was **not identified** and that
causation must not be claimed. The V67 record also described the N=5/T pattern
(0.0060/0.0030/0.0045/0.0055) as descriptive and noted that no formal trend test was
pre-registered.

This V68 is a **diagnosis**, not a new strategy evaluation and not a change to the repository's
methodology. It does not modify `walk_forward.deflated_sharpe_ratio`, any threshold, pin,
fixture, CLI default, or canonical `results/*.json`. It answers why the DSR is conservative in
the V67 design and whether the N=5/T pattern is a real T-dependent effect or Monte Carlo noise
around a T-independent theoretical size.

**Design-check disclosure.** Before this pre-registration was finalized, a design-check simulation
(`N=5`, `T=500`, `M=20,000`, `SeedSequence([20261228, 0, rep])`) was run to sanity-check the
theoretical size formula derived below. That check is **not** part of the locked V68 measurement,
is not cited as a V68 result, and used different seeds from the locked validation cells. The
locked measurement uses the seeds and replication counts in §4. If the design check and the
locked measurement disagree, the locked measurement governs and the design check is disclosed as
a non-decisional pilot.

---

## 1. Question and definitions

Does the V67 conservatism decompose into:

- **(A) Asymptotic expected-max SR\* bias.** The repository uses
  `SR* = sqrt(2 ln N / T)` (per period), the asymptotic expected maximum of N i.i.d. standard
  normals. The exact expected maximum `E[M_N]` of N i.i.d. standard normals is smaller. In sigma
  units the analytic value is `sqrt(2 ln N)` and the exact value is `E[M_N]`; the bias is
  `B_N = sqrt(2 ln N) - E[M_N]`.
- **(B) Max-of-N variance shrinkage.** Under the null the best trial's per-period Sharpe is
  approximately `M_N / sqrt(T)`, where `M_N` is the max of N i.i.d. standard normals. The
  standard deviation of `M_N` is `sd[M_N]`, which is below 1 for all N in the grid. The DSR's
  z-score multiplies by `sqrt(T-1)`, the single-trial scaling, so under the null its standard
  deviation is approximately `sd[M_N] * sqrt((T-1)/T)`, below 1. This thins the upper tail.

The repository z-score under the null is approximately

```
z ≈ (M_N - sqrt(2 ln N)) * sqrt((T - 1) / T)
```

so its null mean is approximately `-B_N * sqrt((T - 1) / T)` and its null standard deviation is
approximately `sd[M_N] * sqrt((T - 1) / T)`. The theoretical size at one-sided `alpha = 0.10`
is

```
P(M_N > sqrt(2 ln N) + z_0.90 * sqrt(T / (T - 1))) = 1 - Phi(threshold)^N
```

where `z_0.90 = Phi^{-1}(0.90)`. The T-dependence enters only through the `sqrt((T-1)/T)`
factor (and finite-sample/annualization details validated by simulation); the leading theoretical
size is therefore nearly T-independent for fixed N.

`M_N` is the max of N i.i.d. standard normals. `E[M_N]` and `sd[M_N]` are computed by numerical
integration of the max density `N * phi(x) * Phi(x)^(N-1)` with a fine-grid cross-check. The
simulation validation uses the repository's exact data-generating process and DSR, not a
reimplementation.

---

## 2. Why it matters

V67 established that the DSR's `p < 0.10` bar is far stricter than nominal in this design, but
the V67 record correctly declined to claim why. The 64/64 `NOT SUPPORTED` chain relies on DSR
`p < 0.10` gates. Knowing whether the conservatism is driven by the asymptotic `sqrt(2 ln N)`
approximation (A), by the max-of-N concentration (B), or both determines how those verdicts
should be read and whether a future corrected expected-max estimator is worth a separate,
pre-registered study. This V68 does **not** implement a corrected estimator or change any verdict;
it only quantifies the mechanism and validates the prediction against the repository's exact DSR.

---

## 3. Pre-registered hypotheses and decision rule

Let `k_sim` be the number of rejections at `alpha = 0.10` in `M` independent replications, and let
`SE = sqrt(p_hat * (1 - p_hat) / M)` with `p_hat = k_sim / M` (binomial standard error). All
tolerances below are locked before measurement.

**H1 — Asymptotic SR\* bias.**
- H1a: `B_N >= 0.25` sigma for every `N in {5,20,100,1000}`.
- H1b: For every validation cell, the simulated null z mean is within `0.10` sigma of
  `-B_N * sqrt((T - 1) / T)`.

**H2 — Max-of-N variance shrinkage.**
- H2a: `sd[M_N] < 1` for every `N in {5,20,100,1000}`.
- H2b: For every validation cell, the simulated null z standard deviation is within `0.05` of
  `sd[M_N] * sqrt((T - 1) / T)`.

**H3 — Combined size prediction.**
- For every one of the 16 full-grid cells, the simulated E1 size is within `4 * SE` of the
  theoretical size `1 - Phi(threshold)^N`.
- For every validation cell, the simulated size is within `4 * SE` of the same theoretical size.

**H4 — N=5/T pattern is noise around a T-independent size.**
- H4a: The spread across `T in {250,500,1000,2500}` of the theoretical N=5 sizes is `< 0.0001`.
- H4b: Each of the four N=5 full-grid sizes is within `4 * SE` of its theoretical size.
- H4c: Each of the two N=5 validation sizes is within `4 * SE` of its theoretical size.

**Overall decision rule.**
- `MECHANISM_FULLY_EXPLAINED` if H1a–H1b, H2a–H2b, H3, and H4a–H4c all hold.
- `PARTIAL_MECHANISM` if at least one hypothesis holds but not all; the JSON records which
  sub-hypotheses pass/fail and the observed residuals.
- `NOT_EXPLAINED` if H1a and H2a both fail, or if H3 fails for the full grid without a
  pre-registered explanation.

No post-hoc changes, no optional stopping, no re-running with different seeds or replication
counts to move a size toward nominal, and no exclusion of cells. The design check in §0 is not
used in any decision.

---

## 4. Locked design

**Grid and replication counts.**
- `T in {250, 500, 1000, 2500}` business-day observations; `N in {5, 20, 100, 1000}` trials;
  16 full-grid cells in the fixed V67 order.
- Full-grid E1 replication counts: `M = 2000` for `N in {5,20,100}`, `M = 500` for `N = 1000`
  (identical to V67, so the full grid must reproduce V67's E1 cells exactly).
- Validation subset (6 cells), with larger M for precision:
  `(T=500,N=5) M=20000`, `(500,20) M=20000`, `(500,100) M=20000`,
  `(500,1000) M=5000`, `(250,5) M=20000`, `(2500,5) M=20000`.

**Exact max moments.** For each N, compute `E[M_N]` and `sd[M_N]` by numerical integration of
`N * phi(x) * Phi(x)^(N-1)` over `[-10, 10]` (split at 0), with a fine-grid cross-check. The
recorded moments must agree between the quadrature and the grid to `1e-8`; otherwise the run
fails and is not recorded.

**Theoretical table.** For every one of the 16 `(T,N)` cells, record `E[M_N]`, `sd[M_N]`,
`sqrt(2 ln N)`, `B_N`, `z_mean_pred = -B_N * sqrt((T-1)/T)`, `z_sd_pred = sd[M_N] * sqrt((T-1)/T)`,
`threshold = sqrt(2 ln N) + z_0.90 * sqrt(T/(T-1))`, and `theory_size = 1 - Phi(threshold)^N`
computed in log space (`-expm1(N * log_ndtr(threshold))`).

**Full-grid simulation.** E1 only (`trial_sharpes=None`), using the repository's
`deflated_sharpe_ratio`, the same pooled-normal-to-10%-annualized-vol scaling, `ddof=1`
annualized Sharpe, and the best trial. Seeds are exactly V67's:
`SeedSequence([20261228, cell_index, rep])`. The runner must load the V67 results JSON and
record, for every cell, whether the E1 rejections/size/Wilson interval matches V67 to `1e-12`;
any mismatch is a hard failure (the full grid is a reproduction check, not a new estimate).

**Validation simulation.** Same DGP and E1 estimator, but seeds
`SeedSequence([20261228, 3000 + full_cell_index, rep])` and the locked M above. For each
validation cell record rejections, size, Wilson interval, z mean, z sd, and the empirical max in
sigma units (`best_annualized_sharpe / sqrt(252) * sqrt(T)`) mean and sd.

**Decision computation.** The runner recomputes H1a–H1b, H2a–H2b, H3, and H4a–H4c from the
theoretical table, the full-grid sizes, and the validation results, and stores the overall claim
and the per-hypothesis pass/fail flags and residuals. No hypothesis is evaluated after seeing a
result outside this rule.

**Limitations (locked).** Synthetic i.i.d. normal null only; no fat tails, serial correlation,
cross-correlation, strategy, asset class, capacity, transaction-cost, or borrow realism. The
theoretical moments assume per-trial Sharpes are i.i.d. normal with per-period standard deviation
`1/sqrt(T)`; the repository's pooled scaling, `ddof=1`, and annualization introduce small
deviations that the validation simulation quantifies but does not eliminate. The theoretical size
is a prediction for the repository's finite-sample estimator, validated on the subset; it is not
a claim that the DSR is correctly calibrated at any other N, T, or return distribution. No
corrected estimator is implemented. No V1–V65 or V67 verdict is changed or made positive.

---

## 5. Artifacts and reproduction

- Pre-registration: this file (sha256 recorded in the completion record after authoring).
- Runner: `skills/quantitative-backtesting/scripts/v68_dsr_mechanism_decomposition.py`.
- Results: `skills/quantitative-backtesting/results/v68_dsr_mechanism_decomposition.json`.
- Guard: `skills/quantitative-backtesting/tests/test_v68_dsr_mechanism_decomposition.py`.
- Completion record: `V68_COMPLETION_RECORD.md`.

Reproduce: `python3 skills/quantitative-backtesting/scripts/v68_dsr_mechanism_decomposition.py`
(full default run). The guard reruns one full-grid cell and one validation cell with locked seeds
and asserts exact/near-exact reproduction, plus recomputes the theory and the H1–H4 rule from the
committed JSON.

---

## 6. Next task

If the pre-registered decision rule yields `MECHANISM_FULLY_EXPLAINED`, the completion record may
recommend a **separate, future** pre-registered study of a corrected expected-max estimator (for
example, using exact `E[M_N]` or a simulation-based SR\*), including its own falsification
criteria, cost/methodology review, and a clear statement that it would change the DSR definition
only after review. This V68 does not implement it. If the rule yields `PARTIAL_MECHANISM` or
`NOT_EXPLAINED`, the record must quantify the residual and state that no corrected-estimator
change is warranted without a new pre-registration. In all cases: do not re-run V66/V67 with
different seeds or estimators to hit nominal, do not re-open closed lines (64/64, V65, V66,
V67, carry, held-out, resolution_floor), do not move thresholds/pins/fixtures/CLI defaults, do
not weaken validation, and do not overwrite canonical `results/*.json` with ephemeral `/tmp`
runs. Commit only if explicitly authorized; otherwise leave the V68 files uncommitted and record
that state.