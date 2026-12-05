# Handoff — Session: Completed held-out evaluation for top-2 families

## What changed (this session)

- Added `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`
  (325 lines) — a genuinely out-of-sample held-out evaluation for the top-2 strategy
  families by walk-forward OOS Sharpe:
  1. **Dual Momentum** (walk-forward OOS Sharpe 0.948)
  2. **Z-Score Mean Reversion grid** (walk-forward OOS Sharpe 0.490)

- Held-out period: **Jan 2025 – Dec 2025** (excluded from all prior walk-forward windows,
  which ended at Dec 2024). Training period: Jan 2020 – Dec 2024 (full prior history).

- Pre-registered grids (from walk-forward tests, no tuning):
  - Dual Momentum: `lookback ∈ {189, 252}`, `top_quantile=0.5`, `risk_free_rate=0.0` (2 trials)
  - Z-Score Mean Reversion: `period ∈ {15, 20}`, `entry_z ∈ {1.5, 2.0, 2.5}`, `exit_z=0.5` (6 trials)

- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage), `panel_pricing="book"`.
- Benchmark: MSFT buy-and-hold.
- Falsification criteria (same as walk-forward, pre-registered):
  - Deflated Sharpe Ratio p-value < 0.10
  - Benchmark alpha p-value < 0.05
  - Total OOS return > benchmark total return
  - All must pass for SUPPORTED; honest NOT SUPPORTED otherwise.

## What was actually verified (evidence)

1. New held-out test executes directly with `python3`:
   `python3 skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`
   → **EXIT=0**, prints detailed metrics + comparison table + `BOTH FAMILIES: NOT SUPPORTED`.

   **Dual Momentum (held-out Jan–Dec 2025):**
   - OOS Sharpe: **0.3535** (vs walk-forward 0.948) — positive but decayed
   - Total return: **4.87%** vs benchmark **13.94%** — underperforms
   - DSR p-value: **0.504** (not significant, threshold 0.10)
   - Alpha p-value: ~0 (statistically significant but economically small: 4.1% annualized)
   - **VERDICT: NOT SUPPORTED** (2/4 criteria pass)

   **Z-Score Mean Reversion grid (held-out Jan–Dec 2025):**
   - OOS Sharpe: **-0.489** (vs walk-forward 0.490) — **sign flips negative**
   - Total return: **-10.86%** vs benchmark **13.94%** — underperforms
   - DSR p-value: **0.802** (not significant)
   - Alpha p-value: 0.0 (significant negative alpha)
   - **VERDICT: NOT SUPPORTED** (0/4 criteria pass)

2. Test passes under pytest:
   - `test_heldout_dual_momentum` → PASSED
   - `test_heldout_zscore_mean_reversion` → PASSED

3. Baseline regression guards still pass (re-verified):
   - `test_walk_forward_cold_start_dilution.py` → 4/4
   - `test_panel_warmup_default_locked_regression.py` → 3/3
   - `test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5
   - `test_cpcv_protocol_c_cross_family_comparison.py` → 8/8
   - Consolidated runner `run_benchmark_aware_triple_suite.py` → EXIT=0, ALL NOT SUPPORTED

## What remains unresolved

- `panel_warmup` default stays `False` (opt-in). TSMOM 24/12/12 warm-vs-cold sign
  flip (-0.124 → +0.429) means a blanket default flip would change a published OOS
  verdict. Keep opt-in pending a per-family/per-protocol repin plan (if ever).
- No profitability/capacity claim; all committed verdicts remain NOT SUPPORTED.
- The walk-forward OOS Sharpe signals (0.95 and 0.49) **did not persist** on the
  genuinely held-out period. This is a strong falsification of the hypothesis that
  these families have persistent edge.

## Approaches already tried / failed

- (Prior session) A test depending on `/tmp/wf_warmup_sweep/results.json` was not
  persistent across sessions → replaced with self-contained pinned fixtures.
- (Prior session) A hand-rolled per-asset-then-equal-weight pool with bespoke
  alpha/DSR/beta code produced non-reproducible numbers → switched to engine
  `panel_pricing="book"` mode for cross-family comparability.
- (Prior session) Considered an `hmm_regime` multiplicity-control test as the next
  gap; rejected after inspection — single-config diagnostic, no grid to correct.
- (Prior session) The `cross_sectional_momentum` test's `_run()` returns a 3-tuple
  (result, stdout, warnings) instead of 2-tuple → handled gracefully in runner.
- (This session) The held-out evaluation confirms the walk-forward results were
  specific to the 2020–2024 window; no tuning or parameter changes can rescue
  the verdict without violating pre-registration.

## One precise next task

The held-out evaluation capstone is complete. Both top families fail on genuinely
out-of-sample data. The next high-value methodological step is to **document the
full falsification chain** from in-sample → walk-forward → held-out in a single
reproducible report, and then **identify whether any family warrants further
investigation** (e.g., capacity/turnover analysis, regime-conditional performance,
or a new hypothesis on a different universe/asset class).

Suggested path:
1. Generate a consolidated markdown report summarizing:
   - In-sample hypothesis for each of the 15 families
   - Walk-forward benchmark-aware results (pinned)
   - Held-out results for top-2 (this session)
   - Honest conclusion: no family survives the full chain
2. If capacity/turnover analysis is desired for the top-2, add a diagnostic
   module that computes book turnover, gross/net exposure, and capacity estimates
   on the held-out period (no new optimization, measurement only).
3. Consider whether a different asset universe (e.g., futures, ETFs, international
   equities) or a different hypothesis class (e.g., carry, volatility risk premium)
   should be the next research direction — but only with a fresh pre-registration.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign flip;
  SMA crossover warmup lowers Sharpe; non-uniform deltas across families).
- Prefer honest NOT SUPPORTED verdicts over tuned SUPPORT.
- Any new evaluation must use pre-registered criteria and excluded data.
- Do not re-use the held-out period (Jan–Dec 2025) for any further testing — it
  is now contaminated by inspection.

(End of file - total 120 lines)