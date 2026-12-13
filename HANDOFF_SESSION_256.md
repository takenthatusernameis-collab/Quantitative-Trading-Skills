Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 256 — §8.3 regime-dependent participation caps, out-of-sample threading slice)

- **Executed the task assigned in session 255's handoff** (thread
  `regime_participation_rates` through `out_of_sample_validation`
  exactly as `max_participation_rate`; do not author V65).
  Pre-registered first in addendum §7 of
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
  (line numbers below are post-change).
- **Probe finding (recorded in the addendum, not silently assumed):**
  like CPCV (session 255) and unlike walk-forward (session 254), the
  OOS forwarding did **not** already exist. `out_of_sample_validation`
  had no such parameter; passing it was silently swallowed by
  `**kwargs` (synthetic 600-bar probe `probe_256.py`, uniform binding
  rate 0.0001 over all detector labels, impact coefficient 0.5:
  whole-sample capacity stayed at the uncapped impact value
  567539.61…, no `summary["regime_participation_rates"]` key, test
  `capacity_detail["participation_capacity"]` stayed `None`, and the
  validation/test window capacities were likewise unchanged). This
  slice therefore closed the whole gap:
  - Parameter `regime_participation_rates` (default `None`) next to
    `max_participation_rate` in `out_of_sample_validation`
    (`walk_forward.py:7623`), with the same fail-fast entry validation
    as `walk_forward_analysis` / `cpcv_analysis` immediately after the
    existing `max_participation_rate` check (`:7742`; dict of finite,
    > 0, non-bool, numeric rates).
  - Forwarded to: both internal parameter-selection calls
    (`walk_forward_analysis` `:7977`, `cpcv_analysis` `:8010` — both
    accept the parameter since sessions 254/255), the
    validation-window `estimate_capacity` (`:8135`), the test-window
    `estimate_capacity` (`:8249`), and the whole-sample summary
    `estimate_capacity` (`:8669`). **Not** forwarded into the
    `_calculate_strategy_returns` calls (validation `:8105`-ish, test
    `:8222`-ish): regime caps are reporting-only (affect the capacity
    estimate, never returns/positions), as in every prior slice.
    Book-based capacity paths untouched.
  - `summary["regime_participation_rates"]` recorded next to
    `summary["max_participation_rate"]` (`:8683`, dict copy or `None`
    when unset/empty).
  - CLI `--regime-participation-rates` on the **out-of-sample
    subparser only** (`:14060`; absent from `optimize --help` and
    `monte-carlo --help`, verified). `run_out_of_sample_validation`
    parses it once via `_parse_regime_participation_rates` right after
    its `max_participation_rate` check (`:13205`), forwards it at the
    single-run call (`:13496`) and at **every** sweep branch (impact
    `:13224`, borrow `:13260`, funding `:13296`, latency/fill-rate
    `:13335`, commission `:13371`, slippage `:13412` — grep
    `max_participation_rate=` in that function and mirror each), and
    records the parsed mapping in the persisted OOS summary config
    next to `max_participation_rate` (`:13773`).
  - `_oos_sweep_coefficient` (`:9245`): new parameter with the
    args-fallback convention (parse from CLI args when the caller
    passes none, as in `_cpcv_sweep_coefficient` /
    `_walk_forward_sweep_coefficient`), forwarded to its
    `out_of_sample_validation` call (`:9369`) — so every OOS sweep
    point applies the same caps as the single run.
  - Walk-forward and CPCV flag help updated from "Walk-forward and
    CPCV only" / "CPCV only" to "Walk-forward, CPCV, and out-of-sample
    only".
  - Measurement only: no return, cost, pin, fixture, or CLI default
    changed; unset leaves every pre-existing number unchanged.
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 records the
  out-of-sample slice and what remains (`parameter_optimization` /
  `run_backtest.py` / Monte-Carlo threading; liquidity-event
  validation).
- **Tests:** `tests/test_regime_participation_caps.py` grew 26 → 31
  (5 new; the session-254 CLI-scope test updated in place — OOS flag
  now present, `optimize --help` asserted absent):
  binding summary / validation-window / test-window capacities
  recomputed independently from raw bars per window (windows sliced
  from the recorded `train_val_test_split` sizes; uniform 0.0001
  mapping over all detector labels makes each window's `rate_last`
  the same binding scalar; leverage 2.0 / funding 0.03 pins the drag
  denominator, holding = 1/252 for the daily fixture), including the
  test `capacity_detail` piece-by-piece and the inner
  `validation_results` summary recording; unset/None parity over
  summary + validation/test capacities, trends, detail, and inner
  validation keys plus impact-only recomputation; fail-fast invalid
  rates; sweep-helper forwarding (args fallback and explicit
  override, monkeypatched capture); CLI e2e artifact check (config +
  summary record the mapping, all three windows bind).

## Verified (actually run)

- Probes first (venv at `/home/runner/work/_temp/kilo-tmp/kilo/venv`,
  Python 3.14.4; probe outside repo at `probe_256.py`): pre-change
  `has_param: False`, kwarg swallowed by `**kwargs` with capacities
  byte-identical capped vs uncapped and no summary key, flag absent
  from `out-of-sample --help` (count 0). Post-change rerun:
  `has_param: True`, summary/validation/test capacities all bind at
  exactly 0.1 × uncapped (56753.96… / 60222.11… / 56753.96…), summary
  and inner-validation keys present, test
  `participation_capacity` = 56753.96….
- `tests/test_regime_participation_caps.py -k "oos or out_of_sample"`:
  **5 passed**; full file: **31 passed**.
- Guard suites in one call with the regime-caps file
  (`test_run_backtest_capacity_optin_guard.py`,
  `test_run_backtest_max_impact_optin_guard.py`,
  `test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`,
  `test_regime_cost_multiplier.py`, `test_regime_detection.py`,
  `test_regime_conditioned_falsification.py`): **110 passed** total
  (31 + the same 79 as session 255), including the two report guards
  after the §8.3 doc update.
- `tests/test_walk_forward.py -k "estimate_capacity or participation"`:
  **42 passed** (226 deselected) — pre-existing capacity numbers
  unchanged (107.7s; do not merge this with other CPCV-heavy suites
  in one call).
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`:
  **2 passed**.
- `test_walk_forward.py -k "cli_out_of_sample_writes_capacity_per_split
  or cli_oos_summary_regime"`: **2 passed**.
- CLI flag scope re-verified by `--help` grep: present on
  walk-forward / cpcv / out-of-sample, absent from optimize /
  monte-carlo. Changed files compile; `git diff --check` clean;
  `QUANT_ALLOW_HELDOUT` unset (checked).

## Approaches tried / failed — do not repeat

- (Sessions 242–255, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars (derive OOS
  windows from the recorded `train_val_test_split` sizes — the
  session-256 tests do this); do not describe realized vs helper
  window-length differences as boundary asymmetry; do not combine
  CPCV-heavy suites in one 120s call; do not surface Monte-Carlo
  summary-only keys in sweep rows; do not thread a new parameter
  through every path/CLI in one slice (stage it); do not put a
  partially-consumed flag on the common CLI parser; probe before
  assuming forwarding exists (254: it did; 255/256: it did not —
  `**kwargs` silently swallowed the kwarg).
- (This session) Do not map only one window's last regime in an OOS
  test and expect every window to bind: each window's
  `estimate_capacity` detects regimes on its own slice, so an
  unmapped window correctly stays uncapped. The uniform-label
  mapping in the new tests is the deliberate fix. Do not forward
  regime rates into `_calculate_strategy_returns`: regime caps are
  reporting-only. Note `validation_performance["capacity"]` is a
  scalar point (only the test window carries a `capacity_detail`
  dict) — the session-255 handoff's "dicts" phrasing was approximate;
  `summary["validation_capacity"]` / `["test_capacity"]` mirror those
  scalars.

## What remains unresolved

- §8.3: threading through `parameter_optimization` (and with it the
  `optimize` CLI flag), `run_backtest.py`, and the Monte-Carlo paths
  remains future work (CLI flag is walk-forward + CPCV + out-of-sample
  only until each subcommand consumes it; the Monte-Carlo callers of
  `parameter_optimization` at `walk_forward.py:12189` / `:12710` must
  keep passing nothing so the monte-carlo CLI stays unchanged).
- §8.3: validation against a known liquidity event (no event dataset
  committed) remains future work.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only.

## One precise next task

Thread `regime_participation_rates` through `parameter_optimization`
exactly as `max_participation_rate` is threaded there today: addendum
to `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
first (§8, probe first — the function also has `**kwargs` at
`walk_forward.py:1847`, so verify whether the kwarg is currently
swallowed; scouted this session: signature at `:1813` has
`max_participation_rate` at `:1840` and no regime parameter);
parameter default `None` placed next to `max_participation_rate` in
`parameter_optimization`, fail-fast validation mirroring session 255
right after its existing entry checks, forwarded to the single
per-combo `estimate_capacity` call (`:2079`); record
`result["regime_participation_rates"]` (dict copy or `None`) next to
every `result["max_participation_rate"]` in that function — both the
try branch (`:2089`) and the except branch (`:2112`) — and decide
explicitly (probe + record in the addendum) whether the additive
`capacity_detail` subset dict (`:2099`) should also carry it, mirroring
`estimate_capacity`'s own keys. Do **not** forward it into any
`_calculate_strategy_returns` call inside `parameter_optimization`:
reporting-only, as in every prior slice. CLI: add
`--regime-participation-rates` to the `optimize` subparser only
(parser block after walk-forward, ~`:13990`-area post-256), parse via
`_parse_regime_participation_rates` in `run_parameter_optimization`
(`:11606`, right after its `max_participation_rate` check at
`:11638`), forward at **every** `parameter_optimization(` call in
that handler (single run `:11896` plus the sweep branches routed
through `_optimize_sweep_coefficient` (`:9090`, its own
`parameter_optimization` call at `:9159` — give the helper the
parameter with the args-fallback convention and mirror each
`max_participation_rate=` sweep call site at `:11668` / `:11705` /
`:11742` / `:11782` / `:11820` / `:11862`), record it in the persisted
optimize artifacts next to `max_participation_rate` (grep that key in
`run_parameter_optimization`), and update the three existing flag
helps from "Walk-forward, CPCV, and out-of-sample only" / "Out-of-sample
only" to name all four subcommands. The Monte-Carlo callers
(`_monte_carlo_sweep_coefficient` `:12189`, `run_monte_carlo`
`:12710`) must **not** receive it (monte-carlo CLI flag remains
absent). Pin with synthetic-data tests in
`tests/test_regime_participation_caps.py` asserting (a) with a binding
uniform last-regime rate every combo's `capacity` recomputes
independently from the raw bars as `min(impact, rate_last *
binding_ADV [/drag])` (whole-data window, as the per-combo call uses
the full `data`), and its `capacity_detail["participation_capacity"]`
binds; (b) with the parameter unset every
per-combo capacity/detail number is unchanged and
`result["regime_participation_rates"]` is `None`; plus fail-fast, the
sweep-helper forwarding pattern (args fallback + explicit override,
monkeypatch capture like sessions 254–256), and the CLI `--help`
scope assertions updated (flag now present on `optimize --help`,
still absent from `monte-carlo --help`). Do not author V65; keep
`QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; do not
weaken validation or change any CLI default; all existing regression
guards must continue to pass.
