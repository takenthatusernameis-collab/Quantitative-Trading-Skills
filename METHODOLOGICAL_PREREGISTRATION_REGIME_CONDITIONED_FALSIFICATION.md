# Methodological Pre-Registration — Regime-Conditioned Falsification (§8.4, bounded slice)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-13
**Parent Handoff:** `HANDOFF_SESSION_248.md`; `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4.
**Implements:** final report §8.4 — extend walk-forward to report falsification criteria conditional on market regime.

---

## 0. Why this is distinct, and what already exists

Chain tally stays 64/64 NOT SUPPORTED (V1–V64); no V65 is authored and no
held-out evaluation is run (`QUANT_ALLOW_HELDOUT` stays unset). This is a
methodological refinement, not an evaluation.

Existing, verified pieces this slice builds on (not re-derived):

- `walk_forward_analysis` summaries already carry `regime_analysis`
  (per-regime strategy metrics via `regime_performance_summary`) and
  `regime_robustness` (a concentration *classification* via
  `regime_concentration_diagnostic`: robust/moderate/fragile). Neither
  compares the strategy to a benchmark *within* a regime, and neither
  issues a falsification verdict.
- `scripts/regime_robustness.py` does issue a per-regime benchmark-relative
  verdict (>= 2 of 3 regimes won), but only for the hard-coded SMA-crossover
  signal on single-asset per-bar returns — not on pooled walk-forward
  out-of-sample returns for an arbitrary strategy.

**Gap:** walk-forward has no regime-conditioned *falsification* report:
per-regime strategy-vs-benchmark comparison on the pooled OOS record with a
pre-registered pass/fail criterion. That is the §8.4 deliverable.

## 1. Chosen direction (smallest verifiable slice)

1. A pure function `regime_conditioned_falsification` in
   `scripts/regime_detection.py` (next to `regime_concentration_diagnostic`),
   taking aligned strategy returns, benchmark returns, and regime labels.
2. Wiring in `walk_forward_analysis` only: `summary["regime_conditioned_falsification"]`,
   computed from the pooled `oos_returns` against buy-and-hold benchmark
   returns on the realized index, regimes from `detect_trend_regime` on the
   first panel asset's close (the same first-asset convention as
   `add_regime_analysis_to_results`). Measurement only: wrapped like the
   neighbouring regime blocks; on any failure the key is `None` and no
   existing number moves.

Out of scope for this slice (recorded, not silently dropped):

- CPCV / out-of-sample-validation wiring (§8.4 names walk-forward; extend
  only after the WF slice is verified) and the Monte Carlo wiring — all
  four paths are now wired (addenda §5–§7); recorded here as the original
  slice boundary.
- Regime-dependent participation caps (§8.3) and the crypto funding-rate
  limitation (§8.5) remain future work.

## 2. Locked definitions (fixed before implementation)

- **Regimes:** point-in-time trend labels bull/bear/sideways from
  `detect_trend_regime` (`RegimeConfig` defaults: MA 50/200, threshold 0.02);
  `unknown` labels are excluded from evaluation, matching
  `compute_regime_performance`.
- **Per-regime metrics:** `compute_regime_performance` with
  `min_period_length=21` (the framework's existing minimum, as in
  `regime_robustness.py` `DEFAULT_MIN_REGIME_PERIODS`), identical
  annualization inference for strategy and benchmark.
- **Regime won:** strategy `sharpe_ratio` strictly greater than benchmark
  `sharpe_ratio` in that regime, both regimes evaluable (>= 21 obs).
- **Verdict:** `SUPPORTED` iff regimes won >= 2 **and** regimes evaluated
  >= 2 (a verdict may not rest on a single evaluated regime); else
  `NOT SUPPORTED`. If fewer than 2 regimes are evaluable the verdict is
  still `NOT SUPPORTED` with `n_regimes_evaluated` recorded — insufficient
  evidence never passes. (Stricter than `regime_robustness.py`, which
  requires only won >= 2; here evaluated >= 2 is added because regime
  labels on pooled OOS windows can collapse to one regime.)
- **Costs:** the diagnostic is applied to returns already net of the
  run's configured commission/slippage/impact/borrow/funding (the pooled
  `oos_returns`); the benchmark leg is gross buy-and-hold, the framework's
  existing convention in `regime_robustness.py`. No new cost assumption is
  introduced by this slice.
- **No number moves:** the key is additive; `regime_analysis`,
  `regime_robustness`, all paired/common-window benchmark numbers, and
  every CLI default are unchanged.

## 3. Falsification criteria for this slice itself

The slice is falsified (must not ship as-is) if any of:

1. The pure function disagrees with a hand-computed closed-form case
   (constant-return regimes where Sharpe signs are known a priori).
2. The walk-forward wiring changes any pre-existing summary value
   (verified by running the pre-existing focused suites).
3. The wiring asserts on a surface the walk-forward list/single paths do
   not populate (surfaces are probed before pinning, per session-248
   practice).

No profitability claim is made for any strategy; a `SUPPORTED` here means
only "beats buy-and-hold Sharpe in >= 2 evaluable regimes on this record".

## 4. Verification plan

- Probe first (outside repo): build a small synthetic panel, run
  `walk_forward_analysis`, record summary surfaces and the regimes the
  pooled record actually contains.
- Tests: `tests/test_regime_conditioned_falsification.py` — closed-form
  synthetic cases for the pure function (all-won, one-won, insufficient,
  unknown-excluded, misaligned inputs) plus one walk-forward wiring pin.
- Run the focused file, `test_regime_concentration_diagnostic.py`,
  `test_walk_forward_benchmark_common_window.py`, and the three guard
  suites (`test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`).

## 5. Addendum — CPCV slice (session 250, 2026-12-13)

The CPCV wiring listed as out of scope in §1 was extended after the
walk-forward slice was verified, under the *same* locked definitions in
§2 (no re-tuning): `cpcv_analysis` records
`summary["regime_conditioned_falsification"]` from the pooled fold-union
`oos_returns` (non-contiguous test windows, aligned on intersection)
against first-asset buy-and-hold with causal `detect_trend_regime`
labels, `try/except` → `None`, measurement only. Probed before wiring
(synthetic trending panel, `n_splits=5`, `test_size=0.5`): pooled OOS
440 bars, monotonic, no duplicate dates, all three regimes evaluable
(bull 78 / bear 170 / sideways 87 after alignment); frictionless
always-long matched buy-and-hold Sharpe exactly per regime. Pinned by
`test_cpcv_summary_records_regime_conditioned_falsification`. No
held-out evaluation was run; `QUANT_ALLOW_HELDOUT` stayed unset;
out-of-sample-validation wiring remains future work.

## 6. Addendum — out-of-sample-validation slice (session 251, 2026-12-13)

The out-of-sample-validation wiring listed above was extended under the
*same* locked definitions in §2 (no re-tuning):
`out_of_sample_validation` records
`summary["regime_conditioned_falsification"]` from the held-out test
record `test_returns` (the same series fed to
`add_regime_analysis_to_results` in that path's regime block) against
first-asset buy-and-hold with causal `detect_trend_regime` labels,
`try/except` → `None`, inserted after that path's `regime_robustness`
block, measurement only. Probed before wiring on synthetic data only
(no real held-out evaluation; `QUANT_ALLOW_HELDOUT` unset): pre-wiring
summary had `regime_analysis`/`regime_robustness` but no
`regime_conditioned_falsification`; the default 0.6/0.2/0.2 split's
`test_returns` is a strict sub-record of the panel (178 of 900 bars,
execution warmup), monotonic, no duplicate dates, with 2 evaluable
regimes after alignment (bear 108 / sideways 70) — a held-out test
window need not contain all three regimes, so the pin asserts
>= 2 evaluable with independent recomputation rather than a hardcoded
regime set. Frictionless always-long matched buy-and-hold exactly on
the aligned intersection (0 won → NOT SUPPORTED); the pin runs at zero
commission/slippage. Pinned by
`test_out_of_sample_summary_records_regime_conditioned_falsification`.
Monte Carlo paths were not in scope. No existing number, pin, fixture,
or CLI default changed; chain tally stays 64/64 NOT SUPPORTED, no V65.

## 7. Addendum — Monte Carlo slice (session 252, 2026-12-13)

The two Monte Carlo blocks that record regime analysis
(`_monte_carlo_sweep_coefficient` and the `run_monte_carlo` single-run
body, in `scripts/walk_forward.py`) were extended under the *same*
locked definitions in §2 (no re-tuning): each records
`summary["regime_conditioned_falsification"]` from the base returns
record (the `returns` series fed to
`add_regime_analysis_to_results` / `monte_carlo_simulation(base_returns=returns)`)
against first-asset buy-and-hold with causal `detect_trend_regime`
labels, `try/except` → `None`, inserted after each block's
`regime_robustness` block. Probed before wiring on synthetic data only
(no real Monte Carlo evaluation; `QUANT_ALLOW_HELDOUT` unset): pre-wiring
the Monte Carlo summaries had `regime_analysis`/`regime_robustness`
but no `regime_conditioned_falsification`; the captured wiring series
was the base returns (a sub-record of the first-asset buy-and-hold,
execution warmup dropped 2 of 900 bars), benchmark == first-asset
buy-and-hold (`close.pct_change()`), regimes == causal trend labels;
frictionless always-long matched buy-and-hold on the aligned
intersection (0 won → NOT SUPPORTED), 3 evaluable regimes. Pinned by
the two Monte Carlo wiring tests in
`tests/test_regime_conditioned_falsification.py` (independent
recomputation on the aligned intersection; >= 2 evaluable asserted,
no hardcoded counts). No existing number, pin, fixture, or CLI default
changed; chain tally stays 64/64 NOT SUPPORTED, no V65.
