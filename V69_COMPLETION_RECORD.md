# V69 Completion Record

## Result

V69 corrected expected-max estimator diagnostic (synthetic i.i.d. normal null; no trading result) completed.

**Design:** T in {250, 500, 1000, 2500} × N in {5, 20, 100, 1000} = 16 cells; M = 2000 for N ≤ 100, M = 500 for N = 1000; alpha = 0.10; master seed 20261228; same scaling and selection as V66/V67/V68. Three expected-max variants evaluated on the same replications per cell:

- **C1:** exact `E[M_N]/sqrt(T)` in place of `sqrt(2 ln N / T)`, repo z formula kept.
- **C2:** exact `E[M_N]/sqrt(T)`, standardized by `sd[M_N]/sqrt(T)` (no skew/kurtosis denominator).
- **C3:** exact max-of-N p-value `1 - Phi(SR_annualized)^N`; `DSR = Phi(SR_annualized)^N`.

`E[M_N]` and `sd[M_N]` are exact, computed by deterministic numerical integration of the max-of-N standard-normal density `N * Phi(x)^(N-1) * phi(x)`.

**Classification rule (locked, descriptive; no pass/fail claim):** per variant block, `CONSERVATIVE` if Wilson 95% upper < 0.10, `INFLATED` if Wilson 95% lower > 0.10, `CONSISTENT_WITH_NOMINAL` otherwise.

## Measured results

| Variant | Conservative | Inflated | Consistent w/ nominal | Max empirical size | Max Wilson 95% high | Any inflated |
|---|---|---|---|---|---|---|
| C1 | 16 | 0 | 0 | 0.0410 | 0.0506 | No |
| C2 | 1 | 4 | 11 | 0.1240 | 0.1558 | Yes |
| C3 | 12 | 1 | 3 | 0.1240 | 0.1558 | Yes |

**Interpretation:**
- C1 remains **uniformly conservative** (all 16 cells, max size 0.0410, well below nominal 0.10). Replacing `sqrt(2 ln N / T)` with the exact `E[M_N]/sqrt(T)` does **not** move size toward nominal; the variance-shrinkage / skew-kurtosis denominator dominates. No evidence here that C1 is closer to calibrated.
- C2 **over-corrects**: standardizing by `sd[M_N]` inflates size above nominal in 4 cells (INFLATED at T×N = 250×100, 500×100, 2500×20; max size 0.1240, Wilson high up to 0.1558).
- C3 is mostly conservative but **inflates in 1 cell** (T=250, N=100, size 0.1165, Wilson [0.103, 0.131], entirely above 0.10); the N=1000 cell's size 0.1240 is only CONSISTENT_WITH_NOMINAL because M=500 gives a wide interval [0.098, 0.156].

**No variant moves size to the nominal 0.10 without inflating above it in at least some cells.** C1 stays conservative; C2 and C3 introduce inflation risk. This diagnostic therefore does **not** support changing the repository's `deflated_sharpe_ratio` expected-max estimator, and no change to any V1–V68 line or verdict follows from it.

## Artifacts

- Pre-registration: `NEXT_DIRECTION_PREREGISTRATION_V69.md` (sha256 `94b3c3e85cef8aa0d3c6a996e973cd75a68ab83b450240f31a24b3373883fd72`)
- Runner: `skills/quantitative-backtesting/scripts/v69_dsr_expected_max_diagnostic.py` (sha256 `2f0baae15bd69409fdc6d25cd24f0b20146f4adc43177d1064d05087cce40e4a`)
- Results: `skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json` (sha256 `6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`)
- Guard: `skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py` (sha256 `302e13adfa6ba43d4c28cfe3e4f18a44cc8c4f62ca93ff3750b6196b1dda80ac`)

## Verification

- V69 guard → **5/5 passed** standalone and via pytest (`5 passed in 24.13s`).
- Full study determinism: second full run to `/tmp/v69_rerun.json` is **byte-identical** to the committed JSON (`cmp` clean). Full runtime ~56 s.
- Focused set (67 suite + V66 + V67 + V68 + V69 guards) → **87 passed in 147.97s**.
- `git diff --check`: exit 0. No existing tracked file modified; all four V69 files are new and untracked.
- Library versions: Python 3.14.4, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1.

## Limitations (stated in pre-registration)

- Synthetic i.i.d. normal null only; no strategy, asset class, capacity, cost, or borrow realism.
- Only the normal null and the three expected-max variants; serial correlation, cross-correlation, fat tails, and E2 are out of scope.
- N = 1000 uses M = 500 and has a wider interval; reported descriptively.
- Validates null behavior under these conditions only; does not validate any backtest or make any V1–V68 verdict positive.
- No estimator or documentation change follows without a separate methodology review and explicit authorization.

## Next task

None required from this line. V69 is complete and verified. The next agent should maintain the baseline green (focused 67 + V66–V69 guards), confirm `git diff --check` exit 0 and `git status --short` clean (or only new intended files), and not re-run V66–V69 with different seeds/estimators. Any future line (e.g. a V-level study) requires real point-in-time data and explicit authorization; do not fabricate a bounded research task.

## Commit

Nothing committed. All four V69 files are untracked. Commit only if explicitly authorized, as one normal commit containing only the four V69 files (no amend/rebase), then re-run the V69 guard (5/5) and focused 67 (67 passed).
