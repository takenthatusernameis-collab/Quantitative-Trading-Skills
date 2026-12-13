Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 257 — §8.3 regime-dependent participation caps, parameter-optimization threading slice)

- **Executed the task assigned in session 256's handoff** (thread
  `regime_participation_rates` through `parameter_optimization`
  exactly as `max_participation_rate`; do not author V65).
  Pre-registered first in addendum §8 of
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
  (line numbers below are post-change).
- **Probe finding (recorded in the addendum, not silently assumed):**
  like CPCV (255) and out-of-sample (256), and unlike walk-forward
  (254), the parameter-optimization forwarding did **not** already
  exist. `parameter_optimization` had no such parameter; passing it
  was silently swallowed by `**kwargs` (synthetic 500-bar probe
  `probe_257.py`, uniform binding rate 0.0001 over all detector
  labels, impact coefficient 0.5, 4-combo SMA grid: every combo's
  capacity stayed at the uncapped impact value 649802.4591700658,
  no `result["regime_participation_rates"]` key, every
  `capacity_detail["participation_capacity"]` stayed `None`, while a
  direct `estimate_capacity` call with the same rates bound at
  64980.24591700658 = exactly 0.1x). This slice therefore closed the
  whole gap:
  - Parameter `regime_participation_rates` (default `None`) next to
    `max_participation_rate` in `parameter_optimization`
    (`walk_forward.py:1841`), with the same fail-fast entry validation
    as `walk_forward_analysis` / `cpcv_analysis` /
    `out_of_sample_validation` immediately after the existing entry
    checks (`:1985`; dict of finite, > 0, non-bool, numeric rates).
  - Forwarded to the single per-combo `estimate_capacity` call
    (`:2105`; whole-data window, as that call uses the full `data`).
    **Not** forwarded into the `_calculate_strategy_returns` call
    inside `parameter_optimization` (which keeps the flat
    `max_participation_rate` position scaling): regime caps are
    reporting-only (affect the capacity estimate, never
    returns/positions), as in every prior slice — probe-verified:
    capped vs uncapped Sharpe series identical.
  - `result["regime_participation_rates"]` recorded next to every
    `result["max_participation_rate"]` in that function — both the
    try branch (`:2117`) and the except branch (`:2147`) — dict copy
    or `None` when unset/empty.
  - **Capacity-detail decision (explicit, probe-based, recorded in
    addendum §8 item 4):** the additive `capacity_detail` subset dict
    gains `regime_participation_rates` and
    `effective_participation_rate` (`:2135`-`2136`) copied from the
    per-combo `estimate_capacity` result, mirroring
    `estimate_capacity`'s own keys (as the OOS test-window detail dict
    already carries both), so a binding `participation_capacity` is
    never ambiguous between the flat and regime caps. Both are `None`
    when unset; the dict as a whole stays `None` on estimate failure.
  - CLI `--regime-participation-rates` on the **optimize subparser
    only** (`:14060`; absent from `monte-carlo --help`, verified).
    `run_parameter_optimization` parses it once via
    `_parse_regime_participation_rates` right after its
    `max_participation_rate` check (`:11690`), forwards it at the
    single-run call (`:11976`) and at **every** sweep branch (impact
    `:11717`, borrow `:11755`, funding `:11793`, latency/fill-rate
    `:11834`, commission `:11873`, slippage `:11916` — grep
    `max_participation_rate=` in that handler and mirror each), all
    routed through `_optimize_sweep_coefficient`.
  - `_optimize_sweep_coefficient` (`:9126`): new parameter (`:9134`)
    with the args-fallback convention (parse from CLI args when the
    caller passes none, as in `_cpcv_sweep_coefficient` /
    `_oos_sweep_coefficient` / `_walk_forward_sweep_coefficient`;
    fallback at `:9190`), forwarded to its `parameter_optimization`
    call (`:9226`), and recorded in the sweep row next to
    `max_participation_rate` (`:9275`; that row already surfaces the
    flat cap, unlike the Monte-Carlo rows — see next task).
  - The three existing flag helps updated from "Walk-forward, CPCV,
    and out-of-sample only" / "Out-of-sample only" to "Walk-forward,
    CPCV, out-of-sample, and optimize only" (`:14048` walk-forward,
    `:14090` CPCV, `:14116` out-of-sample).
  - Persisted-artifact note (verified by inspection, recorded in
    addendum §8): `run_parameter_optimization` has **no**
    summary-config dict recording `max_participation_rate` (unlike the
    walk-forward / CPCV / OOS handlers) — the single-run artifact
    `parameter_optimization.json` is the ranked `results` list
    itself, in which each combo now records the key; sweep rows
    record it via the helper. No separate config key was invented.
  - Measurement only: no return, cost, pin, fixture, or CLI default
    changed; unset leaves every pre-existing number unchanged.
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 records the
  parameter-optimization slice and what remains (`run_backtest.py` /
  Monte-Carlo threading; liquidity-event validation).
- **Tests:** `tests/test_regime_participation_caps.py` grew 31 → 36
  (5 new; the session-254 CLI-scope test updated in place — optimize
  flag now present, monte-carlo asserted absent):
  binding every-combo capacities recomputed independently from raw
  bars as `min(impact, rate_last * binding_ADV) / (1 + drag *
  holding)` (whole-data window, uniform 0.0001 mapping over all
  detector labels, leverage 2.0 / funding 0.03 pins the drag
  denominator, holding = 1/252 for the daily fixture), including the
  `capacity_detail` piece-by-piece with both new keys; unset/None
  parity over capacities, trends, details, and Sharpes plus
  impact-only recomputation; fail-fast invalid rates; sweep-helper
  forwarding (args fallback and explicit override, monkeypatched
  capture, row recording); CLI e2e artifact check (ranked list
  records the mapping per combo, every combo binds).

## Verified (actually run)

- Probes first (venv at `/home/runner/work/_temp/kilo-tmp/kilo/venv`,
  Python 3.14.4; probe outside repo at `probe_257.py`): pre-change
  `has_param: False`, kwarg swallowed by `**kwargs` with capacities
  byte-identical capped vs uncapped (649802.4591700658), no result
  key, `participation_capacity` `None`, flag absent from
  `optimize --help` (count 0). Post-change rerun: `has_param: True`,
  capped capacity 64980.24591700658 (exactly 0.1x uncapped), summary
  key + detail keys present with `effective_participation_rate`
  0.0001, Sharpe series identical capped vs uncapped.
- New tests `-k "opt_regime or opt_unset or opt_invalid or opt_sweep
  or optimize_cli"`: **5 passed**; full
  `test_regime_participation_caps.py`: **36 passed**.
- Guard suites in one call with the regime-caps file
  (`test_run_backtest_capacity_optin_guard.py`,
  `test_run_backtest_max_impact_optin_guard.py`,
  `test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`,
  `test_regime_cost_multiplier.py`, `test_regime_detection.py`,
  `test_regime_conditioned_falsification.py`): **115 passed** total
  (36 + the same 79 as sessions 255/256), including the two report
  guards after the §8.3 doc update.
- `tests/test_walk_forward.py -k "estimate_capacity or participation"`:
  **42 passed** (226 deselected) — pre-existing capacity numbers
  unchanged (107s; do not merge this with other CPCV-heavy suites in
  one call).
- `test_walk_forward.py -k optimize`: **15 passed**;
  `-k "monte_carlo or monte-carlo"`: **16 passed** (the Monte-Carlo
  callers of `parameter_optimization` received nothing and are
  unaffected);
  `test_cli_optimize_max_borrow_cost_cap_reflected_in_csv`,
  `test_cli_monte_carlo_max_borrow_cost_cap_reflected`,
  `test_cli_cpcv_regime_impact_coefficients_reflected_in_capacity`:
  **3 passed**; `-k "cli_oos_summary_regime or
  cli_out_of_sample_writes_capacity_per_split"`: **2 passed**.
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`:
  **2 passed**.
- CLI flag scope re-verified by `--help` grep: present on
  walk-forward / cpcv / out-of-sample / optimize, absent from
  monte-carlo. Changed files compile; `git diff --check` clean;
  `QUANT_ALLOW_HELDOUT` unset (checked).

## Approaches tried / failed — do not repeat

- (Sessions 242–256, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars (derive OOS
  windows from the recorded `train_val_test_split` sizes); do not
  describe realized vs helper window-length differences as boundary
  asymmetry; do not combine CPCV-heavy suites in one 120s call; do
  not surface Monte-Carlo summary-only keys in sweep rows; do not
  thread a new parameter through every path/CLI in one slice (stage
  it); do not put a partially-consumed flag on the common CLI parser;
  probe before assuming forwarding exists (254: it did; 255/256/257:
  it did not — `**kwargs` silently swallowed the kwarg).
- (This session) Do not assume `run_parameter_optimization` has a
  summary-config dict to record into just because the other handlers
  do — verified by grep/inspection that it does not (the ranked list
  is the artifact). Do not forward regime rates into
  `_calculate_strategy_returns` inside `parameter_optimization`:
  reporting-only, and the flat `max_participation_rate` position
  scaling there is untouched. Note the per-combo `capacity_detail`
  is a 5-key subset dict (not the full `estimate_capacity` dict);
  its two new keys were added by explicit probe-based decision in
  addendum §8, not by blanket-copying the whole estimate dict.

## What remains unresolved

- §8.3: threading through the Monte-Carlo paths in `walk_forward.py`
  (the last subcommand without the flag) and through `run_backtest.py`
  remains future work (CLI flag is walk-forward + CPCV + out-of-sample
  + optimize only until each consumer exists).
- §8.3: validation against a known liquidity event (no event dataset
  committed) remains future work.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only.

## One precise next task

Thread `regime_participation_rates` through the Monte-Carlo paths in
`walk_forward.py` exactly as `max_participation_rate` is threaded
there today — the last `walk_forward.py` subcommand without the flag:
addendum §9 to `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
first (probe first — `run_monte_carlo` builds `returns` via
`_calculate_strategy_returns` and then resamples them, so verify by
probe/inspection which capacity numbers exist to bind: the sweep
helper's per-point `estimate_capacity` (`:12402`), `run_monte_carlo`'s
own `estimate_capacity` for the summary capacity (`:13010`), and the
two `parameter_optimization` calls (`:12244` in
`_monte_carlo_sweep_coefficient`, `:12765` in `run_monte_carlo`,
the latter only when a `--param-grid` is searched)); parameter
default `None` next to `max_participation_rate` in
`_monte_carlo_sweep_coefficient` (`:12178`) with the args-fallback
convention (`:12235` area: parse from CLI args via
`_parse_regime_participation_rates` when the caller passes none),
forwarded to: its `parameter_optimization` call (`:12244`, forwarding
at `:12265`), and its `estimate_capacity` call (`:12402`). **Not**
forwarded into either `_calculate_strategy_returns` call (`:12298`
sweep helper, `:12823` run_monte_carlo): reporting-only, as in every
prior slice (the flat `max_participation_rate` position scaling in
those calls stays untouched). In `run_monte_carlo`: parse once via
`_parse_regime_participation_rates` right after its
`max_participation_rate` check (`:12508`), forward at **every**
`_monte_carlo_sweep_coefficient(` call site there (impact `:12536`,
borrow `:12578`, funding `:12617`, latency/fill-rate `:12656`,
commission `:12733` area — grep `max_participation_rate=` in that
function and mirror each, plus any further sweep branches), at the
`parameter_optimization` call (`:12765`, forwarding at `:12786` — note
this one currently reads `getattr(args, ...)` inline; mirror it with
the parsed variable), and at the summary `estimate_capacity`
(`:13010`); record `mc_results["summary"]["regime_participation_rates"]`
next to `mc_results["summary"]["max_participation_rate"]` (`:13041`,
dict copy or `None`) and in the persisted config dict next to
`"max_participation_rate": getattr(args, ...)` (`:13118`, the parsed
mapping). Decide explicitly (probe + record in the addendum) whether
the Monte-Carlo sweep rows should record it: the prior-session rule
is do not surface Monte-Carlo *summary-only* keys in sweep rows, and
the `_monte_carlo_sweep_coefficient` row does not surface
`max_participation_rate` today (verify) — so default to **not** adding
it to sweep rows, recording the mapping only in the summary/config.
CLI: add `--regime-participation-rates` to the `monte-carlo` subparser
only (not the common parser; it is the last subparser without it),
and update the four existing flag helps from "Walk-forward, CPCV,
out-of-sample, and optimize only" to name all five subcommands; the
new flag's help names monte-carlo only, in the established style.
Pin with synthetic-data tests in
`tests/test_regime_participation_caps.py` asserting (a) with a binding
uniform rate the Monte-Carlo summary capacity and the sweep helper's
capacity point recompute independently from the raw bars as
`min(impact, rate_last * binding_ADV) / (1 + drag * holding)` (the
whole-data window, as both calls use the full `data`); (b) with the
parameter unset every Monte-Carlo capacity number is unchanged and
the summary key is `None`; (c) fail-fast is inherited via
`_parse_regime_participation_rates` at parse time (assert the CLI
rejects an invalid mapping, following the existing handler pattern —
note handlers parse without a try/except print-and-return for this
flag in sessions 254–257, so match whichever behaviour the probe
shows and pin that); (d) the sweep-helper forwarding pattern (args
fallback + explicit override, monkeypatch capture like sessions
254–257, capturing `_monte_carlo_sweep_coefficient`'s inputs or its
`parameter_optimization`/`estimate_capacity` calls); (e) CLI `--help`
scope assertions updated (flag now present on `monte-carlo --help` —
after this slice every subcommand consumes it, so the scope test
becomes a presence-on-all-five assertion). Do not author V65; keep
`QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; do not
weaken validation or change any CLI default; Monte-Carlo resampling
must consume the identical return series with and without the
parameter (reporting-only — assert summary/base metrics unchanged
in the unset-parity test beyond capacities if the fixture allows);
all existing regression guards must continue to pass.
