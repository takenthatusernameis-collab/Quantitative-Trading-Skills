# Handoff — Next Session

## Prior assignment executed (this session)
Walk-forward positive control on a synthetic trending panel is DONE: added
`skills/quantitative-backtesting/tests/test_walk_forward_positive_control_synthetic_trending_panel.py`
(deterministic seeded 3-asset panel, alternating rising/falling drift regimes, SMA crossover
via `walk_forward_analysis(panel_pricing="book", ...)`, train 24/test 12/step 12, 2 bps + 1 bps,
apply_deflation=True, validate_pit=True).
- WITH effect: SUPPORTED on all four corrected criteria (oos_sharpe 2.609, total return +3042% vs
  benchmark +12.9%, deflated p=0.0080 < 0.10, alpha p≈1.8e-14 < 0.05), n_periods=7, n_trials=28.
- WITHOUT effect (drift removed, same seeded noise): NOT SUPPORTED (deflated p=0.997, alpha p=0.324).
- Regression guard pins the SUPPORTED verdict's key metrics.
- 7 passed via pytest (new file + EMA triple + SMA triple). No engine change; no `results/` churn.
See `HANDOFF_SESSION_CURRENT.md`.

## One precise next task (bounded, evidence-based, this tree)
Close the benchmark-aware triple-panel coverage gap for `volatility_targeting`, `macd`, and
`bollinger_bands`: these return `periods_with_position=0` on the committed triple panel under
book pricing (no parameter combination could be selected), so they have no benchmark-aware
triple-panel falsification test like EMA/SMA/tsmom/dual_momentum.
- Reproduce `periods_with_position=0` for one of them (e.g. `macd`) on the committed triple
  panel via `walk_forward_analysis(panel_pricing="book", ...)` and inspect
  `summary["no_selection_diagnosis"]` / per-period `selection_outcomes` to identify the root
  cause (flat combos? degenerate training? all failed?).
- If the root cause is a small, reversible engine/library fix, apply it and add a
  benchmark-aware triple-panel test mirroring the SMA/EMA pattern. If it requires engine work
  beyond a small reversible change, do NOT implement; document the root cause + evidence and
  prepare a handoff for the engine-owning session.
- Constraints: offline; committed fixtures only; no engine change unless root cause is in the
  library and is small/reversible; `panel_warmup=False` default must not change; do not tune
  real-data tests to force SUPPORTED.

## What remains unresolved (background)
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).

## Constraints
No commit unless asked; offline; committed fixtures only; do not modify engine code unless the
root cause is in the library; `panel_warmup=False` default must not change without
regression-repin + user approval.

(End of file)
