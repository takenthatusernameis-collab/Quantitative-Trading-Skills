Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 254 — §8.3 regime-dependent participation caps, walk-forward threading slice)

- **Executed the task assigned in session 253's handoff** (thread
  `regime_participation_rates` through `walk_forward_analysis` and its
  CLI parser exactly as `max_participation_rate`; do not author V65).
  Pre-registered first in addendum §5 of
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`.
- **Probe finding (recorded in the addendum, not silently assumed):**
  the core forwarding already existed — `walk_forward_analysis`
  accepted `regime_participation_rates` (default `None`) and passed it
  to both of its `estimate_capacity` calls (per-period at
  `walk_forward.py` ~1300 and whole-sample ~1561), and a synthetic
  probe confirmed the summary capacity binds. The remaining gaps this
  slice closed:
  - Fail-fast validation at `walk_forward_analysis` entry (dict of
    finite, > 0 rates; bool/non-numeric rejected), mirroring
    `max_participation_rate` — previously an invalid rate was only
    rejected later inside `estimate_capacity`.
  - `summary["regime_participation_rates"]` recorded next to
    `summary["max_participation_rate"]` (dict copy or `None`).
  - New JSON parser `_parse_regime_participation_rates` (next to
    `_parse_regime_cost_multipliers`; non-object / non-numeric / bool /
    non-finite / <= 0 values raise `ValueError`).
  - CLI `--regime-participation-rates` on the **walk-forward
    subparser only** (deliberately not the common parser: CPCV /
    OOS / optimize / Monte-Carlo do not consume it yet, and a common
    flag they silently ignore would be a methodological no-op — the
    anti-pattern `main()` already guards against for cap sweeps).
  - `run_walk_forward`: parses, forwards to `walk_forward_analysis`,
    and records the parsed mapping in the persisted summary config
    next to `max_participation_rate`.
  - `_walk_forward_sweep_coefficient`: new parameter with the
    `regime_cost_multipliers` args-fallback convention, forwarded to
    its `walk_forward_analysis` call, so every sweep point applies the
    same caps as the single run.
  - Measurement only: no return, cost, pin, fixture, or CLI default
    changed; unset leaves every pre-existing number unchanged.
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 records the
  walk-forward slice and what remains (CPCV/OOS/optimize/`run_backtest`
  threading; liquidity-event validation).
- **Tests:** `tests/test_regime_participation_caps.py` grew 14 → 21
  (7 new): binding summary capacity recomputed independently from raw
  bars as `min(impact, rate_last * binding_ADV) / (1 + drag * holding)`
  with a nonzero leverage/funding drag; unset/None parity over summary
  + per-period capacities and trends plus impact-only recomputation;
  fail-fast invalid rates; parser cases; CLI flag scoped to the
  walk-forward subcommand (present in `walk-forward --help`, absent in
  `cpcv --help`); sweep-helper forwarding (args fallback and explicit
  override, via monkeypatched capture); CLI end-to-end artifact check
  (config + summary record the mapping, capacity binds).

## Verified (actually run)

- Probes first (venv recreated at
  `/home/runner/work/_temp/kilo-tmp/kilo/venv`, Python 3.14.4; probes
  outside repo at `probe_254.py` / `probe_254b.py`): pre-change summary
  had no `regime_participation_rates` key, no CLI flag, no parser;
  core forwarding already bound (12971.09 = 0.0001 × ADV vs impact
  129710.86). Post-change rerun: key present, CLI flag present,
  invalid rate raises fail-fast. Drag-variant probe matched the
  closed-form recomputation exactly (cost_adjusted 64972.511…).
- `tests/test_regime_participation_caps.py`: **21 passed**.
- `tests/test_walk_forward.py -k "estimate_capacity or participation"`:
  **42 passed** (226 deselected) — pre-existing capacity numbers
  unchanged.
- Capacity guards + guard suites + regime suites
  (`test_run_backtest_capacity_optin_guard.py`,
  `test_run_backtest_max_impact_optin_guard.py`,
  `test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`,
  `test_regime_cost_multiplier.py`, `test_regime_detection.py`,
  `test_regime_conditioned_falsification.py`): **79 passed**; rerun of
  the two report guards + the regime-caps file after the §8.3 doc
  update: **27 passed**.
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`:
  **2 passed**.
- Manual CLI end-to-end probe on synthetic CSV: flag accepted,
  `walk_forward_summary.json` config and summary both record the
  mapping, capacity binds at `0.0001 × ADV`. Changed files compile;
  `git diff --check` clean; `QUANT_ALLOW_HELDOUT` unset (checked).

## Approaches tried / failed — do not repeat

- (Sessions 242–253, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not describe
  realized vs helper window-length differences as boundary asymmetry;
  do not combine CPCV-heavy suites in one 120s call; do not surface
  Monte-Carlo summary-only keys in sweep rows; do not thread a new
  parameter through every path/CLI in one slice (stage it, as §8.4).
- (This session) Do not put a partially-consumed flag on the common
  CLI parser — subcommands that ignore it would silently run uncapped
  while the researcher believes a cap was applied. Add the flag to a
  subparser only when that subcommand consumes it. Do not re-implement
  the already-present `walk_forward_analysis` → `estimate_capacity`
  forwarding; probe first and close only the gaps that remain.

## What remains unresolved

- §8.3: threading through `cpcv_analysis`, `out_of_sample_validation`,
  `parameter_optimization`, `run_backtest.py`, and the Monte-Carlo
  paths remains future work (CLI flag is walk-forward-only until each
  subcommand consumes it).
- §8.3: validation against a known liquidity event (no event dataset
  committed) remains future work.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only.

## One precise next task

Thread `regime_participation_rates` through `cpcv_analysis` exactly as
`max_participation_rate` is threaded there today: addendum to
`METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first;
parameter default `None` placed next to `max_participation_rate` in
`cpcv_analysis` (`walk_forward.py` ~4914), fail-fast validation mirroring
session 254, forwarded to both CPCV `estimate_capacity` calls
(per-fold ~5538 and whole-sample ~5805), `summary["regime_participation_rates"]`
recorded next to `summary["max_participation_rate"]` (~6028 area), and
the CLI extended the same way (`--regime-participation-rates` added to
the `cpcv` subparser only, parsed via
`_parse_regime_participation_rates`, forwarded by `run_cpcv` ~9498 and
by `_cpcv_sweep_coefficient` ~9347 with the args-fallback convention,
recorded in the CPCV summary config). Pin with synthetic-data CPCV
tests in `tests/test_regime_participation_caps.py` asserting (a) with a
binding last-regime rate the CPCV summary/fold capacities recompute
independently as `min(impact, rate_last * binding_ADV [/drag])`, and
(b) with the parameter unset every pre-existing CPCV capacity number
is unchanged, plus the `cpcv --help` scope assertion updated (flag now
present there, still absent from `out-of-sample --help`). Do not author
V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations;
do not weaken validation or change any CLI default; all existing
regression guards must continue to pass.
