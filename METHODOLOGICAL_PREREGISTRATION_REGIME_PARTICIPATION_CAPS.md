# Methodological Pre-Registration — Regime-Dependent Participation Caps (§8.3, bounded slice)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-13
**Parent Handoff:** `HANDOFF_SESSION_252.md`; `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3.
**Implements:** §8.3 second bullet — regime-dependent participation rates
(known-liquidity-event validation remains future work).

---

## 0. Why this is distinct, and what already exists

Chain tally stays 64/64 NOT SUPPORTED (V1–V64); no V65 is authored and no
held-out evaluation is run (`QUANT_ALLOW_HELDOUT` stays unset). This is a
methodological refinement, not an evaluation.

Existing, verified pieces this slice builds on (not re-derived):

- A single flat participation cap already exists in
  `walk_forward.estimate_capacity`: when `max_participation_rate` is set,
  reported capacity is `min(impact_capacity, rate * binding ADV_notional)`
  (scaled by `n_assets` for panels), and the same flat cap is applied to
  every period of the `capacity_trend` series.
- Regime-*scaled impact coefficients* and regime *cost multipliers*
  already exist (`regime_impact_coefficients`,
  `regime_cost_multipliers`); per the final report §8.3 they are distinct
  from a participation cap: they scale a price, not a tradable quantity.
  No regime-dependent participation cap exists anywhere in `scripts/`.

**Gap:** the flat cap cannot express "trade at most 10% of ADV in calm
regimes but only 2% in stressed regimes", even though participation is a
quantity a desk actually controls per regime. That is the §8.3 deliverable.

## 1. Chosen direction (smallest verifiable slice)

1. A pure helper `regime_participation_rate_series` in `scripts/utils.py`,
   next to `regime_cost_multiplier_series`, mapping regime labels to
   per-period participation-cap rates. It detects no regimes itself;
   callers pass causal labels.
2. An opt-in parameter `regime_participation_rates` on
   `estimate_capacity` (`scripts/walk_forward.py`) only, default `None`.
   When provided, per-period caps from the helper (regimes from the causal
   `detect_combined_regime` on the first-asset close, the same convention
   as `regime_impact_coefficients` in that function) replace the flat cap
   period-by-period; the point-in-time reading uses the last bar's regime
   rate. Measurement/capacity-reporting only: no return, cost, pin,
   fixture, or CLI default changes.

Out of scope for this slice (recorded, not silently dropped):

- Threading the parameter through `walk_forward_analysis` / CPCV /
  `run_backtest.py` CLI (extend only after this function-level slice is
  verified, following the §8.4 staging pattern).
- Validation against a known liquidity event (§8.3 first remaining
  bullet): no event dataset is committed; a synthetic ADV squeeze is not a
  liquidity-event validation and will not be described as one.
- Changing `max_participation_rate` position scaling inside the
  backtest loop (that governs fills per trade; this slice governs the
  reported capacity cap only).

## 2. Locked definitions (fixed before implementation)

- **Regimes:** point-in-time combined labels from `detect_combined_regime`
  (`RegimeConfig` defaults) on the first panel asset's close (single-asset:
  its own close), the convention `estimate_capacity` already uses for
  `regime_impact_coefficients`.
- **Per-period cap rate:** `regime_participation_rates[regime_t]` when the
  label is mapped; otherwise the flat `max_participation_rate` fallback
  when that is set; otherwise no cap that period (NaN in the helper
  series). If regime detection fails, fall back to the flat cap for every
  period — the same failure handling as `regime_impact_coefficients`.
- **Capacity application (identical shape to the existing flat cap):**
  - Point-in-time: `participation_capacity = rate_last * binding_adv_notional`
    (times `n_assets` for a panel), `estimated_capacity =
    min(impact_capacity, participation_capacity) / drag_denominator`,
    where `rate_last` is the last bar's per-period rate. When the last
    bar has no cap, `participation_capacity` is `None` and the impact
    capacity stands — exactly the current no-cap behaviour for that bar.
  - Trend: each period's capacity is capped by that period's
    `rate_t * binding_adv_t` (times `n_assets` for a panel) before the
    cost-drag division, mirroring the existing flat-cap trend code.
  - When `regime_participation_rates` is `None`, the flat-cap code path
    is taken unchanged and every published number is byte-identical.
- **Validation:** every mapped rate must be finite and > 0 (the same
  bounds as `max_participation_rate`); the flat fallback likewise.
  Invalid values raise `ValueError` before any regime detection.
- **Reporting keys (additive):** `regime_participation_rates` (dict copy
  or `None`), `effective_participation_rate` (the last-bar rate actually
  applied, or `None`). `participation_capacity` keeps its existing
  meaning (the last-bar participation cap in dollars) under whichever
  rate applied there.
- **Costs:** unchanged. Borrow/funding drag, impact model, and ADV
  window are exactly as before; this slice changes only which
  participation scalar multiplies binding ADV in a given period.

## 3. Falsification criteria for this slice itself

The slice is falsified (must not ship as-is) if any of:

1. The pure helper disagrees with a hand-computed closed-form case
   (mapped / unmapped-with-default / unmapped-without-default / empty /
   invalid inputs).
2. With `regime_participation_rates=None`, `estimate_capacity` output
   differs from the pre-change output on the same synthetic inputs
   (regression pins in `test_walk_forward.py` must pass unchanged).
3. The regime-aware point reading does not recompute independently as
   `min(impact_capacity, rate_last * adv_notional [* n_assets]) / drag`
   with `rate_last` derived from `detect_combined_regime` in the test.
4. A stricter stressed-regime rate does not weakly lower reported
   capacity relative to the flat rate on the same data (monotonicity).

No profitability claim is made for any strategy; this slice changes a
capacity *report*, not a return series.

## 4. Verification plan

- Probe first (outside repo): confirm `estimate_capacity` has no
  regime-participation parameter and capture its current output on a
  synthetic panel whose combined regimes are known from the detector.
- Tests: `tests/test_regime_participation_caps.py` — closed-form helper
  cases plus function-level pins (binding stressed rate, flat fallback
  for unmapped last regime, trend min-recomputation, invalid-rate
  rejection, `None`-default equivalence with the flat/no-cap paths).
- Run the new file, the capacity subsets of `test_walk_forward.py`
  (`-k estimate_capacity`), the run-backtest capacity guards, and the
  three guard suites (`test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`).

---

## 5. Addendum (session 254) — walk-forward threading slice

**Parent Handoff:** `HANDOFF_SESSION_253.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Already present (verified by probe, not re-implemented):**
  `walk_forward_analysis` already accepts `regime_participation_rates`
  (default `None`) and forwards it to both of its `estimate_capacity`
  calls (per-period and whole-sample summary). A probe on synthetic
  500-bar data confirmed the summary capacity binds at
  `0.0001 * ADV_notional` when the last regime is mapped at `0.0001`.
- **Gaps this slice closes:**
  1. Fail-fast validation in `walk_forward_analysis` entry (every mapped
     rate finite and > 0), mirroring `max_participation_rate`; today an
     invalid rate is only rejected later, inside `estimate_capacity`.
  2. `summary["regime_participation_rates"]` recorded next to
     `summary["max_participation_rate"]` (dict copy, or `None` when
     unset/empty — the same convention as `estimate_capacity`'s key).
  3. CLI: a JSON-string parser `_parse_regime_participation_rates`
     (non-object / non-numeric / non-finite / <= 0 values raise
     `ValueError`, mirroring `_parse_regime_cost_multipliers` with the
     participation bounds), a `--regime-participation-rates` flag on the
     **walk-forward subparser only** (not the common parser: CPCV /
     out-of-sample / optimize / Monte-Carlo do not consume it yet, and a
     common flag they silently ignore would be a methodological no-op),
     forwarding in `run_walk_forward` to `walk_forward_analysis`, the
     parsed mapping recorded in the persisted summary config next to
     `max_participation_rate`, and forwarding inside
     `_walk_forward_sweep_coefficient` (fallback: parse from CLI args,
     the same convention as `regime_cost_multipliers` there) so sweep
     points use the same caps as the single run.
- **Out of scope (recorded, not silently dropped):** threading through
  `cpcv_analysis`, `out_of_sample_validation`, `parameter_optimization`,
  `run_backtest.py`, or the Monte-Carlo paths; liquidity-event
  validation; backtest-loop position scaling (regime caps still affect
  the reported capacity only). No V65; `QUANT_ALLOW_HELDOUT` stays unset.
- **Falsification criteria for this slice:** (a) with a binding
  last-regime rate, the walk-forward summary capacity recomputes
  independently as `min(impact_capacity, rate_last * binding_ADV) /
  (1 + cost_drag * holding_period_years)` with `rate_last` from
  `detect_combined_regime` and ADV recomputed from raw volume/close in
  the test; (b) with the parameter unset (or explicitly `None`), every
  walk-forward capacity number (summary + per-period + trends) is
  unchanged and the summary key is `None`; (c) invalid rates are
  rejected fail-fast. Measurement only: no return, cost, pin, fixture,
  or CLI default changes.

---

## 6. Addendum (session 255) — CPCV threading slice

**Parent Handoff:** `HANDOFF_SESSION_254.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** unlike the walk-forward
  slice (§5, where the core forwarding already existed),
  `cpcv_analysis` has no `regime_participation_rates` parameter at all.
  Passing it today is silently swallowed by `**kwargs`: a synthetic
  500-bar probe with a binding last-regime rate (`bull_low: 0.0001`,
  impact coefficient 0.5) left the summary capacity at the uncapped
  impact value, produced no `summary["regime_participation_rates"]`
  key, and left every fold's `participation_capacity` at `None`. The
  `_cpcv_sweep_coefficient` helper likewise has no such parameter, and
  `--regime-participation-rates` is absent from both `cpcv --help` and
  `out-of-sample --help`. That silent-swallow is exactly the failure
  mode this slice removes; no part of the forwarding is pre-existing.
- **Gaps this slice closes (mirroring `max_participation_rate` in
  `cpcv_analysis` today, and session 254's walk-forward conventions):**
  1. Parameter `regime_participation_rates` (default `None`) placed
     next to `max_participation_rate` in `cpcv_analysis`, with the
     same fail-fast entry validation as `walk_forward_analysis`
     (dict of finite, > 0, non-bool, numeric rates).
  2. Forwarding to both CPCV `estimate_capacity` calls: the per-fold
     call on each fold's test window and the whole-sample summary
     call. (The book-based capacity path is untouched, as in §5.)
  3. `summary["regime_participation_rates"]` recorded next to
     `summary["max_participation_rate"]` (dict copy, or `None` when
     unset/empty).
  4. CLI: `--regime-participation-rates` added to the **cpcv subparser
     only** (not the common parser: out-of-sample / optimize /
     Monte-Carlo still do not consume it), parsed via the existing
     `_parse_regime_participation_rates`, forwarded by `run_cpcv` to
     both its single-run `cpcv_analysis` call and every
     `_cpcv_sweep_coefficient` call, and recorded in the persisted
     CPCV summary config next to `max_participation_rate`.
     `_cpcv_sweep_coefficient` gains the parameter with the
     args-fallback convention (parse from CLI args when the caller
     passes none), matching `_walk_forward_sweep_coefficient` (§5),
     so every CPCV sweep point applies the same caps as the single run.
- **Out of scope (recorded, not silently dropped):** threading through
  `out_of_sample_validation`, `parameter_optimization`, `run_backtest.py`,
  or the Monte-Carlo paths; liquidity-event validation; backtest-loop
  position scaling (regime caps still affect the reported capacity
  only). No V65; `QUANT_ALLOW_HELDOUT` stays unset.
- **Falsification criteria for this slice:** (a) with a binding
  last-regime rate, the CPCV summary capacity and each fold capacity
  recompute independently as `min(impact_capacity, rate_last *
  binding_ADV_notional) / (1 + cost_drag * holding_period_years)`,
  with `rate_last` from `detect_combined_regime` on that window's own
  close and ADV recomputed from raw volume/close in the test (a
  uniform mapping over the regimes present in the synthetic fixture
  makes every window's rate_last the same binding scalar, so each
  window is checkable in closed form); (b) with the parameter unset
  (or explicitly `None`), every CPCV capacity number (summary, per-fold,
  trends) is unchanged and the summary key is `None`; (c) invalid
  rates are rejected fail-fast. Measurement only: no return, cost, pin,
  fixture, or CLI default changes.

---

## 7. Addendum (session 256) — out-of-sample threading slice

**Parent Handoff:** `HANDOFF_SESSION_255.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** like CPCV in §6 (and unlike
  walk-forward in §5), `out_of_sample_validation` has no
  `regime_participation_rates` parameter at all. Passing it today is
  silently swallowed by `**kwargs`: a synthetic 600-bar probe
  (`probe_256.py`, uniform binding rate 0.0001 over every detector
  label, impact coefficient 0.5) left the summary, validation-window,
  and test-window capacities byte-identical to the uncapped run
  (summary 567539.61… in both), produced no
  `summary["regime_participation_rates"]` key, and left the test
  window's `capacity_detail["participation_capacity"]` at `None`.
  `--regime-participation-rates` is absent from both
  `out-of-sample --help` and `optimize --help`. That silent-swallow is
  exactly the failure mode this slice removes; no part of the
  forwarding is pre-existing in the OOS function itself (the inner
  `walk_forward_analysis` / `cpcv_analysis` selection calls already
  accept the parameter since sessions 254/255 — verified in the probe:
  the inner validation summary records `None` by default).
- **Gaps this slice closes (mirroring `max_participation_rate` in
  `out_of_sample_validation` today, and sessions 254/255 conventions):**
  1. Parameter `regime_participation_rates` (default `None`) placed
     next to `max_participation_rate` in `out_of_sample_validation`,
     with the same fail-fast entry validation as
     `walk_forward_analysis` / `cpcv_analysis` immediately after the
     existing `max_participation_rate` check (dict of finite, > 0,
     non-bool, numeric rates).
  2. Forwarding to: the internal parameter-selection calls
     (`walk_forward_analysis` and `cpcv_analysis` on the training
     split — both accept the parameter since sessions 254/255), the
     validation-window `estimate_capacity`, the test-window
     `estimate_capacity`, and the whole-sample summary
     `estimate_capacity`. **Not** forwarded into the
     `_calculate_strategy_returns` calls (validation and test):
     regime caps are reporting-only (they affect the capacity
     estimate, never returns/positions), as in every prior slice.
     Book-based capacity paths are likewise untouched.
  3. `summary["regime_participation_rates"]` recorded next to
     `summary["max_participation_rate"]` (dict copy, or `None` when
     unset/empty).
  4. CLI: `--regime-participation-rates` added to the
     **out-of-sample subparser only** (not the common parser:
     optimize / Monte-Carlo still do not consume it), parsed via the
     existing `_parse_regime_participation_rates` in
     `run_out_of_sample_validation`, forwarded at **every**
     `out_of_sample_validation(` call there — the single run and every
     sweep branch (impact / borrow / funding / latency-fill-rate /
     commission / slippage, all routed through
     `_oos_sweep_coefficient`, which gains the parameter with the
     args-fallback convention of `_cpcv_sweep_coefficient` /
     `_walk_forward_sweep_coefficient`, so a flag the sweeps silently
     ignore cannot recur) — and recorded in the persisted OOS summary
     config next to `max_participation_rate`. The walk-forward and
     CPCV flag help is updated from "Walk-forward and CPCV only" to
     name all three subcommands.
- **Out of scope (recorded, not silently dropped):** threading through
  `parameter_optimization`, `run_backtest.py`, or the Monte-Carlo
  paths; liquidity-event validation; backtest-loop position scaling
  (regime caps still affect the reported capacity only). No V65;
  `QUANT_ALLOW_HELDOUT` stays unset.
- **Falsification criteria for this slice:** (a) with a binding
  uniform last-regime rate, the summary `capacity`, `validation_capacity`
  (== `validation_performance["capacity"]`), and `test_capacity`
  (== `test_performance["capacity"]` / `capacity_detail`) recompute
  independently from the raw bars of each window as
  `min(impact_capacity, rate_last * binding_ADV_notional) /
  (1 + cost_drag * holding_period_years)`, with `rate_last` from
  `detect_combined_regime` on that window's own close (a uniform
  mapping over every detector label makes each window's rate_last the
  same binding scalar; leverage 2.0 / funding 0.03 pins the drag
  denominator, holding = 1/252 for the daily fixture); (b) with the
  parameter unset (or explicitly `None`), every OOS capacity number
  (summary, validation, test, trends, inner validation results) is
  unchanged and the summary key is `None`; (c) invalid rates are
  rejected fail-fast; (d) the CLI flag is present on
  `out-of-sample --help` and still absent from `optimize --help`.
  Measurement only: no return, cost, pin, fixture, or CLI default
  changes.

---

## 8. Addendum (session 257) — parameter-optimization threading slice

**Parent Handoff:** `HANDOFF_SESSION_256.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** like CPCV in §6 and
  out-of-sample in §7 (and unlike walk-forward in §5),
  `parameter_optimization` has no `regime_participation_rates`
  parameter at all (signature at `walk_forward.py:1813` has
  `max_participation_rate` at `:1840` and `**kwargs` at `:1847`).
  Passing it is silently swallowed by `**kwargs`: a synthetic
  500-bar probe (`probe_257.py`, uniform binding rate 0.0001 over
  every detector label, impact coefficient 0.5, SMA-crossover grid
  of 4 combos) left every combo's capacity byte-identical to the
  uncapped run (649802.4591700658 in both), produced no
  `result["regime_participation_rates"]` key, and left every combo's
  `capacity_detail["participation_capacity"]` at `None` — while a
  direct `estimate_capacity` call with the same rates binds at
  64980.24591700658 (exactly 0.1x the uncapped impact value) and
  reports `effective_participation_rate` 0.0001. `--regime-participation-rates`
  is absent from `optimize --help` (count 0). That silent-swallow is
  exactly the failure mode this slice removes; no part of the
  forwarding is pre-existing in `parameter_optimization` itself.
- **Gaps this slice closes (mirroring `max_participation_rate` in
  `parameter_optimization` today, and sessions 254–256 conventions):**
  1. Parameter `regime_participation_rates` (default `None`) placed
     next to `max_participation_rate` in `parameter_optimization`,
     with the same fail-fast entry validation as
     `walk_forward_analysis` / `cpcv_analysis` / `out_of_sample_validation`
     (dict of finite, > 0, non-bool, numeric rates) immediately after
     the existing entry checks.
  2. Forwarding to the single per-combo `estimate_capacity` call
     (whole-data window, as that call uses the full `data`). **Not**
     forwarded into the `_calculate_strategy_returns` call inside
     `parameter_optimization` (which keeps the flat
     `max_participation_rate` position-scaling behaviour untouched):
     regime caps are reporting-only (they affect the capacity
     estimate, never returns/positions), as in every prior slice.
  3. `result["regime_participation_rates"]` recorded next to every
     `result["max_participation_rate"]` in that function — both the
     try branch and the except branch (dict copy, or `None` when
     unset/empty).
  4. **Capacity-detail decision (probe-based, explicit):** the
     additive `capacity_detail` subset dict in `parameter_optimization`
     (impact / participation / cost-adjusted / cost-drag / holding)
     gains `regime_participation_rates` and `effective_participation_rate`
     copied from the per-combo `estimate_capacity` result, mirroring
     `estimate_capacity`'s own keys. Rationale: without the effective
     rate, a binding `participation_capacity` in the detail dict is
     ambiguous (flat cap vs regime cap); the OOS test-window detail
     dict already carries both keys. Both are `None` when the
     parameter is unset, so no published number changes; the dict
     stays `None` as a whole when the per-combo estimate fails.
  5. CLI: `--regime-participation-rates` added to the **optimize
     subparser only** (not the common parser: Monte-Carlo still does
     not consume it), parsed via the existing
     `_parse_regime_participation_rates` in
     `run_parameter_optimization` right after its
     `max_participation_rate` check, forwarded at **every**
     `parameter_optimization(` call there — the single run and every
     sweep branch (impact / borrow / funding / latency-fill-rate /
     commission / slippage, all routed through
     `_optimize_sweep_coefficient`, which gains the parameter with
     the args-fallback convention of the CPCV / OOS / walk-forward
     sweep helpers, so a flag the sweeps silently ignore cannot
     recur). The three existing flags' help is updated to name all
     four subcommands ("Walk-forward, CPCV, out-of-sample, and
     optimize"). The Monte-Carlo callers of `parameter_optimization`
     (`_monte_carlo_sweep_coefficient`, `run_monte_carlo`) must
     **not** receive it (the monte-carlo CLI flag remains absent).
- **Persisted-artifact note (verified by inspection):**
  `run_parameter_optimization` has no summary-config dict recording
  `max_participation_rate` (unlike the walk-forward / CPCV / OOS
  handlers): the single-run artifact `parameter_optimization.json`
  is the ranked `results` list itself, in which each combo now
  records `regime_participation_rates` per item 3 above, and each
  sweep row records it next to `max_participation_rate` (item 5
  helper). No separate config key is invented.
- **Out of scope (recorded, not silently dropped):** threading through
  `run_backtest.py` or the Monte-Carlo paths; liquidity-event
  validation; backtest-loop participation scaling (regime caps still
  affect the reported capacity only). No V65; `QUANT_ALLOW_HELDOUT`
  stays unset.
- **Falsification criteria for this slice:** (a) with a binding
  uniform-rate mapping, every combo's `capacity` recomputes
  independently from the raw bars as `min(impact_capacity, rate_last *
  binding_ADV_notional) / (1 + cost_drag * holding_period_years)`
  (whole-data window; leverage 2.0 / funding 0.03 pins the drag
  denominator, holding = 1/252 for the daily fixture), and its
  `capacity_detail["participation_capacity"]` binds (and
  `capacity_detail["effective_participation_rate"]` records the
  binding scalar); (b) with the parameter unset (or explicitly
  `None`), every per-combo capacity/detail number is unchanged and
  `result["regime_participation_rates"]` is `None`; (c) invalid rates
  are rejected fail-fast; (d) the CLI flag is present on
  `optimize --help` and still absent from `monte-carlo --help`.
  Measurement only: no return, cost, pin, fixture, or CLI default
  changes.
