Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 250 — §8.4 regime-conditioned falsification, CPCV slice)

- **Executed the task assigned in session 249's handoff** (extend `regime_conditioned_falsification` wiring to `cpcv_analysis`; do not author V65). Definitions unchanged from `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION.md` §2 (causal trend regimes, `min_period_length=21`, won iff strategy Sharpe strictly > benchmark Sharpe in-regime, `SUPPORTED` iff >= 2 won **and** >= 2 evaluable). Addendum §5 added to that pre-registration recording this extension.
- **Production code:** `cpcv_analysis` only now records `summary["regime_conditioned_falsification"]` from the pooled fold-union `oos_returns` vs first-asset buy-and-hold (`_regime_panel_data(data)` → `close.pct_change()`), labels from `detect_trend_regime(RegimeConfig())`, wrapped try/except → `None`, inserted after the final `regime_robustness` block in `cpcv_analysis` (mirroring the WF block). Measurement only: no paired/common-window/DSR number, pin, fixture, or CLI default changed. (Note: `cpcv_analysis` has an earlier duplicate regime block ~line 5531 that still overwrites `regime_analysis`/`regime_robustness` at ~5845 in pre-250 numbering; the new key is written once, after the second block — do not wire it after the first.)
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 gained the session-250 CPCV slice note (`CPCV/OOS wiring remains future work` → OOS-validation only).
- **Tests:** `test_cpcv_summary_records_regime_conditioned_falsification` added to `skills/quantitative-backtesting/tests/test_regime_conditioned_falsification.py` (now 8 tests): trending synthetic (900 bars, seed 3, same `_make_trendy`), `cpcv_analysis(n_splits=5, test_size=0.5)`, asserts pooled OOS is a strict sub-record of the panel, monotonic, no duplicate dates; all 3 regimes evaluable; per-regime n/Sharpe recomputed independently on the aligned intersection; frictionless always-long == buy-hold per regime → 0 won → NOT SUPPORTED.

## Verified (actually run)

- Probe first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`, Python 3.14.4; probe outside repo at `/home/runner/work/_temp/kilo-tmp/kilo/probe_250_cpcv_regime_fals.py`): pre-wiring CPCV summary had `regime_analysis`/`regime_robustness` but no `regime_conditioned_falsification`. Trending synthetic, `n_splits=5, test_size=0.5`: pooled OOS 440 bars, monotonic, 0 duplicate index dates, non-contiguous fold windows; aligned counts bear 170 / bull 78 / sideways 87 / unknown 105 — all evaluable; strategy Sharpe == benchmark Sharpe exactly per regime at both zero and default costs → 0 won, NOT SUPPORTED. Variants probed: `n_splits=10,test_size=0.5` (430 bars, all evaluable) and `n_splits=5,test_size=1.0` (890 bars, all evaluable) behaved the same. Post-wiring probe re-run: key present, verdict/counts unchanged.
- `test_regime_conditioned_falsification.py` alone: **8 passed**. Focused set (`test_regime_conditioned_falsification` + `test_regime_concentration_diagnostic` + `test_walk_forward_benchmark_common_window` + `test_cpcv_records_regime_analysis` + `test_walk_forward_records_regime_robustness`): **49 passed**. `test_regime_detection.py`: **45 passed**. `test_cpcv.py`: **30 passed** (separate run, longer timeout — a combined `test_regime_detection + test_cpcv` invocation exceeded the 120s shell timeout with no failures shown; do not read that as a test failure). After doc edits, guards (`test_anti_vacuous_collection_guard` + `test_falsification_chain_inventory_regression` + `test_final_report_resolution_table_regression` + the falsification file): **18 passed**. `QUANT_ALLOW_HELDOUT` unset (checked).

## Approaches tried / failed — do not repeat

- (This session) **Combined `test_regime_detection.py + test_cpcv.py` in one 120s call:** timed out with no output and no failure evidence. Run CPCV-heavy suites separately with a longer timeout instead of re-running the combined invocation.
- (Sessions 242–249, carried forward) Always recompute per-regime counts on the aligned intersection the function uses, never full-length benchmark/labels; do not describe aggregate paired != common as boundary asymmetry; do not assert common-window start == intended first bar; OOS list surfaces live only on `summary`; do not hardcode a split bar as a list-pin value.
- Do not cite `regime_concentration_diagnostic` or `regime_robustness.py` as regime-conditioned *falsification*: neither compares pooled CPCV/WF OOS returns to a benchmark within regimes with a verdict.

## What remains unresolved

- §8.4 out-of-sample-validation wiring of `regime_conditioned_falsification` (the pure function is path-agnostic; WF and CPCV slices are the verified templates). Monte Carlo paths were not in scope.
- §8.3: validation of the capacity model against a known liquidity event, and regime-dependent participation caps — both remain future work (distinct from existing regime impact coefficients).
- §8.5: borrow-cost realism audit detail and the crypto funding-rate limitation (Yahoo spot lacks funding rates) remain open.
- Full single-invocation quant gate still cannot complete in-session (~60+ min); chunked per-file evidence stands as the substitute.

## One precise next task

Extend `regime_conditioned_falsification` wiring to `out_of_sample_validation` (final §8.4 slice): probe first (outside repo) which return series that path actually records on its summary (candidate: the `test_returns` fed to `add_regime_analysis_to_results` at the regime block in `out_of_sample_validation`, currently ~line 8551 post-250 numbering, with `regime_robustness` immediately after at ~8568) and confirm surfaces/alignment on synthetic data only — do not run any real held-out evaluation and keep `QUANT_ALLOW_HELDOUT` unset. Then wire measurement-only (try/except → `None`, mirroring the WF block at `walk_forward.py` ~line 1733 and the CPCV block after its final `regime_robustness`), and pin with a trending-synthetic test mirroring `test_cpcv_summary_records_regime_conditioned_falsification` (independent recomputation on the aligned intersection; no hardcoded counts). Do not author V65; real data only for evaluations; do not weaken validation or change any CLI default.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; tally stays 64/64; cell floors, thresholds, pins and fixtures unchanged.
