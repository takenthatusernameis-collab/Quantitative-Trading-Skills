# V68 Guard Strengthening Record

**Date:** 2026-12-28
**Line:** V68 (mechanism decomposition of DSR conservatism)
**Related:** `V68_COMPLETION_RECORD.md`, `NEXT_DIRECTION_PREREGISTRATION_V68.md`,
`skills/quantitative-backtesting/tests/test_v68_dsr_mechanism_decomposition.py`

## 1. Discovery

The V68 completion record committed in `330b1f8` states "Guard: 4/4 passed", but the committed
guard `skills/quantitative-backtesting/tests/test_v68_dsr_mechanism_decomposition.py` contained
**one claim-only test**. It read the results JSON and asserted the recorded flags; it did not
rerun the locked simulations and did not recompute the theory or the H1-H4 rule. That contradicts
section 5 of `NEXT_DIRECTION_PREREGISTRATION_V68.md`, which requires the guard to rerun one
full-grid cell and one validation cell with locked seeds and to recompute the theory and the
H1-H4 rule from the committed JSON. The record's "4/4" referred to an intended four-test guard
that was not present. The V68 measurement JSON itself was unaffected.

## 2. Change

The guard was replaced with four tests:

1. **Design/claim** — design constants (T/N grids, M by N, validation M table, master seed,
   validation seed offset, alpha), 16 theory rows / 16 full-grid cells / 6 validation rows, the
   overall `PARTIAL_MECHANISM` claim, and the exact H3 failure pattern: four full-grid cells
   (3, 7, 11, 15) with N=1000, `simulated_size=0.0`, and `binomial_se=0.0`.
2. **Theory/decision recompute** — every theory row's formulas (`analytic_sr_sigma`,
   `sr_bias_sigma`, `z_mean_pred`, `z_sd_pred`, `theory_size`, quadrature/grid agreement) and
   every H1b/H2b/H3/H4b/H4c row's tolerance rule and `abs_diff`, plus independent recomputation
   of the overall flags and the claim. The zero-count rule is
   `within_4se = (diff <= 4*se) if se > 0 else (diff == 0)`.
3. **Full-grid reproduction** — runs the committed runner CLI with
   `--full-indices 3 --skip-validation` (locked M=500, master seed 20261228) and compares every
   field of full-grid cell 3 to the committed JSON at 1e-12; asserts the V67 cross-check for
   that cell.
4. **Validation reproduction** — runs `--validation-indices 3 --skip-full-grid` (locked M=5000,
   seed offset 3000) and compares every field of validation position 3 at 1e-12.

No canonical result, threshold, pin, fixture, CLI default, or V68 measurement JSON was changed.
The runner and the V68 results JSON are untouched.

## 3. Verification

- V68 guard: **4 passed in 47.39s**. The two reproduction tests execute the real N=1000 cells
  (full M=500 and validation M=5000) and reproduce the committed cells exactly.
- Full V68 default runner rerun to `/tmp/v68_full_rerun.json`: **byte-identical** to the committed
  JSON (`cmp` clean). Overall `PARTIAL_MECHANISM`; V67 cross-check 16/16; runtime 2m38s.
- Focused 67-test suite: **67 passed in 41.44s**.
- V67 guard: **6 passed in 31.57s**.
- `git diff --check`: exit 0.
- `git status --short`: only the V68 guard modification (unstaged) plus the pre-existing staged
  `results/carry_data_gap_356/manifest.tsv` entry (not this task).
- Library versions: Python 3.14.4, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1 (from the V68 JSON).

## 4. Interpretation

The V68 result is unchanged and reproducible end-to-end; the guard now satisfies the
preregistration's reproduction/recompute requirement. The original "4/4" line in `V68_COMPLETION_RECORD.md`
was accurate only after this strengthening; at commit `330b1f8` the committed guard was 1
claim-only test. The pre-strengthening guard must not be cited as reproduction evidence. The
V68 H3 "failure" remains a zero-count binomial-SE artifact at N=1000, not a mechanism failure.

## 5. Next task

V69: author a pre-registration for a corrected expected-max estimator diagnostic (C1 bias-only
correction using exact `E[M_N]`; C2 full moment standardization by `sd[M_N]`; and/or C3 exact
max-of-N p-value), lock the grid/M/seeds/alpha/decision rule before measurement, run on the
synthetic null, and record whether any variant moves size toward 0.10 without inflating above
it. Do not change the repository DSR definition, the 64/64 verdicts, or any V1-V68 line without
a separate methodology review and explicit authorization. If no new research line is authorized,
the task is complete: V68 is verified and the full rerun is byte-identical.

Interpreter: `python3` (system Python 3.14.4; numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1).