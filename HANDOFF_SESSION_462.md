# Handoff — session 462: SMA warmup per-period analysis completed; session 461 verification task closed

## What changed

- Added `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md` (untracked):
  per-protocol and per-period analysis of the 12 `sma_crossover` cold/warm runs,
  with a pooled early/tail/full/cold decomposition, turnover and implied cost drag,
  cold-zero composition, statistical limits, and a recommendation to extend the
  measurement script. It documents that the entire warmup effect is confined to the
  early window and that `drop_only` is the cold tail (= warm tail), so
  `drop_only_vs_warm_sharpe` is the early-window contribution to warm's pooled
  Sharpe, not a separate cold benchmark.
- No code, test, result JSON, threshold, grid, fixture, engine, CLI default, or
  committed verdict was modified. The measurement JSON was re-run and is
  byte-identical (11.6 s); `git status --short` shows only the new analysis doc.

## What was actually verified (this session, not taken on prior reports)

1. Session 461's assigned verification task:
   - Focused set (`test_examples_coverage.py`, `test_reproducible_backtest_example.py`,
     `test_trading_costs_sensitivity_json_reproducible.py`,
     `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`): **69 passed**
     in 509.77 s. Hash watcher over all tracked files under
     `examples/example_output/` and `examples/example_reproducible_output/`:
     **NO_TRACKED_ARTIFACT_MUTATIONS**; `git status --porcelain` empty after.
   - Commit `f56b0f2` already contains the 461 test fixes and the regenerated JSON
     (453 differing float lines, keys identical, max relative diff 6.26e-11); no
     separate commit was needed or authorized.
   - JSON structural comparison: 453 differing floats, 0 non-float/structural diffs,
     keys identical.
2. SMA warmup analysis:
   - Re-ran `measure_sma_crossover_warmup_periods.py`: **byte-identical** JSON in
     11.6 s.
   - Recomputed the pooled early/tail/full/cold decomposition. Cold and warm tails
     coincide (max abs diff ≤ 3e-4; later-bar diff sum ≈ 0), so the entire
     full-minus-cold difference is the early window. `drop_only` is the cold tail
     (= warm tail); `drop_only_vs_warm_sharpe` is the early-window contribution to
     warm's pooled Sharpe (full minus tail), negative in all six protocols.
   - Cold zero composition: the first 49 bars are forced flat by the undefined
     50-bar slow SMA (position defaults to 0 where the comparison is NaN); the
     final 6m period's 83 leading zeros = 49 forced + genuine `fast <= slow`
     flatness (position first nonzero at bar 84, one-bar return lag). Warm 0/8
     zeros are consistent with genuine flatness after warmup, but the JSON does not
     store the warm signal path, so that composition is inferred and is documented
     as a next-measurement gap.
   - Doc tables verified against the JSON: 4.1 (6 data rows, 0 mismatches), 4.2
     (6 rows, 0 mismatches), 4.4 (all 25 per-period rows, 0 missing/mismatched).
   - Fast matrix: 36 + 24 + 25 + 116 + 10 = **211 passed**; `git diff --check`
     exit 0; `git status --short` only the new analysis doc.
3. Broad gate 455 is already recorded green (2866 passed, 18 skipped,
   7705.42 s) with the triple-test import-order fix documented in
   `results/gate_serial_455/logs/order_dependency_456.md`; not re-run here (2 h).

## What remains unresolved

- The committed measurement JSON/script still do not emit explicit
  `early_*`/`tail_*`/`alignment_max_abs_diff` fields or cold/warm zero-composition
  counts. The analysis supplies the decomposition externally; the next agent can
  patch the script and regenerate if desired (no default/verdict change).
- The broad gate is recorded green, but the full 2 h suite was not independently
  re-run in this session; the recorded log/summary are the evidence.
- Standing blockers unchanged: carry data offline; held-out 2024-12-31..2025-12-31
  gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); V65/V66 not
  authorized; falsification chain 64/64 NOT SUPPORTED (closed, do not reopen);
  `resolution_floor` bisect appears complete.
- Environment: `/tmp/quant_venv` is gone; system `python3` 3.14.4 / numpy 2.5.4 /
  pandas 3.1.1 / scipy 1.18.1 works for these checks.

## Approaches failed / not repeated

- Re-running the 2 h broad suite just to re-confirm a recorded green gate —
  unnecessary; the recorded green run and isolation fix exist.
- Editing the committed measurement JSON/script to force a different warmup story
  or to "fix" the `drop_only` label without adding explicit fields — not done;
  the analysis documents the semantics instead.
- Flipping `panel_warmup`, changing thresholds/pins/fixtures/CLI defaults, or
  reopening closed falsifications — prohibited and not done.
- Treating the 8/49 zero counts as pure warmup without checking the stateless SMA
  path — corrected in the doc with the forced-flat vs genuine-flat distinction.

## One precise next task (next agent)

**Optional but recommended: make the warmup measurement self-describing.**

1. Patch
   `skills/quantitative-backtesting/scripts/measure_sma_crossover_warmup_periods.py`
   so each protocol cell also emits:
   - `early` and `tail` pooled metrics (total return, Sharpe, volatility, n bars)
     built from the warm per-period returns split at the cold leading-zero count W;
   - `alignment_max_abs_diff` and `alignment_later_diff_sum` from comparing cold vs
     warm returns on dates after W (assert ≤ 3e-4 and ≈0, or report);
   - `zero_composition` per period: `forced_sma_warmup_bars` (first 49 for slow 50)
     and `genuine_flat_bars` (remaining leading zeros), for cold and warm; for
     warm, log the signal/weight path or at least the leading-zero count and
     whether the MAs are defined at test start.
2. Clarify `drop_only` in the docstring/JSON as the cold tail (= warm tail), and
   document `drop_only_vs_warm_sharpe` as the early-window pooled contribution
   (full minus tail).
3. Regenerate `WARMUP_SMA_CROSSOVER_PERIODS.json`, add a guard/test pinning the
   decomposition identities (`full == early + tail` by construction;
   `cold tail == warm tail` within tolerance; `drop_only == cold tail`), and re-run
   the measurement plus the fast matrix (211). Do not change the default,
   thresholds, pins, fixtures, or any verdict; commit only if explicitly authorized.

Acceptance: the regenerated JSON retains the existing summary/deltas (or reports
every deviation), the new identities hold, and the fast matrix stays 211 green.

Alternatively, if no script patch is wanted: treat this analysis doc as the
deliverable and re-run the fast matrix/69-test focused set on the next session's
tree; do not re-run the 2 h broad suite unless the gate evidence is disputed.

## Reproduction

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
python3 skills/quantitative-backtesting/scripts/measure_sma_crossover_warmup_periods.py
# byte-identical JSON, 11.6s

python3 -m pytest \
  skills/quantitative-backtesting/tests/test_examples_coverage.py \
  skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py \
  skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_reproducible.py \
  skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_whole_artifact_determinism.py \
  -q -p no:cacheprovider --tb=short   # 69 passed

# fast matrix sets (211 total) as in HANDOFF_SESSION_455.md
git diff --check                       # exit 0
git status --short                     # only the new analysis doc
```