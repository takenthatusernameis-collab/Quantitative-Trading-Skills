# Handoff — CURRENT: low_volatility multiplicity test verified + ledgered (gate 449); next task pre-registered (CSLV borrow/funding sweep)

## What changed

- The assignment in the previous `HANDOFF_SESSION_CURRENT.md` (add the
  `cross_sectional_low_volatility` multiplicity-control test) was already executed by the
  prior agent and committed in `3d300f9`: `skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_low_volatility_multiplicity_control_real_triple_aapl_msft_googl.py` (2 tests). This session did not duplicate it.
- Fresh gate evidence: `results/gate_serial_449/manifest.tsv` + `SUMMARY.md` + JUnit XML for
  that test (1 row, 2 tests, 0 failed/errors/skipped, 21.416s).
- New pre-registration, frozen before any run: `PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md`
  for the next bounded task (see below). It contains no results and changes no default,
  threshold, grid, fixture, pin, or CLI value.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python`)

- Low-vol multiplicity test: **2 passed in 21.41s** (fresh run, JUnit parsed: 2/0/0/0).
- Guard set 1 (4 committed-JSON/held-out/benchmark guards): **36 passed** (3.35s).
- Guard set 2 (commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA): **24 passed**
  (38.91s).
- `git diff --check`: exit 0. `git status --short`: clean at session start; no tracked
  modifications were made by this verification. No commit was made (no commit authorization).

The low-vol test's honest pre-registered outcome is NOT SUPPORTED: no cell survives BH-FDR
and no lookback survives Romano-Wolf FWER in any fold, consistent with the single-config
result. That is a falsification outcome, not a profitability claim.

## What remains unresolved

- The next task (CSLV borrow/funding sweep) is pre-registered but **not implemented or run**.
  Its expected outcome is deliberately not assumed; the design includes a
  non-discrimination guard (K2) so a zero-drag/inert ladder is reported as
  NOT DISCRIMINATING rather than SUPPORTED.
- Standing constraints unchanged: carry data blocked offline; held-out gated
  (`QUANT_ALLOW_HELDOUT` unset); `resolution_floor` bisect terminal in the shallow clone;
  V70 execution authorization-gated; V69 frozen; falsification chain 64/64 NOT SUPPORTED;
  2026 OOS SMA NOT SUPPORTED (DAR 0.2597 < 0.5).
- The new gate 449 row covers only the low-vol test; it does not replace the 568-row 384
  consolidated manifest or a full ~2781-test gate.

## Approaches already failed / avoided

- No engine, fixture, or existing-test modifications (additive only).
- No commits; no weakening of multiplicity/cost criteria; no threshold/pin/fixture tuning
  to force SUPPORTED; no re-opening closed falsifications; no re-running V66–V69 with
  different seeds/estimators.
- The low-vol task was not re-implemented from scratch because it already existed and was
  committed; re-adding it would have duplicated committed work.

## One precise next task (next agent)

Implement and run the pre-registered **CSLV borrow/funding cost sensitivity**:

1. Read `PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md` (frozen before any run) and the
   existing `test_cross_sectional_momentum_borrow_funding_cost_sweep_real_triple_aapl_msft_googl.py`
   + `examples/cross_sectional_momentum_hypothesis.py::run_borrow_funding_cost_sweep` for
   mechanics. Do not change the pre-registered ladder, criteria, or decision rules.
2. Add `run_cslv_borrow_funding_cost_sweep.py` reusing the low-vol test's
   `_build_panel` / `_walk_forward_periods` / `_strategy_and_benchmark_excess` (extended to
   pass `borrow_cost`/`funding_cost` to the book-priced return calculator). For each rung,
   collapse the 3 lookbacks within each fold by equal-weight averaging, concatenate the 4
   non-overlapping folds, and compute annualized Sharpe/total return; report drag as
   `return(0/0) - return(rung)`. Write only to `results/cslv_borrow_funding_cost_sweep/`.
3. Add a guard test mirroring the CSM sweep, adding K2 (non-discrimination: at least one
   rung with nonzero drag) and K3 (monotone non-improvement) plus the no-vacuity check.
4. Run: sweep script; new guard; guard set 1 (expect 36) + guard set 2 (expect 24);
   `git diff --check` exit 0; `git status --short` showing only new untracked files.
   Add a fresh gate manifest row (e.g. `results/gate_serial_450/`) for the new guard.
5. Record the measured rungs and K1–K4 statuses with the SUPPORTED / NOT SUPPORTED /
   NOT DISCRIMINATING label. Do not commit unless explicitly authorized. If K2 fails,
   report NOT DISCRIMINATING and stop; do not tune the ladder or fixtures to manufacture a
   discriminating result.

Evidence/constraints: offline/committed fixtures only; no new data; no change to any
committed verdict or artifact; P2/P3 outcomes are results, not errors.