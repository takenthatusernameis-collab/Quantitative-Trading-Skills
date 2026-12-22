# Methodological Pre-Registration — Regime-Conditioned Falsification (§8.4), parameter-optimization per-combo addendum (V2)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-22
**Parent Handoff:** `HANDOFF_SESSION_338.md` (next-task item 1);
`FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4;
`METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_FALSIFICATION.md` (V1, 2026-12-13).
**Implements:** final report §8.4 — extend the regime-conditioned falsification
measurement to `run_parameter_optimization` per-combo results.

---

## 0. Scope correction before measurement (read first)

The §8.4 text and the parent handoff describe the measurement as a comparison
against a "pooled OOS verdict for the same combo". **`parameter_optimization`
has no out-of-sample record.** Its docstring describes `n_splits` as
"Number of train/test splits", but the function does not use `n_splits`: it
prices every grid combination on the whole input `data`, ranks by in-sample
Sharpe, and returns the sorted list. The existing `regime_report` disclosure
is explicitly labelled `scope: "in_sample_parameter_selection"` and states it
is descriptive, not out-of-sample evidence.

Therefore the comparison baseline for this addendum is the **top-ranked
combination's existing in-sample `regime_report`** (already written to
`parameter_optimization_regime.json` by the optimize path), not a pooled OOS
verdict. The new per-combo measurement is **in-sample, descriptive, and
measurement-only**. It does not create out-of-sample evidence, and no
`SUPPORTED` result from it may be reported as OOS validity.

This is a scope correction driven by inspection, not a wording change: the
handoff's hypothesis as written is not testable in this path because the
pooled OOS record does not exist here.

## 1. Hypothesis

- **H1 (per-combo heterogeneity):** across the evaluated grid, the
  regime-conditioned verdict is not constant — at least one combination is
  `SUPPORTED` and at least one is `NOT SUPPORTED` on the same data, so the
  top-ranked combination's support is not a property of the whole grid.
- **H2 (top-ranked disclosure sufficiency):** the top-ranked combination's
  per-combo support is reported alongside its existing in-sample
  `regime_report`, and the per-combo record makes clear that support is a
  property of each in-sample fit, not of the selected parameter set's
  out-of-sample validity.

H1 is a measurement observation, not a profitability claim. H2 is a
disclosure/scope claim. Neither asserts that any selected parameter set is
profitable or robust out of sample.

## 2. Locked definitions (fixed before implementation)

- **Function:** reuse `regime_conditioned_falsification` from
  `scripts/regime_detection.py` unchanged. Locked V1 definitions apply:
  regimes from causal `detect_trend_regime` (MA 50/200, threshold 0.02);
  `unknown` excluded; per-regime `compute_regime_performance` with
  `min_regime_length=21`; regime won iff strategy Sharpe strictly exceeds
  benchmark Sharpe; verdict `SUPPORTED` iff won >= 2 **and** evaluated >= 2,
  else `NOT SUPPORTED` (insufficient evidence never passes).
- **Per-combo inputs:** each combination's full-sample strategy returns
  (`returns` already computed and used for ranking) and the run's benchmark
  returns. For a single benchmark or a list, use the first benchmark's close
  (gross buy-and-hold, or total-return series when `total_return_benchmark`
  is set), consistent with the existing per-combo `benchmark_metrics[0]`
  convention. This is the first-benchmark convention, not a new benchmark.
- **Regime series:** causal `detect_trend_regime` on the first asset's close
  (the same first-asset convention used by `add_regime_analysis_to_results`
  and the existing `regime_report`), computed once before the combo loop.
- **Costs:** none introduced. The strategy leg is the run's returns already
  net of its configured commission/slippage/impact/borrow/funding; the
  benchmark leg is gross buy-and-hold, the framework's existing convention.
  A measurement-only slice does not change any cost assumption.
- **No number moves:** the measurement is written to a **separate report
  record** (or, at library level, to an optional report dict passed by the
  caller). The ranked list, selected parameters, and every existing result
  key are untouched. With the report disabled (default), no per-combo key is
  added to any result and no new file is written.
- **Opt-in:** a new `optimize` CLI flag enables the measurement; it is
  default-off. Sweep paths (`--impact-coefficients`, `--borrow-costs`,
  `--funding-costs`, commission/slippage/latency/fill-rate sweeps) keep
  their existing artifacts and do not receive this key; the flag applies to
  the single-run optimize path only. This is recorded, not silently dropped.

## 3. Falsification criteria for this slice itself

The slice must not ship as-is if any of the following holds:

1. **Default parity fails:** with the report disabled (library default and
   CLI default), the per-combo result list and the ranking artifact are
   unchanged (same values and no new per-combo keys), and the new artifact
   is not written.
2. **The key is not independently recomputable:** when a benchmark and a
   causal regime series are available, at least the evaluated combinations'
   entries must recompute from the parameters, data, costs, and the locked
   primitives, matching the stored verdict and per-regime Sharpe/n-observation
   values.
3. **Any ranking number, selected parameter, or locked result changes:**
   the measurement is additive to a separate record only; the ranking list
   stays a plain ranked list.
4. **An OOS claim is made:** the report must carry an explicit
   `in_sample_parameter_selection` scope and a message stating it is not
   out-of-sample evidence. If any consumer path labels it OOS, the slice
   fails.
5. **A new cost or benchmark assumption is introduced:** the measurement must
   reuse the run's costs and the first-benchmark gross buy-and-hold
   convention; a different benchmark leg or a cost adjustment fails the pin.
6. **The slice depends on missing prerequisites silently:** with no benchmark
   or no usable regime series, the record must state that explicitly
   (per-combo `None` plus an error/scope note) rather than omit the key or
   crash. The slice is not a blocker for runs without a benchmark.

No profitability claim is made. `SUPPORTED` means only "beats buy-and-hold
Sharpe in >= 2 evaluable regimes on this in-sample combination record".

## 4. Data and provenance

- Committed fixtures only: `skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv`
  for the CLI wiring pin; synthetic in-memory data with explicit bull/bear/
  sideways blocks and volume for the library recomputation pin.
- Offline. No live network, no held-out data, no `QUANT_ALLOW_HELDOUT`.
- Deterministic seeds/grids; no parameter tuning or data snooping beyond the
  committed fixtures.

## 5. Verification plan

1. Probe first (outside the repo): confirm that per-combo `returns` and the
   first-benchmark series are in scope at the point of ranking, and that a
   causal first-asset regime series can be computed once without changing any
   result. Record the observation.
2. Library test on synthetic data with three regimes:
   - default parity: `regime_conditioned_falsification_report=None` vs
     supplied report produces identical result lists (values and keys), and
     the supplied report contains an entry for every evaluated combo;
   - independent recomputation: for each report entry, rebuild the combo's
     returns from `params` via the framework's signal/returns path, rebuild
     the benchmark and causal regime series, recompute the verdict and
     per-regime Sharpe/n-observation values, and compare to the stored entry;
   - scope labels: `scope == "in_sample_parameter_selection"` and the
     message contains "not out-of-sample evidence";
   - a benchmark-less run records an explicit unavailable/error state rather
     than crashing.
3. CLI wiring test on the committed fixture with a small grid:
   - `--regime-conditioned-falsification` exits 0 and writes the separate
     per-combo record;
   - the ranking artifact is still a plain list and is value-identical to a
     default run (same `--top-n`-eligible rows and keys);
   - a default run does not write the new record;
   - the record's scope/message are the in-sample labels and its entries
     recompute independently for every evaluated combo.
4. Run the focused guard file(s), the optimize CLI regression test
   (`test_optimize_cli_records_regime_analysis_in_artifact.py`), and the
   existing regime-conditioned falsification guard; confirm the optimize
   ranking test still passes and no existing pin/fixture/CLI default changes.
5. `git diff --check` clean; leave the worktree diff limited to the intended
   files. No commits unless explicitly authorized.

## 6. What this slice does not do

- It does not add out-of-sample evaluation, walk-forward splitting, or a
  pooled OOS record to `parameter_optimization`; that would be a different,
  larger change with its own pre-registration.
- It does not re-tune thresholds, pins, fixtures, or CLI defaults; it does
  not weaken validation; it does not touch `panel_warmup`, resolution-floor,
  held-out, or V65.
- It does not modify the sweep artifacts or the existing regime disclosure
  record.

## 7. Success criteria

The slice is complete when: the pre-registration exists before the change;
the library and CLI tests pass; default parity holds; every evaluated combo
in the opt-in record independently recomputes; the ranking artifact remains
a plain list with unchanged numbers; the existing optimize and
regime-conditioned falsification guards stay green; and the final report
§8.4 carries a dated append documenting the scope correction, the exact
measurement, the verification evidence, and the remaining limitations
(in-sample only, first-benchmark convention, single-run path only).