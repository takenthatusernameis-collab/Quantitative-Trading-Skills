Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists for the chain).

## What changed (this session, 285 — extend regeneration check to other two capacity dirs)

Executed the session-284 assigned task on `results_capacity/dual_momentum/` and `results_capacity/time_series_momentum/`. **Result: dual_momentum reproduces exactly (finite values); time_series_momentum does not — it drifts by an exact 3× book-scaling factor, explained below.** No committed artifact was overwritten (regeneration went to `/tmp/qbt_regen285_dual`, `/tmp/qbt_regen285_tsmom`, plus untruncated secondaries `/tmp/qbt_regen285_{dual,tsmom}_full`); the only committed change is this handoff.

### Setup (evidence)

- Data/configs from committed provenance, identical method to session 284: `results_capacity/README.md` records `assets/example_data/real_market_data/triple_panel.csv` (AAPL/GOOGL/MSFT); each dir's `walk_forward_summary.json` config and `survivorship_bias.json` (same 3 symbols) were re-read this session and match the README grids, and every config key common to old/new schemas is equal in both regenerations.
- Environment: `/tmp/qbtvenv` with pinned `requirements.txt` deps (numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2); pytest was additionally pip-installed into that scratch venv only (no repo change) to run the normalization regression test below.
- Commands (from `skills/quantitative-backtesting/`, `QUANT_ALLOW_HELDOUT` unset, `--end 2025-07-02` = committed last `test_end`):
  - dual: `walk_forward.py walk-forward --data assets/example_data/real_market_data/triple_panel.csv --strategy dual_momentum --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}' --impact-coefficient 1.0 --end 2025-07-02 --output /tmp/qbt_regen285_dual`
  - tsmom: same with `--strategy time_series_momentum --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --output /tmp/qbt_regen285_tsmom`

## Verified (actually run this session)

Recursive leaf-by-leaf diff (committed-repaired vs regenerated), all regenerated JSON strict-parsing (non-standard constants rejected):

| Dir / artifact | Exact-equal leaves | Numeric drift | null→0.0 | Missing keys | Extra keys in new run |
|---|---|---|---|---|---|
| dual `walk_forward_summary.json` | 1002 | **0** | 0 | 0 | 75 leaves (12 additions, below) |
| dual `metrics.json` | 54 | **0** | 0 | 0 | 0 |
| dual `survivorship_bias.json` | 9 | 0 | 0 | 0 | 0 |
| dual `tear_sheet_summary.json` | 540 | **0** | 12 | 0 | 68 leaves |
| tsmom `walk_forward_summary.json` | 571 | **335** | 0 | 0 | 75 leaves (same 12 additions) |
| tsmom `metrics.json` | 30 | **24** (5 with \|Δ\|<1e-12, 19 systematic) | 0 | 0 | 0 |
| tsmom `survivorship_bias.json` | 9 | 0 | 0 | 0 | 0 |
| tsmom `tear_sheet_summary.json` | 272 | **178** | 10 | 0 | 68 leaves |

- **dual_momentum reproduces exactly.** Headlines identical: 9 periods, total OOS return −3.9744% (`-0.03974406707065259`), OOS Sharpe `-0.35189393929515556`, book capacity $4,989,707.52, worst OOS window $1,761,972.29. `report.txt` byte-identical (1554 B). `best_params_per_period` and all period windows equal. The 12 tear-sheet null→0.0 fields are the same degenerate regime-moment convention already recorded in sessions 283/284 (`compute_regime_performance` defines them 0.0 upstream).
- **time_series_momentum does not reproduce.** Headlines:

  | | Committed | Regenerated today |
  |---|---|---|
  | Total OOS return | +77.199% (`0.7719909427734764`) | +22.538% (`0.22538494612811322`) |
  | OOS Sharpe | 1.0883210864210604 | 0.8989088625231337 |
  | Annualized volatility | 0.21117961225963872 | 0.07039320408654623 (exactly 1/3) |
  | Book capacity (c=1.0) | $3,182,490.75 | $9,547,472.26 (exactly 3×, all 9 periods) |
  | Worst OOS window | $1,352,133.92 | $4,056,401.75 (exactly 3×) |
  | Deflated Sharpe | 0.2616567306910934 | 0.18054960582147794 |

  `report.txt` differs correspondingly (77.20%→22.54%, Sharpe 1.09→0.90). `capacity_notional_weighted` drifts by exactly 9× ($3,182,490.75→$28,642,416.78). Every per-period `book_diagnostic.gross_book` is committed 3.0 → regenerated 1.0; summary `gross_book` 0.471608832807571 → 0.15720294426919032 (exactly 1/3). Drift is confined to return/volatility/capacity/regime blocks downstream of book exposure; basket capacity, config (common keys), `best_params_per_period`, period windows, and survivorship are all exact.
- **Mechanism identified (current code matches its documented, tested contract; committed tsmom artifacts do not):** `StrategyBase._equal_weighted_portfolio_book` (`scripts/strategy_builder.py:74-93`) divides per-asset positions by `n_assets` so book net exposure `sum(w)` equals the scalar mean signal, with the docstring warning that raw per-asset units "would silently leverage a book-priced panel backtest by up to `n_assets`x". `TimeSeriesMomentumStrategy.generate_target_weights` (`strategy_builder.py:1864`, returns at lines 1897/1905/1907) uses that helper. `tests/test_panel_book_normalization_regression.py:61` includes `time_series_momentum` in `UNIT_POSITION_STRATEGIES`, and its header states the raw-units leverage failure mode explicitly. Ran it this session: **19 passed**. Inference (strongly supported by the exact 3.0/1.0 gross-book ratio on this 3-asset panel, not by dated history — this checkout is shallow, 4 commits): the committed tsmom capacity artifacts were produced before that normalization was applied to TSMOM, i.e. under a 3×-levered raw-unit book. **Do not revert the helper** — that would reintroduce the documented leverage bug the regression test guards.
- **Extra keys (both dirs, same additive schema growth as session 284):** 75 leaf extras = `config.{data,panel_pricing="book",impact_aggregation="panel",max_impact,regime_cost_multipliers,regime_impact_coefficients,regime_participation_rates}`, the same keys under `summary`, and the 64-leaf `summary.regime_conditioned_falsification` block. Its verdicts today: dual `NOT SUPPORTED` (0/3 regimes won), tsmom `NOT SUPPORTED` (1/3 won; criterion is ≥2) — neither is a chain verdict; tally stays 64/64.
- **Data extension ruled out for both:** untruncated secondary runs (no `--end`, `/tmp/qbt_regen285_*_full`) are parsed-equal to the truncated runs (`walk_forward_summary.json` equality True for both strategies), same 9 periods. The tsmom drift is therefore the book-scaling change, not the `triple_panel.csv` extension to 2025-12-30.
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → 3/3 PASS. Normalization regression (above) → 19 PASS. `git status` clean apart from this handoff.

## What remains unresolved

- **Committed TSMOM artifacts across families carry the pre-normalization 3× book.** A `gross_book` census this session (no regeneration) found `summary.book_diagnostic.gross_book = 0.471608832807571` — the same stale value — in 18 committed tsmom summaries: `results_capacity/time_series_momentum/`, 8 dirs under `results_capacity_at_scale/` (`time_series_momentum_at_capacity`, `tsmom_coeff{100,200,400,500,600,800,1000}_at_100k`), 8 under `results_capacity_impact_cost/` (`time_series_momentum_{max_impact,max_impact_5bps,maximpact,maximpact_0005,regime_impact,regimeimpact}`, `tsmom_{max_impact_5bps,regime_impact}`), and `results_tsmom/`. Their quoted tsmom numbers (e.g. `results_capacity/README.md`: +77.20%, Sharpe 1.0883, book capacity $3,182,491 at c=1.0; `capacity_sensitivity.json` coeff sweep) are therefore **stale under current code** — not necessarily wrong as history, but not reproducible today and not comparable to the now-reproduced dual/csmom capacity figures. Whether/how to regenerate or annotate them is undecided (284's premise — "if all three reproduce" — is now false, so its deferral no longer applies unchanged).
- §8.5 crypto funding-rate limitation remains open (unchanged). Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## Approaches already considered/rejected (do not repeat unchanged)

- Treating tsmom drift as data-extension/`--end` error: refuted — untruncated runs are parsed-equal to truncated ones, and `best_params_per_period`/survivorship/windows are exact.
- Treating tsmom drift as float noise: refuted — ratios are exactly 3× (gross, capacity_book) and 9× (notional-weighted) in every period; only 34 of 335 walk-summary drift leaves are <1e-12.
- Reverting `_equal_weighted_portfolio_book` for TSMOM to match committed artifacts: rejected — violates the documented book contract and `test_panel_book_normalization_regression.py` (tsmom included, passing today).
- Bulk-regenerating/overwriting the 18 stale tsmom dirs in the same session that discovered the staleness: not done — blast radius and downstream quoted numbers must be censused first (next task), so the regeneration decision is recorded with evidence rather than churned.

## One precise next task

**Blast-radius census of stale (pre-normalization) TSMOM book artifacts — census only, no overwrites.** (1) For each of the 18 tsmom `walk_forward_summary.json` dirs listed above, record `summary.book_diagnostic.gross_book`, headline total OOS return/OOS Sharpe/`capacity_book` (where present), and the family's other artifacts/docs that quote them. (2) Scratch-regenerate exactly one baseline — `results_tsmom/` using the config recorded in its own summary — and report whether its stale ratio is the same ≈3× gross / ≈3× capacity pattern; if it is *not* stale (ratio ≈1), narrow the stale set accordingly and say so explicitly. (3) Grep repo docs (`results_capacity/README.md`, `capacity_sensitivity.json`, `CROSS_METHOD_CAPACITY_COMPARISON.md`, any `*FINAL_REPORT*`/handoff tables) for quoted tsmom figures ($3,182,491; +77.20%; Sharpe 1.0883; coeff-sweep table) and list every location that would need correction/annotation. Deliver a per-dir stale/current table plus a recommendation (regenerate-into-scratch-first vs annotate-as-historical) with exact commands for the following session. Constraints unchanged: scratch only, no committed artifact overwrites in this task, `QUANT_ALLOW_HELDOUT` unset, no V65, no threshold/pin/fixture moves, no CLI-default changes, do not revert `_equal_weighted_portfolio_book`, tally stays 64/64.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
