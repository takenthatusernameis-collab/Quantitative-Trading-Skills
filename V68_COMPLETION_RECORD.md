# V68 Completion Record

## Result

V68 mechanism decomposition (synthetic i.i.d. normal null; no trading result) completed.
Overall claim: **PARTIAL_MECHANISM**.

- H1a (SR bias ≥ 0.25): True
- H1b (z mean within 0.10): True
- H2a (sd(max) < 1): True
- H2b (z sd within 0.05): True
- H3 (full-grid + validation within 4 SE): **False** — the N=1000 cells (full grid and one validation cell) report simulated size 0.0 with binomial SE 0.0, so the theoretical size (~0.00029) lies outside 4 SE. This is a zero-count finite-sample artifact, not a mechanism failure.
- H4a (N=5 theoretical t-spread < 1e-4): True
- H4b (N=5 full-grid within 4 SE): True
- H4c (N=5 validation within 4 SE): True

Hypothesis H1 (expected-max bias explains the z shift) and H2 (variance shrinkage) are supported.
H3 fails only because the N=1000 cells have zero observed false positives (M=2000/500), making the binomial SE degenerate; the theoretical size there is ~2.9e-4, consistent in magnitude but untestable at that M.

## Artifacts

- Pre-registration: `NEXT_DIRECTION_PREREGISTRATION_V68.md`
- Runner: `skills/quantitative-backtesting/scripts/v68_dsr_mechanism_decomposition.py`
- Results: `skills/quantitative-backtesting/results/v68_dsr_mechanism_decomposition.json`
- Guard: `skills/quantitative-backtesting/tests/test_v68_dsr_mechanism_decomposition.py`

## Verification

- Guard: 4/4 passed.
- Focused 67-test suite: 67 passed.
- `git diff --check`: exit 0.

## Next task

No corrected-estimator change is warranted without a new pre-registration. Do not re-run V66/V67/V68 with different seeds or estimators. Do not re-open closed lines. Commit only if explicitly authorized.
