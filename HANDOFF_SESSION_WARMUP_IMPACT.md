# Handoff — Panel cold-start warmup impact analysis (read-only)

## What changed
Nothing in the repo. Read-only verification only; working tree clean (`git status --short` empty). All outputs written to `/tmp/wf_impact/` (outside repo), which can be deleted.

## What was actually verified
Built a combined triple-symbol panel (`/tmp/wf_impact/triple_panel.csv`, 4521 rows, 3 symbols) from the committed fixtures
`skills/quantitative-backtesting/assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv` (concatenated with a `symbol` column — `--data` takes one path and `--multi-symbol` needs a `symbol`/`ticker` column).

Ran `walk_forward.py walk-forward --multi-symbol --panel-pricing book` with `cross_sectional_momentum`, `--train-months 24 --test-months 12 --step-months 12`, `--param-grid '{"lookback": [N]}'`, comparing `--panel-warmup` ON vs OFF across lookbacks 10/20/50 (6 runs, ~11s each, direct foreground `python3` from the skill dir).

Per-cell OOS Sharpe (`summary.oos_sharpe`, `summary.panel_warmup` recorded correctly):

| lookback | warmup ON Sharpe | warmup OFF (default) Sharpe | delta ON−OFF | periods_with_position |
|----------|-----------------|----------------------------|--------------|----------------------|
| 10 | -1.068211798554825 | -1.1457151364475349 | +0.0775 | 3/3 |
| 20 | -1.014785670190838 | -1.0927769147004822 | +0.0780 | 3/3 |
| 50 | -1.19745112286808 | -1.2256256099188967 | +0.0282 | 3/3 |

- All 3 cells move in the documented direction: warmup raises OOS Sharpe (positive delta), matching `references/cost_models.md:396-399`. No sign reversals (all cells negative both ways). Total OOS return also less negative with warmup in all 3 cells.
- Every cell traded all 3 windows (`periods_with_position=3`), so no comparison is confounded by a flat/no-trade window.
- `--panel-warmup` stayed default-off; no defaults or pinned tests touched.

## What remains unresolved
- The asymmetry is **not monotonic in lookback**: delta is ~+0.078 at lookbacks 10/20 but only ~+0.028 at lookback 50, so the cold-start effect is not a simple "flat bars dilute the window" story. Do NOT infer a universal rule from these 3 cells.
- `walk_forward.py:970` warmup-restart asymmetry remains a real methodological concern but large/risky to flip (changes every published panel number, breaks pinned tests); deferred to a dedicated repin session. This analysis did NOT change defaults or pinned tests.
- `results/` stale omega (1.3748) — BLOCKED offline (needs never-committed 2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `pytest` absent on PATH; matplotlib absent (reporting-figure tests fail — environment only).

## Approaches already failed / cautions (do not repeat)
- Do NOT make `panel_warmup=True` the default without a full regression-repin plan (mixed Sharpe impact across protocols, breaks all pinned panel numbers).
- Do NOT recover the 2515-row data from git or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT visible — run tests foreground with `python3 <file>`.
- `--data` takes ONE path; `--multi-symbol` needs a `symbol`/`ticker` column (concatenate per-symbol CSVs first).
- `walk-forward` requires `--param-grid` (JSON string, e.g. `'{"lookback":[20]}'`).

## One precise next task for the next agent
Decide whether the cold-start warmup should become default. Given the non-monotonic lookback result above, the safe bounded next step is a **read-only protocol sweep**: repeat this same warmup-ON/OFF comparison across the other signal families on the committed triple (SMA crossover, time-series momentum, dual momentum, multi-pair z-score) at their pinned lookbacks, using the existing `test_walk_forward_*_protocol_sensitivity*` files as the source of pinned configs/verdicts. Confirm (a) direction of the warmup delta per family and (b) whether any cell flips sign. Report exact numbers; do NOT change defaults or pinned tests; write outputs to `/tmp`. Only after that sweep shows consistent, sign-safe behavior should a repin session be scheduled.

(End of file)
