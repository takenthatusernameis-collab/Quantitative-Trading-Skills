# Handoff — session 463: self-describing SMA warmup measurement, decomposition guard, and doc correction (2027-01-01)

## Task executed

Executed the optional-but-recommended next task from `HANDOFF_SESSION_462.md`:
make the SMA warmup measurement self-describing, regenerate its JSON, add a
guard/test for the decomposition identities, and re-run the measurement plus
the fast matrix. No default, threshold, pin, fixture, CLI default, or verdict
was changed.

The previous committed tree had a real blocker: commit `55fae64` added a
`_zero_composition(...)` call in `measure_sma_crossover_warmup_periods.py`
without defining the function, so the script raised `NameError` and could not
regenerate its own artifact. That was fixed as part of this task.

## What changed

- `skills/quantitative-backtesting/scripts/measure_sma_crossover_warmup_periods.py`
  - Implemented `_zero_composition`, `_sma_defined_at_bar`, `_pooled_returns`,
    `_decomposition`, and `_metrics_equal`; added pooled early/tail/full/
    cold_full/cold_tail/warm_tail metrics, alignment max/sum/abs, per-period
    `leading_zero_bars_per_period`, and `drop_only`/`drop_only_vs_warm_sharpe`/
    `full_minus_tail_sharpe` aliases.
  - Fixed the dangling `_zero_composition` call.
  - Refactored `main` into `build_output(include_series=False)` plus `main`, so
    the guard can build the output in memory without overwriting the artifact.
  - Corrected the module docstring: the per-bar tails coincide within 3e-4, but
    pooled `cold_tail` and `warm_tail` drift by the accumulated difference;
    `drop_only_vs_warm_sharpe` is full minus cold tail, not exactly full minus
    warm tail.
- `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_PERIODS.json`
  - Added per-period `zero_composition` (signal leading zeros, forced SMA-warmup
    bars, genuine flat bars, SMA-defined flags, train history bars) and per-
    protocol `decomposition` (early/tail/full/cold_full/cold_tail/warm_tail,
    alignment, bar counts, drop_only alias and Sharpe comparisons).
  - Added `metadata.measurement_notes`.
  - All pre-existing values are byte-for-byte unchanged (verified by recursive
    diff: 0 differences at every old path).
- `skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py`
  - New 4-test guard. It re-runs the measurement in memory and pins:
    series-level `full == early + tail`, `cold_tail == drop_only`,
    `warm_tail == tail`; metric identities; per-bar alignment <=3e-4 (plus float
    epsilon); cold_tail/warm_tail tolerance (<=0.0025 return / <=0.004 Sharpe);
    forced-vs-genuine zero composition; and that the committed JSON equals a
    fresh build.
- `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
  - Corrected the over-strong claim that pooled cold_tail == warm_tail. The
    per-bar tail agrees <=3e-4, but pooled metrics drift by the accumulated
    per-bar difference: committed maximum -0.00144 total return and -0.00262
    Sharpe (`train12_test6_step6`).
  - Documented the new zero-composition numbers (cold forced 49, genuine 0/12/35;
    warm forced 0, genuine signal 0/9 with return-path 0/8; one-bar return lag).
  - Added section 9 with the full decomposition and zero-composition tables and
    the guard description; updated sections 3, 4.2, 4.5, 5, and 7 accordingly.
  - Updated the reproduction note: unique fast matrix 207 + new 4-test guard =
    211 combined.

## What was actually verified

- Measurement script runs cleanly in ~11.9 s, exit 0; JSON regenerates.
- Recursive diff against the pre-change JSON: **0 pre-existing value
  differences**; all summaries, deltas, and old per-period paths are unchanged.
- New guard: **4 passed** (12.15 s).
- Combined fast matrix + guards: **211 passed** (161.92 s):
  - 206 passed from the 20 unique fast-matrix files in `HANDOFF_SESSION_459.md`
    (that handoff's list double-lists `test_2026_oos_sma_crossover.py`; the
    unique fast matrix is 206).
  - +1 passed `test_simple_momentum_hypothesis_reproducibility_guard.py` (the
    session-459 guard) = 207 unique fast matrix.
  - +4 passed new decomposition tests = 211 combined.
- Correction recorded: the "36 + 24 + 25 + 116 + 10 = 211" subtotal in
  `HANDOFF_SESSION_458.md`/462 double-counts
  `test_2026_oos_sma_crossover.py` (5 tests), as `HANDOFF_SESSION_459.md` already
  corrected. The 459 correction (206 unique, 207 with its guard) is authoritative.
- `git diff --check` exit 0; `git status --short` shows only the intended
  measurement paths plus this handoff (3 modified: script, JSON, analysis doc;
  2 new: decomposition guard and this handoff).
- Broad 2 h suite not re-run: no engine, threshold, grid, fixture, or verdict
  changed; only the measurement script/JSON/doc and a new guard were touched.

## What remains unresolved

- No commit was made (no commit authorization). The four intended paths are
  uncommitted; `git status`/`git diff` are the handoff state.
- The 69-test focused set from `HANDOFF_SESSION_461.md` was not re-run in this
  session (it takes ~8.5 min). The 211 combined run covers the relevant fast
  matrix and the new guard; the 69 set is optional final confirmation.
- Standing blockers unchanged: carry data offline; held-out 2024-12-31..2025-12-31
  gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); V65/V66 not
  authorized; falsification chain 64/64 closed (do not reopen);
  `resolution_floor` bisect appears complete.
- Environment: system `python3` 3.14.4 / numpy 2.5.4 / pandas 3.1.1 /
  scipy 1.18.1 works; `/tmp/quant_venv` is gone.

## Approaches already failed / not repeated

- The partial `_zero_composition` call committed in `55fae64` (no function
  definition) left the script raising `NameError`. Fixed by implementing the
  helper and refactoring the output builder; do not re-run the old broken state.
- Treating pooled cold_tail == warm_tail as exact was wrong. The measurement
  shows accumulated drift up to -0.00144 return / -0.00262 Sharpe; the doc and
  guard now distinguish per-bar alignment from pooled metric drift.
- Repeating the 458/462 "211" fast-matrix subtotal without the 459 duplicate
  correction would overstate the fast matrix by 5 tests. Use 206 unique /
  207 with the 459 guard.
- Did not flip `panel_warmup`, change thresholds/pins/fixtures/CLI defaults, or
  reopen closed falsifications.

## One precise next task

1. On the final tree, run the 69-test focused set from `HANDOFF_SESSION_461.md`
   (the four example/trading-cost files) to close the last verification gap.
   If green, and only if commit authorization is granted, commit only the four
   intended files with a message such as
   `Add self-describing SMA warmup decomposition and guard`; otherwise leave
   them uncommitted and report `git status --short` and `git diff`.
2. Do not re-run the 2 h broad suite without a concrete new cause.
3. If continuing research, the next high-value step is a pre-registered
   sensitivity of the early-window negative Sharpe to excluding the 9
   genuine-flat warm bars, using the new `zero_composition` fields; do not
   change the default or any verdict without that pre-registered rule.

## Reproduction

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
python3 skills/quantitative-backtesting/scripts/measure_sma_crossover_warmup_periods.py
# ~11.9 s; rewrites the committed JSON with new additive fields only.

python3 -m pytest \
  skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py \
  -q -p no:cacheprovider --tb=short
# 4 passed

# 206 unique fast-matrix files from HANDOFF_SESSION_459.md, plus:
#   test_simple_momentum_hypothesis_reproducibility_guard.py
#   test_sma_warmup_decomposition_identity.py
# = 211 passed (161.92 s).

git diff --check   # exit 0
git status --short # intended measurement paths + this handoff
```