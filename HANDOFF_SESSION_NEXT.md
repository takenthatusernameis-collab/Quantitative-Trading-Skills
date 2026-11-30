# Handoff — Next Session

## Prior assignment executed (see HANDOFF_SESSION_CURRENT.md for full evidence)

Completed the silent-vacuous panel audit across the capacity-sensitivity / panel capacity test family. All six tests now pass with `periods_with_position > 0` guards where a panel position is expected:

- `test_ema_crossover_capacity_sensitivity_real_triple_aapl_msft_googl.py` (book) — guard present (previously fixed).
- `test_ema_crossover_capacity_sensitivity_net_exposure_real_triple_aapl_msft_googl.py` — guard present.
- `test_simple_momentum_capacity_sensitivity_real_triple_aapl_msft_googl.py` — guard present.
- `test_walk_forward_time_series_momentum_capacity_sensitivity_real_triple_aapl_msft_googl.py` — guard present.
- `test_regime_aware_capacity_real_triple_aapl_msft_googl.py` — ADDED guard (capacity is a pure liquidity property, reportable even when the strategy never trades).
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py` — ADDED guard for both pricing modes + inside the regime-trends loop.

Real defect found: `zscore_mean_reversion` runs vacuous on the triple panel (`periods_with_position == 0`; pairs-style, no multi-asset book — documented coverage gap). The regime-trends loop guard is conditional on `spec.get("expected_book") is not None` so it guards the three panel-trading families without asserting on zscore's documented no-book behavior.

Verified: all six tests `OK`/EXIT 0 twice (deterministic); `periods_with_position == 4` for non-vacuous runs; `periods_with_position == 0` for zscore (expected). Working tree: only the two test files modified (+25 lines), no `results/*.json` churn. Not committed.

## One precise next task (bounded, evidence-based, this tree)

Run the broader walk-forward family (non-protocol-sensitivity) directly with `python3` to confirm no regressions from the hardened guards, offline, committed fixtures only:

- `test_walk_forward_sma_crossover_real_triple_aapl_msft_googl.py`
- `test_walk_forward_cross_sectional_momentum_real_triple_aapl_msft_googl.py`
- `test_walk_forward_time_series_momentum_real_triple_aapl_msft_googl.py`
- `test_walk_forward_dual_momentum_real_triple_aapl_msft_googl.py`
- `test_walk_forward_zscore_multi_pair_real_triple_aapl_msft_googl.py`

Each should print `PASS` and exit 0; every recorded verdict must remain `NOT SUPPORTED` (no cell flips to SUPPORTED). `pytest` is absent on this PATH; direct `python3 <file>` is the verified convention. `git checkout` any regenerated `results/*.json` timestamp churn. Do not commit unless explicitly asked.

## Alternative high-value task (if regression guard not preferred)

Add multi-asset panel support to the registry `donchian_breakout` strategy + a base-triple walk-forward test, mirroring the EMA work (`fdf2a92`). `donchian_breakout` is in `STRATEGY_REGISTRY` (`strategy_builder.py`) with a worked example but `generate_signals` only handles a single DataFrame and has no `generate_target_weights`, so panel runs are silently vacuous and there is no triple-panel base test.
