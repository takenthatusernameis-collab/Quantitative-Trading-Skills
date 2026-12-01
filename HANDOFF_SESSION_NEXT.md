# Handoff — Next Session

## Prior assignment executed (this session)
Added `test_walk_forward_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py` — a benchmark-aware WALK-FORWARD falsification test for simple momentum on the triple panel (AAPL/MSFT/GOOGL), mirroring the dual momentum benchmark-aware walk-forward pattern.
Verified: new test → 2 passed; standalone `python3 <file>` → OK; `-k simple_momentum` → 36 passed (was 34), 1873 deselected. Pinned metrics captured by running first; verdict NOT SUPPORTED. No commit made.

## One precise next task (bounded, evidence-based, this tree)
Add a benchmark-aware WALK-FORWARD falsification test for RSI mean reversion on the committed triple panel (AAPL/MSFT/GOOGL).
- Gap evidence: `test_walk_forward_rsi_mean_reversion_real_triple_aapl_msft_googl.py` exists with NO benchmark comparison; `test_walk_forward_rsi_mean_reversion_benchmark_aware_real_pair_aapl_googl.py` already demonstrates the benchmark-aware pattern (pair); no benchmark-aware walk-forward RSI test exists for the TRIPLE.
- Strategy: `build_strategy("rsi_mean_reversion", json.dumps(params))`; default params period=14, oversold=30, overbought=70, neutral=50 (strategy_builder.py:1876,1940).
- Deliverable: `test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py` with train/test/step=12/12/12, book pricing, 3bp costs, MSFT benchmark, apply_deflation=True, validate_pit=True; honest NOT SUPPORTED verdict; pinned metrics (rel tol) captured by running first, never tuned to force SUPPORT.
- Verify: `python3 -m pytest <new test> -q` passes; `-k simple_momentum` and `-k rsi_mean_reversion` stay green. Do NOT commit unless the user explicitly asks.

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
