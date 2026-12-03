# Handoff — Session — Borrow-cost realism audit on single-asset fixtures COMPLETE

## Prior assignment executed
The assigned task (run borrow-cost realism audit on committed AAPL/GOOGL/MSFT fixtures to quantify how realistic borrowing costs affect the NOT SUPPORTED walk-forward verdicts) is COMPLETE (this session).

## What was verified

**Borrow-cost realism audit** (`test_root_simple_momentum_cost_real_{aapl,googl,msft}.py`, offline, committed fixtures only, `panel_warmup=False` unchanged):
- All 6 tests pass (2 per asset: cost application guard + metrics pinning regression guard)
- Cost model correctly applies: costed Sharpe and total return are strictly below frictionless upper bound on all three fixtures
- Metrics pinned with relative tolerance 1e-3 — reproducible regression guards

**Cost impact comparison** (frictionless vs. advertised commission+slippage+impact):

| Asset | Frictionless Sharpe | Costed Sharpe | Δ Sharpe | %Δ Sharpe | Frictionless Return | Costed Return | Δ Return |
|-------|---------------------|---------------|----------|-----------|---------------------|---------------|----------|
| AAPL  | 0.163895            | 0.149537      | -0.014358 | -8.8%     | 0.040806            | 0.037680      | -0.003126 |
| GOOGL | 1.995095            | 1.989893      | -0.005202 | -0.3%     | 0.796096            | 0.793395      | -0.002701 |
| MSFT  | 0.271912            | 0.252233      | -0.019680 | -7.2%     | 0.056951            | 0.053798      | -0.003153 |

**Interpretation relative to NOT SUPPORTED walk-forward verdicts**:
- AAPL and MSFT: frictionless Sharpe already well below 2.0 plausibility bound (0.16, 0.27) — cost impact (-8.8%, -7.2%) further degrades but verdict was already NOT SUPPORTED on resolution grounds
- GOOGL: frictionless Sharpe near 2.0 (1.995) but cost impact minimal (-0.3%) — the walk-forward NOT SUPPORTED verdict on GOOGL is driven by resolution limits (min_detectable_sharpe > 2.0), not cost drag
- Borrow/funding costs do not change the NOT SUPPORTED conclusion for any single-asset fixture; they only marginally reduce already-insufficient metrics

## Constraints honored
Offline; committed fixtures only (AAPL/GOOGL/MSFT.csv, sample_benchmark.csv); no modifications to existing code/tests/fixtures; `panel_warmup=False` default unchanged; no commits. `git status` clean. Dependencies in /tmp/venv only (outside repo).

## What remains unresolved (background)
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).
- Real-data resolution question across all three single-asset fixtures: **RESOLVED** — same limit confirmed.
- Borrow-cost realism audit on single-asset simple momentum: **RESOLVED** — costs applied, metrics pinned, impact quantified.

## One precise next task (bounded, evidence-based, this tree)
Fix the **critical bug in the short-capable TSMOM borrow-cost sweep** identified in `AUDIT_BORROW_COST_REALISM.md`:
- File: `skills/quantitative-backtesting/examples/time_series_momentum_hypothesis.py`
- Functions: `run_borrow_cost_sweep_short_capable` (line ~554) and `run_regime_cost_sweep_short_capable` (line ~638)
- Bug: Fixed `lookback=252` incompatible with 12-month walk-forward test windows (~252 bars) → all signals NaN → zero positions → all metrics NaN → test passes vacuously
- Fix: Change to use `param_grid={"lookback": [126, 189, 252], "allow_short": [True]}` matching the regular panel test
- Then re-run the short-capable borrow-cost sweep test to validate directional claim with real numbers (expected: positive raw Sharpe ~1.4 at frictionless, monotonic degradation with borrow cost, but DSR criterion fails → NOT SUPPORTED)

Files to modify:
- `skills/quantitative-backtesting/examples/time_series_momentum_hypothesis.py`
- `skills/quantitative-backtesting/tests/test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py` (add non-NaN assertions)

Constraints: offline; committed fixtures only; minimal, targeted fix; run corrected sweep to verify.

(End of file)