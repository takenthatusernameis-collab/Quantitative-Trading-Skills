# Handoff — Next Session

## Prior assignment executed (this session)
Verified the benchmark-aware WALK-FORWARD falsification test for RSI mean reversion
on the triple panel (AAPL/MSFT/GOOGL) already exists and is committed:
`test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`
→ 2 passed (pytest), standalone → OK. No regression: `-k rsi_mean_reversion` → 41 passed,
`-k simple_momentum` → 36 passed. No commit made. The RSI task is DONE; do not
re-implement it.

## One precise next task (bounded, evidence-based, this tree)
Add a benchmark-aware WALK-FORWARD falsification test for z-score mean reversion on
the committed triple panel (AAPL/MSFT/GOOGL) — a genuine gap:
- `test_walk_forward_zscore_triple_real_aapl_msft_googl.py` (base, NO benchmark) exists.
- `test_zscore_benchmark_aware_real_triple_aapl_msft_googl.py` exists but is NOT walk_forward-based.
- `test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py` is walk_forward+benchmark but PAIR only.
- No `test_walk_forward_zscore_benchmark_aware_real_triple_aapl_msft_googl.py`.
- Strategy: `build_strategy("multi_pair_zscore_mean_reversion", json.dumps(params))` (strategy_builder.py:1881); default params period=20, entry_z=2.0, exit_z=0.5 (strategy_builder.py:1945).
- Deliverable: `test_walk_forward_zscore_benchmark_aware_real_triple_aapl_msft_googl.py` mirroring the simple momentum/RSI benchmark-aware walk-forward tests: train/test/step=12/12/12, book pricing, 3bp costs, MSFT benchmark, apply_deflation=True, validate_pit=True; honest NOT SUPPORTED verdict; pinned metrics (rel tol) captured by running first, never tuned to force SUPPORT.
- Verify: `python3 -m pytest <new test> -q` passes; standalone `python3 <new test>` → OK; `-k zscore` and `-k simple_momentum`/`-k rsi_mean_reversion` stay green. Do NOT commit unless the user explicitly asks.

## Constraints
- Do not commit unless the user explicitly asks. Offline; committed fixtures only.
- Do not modify engine code unless the root cause is in the library.
- `pytest` via `python3 -m pytest`; probes via direct `python3 <file>`.
- `background_process` uses a separate FS namespace — foreground `python3` only.
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.
- Default `panel_warmup=False` must not change (190+ session artifacts).

## What remains unresolved (background, not this task)
- Offline `results/` omega regeneration (blocked).
- `panel_warmup=False` default change (needs regression-repin + user approval).
- Root scratch probes duplicate committed tests; retirement is cosmetic/deferred.

(End of file)
