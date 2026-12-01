# Handoff — Session — Capacity/impact-as-real-cost sweep completed; run-at-capacity verified

## Prior assignment executed
The prior sweep (impact as measurement-only vs real-cost flags) is complete under `results_capacity_impact_cost/`. The follow-up task — run the three strategies **at their reported book capacity** so impact is charged as a real cost — is now also executed and verified under `results_capacity_at_scale/`:

- TSMOM: `--initial-capital 3182491`
- Dual: `--initial-capital 4989708`
- Cross-sectional: `--initial-capital 11200065`
All with `--impact-coefficient 1.0 --max-impact 0.0005 --panel-pricing book`.

Plus the alternative approach (charge impact via worse liquidity): TSMOM at `$100K` with `--impact-coefficient 100.0` and `1000.0` (no `--max-impact` cap).

## What changed
New durable artifacts under `skills/quantitative-backtesting/results_capacity_at_scale/`:
- 5 run directories (3 at-capacity + 2 higher-coefficient TSMOM), each with `walk_forward_summary.json`, `metrics.json`, `report.txt`, `tear_sheet_summary.json`, `tear_sheet.html`, `survivorship_bias.json`.
- `README.md` — method, comparison tables, key findings, reproduction commands, next task.

## Verified (exact numbers from `walk_forward_summary.json` / `metrics.json`, book pricing, triple_panel AAPL/GOOGL/MSFT, 9 OOS periods)

| Strategy | Config | OOS Return | OOS Sharpe | Deflated Sharpe (p) | impact_charged_bps |
|----------|--------|-----------:|-----------:|--------------------:|-------------------:|
| time_series_momentum | at capacity $3,182,491 | +77.20% | 1.0883 | 0.2617 (0.7383) | 0.0029 |
| dual_momentum | at capacity $4,989,708 | -3.97% | -0.3519 | 0.0006 (0.9994) | ~0.00 |
| cross_sectional_momentum | at capacity $11,200,065 | -1.84% | -1.4631 | 0.0000 (1.0000) | ~0.00 |
| time_series_momentum | coeff=1.0, $100K (baseline) | +77.20% | 1.0883 | 0.2617 (0.7383) | 0.0029 |
| time_series_momentum | coeff=100, $100K | +74.02% | 1.0560 | 0.1990 (0.8010) | 0.2925 |
| time_series_momentum | coeff=1000, $100K | +7.52% | 0.1325 | 0.0000 (0.99996) | 2.0708 |

## Key verified findings

### 1. Running at book capacity does NOT charge impact as a real cost
At each strategy's reported book capacity with `--impact-coefficient 1.0 --max-impact 0.0005`, OOS return/Sharpe/DSR are identical to the $100K baseline (matched to 4+ decimals) and `impact_charged_bps` ≈ 0.003 for TSMOM. Reason: deployed notional (gross_book ≈ 0.47 of capital for TSMOM) is a small fraction of ADV for these liquid large-caps, so estimated impact never approaches the 5 bps `--max-impact` threshold. Capital scaling alone cannot make impact a real cost here.

### 2. Impact must be charged via a higher `impact_coefficient`
TSMOM sensitivity:
- coeff=1.0: +77.20%, Sharpe 1.0883, impact 0.003 bps — edge intact
- coeff=100 (100× worse liquidity): +74.02%, Sharpe 1.0560, impact 0.29 bps — edge barely dented
- coeff=1000 (1000× worse liquidity): +7.52%, Sharpe 0.1325, impact 2.07 bps — edge destroyed (DSR p≈1.0)

The break-even impact coefficient for TSMOM lies between 100 and 1000.

### 3. No strategy is statistically significant
All Deflated Sharpe p-values > 0.10 (best 0.7383 for TSMOM). Minimum detectable Sharpe (9 OOS periods, 52 trials): 2.37–3.57, all above the plausibility bound of 2.0. Dual (-3.97%) and cross-sectional (-1.84%) are loss-making under every impact assumption.

## This session — TSMOM impact bisect executed and verified

Ran TSMOM at `$100K` with `--impact-coefficient` 200, 400, 800 (no `--max-impact`, impact is pure cost drag), from `skills/quantitative-backtesting/` on `assets/example_data/real_market_data/triple_panel.csv` (`--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate`, 9 OOS periods, 52 trials). All three runs exit 0; new artifacts under `results_capacity_at_scale/tsmom_coeff{200,400,800}_at_100k/`.

Exact numbers (`walk_forward_summary.json` → `summary` + `book_diagnostic.impact_charged_bps`):

| `--impact-coefficient` | OOS Return | OOS Sharpe | Deflated Sharpe (p) | impact_charged_bps |
|-----------------------:|-----------:|-----------:|--------------------:|-------------------:|
| 1.0 (baseline, prior) | +77.20% | 1.0883 | 0.2617 (0.7383) | 0.003 |
| 100 (prior) | +74.02% | 1.0560 | 0.1990 (0.8010) | 0.29 |
| 200 | +44.90% | 0.9681 | 0.1121 (0.8879) | 0.48 |
| 400 | +40.60% | 0.8899 | 0.0444 (0.9556) | 0.96 |
| 800 | +10.37% | 0.2159 | 0.0002 (0.9998) | 1.66 |
| 1000 (prior) | +7.52% | 0.1325 | 0.0000 (0.99996) | 2.07 |

### Break-even finding
- Edge intact at coeff ≤ 100 (Sharpe ≥ 1.05, return ≥ 74%).
- Edge dented but present at coeff 200–400 (Sharpe 0.89–0.97, return 41–45%).
- Edge materially collapses between 400 and 800 (Sharpe 0.89 → 0.22, return 41% → 10%).
- Edge destroyed at coeff ≥ 800 (Sharpe ≤ 0.22, return ≤ 10%).
- DSR non-significant at **every** coefficient (best p = 0.7383 at baseline), so no coefficient achieves statistical significance — the break-even is about where the apparent economic edge disappears, not where it becomes valid.

Approximate break-even coefficient: between 400 and 800; impact ≈ 1.0–1.6 bps/period (material collapse centered roughly near coeff ~500–600).

## What remains unresolved / one precise next task for the next agent

Refine the bisect to pin the break-even coefficient to a single approximate value: run TSMOM at `$100K` with `--impact-coefficient` 500 and 600 (drop `--max-impact`, same COMMON flags as above), record OOS return/Sharpe/DSR + `impact_charged_bps`, and report the impact bps/period at the coefficient where Sharpe falls materially (expected between the coeff-400 and coeff-800 points already measured). Keep results in `results_capacity_at_scale/`, do not change defaults or pinned tests, preserve a clean working tree, no commit unless explicitly asked.

## Approaches already failed / cautions (do not repeat)
- `--max-impact 0.0005` never binds at these capital levels; capital scaling alone does not charge impact. Do not expect return changes from raising `--initial-capital`.
- `--regime-impact-coefficients` changes capacity measurement only, not returns.
- `background_process` runs in a separate FS namespace — use foreground `python3`.
- Clean working tree: new result directories are untracked; do not commit unless explicitly asked. No modifications to `walk_forward.py`, tests, or pinned expectations.

## Constraints for next session
- Do not change defaults or pinned tests; preserve a clean working tree.
- No profitability claim: verdicts remain NOT SUPPORTED (all DSR p > 0.10).
- Do not commit unless explicitly asked.
