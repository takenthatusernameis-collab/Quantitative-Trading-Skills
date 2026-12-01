# Handoff — Session — artifact refresh ALREADY DONE at HEAD; binding-cost experiment executed

## Prior assignment executed (no code change needed)
Prior handoff (ref HANDOFF_SESSION_194) asked to regenerate the three `*_regimeimpact/` artifacts IN PLACE so their `config` blocks carry the six keys, then `git diff` to confirm only config keys changed. **This is already complete at HEAD** (commits `84eea24` + `fb90e0d`). No source/test/fixture change was required this session.

## What I verified (hard evidence, this session)
All three committed artifacts carry all six keys with correct values:
- `panel_pricing='book'`, `data='assets/example_data/real_market_data/triple_panel.csv'`,
- `regime_impact_coefficients={'bull_low':0.5,'bear_high':1.0}`,
- `regime_cost_multipliers=None`, `max_impact=None`, `impact_aggregation='panel'`
(`walk_forward_summary.json` `config` block; also `tear_sheet_summary.json`).

Metrics match `comparison.md` Part (b) exactly:
- cross_sectional_momentum: total_oos_return=-0.0184182 (-1.84%), capacity_book=13704462.69
- dual_momentum: total_oos_return=-0.0397159 (-3.97%), capacity_book=6105434.39
- time_series_momentum: total_oos_return=0.772106 (+77.21%), capacity_book=3894113.72

`git diff HEAD` on the artifacts = only: `param_stability` key re-ordering (identical pairs), `risk_free_rate` added to dual_momentum `param_stability`, tear-sheet chart-reference refreshes. **No published number changed.** `git status --porcelain` empty (clean tree). Byte-for-byte reproduction confirmed via smoke test to `/tmp/wf_smoke_csmom` (~18s; book capacity 13,704,462.69 identical).

## Binding-cost experiment executed (answers the core open question)
Ran all three strategies with `--impact-coefficient 1000` (flat, impact binds; proven by capacity collapse), same settings as regimeimpact artifacts, outputs in `/tmp/wf_bind_<strategy>` (uncommitted, /tmp only):

| Strategy | baseline Sharpe | binding Sharpe | baseline return | binding return | capacity_book baseline→binding | DSR p |
|---|---|---|---|---|---|---|
| cross_sectional_momentum | -1.4628 | -1.8982 | -1.84% | -6.93% | $13,704,463 → $11,200 | p=1.0000 |
| dual_momentum | -0.3518 | -1.6091 | -3.97% | -26.90% | $6,105,434 → $4,990 | p=1.0000 |
| time_series_momentum | +1.0884 | +0.1325 | +77.21% | +7.52% | $3,894,114 → $4,990 | p=1.0000 |

**Conclusion: no edge survives binding cost.** Even TSMOM (the only positive-return baseline) collapses Sharpe 1.0884→0.1325 (+77.21%→+7.52%) under binding impact; all three DSR p=1.0000 (no statistically confirmable edge). `capacity_book` collapses ~1000×, confirming impact actually binds into returns/capacity. This falsifies "any edge survives realistic impact" on this universe — the charged impact never binds at realistic coefficients, and when forced to bind, every edge dies.

## What remains unresolved
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.
- `walk_forward.py:1028-1052` warmup-restart asymmetry (default `panel_warmup=False` cold-starts each OOS window — first `lookback` bars flat → return dilution; `panel_warmup=True` prepends train window CPCV-style but changes numbers/breaks pinned tests; needs a test-repin plan).

## Approaches already failed / cautions (do not repeat)
- Do NOT re-add the six config keys to code — already present (since 97077f9); artifacts already refreshed at HEAD.
- `--max-impact 0.0005` never binds; capital scaling alone does not charge impact.
- `--regime-impact-coefficients` changes capacity only, not returns (at coefficient ~1.0).
- `background_process` uses a separate FS namespace — foreground `python3` only.
- Do NOT make `panel_warmup=True` the default without a full regression-repin plan.
- `pytest` not on PATH; run tests via `python3 <file>`.

## One precise next task
Investigate + (if approved) resolve the warmup-restart asymmetry at `skills/quantitative-backtesting/scripts/walk_forward.py:1028-1052`: the default `panel_warmup=False` path generates OOS signals on the test window alone, so the first `lookback` bars are flat (signal 0 → 0.0 return) and dilute the window; `panel_warmup=True` prepends the training window (CPCV-style) and slices back to the test index. This is a real point-in-time/warmup-bias control: default cold-start biases OOS returns downward vs a warm-started equivalent. Bounded task: quantify the asymmetry (run the three regimeimpact strategies with `--panel-warmup` vs without, compare total_oos_return / first-bar returns), document whether it is material, and propose a test-repin plan if changing the default. Constraints: default path must stay byte-identical unless a repin plan is approved; do not commit unless the user asks; outputs to /tmp unless approved.
