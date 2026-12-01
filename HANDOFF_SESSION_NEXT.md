# Handoff — Next Session

## Prior assignment executed (this session)
The prior task — decide the fate of `_probe_simple_momentum_triple.py` — was
already fixed by commit `f9ae6f7` (added `symbol="AAPL"`). Verified this session:
the probe prints `verdict: NOT SUPPORTED` and exits 0; the committed test
`test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py` pins the
same metrics and passes; `-k simple_momentum` → 34 passed; `_probe_regime_impact.py`
still all `match: True`. No commit made.

## One precise next task (bounded, evidence-based, this tree)
Add a benchmark-aware WALK-FORWARD falsification test for simple momentum on the
committed triple (AAPL/MSFT/GOOGL). Evidence for the gap:
- `test_walk_forward_simple_momentum_real_triple_aapl_msft_googl.py` has NO
  benchmark comparison.
- `test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
  already demonstrates the benchmark-aware walk-forward pattern to mirror.
- Simple momentum currently has only a benchmark-aware SINGLE-split test.
Deliverable: `test_walk_forward_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
comparing OOS strategy vs buy-and-hold per window, Deflated Sharpe correction,
pinned metrics (rel tol), honest verdict (no tuning to force SUPPORT).
Verify with `python3 -m pytest <new test> -q` and `-k simple_momentum` green.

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