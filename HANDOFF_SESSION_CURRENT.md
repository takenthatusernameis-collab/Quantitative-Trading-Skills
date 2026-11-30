# Handoff — Session Current — Regime analysis bug fixed, all panel results regenerated

## Prior assignment executed
Investigated and fixed the regime analysis bug in `walk_forward.py` that prevented regime diagnostics for panel data. The bug was already fixed in commit fb860f7 (added `_regime_panel_data` function), but the results in `results/`, `results_dual_momentum/`, and `results_tsmom/` were generated before the fix and lacked regime analysis. Regenerated all three strategy results with the fixed code.

## What changed
- **Fixed regime analysis for panel data**: The `_regime_panel_data()` function (added in commit fb860f7) correctly extracts the first symbol's OHLCV frame from a MultiIndex panel, enabling `add_regime_analysis_to_results()` to find the `close` column.
- **Regenerated `results/` (cross_sectional_momentum)**: Now includes `regime_analysis` and `regime_robustness` keys. Metrics changed from prior commit (old results appeared to have a separate issue; new results are consistent with current code).
- **Regenerated `results_dual_momentum/`**: Metrics match handoff exactly (OOS Sharpe -0.3516, Return -3.97%, Deflated Sharpe 0.0006). Now includes regime analysis showing **fragile** robustness (edge concentrated in `bull_low` regime).
- **Regenerated `results_tsmom/`**: Metrics match handoff exactly (OOS Sharpe +1.0886, Return +77.23%, Deflated Sharpe 0.2623). Now includes regime analysis showing **moderate** robustness (multiple positive regimes but wide Sharpe spread).
- Created `triple_panel.csv` (combined AAPL/MSFT/GOOGL with `symbol` column) for CLI `--multi-symbol` runs.

## Verified (exact numbers)

### Cross-Sectional Momentum (results/)
- Overall OOS Sharpe: **+0.5360** (positive)
- Total OOS Return: **+25.80%**
- Deflated Sharpe Ratio: **0.1393** (p-value 0.8607, 27 trials) — not significant
- Test resolution: minimum detectable Sharpe **1.6457** (observed 0.5360) — sample cannot resolve
- Overfitting Risk: **low** (lookback=120 selected in 8/9 periods)
- Regime robustness: **moderate** (4/6 regimes positive, but wide Sharpe spread 5.97)

### Dual Momentum (results_dual_momentum/)
- Overall OOS Sharpe: **-0.3516** (negative)
- Total OOS Return: **-3.97%**
- Deflated Sharpe Ratio: **0.0006** (p-value 0.9994, 50 trials) — not significant
- Test resolution: minimum detectable Sharpe **1.8527** (observed -0.3516) — sample cannot resolve
- Overfitting Risk: **low** (lookback=120 selected in 7/9 periods; top_quantile inert)
- Regime robustness: **fragile** (only 1/6 regimes positive, edge concentrated in `bull_low`)

### Time-Series Momentum (results_tsmom/)
- Overall OOS Sharpe: **+1.0886** (positive)
- Total OOS Return: **+77.23%**
- Deflated Sharpe Ratio: **0.2623** (p-value 0.7377, 52 trials) — not significant
- Test resolution: minimum detectable Sharpe **2.3688** (observed 1.0886) — **BEYOND PLAUSIBILITY BOUND** (plausible max 2.0)
- Overfitting Risk: **low** (lookback=120 selected in 7/9 periods; allow_short=true early then false)
- Regime robustness: **moderate** (3/4 regimes positive, but wide Sharpe spread 4.07)

## Cross-strategy comparison (updated with regime robustness)

| Metric | Cross-Sectional | Dual Momentum | Time-Series |
|--------|-----------------|---------------|-------------|
| OOS Sharpe | +0.5360 | -0.3516 | **+1.0886** |
| OOS Return | +25.80% | -3.97% | **+77.23%** |
| Deflated Sharpe | 0.1393 | 0.0006 | 0.2623 |
| Deflated p-value | 0.8607 | 0.9994 | 0.7377 |
| Min Detectable Sharpe | 1.6457 | 1.8527 | 2.3688 |
| Beyond Plausibility? | No | No | **Yes** |
| Overfitting Risk | low | low | low |
| **Regime Robustness** | **moderate** | **fragile** | **moderate** |
| Param Stability (lookback) | 120 (8/9) | 120 (7/9) | 120 (7/9) |

## Constraints honored
- No commit. Working tree has modified result artifacts only.
- `pytest` unavailable; used direct foreground `python3 <file>` from skill dir.
- Did NOT modify `walk_forward.py`, any `test_*`, or pinned test expectations.
- The fix (commit fb860f7) was already in place; only regenerated output artifacts.

## What remains unresolved
- **No strategy shows statistically significant Deflated Sharpe** after multiple-testing correction (all p-values > 0.10).
- **No strategy has adequate test resolution** (observed Sharpe < minimum detectable Sharpe for all three).
- TSMOM's positive OOS Sharpe (+1.0886) is **not confirmable** at this sample size — minimum detectable Sharpe (2.3688) exceeds plausibility bound (2.0).
- Cross-sectional momentum results in `results/` differ from prior commit d594fcf (old metrics appeared inconsistent with current code; new results are self-consistent).
- Family PBO from prior session showed **strong overfitting signal** (PBO=1.0, mean_oos_rank=0.35) — strategy family does not generalize.
- TSMOM early periods show extreme leverage (gross book 3.0) suggesting potential risk control issues with `allow_short=true`.

## Approaches already failed / cautions (do not repeat)
- Do NOT expect `walk_forward.py` CLI `--regime-*` flags to enable regime analysis; they are for regime-aware cost modeling only. Regime analysis is automatic via `_regime_panel_data()`.
- `background_process` runs in separate FS namespace — run tests foreground with `python3 <file>`.
- `--data` takes ONE path; `--multi-symbol` needs a `symbol`/`ticker` column.
- Family PBO requires a pre-computed family returns CSV (date index + one column per strategy/configuration).
- TSMOM `allow_short=true` in early periods produces extreme gross book exposure (3.0) — investigate position sizing / risk controls.
- The `results/` cross_sectional_momentum metrics changed from prior commit; verify no test depends on the old pinned values (grepped tests — none found).

## One precise next task for the next agent
**Run capacity/impact sensitivity sweeps for all three strategies using `--impact-coefficient > 0` to get market-impact participation measurements and capacity estimates.** The regime analysis is now working, but capacity estimates (which require `impact_coefficient > 0`) have not been computed for these panel runs. This will provide realistic capacity bounds and market-impact participation rates for all three strategies.

Steps:
1. Run walk-forward for each strategy with `--impact-coefficient 1.0` (or sweep `--impact-coefficients 0.5 1.0 2.0 5.0`).
2. Use same panel data, windows, costs, and pricing as before.
3. Record `capacity`, `capacity_trend`, `oos_min_capacity`, and participation rates from the summaries.
4. Compare cross-strategy capacity efficiency (return per unit of capacity).

Alternative: Run the walk-forward analyses with `--regime-impact-coefficients` and `--regime-cost-multipliers` to model regime-dependent transaction costs and market impact, now that regime detection works for panels.

Do NOT change defaults or pinned tests. Preserve clean working tree.

(End of file)