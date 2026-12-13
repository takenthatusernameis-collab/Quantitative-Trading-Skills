Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 249 — §8.4 regime-conditioned falsification, walk-forward slice)

- **Executed the task assigned in session 248's handoff** (choose one bounded methodological refinement from §8.3/§8.4/§8.5, pre-register it, implement the smallest verifiable slice; do not author V65). Chosen: **§8.4**.
- **Pre-registration:** `METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION.md` (root). Locked before implementation: trend regimes via causal `detect_trend_regime`, `min_period_length=21`, regime won iff strategy Sharpe strictly > benchmark Sharpe in-regime; verdict `SUPPORTED` iff >= 2 won **and** >= 2 evaluable (insufficient evidence never passes — deliberately stricter than `regime_robustness.py`, which has no evaluated-count guard); measurement only, no existing number moves.
- **Production code:**
  - `regime_conditioned_falsification(strategy_returns, benchmark_returns, regimes, min_regime_length=21, min_regimes_won=2)` added to `skills/quantitative-backtesting/scripts/regime_detection.py` (after `regime_concentration_diagnostic`). Aligns on the intersection of the three series, excludes `unknown`, per-regime detail via `compute_regime_performance`; `None`/empty inputs return NOT SUPPORTED with zeros.
  - `walk_forward_analysis` (only) now records `summary["regime_conditioned_falsification"]` from the pooled `oos_returns` vs buy-and-hold (`close.pct_change()`) on the first panel asset (same first-asset convention as `add_regime_analysis_to_results`), wrapped try/except → `None` on failure, mirroring the neighbouring `regime_robustness` block. Import line extended with `detect_trend_regime`, `regime_conditioned_falsification`. No paired/common-window/DSR number, pin, fixture, or CLI default changed.
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 gained the session-249 slice note.
- **Tests:** new `skills/quantitative-backtesting/tests/test_regime_conditioned_falsification.py` (7 tests): closed-form synthetic pure-function cases (2-won SUPPORTED, 1-won NOT SUPPORTED, single-evaluable guard, `unknown` excluded, misaligned-input intersection counts, None/empty) plus a walk-forward wiring pin on a trending synthetic (all 3 regimes evaluable; frictionless always-long == buy-hold per regime → 0 won → NOT SUPPORTED; per-regime n/Sharpe recomputed independently from the pooled record).

## Verified (actually run)

- Independent probe first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`, Python 3.14.4; probe outside repo at `/home/runner/work/_temp/kilo-tmp/kilo/probe_249_regime_fals.py`): WF summary had `regime_analysis`/`regime_robustness` but no benchmark-relative per-regime verdict; random-walk synthetic pooled OOS had only bull/sideways, trending synthetic (900 bars, +0.2%/−0.2%/0 blocks) had bear 307 / bull 106 / sideways 102 — all evaluable. Post-wiring probe: verdict NOT SUPPORTED, won 0/3, strategy Sharpe == benchmark Sharpe per regime (frictionless always-long).
- `test_regime_conditioned_falsification.py` + `test_regime_concentration_diagnostic.py` + `test_walk_forward_benchmark_common_window.py` + 3 guards: **55 passed**. Broader `test_regime_detection.py` + `test_walk_forward_records_regime_robustness.py` + `test_regime_robustness_sma_crossover_real_aapl.py`: **51 passed**. After the §8.4 report edit, final-report + inventory guards re-run: **6 passed**. `QUANT_ALLOW_HELDOUT` unset (checked). `git diff --check` clean.

## Approaches tried / failed — do not repeat

- (This session) **Unaligned recomputation in the first wiring-test draft:** recomputing per-regime counts from full-length benchmark/labels (not the OOS intersection) mismatched (307 vs 421). Always recompute on the aligned intersection the function uses.
- (Sessions 242–248, carried forward) Do not describe aggregate paired != common as boundary asymmetry; do not assert common-window start == intended first bar; OOS list surfaces live only on `summary`; do not hardcode the OOS split bar 421 as a list-pin value.
- Do not cite `regime_concentration_diagnostic` (`regime_robustness` classification) as regime-conditioned *falsification*: it has no benchmark leg and no verdict. Likewise `regime_robustness.py` covers only hard-coded SMA per-bar returns, not pooled WF OOS returns.

## What remains unresolved

- §8.4 CPCV and out-of-sample-validation wiring of `regime_conditioned_falsification` (the pure function is path-agnostic; each path needs its own probe of surfaces/alignment first). WF slice is the verified template.
- §8.3: validation of the capacity model against a known liquidity event, and regime-dependent participation caps — both remain future work (distinct from existing regime impact coefficients).
- §8.5: borrow-cost realism audit detail and the crypto funding-rate limitation (Yahoo spot lacks funding rates) remain open.
- Full single-invocation quant gate still cannot complete in-session (~60+ min); chunked per-file evidence stands as the substitute.

## One precise next task

Extend `regime_conditioned_falsification` wiring to `cpcv_analysis` (next §8.4 slice): probe first (outside repo) which surfaces CPCV populates (`summary["regime_conditioned_falsification"]` from pooled fold `oos_returns` vs first-asset buy-and-hold, labels from `detect_trend_regime`), confirm alignment on the non-contiguous fold union, then wire measurement-only (try/except → `None`, mirroring the WF block at `walk_forward.py` ~line 1728) and pin with a trending-synthetic test mirroring `test_walk_forward_summary_records_regime_conditioned_falsification`. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; do not weaken validation or change any CLI default.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; tally stays 64/64; cell floors, thresholds, pins and fixtures unchanged.
