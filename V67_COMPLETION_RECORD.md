# V67 Completion Record — DSR conservatism calibration under a known null

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V67 (V66 — DSR size calibration under a known null — is COMPLETE; prior chain V1–V64 is 64/64 NOT SUPPORTED)
**Date:** 2026-12-28
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V67.md` (sha256 `c9472cc9895abd4e1ccc30fc147d59be393aae26f33158e4eee09a557e3004e5`), definitive, authored before the valid measurement. It supersedes the 3-line stub and documents the prior pilot as void.
**Execution Artifact:** `skills/quantitative-backtesting/results/v67_dsr_size_calibration.json` (sha256 `bf549764e1f8cb7dad37d59297794f4b4e54b08c9beed5c4a4f5740fb448e0f3`)
**Runner:** `skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py` (sha256 `7ecfd7f8bf800ae488966973f4147196f3531670ef0a823185696516576dbeb1`)
**Guard:** `skills/quantitative-backtesting/tests/test_v67_dsr_size_calibration.py` (sha256 `a346957627eb6698e9ac85b7886231e657e6d71760fa009054fae984c4ceb72e`)
**Documentation correction:** `skills/quantitative-backtesting/scripts/walk_forward.py` (two DSR/DAR docstrings) and `skills/quantitative-backtesting/references/validation_methods.md` — "slightly" → "materially" overstate.

---

## 0. Correction of the stub and the prior pilot (void)

The committed stub and pilot runner were a **failed pilot, not a valid measurement**:

- The stub specified only `T in {250,500,1000,2500}`, `N in {5,20,100,1000}`, `M=200`, `normal`, `E1`, and a
  "falsify if the Wilson 95% interval excludes 0.10" rule. It did not define the replication unit, estimator,
  seeds, artifacts, or the N=1000 role.
- The pilot runner computed **one p-value per (T,N) cell** by comparing a single best-trial Sharpe with `M=200`
  simulated null maxima, then aggregated the **16 (T,N) cells** into a binomial "size" of 4/16. It did not call
  `walk_forward.deflated_sharpe_ratio`, and its unit of analysis was cells, not independent replications. Its
  `M=200` was the null-simulation size, not the number of size replications.
- Therefore the committed **4/16 result is void**. It is not evidence for or against conservatism and must not
  be cited as a V67 finding. The definitive pre-registration and the new runner implement the pre-registered
  estimand: `M` independent replications per cell, the repository DSR for E1/E2, per-cell Wilson intervals, and
  a fixed cell order. The stub/pilot remain in git history as a failed implementation record; this record
  supersedes them. The corrected files are currently uncommitted (see §7).

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Pre-registered question** | Does the DSR's empirical size at `alpha=0.10` approach nominal 0.10 as `T` and `N` grow, or remain far below nominal (conservative)? Does E2 change the direction? |
| **Locked decision rule** | Per E1 cell: `CONSERVATIVE` if Wilson upper < 0.10, `INFLATED` if Wilson lower > 0.10, else `CONSISTENT_WITH_NOMINAL`. Overall over the 12 primary E1 cells (T x N, N ≤ 100): `ANY_INFLATION` if any is INFLATED; else `UNIFORMLY_CONSERVATIVE` if all are CONSERVATIVE; else `MIXED`. N=1000 E1 and all E2 are exploratory. |
| **Primary result** | **`UNIFORMLY_CONSERVATIVE`** — 12/12 primary E1 cells `CONSERVATIVE`, 0 `INFLATED`, 0 `CONSISTENT_WITH_NOMINAL`. |
| **Measured E1 size** | 0.0000–0.0060 across all 16 cells; max primary 0.0060 (T=250, N=5), Wilson [0.0034, 0.0105]; max primary Wilson upper 0.01046. No cell near 0.10. |
| **N=1000 E1 (M=500, exploratory)** | 0/500 in all four T; CONSERVATIVE with wide upper bound 0.0076. |
| **E2 (exploratory)** | 0.0000–0.0010; never larger than E1 and does not change the direction. |
| **Strategy/profitability verdict** | **None.** Synthetic null calibration only. Not evidence that any strategy is profitable, robust, or production-ready. |
| **Documentation correction** | The measured sizes (≈0.15%–0.60% at alpha 0.10, all Wilson upper bounds < 0.011) support changing "slightly overstate" to "materially overstate" in the two DSR/DAR docstrings and the reference. Wording only; no code behavior changed. |

**Bottom line:** the DSR's `p < 0.10` bar is far stricter than nominal across `T=250–2500` and `N=5–1000`; conservatism persists and does not weaken toward 0.10 with longer histories or more trials. Existing DSR-based `NOT SUPPORTED` verdicts are conservative in this dimension, not lenient — but a DSR `p >= 0.10` failure can be driven by over-deflation rather than absence of edge. E2 does not change the direction. This is a successful test of the conservatism hypothesis, not a failure.

---

## 2. Design (locked before the valid measurement)

Summarized from the definitive pre-registration; see that file for the full locked text.

- Grid: `T in {250,500,1000,2500}`; `N in {5,20,100,1000}`. `M=2000` for `N in {5,20,100}`; `M=500` for `N=1000`.
- 16 fixed cells (indices 0–15); primary E1 cells: 12 (N ≤ 100); exploratory E1: 4 (N=1000); E2 on all 16 (exploratory).
- Cell order is fixed; indices 0–3 are `(T=500, N=5/20/100/1000)` and reproduce V66's E1 cells 0–3 exactly.
- Normal i.i.d. null, daily business-day index, pooled matrix scaled to exactly 10% annualized vol, rf=0.
- Annualized Sharpe = `mean/std(ddof=1)*sqrt(252)`; best = argmax; E1 = repo DSR with `trial_sharpes=None`;
  E2 = same with `trial_sharpes` = all N Sharpes.
- Master seed `20261228`; per-rep `SeedSequence([20261228, cell_index, rep])`; no re-runs with different seeds,
  no optional stopping, no exclusions, no changes to M after the valid run.
- Wilson 95% interval, no continuity correction. Decision rule exactly as §1.

---

## 3. Results (all 16 cells)

| idx | T | N | M | E1 rej | E1 size | E1 Wilson 95% | E1 class | E2 rej | E2 size | E2 Wilson 95% |
|-----|---|---|---|--------|---------|---------------|----------|--------|---------|---------------|
| 0 | 500 | 5 | 2000 | 6 | 0.0030 | [0.0014, 0.0065] | CONSERVATIVE | 1 | 0.0005 | [0.0001, 0.0028] |
| 1 | 500 | 20 | 2000 | 7 | 0.0035 | [0.0017, 0.0072] | CONSERVATIVE | 2 | 0.0010 | [0.0003, 0.0036] |
| 2 | 500 | 100 | 2000 | 3 | 0.0015 | [0.0005, 0.0044] | CONSERVATIVE | 2 | 0.0010 | [0.0003, 0.0036] |
| 3 | 500 | 1000 | 500 | 0 | 0.0000 | [0.0000, 0.0076] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0076] |
| 4 | 250 | 5 | 2000 | 12 | 0.0060 | [0.0034, 0.0105] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 5 | 250 | 20 | 2000 | 5 | 0.0025 | [0.0011, 0.0058] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 6 | 250 | 100 | 2000 | 3 | 0.0015 | [0.0005, 0.0044] | CONSERVATIVE | 1 | 0.0005 | [0.0001, 0.0028] |
| 7 | 250 | 1000 | 500 | 0 | 0.0000 | [0.0000, 0.0076] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0076] |
| 8 | 1000 | 5 | 2000 | 9 | 0.0045 | [0.0024, 0.0085] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 9 | 1000 | 20 | 2000 | 6 | 0.0030 | [0.0014, 0.0065] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 10 | 1000 | 100 | 2000 | 2 | 0.0010 | [0.0003, 0.0036] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 11 | 1000 | 1000 | 500 | 0 | 0.0000 | [0.0000, 0.0076] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0076] |
| 12 | 2500 | 5 | 2000 | 11 | 0.0055 | [0.0031, 0.0098] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 13 | 2500 | 20 | 2000 | 3 | 0.0015 | [0.0005, 0.0044] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 14 | 2500 | 100 | 2000 | 2 | 0.0010 | [0.0003, 0.0036] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0019] |
| 15 | 2500 | 1000 | 500 | 0 | 0.0000 | [0.0000, 0.0076] | CONSERVATIVE | 0 | 0.0000 | [0.0000, 0.0076] |

`overall.claim = UNIFORMLY_CONSERVATIVE`; `n_primary_e1_cells=12`, `n_conservative_primary=12`,
`n_inflated_primary=0`, `n_consistent_primary=0`; `max_e1_size_all_cells=0.0060`;
`max_e1_size_primary_cells=0.0060`; `max_e1_wilson_high_primary_cells=0.010458448336941664`.
Library versions recorded in the JSON: Python 3.14.4, numpy 2.5.5, pandas 3.1.2.

**Observed pattern (descriptive, not a locked test):** all E1 cells are tiny and conservative. For N=5,
sizes are 0.0060/0.0030/0.0045/0.0055 at T=250/500/1000/2500 — non-monotonic in T, all far below 0.10.
For each T, size generally decreases as N increases (e.g. T=500: 0.0030/0.0035/0.0015/0.0000 for
N=5/20/100/1000; T=2500: 0.0055/0.0015/0.0010/0.0000). E2 is never larger than E1 (max E2 0.0010 vs
max E1 0.0060). The N=1000 cells are 0/500 with upper bounds 0.0076.

---

## 4. Interpretation

- The pre-registered closeness rule classifies every E1 cell `CONSERVATIVE`; the overall primary claim is
  `UNIFORMLY_CONSERVATIVE`. This confirms V66's severe conservatism and shows it is not a T=500/N≤100
  artifact: it persists across T=250–2500 and N=5–1000.
- There is no evidence of size rising toward 0.10 with longer histories or more trials; if anything, the
  largest-N cells are 0/500 (wide intervals). The N=5/T pattern is non-monotonic but all estimates are
  well below nominal, so it is not evidence of deflation failure.
- E2 (cross-sectional dispersion) is not larger than E1 in any cell and does not change the direction.
- The `p < 0.10` bar is therefore much stricter than nominal in this design: a DSR failure is conservative,
  not lenient. Existing DSR-based `NOT SUPPORTED` verdicts should be read as conservative in this dimension;
  a `p >= 0.10` failure may reflect over-deflation. This does not make any verdict positive.
- The documentation correction is wording-only: "slightly" → "materially" in the two DSR/DAR docstrings and
  the reference, supported by the measured 0.15%–0.60% sizes and all Wilson upper bounds < 0.011. No code
  behavior or numerical result changed.

---

## 5. Verification evidence

- **V67 guard:** 6/6 passed standalone (`python3 skills/quantitative-backtesting/tests/test_v67_dsr_size_calibration.py`),
  including design validation, Wilson recomputation, classification/overall rule, exact V66 cross-check for
  cells 0–3 E1, and locked-subset reproduction (indices 0,1,2,3,15) to `1e-12`.
- **Determinism:** a second full 16-cell run to `/tmp/v67_recheck.json` is **byte-identical** to the committed
  results JSON (`diff -q` clean); full runtime ~68s.
- **Focused suite:** same 10 files as prior sessions → **67 passed in 42.00s** (`python3 -m pytest ... -q -p no:cacheprovider --tb=short`).
- **V66 guard:** **5/5 passed** standalone.
- `python3 -m py_compile skills/quantitative-backtesting/scripts/walk_forward.py` → `COMPILE_OK`.
- `git diff --check` exit 0; `git status --short` shows only the intended V67/documentation files
  (`NEXT_DIRECTION_PREREGISTRATION_V67.md`, `V67_COMPLETION_RECORD.md`, the V67 runner/results/guard, and the
  two docstring files). No results JSON, manifest, fixture, threshold, pin, or CLI default was modified.
- The V67 guard was re-run 6/6 after the docstring edits.

---

## 6. Limitations

- Synthetic null data only; no strategy, asset class, capacity, transaction-cost, or borrow realism.
- Only the i.i.d. normal null and the E1/E2 variants; no t(5) null, serial correlation, or cross-correlation
  (those were V66 exploratory cells).
- N=1000 E1 uses M=500 and wider intervals; it is exploratory and does not drive the primary claim.
- The non-monotonic N=5/T pattern is descriptive; no formal trend test was pre-registered. Do not over-interpret
  small differences among 0.0010–0.0060.
- The study cannot validate any backtest or make any V1–V65 verdict positive. It says nothing about economic
  significance.

---

## 7. What remains unresolved / next task

1. **Commit/verification (conditional on authorization).** The committed stub/pilot (commit `a7c3e90`) is
   superseded by these uncommitted corrections. If commit authorization is available: commit **only** the seven
   intended files — `NEXT_DIRECTION_PREREGISTRATION_V67.md`, `V67_COMPLETION_RECORD.md`,
   `skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py`,
   `skills/quantitative-backtesting/results/v67_dsr_size_calibration.json`,
   `skills/quantitative-backtesting/tests/test_v67_dsr_size_calibration.py`,
   `skills/quantitative-backtesting/scripts/walk_forward.py`, and
   `skills/quantitative-backtesting/references/validation_methods.md` — as one normal commit (no amend/rebase),
   with a message stating the stub/pilot 4/16 is void and this is the corrected V67. Then re-run the V67 guard
   (expect 6/6), focused 67 (expect 67 passed), V66 guard (expect 5/5), `git diff --check` (exit 0), and
   confirm the commit contains only those files. If no authorization: leave them uncommitted, do not cite the
   stub/pilot 4/16, and record the uncommitted state in the next handoff.
2. **Optional research follow-up (new pre-registration required).** The non-monotonic N=5/T pattern
   (0.0060/0.0030/0.0045/0.0055) is small and could be finite-sample fluctuation or a best-trial/pooled-scaling
   artifact. A V68 would need to pre-register a formal trend/test, seeds, and M before measuring. Do not re-run
   V67 with different seeds or switch estimators to hit 0.10; that would be a new pre-registration, not V67.
3. **Do not** re-open closed lines (64/64 NOT SUPPORTED, V65, V66, carry data-blocked, held-out gated,
   resolution_floor bisect), change V66 constants, move thresholds/pins/fixtures/CLI defaults, weaken validation,
   or overwrite canonical `results/*.json` with ephemeral `/tmp` runs.

---

## 8. Artifacts and hashes

| Artifact | Path | sha256 |
|---|---|---|
| Definitive pre-registration | `NEXT_DIRECTION_PREREGISTRATION_V67.md` | `c9472cc9895abd4e1ccc30fc147d59be393aae26f33158e4eee09a557e3004e5` |
| Results JSON | `skills/quantitative-backtesting/results/v67_dsr_size_calibration.json` | `bf549764e1f8cb7dad37d59297794f4b4e54b08c9beed5c4a4f5740fb448e0f3` |
| Runner | `skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py` | `7ecfd7f8bf800ae488966973f4147196f3531670ef0a823185696516576dbeb1` |
| Guard | `skills/quantitative-backtesting/tests/test_v67_dsr_size_calibration.py` | `a346957627eb6698e9ac85b7886231e657e6d71760fa009054fae984c4ceb72e` |
| DSR docstring correction | `skills/quantitative-backtesting/scripts/walk_forward.py` | `adc703cae8e93518383e4f08431eafa46ad3dcf2805526240c6dda71471e9158` |
| Reference correction | `skills/quantitative-backtesting/references/validation_methods.md` | `b9f2f6f4c7439152813af37566536d55683bb82fe4b10e3249db6c0a720cab82` |

**Amendment (session 430, 2026-12-29):** the remaining `deflated_alpha_ratio`
docstring site was completed; the `walk_forward.py` hash above reflects the
final file. The measured V67 results are unchanged.

**Interpreter:** `python3` (system Python 3.14.4; numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1).
**Reproduce:** `python3 skills/quantitative-backtesting/scripts/v67_dsr_size_calibration.py` (writes the results JSON; deterministic given the locked seeds and versions).