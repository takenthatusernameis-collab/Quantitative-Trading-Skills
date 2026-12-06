# Handoff — V8 Complete: Crypto Time-Series Momentum NOT SUPPORTED

## What changed (this session)
- Verified the V8 walk-forward test file already exists at `skills/quantitative-backtesting/tests/test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py` (created earlier at 18:53).
- Executed the benchmark-aware walk-forward test for Crypto Time-Series (Absolute) Momentum on real-market crypto spot (BTC-USD, ETH-USD) with Protocol C 24/12/12, 10 bps round-trip, book pricing, held-out 2024-01-01..2025-12-31 excluded, panel_warmup=False, apply_deflation=True, validate_pit=True.
- Verified V8 crypto_real fixtures and held-out exclusion enforcement (panel ends 2023-12-31; last test window 2022-11-11 → 2023-11-08; n_periods=4).
- Regression guards: 20/20 pass across 4 suites (cold-start dilution, panel_warmup default, Protocol C warmup true, CPCV cross-family).
- V8 completion record already exists at `V8_COMPLETION_RECORD.md` with correct verdict table.

## Verdict
| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | C1 Sharpe>0 | C2 Ret>BM | C3 DSR p<0.10 | C4 Alpha p<0.05 | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Crypto Time-Series Momentum | 0.8791 | 7.6292 | 6.6902 | 0.6433 | 0.2580 | PASS | PASS | FAIL | FAIL | NOT SUPPORTED |

The class clears raw Sharpe>0 and return>benchmark but fails multiple-testing (DSR p=0.64 ≥ 0.10) and benchmark-alpha (α p=0.26 ≥ 0.05) corrections net of 10 bps costs. No class warrants held-out evaluation.

## What remains unresolved
- None for V8. Direction closed per decision rule.

## One precise next task (for next agent)
Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12, `V6_COMPLETION_RECORD.md`, `V7_COMPLETION_RECORD.md`, and `V8_COMPLETION_RECORD.md`, the falsification chain now spans **eight universes, 38 evaluations, 38 NOT SUPPORTED** (37 prior + V8 crypto spot). Any continuation requires a **fresh pre-registration** for a genuinely distinct direction (new universe, new hypothesis class, or both) with:
- Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
- Exact pre-registered criteria and an excluded held-out period not overlapping any data used so far
- Costs, book pricing, `panel_warmup=False` default appropriate to the universe
- **A held-out exclusion that is actually enforced in code and verified** (see V8 defect fixed — do not repeat the docstring-vs-code mismatch)
- Honest NOT SUPPORTED over tuned SUPPORT
- All existing regression guards passing

No evaluation may run until that pre-registration is complete.
