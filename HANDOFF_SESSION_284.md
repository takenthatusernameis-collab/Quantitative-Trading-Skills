Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists for the chain).

## What changed (this session, 284 — one-directory regeneration check)

Executed the session-283 assigned task on `skills/quantitative-backtesting/results_capacity/cross_sectional_momentum/`. **Result: the committed finite values reproduce exactly today.** No committed artifact was overwritten (regeneration went to `/tmp/qbt_regen284`, scratch only); the only committed change is this handoff.

### Setup (evidence)

- Data identified from committed provenance, not guessed: `results_capacity/README.md` records `assets/example_data/real_market_data/triple_panel.csv` (AAPL/GOOGL/MSFT) and the exact CLI; `survivorship_bias.json` agrees (same 3 symbols).
- Environment: fresh venv `/tmp/qbtvenv` with pinned `requirements.txt` deps (numpy 2.5.4, pandas 3.1.1, matplotlib 3.11.2, scipy 1.18.1) — session 283's "no numpy/pandas" blocker no longer applies.
- Command (from `skills/quantitative-backtesting/`, `QUANT_ALLOW_HELDOUT` unset):
  `walk_forward.py walk-forward --data assets/example_data/real_market_data/triple_panel.csv --strategy cross_sectional_momentum --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' --impact-coefficient 1.0 --end 2025-07-02 --output /tmp/qbt_regen284`
  (`--end 2025-07-02` matches the README's data range at original run time and the committed last test_end.)

## Verified (actually run this session)

Recursive leaf-by-leaf diff (committed-repaired vs regenerated), all regenerated JSON strict-parsing (non-standard constants rejected):

| Artifact | Exact-equal leaves | Numeric drift | Missing keys | Extra keys in new run |
|---|---|---|---|---|
| `walk_forward_summary.json` | 990 | **0** | 0 | 12 (below) |
| `metrics.json` | 54 | **0** | 0 | 0 |
| `survivorship_bias.json` | 4 | 0 | 0 | 0 |
| `tear_sheet_summary.json` | 519 | 0 finite drift; 24 null→0.0 (below) | 0 | 5 |

- Headlines identical: 9 periods, same test_start/test_end per period, total OOS return −1.844%, OOS Sharpe −1.4630620843342712, capacity/deflated-Sharpe blocks equal leaf-for-leaf.
- `report.txt` is byte-identical to the committed one.
- **Extra keys in the new run (additive schema growth, all sharing the recorded values):** `config.data`, `config.panel_pricing="book"`, `config.impact_aggregation="panel"`, `config.max_impact=null`, `config.regime_cost_multipliers=null`, `config.regime_impact_coefficients=null`, `config.regime_participation_rates=null`, and the same regime/max-impact keys under `summary`. One genuinely new diagnostic block appeared: `summary.regime_conditioned_falsification` (its internal `"verdict": "SUPPORTED"` means only "strategy Sharpe > benchmark Sharpe in ≥2 of 3 regimes" — it is **not** a chain verdict; tally stays 64/64 NOT SUPPORTED).
- **24 tear-sheet null→0.0 fields** (`regime_analysis` skewness/kurtosis in degenerate constant-signal buckets): not numeric drift. The original tear-sheet serializer mapped NaN→null on disk, while the original `walk_forward_summary.json` carried raw NaN (repaired to 0.0 in session 283); `compute_regime_performance` now defines degenerate moments as 0.0 upstream of both writers, so a regenerated tear sheet would carry 0.0 where the committed one carries null. Every finite value is unchanged.
- **Data-extension concern resolved empirically:** the committed `triple_panel.csv` now ends 2025-12-30 (PROVENANCE.json), beyond the original run's 2025-07-02. A second, untruncated run (no `--end`, `/tmp/qbt_regen284_full`) is parsed-equal to the truncated run — same 9 periods, same values. Byte-level diff shows only `diagnostics.param_stability` key ordering, so byte-identical regeneration is not guaranteed; semantic (parsed) equality is the right criterion.
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → 3/3 PASS. `git status` clean apart from this handoff.

## What remains unresolved

- Reproducibility is now proven for **one** of the 114 repaired artifacts' directories, not all 38 runs — different strategies/producers (e.g. tsmom, dual_momentum dirs, `results_*` families) have not been re-diffed.
- §8.5 crypto funding-rate limitation remains open (unchanged). Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## Approaches already considered/rejected (do not repeat unchanged)

- Session 282 option (a) leave-as-historical and (b) full regeneration of all 114: both still superseded — 283 repaired in place; this session shows regeneration is safe for finite values on the tested directory, but bulk regeneration is still unjustified churn until the remaining capacity dirs are checked.
- Byte-identical diff as the reproduction criterion: rejected (key-order nondeterminism in `param_stability`); use parsed leaf equality.

## One precise next task

**Extend the regeneration check to the other two `results_capacity/` dirs** (`dual_momentum/`, `time_series_momentum/`), same method: configs are recorded in each `walk_forward_summary.json` (grids in `results_capacity/README.md`: dual_momentum lookback [20,60,120] × top_quantile [0.2,0.3] × risk_free_rate [0.0]; time_series_momentum lookback [20,60,120] × allow_short [true,false]; common flags as in the command above, `--impact-coefficient 1.0`). Re-run each into scratch (do not overwrite committed artifacts), strict-parse, and report the same leaf census (exact / drift / missing / extra, with magnitudes for any drift). Constraints unchanged: `QUANT_ALLOW_HELDOUT` unset, no V65, no threshold/pin/fixture moves, no CLI-default changes, tally stays 64/64. If all three capacity dirs reproduce, the follow-on decision (whether any bulk regeneration is ever warranted) belongs to the session after next — do not bulk-regenerate in that task either.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
