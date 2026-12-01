# Handoff — Session — TSMOM impact bisect (500/600) confirmed complete; panel-warmup verified end-to-end

## Prior assignment executed

The previous handoff asked to refine the TSMOM impact break-even bisect by running `--impact-coefficient` 500 and 600 at `$100K`. Those runs were already executed (artifacts under `skills/quantitative-backtesting/results_capacity_at_scale/tsmom_coeff{500,600}_at_100k/`, created 10:49). I re-extracted and confirmed the exact numbers.

Common flags: `--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate`, no `--max-impact` (impact is pure cost drag), `assets/example_data/real_market_data/triple_panel.csv`, 9 OOS periods, 52 trials.

### Confirmed exact numbers (`walk_forward_summary.json` → `summary` + `book_diagnostic.impact_charged_bps`)

| `--impact-coefficient` | OOS Return | OOS Sharpe | Deflated Sharpe (p) | impact_charged_bps |
|-----------------------:|-----------:|-----------:|--------------------:|-------------------:|
| 1.0 (baseline) | +77.20% | 1.0883 | 0.2617 (0.7383) | 0.003 |
| 100 | +74.02% | 1.0560 | 0.1990 (0.8010) | 0.29 |
| 200 | +44.90% | 0.9681 | 0.1121 (0.8879) | 0.48 |
| 400 | +40.60% | 0.8899 | 0.0444 (0.9556) | 0.96 |
| **500** | **+38.49%** | **0.8497** | **0.0256 (0.9744)** | **1.21** |
| **600** | **+36.41%** | **0.8089** | **0.0139 (0.9861)** | **1.45** |
| 800 | +10.37% | 0.2159 | 0.0002 (0.9998) | 1.66 |
| 1000 | +7.52% | 0.1325 | 0.0000 (0.99996) | 2.07 |

### Break-even finding (now pinned)
- Edge intact at coeff ≤ 100 (Sharpe ≥ 1.05).
- Edge dented but present at coeff 200–600 (Sharpe 0.81–0.97, return 36–45%).
- Edge materially collapses between **600 and 800** (Sharpe 0.81 → 0.22, return 36% → 10%); impact ≈ 1.45–1.66 bps/period.
- DSR non-significant at **every** coefficient (best p = 0.7383 at baseline). Verdict: NOT SUPPORTED.

### Panel-warmup verification (end-to-end, HANDOFF_SESSION_NEXT.md task)
Ran `walk_forward.py walk-forward --data triple_panel.csv --multi-symbol --panel-pricing book --train-months 24 --test-months 12 --step-months 12 --strategy cross_sectional_momentum --param-grid {...}` with and without `--panel-warmup`, output to `/tmp/pw_warmup` and `/tmp/pw_nowarmup` (outside repo; tree clean). Both exit 0.

| | `summary.panel_warmup` | `summary.panel_pricing` | OOS Sharpe | total OOS return |
|---|---:|---:|---:|---:|
| `--panel-warmup` | True | book | -0.1342 | -0.0132 |
| no flag | False | book | -0.2566 | -0.0144 |

All three confirmations met: (1) flag recorded True/False, (2) panel_pricing effective mode book, (3) warmup OOS Sharpe differs from default (-0.1342 vs -0.2566, warmup less negative).

## What changed
- No source/test changes. New artifacts: `results_capacity_at_scale/tsmom_coeff{500,600}_at_100k/` (pre-existing, now confirmed); verification outputs in `/tmp` only.

## Verified
- Coeff 500/600 walk_forward_summary.json + metrics.json parsed successfully; DSR p > 0.10 at both (non-significant).
- Panel-warmup flag, book pricing, and Sharpe delta confirmed for cross_sectional_momentum.
- `git status` clean; no modifications to `walk_forward.py`, tests, committed results, or pinned expectations.

## What remains unresolved
- `results/` stale omega (1.3748) — BLOCKED offline (needs never-committed 2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `walk_forward.py:970` warmup-restart asymmetry flagged as a real methodological concern but deferred (large/risky; changes every published number, breaks pinned tests) pending a dedicated repin session.
- `pytest`/`matplotlib` absent on PATH (environment only).

## Approaches already failed / cautions (do not repeat)
- `--max-impact 0.0005` never binds at these capital levels; capital scaling alone does not charge impact.
- `--regime-impact-coefficients` changes capacity measurement only, not returns.
- `background_process` runs in a separate FS namespace — use foreground `python3`.
- Do not commit unless explicitly asked. No profitability claim (all DSR p > 0.10).

## One precise next task for the next agent

Verify the panel-warmup effect on the **time_series_momentum** protocol (the strategy with the apparent edge) using the bisect configuration, to confirm whether warmup materially changes the "NOT SUPPORTED" conclusion:

- Run `walk_forward.py walk-forward --data assets/example_data/real_market_data/triple_panel.csv --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 1.0 --initial-capital 100000 --strategy time_series_momentum --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --output /tmp/tsmom_pw_warmup --panel-warmup`
- Run the identical command without `--panel-warmup` → `/tmp/tsmom_pw_nowarmup`
- From `skills/quantitative-backtesting/`, foreground `python3`. Write outputs to `/tmp` (outside repo). Confirm: (1) `summary.panel_warmup` True/False, (2) `summary.panel_pricing` == book, (3) OOS Sharpe/DSR differs between warm and cold start, and (4) DSR remains non-significant (p > 0.10) in both. Report exact numbers.
- Constraints: do not change code/tests/pinned numbers; clean working tree; do not commit; offline; committed fixtures only.
