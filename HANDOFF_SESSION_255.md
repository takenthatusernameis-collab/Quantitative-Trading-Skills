Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 255 — §8.3 regime-dependent participation caps, CPCV threading slice)

- **Executed the task assigned in session 254's handoff** (thread
  `regime_participation_rates` through `cpcv_analysis` exactly as
  `max_participation_rate`; do not author V65).
  Pre-registered first in addendum §6 of
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`.
- **Probe finding (recorded in the addendum, not silently assumed):**
  unlike the walk-forward slice, the CPCV forwarding did **not**
  already exist. `cpcv_analysis` had no such parameter; passing it was
  silently swallowed by `**kwargs` (synthetic 500-bar probe, binding
  `bull_low: 0.0001`: summary capacity stayed at the uncapped impact
  value 649802.46…, no `summary["regime_participation_rates"]` key,
  fold `participation_capacity` stayed `None`). This slice therefore
  closed the whole gap, not just validation/recording:
  - Parameter `regime_participation_rates` (default `None`) next to
    `max_participation_rate` in `cpcv_analysis`, with the same
    fail-fast entry validation as `walk_forward_analysis` (dict of
    finite, > 0, non-bool, numeric rates).
  - Forwarded to both CPCV `estimate_capacity` calls (per-fold test
    window and whole-sample summary). Book-based capacity untouched.
  - `summary["regime_participation_rates"]` recorded next to
    `summary["max_participation_rate"]` (dict copy or `None`).
  - CLI `--regime-participation-rates` on the **cpcv subparser only**
    (parsed via the existing `_parse_regime_participation_rates`;
    absent from `out-of-sample --help`, unchanged). The walk-forward
    flag help now reads "Walk-forward and CPCV only".
  - `run_cpcv`: parses, forwards to the single-run `cpcv_analysis`
    call and explicitly to the impact-sweep `_cpcv_sweep_coefficient`
    calls, records the parsed mapping in the persisted CPCV summary
    config next to `max_participation_rate`.
  - `_cpcv_sweep_coefficient`: new parameter with the args-fallback
    convention (parse from CLI args when the caller passes none, as
    in `_walk_forward_sweep_coefficient`), forwarded to its
    `cpcv_analysis` call — so the borrow/funding/latency/fill-rate/
    commission/slippage CPCV sweeps, which do not pass it explicitly,
    still apply the same caps via the fallback.
  - Measurement only: no return, cost, pin, fixture, or CLI default
    changed; unset leaves every pre-existing number unchanged.
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 records the
  CPCV slice and what remains (out-of-sample / optimize /
  `run_backtest` / Monte-Carlo threading; liquidity-event validation).
- **Tests:** `tests/test_regime_participation_caps.py` grew 21 → 26
  (5 new; the session-254 CLI-scope test updated in place): binding
  CPCV summary + every fold capacity recomputed independently from
  raw bars as `min(impact, rate_last * binding_ADV) / (1 + drag *
  holding)` with `rate_last` from `detect_combined_regime` on that
  window's own close (uniform 0.0001 mapping over all detector labels
  makes each window's rate_last the same binding scalar; leverage 2.0
  / funding 0.03 pins the drag denominator, holding = 1/252 for the
  daily fixture); unset/None parity over summary + per-fold
  capacities/trends plus impact-only recomputation; fail-fast invalid
  rates; sweep-helper forwarding (args fallback and explicit
  override, monkeypatched capture); CLI e2e artifact check (config +
  summary record the mapping, summary and every fold bind).

## Verified (actually run)

- Probes first (venv at `/home/runner/work/_temp/kilo-tmp/kilo/venv`,
  Python 3.14.4; probe outside repo at `probe_255.py`): pre-change
  `cpcv_analysis` signature/sweep helper lacked the parameter, kwarg
  swallowed by `**kwargs` with no effect, flag absent from `cpcv
  --help` and `out-of-sample --help`. Post-change rerun: summary
  capacity binds (64980.25… = 0.1 × uncapped at the 0.0001 last-regime
  rate), summary key present, flag in `cpcv --help` only.
- `tests/test_regime_participation_caps.py`: **26 passed**.
- `tests/test_walk_forward.py -k "estimate_capacity or participation"`:
  **42 passed** (226 deselected) — pre-existing capacity numbers
  unchanged (107.8s; do not merge this with other CPCV-heavy suites
  in one call).
- Guard suites + regime suites
  (`test_run_backtest_capacity_optin_guard.py`,
  `test_run_backtest_max_impact_optin_guard.py`,
  `test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`,
  `test_regime_cost_multiplier.py`, `test_regime_detection.py`,
  `test_regime_conditioned_falsification.py`): **79 passed**; rerun of
  the two report guards + the regime-caps file after the §8.3 doc
  update: **32 passed**.
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`:
  **2 passed**.
- Changed files compile; `git diff --check` clean;
  `QUANT_ALLOW_HELDOUT` unset (checked). Diff is 4 files
  (walk_forward.py +50/−…, tests, preregistration, final report).

## Approaches tried / failed — do not repeat

- (Sessions 242–254, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not describe
  realized vs helper window-length differences as boundary asymmetry;
  do not combine CPCV-heavy suites in one 120s call; do not surface
  Monte-Carlo summary-only keys in sweep rows; do not thread a new
  parameter through every path/CLI in one slice (stage it, as §8.4);
  do not put a partially-consumed flag on the common CLI parser; probe
  before assuming forwarding exists (254: it did; 255: it did not —
  `**kwargs` silently swallowed the kwarg).
- (This session) Do not map only the whole-sample last regime in a
  CPCV fold test and expect every fold to bind: each fold's
  `estimate_capacity` detects regimes on its own test slice (probe:
  fold 0's last regime was `unknown`), so an unmapped fold correctly
  stays uncapped. The uniform-label mapping in the new tests is the
  deliberate fix. Do not forward regime rates into
  `_calculate_strategy_returns`: regime caps are reporting-only
  (affect the capacity estimate, never returns/positions).

## What remains unresolved

- §8.3: threading through `out_of_sample_validation`,
  `parameter_optimization`, `run_backtest.py`, and the Monte-Carlo
  paths remains future work (CLI flag is walk-forward + CPCV only
  until each subcommand consumes it).
- §8.3: validation against a known liquidity event (no event dataset
  committed) remains future work.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only.

## One precise next task

Thread `regime_participation_rates` through `out_of_sample_validation`
exactly as `max_participation_rate` is threaded there today: addendum
to `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
first (§7, probe first — the function also has `**kwargs`, so verify
whether the kwarg is currently swallowed); parameter default `None`
placed next to `max_participation_rate` in `out_of_sample_validation`
(`walk_forward.py` ~7622), fail-fast validation mirroring session 255
right after its existing `max_participation_rate` check (~7730),
forwarded to: the internal parameter-selection calls
(`walk_forward_analysis` ~7924/7953 and `cpcv_analysis`
~7960/7985 — both accept the parameter since sessions 254/255), the
validation-window `estimate_capacity` (~8108), the test-window
`estimate_capacity` (~8222), and the whole-sample summary
`estimate_capacity` (~8641); `summary["regime_participation_rates"]`
recorded next to `summary["max_participation_rate"]` (~8652 area).
Do **not** forward it into the `_calculate_strategy_returns` calls
(validation ~8085, test ~8200): reporting-only, as in every prior
slice. CLI: add
`--regime-participation-rates` to the `out-of-sample` subparser only
(parser block ~13975–14006, `set_defaults` at ~14006), parse via
`_parse_regime_participation_rates` in
`run_out_of_sample_validation` (~13126), forward at **every**
`out_of_sample_validation(` call in that function (single run
~13406/13443 plus the sweep branches at ~13177/13212/13247/13285/
13320/13360 — grep `max_participation_rate=` there and mirror each;
a flag the sweeps silently ignore would repeat the anti-pattern),
record it in the persisted OOS artifacts next to
`max_participation_rate` (config ~13719), and update the walk-forward
+ CPCV flag help from "Walk-forward and CPCV only" to name all three.
Pin with synthetic-data tests in `tests/test_regime_participation_caps.py`
asserting (a) with a binding uniform last-regime rate the summary,
validation-window, and test-window capacities recompute independently
as `min(impact, rate_last * binding_ADV [/drag])` per window (windows
are `validation_performance.capacity` / `test_performance.capacity`
dicts plus `summary["validation_capacity"]` / `["test_capacity"]` /
`["capacity"]` scalars — see the existing flat-cap OOS test at
`test_walk_forward.py` ~8594 for the exact keys), (b) with the
parameter unset every pre-existing OOS capacity number is unchanged,
plus fail-fast and the `out-of-sample --help` scope assertion updated
(flag now present there, still absent from `optimize --help`). Do not
author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for
evaluations; do not weaken validation or change any CLI default; all
existing regression guards must continue to pass.
