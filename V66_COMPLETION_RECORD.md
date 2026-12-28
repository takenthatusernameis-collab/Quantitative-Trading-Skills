# V66 Completion Record — DSR size calibration under a known null

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V66
**Date:** 2026-12-28
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V66.md` (sha256 `fc304bd42a768579e67726cd8994e0dc51a564c50c819cdd563b1cb268c34875`), authored before measurement
**Execution Artifact:** `skills/quantitative-backtesting/results/v66_dsr_size_calibration.json`
**Runner:** `skills/quantitative-backtesting/scripts/v66_dsr_size_calibration.py`
**Guard:** `skills/quantitative-backtesting/tests/test_v66_dsr_size_calibration.py`
**Prior Chain:** V1–V64 (64/64 NOT SUPPORTED); V65 (commodity fixed-selection) COMPLETE

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Pre-registered question** | Does the DSR control the false-positive rate near its nominal 10% when applied to the best of N trials on a pure null? |
| **Pre-registered decision rule** | Inflation-only: a primary cell is FALSIFIED if its 95% Wilson upper bound > 0.12; otherwise SUPPORTED. |
| **Primary result** | **SUPPORTED** under the locked rule (no primary cell shows size inflation). |
| **Measured primary size** | 0.0030 (N=5), 0.0035 (N=20), 0.0015 (N=100) — i.e. **~0.15%–0.35%**, versus the nominal 10%. |
| **Key caveat** | The locked rule only tests for *inflation*. It does not test *closeness* to nominal. The measured size is far **below** nominal, so the DSR is strongly **conservative**, not merely "slightly conservative". |
| **Strategy/profitability verdict** | **None.** This is a methodology calibration on synthetic null data. It is not evidence that any strategy is profitable, robust, or production-ready. |

**Bottom line:** the DSR's `p < 0.10` bar does not inflate false positives in this design; it is far stricter than 10% at N ≤ 1000 and T = 500 under an i.i.d. null. That makes existing DSR-based `NOT SUPPORTED` verdicts conservative in the DSR dimension, not lenient — but it also means a DSR `p ≥ 0.10` failure can be driven by over-deflation rather than by absence of edge. Formal testing of the conservatism (closeness to nominal) is outside this pre-registration and is the recommended next line (see §7).

## 2. Design (locked before measurement)

Summarized from the pre-registration; see that file for the full locked text.

- Daily, T = 500 business-day observations; annualized vol 10%; rf = 0; per-period sd = 0.10/sqrt(252).
- Each replication draws N independent null series, scales the pooled matrix to exactly 10% annualized vol, computes each trial's annualized Sharpe (`mean/std(ddof=1)*sqrt(252)`), selects the maximum, and evaluates DSR on that trial.
- N ∈ {5, 20, 100, 1000}; M = 2000 for N ∈ {5, 20, 100}, M = 500 for N = 1000.
- Estimators: E1 = i.i.d.-null expected-max (`trial_sharpes=None`); E2 = cross-sectional dispersion (`trial_sharpes` = all N Sharpes).
- Nulls: normal (primary) and standardized Student-t(5) (exploratory).
- Cells: 12 total (4 N × 2 estimators × 2 nulls, with the t(5) cells restricted to N ∈ {20, 100} and M = 1000).
- Master seed 20261228; per-replication `SeedSequence([master, cell_index, rep])`; alpha = 0.10; Wilson 95% interval (no continuity correction).
- Primary cells: normal × E1 × N ∈ {5, 20, 100}. All other cells are exploratory and are not classified pass/fail.

## 3. Results (all cells)

| Dist | Est | N | M | Rejections | Size | Wilson 95% | Classification |
|------|-----|---|---|-----------|------|-----------|----------------|
| normal | E1 | 5 | 2000 | 6 | 0.0030 | [0.001376, 0.006530] | SUPPORTED (primary) |
| normal | E1 | 20 | 2000 | 7 | 0.0035 | [0.001696, 0.007207] | SUPPORTED (primary) |
| normal | E1 | 100 | 2000 | 3 | 0.0015 | [0.000510, 0.004401] | SUPPORTED (primary) |
| normal | E1 | 1000 | 500 | 0 | 0.0000 | [0.000000, 0.007624] | EXPLORATORY |
| normal | E2 | 5 | 2000 | 1 | 0.0005 | [0.000088, 0.002827] | EXPLORATORY |
| normal | E2 | 20 | 2000 | 0 | 0.0000 | [0.000000, 0.001917] | EXPLORATORY |
| normal | E2 | 100 | 2000 | 2 | 0.0010 | [0.000274, 0.003639] | EXPLORATORY |
| normal | E2 | 1000 | 500 | 0 | 0.0000 | [0.000000, 0.007624] | EXPLORATORY |
| t5 | E1 | 20 | 1000 | 1 | 0.0010 | [0.000177, 0.005643] | EXPLORATORY |
| t5 | E1 | 100 | 1000 | 2 | 0.0020 | [0.000549, 0.007263] | EXPLORATORY |
| t5 | E2 | 20 | 1000 | 0 | 0.0000 | [0.000000, 0.003827] | EXPLORATORY |
| t5 | E2 | 100 | 1000 | 0 | 0.0000 | [0.000000, 0.003827] | EXPLORATORY |

`primary_claim_overall: SUPPORTED`. Library versions recorded in the JSON: Python 3.14.4, numpy 2.5.5, pandas 3.1.2.

**Observed pattern (exploratory interpretation, not a locked test):** size is monotonically tiny across all 12 cells, with no cell near 0.10. E2 (dispersion estimator) is not larger than E1; the t(5) null does not increase size (the skew/kurtosis correction remains conservative). N = 1000 at M = 500 has a wide interval and 0/500 rejections.

## 4. What was actually verified

- Guard `skills/quantitative-backtesting/tests/test_v66_dsr_size_calibration.py` → **5/5 passed** standalone and via pytest (`5 passed in 4.65s`). It validates design constants, recomputes every Wilson interval from counts, re-applies the locked classification rule, and reruns the three primary cells with the locked seeds to reproduce the committed values to 1e-12.
- Full-study determinism: a second full run (`--output /tmp/v66_recheck.json`) is **byte-identical** to the committed JSON (`diff -q` clean).
- Full runtime: ~23 s (all 12 cells); primary-only rerun ~4.7 s.
- No canonical results JSON, manifest, fixture, threshold, pin, or CLI default was modified. The only new files are the runner, results JSON, guard, pre-registration, and this record.

Artifact sha256 (first 16 hex):
- `results/v66_dsr_size_calibration.json`: `050ea90698d39a92`
- `scripts/v66_dsr_size_calibration.py`: `1f3236ac7ec3ca71`
- `tests/test_v66_dsr_size_calibration.py`: `6b4e6c41e8d571df`
- Pre-registration sha256: `fc304bd42a768579e67726cd8994e0dc51a564c50c819cdd563b1cb268c34875`

## 5. Interpretation and limitations

- The pre-registered hypothesis H0 was explicitly about **inflation** (upper bound ≤ 0.12). It is satisfied. The study was **not** designed to test whether size is close to 0.10, so "SUPPORTED" must not be read as "the DSR is correctly calibrated near 10%". The measured 0.0015–0.0035 is a separate, exploratory observation.
- The magnitude is consistent with the i.i.d.-null expected-max approximation `sqrt(2 ln N / T)` overstating the true expected maximum for finite N (the `sqrt(2 ln N)` approximation is asymptotic), compounded by T = 500. This is a plausible mechanism, but the study does not identify the cause formally.
- The DSR docstring says both estimators "slightly overstate the Sharpe attainable from luck". The measured overstatement at N ≤ 1000, T = 500 is not "slight" (size ~30x below nominal). This is a documentation-accuracy discrepancy, recorded here; the docstring was **not** edited in this line.
- Limitations (from the pre-registration, still true): synthetic null data only; two null shapes; no serial/cross-correlation; N = 1000 exploratory with M = 500; no strategy, capacity, cost realism, or economic content. A supported size result does not validate any backtest and does not make any verdict positive.
- Existing verdicts: this line does not change, overturn, or re-score any V1–V65 result. At most it is a caveat for interpreting any verdict whose binding criterion is DSR `p ≥ 0.10`.

## 6. What remains unresolved

1. **Conservatism is not formally tested.** The locked rule is inflation-only. Whether the DSR size approaches nominal as T grows / N grows / with E2 is a separate, pre-registerable question.
2. **Docstring discrepancy unresolved** (`"slightly overstate"` vs. measured severe conservatism). Recommended follow-up, not applied here.
3. **N = 1000** is exploratory with M = 500; its interval is wide.
4. **Commit authorization absent.** All V66 files are new/uncommitted in the working tree; nothing was committed.

## 7. Recommended next task (precise)

Pre-register and run a **V67 conservatism calibration** (separate pre-registration, before measurement):
- Keep the same DSR API and null/selection machinery; vary T ∈ {250, 500, 1000, 2500} and N ∈ {5, 20, 100, 1000} with a fixed M per cell, plus E1/E2, and define a **closeness-to-nominal** decision rule (e.g., falsify if the Wilson interval excludes 0.10, or if size exceeds nominal by more than a pre-registered margin — the exact rule must be fixed before running).
- Report whether size rises toward 0.10 with T/N and whether E2 changes the direction.
- If the result supports a docstring or documentation correction, make the smallest wording change to the DSR docstring/`references` and state the measured basis; otherwise record that no change is warranted.
- Then re-run the focused 67-test suite and the V66 guard (expect 67 passed / 5 passed) and confirm `git diff --check` exit 0. Do not re-run the full 2781-test gate unchanged, and do not commit unless explicitly authorized.

## 8. Cautions / approaches already failed

- Do not describe this line as a strategy result, profitability evidence, or a validation of any V1–V65 verdict.
- Do not move the pre-registered alpha (0.10), M, T, seeds, or the 0.12 ceiling; the run is locked and deterministic.
- Do not "fix" the conservative result by re-running with different seeds or by switching estimators to hit 0.10; any such change is a new pre-registration.
- Do not re-open the closed lines (64/64 NOT SUPPORTED, V65, carry data-blocked, held-out gated, resolution_floor bisect) as a side effect of this work.
- Sessions 431–456 were control-marker-only loops with no new research result; do not repeat that loop. V66 is a genuine measurement, but it is a methodology calibration, not a trading edge.

Interpreter: `python3` (system Python 3.14.4; numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1).