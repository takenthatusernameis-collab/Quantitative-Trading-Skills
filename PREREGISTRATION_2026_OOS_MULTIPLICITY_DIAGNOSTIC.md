# Pre-registration — 2026 OOS multiplicity diagnostic for the fixed SMA-crossover C3 verdict

- Status: PRE-REGISTRATION (frozen before any measurement for this diagnostic).
- Date: 2026-12-29.
- Scope: a non-invasive statistical diagnostic on the committed 2026 out-of-sample
  records. It does not re-run the backtest, re-tune the rule, or replace the
  primary 2026 verdict.

## 1. Question

The primary 2026 verdict is `NOT SUPPORTED` because criterion 3
(`deflated_alpha_ratio > 0.5`) fails: the price-only record's deflated alpha
ratio (DAR) is 0.2597434247268515, and the total-return variant's DAR is
0.25830879501770343. Both use the engine's cross-sectional DAR with N = 2
benchmarks.

The 2026 evidence base contains more than two pre-registered test
configurations: the primary, the total-return variant, a 5-level cost ladder, a
4-level impact ladder, and a 20-cell joint cost × impact grid. If those
configurations are counted as multiple trials, does the C3 failure survive, or
was it produced by under-adjusting for multiplicity at N = 2?

This diagnostic answers that question without changing any committed verdict,
threshold, pin, fixture, or CLI default.

## 2. Frozen inputs

The diagnostic reads only these committed records and never writes to them:

| Role | Path | Content used |
|---|---|---|
| Primary | `results/2026_oos/2026_oos_record.json` | `primary_2026_oos.metrics.deflated_alpha` and `test_resolution` |
| Total-return variant | `results/2026_oos_total_return/2026_oos_total_return_record.json` | `primary_total_return_oos.metrics.deflated_alpha` and `test_resolution` |
| Cost sensitivity | `results/2026_oos_cost_sensitivity/2026_oos_cost_sensitivity_record.json` | `ladder[].metrics.deflated_alpha_ratio` (5 entries) |
| Impact sensitivity | `results/2026_oos_impact_sensitivity/2026_oos_impact_sensitivity_record.json` | `ladder[].metrics.deflated_alpha_ratio` (4 entries) |
| Joint sensitivity | `results/2026_oos_joint_cost_impact/2026_oos_joint_cost_impact_record.json` | `grid[].metrics.deflated_alpha_ratio` (20 entries) |

Frozen input values used by the primary (read from the record at run time, not
hard-coded as the source of truth):

- Price-only: alpha `0.008561972433250974`, annualized volatility
  `0.19916306615008353`, skewness `-0.2979579078824929`, kurtosis
  `9.583011766921278`, T `246`, N benchmarks `2`, DAR
  `0.2597434247268515`, expected-max alpha `0.13872348232492301`.
- Total-return: alpha `0.00902185991605765`, annualized volatility
  `0.1990697238297718`, skewness `-0.29934831959611113`, kurtosis
  `9.599473984777038`, T `246`, N benchmarks `2`, DAR
  `0.25830879501770343`, expected-max alpha `0.14002065896502108`.

The five 2026 sensitivity records contain 1 + 1 + 5 + 4 + 20 = 31 pre-registered
runs. Three runs duplicate the primary's exact configuration: cost ladder L1,
impact ladder I10, and joint cell (L1, I10). Their DAR equals the primary DAR
within 1e-12. That gives 28 unique configurations. At double precision the 31
entries contain 21 distinct DAR values; this is a reported property of the grid,
not a claim that 21 strategies were tested.

## 3. Method

For each variant (price-only and total-return):

1. Read `alpha`, realized annualized volatility, skewness, raw kurtosis, T,
   N benchmarks, DAR, and `expected_max_alpha` from the record's
   `deflated_alpha` block.
2. Compute the annualized Sharpe-like ratio
   `sr = alpha / vol / sqrt(252)`.
3. Recover the cross-sectional expected-maximum Sharpe-like ratio
   `sr_star_cross = expected_max_alpha / (vol * sqrt(252))`.
4. Compute the i.i.d.-normal-equivalent trial count
   `N_implied = exp(sr_star_cross^2 * T / 2)`. This is the N at which the
   engine's i.i.d.-normal fallback produces the same `sr_star` as the primary's
   cross-sectional estimator. The diagnostic validates that
   `DAR_iid(N_implied)` equals the recorded primary DAR within 1e-12.
5. Compute the analytic C3 crossing for the i.i.d. fallback:
   `N_cross = exp(sr^2 * T / 2)` (the N at which `DAR_iid(N) = 0.5`).
6. Evaluate `DAR_iid(N)` for the frozen ladder
   `N ∈ {1, 2, 5, 10, 20, 28, 31, 50, 100, 1000}` using the same formula as
   `walk_forward.deflated_alpha_ratio` with `trial_alphas=None` (the i.i.d.
   fallback). `DAR_iid(1)` uses `sr_star = 0`; for N > 1,
   `sr_star = sqrt(2 * ln(N) / T)`. The z-statistic and variance term use the
   record's skewness and raw kurtosis exactly as the engine does.
7. Mark C3 PASS when `DAR_iid(N) > 0.5`, else FAIL.

The i.i.d. fallback is a different estimator from the engine's cross-sectional
DAR. It is used here as a deliberately conservative multiple-adjustment
sensitivity: it does not use the observed dispersion of the 2026 trial alphas,
so it is not a replacement for the primary estimator. The primary DAR and the
engine's N = 2 cross-sectional result are reported separately and are not
overwritten.

## 4. Pre-registered decision rules

- **D1 Input integrity.** Both variant records parse and contain the required
  fields; T = 246; N benchmarks = 2; DAR in [0, 1]; the sensitivity records
  contain exactly 5, 4, and 20 entries; the three duplicate anchors equal the
  primary DAR within 1e-12; total runs = 31; unique configurations = 28. If any
  check fails, the run exits 1 with `INVALID` and makes no conclusion.
- **D2 Estimator validation.** For both variants, `DAR_iid(N_implied)` equals
  the recorded primary DAR within 1e-12. If not, the formula or the recovered
  moments are inconsistent; exit 1 with `INVALID`.
- **D3 Multiplicity robustness.** Let `N_cross` be the analytic C3 crossing and
  let the ladder be evaluated at every integer N in the frozen set. The claim
  "the C3 failure is robust to any multiplicity adjustment with N >= 2 and is
  not an artifact of the pre-registered N = 2" is **SUPPORTED** only if:
  - for both variants, C3 is FAIL at every ladder N >= 2;
  - for both variants, C3 is PASS at N = 1 (the no-correction row, reported
    only to locate the crossing);
  - for both variants, `1 < N_cross < 2`;
  - all 31 pre-registered sensitivity entries have N = 2 DAR < 0.5.
  If any N >= 2 yields C3 PASS, or `N_cross >= 2`, or any sensitivity entry
  has N = 2 DAR >= 0.5, the claim is **FALSIFIED**; report the variant/N/entry
  and its DAR. The primary verdict remains `NOT SUPPORTED` either way; this
  diagnostic does not re-vote on it.
- **D4 Non-alteration.** The runner writes only
  `results/2026_oos_multiplicity_diagnostic/`. At exit it asserts that the
  SHA-256 of the primary, total-return, cost, impact, and joint records is
  unchanged from the values recorded at the start of the run. If any changed,
  exit 1.
- **D5 Determinism.** The record and summary contain no wall-clock or
  run-specific fields. Two consecutive runs must produce byte-identical files.

## 5. Outputs

```
results/2026_oos_multiplicity_diagnostic/
├── 2026_oos_multiplicity_diagnostic_record.json
└── 2026_oos_multiplicity_diagnostic_summary.md
```

The record includes: input paths and SHA-256 values; run/configuration counts;
both variants' moments, `sr`, `sr_star_cross`, `N_implied`, `N_cross`, and the
full N ladder with DAR, p-value, and C3 status; the 31-entry sensitivity DAR
min/max/count and the three anchor differences; the decision and its status;
interpretation and limitations; and the before/after SHA-256 check.

## 6. Interpretation limits

- The diagnostic is a statistical sensitivity, not a new backtest and not a
  new hypothesis test. It does not produce a SUPPORTED verdict for the 2026
  rule.
- The i.i.d. fallback is conservative with respect to the observed dispersion
  of trial alphas; it is not the engine's primary estimator. The primary DAR
  remains the engine's cross-sectional N = 2 value.
- N = 1 is not the pre-registered protocol (it removes the multiple-testing
  correction). It is reported only to locate the 0.5 crossing and to show that
  any N >= 2, including the full 2026 count of 31, leaves C3 FAIL.
- The 31-run count includes three duplicate anchors; 28 is the unique-configuration
  count. The grid's near-duplicate DAR values are a property of the cost/impact
  grid, not evidence of 21 independent strategies.
- Price returns exclude dividends; this is a single pair, single ~1-year window;
  the diagnostic does not generalize to other symbols, periods, or return bases.

## 7. Verification commands

```
/tmp/quant_venv/bin/python run_2026_oos_multiplicity_diagnostic.py
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_multiplicity_diagnostic.py \
  -q -p no:cacheprovider --tb=short
git diff --check
git status --short
```

A completed run exits 0 when the decision is `ROBUSTNESS_SUPPORTED` or
`FALSIFIED`; it exits 1 on `INVALID`, input-integrity failure, estimator
validation failure, or non-alteration failure.