# Handoff — Session 339: §8.4 per-combo regime-conditioned falsification on `parameter_optimization` implemented and pinned

## State of play

The task assigned in `HANDOFF_SESSION_338.md` §"One precise next task" was
executed: extend the §8.4 regime-conditioned falsification measurement to
`run_parameter_optimization` per-combo results. The prerequisite
pre-registration addendum was written before any measurement
(`METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION_V2.md`).
A probe confirmed the measurement is feasible but exposed a scope correction:
`parameter_optimization` has no out-of-sample record (its documented
`n_splits` is unused; every combo is priced on the full sample), so the
comparison baseline is the top-ranked combo's existing in-sample
`regime_report`, not a pooled OOS verdict. The implementation therefore adds
an opt-in, separate, measurement-only record and keeps the ranking and all
existing numbers unchanged. No production defaults, thresholds, pins,
fixtures, or existing result keys were changed. The worktree diff is
**uncommitted** (standing constraint: no commits unless explicitly asked).

## What changed

1. `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION_V2.md`
   (new): dated pre-registration addendum with the scope correction,
   hypothesis (per-combo heterogeneity / disclosure sufficiency), locked
   definitions (reuse V1 function; 21/2; unknown excluded; strict >; first
   benchmark gross buy-and-hold; causal first-asset trend labels), falsification
   criteria for the slice (default parity, independent recomputability, no
   ranking/param/locked-result change, explicit in-sample label, no new cost
   or benchmark assumption, explicit missing-prerequisite state), data
   provenance (committed/synthetic fixtures only, offline), verification plan,
   and non-goals (no OOS split, no sweep changes, no threshold/pin/fixture
   changes).
2. `skills/quantitative-backtesting/scripts/walk_forward.py`:
   - New library parameter `regime_conditioned_falsification_report` on
     `parameter_optimization` (default `None`). When provided, the function
     precomputes once a causal first-asset `detect_trend_regime` series and
     the first benchmark's gross buy-and-hold (or total-return) series, then
     records a per-combo entry in the supplied dict for every evaluated
     combo. Entry keys: stable params serialization, `params`,
     `regime_conditioned_falsification` (reused V1 function), and `error`.
     The report also gets `scope`, `message`, `config`,
     `n_combinations`, `top_params`, `top_sharpe_ratio`,
     `top_regime_conditioned_falsification`, and `top_error`. The per-combo
     computation is inside a nested try, so a measurement failure never
     skips a combo or changes its ranking entry.
   - New opt-in CLI flag `--regime-conditioned-falsification` on the
     single-run `optimize` path. It initializes the report, passes it to
     `parameter_optimization`, and writes a separate
     `parameter_optimization_regime_conditioned_falsification.json` after the
     existing artifacts. It warns (and still runs the sweep) when combined
     with any sweep argument, because sweeps keep their existing artifacts.
   - New helper `_combo_params_key` (stable JSON key).
3. `skills/quantitative-backtesting/tests/test_optimize_per_combo_regime_conditioned_falsification.py`
   (new, 4 tests): default parity (result list unchanged and no per-combo
   key in ranking rows), per-combo independent recomputation for every
   evaluated combo (rebuild signals/returns from params and recompute the
   V1 record, comparing verdict, won/evaluable counts, per-regime Sharpes
   and n-observations, and win booleans), CLI opt-in artifact plus default
   parity on the committed fixture (including the ranking remaining a plain
   list and the default artifact set lacking the new file), and the
   no-benchmark explicit-unavailable state (all entries
   `regime_conditioned_falsification=None` with
   `"no first-benchmark return series available"` and exit 0).
4. `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4: appended a dated
   session-339 paragraph documenting the scope correction, implementation,
   pinned tests, focused verification evidence, probe results (4/4 SUPPORTED
   on the synthetic grid; 4 combos / 2 evaluable regimes / all NOT SUPPORTED
   on the committed fixture, won counts 0/1/1/0), remaining limitations, and
   the uncommitted status. Existing §8.4 text was not rewritten.

## What was actually verified (evidence)

- New test file:
  `python3 -m pytest skills/quantitative-backtesting/tests/test_optimize_per_combo_regime_conditioned_falsification.py -q -p no:cacheprovider`
  → **4 passed** (4.98s).
- Combined focused guards:
  `... test_optimize_per_combo... test_regime_conditioned_falsification.py test_optimize_cli_records_regime_analysis_in_artifact.py`
  → **20 passed** (12.90s) (4 new + 11 regime + 5 optimize).
- `test_anti_vacuous_collection_guard.py` + `test_inert_param_grid.py`
  → **31 passed** (14.08s); collection guard alone **4 passed**.
- `test_reporting.py` + `test_test_resolution.py` → **102 passed, 11 skipped**
  (54.32s).
- `test_falsification_chain_inventory_regression.py` +
  `test_final_report_resolution_table_regression.py` → **6 passed**
  (0.14s).
- CLI probes (committed `sample_ohlcv.csv`, 4-combo grid):
  - default vs opt-in with identical `--benchmark`: `parameter_optimization.json`
    value-identical (`ranking equal with benchmark: True`);
  - default artifact set lacks
    `parameter_optimization_regime_conditioned_falsification.json`; opt-in
    writes it (plus the existing artifacts);
  - opt-in record: `scope=in_sample_parameter_selection`, 4 entries, all with
    `error=None`; committed fixture yields 2 evaluable regimes and
    NOT SUPPORTED with won counts 0/1/1/0;
  - no-benchmark opt-in: exit 0, record written, all 4 entries
    `regime_conditioned_falsification=None` with the explicit
    "no first-benchmark return series available" error;
  - sweep combination (`--impact-coefficients 0 1` + flag): exit 0, warning
    printed, no RCF artifact, impact sweep still written with 2 rows.
- `git diff --check` clean. New test file and `walk_forward.py` compile
  (`py_compile` / pytest collection).
- Prior full gate (before this additive diff): 1782 tests / 321 files, all
  pass, zero failures (`HANDOFF_FULL_GATE_RESULT.md`); not re-run after this
  diff.

## What remains unresolved

1. **Full quant gate not re-run after this diff.** The additive parameter and
   opt-in flag are covered by the focused guards above, but the previous
   full 1782-test gate predates them. Next agent should re-run it serially
   (see below) and record the result.
2. **H1 per-combo heterogeneity not observed.** The 4-combo synthetic probe
   was 4/4 SUPPORTED (3/3 regimes won each); the committed-fixture CLI run
   was 4/4 NOT SUPPORTED with won counts 0/1/1/0. The mechanism and
   recomputation are pinned; a grid demonstrating both verdict values was
   not required by the pre-registration and was not forced.
3. **Scope limits (by design):** in-sample selection only; no OOS record or
   claim; first-benchmark gross buy-and-hold convention; single-run optimize
   path only (sweeps warn and keep existing artifacts); no cost or benchmark
   assumption beyond the run's configured costs and the existing first-
   benchmark convention.
4. **Worktree diff is uncommitted.** Files modified/added:
   `skills/quantitative-backtesting/scripts/walk_forward.py`,
   `skills/quantitative-backtesting/tests/test_optimize_per_combo_regime_conditioned_falsification.py`,
   `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION_V2.md`,
   `FALSIFICATION_CHAIN_FINAL_REPORT.md` (append), and this handoff. Commit
   only if explicitly authorized.
5. Prior §8.3 intermediate stale lines and §8.5 funding-rate/crypto items
   remain as previously recorded; do not re-open without their own
   pre-registration.

## Approaches already failed / do not repeat

- Do not re-add or duplicate a CPCV list test; it exists and is green.
- Do not claim any `SUPPORTED` here is out-of-sample evidence; the path has
  no OOS split. The report must stay labelled `in_sample_parameter_selection`.
- Do not silently ignore the new flag in sweep mode; it prints a warning and
  preserves the sweep artifacts. If a future task wants sweeps covered, that
  needs its own pre-registration and a separate sweep-level record.
- Do not "fix" the stale §8.3 intermediate lines without first verifying the
  authoritative last bullet (prior handoff warning); the risk is editing
  superseded text into a false claim.
- Do not re-run the cost sweep or capacity glob; both are pinned/green.
- Do not re-open resolution-floor, held-out, §8.5 funding-rate, or V65.
- The initial CLI probe without `--benchmark` producing explicit
  "no first-benchmark return series available" entries is expected
  missing-prerequisite behavior, not a failure; do not "fix" it by defaulting
  to a synthetic benchmark.

## One precise next task

Re-run the full quant gate serially after this additive diff and record the
result:

1. Run per-file with timeouts (avoid the monolithic `pytest ... -n 4`
   xdist deadlock, which hung for ~15 min in the prior gate):
   `python3 -m pytest skills/quantitative-backtesting/tests/ -p no:cacheprovider -q`
   one file at a time, with longer budgets for the five known slow files
   (`test_examples_coverage.py`, `test_falsifiable_hypothesis_example.py`,
   `test_resolution_vs_sample_size.py`, `test_walk_forward.py`,
   `test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py`).
2. Record exact totals (files/tests/failures/skips) and any failure. If green,
   optionally append one dated line to `FALSIFICATION_CHAIN_FINAL_REPORT.md`
   §8.4 noting the full gate after this diff. If a failure appears, inspect
   whether it is caused by this diff before changing anything; do not modify
   code to silence a failure.
3. Restore any timestamp-only artifact drift post-run (expected
   environmental, not a code defect) and leave the intended diff uncommitted
   unless commit is explicitly authorized.

Constraints preserved: offline/committed fixtures only; no live network;
`QUANT_ALLOW_HELDOUT` unset; no V65; no validation weakened; no
`panel_warmup` flip; no threshold/pin/fixture/CLI-default changes (the new
flag is opt-in with default `False`; existing defaults unchanged); no
commits unless explicitly asked; keep the tree limited to the intended files.