Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 252 — §8.4 regime-conditioned falsification, Monte Carlo slice)

- **Executed the task assigned in session 251's handoff** (extend
  `regime_conditioned_falsification` wiring to the two Monte Carlo blocks;
  do not author V65). Definitions unchanged from
  `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION.md` §2
  (causal trend regimes, `min_period_length=21`, won iff strategy Sharpe
  strictly > benchmark Sharpe in-regime, `SUPPORTED` iff >= 2 won **and**
  >= 2 evaluable). Addendum §7 added to that pre-registration recording
  this extension.
- **Production code:** `walk_forward.py` only. In `_monte_carlo_sweep_coefficient`
  (after the `regime_robustness` block) and in the `run_monte_carlo` single-run
  body (after its `regime_robustness` block), `summary["regime_conditioned_falsification"]`
  is now recorded from the base returns record (`returns`, the series fed to
  `add_regime_analysis_to_results` / `monte_carlo_simulation(base_returns=returns)`)
  against first-asset buy-and-hold (`_regime_close.pct_change()`), regimes from
  `detect_trend_regime` on the first panel asset's close (same first-asset
  convention as the neighbouring blocks). Wrapped in try/except → `None`,
  mirroring the WF/CPCV/OOS blocks. Measurement only: no paired/common-window/
  DSR number, pin, fixture, or CLI default changed.
- **Docs:** `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION.md`
  gained addendum §7; `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 now records
  that the §8.4 wiring completes across walk-forward, CPCV,
  out-of-sample-validation and Monte Carlo paths.
- **Tests:** two wiring pins added to
  `skills/quantitative-backtesting/tests/test_regime_conditioned_falsification.py`
  (now 11 tests): `test_run_monte_carlo_summary_records_regime_conditioned_falsification`
  (run_monte_carlo on synthetic data with mocked loader, artifact JSON read;
  captured wiring series asserted: strategy = base returns sub-record of
  first-asset buy-and-hold, benchmark == first-asset buy-and-hold,
  regimes == causal trend labels) and
  `test_monte_carlo_sweep_helper_records_regime_conditioned_falsification`
  (function-level `_monte_carlo_sweep_coefficient` call, same series
  assertions).

## Verified (actually run)

- Probe first (venv, Python 3.14.4; probe outside repo at
  `/home/runner/work/_temp/kilo-tmp/kilo/probe_252_mc_regime_fals.py` and
  `probe_252b_mc_series.py`): pre-wiring the Monte Carlo summaries had
  `regime_analysis`/`regime_robustness` but no
  `regime_conditioned_falsification`. Post-wiring the captured wiring
  series was the base returns (898 of 900 bars; execution warmup dropped
  2), benchmark == first-asset buy-and-hold (900 bars), regimes == causal
  trend labels (bear/bull/sideways/unknown); 3 evaluable regimes,
  0 won → NOT SUPPORTED.
- `tests/test_regime_conditioned_falsification.py`: **11 passed** (9
  pre-existing + 2 new).
- Focused set: `test_regime_concentration_diagnostic.py` +
  `test_walk_forward_records_regime_robustness.py` +
  `test_monte_carlo_records_regime_robustness.py` +
  `test_walk_forward_benchmark_common_window.py` +
  `test_anti_vacuous_collection_guard.py` +
  `test_falsification_chain_inventory_regression.py` +
  `test_final_report_resolution_table_regression.py`:
  **51 passed** (12 + 39).
- `test_regime_detection.py` + `test_cpcv_records_regime_analysis.py` +
  `test_out_of_sample_records_regime_analysis.py`: **48 passed**.
- `tests/test_monte_carlo.py`: **28 passed**.
- `git diff --check` clean; changed files compile.
- `QUANT_ALLOW_HELDOUT` unset (checked).

## Approaches tried / failed — do not repeat

- (Sessions 242–251, carried forward) Build benchmark series on the panel
  index explicitly; do not hardcode split bars; do not describe
  realized vs helper window-length differences as boundary asymmetry;
  do not combine CPCV-heavy suites in one 120s call.
- (This session) Do not surface the sweep helper's `regime_conditioned_falsification`
  in the sweep row: like `regime_analysis`/`regime_robustness`, it lives on
  `mc_results["summary"]` only; pin the sweep helper at the function level
  via captured wiring arguments.

## What remains unresolved

- §8.3: capacity model validation against a known liquidity event, and
  regime-dependent participation caps — both remain future work.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Monte Carlo paths now wired; the Monte Carlo sweep artifacts
  (impact/borrow/funding/commission/latency sweeps) do not carry the
  regime-conditioned falsification key, consistent with the existing
  regime keys on those rows.

## One precise next task

Select one bounded methodological refinement from
`FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 (capacity validation against
a known liquidity event, or regime-dependent participation caps) or §8.5
(borrow-cost realism audit detail), write a pre-registration for it
(hypothesis + falsification criteria + data/provenance + cost
assumptions), and implement the smallest verifiable slice. Do not author
V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations;
do not weaken validation or change any CLI default; all existing
regression guards must continue to pass.
