Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 253 — §8.3 regime-dependent participation caps, function-level slice)

- **Executed the task assigned in session 252's handoff** (select one
  bounded refinement from §8.3/§8.5, pre-register, smallest slice; do not
  author V65). Chose §8.3 regime-dependent participation rates — the
  bullet with no implementation at all. Pre-registered in
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
  (hypothesis/gap, locked definitions, falsification criteria for the
  slice itself, verification plan).
- **Production code:**
  - `scripts/utils.py`: new pure helper `regime_participation_rate_series`
    (next to `regime_cost_multiplier_series`). Maps causal regime labels
    to per-period cap rates; `None`/empty mapping or missing regimes →
    `None` (common path bit-identical); unmapped labels fall back to
    `default` or stay NaN (uncapped); rates/default must be finite > 0.
  - `scripts/walk_forward.py`: `estimate_capacity` gained opt-in
    `regime_participation_rates` (default `None`). Regimes from causal
    `detect_combined_regime` on first-asset close (same convention as
    `regime_impact_coefficients`); per-period rate replaces the flat cap
    in both the point-in-time reading (last bar's rate × binding ADV,
    × `n_assets` for panels) and the `capacity_trend` series, on both
    branches. Unmapped → flat `max_participation_rate` fallback via the
    helper's `default`; detection failure → flat fallback. Additive keys
    `regime_participation_rates` / `effective_participation_rate`.
    Measurement only: no return, cost, pin, fixture, or CLI default
    changed.
- **Docs:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 now records the
  function-level slice; the pre-registration above records scope
  exclusions (walk-forward/CLI threading; liquidity-event validation;
  backtest-loop position scaling).
- **Tests:** `skills/quantitative-backtesting/tests/test_regime_participation_caps.py`
  (14 tests): closed-form helper cases (mapped/unmapped/no-default/
  default/index-aligned/invalid), binding single-asset pin, flat
  fallback for unmapped last regime, uncapped-when-no-flat, `None`
  equivalence with plain and flat paths, uniform-rates == flat trend,
  stricter-rate monotonicity, invalid-rate rejection, panel
  least-liquid binding pin. Last-regime labels are derived in-test from
  the detector, not hardcoded.

## Verified (actually run)

- Probe first (venv `/home/runner/work/_temp/kilo-tmp/kilo/venv`,
  Python 3.14.4; probe outside repo at
  `/home/runner/work/_temp/kilo-tmp/kilo/probe_253_regime_participation.py`):
  pre-change `estimate_capacity` had no regime-participation parameter;
  synthetic 400-bar seed-7 panel yields mixed combined regimes
  (unknown 199 / bear_high 104 / bear_low 49 / bull_high 39 /
  sideways_high 9), last regime `bear_low`; flat 10% cap did not bind
  (8,404,753 vs impact 420,238).
- `tests/test_regime_participation_caps.py`: **14 passed**.
- `tests/test_walk_forward.py -k estimate_capacity`: **27 passed**
  (241 deselected) — pre-existing capacity numbers unchanged.
- Capacity guards + guard suites + regime suites
  (`test_run_backtest_capacity_optin_guard.py`,
  `test_run_backtest_max_impact_optin_guard.py`,
  `test_anti_vacuous_collection_guard.py`,
  `test_falsification_chain_inventory_regression.py`,
  `test_final_report_resolution_table_regression.py`,
  `test_regime_cost_multiplier.py`, `test_regime_detection.py`):
  **68 passed**.
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`
  + `test_regime_conditioned_falsification.py`: **13 passed**.
- Changed files compile; `git diff --check` clean;
  `QUANT_ALLOW_HELDOUT` unset (checked).

## Approaches tried / failed — do not repeat

- (Sessions 242–252, carried forward) Build benchmark series on the panel
  index explicitly; do not hardcode split bars; do not describe
  realized vs helper window-length differences as boundary asymmetry;
  do not combine CPCV-heavy suites in one 120s call; do not surface
  Monte-Carlo summary-only keys in sweep rows.
- (This session) Do not thread `regime_participation_rates` through
  `walk_forward_analysis`/CLI in the same slice as the function-level
  semantics — seed the staging like §8.4 (function slice + pins first,
  threading next). Do not describe a synthetic ADV construction as
  known-liquidity-event validation.

## What remains unresolved

- §8.3: validation against a known liquidity event (no event dataset
  committed) remains future work.
- §8.3 follow-on: thread `regime_participation_rates` through
  `walk_forward_analysis` / CPCV / `run_backtest.py` CLI (opt-in,
  default `None`), following the §8.4 wiring staging.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only.

## One precise next task

Thread `regime_participation_rates` through `walk_forward_analysis`
(and its CLI parser) exactly as `max_participation_rate` is threaded
today: default `None`, forwarded to every `estimate_capacity` call in
that path, recorded in the summary config next to
`max_participation_rate`. Pin with a synthetic-data walk-forward test
asserting (a) with a binding last-regime rate the summary capacity
recomputes as `min(impact, rate_last * binding ADV [/drag])` with
independent recomputation, and (b) with the parameter unset every
pre-existing walk-forward capacity number is unchanged. Addendum to
`METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first;
do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for
evaluations; do not weaken validation or change any CLI default; all
existing regression guards must continue to pass.
