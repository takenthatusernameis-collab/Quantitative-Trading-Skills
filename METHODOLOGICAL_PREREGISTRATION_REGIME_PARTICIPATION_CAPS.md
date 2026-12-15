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

---

## 9. Addendum (session 258) — Monte-Carlo threading slice

**Parent Handoff:** `HANDOFF_SESSION_257.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** like CPCV in §6,
  out-of-sample in §7, and parameter-optimization in §8 (and unlike
  walk-forward in §5), the Monte-Carlo paths have no
  `regime_participation_rates` parameter at all. A synthetic 500-bar
  probe (`probe_258.py`, uniform binding rate 0.0001 over every
  detector label, impact coefficient 0.5) showed:
  `_monte_carlo_sweep_coefficient` has no such parameter (passing it
  explicitly raises `TypeError: ... unexpected keyword argument`, the
  helper has no `**kwargs`); setting it on the args object is silently
  ignored (sweep capacity stayed at the uncapped impact value
  649802.4591700658, no recorded key); a direct `estimate_capacity`
  call with the same rates binds at 64980.24591700658 (exactly 0.1x)
  with `effective_participation_rate` 0.0001. `--regime-participation-rates`
  is absent from `monte-carlo --help`. That silent-ignore is exactly
  the failure mode this slice removes; no part of the forwarding is
  pre-existing in either Monte-Carlo entry point.
- **Sweep-row decision (probe-based, explicit):** the
  `_monte_carlo_sweep_coefficient` return row does **not** surface
  `max_participation_rate` today (verified by probe). Per the
  established rule — do not surface summary-only keys in Monte-Carlo
  sweep rows (sessions 254–257) — the regime mapping is likewise
  **not** added to sweep rows; it is recorded only in the single-run
  summary and the persisted config (item 4 below). Unlike the
  optimize sweep row (§8), which already surfaces the flat cap and
  therefore also surfaces the regime mapping, the Monte-Carlo rows
  surface neither.
- **Capacity-detail decision (probe-based, explicit):** the 5-key
  additive `capacity_detail` subset dict in `run_monte_carlo` is left
  unchanged, mirroring the CPCV fold detail in §6 (not the optimize
  detail in §8, whose addition was separately decided there). The
  mapping is carried by `summary["regime_participation_rates"]` and
  the persisted config key, which is sufficient to disambiguate a
  binding `participation_capacity`; no published number changes when
  both keys are `None`.
- **Gaps this slice closes (mirroring `max_participation_rate` in the
  Monte-Carlo paths today, and sessions 254–257 conventions):**
  1. Parameter `regime_participation_rates` (default `None`) next to
     `max_participation_rate` in `_monte_carlo_sweep_coefficient`,
     with the args-fallback convention (parse from CLI args via
     `_parse_regime_participation_rates` when the caller passes none,
     as in `_walk_forward_sweep_coefficient` /
     `_cpcv_sweep_coefficient` / `_oos_sweep_coefficient` /
     `_optimize_sweep_coefficient`), forwarded to its
     `parameter_optimization` call (only when a `--param-grid` is
     searched) and to its whole-data `estimate_capacity` call (the
     sweep-row capacity point). **Not** forwarded into either
     `_calculate_strategy_returns` call (sweep helper and
     `run_monte_carlo`): regime caps are reporting-only (they affect
     the capacity estimate, never returns/positions or the resampled
     series), as in every prior slice; the flat
     `max_participation_rate` position scaling there is untouched.
  2. In `run_monte_carlo`: parse once via
     `_parse_regime_participation_rates` right after its
     `max_participation_rate` check, forwarded at **every**
     `_monte_carlo_sweep_coefficient(` call site — impact, borrow,
     funding, latency/fill-rate, commission, and slippage branches
     (the commission branch today omits even the explicit
     `max_participation_rate=` and relies on the args fallback; it
     gains both explicitly in this slice, which cannot change any
     number since the fallback reads the same args value) — at the
     `parameter_optimization` call (the parsed variable, replacing
     the inline `getattr(args, ...)` convention used for the flat cap
     there), and at the summary `estimate_capacity` (whole-data
     window).
  3. Fail-fast behaviour is inherited from
     `_parse_regime_participation_rates` at parse time: like the
     handlers in sessions 254–257 (probe-verified on the walk-forward
     CLI: exit code 1 with the `ValueError` propagated, no
     print-and-return), `run_monte_carlo` parses without a
     try/except, so an invalid mapping is rejected loudly rather
     than silently ignored.
  4. `mc_results["summary"]["regime_participation_rates"]` recorded
     next to `mc_results["summary"]["max_participation_rate"]` (dict
     copy, or `None` when unset/empty), and the parsed mapping
     recorded in the persisted config dict next to
     `"max_participation_rate"`. Sweep rows record neither (see the
     sweep-row decision above).
  5. CLI: `--regime-participation-rates` added to the **monte-carlo
     subparser only** (the last `walk_forward.py` subcommand without
     it; not the common parser, established style). The four existing
     flag helps are updated from "Walk-forward, CPCV, out-of-sample,
     and optimize only" to name all five subcommands; the new flag's
     help names monte-carlo only, in the established style. After
     this slice every `walk_forward.py` subcommand consumes the flag.
- **Out of scope (recorded, not silently dropped):** threading
  through `run_backtest.py`; liquidity-event validation; backtest-loop
  participation scaling (regime caps still affect the reported
  capacity only); adding the mapping to Monte-Carlo sweep rows or to
  its `capacity_detail` subset (decisions above). No V65;
  `QUANT_ALLOW_HELDOUT` stays unset.
- **Falsification criteria for this slice:** (a) with a binding
  uniform-rate mapping, the Monte-Carlo summary capacity and the
  sweep helper's capacity point recompute independently from the raw
  bars as `min(impact_capacity, rate_last * binding_ADV_notional) /
  (1 + cost_drag * holding_period_years)` (whole-data window, as both
  calls use the full `data`; leverage 2.0 / funding 0.03 pins the drag
  denominator, holding = 1/252 for the daily fixture); (b) with the
  parameter unset (or explicitly `None`), every Monte-Carlo capacity
  number is unchanged, the summary/config keys are `None`, and the
  resampled base metrics are unchanged (reporting-only: the identical
  return series is resampled with and without the parameter);
  (c) invalid rates are rejected at parse time via
  `_parse_regime_participation_rates` (the propagated-`ValueError`
  behaviour of sessions 254–257); (d) the sweep-helper forwarding
  pattern (args fallback + explicit override, monkeypatch capture);
  (e) CLI `--help` scope assertions updated (flag now present on
  `monte-carlo --help` — after this slice every subcommand consumes
  it, so the scope test becomes a presence-on-all-five assertion).
  Measurement only: no return, cost, pin, fixture, or CLI default
  changes.

---

## 10. Addendum (session 259) — run_backtest.py threading slice

**Parent Handoff:** `HANDOFF_SESSION_258.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** like CPCV in §6,
  out-of-sample in §7, parameter-optimization in §8, and Monte-Carlo
  in §9 (and unlike walk-forward in §5), `run_backtest.py` has no
  `regime_participation_rates` parameter at all (grep: zero hits).
  Its single `estimate_capacity` call is at `:976`-`983` (whole-window
  `_cap_frame`, single-asset and panel branches), forwarding today only
  `max_participation_rate` (validated fail-fast at `:432`-`438`,
  reporting-only — the backtest loop's own position scaling is a
  separate path and stays untouched, as in every prior slice).
  `results["capacity"]` / `results["capacity_trend"]` come from that
  one call (`:984`, `:990`); there is **no** `capacity_detail` subset
  dict in this file, so no detail-dict decision is needed.
- **Parser decision (explicit, probe + record in §10):** the walk-forward
  JSON parser `_parse_regime_participation_rates` lives in
  `walk_forward.py` (`:11012`), which `run_backtest.py` already imports
  from (`:55`-`62`: `estimate_capacity` etc.), so importing it is
  available. But this file's local regime-dict convention parses
  `regime_impact_coefficients` / `regime_cost_multipliers` inline at
  `:383`-`397` with errors **silenced to `None`**, unlike the
  fail-fast (§8.3 slices) behaviour. Decide explicitly which governs:
  fail-fast via the imported parser (consistent with sessions
  253–258 and with this file's own `--max-participation-rate`
  validation at `:432`-`438`, which fails loudly precisely so a
  misconfigured run cannot silently report no cap) is the recommended
  default — record the decision and rationale in §10 either way; do
  not silently inherit the silencing convention.
- **Gaps to close:** (1) CLI `--regime-participation-rates` (JSON string)
  next to `--max-participation-rate` (`:86`), help naming the
  run_backtest path and the fallback-to-flat semantics, opt-in /
  unset-unchanged wording in the established style; (2) parse once in
  `run_backtest()` right after the `max_participation_rate` validation
  (`:438`), forwarded to the single `estimate_capacity` call
  (`:976`); (3) sweep propagation: `_run_backtest_sweep_coefficient`
  (`:1120`) builds `SweepArgs` by copying `base.__dict__` (`:1147`-`1158`)
  and calls `run_backtest` at `:1161`, so the raw CLI string propagates
  automatically — verify by probe/test that every sweep point binds,
  rather than adding a parameter there (no args-fallback helper is
  needed if the copy carries it; record what the probe shows);
  (4) recording: the parsed mapping next to **every**
  `max_participation_rate` recording in this file — the results config
  dict at `:892` and the CSV summary row at `:1848` (dict copy or
  `None` when unset/empty) — and decide explicitly (record in §10)
  whether a top-level `results["regime_participation_rates"]` key is
  added next to `results["capacity"]`; default to adding it only if a
  probe shows the results dict is the artifact consumers read for the
  flat cap today (it is not recorded top-level today — verify).
- **Pin with synthetic-data tests in**
  `tests/test_regime_participation_caps.py` (extend the module
  docstring with a session-259 paragraph) asserting: (a) with a binding
  uniform rate, the reported capacity (and trend last point) recompute
  independently from the raw bars as `min(impact_capacity, rate_last *
  binding_ADV) / (1 + cost_drag * holding_period_years)` for the
  fixture's leverage/funding pins (whole-window call, as sessions
  254–258); (b) with the parameter unset, capacity/trend and every
  return/metric are unchanged and recorded keys are `None`; (c) an
  invalid mapping is rejected with the §10-decided behaviour (pin
  whichever the probe shows); (d) CLI end-to-end artifact check
  (config/CSV recording, capacity binds) following the existing
  `_run_monte_carlo_cli` pattern, plus a sweep-point binding check if
  item (3)'s probe shows sweeps consume it. Update
  `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 with the session-259
  bullet (and adjust the session-258 bullet's closing "remain future
  work" line only in the new bullet's terms — do not rewrite history).
  Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only
  for evaluations; do not weaken validation or change any CLI default;
  reporting-only (returns/positions identical with and without the
  parameter — assert in the unset-parity test); guard suites
  (`test_run_backtest_capacity_optin_guard`,
  `test_run_backtest_max_impact_optin_guard`, anti-vacuous +
  inventory + resolution-table regressions, regime suites) and the
  `test_walk_forward.py` capacity monte_carlo/optimize subsets must
  continue to pass at their current counts (79 / 42 / 16 / 15).
  After this slice, the only remaining §8.3 item is liquidity-event
  validation (no event dataset committed — do not fabricate one).

### §10 verification record (session 259, probe-verified decisions)

Decisions taken and verified against the landed slice (which arrived
as an orphan commit with no handoff; its tests had never passed —
probe, not assumption, settles each item):

- **Parser: fail-fast governs.** The imported
  `_parse_regime_participation_rates` is used in `run_backtest()`
  immediately after the `max_participation_rate` validation, exactly as
  recommended in §10 item "Parser decision" above; the file's inline
  silencing convention for `regime_impact_coefficients` /
  `regime_cost_multipliers` was explicitly not inherited. Invalid
  mappings (zero/negative/non-finite/non-numeric/bool, non-object JSON)
  raise `ValueError` at parse time. Note: the CLI string `"null"` is
  rejected (json-loads to `None`, not an object) on every path sharing
  this parser; unset means omitting the flag.
- **Recording: `results["config"]` + csv row; no top-level key, no
  tear-sheet config.** The tear-sheet JSON (`reporting.py`) has no
  `config` object at all, and `metrics["capacity"]` there is the scalar
  cost-adjusted capacity (`results["capacity"]`), not the
  `estimate_capacity` breakdown dict. The flat cap is likewise
  config-only, so no top-level `results["regime_participation_rates"]`
  key was added. The csv summary row records the JSON-string mapping
  (additive column; the exact-column pin in `test_run_backtest.py`
  was updated).
- **Defect found and fixed:** the csv block in `main()` referenced
  `regime_participation_rates` as a bare name — a local of
  `run_backtest()` — so `--output-format csv` crashed with `NameError`
  on every run. It now derives the mapping from
  `results["config"]`, mirroring the existing
  `(results.get("config") or {}).get(...)` pattern in the same
  function.
- **Sweeps:** `_run_backtest_sweep_coefficient` copies `base.__dict__`
  into `SweepArgs`, so the raw CLI string propagates to every sweep
  point's `run_backtest()` call (probe-verified by capture at that
  boundary). The sweep artifact
  (`run_backtest_impact_sweep.json`, `{"results": [...]}`) surfaces no
  capacity and no config in its rows — the pre-existing sweep-row
  convention, unchanged ("do not surface summary-only keys in sweep
  rows", session 258). Per-point binding is therefore pinned by the
  capture plus CLI sweep return-parity, with the capacity binding
  itself pinned through the single-run tests over the same
  `run_backtest()` -> `estimate_capacity` call.
- **Trend:** the capacity trend's last point equals the point-in-time
  capacity on this path; pinned via the csv `trend_last_capacity`
  column and the function-level `capacity_trend["last_capacity"]`
  against the same independent recomputation.
- After this slice every capacity-reporting path in the skill consumes
  the flag. The only remaining §8.3 item is liquidity-event validation
  (no event dataset committed — do not fabricate one).

---

## 11. Addendum (session 260) — liquidity-event validation slice

**Parent Handoff:** `HANDOFF_SESSION_259.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** no event dataset is
  committed, but the committed AAPL fixture
  (`assets/example_data/real_market_data/AAPL.csv`, 2020-01-02..2025-12-30,
  1507 bars) spans the dated COVID-19 liquidity-stress window
  2020-02-19..2020-03-23. A probe with impact coefficient 0.5,
  `max_impact` 0.0005, `adv_window` 20, default leverage/funding (zero
  cost drag), flat `max_participation_rate` 0.10 plus regime caps
  `bear_high` 0.01 / `bear_low` 0.02 reproduced exactly:
  `estimate_capacity` trend aggregates = min 8344844.14, median
  11789353.26, max 25517328.37, last 11614740.39, `n_periods` 1507; the
  trend dict carries aggregates only (no per-period series exposed, so
  the interior-window pin is an independent per-bar recomputation from
  raw bars, not a series-key read); the causal detector labels all 24
  in-window bars `unknown` (regime caps therefore cannot bind via bear
  labels in that window — record, do not fix the detector here); median
  daily volume more than doubled in-window (286,017,400 vs
  124,333,400 pre-window 2020-01-01..2020-02-18), so ADV-based
  participation capacity is procyclical in this fixture.
- **Falsifiable hypothesis (two-sided; direction never pinned by the
  tests):** "ADV-based capacity contracts during a dated liquidity-stress
  window." Let the committed fixture falsify or support it; pin only the
  arithmetic (independent recomputation from raw fixture bars), never the
  direction. A falsified hypothesis, honestly recorded, is a successful
  outcome of this task.
- **Gaps to close:** single-name AAPL fixture only; window
  2020-02-19..2020-03-23; impact coefficient 0.5, `max_impact` 0.0005,
  `adv_window` 20, default leverage/funding (matching existing capacity
  pins); flat-only vs regime-capped readings side by side; pins are the
  fixture span/window labels, the trend aggregates recomputed from raw
  bars, `last_capacity == estimated_capacity ==` last-bar recomputation,
  and flat == regime-capped equality (caps cannot bind). Synthetic-data
  constructions may complement (clearly labelled) but never substitute
  for the real fixture. No per-period series key exists on
  `estimate_capacity`, so no interior-window series promise is made.
- **Out of scope (recorded, not silently dropped):** no detector or
  threshold changes, no CLI default changes, no V65, `QUANT_ALLOW_HELDOUT`
  stays unset, real data only for evaluations, no event dataset
  fabrication, no backtest-loop participation scaling (regime caps affect
  the reported capacity estimate only).
- **Falsification criteria for this slice:** (a) fixture span 1507 bars
  / 2020-01-02..2025-12-30 and stress window 2020-02-19..2020-03-23 with
  all 24 bars `unknown`; (b) trend aggregates recompute independently
  from per-bar rolling ADV (`volume.rolling(20, min_periods=1).mean() *
  close`, impact `max_impact * adv / impact_coefficient`,
  participation `rate * adv`, zero drag, `min()` of the two);
  (c) `last_capacity == estimated_capacity ==` last-bar recomputation;
  (d) flat and regime-capped readings identical (impact-equivalent rate
  0.001 is below every cap everywhere, and the window carries no bindable
  label); (e) observed direction recorded honestly, never asserted.
  Measurement only: no return, cost, pin, fixture, or CLI default
  changes.

### §11 verification record (session 260, probe-verified decisions)

- **Probe reproduced exactly** (`/home/runner/work/_temp/kilo-tmp/kilo/probe_260_liquidity.py`,
  venv Python 3.14.4 / numpy 2.5.4 / pandas 3.1.1): fixture span,
  in-window `unknown` labels, volume doubling, and every trend aggregate
  match the session-259 probe numbers to full precision; flat and
  regime-capped `estimated_capacity` are bit-identical
  (11614740.393886566).
- **Hypothesis outcome:** falsified by the committed fixture — capacity
  does not contract in the stress window; median daily volume more than
  doubled in-window, so ADV-based capacity rises there (procyclical), and
  all 24 window bars are `unknown` so regime caps cannot bind. Recorded
  in `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3; not asserted in any test.
- **Pinned by** `tests/test_liquidity_event_capacity_validation_real_aapl.py`
  (dedicated committed-fixture file, extending no other module):
  fixture span/window labels, trend aggregates vs independent raw-bar
  recomputation, last-bar equality, flat == regime-capped equality.
- No detector/threshold changes, no CLI defaults, `QUANT_ALLOW_HELDOUT`
  unset; guard suites and the walk-forward capacity/monte_carlo/optimize
  subsets plus the 47 caps tests must stay green; the new file adds its
  own tests on top.

### §11 session-261 verification addendum

Session 261 re-verified the orphan-landed §11 slice independently
(probe from raw bars reproduced every §11 number exactly; the 4 landed
tests, the 47 caps tests, and the walk-forward capacity / monte-carlo /
optimize subsets passed at their prior counts 42 / 16 / 15) and found
one evidence gap: no test compared in-window vs pre-window *capacity* —
the falsification conclusion rested on volume medians asserted only
positive. A fifth test now pins both windows' median capacity (and
median ADV notional) by an explicit per-bar loop over raw bars against
the rolling helper (pre-window n=32, stress-window n=24; loop and
rolling agree exactly at probe time, in-window median capacity above
pre-window). Direction still recorded, never asserted as an inequality.
No detector/threshold, CLI, or fixture changes.

---

## 12. Addendum (session 262) — MSFT + GOOGL liquidity-event validation extension

**Parent Handoff:** `HANDOFF_SESSION_261.md` ("One precise next task").
Scope of this slice, locked before any test is written:

- **Probe finding (verified, not assumed; disclosed as probe, not a
  result):** session 261's scoping probe was re-derived independently
  this session from the raw committed fixtures (not hardcoded). Both
  `assets/example_data/real_market_data/MSFT.csv` and `GOOGL.csv` span
  1507 bars, 2020-01-02..2025-12-30; in the same window
  2020-02-19..2020-03-23 (24 bars; pre-window 2020-01-01..2020-02-18,
  n=32) the causal detector labels every bar `unknown` on both names;
  median recomputed capacity rises in-window on both (MSFT stress/pre
  ratio ≈2.1193, GOOGL ≈1.2047; loop-vs-rolling max abs difference 0.0);
  flat and regime-capped `estimated_capacity` and full trend dicts are
  bit-identical on both (last label `bull_low` is unmapped, so the
  regime reading's effective rate is `None`; equality holds via impact
  binding, 0.001 < every mapped cap). AAPL re-probed as control
  reproduces its §11 numbers exactly. These probe ratios are scoping
  evidence only; tests pin arithmetic, never direction or ratios.
- **Hypothesis (two-sided, per-name verdicts, unchanged from §11):**
  "ADV-based capacity contracts during a dated liquidity-stress
  window." Each name falsifies or supports it independently; a name on
  which capacity does contract is reported as such. A falsified
  hypothesis, honestly recorded, is a successful outcome.
- **Locked parameters (identical to §11):** window
  2020-02-19..2020-03-23, pre-window 2020-01-01..2020-02-18; impact
  coefficient 0.5, `max_impact` 0.0005, `adv_window` 20, default
  leverage/funding (zero drag); flat rate 0.10; regime caps
  `bear_high` 0.01 / `bear_low` 0.02. Fixtures MSFT.csv / GOOGL.csv
  only; real committed data only for evaluations.
- **File decision (explicit):** a dedicated
  `tests/test_liquidity_event_capacity_validation_real_msft_googl.py`
  following the AAPL file's committed-fixture pattern (`ASSETS_DIR`
  under `assets/example_data/real_market_data`), parametrized over the
  two symbols inside that file — **not** a parametrization of the AAPL
  file. Rationale: the AAPL file's 5 tests and session-260/261
  docstring history stay frozen byte-for-byte; per-name verdicts stay
  explicit; the duplicated helpers are small and bounded, which is
  cheaper than churning a verified file. No change to the AAPL file.
- **Pins per name (the §11 forms, including session 261's loop form):**
  (a) fixture span/window labels (1507 bars, all 24 stress bars
  `unknown`, volume medians computed and asserted only positive);
  (b) trend aggregates recomputed from raw bars, `n_periods` 1507,
  `last_capacity == estimated_capacity ==` last-bar recomputation;
  (c) flat == regime-capped readings (estimated, cost-adjusted, impact,
  and trend aggregates); (d) per-period stress-window capacity equal to
  the impact reading; (e) pre-window vs stress-window median capacity
  and median ADV notional pinned by an explicit per-bar loop over raw
  bars against the rolling helper (pre n=32, stress n=24), direction
  recorded in the docstring, never asserted as an inequality.
- **Out of scope (recorded, not silently dropped):** no detector or
  threshold changes, no CLI default changes, no V65, `QUANT_ALLOW_HELDOUT`
  stays unset, no panel construction, no backtest-loop participation
  scaling (regime caps affect the reported capacity estimate only),
  no edits to the AAPL liquidity file, the caps file, or any fixture.
- **Falsification criteria for this slice:** (a) any §11-form pin fails
  on either name (the slice must not ship as-is); (b) loop and rolling
  recomputations disagree; (c) flat and regime-capped readings differ
  (would mean a cap binds somewhere the probe says it cannot — a
  finding to record, not to pin away). Measurement only: no return,
  cost, pin, fixture, or CLI default changes. The 5 AAPL liquidity
  tests, 47 caps tests, guard suites, and walk-forward
  capacity/monte_carlo/optimize subsets (42 / 16 / 15) must stay green.

### §12 verification record (session 262)

- **Probe re-derived independently** (`probe_262_liquidity.py`, venv
  Python 3.14.4 / numpy 2.5.4 / pandas 3.1.1 / pytest 9.2.0): both
  fixtures 1507 bars 2020-01-02..2025-12-30; 24 stress bars all
  `unknown` on both; volume medians MSFT 71,353,900 vs 27,748,950 pre,
  GOOGL 59,446,000 vs 30,258,000 pre reproduce the session-261 scoping
  numbers; loop-vs-rolling capacity max abs difference 0.0 on both
  (and on AAPL as control); flat and regime-capped readings
  bit-identical on both names (last label `bull_low` unmapped,
  effective rate `None`, equality via impact binding).
- **Hypothesis outcome (per name):** falsified on MSFT and on GOOGL
  alike — median recomputed capacity rises in-window on both (ratios
  ≈2.1193 / ≈1.2047), so ADV-based capacity does not contract during
  the stress window on any of the three committed single-name
  fixtures. Direction recorded in the test docstrings; never asserted
  as an inequality in any test.
- **Pinned by** `tests/test_liquidity_event_capacity_validation_real_msft_googl.py`
  (dedicated file per the §12 file decision; 5 §11-form tests
  parametrized over MSFT/GOOGL = 10 tests, all passing): span/labels,
  trend aggregates vs raw-bar recomputation, last-bar equality,
  flat == regime-capped, per-period impact-limited stress capacity,
  and the session-261 loop-recomputation median pins. Trend aggregates
  at probe time — MSFT min 3395301.45 / median 8183169.59 / max
  15102163.85 / last 11138745.20; GOOGL min 1725249.98 / median
  4015677.22 / max 15130693.12 / last 9739518.93 (n_periods 1507 each);
  these are probe values, pinned only via recomputation in the tests.
- **Unchanged:** AAPL liquidity file (5), caps file (47), three guard
  suites + two run_backtest opt-in guards (12 combined with the
  liquidity files: 27 passed in that combined run), walk-forward
  subsets 42 / 16 / 15. No detector/threshold, CLI, script, or fixture
  changes; `QUANT_ALLOW_HELDOUT` unset throughout. §8.3 is now
  complete on all three committed single-name fixtures.

---

## 13. Addendum (session 263) — function-level regime-aware participation
scaling in `_calculate_strategy_returns`

**Parent Handoff:** `HANDOFF_SESSION_262.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** `_calculate_strategy_returns`
  (`scripts/walk_forward.py`, signature `:3616` has `max_participation_rate`,
  `:3617` accepts a causal `regime_series`) applies the participation cap
  with the scalar flat `max_participation_rate` only, at the single block
  `:3887-3908` (`max_change = rate * adv_notional / equity`, panel branch
  averages via `max_change.mean(axis=1)` at `:3893-3894`), gated on
  `max_participation_rate is not None and impact_coefficient > 0 and
  volume is not None`. The pure helper `regime_participation_rate_series`
  already exists in `scripts/utils.py` (sessions 253+) and backs every
  `estimate_capacity` reading. Sessions 254–258 explicitly did **not**
  forward regime caps into any `_calculate_strategy_returns` call — the
  backtest loop still uses only the flat `max_participation_rate`; regime
  caps affect the reported capacity estimate only, on every path. That
  non-forwarding is the gap this slice closes, at the function level
  only.

- **Gaps this slice closes:**
  1. Parameter `regime_participation_rates` (default `None`) placed next
     to `max_participation_rate` in the `_calculate_strategy_returns`
     signature (between `max_participation_rate` and `regime_series`).
  2. Fail-fast entry validation (finite, > 0, non-bool mapped rates;
     non-dict rejected), mirroring the `max_participation_rate` entry
     check, raised before any regime detection or the gate.
  3. Regime source: the caller-supplied `regime_series` when given
     (reindexed to `raw_returns.index`, mirroring `:3791-3797`), else
     causal `detect_combined_regime` on the first-asset close
     (mirroring `:3784-3801`), with the same try/except fall-back: if
     detection fails, fall back to the flat cap for every period — or no
     cap when no flat rate is set.
  4. Per-period rate series via
     `regime_participation_rate_series(regimes, regime_participation_rates,
     index=raw_returns.index, default=max_participation_rate)`: mapped
     regimes use the mapping, unmapped/NaN periods fall back to the flat
     rate when set, and stay uncapped when neither applies.
  5. Gate: scaling activates when **either** `max_participation_rate` **or**
     `regime_participation_rates` is provided, under the existing
     `impact_coefficient > 0 and volume is not None` gate — a
     regime-only mapping is therefore not a silent no-op. `max_change =
     (rate_series * adv_notional) / equity` per period (panel branch:
     `.mean(axis=1)` as today); a NaN rate yields `scale_factor = 1.0`
     for that period (no cap). The max_impact block (`:3816-3880`) runs
     first exactly as today; the participation block rescales the already
     impact-scaled positions, preserving current call order.
  6. Docstring entry for the new parameter, in the established style.
  7. With `regime_participation_rates=None` (and no flat rate), every
     return, position, and cost number is byte-identical to the current
     code — this is measurement/enforcement only when opted in.

- **Out of scope (recorded, not silently dropped):** threading
  `regime_participation_rates` through `walk_forward_analysis` / CPCV /
  out-of-sample / optimize / Monte-Carlo / `run_backtest.py` callers
  (the following slice, not this one), CLI flags or defaults, detector or
  threshold changes, borrow/funding changes, `max_impact` changes,
  liquidity-event validation. No V65; `QUANT_ALLOW_HELDOUT` stays unset.
  Real data only for evaluations — this slice is pinned on synthetic data
  only.

- **Falsification criteria for this slice:** the slice is falsified
  (must not ship as-is) if any of:
  1. With `regime_participation_rates=None`, `_calculate_strategy_returns`
     output differs from the pre-change output on the same inputs
     (byte-identical regression; the flat-cap block is untouched).
  2. A binding per-period regime rate does not reproduce an independent
     per-bar loop recomputation from raw bars
     (`max_change = rate * adv_notional / equity`, iterative position
     reconstruction).
  3. Invalid rates (zero/negative/non-finite/non-numeric/bool, non-dict)
     are not rejected with `ValueError` before any scaling.
  4. A stricter rate does not weakly lower every `|position change|`
     (monotonicity) on the same data.
  5. A regime-only mapping (no flat rate) does not activate scaling
     (the gate decision above must hold).

- **Verification plan:**
  - Probe first: confirm the current block uses only the scalar flat rate
    and that `_calculate_strategy_returns` returns a return Series
    (positions are internal), so pins must recompute the position path
    from raw bars rather than read it back.
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-263 paragraph) — synthetic data only:
    (a) binding per-period rate, scaled positions recompute independently
    by per-bar loop from raw bars and reproduce the function's returns;
    (b) unset parity — returns byte-identical with the parameter unset or
    `None`; (c) invalid rates rejected fail-fast; (d) monotonicity — a
    stricter rate weakly lowers every `|position change|`. Pinned on
    synthetic data; no real data, no CLI, no caller threading.
  - Run the new tests, the caps file (47), both liquidity files
    (5 + 10), the three guard suites, and the walk-forward
    capacity/monte_carlo/optimize subsets (42 / 16 / 5) — all must stay
    green at their current counts.

## 14. Addendum (session 264) — walk-forward threading of regime-aware participation scaling into the return calculation

**Parent Handoff:** `HANDOFF_SESSION_263.md` ("One precise next task").

- **Probe finding (verified this session before editing, correcting the
  handoff's generic wording):** `walk_forward_analysis` already accepts
  `regime_participation_rates` next to `max_participation_rate`
  (`scripts/walk_forward.py:651`), validates it fail-fast (`:860-873`),
  forwards it to both `estimate_capacity` calls (`:1302-1303` per-period,
  `:1562-1563` summary), records it in `summary[...]
  ["regime_participation_rates"]` (`:1790-1792`), and the walk-forward
  CLI already exposes `--regime-participation-rates` on the
  walk-forward subparser only via `_parse_regime_participation_rates`
  (`:14152`), forwarded in `run_walk_forward` (`:11167`, `:11431`) and
  recorded in the persisted summary config (`:11624`) — all sessions
  254+ work. The remaining gap is exactly §13's staging remainder for
  this path: neither `_calculate_strategy_returns` call inside
  `walk_forward_analysis` forwards the mapping (test returns `:1155-1169`,
  train returns `:1172-1190`; both pass only the flat
  `max_participation_rate` plus `regime_series=_full_regime_series`).
  Probe (session-264 synthetic `_walk_forward_data`, uniform binding
  rates 0.0001 over all labels, `impact_coefficient=0.5`): summary
  capacity binds 10x (64,980 vs 649,802 unset) yet `oos_returns` are
  `.equals` capped vs unset — regime caps are reporting-only on the
  walk-forward path today.
- **Second probe finding (load-bearing):** `_full_regime_series` is
  computed only when `regime_impact_coefficients` or
  `regime_cost_multipliers` is non-empty (`:1054-1065`). Forwarding the
  mapping alone would leave `regime_series=None` in the typical
  regime-caps-only call, so `_calculate_strategy_returns` (§13) would
  re-detect on each short window — a 3-month test window is far below
  the detector's 200-bar trend MA, yields all `unknown` labels, and a
  mapping without `unknown` would silently never bind (the exact
  silent-no-op the `:1046-1053` audit comment records for the other
  regime dicts).
- **Locked scope (smallest slice, walk-forward path only):**
  1. Forward `regime_participation_rates=regime_participation_rates`
     into both `_calculate_strategy_returns` calls in
     `walk_forward_analysis`, next to `max_participation_rate=` — train
     (selection Sharpe) and test (reported OOS) symmetrically, mirroring
     the flat cap's existing placement. §13's gate applies unchanged:
     scaling activates under `impact_coefficient > 0 and volume is not
     None`; with `impact_coefficient=0` returns are unchanged.
  2. Extend the `_full_regime_series` engagement condition (`:1055-1058`)
     with `or (regime_participation_rates is not None and
     len(regime_participation_rates) > 0)`. Causal full-history labels,
     reindexed per window inside `_calculate_strategy_returns` — point-
     in-time correct, same series the capacity path already uses.
     Engaged only when a regime dict is supplied, so the default path
     stays byte-identical.
  3. Docstring truthfulness: the `walk_forward_analysis` parameter entry
     gains the behavioral sentence (positions/returns scaled when opted
     in, mirroring the flat cap), and the walk-forward subparser's
     `--regime-participation-rates` help text is amended to say the
     walk-forward path also scales positions in the return calculation.
     The other four subparsers' help text is untouched — CPCV /
     out-of-sample / optimize / Monte-Carlo remain reporting-only after
     this slice.
  4. No signature, validation, summary-key, or CLI-flag changes in
     `walk_forward_analysis` / `run_walk_forward`: all already exist
     (probe above) and are already pinned (session 254). With the
     parameter unset, every return/position/capacity number is
     byte-identical.
- **Out of scope (recorded, not silently dropped):** forwarding into
  the `_calculate_strategy_returns` calls of `parameter_optimization`
  (`:2069`), `cpcv_analysis` (`:5535`, `:5551`),
  `out_of_sample_validation` (`:8221`, `:8339`), the Monte-Carlo paths
  (`:12374`, `:12909`), and `run_backtest.py` — each is a following
  staged slice with its own addendum. No detector/threshold changes, no
  CLI default changes, no new CLI flags. No V65; `QUANT_ALLOW_HELDOUT`
  stays unset. Real data only for evaluations — this slice is pinned on
  synthetic data only.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. With `regime_participation_rates=None`/omitted, any walk-forward
     return, position-implied number, or capacity differs from the
     pre-change run on the same inputs (byte-identical regression).
  2. A binding walk-forward regime rate does not change `oos_returns`
     vs unset, or a period's recorded `test_returns` does not reproduce
     an independent direct `_calculate_strategy_returns` call for that
     period's selected params on its test window with the mapping
     forwarded and `regime_series` = causal full-history labels.
  3. The `_full_regime_series` engagement does not hold: with a mapping
     keyed only on non-`unknown` labels actually present in a test
     window's full-history labels (where window-local detection is all
     `unknown`), the capped run must still bind — if it does not, the
     slice silently no-ops exactly as probed.
  4. With `impact_coefficient=0`, setting the mapping changes returns
     (the §13 gate must hold end-to-end).
  5. Invalid rates stop failing fast at `walk_forward_analysis` entry
     (pre-existing session-254 pin must stay green).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-264 paragraph) — synthetic data only:
    (a) binding non-`unknown` mapping (no flat rate, no other regime
    dicts): capped `oos_returns` differ from unset AND every period's
    `test_returns` recomputes independently via a direct
    `_calculate_strategy_returns` call (selected params, test window,
    full-history `regime_series`), with the discriminating precondition
    asserted (window-local labels all `unknown`, full-history labels in
    the window include mapped ones); (b) unset parity — omitted vs
    explicit `None`: `oos_returns` and per-period `test_returns`
    byte-identical (extends the session-254 capacity-only parity pin);
    (c) `impact_coefficient=0` gate parity. Invalid-rate fail-fast and
    sweep-helper args-fallback parity are pre-existing session-254 pins
    in the same file and must stay green unchanged.
  - Run the caps file, both liquidity files (5 + 10), the three guard
    suites (`test_anti_vacuous_collection_guard.py`,
    `test_falsification_chain_inventory_regression.py`,
    `test_final_report_resolution_table_regression.py`), and the
    walk-forward capacity/monte_carlo/optimize subsets (42 / 16 / 15)
    — all must stay green at their current counts. `git diff --check`
    clean; `QUANT_ALLOW_HELDOUT` unset throughout.

## 15. Addendum (session 265) — CPCV threading of regime-aware participation scaling into the return calculation

- **Probe (session 265, synthetic `_walk_forward_data`, uniform 0.0001
  rates over the four non-`unknown` labels present, impact 0.5):**
  `cpcv_analysis` already has the parameter, fail-fast validation
  (`:5213-5226`), summary recording (`:6174`), both `estimate_capacity`
  forwardings (per-fold `:5686`, whole-sample `:5953`), the CLI flag on
  the cpcv subparser (`:14203`), and `run_cpcv` forwarding (sessions
  255+). The actual §15 gap matches session 264's handoff: its two
  `_calculate_strategy_returns` calls (`:5543` test, `:5559` train)
  forward `max_participation_rate=` but not
  `regime_participation_rates=`, pass **no** `regime_series`, and CPCV
  computes no `_full_regime_series` — so the regime-impact/cost dicts
  re-detect per fold window today. Probed: summary capacity bound 10x
  (64,980 vs 649,802) yet CPCV `oos_returns` `.equals` capped vs unset
  (n=92) — reporting-only, as expected pre-slice. Folds 2 and 3 are
  discriminating: window-local detection is all-`unknown` in every
  25-bar test fold while full-history labels inside folds 2
  (`sideways_high`) and 3 (`bull_high`) are mapped.
- **Locked scope (smallest slice, mirroring §14):**
  1. Both CPCV `_calculate_strategy_returns` calls forward
     `regime_participation_rates=regime_participation_rates` next to
     `max_participation_rate=`.
  2. CPCV computes the causal full-history regime series ONCE
     (`detect_combined_regime` on `_regime_panel_data(data)["close"]`,
     same convention as walk-forward `:1059-1071`) and passes it as
     `regime_series=` to both calls. **Engagement decision (probe-
     checked): engaged only when `regime_participation_rates` is
     non-empty.** With the parameter unset the series stays `None`,
     `_calculate_strategy_returns` re-detects per fold exactly as
     today, and every number is byte-identical — including runs that
     set `regime_impact_coefficients` / `regime_cost_multipliers`
     without participation rates (their per-fold re-detection behavior
     is unchanged, deliberately not "fixed" in this slice). When the
     mapping IS set, the shared `regime_series` also governs the
     impact/cost dicts in that opted-in run (full-history labels
     instead of per-fold re-detection), consistent with the
     walk-forward path; this is recorded here rather than silently
     implied. Detection failure falls back to `None` (window-local
     re-detection), same as walk-forward.
  3. `cpcv_analysis` docstring: behavioral sentence added to the
     `regime_participation_rates` entry (positions/returns scaled when
     opted in; "Reporting-only" wording removed for this path).
  4. CPCV subparser `--regime-participation-rates` help amended: the
     CPCV path also scales positions in the fold train/test return
     calculation. The other three subparsers' help untouched
     (out-of-sample / optimize / Monte-Carlo still reporting-only).
  5. No signature, validation, summary-key, detector, threshold, or
     CLI-default changes; no OOS/optimize/MC/`run_backtest.py`
     forwarding. CPCV's per-fold capacity sites already forward the
     mapping (session 255) and are untouched.
- **Out of scope (recorded, not silently dropped):** forwarding into
  the `_calculate_strategy_returns` calls of
  `parameter_optimization` (`:2077`), `out_of_sample_validation`
  (`:8229`, `:8347`), the Monte-Carlo paths (`:12374`, `:12909`), and
  `run_backtest.py` — each a following staged slice with its own
  addendum (OOS next, per session 264's ordering). Also out of scope:
  engaging the full-history series in CPCV for impact/cost dicts when
  participation rates are unset (would change published numbers;
  requires its own pre-registered slice if ever wanted). No V65;
  `QUANT_ALLOW_HELDOUT` stays unset. Real data only for evaluations —
  this slice is pinned on synthetic data only.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. With `regime_participation_rates=None`/omitted, any CPCV return,
     fold `test_returns`, or capacity differs from the pre-change run
     on the same inputs (byte-identical regression, verified against
     a `git archive HEAD` scripts copy, not only omitted-vs-None).
  2. A binding CPCV regime rate does not change `oos_returns` vs
     unset, or a fold's recorded `test_returns` does not reproduce an
     independent direct `_calculate_strategy_returns` call for that
     fold's selected params on its test window with the mapping
     forwarded and `regime_series` = causal full-history labels.
  3. The engagement does not hold: with a mapping keyed only on
     non-`unknown` labels actually present in a fold's full-history
     labels (where fold-local detection is all-`unknown`), the capped
     run must still bind — if it does not, the slice silently no-ops
     exactly as probed.
  4. With `impact_coefficient=0`, setting the mapping changes returns
     (the §13 gate must hold end-to-end).
  5. Invalid rates stop failing fast at `cpcv_analysis` entry
     (pre-existing session-255 pin must stay green).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-265 paragraph; supersede the "remain
    reporting-only" sentence for the CPCV path only) — synthetic data
    only: (a) binding non-`unknown` mapping (no flat rate, no other
    regime dicts): capped `oos_returns` differ from unset AND every
    fold's `test_returns` recomputes independently via a direct
    `_calculate_strategy_returns` call (selected params, test window,
    full-history `regime_series`), with the discriminating
    precondition asserted (fold-local labels all `unknown`,
    full-history labels in the fold include mapped ones for at least
    the probed folds); (b) unset parity — omitted vs explicit `None`:
    `oos_returns` and per-fold `test_returns` byte-identical, plus a
    `git archive HEAD` pre-change comparison; (c)
    `impact_coefficient=0` gate parity. Invalid-rate fail-fast,
    capacity pins, and sweep-helper args-fallback parity are
    pre-existing session-255 pins in the same file and must stay green
    unchanged.
  - Run the caps file, both liquidity files (5 + 10), the three guard
    suites (`test_anti_vacuous_collection_guard.py`,
    `test_falsification_chain_inventory_regression.py`,
    `test_final_report_resolution_table_regression.py`), and the
    walk-forward capacity/monte_carlo/optimize subsets (42 / 16 / 15)
    — all must stay green at their current counts. `git diff --check`
    clean; `QUANT_ALLOW_HELDOUT` unset throughout.

## 16. Addendum (session 266) — out-of-sample threading of regime-aware participation scaling into the validation/test return calculation

- **Probe (session 266, synthetic `_walk_forward_data(periods=600)`,
  uniform 0.0001 rates over the five non-`unknown` labels present in the
  full-history series, impact 0.5, `validation_method="walk_forward"`):**
  `out_of_sample_validation` already has the parameter, fail-fast
  validation (`:7893-7906`), summary recording (`:8834`), the CLI flag on
  the out-of-sample subparser (`:14258`), and `run_out_of_sample`
  forwarding (session 256). Its **inner selection calls already forward**
  the mapping — `walk_forward_analysis` at `:8128` and `cpcv_analysis`
  at `:8161` — so after §§14–15 the Phase-1 selection returns already
  scale with each inner function's own train-split full-history series.
  The validation-window and test-window `estimate_capacity` calls
  (`:8286`, `:8400`) also already forward it (session 256). The actual
  §16 gap is only the two Phase-3/4 `_calculate_strategy_returns` calls
  (validation `:8258`, test `:8376`): they forward
  `max_participation_rate=` but not `regime_participation_rates=`, pass
  **no** `regime_series`, and the function computes no full-history
  series — so the regime-impact/cost dicts re-detect per window today.
  Probed: capped vs unset `test_returns` `.equals` (n=118) and identical
  validation aggregates (total return, Sharpe) — reporting-only for
  Phase 3/4, as expected pre-slice; `selected_params` identical capped
  vs unset in this probe. Both windows are discriminating: window-local
  detection is all-`unknown` (120 bars each, under the detector's 200-bar
  trend MA) while the causal full-history labels inside the validation
  window (`bull_high`/`bull_low`) and test window (`bull_high`/
  `bull_low`/`sideways_low`) are mapped.
- **Locked scope (smallest slice, mirroring §15):**
  1. Both Phase-3/4 `_calculate_strategy_returns` calls forward
     `regime_participation_rates=regime_participation_rates` next to
     `max_participation_rate=` and pass
     `regime_series=_oos_full_regime_series`.
  2. The causal full-history regime series is computed ONCE on the whole
     input `data` (`detect_combined_regime` on
     `_regime_panel_data(data)["close"]`, same convention as
     walk-forward `:1059-1071` / CPCV `:5478-5486`; the detector uses
     only bars up to each bar, so reindexing per window stays
     point-in-time correct) and passed to both calls. **Engagement
     decision (probe-checked): engaged only when
     `regime_participation_rates` is non-empty.** With the parameter
     unset the series stays `None`, `_calculate_strategy_returns`
     re-detects per window exactly as today, and every number is
     byte-identical — including runs that set
     `regime_impact_coefficients` / `regime_cost_multipliers` without
     participation rates (their per-window re-detection behavior is
     unchanged, deliberately not "fixed" in this slice). When the
     mapping IS set, the shared `regime_series` also governs the
     impact/cost dicts in the Phase-3/4 calls of that opted-in run
     (full-history labels instead of per-window re-detection),
     consistent with the walk-forward/CPCV paths; recorded here rather
     than silently implied. Detection failure falls back to `None`
     (window-local re-detection), same as walk-forward/CPCV.
     **Double-engagement checked:** the inner Phase-1 calls are
     untouched — each inner function computes its series on the
     train split it receives and scales its own returns once; §16 adds
     exactly one scaling application in each Phase-3/4 call. No return
     is scaled twice.
  3. `out_of_sample_validation` docstring: behavioral sentence replaces
     "Reporting-only" in the `regime_participation_rates` entry
     (validation/test positions and returns scaled when opted in; no
     return change at `impact_coefficient=0`).
  4. Out-of-sample subparser `--regime-participation-rates` help
     amended: the out-of-sample path also scales positions in the
     validation/test return calculation. The other subparsers' help
     untouched (optimize / Monte-Carlo still reporting-only).
  5. No signature, validation, summary-key, detector, threshold, or
     CLI-default changes; no optimize/MC/`run_backtest.py` forwarding.
     The capacity sites (`:8286`, `:8400`, whole-sample summary) already
     forward the mapping (session 256) and are untouched — including
     their window-local detection behaviour in this slice.
- **Out of scope (recorded, not silently dropped):** forwarding into
  the `_calculate_strategy_returns` calls of
  `parameter_optimization` (`:2113` region), the Monte-Carlo paths
  (`:12374`, `:12909` pre-§15 numbering), `run_backtest.py`, and the
  `_window_book_capacity` / `_window_book_diagnostic` measurement calls
  in this function — each a following staged slice with its own
  addendum (optimize next, per session 265's ordering). Also out of
  scope: engaging the full-history series in this function for
  impact/cost dicts when participation rates are unset (would change
  published numbers; requires its own pre-registered slice if ever
  wanted), and any capacity-site series change. No V65;
  `QUANT_ALLOW_HELDOUT` stays unset. Real data only for evaluations —
  this slice is pinned on synthetic data only.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. With `regime_participation_rates=None`/omitted, any out-of-sample
     return, validation aggregate, test return, selected param, or
     capacity differs from the pre-change run on the same inputs
     (byte-identical regression, verified against a `git archive HEAD`
     scripts copy, not only omitted-vs-None).
  2. A binding regime rate does not change `test_returns` or the
     validation aggregates vs unset, or a window's recorded returns do
     not reproduce an independent direct `_calculate_strategy_returns`
     call for the selected params on that window with the mapping
     forwarded and `regime_series` = causal full-history labels (test:
     `test_returns` `.equals`; validation: recorded total return /
     Sharpe / volatility / observation count recomputed from the
     direct call).
  3. The engagement does not hold: with a mapping keyed only on
     non-`unknown` labels actually present in a window's full-history
     labels (where window-local detection is all-`unknown`), the capped
     run must still bind in both windows — if it does not, the slice
     silently no-ops exactly as probed.
  4. With `impact_coefficient=0`, setting the mapping changes returns
     (the §13 gate must hold end-to-end).
  5. Invalid rates stop failing fast at `out_of_sample_validation`
     entry (pre-existing session-256 pin must stay green).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-266 paragraph; supersede the "remain
    reporting-only" sentence for the out-of-sample path only) —
    synthetic data only: (a) binding non-`unknown` mapping (no flat
    rate, no other regime dicts): capped `test_returns` differ from
    unset AND both windows recompute independently via direct
    `_calculate_strategy_returns` calls (selected params, that window,
    full-history `regime_series`; validation aggregates recomputed
    from the direct call), with the discriminating precondition
    asserted (window-local labels all `unknown` in both windows,
    full-history labels in each window include mapped ones); (b) unset
    parity — omitted vs explicit `None`: `test_returns` and validation
    aggregates byte-identical, plus a `git archive HEAD` pre-change
    comparison; (c) `impact_coefficient=0` gate parity. Invalid-rate
    fail-fast, capacity pins, sweep-helper, and CLI pins are
    pre-existing session-256 pins in the same file and must stay green
    unchanged.
  - Run the caps file, both liquidity files (5 + 10), the three guard
    suites (`test_anti_vacuous_collection_guard.py`,
    `test_falsification_chain_inventory_regression.py`,
    `test_final_report_resolution_table_regression.py`), and the
    walk-forward capacity/monte_carlo/optimize subsets (42 / 16 / 15)
    — all must stay green at their current counts. `git diff --check`
    clean; `QUANT_ALLOW_HELDOUT` unset throughout.

## 17. Addendum (session 267) — optimize threading of regime-aware participation scaling into the per-combination return calculation

- **Probe (session 267, synthetic `_walk_forward_data()` periods=500,
  uniform 0.0001 rates over the four non-`unknown` labels present in the
  full-history series (`bear_high`, `sideways_high`, `bull_high`,
  `bull_low`; 199 `unknown` bars), impact 0.5 via `_optimize_common`):**
  `parameter_optimization` already has the parameter, fail-fast
  validation (`:1992-2005`), per-combo result recording (`:2125-2129`,
  `:2155-2159`), the CLI flag on the optimize subparser (`:14232`), and
  its single per-combo `estimate_capacity` call (`:2110-2118`) already
  forwards the mapping (session 257). Its single
  `_calculate_strategy_returns` call (`:2077`, assignment-anchored:
  `returns = _calculate_strategy_returns(data, signals, ...)`) forwards
  `max_participation_rate=` but not `regime_participation_rates=` and
  passes no `regime_series`. Probed pre-change: all 4 combos' Sharpe
  and total return identical capped vs unset (e.g. fast 3 / slow 10:
  Sharpe -0.014221388285415625, total 0.024678003612903066 in both)
  while capacity binds 10x (64,980.245917006556 vs 649,802.4591700656)
  — reporting-only for the ranking return, as expected pre-slice.
  Unlike §§15–16, optimize calls the return calculation on the **whole
  input `data`** (normalized/sorted at `:2008-2025`), not on a short
  window sliced from a longer history.
- **Engagement decision (probe-checked, single-asset and panel):**
  forwarding the mapping alone already binds on whole single-asset
  data — a direct `_calculate_strategy_returns` call (fast 3 / slow 10
  signals, whole 500-bar data) with the mapping forwarded but no
  `regime_series` is `.equals` to the same call with
  `regime_series=` the causal full-history labels (n=498), and differs
  from unset (total 0.07577247075851612 vs 0.024678003612903066),
  because the internal detection then runs on the whole history, not a
  <200-bar window. For a probed BBB-first dict panel (BBB down-trend,
  AAA up-trend, 500 bars), `_regime_panel_data(panel)["close"]`,
  `build_market_model(panel)["close"].iloc[:, 0]`, and the
  `estimate_capacity` first-column close are all the **same** first
  asset (BBB; labels `bear_high` 210 / `bear_low` 91 / `unknown` 199),
  and forwarded-without-series equals forwarded-with-series there too.
  §17 nonetheless engages the series, mirroring §§14–16 exactly:
  consistency of the first-asset convention across paths, and an
  explicit recomputable pin. The series is computed **once, before the
  combo loop, never inside it** — the per-combo body (including the
  `_window_takes_position` inert/flat precheck at `:2066-2075`) sits
  inside a `try/except: continue` (`:2050`, `:2199-2200`), so computing
  it per combo would repeat the detector per combination and a failure
  there would silently skip combos. Placement is after data
  normalization/sort, so dict panels are already MultiIndex panels.
- **Panel limitation discovered by the probe (recorded, not in §17
  scope):** on a MultiIndex panel, neither the forwarded regime mapping
  nor the pre-existing flat `max_participation_rate=` /
  `max_impact=` scaling changes `_calculate_strategy_returns` output at
  all (manual alternating signal, BBB/AAA panel, rate 0.00001: capped
  `.equals` unset in both cases), while the same flat cap binds on
  single-asset data. Root cause is in the shared calculator's
  participation block (`:3972-3979`): `_participation_rate_series *
  adv_notional` multiplies a date-indexed `Series` by a symbol-columned
  `DataFrame`, which pandas aligns on the symbol columns and yields
  all-NaN (the subsequent `/ equity` has the same shape mismatch);
  `scale_factor.fillna(1.0)` then silently trades everything in full.
  The same alignment shape sits in the `max_impact` block
  (`:3857-3884`). `estimate_capacity` is unaffected (Series×Series
  after `reindex`), which is why panel capacities bind while panel
  returns do not. §17 therefore makes **no panel binding claim**; the
  alignment fix in `_calculate_strategy_returns` is a separate staged
  slice (next task after §17) with its own addendum, because it changes
  opted-in panel numbers on every already-threaded path (§§13–16) at
  once. Unset runs are unaffected by that future fix (the block is
  skipped), so staging it after §17 costs nothing.
- **Short-input limitation (recorded):** whole optimize inputs shorter
  than the detector's 200-bar trend MA detect all-`unknown` even on the
  full series (probed: 100 bars, capped `.equals` unset on a direct
  whole-data call). Unlike §§15–16 there is no longer history in the
  input to draw labels from, so §17 cannot and does not rescue that
  case — pre-existing detector limit, unchanged.
- **Locked scope (smallest slice, mirroring §16):**
  1. Optimize's single `_calculate_strategy_returns` call forwards
     `regime_participation_rates=regime_participation_rates` next to
     `max_participation_rate=` and passes
     `regime_series=_opt_full_regime_series`.
  2. `_opt_full_regime_series` is computed ONCE before the combo loop
     on the whole normalized input `data` (`detect_combined_regime` on
     `_regime_panel_data(data)["close"]`). **Engagement gate: only when
     `regime_participation_rates` is non-empty.** Unset → series stays
     `None`, mapping forwards as `None`, and every number is
     byte-identical — including runs that set
     `regime_impact_coefficients` / `regime_cost_multipliers` without
     participation rates (their whole-data re-detection is unchanged).
     When the mapping IS set, the shared series also governs the
     impact/cost dicts in that combo's return call (probed equal to
     whole-data re-detection on single-asset and the probed panel);
     recorded here rather than silently implied. Detection failure
     falls back to `None` (internal whole-data detection), same as
     §§15–16.
  3. `parameter_optimization` docstring: behavioral sentence replaces
     "Reporting-only" in the `regime_participation_rates` entry
     (per-combo positions and returns scaled when opted in; no return
     change at `impact_coefficient=0`).
  4. Optimize subparser `--regime-participation-rates` help amended:
     the optimize path also scales positions in each combination's
     return calculation. The other subparsers' help untouched
     (Monte-Carlo still reporting-only for its **direct** return calls,
     see spillover below).
  5. No signature, validation, result-key, detector, threshold, or
     CLI-default changes; no Monte-Carlo direct-call or
     `run_backtest.py` forwarding; per-combo capacity call untouched
     (already forwards the mapping, session 257). **Spillover
     recorded:** `_monte_carlo_sweep_coefficient` (`:12442` region) and
     `run_monte_carlo` already forward the mapping into their internal
     `parameter_optimization` calls (session 258), so after §17 a
     Monte-Carlo run with a grid searched will rank/scale its internal
     optimize combos when opted in, while its two direct
     `_calculate_strategy_returns` base-return calls (`:12442`,
     `:12977`) remain reporting-only until their own slice — the same
     staged pattern as OOS Phase-1 in §16.
- **Out of scope (recorded, not silently dropped):** the
  `_calculate_strategy_returns` panel-alignment fix above (own
  addendum, next); Monte-Carlo direct return calls (`:12442`,
  `:12977`); `run_backtest.py`. No V65; `QUANT_ALLOW_HELDOUT` stays
  unset. Real data only for evaluations — this slice is pinned on
  synthetic data only.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. With `regime_participation_rates=None`/omitted, any combo Sharpe,
     total return, capacity, or ranking order differs from the
     pre-change run on the same inputs (byte-identical regression,
     verified against a `git archive HEAD` scripts copy, not only
     omitted-vs-None).
  2. A binding regime rate does not change per-combo Sharpe/total
     returns vs unset, or a combo's recorded Sharpe/total does not
     reproduce an independent direct `_calculate_strategy_returns`
     call for that combo's params on the whole data with the mapping
     forwarded and `regime_series=` causal full-history labels
     (Sharpes are recomputed from the direct returns with the same
     excess-return formula the production loop uses).
  3. The engagement does not hold on single-asset whole data: with a
     mapping keyed only on non-`unknown` labels present in the
     full-history series, the capped run must bind — if it does not,
     forwarding+series silently no-ops exactly as probed pre-slice.
     (Panel inputs are explicitly excluded from this criterion until
     the alignment-fix slice; criteria 1/2/4/5 still apply there.)
  4. With `impact_coefficient=0`, setting the mapping changes returns
     (the §13 gate must hold end-to-end).
  5. Invalid rates stop failing fast at `parameter_optimization` entry
     (pre-existing session-257 pin must stay green).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-267 paragraph; supersede the "remain
    reporting-only" sentence for the optimize path only) — synthetic
    data only: (a) binding non-`unknown` mapping (no flat rate, no
    other regime dicts): capped per-combo Sharpe/total differ from
    unset AND every combo recomputes independently via a direct
    `_calculate_strategy_returns` call (that combo's params, whole
    data, full-history `regime_series`), with the discriminating
    precondition asserted (full-history labels include mapped ones;
    whole-data detection yields them); (b) unset parity — omitted vs
    explicit `None`: per-combo Sharpe/total/capacity and ranking
    byte-identical, plus a `git archive HEAD` pre-change comparison;
    (c) `impact_coefficient=0` gate parity. Invalid-rate fail-fast,
    capacity pins, sweep-helper, and CLI pins are pre-existing
    session-257 pins in the same file and must stay green unchanged.
  - Run the caps file, both liquidity files (5 + 10), the three guard
    suites (`test_anti_vacuous_collection_guard.py`,
    `test_falsification_chain_inventory_regression.py`,
    `test_final_report_resolution_table_regression.py`), and the
    walk-forward capacity/monte_carlo/optimize subsets (42 / 16 / 15)
    — all must stay green at their current counts (`monte_carlo`
    subset stays green because its pins run unset or mocked).
    `git diff --check` clean; `QUANT_ALLOW_HELDOUT` unset throughout.

## 18. Panel-alignment fix in `_calculate_strategy_returns` (session 268)

- **Probe (session 268, synthetic BBB-first dict panel, 120 bars,
  alternating block signal, `_CALC_COMMON` economics):** pre-change,
  on the panel every cap path is a silent no-op — flat
  `max_participation_rate=1e-5` capped `.equals` unset, `max_impact=1e-6`
  (linear) capped `.equals` unset, and `max_impact` (sqrt, compared
  against a same-model unset control) capped `.equals` unset — while
  the identical caps on the single-asset AAA frame all bind (not
  `.equals`). Root cause, as recorded in §17: in the shared
  calculator the `max_impact` block (`walk_forward.py:3904-3906`)
  divides a symbol-columned `adv_notional` DataFrame by a date-indexed
  `equity` Series, and the participation block (`:4003`) multiplies a
  date-indexed `_participation_rate_series` by that DataFrame and
  divides by `equity` again. Pandas aligns a Series operand against
  the DataFrame's columns, so every operand is all-NaN (probed: NaN
  fraction 1.0 for both shapes; `.div(..., axis=0)` → 0.0), the panel
  `mean(axis=1)` is NaN, and `scale_factor.fillna(1.0)` trades
  everything in full. `estimate_capacity` is unaffected (Series×Series
  after `reindex`), which is why panel capacities bound while panel
  returns did not. Same-shape audit: `utils.py:2089-2107` is
  DataFrame/DataFrame (unaffected); `run_backtest.py:571-575,606-608`
  already uses `.div(equity, axis=0)` (the precedent this slice
  mirrors). Monte-Carlo direct return calls and `run_backtest.py`
  remain reporting-only — untouched here.
- **Locked scope (smallest slice):** fix alignment only, in exactly
  the two blocks of `_calculate_strategy_returns`. Decision (b) from
  session 267's handoff — broadcast along rows — over (a) averaging
  per-asset scale factors: the pre-existing intended panel semantics,
  stated in the code comment ("take the mean across assets since
  `target_positions` is a scalar (net exposure) in panel mode") and
  already shipped in `run_backtest.py`, is the mean across assets of
  the per-asset `max_change`. Changing the aggregation would change
  the methodology, not repair a defect. Concretely:
  1. `max_impact` block: `adv_notional / equity` →
     `adv_notional.div(equity, axis=0)` (both linear and sqrt forms;
     scalar factors and operand order otherwise unchanged).
  2. Participation block: `(_participation_rate_series * adv_notional)
     / equity` → `adv_notional.mul(_participation_rate_series,
     axis=0).div(equity, axis=0)`.
  3. The panel `mean(axis=1)` reductions and `fillna(1.0)` stay as-is.
  No signature, validation, detector, threshold, result-key, or
  CLI-default changes. This changes opted-in panel numbers on every
  already-threaded path (§§13–17) at once; unset runs skip both blocks
  and are unaffected — stated here rather than discovered later.
- **Out of scope (recorded, not silently dropped):** Monte-Carlo
  direct return calls (`:12442`, `:12977` region); `run_backtest.py`
  forwarding. No V65; `QUANT_ALLOW_HELDOUT` stays unset. Real data
  only for evaluations — this slice is pinned on synthetic data only.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. With no cap set (`max_impact`/`max_participation_rate`/
     `regime_participation_rates` all unset), any panel or
     single-asset return series differs from the pre-change run on
     the same inputs (`git archive HEAD` scripts copy, byte-identical
     `.equals`).
  2. Single-asset capped runs (flat cap, regime mapping, `max_impact`
     linear and sqrt) differ from the pre-change run on the same
     inputs (`.equals` against the archived copy): `axis=0` on
     Series×Series must be arithmetically identical to `/`, `*`.
  3. A binding panel cap (flat, regime-mapped, or `max_impact`
     linear/sqrt) does not change panel returns vs unset, or the
     capped panel returns do not reproduce an independent per-bar
     recomputation from raw bars using the mean-across-assets
     `max_change` (the §13 independent-loop pattern, panel form).
  4. With `impact_coefficient=0`, setting a panel cap changes returns
     (the §13 gate must hold on panels too).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the
    module docstring with a session-268 paragraph superseding §17's
    panel-limitation sentence for the return calculator) — synthetic
    data only: (a) panel flat cap binds + independent recomputation;
    (b) panel regime-mapped cap binds (explicit causal
    `regime_series`) and equals the uniform-flat panel result on the
    same panel; (c) panel `max_impact` binds under both impact models
    + independent recomputation; (d) panel unset parity (omitted vs
    explicit `None`) and `impact_coefficient=0` gate parity.
    Pre-existing caps pins (64), both liquidity files (5 + 10), the
    three guard suites (10), and the walk-forward
    capacity/monte_carlo/optimize subsets (42 / 16 / 15) must stay
    green at their current counts. `git diff --check` clean;
    `QUANT_ALLOW_HELDOUT` unset throughout.

## 19. Monte Carlo direct-call threading (session 269)

- **Probe (session 269, synthetic data only):** both Monte Carlo
  direct base-return calls are whole-data calls — the sweep helper's
  `_calculate_strategy_returns(data, ...)` (`walk_forward.py:12468`)
  receives the whole loaded frame/panel that `run_monte_carlo` passes
  at every sweep branch, and the single-run call (`:13003`) uses the
  same whole `data` — so no short-window rescue is needed. Forwarding
  the mapping with a causal full-history `regime_series` binds on
  single-asset whole data (400-bar `_mixed_regime_data`, uniform
  non-`unknown` rate 1e-5: capped ≠ unset; the calculator's internal
  whole-history detection `.equals` the explicit series) and, post-§18,
  on a 400-bar dict panel (binds with and without the explicit series;
  a 120-bar panel is all-`unknown` and correctly does not bind).
  Pre-slice the sweep is reporting-only end-to-end: on
  `_walk_forward_data` (500 bars) a uniform `_ALL_REGIME_LABELS` rate
  of 1e-4 binds sweep capacity (64972.5 vs 649725.1 unset) while sweep
  Sharpe/total are identical capped vs unset. Both call sites forward
  `max_participation_rate=`/`max_impact=` but not
  `regime_participation_rates=`/`regime_series=`; their internal
  `parameter_optimization` calls already scale since §17.
- **Locked scope (smallest slice, mirroring §§14–17):**
  1. `_monte_carlo_sweep_coefficient`: compute the causal full-history
     regime series once per helper call (first-asset close via
     `_regime_panel_data`, gated on the resolved mapping being
     non-empty — unset leaves it `None`), and forward
     `regime_participation_rates=` + `regime_series=` into the
     `:12468` direct call. Its docstring's "reporting-only" sentence
     is superseded for this path.
  2. `run_monte_carlo`: compute the same series once after the mapping
     is parsed (`:12695` region, gated identically; sweep branches
     keep delegating to the helper, which computes its own), and
     forward both kwargs into the `:13003` direct call.
  3. Amend only the monte-carlo subparser's
     `--regime-participation-rates` help to state the direct-call
     scaling. No signature, validation, detector, threshold,
     result-key, or CLI-default changes.
  Stated spillover: the sweep coefficient's base returns feed the
  Deflated Sharpe correction and Monte Carlo resampling, and the
  single-run base returns feed the same — so opted-in MC summaries
  (Sharpe, total return, drawdown, ruin probability, DSR) will move
  when the mapping is set, exactly as opted-in optimize summaries
  moved under §17. Unset runs are unaffected.
- **Out of scope (recorded, not silently dropped):** `run_backtest.py`
  forwarding (its return calculation remains reporting-only; own
  slice); threading `regime_series` through the six sweep-helper call
  branches in `run_monte_carlo` (the helper computes it from the
  whole `data` it already receives). No V65; `QUANT_ALLOW_HELDOUT`
  stays unset. Real data only for evaluations — pinned on synthetic
  data only.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. With the mapping unset, any MC base-return series or sweep/single
     -run summary differs from the pre-change run on the same inputs
     (omitted-vs-`None` in-repo, plus a `git archive HEAD` byte-parity
     check out-of-band).
  2. With a binding mapping (uniform rate over every detector label,
     precondition asserted by an independent direct recomputation on
     the captured signals), the sweep helper's or `run_monte_carlo`'s
     direct call does not receive/apply the mapping — captured kwargs
     must carry the rates and a non-`None` causal `regime_series`
     equal to `detect_combined_regime` on the first-asset close, and
     opted-in sweep metrics must differ from unset.
  3. The panel form does not bind on a 400-bar panel (post-§18
     whole-data behaviour proved in the probe): a MultiIndex panel
     (the CLI-loaded form) must engage the causal first-asset series
     and bind; a dict panel binds via the calculator's internal
     whole-history detection with `regime_series=None` (the §§14–17
     `_regime_panel_data` dict convention, unchanged here).
  4. With `impact_coefficient=0`, setting the mapping changes the MC
     base returns (the §13 gate must hold end-to-end; the flat-cap
     form still raises at calculator validation, pre-existing, so the
     gate pin uses the regime mapping).
  5. Invalid rates stop failing fast at the existing parse sites
     (session-258 CLI pin must stay green unchanged).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the
    module docstring with a session-269 paragraph superseding the
    session-258 "never to the return calculation" note for the Monte
    Carlo direct calls only) — synthetic data only: (a) sweep-helper
    capture + binding (single-asset and panel) with independent
    recomputation from captured signals; (b) `run_monte_carlo`
    single-run capture (opted-in kwargs + causal series; unset →
    `None`/`None`); (c) unset parity (omitted vs explicit `None`)
    at the sweep row; (d) `impact_coefficient=0` gate parity via the
    sweep helper.
  - Probed spillover on existing pins before editing: no
    `test_walk_forward.py` pin sets regime rates on the MC path (the
    `monte_carlo` subset runs unset or flat-cap, both unchanged); the
    caps-file MC pins assert capacities, config recording, and unset
    parity — all preserved. Run the caps file, both liquidity files
    (5 + 10), the three guard suites (10), and the walk-forward
    capacity/monte_carlo/optimize subsets (42 / 16 / 15) — all must
    stay green at their current counts. `git diff --check` clean;
    `QUANT_ALLOW_HELDOUT` unset throughout.

## 20. run_backtest.py direct-return threading (session 270)

- **Probe (session 270, synthetic data only):** `run_backtest()`
  (`run_backtest.py:290`) computes returns inline
  (`positions * raw_returns - costs`, `:762`) and already scales
  positions for opt-in `max_impact` (net-exposure `:564-586`, book
  `:593-629`), but never for the participation caps: on
  `_walk_forward_data` (500 bars, sma 5/20, impact 0.5) a uniform
  all-labels rate of 1e-4 (and 1e-5, and last-regime-only 1e-4)
  binds reported capacity 10x (64980.2 vs 649802.5 unset) while
  `returns` are `.equals` capped vs unset — reporting-only, exactly
  the §19 pre-slice Monte Carlo shape. Dict-panel and MultiIndex
  panel direct calls both run (400-bar `_panel_dict`). The basket
  capacity estimate (`:990`) is frame-only (no positions), so
  capacity pins are unaffected by return scaling; book capacity
  (`:1028`) reads `held_book`, untouched by a net-exposure gate.
  Detector labels present on the probe window: `bear_high`,
  `bull_high`, `bull_low`, `sideways_high`, `unknown`; at 1e-4,
  `max_change = rate * ADV_notional / equity` (~0.59) is below the
  sma flip magnitude 2.0, so the cap binds on flip bars.
- **Locked scope (smallest slice, mirroring §§13/§19):**
  1. In `run_backtest()`, after the fail-fast mapping parse
     (`:449`), engage the causal regimes when the mapping is
     non-empty and `regimes is None` (first-asset close via the
     market-model `close`, `detect_combined_regime`, reindexed to
     `raw_returns.index` — the `:400-408` convention, reused when
     already detected for impact/cost legs so those paths are
     unchanged). Unset mapping leaves `regimes` exactly as before.
  2. Add a participation scaling block immediately after the
     `max_impact` block (before borrow/funding costs), gated on:
     mapping series built (below), `args.impact_coefficient > 0`,
     `volume is not None`, and `held_book is None` (net-exposure
     only — the calculator's book path likewise does not scale
     `held_book` for participation caps). Series via
     `utils.regime_participation_rate_series(regimes, mapping,
     index=raw_returns.index, default=max_participation_rate)`
     (unmapped regimes fall back to the flat rate, calculator
     semantics when a mapping is present). Scaling arithmetic
     mirrors the calculator block (`walk_forward.py:3998-4020`)
     verbatim incl. post-§18 `axis=0` broadcasts and panel
     `mean(axis=1)`: `equity = initial_capital * (1 +
     raw_returns).cumprod()`, rolling ADV notional, per-bar
     `max_change`, `scale_factor` clip/fillna, direction-preserving
     reconstruction seeded at the first valid position. This block
     runs after `max_impact` scaling, mirroring calculator order
     (max_impact block, then participation block).
  3. Amend only `run_backtest.py`'s `--regime-participation-rates`
     help to state the direct-return scaling. No signature,
     validation, detector, threshold, result-key, or CLI-default
     changes. Sweep paths inherit the scaling through their
     existing `run_backtest()` calls (raw-string propagation pinned
     in §10 stays).
  Stated spillover: opted-in `run_backtest()` returns (hence
  metrics, trades, equity, tear sheet/CSV rows and sweep rows)
  move when the mapping is set. Three §10 pins asserting
  reporting-only parity are superseded by this addendum:
  `test_run_backtest_unset_regime_rates_leave_capacities_unchanged`
  (total_return/sharpe equality), `test_run_backtest_direct_records_
  config_and_trend` (returns equality), and
  `test_run_backtest_sweep_propagates_regime_participation_rates`
  (CLI sweep return parity). Their capacity/config/recording
  assertions stand unchanged. Unset runs are unaffected.
- **Out of scope (recorded, not silently dropped):** flat-only
  `max_participation_rate` scaling in `run_backtest.py` (remains
  reporting-only there — a pre-existing asymmetry vs the
  calculator, unchanged by this slice; own slice if pursued);
  book-mode participation scaling (neither entry point scales
  `held_book` for participation caps today). No V65;
  `QUANT_ALLOW_HELDOUT` stays unset. Real data only for
  evaluations — pinned on synthetic data only.
- **Falsification criteria for this slice:** falsified (must not
  ship as-is) if any of:
  1. With the mapping unset, any `run_backtest()` return series
     differs from the pre-change run on the same inputs (omitted
     vs explicit `None` in-repo, plus a `git archive HEAD`
     byte-parity check out-of-band).
  2. With a binding mapping (uniform rate over every detector
     label, binding precondition asserted by independent
     recomputation), capped `returns` `.equals` unset, or the
     independent recomputation of the capped pipeline (signals →
     shifted positions → participation scaling → costs via
     `utils.market_impact_cost`) disagrees with `run_backtest()`.
  3. The panel forms (dict and MultiIndex, 400 bars) do not bind:
     capped panel returns must differ from unset.
  4. With `impact_coefficient=0`, setting the mapping changes
     `run_backtest()` returns (the §13 gate end-to-end; gate pin
     uses the regime mapping, flat-cap form raises at calculator
     validation — in this file the flat cap does not raise, so
     the gate is asserted on scaling absence only).
  5. Invalid rates stop failing fast at the existing parse site
     (§10 CLI pin must stay green unchanged), or reported capacity
     moves from its §10 recomputed values (frame-only estimate).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` — extend the
    module docstring with a session-270 paragraph superseding the
    §10 reporting-only notes for `run_backtest.py`; update the
    three superseded pins above (parity assertions become
    binding assertions with preconditions; everything else in
    them unchanged); add §20 pins: (a) direct single-asset
    binding + independent pipeline recomputation; (b) dict-panel
    and MultiIndex-panel binding; (c) unset omitted-vs-`None`
    parity; (d) impact-0 gate parity.
  - Run the caps file, both liquidity files (5 + 10), the three
    guard suites (10), `test_run_backtest.py`, and the
    walk-forward capacity/monte_carlo/optimize subsets
    (42 / 16 / 15) — all must stay green (caps count grows by the
    new pins only). `git diff --check` clean;
    `QUANT_ALLOW_HELDOUT` unset throughout. Pre-existing §19
    fixture defect found this session (`test_run_monte_carlo_
    direct_call_forwards_mapping` missing `args.output`) is fixed
    test-only as part of verifying HEAD; no production change.

---

## 21. Flat-cap run_backtest scaling slice (session 271)

**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe finding (verified, not assumed):** `run_backtest.py` already scales
  net-exposure positions for a regime mapping (§20), gated on `impact_coefficient >
  0 and volume is not None and held_book is None`. The flat
  `max_participation_rate` (set without a regime mapping) still leaves returns
  `.equals` unset on the run_backtest path — it only caps the reported
  capacity (the `estimate_capacity` call). Meanwhile
  `_calculate_strategy_returns` (the shared calculator) has, since §13, a
  fallback that builds a constant flat series on `raw_returns.index` when the
  mapping is absent but the flat rate is set (lines 3991-3996 in
  `walk_forward.py`), and scales positions under the same gates. That asymmetry
  (calculator scales flat cap, run_backtest does not) is the gap this slice
  closes.
- **Gaps this slice closes (extend the §20 block in `run_backtest.py`):**
  1. After the `if regime_participation_rates:` block that builds the mapped
     series, add the calculator's fallback: when `_participation_rate_series
     is None and max_participation_rate is not None`, construct
     `pd.Series(float(max_participation_rate), index=raw_returns.index,
     name="regime_participation_rate")`. This mirrors `walk_forward.py:3991-3996`
     exactly.
  2. Detection-failure with mapping+flat: if `regime_participation_rates` is
     provided but regime detection fails (so `regime_participation_rate_series`
     returns `None`), the same fallback to the flat series applies (calculator
     semantics: the helper returns `None` when regimes is `None`, and the
     fallback then activates).
  3. The existing gate (`impact_coefficient > 0 and volume is not None and
     held_book is None`) and the scaling arithmetic (mirroring
     `walk_forward.py:3998-4020` verbatim, incl. post-§18 `axis=0` broadcasts
     and panel `mean(axis=1)`) stay unchanged — the flat series simply
     activates the same block.
  4. Amend only `run_backtest.py`'s `--max-participation-rate` help to state
     that the flat rate also scales positions in the return calculation when
     `--impact-coefficient > 0` and volume is available (net-exposure pricing).
     The `--regime-participation-rates` help is untouched (§20 already covers
     the mapped-path wording).
- **Out of scope (recorded, not silently dropped):** book-mode participation
  scaling (neither entry point scales `held_book` for participation caps);
  `max_impact` scaling (already active on both paths, unchanged); any
  CLI/default/detector/threshold changes. No V65; `QUANT_ALLOW_HELDOUT` stays
  unset. Real data only for evaluations — this slice is pinned on synthetic
  data only.
- **Falsification criteria for this slice:** falsified (must not ship as-is)
  if any of:
  1. With `max_participation_rate` set and no regime mapping,
     `run_backtest()` returns differ from unset (byte-identical regression
     fails) OR a binding flat rate does not change returns vs unset OR the
     capped returns do not reproduce an independent per-bar recomputation from
     raw bars (signals → shifted positions → flat participation scaling →
     costs via `utils.market_impact_cost`).
  2. With `regime_participation_rates` set but detection failing (or a window
     where the helper returns `None`), the flat fallback activates and the
     capped returns reproduce the independent recomputation using the flat
     rate.
  4. With `impact_coefficient=0`, setting the flat rate does not change
     returns (the §13 gate must hold end-to-end).
  5. Invalid flat rates (zero/negative/non-finite) are rejected fail-fast at
     the existing validation site (pre-existing pin must stay green).
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-271 paragraph superseding the §20 flat-only
    reporting-only note for `run_backtest.py`) — synthetic data only: (a)
    binding flat `max_participation_rate` alone (no mapping) on
    `_walk_forward_data`: capped returns differ from unset AND independent
    recomputation from raw bars matches the function output; (b) mapping set
    but regimes detection fails (probed via `regimes=None` injection) — flat
    fallback activates and capped returns match independent recomputation
    using the flat rate; (c) unset parity (omitted vs explicit `None`) and
    `impact_coefficient=0` gate parity; (d) invalid flat rate rejection.
  - Search `test_run_backtest.py` and the caps file for pins that set a flat
    rate on the run_backtest path and assert return parity (the opt-in guard
    suites passed in §20 but may pin capacity-only behaviour); pre-register
    every superseded pin before editing.
  - Run the caps file (75), both liquidity files (5 + 10), the three guard
    suites (10), `test_run_backtest.py`, and the walk-forward
    capacity/monte_carlo/optimize subsets (42 / 16 / 15) — all must stay
    green at their current counts (new pins add to caps only; superseded
    pins are updated in-place). `git diff --check` clean;
    `QUANT_ALLOW_HELDOUT` unset throughout. Pre-existing §19 fixture defect
    is already fixed test-only; no production change.

---

## 22. Addendum (session 272 follow-on) — book-mode participation scaling in `run_backtest.py`

**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md` ("One precise next task").

**Status:** IMPLEMENTED AND VERIFIED — this addendum was pre-registered in
session 272 and implemented in the same session (verified here). The calculator
(`walk_forward.py`) book path remains untouched here; it is the follow-on
slice §23.

- **Probe finding (verified, not assumed):** the §20/§21 participation block
  in `run_backtest.py` (`:643-693`, as landed by sessions 270/271) is gated on
  `held_book is None` (`:671`), so when `panel_pricing="book"` produces a
  non-`None` `held_book` (`:500-506`) neither a flat `max_participation_rate`
  nor a regime mapping scales the held book. `held_book` is therefore the
  single source of truth for the book-mode return (`book_return_from_held`,
  `:510-511`) and the book-mode cost basis (`:703-740`), yet neither is
  participation-capped. Only `run_backtest.py`'s own `max_impact` book block
  (`:605-641`) scales `held_book` per-asset weight changes; its participation
  block skips book mode entirely. Book-mode caps are therefore a no-op on
  both entry points today (the calculator's participation block scales net
  `positions` only and builds `held_book` afterwards from unscaled
  `book_weights`).

- **Gap this slice closes (smallest slice, `run_backtest.py` only):**
  1. Extend the §20/§21 participation block so that when `held_book is not
     None` it scales held-book per-asset weight changes under the same
     series/gates (impact > 0, volume present, impact_coefficient > 0),
     mirroring this file's own `max_impact` book block (`:620-641`):
        - Series: `_participation_rate_series` already built by the
          §20/§21 block (mapped series via
          `regime_participation_rate_series(regimes, mapping,
          index=raw_returns.index, default=max_participation_rate)`, or the
          flat-series fallback when detection fails / no mapping but a flat
          rate is set) — reused verbatim, no second build.
        - Per-asset `max_dw = rate(t) * ADV_notional_i(t) / equity(t)` with
          `axis=0` broadcast of the date-indexed rate series
          (`adv_notional.mul(rate_series, axis=0).div(equity, axis=0)`),
          `unscaled_dw = held_book.diff().abs()`, `max_dw` reindexed to
          `held_book` index/columns.
        - Scale factor `(max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)`,
          `scaled_dw = unscaled_dw * scale_factor`.
        - Direction-preserving reconstruction seeded at the first valid
          held-book row: `scaled_book.iloc[i] =
          scaled_book.iloc[i-1] + sign(held_book.diff().iloc[i]) *
          scaled_dw.iloc[i]`, then `held_book = scaled_book` and
          `book_returns = book_return_from_held(held_book, close)`.
     Placed **after** the `max_impact` book block (`:605-641`) and inside
     the same participation gate, mirroring calculator order (max_impact
     block, then participation block). The block remains gated `held_book is
     None` for the net-exposure `positions` path; a second, book-side branch
     handles `held_book is not None`.
  2. Amend only `run_backtest.py`'s `--max-participation-rate` help (and the
     `--regime-participation-rates` help if wording is book-mode silent) to
     state that the rate also scales held-book per-asset weight changes under
     book pricing when impact > 0 and volume is available. No signature,
     validation, detector, threshold, CLI-default, or result-key changes.
  3. `results["config"]` already records `regime_participation_rates` and
     `max_participation_rate` (`:969-970`); no new recording key is needed
     for this path.

- **Out of scope (recorded, not silently dropped):** calculator
  `walk_forward.py` book-mode scaling (`_calculate_strategy_returns`
  builds `held_book` after net scaling at `:4033`; its participation block
  scales net `positions` only) — own slice §23 with a larger blast radius
  (all walk-forward book consumers). `max_impact` itself (already active on
  both paths, unchanged). Any CLI default, detector, or threshold change.
  No V65; `QUANT_ALLOW_HELDOUT` stays unset. Real data only for evaluations
  — this slice is pinned on synthetic data only.

- **Falsification criteria for this slice:** falsified (must not ship as-is)
  if any of:
  1. Probe first (book panel, `panel_pricing="book"`, binding flat rate and
     binding uniform mapping): book returns `.equals` unset under both caps,
     while `max_impact`-capped book returns differ — confirming book mode is
     participation-uncapped pre-slice. Cross-version parity via separate
     processes (in-process side-by-side loading is unreliable, session 272).
  2. Post-slice, same probe: book returns under the binding flat rate and
     under the binding uniform mapping each **differ** from unset and match
     an independent per-bar recomputation from raw bars
     (signals → held_book → per-asset `max_dw = rate * ADV_notional /
     equity` scaling → direction-preserving reconstruction →
     `book_return_from_held` → book costs).
  3. Unset-everything and net-exposure byte-parity vs archived HEAD
     (separate-process probe): no cap set → book and net-exposure returns
     identical to the pre-change run.
  4. With `impact_coefficient=0`, setting a flat rate or a mapping does not
     change book returns (the §13 gate holds on the book branch too).
  5. Invalid flat rates / regime rates still rejected fail-fast at the
     existing parse/validation sites (pre-existing pins stay green).

- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-272 paragraph) — synthetic data only:
    (a) book panel dict fixture + MultiIndex fixture, `panel_pricing="book"`,
    binding flat `max_participation_rate` alone: capped book returns differ
    from unset AND independent recomputation matches `run_backtest()`;
    (b) same with a binding uniform regime mapping (no flat rate) — capped
    book returns differ from unset and match independent recomputation;
    (c) unset parity (omitted vs explicit `None`, plus `git archive HEAD`
    byte-parity) on book and net-exposure paths;
    (d) `impact_coefficient=0` gate parity on the book path;
    (e) `max_impact`-capped book returns differ from unset (control that the
    probe discriminates).
  - Search `test_run_backtest.py`, the caps file, and book-mode suites for
    pins asserting book-mode return parity under caps; pre-register every
    superseded pin before editing.
   - Run the caps file (83), both liquidity files (5 + 10), the three guard
     suites (10), `test_run_backtest.py` (132), and the walk-forward
     capacity/monte_carlo/optimize subsets (42 / 16 / 15) — all must stay
     green at their current counts (new pins add to caps only; superseded
     pins updated in-place). `git diff --check` clean; separate-process
     probes for any cross-version parity; `QUANT_ALLOW_HELDOUT` unset
     throughout.

### §22 verification record (session 273, probe-verified decisions)

- **Probe reproduced exactly** (synthetic `_panel_dict` and `_walk_forward_data`,
  venv Python 3.14.4 / numpy 2.5.4 / pandas 3.1.1 / pytest 9.2.0):
  pre-slice book returns under a binding flat rate (1e-4) and a binding
  uniform regime mapping (all non-`unknown` labels at 1e-4) each differ
  from unset and match the independent recomputation
  `_expected_run_backtest_book_capped_returns` from raw bars. The
  `max_impact`-capped book control also differs from unset, confirming
  the probe discriminates participation scaling from impact scaling.
- **Pinned by** `tests/test_regime_participation_caps.py` (4 new tests):
  `test_run_backtest_book_flat_cap_binds_independent_recomputation`,
  `test_run_backtest_book_uniform_cap_binds_independent_recomputation`
  (dict and MultiIndex panel forms), `test_run_backtest_book_unset_parity_and_impact_zero_gate`,
  `test_run_backtest_book_max_impact_control_binds`.
- **Unchanged:** pre-existing caps tests (79 → 83 with the 4 new pins),
  both liquidity files (5 + 10), three guard suites (10),
  `test_run_backtest.py` (132), walk-forward capacity/participation (42),
  monte_carlo (16), optimize (15). `git diff --check` clean;
  `QUANT_ALLOW_HELDOUT` unset throughout. No V65 authored.
- **Implementation notes:** the participation block in `run_backtest.py`
  (lines 700-723) now handles `held_book is not None` by scaling per-asset
  held-book weight changes using the same `_participation_rate_series`
  (mapped or flat fallback), `axis=0` broadcast of the rate series against
  `adv_notional`, direction-preserving reconstruction seeded at the first
  valid held-book row, placed after the `max_impact` book block — mirroring
  the calculator order. Help texts for `--max-participation-rate` and
  `--regime-participation-rates` were amended to include book pricing
  wording.

## 23. Addendum (session 274) — calculator book-mode participation scaling in `walk_forward.py`

**Parent Handoff:** `HANDOFF_SESSION_NEXT.md` (session 273, "One precise
next task").

**Status:** IMPLEMENTED AND VERIFIED (session 274) — pre-registered above
in this session and implemented in the same session; see the verification
record at the end of this document. Calculator book-mode `max_impact`
scaling remains the follow-on slice §24.

- **Probe finding (verified, not assumed):** on a synthetic dict panel
  (`_panel_dict(n=120)`) with a deterministic rotating book
  (`[+0.5, -0.5]` / `[-0.5, +0.5]` flipped every 5 bars, per-asset
  `|dw| = 1.0` on flip bars; block signal flipping `±1` every 5 bars),
  `_calculate_strategy_returns(..., panel_pricing="book",
  book_weights=<rotating book>)` returns **`.equals` unset under a binding
  flat rate (1e-4), under a binding uniform regime mapping (explicit
  causal `regime_series` at 1e-4), and under `max_impact=1e-6`** — while
  the same flat cap binds on the net-exposure path. Per-asset binding
  precondition holds (`max_dw` median at 1e-4 ≈ 0.080 / 0.012 « flip
  `|dw| = 1.0`). Cause, by inspection: the participation block
  (`walk_forward.py:3998-4020`) and the `max_impact` block
  (`:3883-3945`) scale net `positions` only, and `held_book` is built
  afterwards (`:4033-4047`) from unscaled `book_weights`; book returns
  and book costs are then computed from that unscaled `held_book`
  (`:4049-4082`, `:4166-4174`). This corrects §22's "max_impact (already
  active on both paths)" line for the calculator book path: in the
  calculator, `max_impact` book scaling is also a no-op today (unlike
  `run_backtest.py`, where §22's control binds).
- **Gap this slice closes (smallest slice, calculator participation only):**
  1. After `held_book` is built (`:4033-4047`) and before the book cost
     basis consumes it (`:4049`), when `held_book is not None` and the
     same gates hold (`_participation_rate_series is not None`,
     `impact_coefficient > 0`, volume present), scale held-book
     per-asset weight changes, mirroring §22's `run_backtest.py` book
     branch (`run_backtest.py:700-723`):
        - Series: the `_participation_rate_series` already built by the
          §13 block (mapped series, or the constant flat series when no
          mapping/flat fallback applies) — reused verbatim, no second
          build. `NaN` periods (unmapped regime, no flat default) yield
          `NaN max_dw`, whose scale factor fills to 1 (uncapped), exactly
          as on the net path.
        - Per-asset `max_dw = rate(t) * ADV_notional_i(t) / equity(t)`
          with `axis=0` broadcast of the date-indexed rate series against
          the panel `adv_notional` and `equity`
          (`initial_capital * cumprod(1 + raw_returns)`, the net block's
          equity), reindexed to `held_book` index/columns;
          `unscaled_dw = held_book.diff().abs()`.
        - Scale factor `(max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)`,
          `scaled_dw = unscaled_dw * scale_factor`.
        - Direction-preserving reconstruction seeded at the first valid
          held-book row: `scaled_book.iloc[i] =
          scaled_book.iloc[i-1] + sign(held_book.diff().iloc[i]) *
          scaled_dw.iloc[i]` (NaN direction → 0), then
          `held_book = scaled_book`. Book returns and costs downstream
          already read `held_book`, so no other site changes.
     The net-exposure participation block is **not** restructured: it
     still runs before `held_book` is built (its `positions` output is
     the warmup index book returns are reindexed to), and the new book
     branch reads the unscaled `held_book`, so there is no double-scaling.
  2. Amend only `_calculate_strategy_returns`' docstring (`max_participation_rate`
     / `regime_participation_rates` entries) to state book-mode scaling.
     No signature, validation, detector, threshold, CLI-default, or
     summary-key changes. No help-text changes (no calculator CLI surface
     changes; §22 already amended `run_backtest.py`'s).
- **Out of scope (recorded, not silently dropped):** calculator
  book-mode `max_impact` scaling (probe above: also `.equals` unset) —
  follow-on slice §24, mirroring `run_backtest.py:605-641` (linear/sqrt
  per-asset `max_dw`), placed before this slice's participation book
  branch (calculator order, as in `run_backtest.py`). Until §24, when
  both `max_impact` and a participation cap are set on the calculator
  book path, only the participation cap binds; that asymmetry is pinned
  explicitly so any §24 change fails loudly until superseded. Any CLI
  default, detector, or threshold change. No V65; `QUANT_ALLOW_HELDOUT`
  stays unset. Real data only for evaluations — this slice is pinned on
  synthetic data only.
- **Superseded-pin inventory (searched before editing):** no existing pin
  asserts calculator book-mode return parity under participation caps.
  `test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns`
  asserts only non-empty returns / non-`None` capacity under `max_impact`
  with no participation cap set (unaffected); the real-data book capacity
  tests pass no participation cap into the calculator. Every pinned
  verdict/threshold is unchanged; unset-everything is byte-identical.
- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. Probe first (rotating-book panel, `panel_pricing="book"`, binding
     flat rate and binding uniform mapping): book returns `.equals`
     unset under both caps while the net-exposure flat control differs —
     confirming book mode is participation-uncapped pre-slice (verified
     above, session 274).
  2. Post-slice, same probe: book returns under the binding flat rate and
     under the binding uniform mapping each **differ** from unset, the
     two capped series **equal each other**, and each matches an
     independent per-bar recomputation from raw bars (signals →
     `held_book_weights(..., warmup="nan")` → per-asset
     `max_dw = rate * ADV_notional / equity` scaling →
     direction-preserving reconstruction → `book_return_from_held` →
     book costs on the scaled book → warmup reindex).
  3. Unset-everything and net-exposure byte-parity vs archived HEAD
     (separate-process probe): no cap set → book and net-exposure
     returns identical to the pre-change run.
  4. With `impact_coefficient=0`, a regime mapping changes no book return
     (the §13 gate holds on the book branch; a flat rate at coefficient 0
     still raises at the existing validation site).
  5. Calculator book `max_impact` behaviour is unchanged by this slice
     (`.equals` unset, pinned as the §24 gap), and invalid flat/regime
     rates still raise fail-fast at the existing validation sites.
- **Verification plan:**
  - Tests: `tests/test_regime_participation_caps.py` (extend the module
    docstring with a session-274 paragraph) — synthetic data only:
    (a) rotating-book dict panel, `panel_pricing="book"`, binding flat
    `max_participation_rate` alone: capped book returns differ from unset
    AND match independent recomputation; (b) same with a binding uniform
    regime mapping (explicit causal `regime_series`, no flat rate):
    capped equals the flat-capped series and matches recomputation;
    (c) unset parity (omitted vs explicit `None`) on book and
    net-exposure paths; (d) `impact_coefficient=0` mapping gate parity on
    the book path; (e) book `max_impact` no-op pin (§24 gap) plus
    net-exposure `max_impact` binds control.
  - Run the caps file (83 pre-slice), `test_run_backtest.py` (132), both
    liquidity files (5 + 10), the guard suites (10), and the walk-forward
    capacity/monte_carlo/optimize subsets (42 / 16 / 15) — all must stay
    green at their current counts (new pins add to caps only).
    `git diff --check` clean; separate-process probes for cross-version
    byte-parity; `QUANT_ALLOW_HELDOUT` unset throughout; **run the new
    pins before shipping** (the §§19/§21 lesson).

### §23 verification record (session 274, probe-verified decisions)

- **Probe reproduced exactly** (synthetic `_panel_dict(n=120)`, rotating
  book flipping `[+0.5, -0.5]` every 5 bars, repo venv Python 3.14.4 /
  numpy 2.5.4 / pandas 3.1.1 / pytest 9.2.0): pre-slice book returns
  `.equals` unset under binding flat (1e-4), binding uniform mapping
  (1e-4), and `max_impact=1e-6`, while net-exposure flat binds. Post-slice
  flat and mapped book returns each differ from unset (`sum |Δ| ≈ 0.819`
  on the probe fixture), equal each other, and match the independent
  recomputation; book `max_impact` still `.equals` unset (unchanged, §24).
- **Pinned by** `tests/test_regime_participation_caps.py` (4 new tests,
  run before shipping): `test_calculator_book_flat_cap_binds_independent_recomputation`
  (dict + MultiIndex), `test_calculator_book_uniform_cap_binds_and_equals_flat`
  (explicit `regime_series` + detected-uniform forms),
  `test_calculator_book_unset_parity_and_impact_zero_gate`,
  `test_calculator_book_max_impact_gap_and_net_control` (the §24 gap pin).
- **Byte-parity vs archived HEAD (separate processes, SHA-256 of hashed
  return series):** book unset, net unset, net flat, net `max_impact`,
  and book `max_impact` hashes identical pre/post; only book flat differs
  (intended bind). `git diff --check` clean.
- **Counts actually run this session:** caps file **87 passed** (83
  pre-slice + 4 new §23 pins); `test_run_backtest.py` + both liquidity
  files + adjustment/PIT guards + both run_backtest opt-in guards
  **162 passed** combined (identical combined count to sessions 270/272);
  walk-forward subsets `estimate_capacity or participation` **42**,
  `monte_carlo` **16**, `optimize` **15**; walk-forward book subset
  (`-k book`, incl. `test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns`)
  **21 passed**. `QUANT_ALLOW_HELDOUT` unset throughout. No V65 authored.
- **Implementation notes:** the new block in `_calculate_strategy_returns`
  (`walk_forward.py`, immediately after `held_book` construction) scales
  per-asset held-book weight changes using the existing
  `_participation_rate_series` (mapped or flat fallback), `axis=0`
  broadcast against panel `adv_notional`/`equity`,
  `(max_dw / unscaled_dw).clip(upper=1).fillna(1)`, direction-preserving
  reconstruction seeded at the first valid held-book row — mirroring
  `run_backtest.py:700-723` (§22). Only `_calculate_strategy_returns`'s
  docstring was amended. The pre-existing net participation block still
   runs first (even in book mode); it changes no book number (book returns
   are reindexed to its warmup index) and the book branch reads the
   unscaled `held_book`, so there is no double-scaling.

## 24. Addendum (session 275) — calculator book-mode max_impact scaling in `walk_forward.py`

**Parent Handoff:** `HANDOFF_SESSION_NEXT.md` (session 274, "One precise
next task").

**Status:** PRE-REGISTERED (this session) — implementation and verification
follow in the same session. Closes the §24 gap pinned in §23: until this
slice, calculator book-mode `max_impact` is a no-op on the held book
(`.equals` unset), pinned by
`test_calculator_book_max_impact_gap_and_net_control`, which this slice
supersedes in-place.

**Why:** `run_backtest.py` already scales per-asset held-book weight changes
for `max_impact` (`:605-641`, linear and sqrt), but the calculator's
`_calculate_strategy_returns` applies `max_impact` only to the scalar
net-exposure `positions` block (`walk_forward.py:3888-3952`) and builds
`held_book` afterwards from unscaled `book_weights`. So on the calculator
book path a `max_impact` cap sets no per-asset weight-change bound — an
execution-cost asymmetry vs `run_backtest.py` that understates book-mode
trading costs whenever `max_impact` is opted in.

**Chosen direction (smallest verifiable slice):** add a book branch in
`_calculate_strategy_returns` immediately after `held_book` is built
(`walk_forward.py:4038-4052`) and **before** the §23 participation book
branch (`:4063-4087`), mirroring `run_backtest.py:605-641` then `:700-723`
(calculator order: max_impact first, then participation):

1. Gated on `held_book is not None and max_impact is not None and
   impact_coefficient > 0 and volume is not None`.
2. Equity `initial_capital * cumprod(1 + raw_returns)`; ADV notional
   `rolling(adv_window).mean(volume) * close`; both `axis=0` divided by
   equity, reindexed to `held_book` index/columns.
3. Per-asset `max_dw`:
   - linear: `max_impact * adv_notional / (equity * impact_coefficient)`
   - sqrt: `((max_impact / impact_coefficient) ** 2) * adv_notional / equity`
     (formula not reassociated; see §22).
4. `unscaled_dw = held_book.diff().abs()`;
   `scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)`;
   `scaled_dw = unscaled_dw * scale_factor`.
5. Direction-preserving reconstruction seeded at the first valid held-book
   row: `scaled_book.iloc[i] = scaled_book.iloc[i-1] +
   sign(held_book.diff().iloc[i]) * scaled_dw.iloc[i]` (NaN direction → 0),
   then `held_book = scaled_book`. Downstream book returns/costs already
   read `held_book`, so no other site changes.
6. Amend only `_calculate_strategy_returns`' `max_impact` docstring entry
   to state book-mode scaling. No signature, validation, detector,
   threshold, CLI-default, or summary-key changes. No help-text changes.
   Synthetic data only; no V65; `QUANT_ALLOW_HELDOUT` stays unset.

**Falsification criteria for this slice:** falsified (must not ship as-is)
if any of:

1. Probe first (rotating-book panel via `_rotating_book_weights`,
   `panel_pricing="book"`, `max_impact=1e-6`, impact enabled): book
   returns under `max_impact` **differ** from unset under both linear and
   sqrt impact models, while unset book and unset net-exposure stay
   byte-identical to archived HEAD (separate-process probe).
2. Post-slice, same probe: the capped book series matches an independent
   per-bar recomputation (held book NaN-warmup → per-asset `max_dw`
   linear/sqrt scaling → direction-preserving reconstruction →
   `book_return_from_held` → book costs on the scaled book → warmup
   reindex) for both impact models.
3. With `max_impact` set and a participation cap also set on the book
   path, the max_impact block runs first and the participation branch
   scales the already-capped book (order preserved); the superseded pin
   no longer asserts book `max_impact` is a no-op.
4. Unset-everything and net-exposure byte-parity vs archived HEAD
   (separate-process probe): no cap set → book and net-exposure returns
   identical to the pre-change run.
5. `impact_coefficient=0` still skips the book max_impact block (gate
   holds) and invalid `max_impact` still raises at the existing validation
   site. `test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns`
   (asserts only non-empty returns / non-`None` capacity under `max_impact`
   with no participation cap) stays green.

**Verification plan:**
- Tests: `tests/test_regime_participation_caps.py` — supersede
  `test_calculator_book_max_impact_gap_and_net_control` in-place so it now
  asserts calculator book `max_impact` binds under linear and sqrt, each
  matching independent recomputation, while net-exposure `max_impact`
  continues to bind (control). Synthetic data only.
- Run the caps file, `test_run_backtest.py` (132), both liquidity files
  (5 + 10), the guard suites (10), and the walk-forward capacity /
  monte_carlo / optimize subsets (42 / 16 / 15) and book subset
  (`-k book`, 21) — all must stay green at their current counts (the
  superseded pin is updated in-place, count unchanged).
- `git diff --check` clean; separate-process probes for cross-version
  byte-parity; `QUANT_ALLOW_HELDOUT` unset throughout; **run the new pins
  before shipping** (the §§19/§21 lesson).

**Verification completion (session 275 verification pass):** the §24 slice
shipped at HEAD `efb2e0f` without a handoff (the §21 pattern), so session
275 verified it rather than re-implementing it, mirroring session 272.
Verified: caps file 87 passed pre-extension; separate-process parity vs
parent `a843fc8` — book unset, book flat-participation, net unset and net
`max_impact` byte-identical, calculator book `max_impact` binds only
post-slice (linear parent `.equals` unset, HEAD differs); combined
regression set 162 passed; walk-forward subsets 42/16/15 and book subset
21 passed. One gap vs this addendum's falsification criterion 3 was found
and closed test-only:
`test_calculator_book_combined_max_impact_then_participation_order` pins
both caps together (sequential independent recomputation, combined !=
participation-only, combined == max_impact-only at the probed magnitudes,
`impact_coefficient=0` + `max_impact` still raises). Caps count 87 -> 88.
No production change in session 275.

## 25. Addendum (session 276) — cross-entry-point book-pricing parity probe (§§22–24)

**Parent Handoff:** `HANDOFF_SESSION_NEXT.md` (session 275, "One precise
next task").

**Status:** PRE-REGISTERED (this session) — probe run first, decision
rule locked below before any fix; deliverable is test-only if the probe
result holds under the pin. No production-code change is authorised by
this addendum unless the pin falsifies parity (see falsification
criterion 1).

**Why:** §§22–24 mirror the book-mode cap scaling between
`run_backtest.py` and the calculator (`_calculate_strategy_returns`),
each entry point pinned against its own independent recomputation, but
no test had run the same panel/strategy through both entry points with
book pricing + caps and compared the return series. The mirroring claim
was therefore asserted by construction, never probed end-to-end.

**Probe finding (verified, not assumed):** one synthetic dict panel
(`_panel_dict()`, BBB/AAA, 120 bars) with a cross-sectional-momentum
book (`_book_strategy_params()`, lookback 60; target book from
`strategy_target_weights`, first non-zero row 2023-03-27) run through
both entry points with aligned economics (commission/slippage/borrow/
funding 0, `impact_coefficient=0.1`, `adv_window=20`,
`initial_capital=100000`, `impact_aggregation="panel"`, latency 0,
fill_rate 1.0; calculator signals/book from fresh strategy instances)
under (a) unset, (b) linear `max_impact=1e-6`, (c) sqrt
`max_impact=5e-4` with `impact_model="sqrt"`, (d) flat
`max_participation_rate=1e-4`, (e) combined linear (b)+(d):

| case | rb bars | calc bars | aligned `.equals` | aligned SHA-256 (both) | capped-vs-unset sum\|Δ\| aligned |
| --- | --- | --- | --- | --- | --- |
| (a) unset | 119 | 118 | yes | `cd6d0772…` | — |
| (b) linear mi | 119 | 118 | yes | `d1671b82…` | 0.377811 (both entry points) |
| (c) sqrt mi | 119 | 118 | yes | `c60b06c0…` | 0.373389 (both) |
| (d) flat | 119 | 118 | yes | `184b437c…` | 0.354577 (both) |
| (e) combined | 119 | 118 | yes | `d1671b82…` (= (b)) | 0.377811 (both) |

Aligned = intersection index (118 bars, 2023-01-04…2023-06-16);
aligned `sum|Δ|` between entry points is 0.0 in every case. Raw
`.equals` is False in every case for exactly one documented reason,
unrelated to caps: `run_backtest.py` builds its held book with the
default `"zero"` warmup (`utils.held_book_weights`, `warmup="zero"`
default) and reports `fillna(0.0).iloc[1:]` (`run_backtest.py:857-859`,
119 bars from 2023-01-03, leading bar 0.0 on this fixture), while the
calculator uses `warmup="nan"` (`walk_forward.py:4055`) and reindexes
book returns to `positions.dropna().index` then drops NaNs
(`walk_forward.py:4255-4264`, 118 bars from 2023-01-04). The
`run_backtest.py` net-path comment records this warmup difference as
intentional (`run_backtest.py:772-776`). Discrimination is not vacuous:
every capped case differs from its own entry point's unset series
(table, last column), and (e) equals (b) at these magnitudes (constant
cap ratio, session 275), on both entry points.

**`_window_book_capacity` audit (same probe, audit only):** its
signature has no `max_participation_rate` parameter at all, and its
held book comes from `_window_held_book` (uncapped target book,
`walk_forward.py:4831-4863`); it feeds `book_capacity_estimate` only.
Varying its own `max_impact` threshold scales the reported estimate
exactly as that estimator's semantics require (linear: 127415.195 at
5e-4 vs 254.830 at 1e-6, ratio 500; sqrt: 637.076 vs 0.002548, ratio
250000). No returns path reads this function (the sole calculator
`book_return_from_held` site is `walk_forward.py:4255`, inside
`_calculate_strategy_returns`, fed by the capped held book), so the
uncapped held book there is an *estimate* input — the equity at which
the desired trades would breach the threshold — not a returns defect.
No change.

**Chosen direction (smallest verifiable slice, test-only):** add one
pin to `tests/test_regime_participation_caps.py` (extend the module
docstring with a session-276 paragraph; caps count 88 -> 89) running
cases (a)–(e) through both entry points on the aligned economics
above, asserting per case: aligned `.equals`, aligned `sum|Δ| == 0`,
`run_backtest` index is exactly the calculator index plus one leading
bar, and capped-vs-unset discrimination within each entry point (for
(c) the sqrt-vs-linear-unset difference is not used as evidence; the
discrimination asserted is sqrt-capped vs sqrt-unset-model control via
the aligned cross-entry equality plus each entry's capped != its
linear-unset series). Include the `_window_book_capacity` audit
assertions (linear threshold scaling ratio). No production code,
signature, validation, detector, threshold, CLI-default, or
summary-key changes. Synthetic data only; no V65;
`QUANT_ALLOW_HELDOUT` stays unset.

**Decision rule locked before any fix:** if parity holds everywhere
(probe result above), the deliverable is this probe + the pin
(test-only). If the pin diverged, the first diverging bar/asset and
differing term would be documented here before changing code, only the
smaller side fixed, the probe re-run, and unset byte-parity vs archived
HEAD required (separate processes). That branch is not taken on the
probe evidence.

**Falsification criteria for this slice:** falsified (must not ship
as-is) if any of:

1. Any case (a)–(e) fails aligned `.equals` / `sum|Δ| == 0` between
   entry points under the aligned economics above.
2. Any capped case (b)–(e) equals its own entry point's unset series
   on the aligned intersection (probe would be vacuous) — probe shows
   `sum|Δ|` 0.355–0.378, so this must fail loudly if caps stop binding.
3. The raw index relation changes (anything other than exactly one
   leading `run_backtest` bar) without a pre-registered superseding
   addendum — the intentional warmup difference is pinned, not hidden.
4. `_window_book_capacity` audit assertions fail (linear
   `max_impact` threshold scaling), or evidence emerges that a
   *returns* path reads its uncapped held book (then change only via
   a superseding addendum).
5. Any pre-existing count moves (caps 89 after the new pin; combined
   run_backtest/liquidity/guards 162; walk-forward subsets
   `estimate_capacity or participation` 42, `monte_carlo` 16,
   `optimize` 15; book subset 21) or `git diff --check` is not clean.

**Verification plan:**
- Tests: `tests/test_regime_participation_caps.py` — one new pin
  `test_cross_entry_point_book_parity_unset_and_caps` (plus the module
  docstring paragraph). Synthetic data only; golden SHA-256 values
  from the probe are recorded in the §25 verification completion, not
  asserted as literals in the pin (the pin asserts cross-entry
  equality itself, which is stronger and hash-format independent).
- Run the new pin before shipping (the §§19/§21 lesson), then the
  full caps file, `test_run_backtest.py` + both liquidity files +
  adjustment/PIT guards + both run_backtest opt-in guards (162), and
  the walk-forward subsets (42 / 16 / 15) and book subset (21).
  `git diff --check` clean; `QUANT_ALLOW_HELDOUT` unset throughout.
  No cross-version comparison is needed (test-only change), so no
  separate-process parity probe applies beyond the probe above.

**Verification completion (session 276):** parity held under the pin
exactly as probed, so the deliverable shipped test-only per the locked
decision rule. `test_cross_entry_point_book_parity_unset_and_caps`
passed on its first run; caps file 88 -> **89 passed**; combined
`test_run_backtest.py` + both liquidity files + adjustment/PIT guards
+ both run_backtest opt-in guards **162 passed** (unchanged);
walk-forward subsets `estimate_capacity or participation` **42**,
`monte_carlo` **16**, `optimize` **15**, book subset (`-k book`)
**21 passed** (all unchanged); `git diff --check` clean;
`QUANT_ALLOW_HELDOUT` unset throughout. No production change in
session 276; no V65 authored. Remaining §25 coverage limits
(zero-cost aligned economics, flat caps only, dict panel only) are the
scoped follow-on probe recorded in `HANDOFF_SESSION_NEXT.md` (§26),
quick-probed by session 276 (nonzero costs + uniform detected mapping
also parity-exact on the aligned index) but not pinned here.

## 26. Addendum (session 277) — cross-entry-point book parity under nonzero costs and a regime-mapped cap, dict + MultiIndex forms

**Scope (closing the §25 coverage limits):** §25 pinned cross-entry
parity at zero aligned costs, flat caps only, dict panel only. This
addendum extends the same probe to (i) aligned nonzero economics
(commission 2e-4, slippage 1e-4, borrow 0.03, funding 0.03,
`impact_coefficient=0.1`, `adv_window=20`, `initial_capital=100000`,
`impact_aggregation="panel"`, latency 0, `fill_rate=1.0`, leverage 1.0),
(ii) a uniform *detected* regime mapping (`_ALL_REGIME_LABELS` at 1e-4;
calculator detected form, no `regime_series`; `run_backtest` form is the
JSON-dumped mapping, as in §22), and (iii) both panel forms: the
`_panel_dict()` dict and its `wf_module._dict_to_multiindex(panel)`
MultiIndex form. Same cross-sectional-momentum target book
(`strategy_target_weights` from a fresh strategy instance) on both entry
points (`_run_backtest_direct_args(panel_pricing="book", …)` and
`_calculator_book_run(…, book_weights=…)`). Cases: (a) unset,
(b) flat participation 1e-4, (c) uniform detected mapping,
(d) linear `max_impact=1e-6`, (e) combined linear (d)+(b).

**Probe evidence (session-277 re-probe, separate script; session-276
quick probe not trusted blindly):** all five cases parity-exact on the
aligned intersection in *both* forms (118 aligned bars,
`sum|Δ| = 0.0`, identical SHA-256 per entry-point pair and in fact
identical across forms: unset `e39d43034123…`, flat/mapped
`38bab79ad2bd…`, linear/combined `a9a93ef8934e…`). Raw index relation
unchanged: `run_backtest` 119 bars = calculator 118 + exactly one
leading bar (0.0). Discrimination non-vacuous on both entry points and
both forms: capped-vs-unset aligned `sum|Δ|` 0.354901 (flat, mapped),
0.378264 (linear, combined); mapped == flat within each entry point;
combined == linear-only and != flat-only (combined-vs-flat `sum|Δ|`
0.032131).

**Chosen direction (smallest verifiable slice, test-only):** add one
sibling pin `test_cross_entry_point_book_parity_nonzero_costs_mapped_caps`
to `tests/test_regime_participation_caps.py` (extend the module
docstring with a session-277 paragraph; caps count 89 -> 90) looping
both panel forms × cases (a)–(e) under the aligned nonzero economics
above, asserting per case: aligned `.equals`, aligned `sum|Δ| == 0`,
the 1-bar warmup index relation, mapped == flat within each entry
point, combined == linear-only and != flat-only, and capped-vs-unset
discrimination on both entry points. No production code, signature,
validation, detector, threshold, CLI-default, or summary-key changes.
Synthetic data only; no V65; `QUANT_ALLOW_HELDOUT` stays unset.

**Decision rule locked before any fix:** if parity holds everywhere
(probe result above), the deliverable is this probe + the pin
(test-only). Had any case diverged, the first diverging bar/asset and
differing term would be documented here before changing code, only the
smaller side fixed, the probe re-run, and unset byte-parity vs archived
HEAD required in separate processes. That branch is not taken on the
probe evidence.

**Falsification criteria for this slice:** falsified (must not ship
as-is) if any of:

1. Any case (a)–(e), in either panel form, fails aligned `.equals` /
   `sum|Δ| == 0` between entry points under the aligned nonzero
   economics above.
2. The mapped case (c) differs from the flat case (b) within either
   entry point, in either panel form (uniform mapping must reproduce
   flat; otherwise the detected-mapping wiring diverges between entry
   points).
3. Any capped case (b)–(e) equals its own entry point's unset series
   on the aligned intersection (probe would be vacuous) — probe shows
   `sum|Δ|` 0.354901–0.378264 in both forms.
4. The raw index relation changes (anything other than exactly one
   leading `run_backtest` bar) without a pre-registered superseding
   addendum.
5. Any pre-existing count moves (caps 90 after the new pin; combined
   run_backtest/liquidity/guards 162; walk-forward subsets
   `estimate_capacity or participation` 42, `monte_carlo` 16,
   `optimize` 15; book subset 21) or `git diff --check` is not clean.

**Verification plan:**
- Tests: `tests/test_regime_participation_caps.py` — one new pin
  `test_cross_entry_point_book_parity_nonzero_costs_mapped_caps` (plus
  the module docstring paragraph). Synthetic data only; golden
  SHA-256 values from the probe are recorded here, not asserted as
  literals in the pin (the pin asserts cross-entry equality itself,
  which is stronger and hash-format independent).
- Run the new pin before shipping (the §§19/§21 lesson), then the
  full caps file, `test_run_backtest.py` + both liquidity files +
  adjustment/PIT guards + both run_backtest opt-in guards (162), and
  the walk-forward subsets (42 / 16 / 15) and book subset (21).
  `git diff --check` clean; `QUANT_ALLOW_HELDOUT` unset throughout.
  No cross-version comparison is needed (test-only change), so no
  separate-process parity probe applies beyond the probe above.

**Verification completion (session 277):** parity held under the pin
exactly as probed in both panel forms, so the deliverable shipped
test-only per the locked decision rule.
`test_cross_entry_point_book_parity_nonzero_costs_mapped_caps`
passed on its first run; caps file 89 -> **90 passed**; combined
`test_run_backtest.py` + both liquidity files + adjustment/PIT guards
+ both run_backtest opt-in guards **162 passed** (unchanged);
walk-forward subsets `estimate_capacity or participation` **42**,
`monte_carlo` **16**, `optimize` **15**, book subset (`-k book`)
**21 passed** (all unchanged); `git diff --check` clean;
`QUANT_ALLOW_HELDOUT` unset throughout. No production change in
session 277; no V65 authored. Remaining cross-entry coverage limits
(non-uniform detected mappings, sqrt case under nonzero costs) are
the scoped follow-on recorded in `HANDOFF_SESSION_NEXT.md` (§27).

## 27. Addendum (session 278) — non-uniform mapping precondition fails on `_panel_dict()`; sqrt `max_impact` parity under nonzero costs, dict + MultiIndex forms

**Scope (executing the §26 follow-on, split on probe evidence):** the
§27 task bundled (i) a non-uniform detected regime mapping and
(ii) the sqrt `max_impact` case under the §26 aligned nonzero
economics (commission 2e-4, slippage 1e-4, borrow 0.03, funding 0.03,
`impact_coefficient=0.1`, `adv_window=20`, `initial_capital=100000`,
`impact_aggregation="panel"`, latency 0, `fill_rate=1.0`, leverage
1.0), same cross-sectional-momentum target book
(`strategy_target_weights`) through `_run_backtest_direct_args(panel_pricing="book", …)`
and `_calculator_book_run(…, book_weights=…)` on `_panel_dict()` in
dict and `wf_module._dict_to_multiindex(panel)` forms. The two
sub-cases split on the locked precondition below: (i) is stopped
with recorded evidence (no vacuous pin), (ii) ships test-only.

**Non-uniform precondition — FAILED on this fixture (probe evidence,
session-278, separate script):** `detect_combined_regime` on the
first asset (`BBB`, dict order) emits `unknown` on all 120 bars, and
`unknown` on all 118 aligned calculator bars, in both panel forms.
Mechanism (code-inspected, not guessed): `RegimeConfig` defaults are
`trend_ma_long=200` / `vol_window=63`, so over 120 bars the trend
leg never leaves `unknown`, and the combined detector only assigns
a label when both legs are known. Any mapping that varies only
across unemitted labels therefore produces, on every aligned bar,
the single flat rate assigned to `unknown` — i.e. mapped == flat at
that rate within each entry point, exactly the vacuous outcome the
§27 precondition (≥2 distinct rates on aligned bars; mapped differs
from both flat controls) exists to exclude. Per the locked §27
instruction, no non-uniform pin is forced on `_panel_dict()`; a
longer/different synthetic panel is a separate pre-registered
decision (scoped as the next task in `HANDOFF_SESSION_NEXT.md`).
Label-count evidence for that decision (full-history detector on
the first asset, `_panel_dict(n=…)`): n=250 emits
`unknown` 199 + `bear_low` 51; n=300 emits `unknown` 199 +
`bear_low` 52 + `bull_high` 27 + `sideways_high` 16 + `bear_high` 6;
n=400 adds further known-label bars (counts in the session-278
handoff). The 199-bar `unknown` warmup is the MA-long detector
warmup, present at every n.

**Sqrt probe evidence (session-278 re-probe, separate script):**
cases (a) unset, (e) sqrt `max_impact=5e-4` with
`impact_model="sqrt"`, (f) `impact_model="sqrt"` only (no cap — the
same-cost-model control isolating the cap effect; sqrt-vs-linear is
never asserted, per the §25 lesson that sqrt changes the cost model
itself). All cases parity-exact on the aligned intersection (118
bars) in *both* forms (`sum|Δ| = 0.0`; SHA-256 identical across
entry points and across forms: unset `e39d430341231785…` — matching
§26, sqrt capped `d50736161078de9f…`, sqrt-model-only
`11d43158540f3ce6…`). Raw index relation unchanged (`run_backtest`
119 = calculator 118 + one leading 0.0 bar). Discrimination
non-vacuous on both entry points and forms: sqrt-capped vs unset
aligned `sum|Δ|` 0.373854; sqrt-capped vs sqrt-model-only
`sum|Δ|` 0.378074.

**Chosen direction (smallest verifiable slice, test-only):** add one
sibling pin `test_cross_entry_point_book_parity_sqrt_nonzero_costs`
(extending the §26 pin's pattern; caps count 90 -> 91) looping both
panel forms × cases (a), (e), (f) under the aligned nonzero
economics above, asserting per case aligned `.equals` /
`sum|Δ| == 0` and the 1-bar warmup index relation, plus
sqrt-capped != unset and != sqrt-model-only within each entry
point. No production code, signature, validation, detector,
threshold, CLI-default, summary-key, or fixture changes. Synthetic
data only; no V65; `QUANT_ALLOW_HELDOUT` stays unset.

**Decision rule locked before the pin:** on the probe evidence
above, parity holds everywhere, so the deliverable is this probe +
pin (test-only) for sub-case (ii); sub-case (i) stops at the
recorded precondition failure. Had any sqrt case diverged, the
first diverging bar/asset and differing term would be documented
here before changing code, only the smaller side fixed, the probe
re-run, and unset byte-parity vs archived HEAD required in separate
processes. That branch is not taken.

**Falsification criteria for this slice:** falsified (must not ship
as-is) if any of:

1. Any case (a)/(e)/(f), in either panel form, fails aligned
   `.equals` / `sum|Δ| == 0` between entry points under the aligned
   nonzero economics above.
2. A non-uniform mapping pin is added on the 120-bar `_panel_dict()`
   fixture (precondition failure recorded above makes it vacuous:
   only `unknown` is emitted on aligned bars).
3. The sqrt-capped case equals unset or equals sqrt-model-only
   within either entry point in either form (vacuous) — probe shows
   `sum|Δ|` 0.373854 / 0.378074 respectively.
4. The raw index relation changes (anything other than exactly one
   leading `run_backtest` bar) without a pre-registered superseding
   addendum.
5. Any pre-existing count moves (caps 91 after the new pin; combined
   run_backtest/liquidity/guards 162; walk-forward subsets
   `estimate_capacity or participation` 42, `monte_carlo` 16,
   `optimize` 15; book subset 21) or `git diff --check` is not clean.

**Verification plan:**
- Tests: `tests/test_regime_participation_caps.py` — one new pin
  `test_cross_entry_point_book_parity_sqrt_nonzero_costs` (plus the
  module docstring paragraph). Golden SHA-256 values from the probe
  are recorded here, not asserted as literals in the pin (the pin
  asserts cross-entry equality itself, which is stronger and
  hash-format independent).
- Run the new pin before shipping (the §§19/§21 lesson), then the
  full caps file, `test_run_backtest.py` + both liquidity files +
  adjustment/PIT guards + both run_backtest opt-in guards (162), and
  the walk-forward subsets (42 / 16 / 15) and book subset (21), each
  in its own call with a raised timeout (session-277 lesson).
  `git diff --check` clean; `QUANT_ALLOW_HELDOUT` unset throughout.
  No production change, so no cross-version comparison applies.

**Verification completion (session 278):** the sqrt pin held exactly
as probed in both panel forms, so sub-case (ii) shipped test-only per
the locked decision rule; sub-case (i) stopped at the recorded
precondition failure (no non-uniform pin on the 120-bar fixture).
`test_cross_entry_point_book_parity_sqrt_nonzero_costs` passed on its
first run; caps file 90 -> **91 passed**; combined
`test_run_backtest.py` + both liquidity files + adjustment/PIT guards
+ both run_backtest opt-in guards **162 passed** (unchanged);
walk-forward subsets `estimate_capacity or participation` **42**,
`monte_carlo` **16**, `optimize` **15**, book subset (`-k book`)
**21 passed** (all unchanged); `git diff --check` clean;
`QUANT_ALLOW_HELDOUT` unset throughout. No production change in
session 278; no V65 authored. The non-uniform detected-mapping case
remains open, scoped as the follow-on in `HANDOFF_SESSION_NEXT.md`
(§28: longer-panel pre-registered decision).

---

## 28. Addendum (session 279) — non-uniform detected mapping cross-entry parity on a longer panel

**Parent Handoff:** `HANDOFF_SESSION_278.md` ("One precise next task").
Scope of this slice, locked before implementation:

- **Probe evidence (session 278, re-verified here):** on `_panel_dict(n=300)`
  the causal `detect_combined_regime` on the first asset (BBB) emits
  `unknown` 199 + `bear_low` 52 + `bull_high` 27 + `sideways_high` 16 +
  `bear_high` 6 on the *aligned* calculator bars (held-book warmup
  reproduces the same index in both dict and `wf_module._dict_to_multiindex`
  forms; first-asset detection agrees across forms). The 199-bar `unknown`
  warmup is the `trend_ma_long=200` detector warmup at every panel length.
  Four non-unknown labels are present on aligned bars, satisfying the §27
  precondition (≥2 distinct emitted labels with a mapping that varies
  across them).

- **Fixture decision (locked here, before any pin/fix):** the smallest
  change that satisfies the §27 precondition is `_panel_dict(n=300)` —
  same helper, same seed (3), only the `n` parameter changes from 120 to
  300. If the n=300 probe fails either the label-diversity precondition
  (≥2 distinct rates on aligned bars) or the mapped-vs-flat controls
  precondition (mapped != flat-at-each-rate within each entry point), the
  fallback is `n=400` (counts above: `unknown` 199 + `bull_high` 70 +
  `bear_low` 52 + `bear_high` 47 + `sideways_high` 32). No new fixture
  invention.

- **Mapping construction (locked here):** a non-uniform mapping over the
  four emitted non-unknown labels with at least two distinct rates, chosen
  so the mapped series differs from both a flat-low and a flat-high
  control on the aligned bars (precondition: mapped != flat-low AND mapped
  != flat-high on aligned bars, within each entry point). Candidate rates
  (probe first, do not trust blindly): `bear_low: 1e-4`, `bull_high: 5e-5`,
  `sideways_high: 8e-5`, `bear_high: 2e-4`. These are distinct, all
  positive, and the resulting per-bar series on the aligned bars varies
  across the four labels. The flat-low control is `1e-4` (the minimum of
  the mapped rates), the flat-high control is `2e-4` (the maximum).

- **Economics (reused from §26/§27):** cross-sectional-momentum book
  (`strategy_target_weights`), aligned nonzero economics (commission
  2e-4, slippage 1e-4, borrow 0.03, funding 0.03, `impact_coefficient=0.1`,
  `adv_window=20`, capital 100000, `impact_aggregation="panel"`, latency 0,
  fill 1.0, leverage 1.0) through both entry points:
  `_run_backtest_direct_args(panel_pricing="book", ...)` and
  `_calculator_book_run(..., book_weights=...)`.

- **Cases (locked here):**
  (a) unset (no cap, no mapping)
  (b) non-uniform detected mapping (the candidate rates above, calculator
      detected form — no explicit `regime_series`, regimes detected on
      first asset BBB)
  (c) flat participation at low rate (`max_participation_rate=1e-4`)
  (d) flat participation at high rate (`max_participation_rate=2e-4`)

- **Probe requirements before locking the §28 pin:**
  1. Establish emitted labels on the *aligned* calculator bars in both
     dict and MultiIndex forms (first-asset detection must agree across
     forms — probe already confirms this).
  2. Build the candidate mapping and verify the preconditions on the
     aligned bars in both forms:
     - ≥2 distinct mapped rates on aligned bars (the candidate has 4).
     - Mapped != flat-low (1e-4) AND mapped != flat-high (2e-4) on aligned
       bars, within each entry point (the candidate rates vary across
       labels, so unless the book trades only in one regime the series
       will differ; verify explicitly).
  3. If n=300 fails either precondition, stop and record evidence — try
     n=400 counts above before inventing a new fixture.

- **Parity assertions (if preconditions pass):**
  Per case per form: aligned `.equals` + `sum|Δ| == 0` between entry
  points on the common index (the single leading `run_backtest` warmup
  bar pinned explicitly, exactly as §25/§26/§27). Discrimination: case (b)
  must differ from both (c) and (d) within each entry point (non-vacuous
  mapping). Case (b) need not equal (c) or (d) — the test is that the
  two entry points agree on the *same* non-uniform mapping.

- **Deliverable (if parity holds):** a test-only sibling pin extending
  the §26/§27 pattern, named
  `test_cross_entry_point_book_parity_nonuniform_detected_mapping`,
  asserting: aligned `.equals`/`sum|Δ|==0`, the 1-bar warmup index
  relation, mapped != both flat controls within each entry point, and
  capped-vs-unset discrimination.

- **Constraints (unchanged):** anchor on
  `_run_backtest_direct_args(panel_pricing="book", ...)` +
  `_calculator_book_run` + `strategy_target_weights` book; check
  `git diff` hunk headers; the 199-bar detector warmup contains only
  `unknown`, so rate variation binds only after it — assert the
  precondition numbers, not just parities; do not author V65; keep
  `QUANT_ALLOW_HELDOUT` unset; synthetic pins only; existing counts
  must stay green or be explicitly superseded in the addendum (caps 91,
  combined run_backtest/liquidity/guards 162, walk-forward subsets
  42/16/15, book subset 21); **run new pins before shipping**; run
  walk-forward subsets in separate calls with raised timeouts; n=300
  book runs are slower — budget timeouts accordingly and do not chain
  slow subsets in one call.

- **Falsification criteria for this slice:** falsified (must not ship
  as-is) if any of:
  1. The n=300 (or fallback n=400) fixture fails the label-diversity or
     mapped-vs-flat preconditions — record evidence, do not force a pin.
  2. Any case (a)/(b)/(c)/(d), in either panel form, fails aligned
     `.equals` / `sum|Δ| == 0` between entry points under the aligned
     economics above.
  3. The non-uniform mapped case equals flat-low or flat-high within
     either entry point on the aligned bars (vacuous mapping).
  4. The raw index relation changes (anything other than exactly one
     leading `run_backtest` bar) without a pre-registered superseding
     addendum.
  5. Any pre-existing count moves (caps 91; combined run_backtest/
     liquidity/guards 162; walk-forward subsets 42/16/15; book subset 21)
     or `git diff --check` is not clean.

---

## 29. Verification completion (session 279) — §28 non-uniform detected mapping cross-entry parity

**Probe re-verification (prior to pin):** on `_panel_dict(n=300)` the
causal `detect_combined_regime` on the first asset (BBB) emits
`unknown` 199 + `bear_low` 52 + `bull_high` 27 + `sideways_high` 16 +
`bear_high` 6 on the aligned calculator bars in both dict and
`wf_module._dict_to_multiindex` forms (first-asset detection agrees
across forms). The mapping uses distinct rates across the four
non-unknown labels: `bear_low: 1.5e-4`, `bull_high: 5e-5`,
`sideways_high: 8e-5`, `bear_high: 2e-4`. Flat-low control is `5e-5`
(minimum), flat-high control is `2e-4` (maximum). Preconditions
satisfied: (i) ≥2 distinct mapped rates on aligned bars (4 distinct);
(ii) mapped series differs from both flat-low and flat-high on aligned
bars in both forms; (iii) on trading bars (where held-book weight
changes occur), the mapped rate (1.5e-4 for bear_low) differs from both
flat controls.

**Pin executed:** `test_cross_entry_point_book_parity_nonuniform_detected_mapping`
added to `test_regime_participation_caps.py`. All assertions hold in
both panel forms:
- Cross-entry aligned `.equals` + `sum|Δ| == 0` for all four cases
  (unset, non-uniform mapped, flat-low, flat-high).
- 1-bar warmup index relation pinned (run_backtest leads by exactly
  one 0.0 bar).
- Non-uniform mapped differs from both flat-low and flat-high within
  each entry point (non-vacuous mapping).
- Every capped case differs from unset (discrimination: sum|Δ| ≈ 0.74).

**Test counts after pin:**
- Caps file: **92 passed** (91 → 92).
- Combined run_backtest + liquidity + adjustment/PIT guards +
  run_backtest opt-in guards: **164 passed**.
- Walk-forward subsets: `estimate_capacity or participation` **42**,
  `monte_carlo` **16**, `optimize` **15** (all unchanged).
- Book subset (`-k book`): **21 passed** (all unchanged).
- `git diff --check` clean. `QUANT_ALLOW_HELDOUT` unset throughout.
- No production change; no V65 authored. The chain tally remains
  64/64 NOT SUPPORTED.
