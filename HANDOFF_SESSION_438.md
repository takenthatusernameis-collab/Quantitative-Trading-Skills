# Handoff — session 438: large-cap single-name falsification suite verified (6/6 green)

## What changed

Nothing in the codebase. Working tree clean (`git diff --check` exit 0, `git status --short` empty). No code/metric/threshold/grid/fixture/CLI-default/JSON artifact touched. No commit made.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python` Python 3.14.4)

Ran the benchmark-aware walk-forward falsification tests on the committed real-market US large-cap single-name panel (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD), held-out 2024-01-01..2025-12-31 excluded in code, Protocol C 24/12/12, 3 bps round-trip costs, book pricing, `panel_warmup=False`, Deflated Sharpe + benchmark alpha. All six reproduce their pinned metrics exactly and return an honest **NOT SUPPORTED** verdict:

| Version | Class | OOS Sharpe | DSR p-value | Alpha p-value | Verdict | Pinned metrics reproduce |
|---|---|---|---|---|---|---|
| V13 | cross-sectional low-volatility | -0.5007 | 0.9935 | 0.5183 | NOT SUPPORTED | yes |
| V14 | cross-sectional mean reversion | -1.2549 | 1.0000 | 0.0287 | NOT SUPPORTED | yes |
| V15 | cross-sectional momentum | 0.3961 | 0.5172 | 0.2437 | NOT SUPPORTED | yes |
| V16 | time-series momentum | 0.8186 | 0.2191 | 0.0835 | NOT SUPPORTED | yes |
| V17 | volatility-managed momentum | 0.6102 | 0.5582 | 0.1353 | NOT SUPPORTED | yes |
| V18 | dual momentum | 1.2090 | 0.1480 | 0.0128 | NOT SUPPORTED | yes |

Each test file's `__main__` runs the full suite including the `*_metrics_pinned` regression guard (relative tolerance, never exact equality) and printed `OK - ... completed`. No failures, no regressions.

Files run:
- `test_walk_forward_largecap_single_name_time_series_momentum_benchmark_aware.py` (V16)
- `test_walk_forward_largecap_single_name_cross_sectional_momentum_benchmark_aware.py` (V15)
- `test_walk_forward_largecap_single_name_volatility_managed_momentum_benchmark_aware.py` (V17)
- `test_walk_forward_largecap_single_name_dual_momentum_benchmark_aware.py` (V18)
- `test_walk_forward_largecap_single_name_cross_sectional_mean_reversion_benchmark_aware.py` (V14)
- `test_walk_forward_largecap_single_name_cross_sectional_low_volatility_benchmark_aware.py` (V13)

## What remains unresolved (standing constraints)

- Carry data-blocked offline: no `annualized_carry` in committed fixtures; `real_carry_paths: []`.
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict.
- Shallow clone blocks `resolution_floor` bisect; terminal here.
- Full ~2781-test gate (~2h) deferred.
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66 authorized.
- 2026 OOS SMA crossover NOT SUPPORTED on criterion 3 (DAR 0.2597 < 0.5).

Do not fabricate carry data, edit held-out metrics/thresholds/grids/JSON, tune to force SUPPORTED, or re-run the full gate unchanged.

## One precise next task (next agent)

The `_real`-suffixed largecap single-name variants still need the same pinned-metrics verification:
- `test_walk_forward_cross_sectional_momentum_benchmark_aware_largecap_single_name_real.py`
- `test_walk_forward_time_series_momentum_benchmark_aware_largecap_single_name_real.py`
- `test_walk_forward_cross_sectional_mean_reversion_benchmark_aware_largecap_single_name_real.py`
- `test_walk_forward_sma_crossover_benchmark_aware_largecap_single_name_real.py`
- `test_walk_forward_dual_momentum_benchmark_aware_largecap_single_name_real.py`

First confirm each has a populated `_EXPECTED` dict (not an empty placeholder that `pytest.skip`s), then run each with `/tmp/quant_venv/bin/python <file>`, expect the pinned metrics to reproduce and an honest NOT SUPPORTED verdict, and confirm `git status --short` empty / `git diff --check` exit 0. If any are placeholders (`_EXPECTED` empty → skip), record that as a gap: the first locked-grid run must produce the pinned metrics before the regression guard is live.

Do not commit unless explicitly authorized; do not weaken validation or tune thresholds/pins/fixtures to force SUPPORTED.
