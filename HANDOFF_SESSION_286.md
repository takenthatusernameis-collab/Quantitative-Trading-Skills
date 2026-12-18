Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists for the chain).

## What changed (this session, 286 — blast-radius census of stale TSMOM book artifacts, census only)

Executed the session-285 assigned task. **Result: all 18 committed `time_series_momentum` panel summaries are stale (pre-normalization raw-unit book), proven by a per-period marker — not just the summary gross value — and the one baseline scratch-regeneration (`results_tsmom/`) reproduces the exact same 3× pattern found in session 285 for `results_capacity/time_series_momentum/`.** No committed artifact was overwritten (regeneration went to `/tmp/qbt_census286_tsmom` only; env `/tmp/qbtvenv`, pinned deps as in 284/285); the only committed change is this handoff. This session also corrects one session-285 census inaccuracy (see "Corrections").

### Stale marker (definitive, applies to every dir below)

Under current code (`StrategyBase._equal_weighted_portfolio_book`, `scripts/strategy_builder.py:74-93`), a normalized 3-asset TSMOM book has per-period `book_diagnostic.gross_book ≤ 1.0` and summary `net_exposure / framework_net_exposure = 1.0` (verified on both session-285's capacity regeneration and this session's `results_tsmom` regeneration: ratio exactly 1.0, per-period max exactly 1.0). Every committed dir below instead has **per-period max `gross_book = 3.0` and `net/fw = 3.000`** — i.e. raw per-asset units (±1 per symbol) were booked. This marker is robust where the summary gross is not (see Corrections).

### Per-dir census (all 18 repo-wide `time_series_momentum` summaries; strategy field checked, not just dir name)

| # | Dir (under `skills/quantitative-backtesting/`) | Summary gross_book | Total OOS return | OOS Sharpe | capacity_book | With-book bars |
|---|---|---|---|---|---|---|
| 1 | `results_capacity/time_series_momentum` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 2 | `results_capacity_at_scale/time_series_momentum_at_capacity` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 3 | `results_capacity_at_scale/tsmom_coeff100_at_100k` | 0.471609 | +74.0178% | 1.056030 | $31,825 | 131/634 |
| 4 | `results_capacity_at_scale/tsmom_coeff200_at_100k` | 0.261830 | +44.9040% | 0.968105 | $15,912 | 78/634 |
| 5 | `results_capacity_at_scale/tsmom_coeff400_at_100k` | 0.261830 | +40.5990% | 0.889879 | $7,956 | 78/634 |
| 6 | `results_capacity_at_scale/tsmom_coeff500_at_100k` | 0.261830 | +38.4899% | 0.849702 | $6,365 | 78/634 |
| 7 | `results_capacity_at_scale/tsmom_coeff600_at_100k` | 0.261830 | +36.4093% | 0.808872 | $5,304 | 78/634 |
| 8 | `results_capacity_at_scale/tsmom_coeff800_at_100k` | 0.168770 | +10.3667% | 0.215915 | $6,237 | 39/634 |
| 9 | `results_capacity_at_scale/tsmom_coeff1000_at_100k` | 0.168770 | +7.5180% | 0.132487 | $4,990 | 39/634 |
| 10 | `results_capacity_impact_cost/time_series_momentum_max_impact` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 11 | `results_capacity_impact_cost/time_series_momentum_max_impact_5bps` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 12 | `results_capacity_impact_cost/time_series_momentum_maximpact` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 13 | `results_capacity_impact_cost/time_series_momentum_maximpact_0005` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 14 | `results_capacity_impact_cost/time_series_momentum_regime_impact` | 0.471609 | +77.2106% | 1.088437 | $3,894,114 | 131/634 |
| 15 | `results_capacity_impact_cost/time_series_momentum_regimeimpact` | 0.471609 | +77.2106% | 1.088437 | $3,894,114 | 131/634 |
| 16 | `results_capacity_impact_cost/tsmom_max_impact_5bps` | 0.471609 | +77.1991% | 1.088321 | $3,182,491 | 131/634 |
| 17 | `results_capacity_impact_cost/tsmom_regime_impact` | 0.471609 | +77.2106% | 1.088437 | $3,894,114 | 131/634 |
| 18 | `results_tsmom` | 0.471609 | +77.2315% | 1.088645 | — (None, impact=0) | 131/634 |

Every row has per-period max gross = 3.0 and net/fw = 3.000. Each dir's `metrics.json` / `report.txt` / `tear_sheet_summary.json` carry the same stale headlines (generated together; e.g. `report.txt` "Total Return: 77.20%"). Headline-identical groups: rows 1,2,10–13,16 are one identical headline set (7 dirs); rows 14,15,17 another (3 dirs); rows 3–9 are the coeff sweep (7 dirs, distinct); row 18 is impact=0 (1 dir). Repo-wide glob confirms exactly 18 `time_series_momentum` summaries exist, all under `skills/quantitative-backtesting/` — the stale set does not narrow.

### Baseline scratch-regeneration: `results_tsmom/` (session-285 task step 2) — STALE, same pattern

Config taken from its own summary (impact_coefficient 0.0, multi_symbol, train12/test6/step6, commission 0.0002, slippage 0.0001, adv 20, deflate, grid lookback[20,60,120]×allow_short[true,false]); data/panel-pricing not recorded in that older schema, identified from provenance as in 284/285 (`triple_panel.csv`, survivorship AAPL/GOOGL/MSFT, `book_diagnostic.cost_basis="book"`, last test_end 2025-07-02). Command (from `skills/quantitative-backtesting/`, `QUANT_ALLOW_HELDOUT` unset via `env -u`):

```
walk_forward.py walk-forward --data assets/example_data/real_market_data/triple_panel.csv --strategy time_series_momentum --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --impact-coefficient 0.0 --adv-window 20 --deflate --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --end 2025-07-02 --output /tmp/qbt_census286_tsmom
```

| | Committed `results_tsmom` | Regenerated today |
|---|---|---|
| Total OOS return | +77.2315% | +22.5460% |
| OOS Sharpe | 1.088645 | 0.899237 |
| Annualized volatility | 0.211184 | 0.070395 (**exactly 1/3**) |
| Summary gross_book | 0.471609 | 0.157203 (**exactly 1/3**) |
| Per-period gross max | 3.0 | 1.0 |
| net/fw exposure | 3.000 | 1.000 |
| capacity_book | None | None (impact=0 disables it in both) |
| Deflated Sharpe | 0.262322 | 0.181093 |

`best_params_per_period`, period windows, survivorship, and with-book count (131/634) are exact-equal — the drift is confined downstream of book exposure, as in session 285. Leaf census (recursive, same method as 284/285): summary 504 exact / 232 drift / 10 null→0.0 / 0 missing / 57 extra (additive schema: `config.{data,panel_pricing,impact_aggregation}` + `summary.regime_conditioned_falsification` block, verdict NOT SUPPORTED 1/3 — not a chain verdict); metrics 31/23/0/0/0; survivorship 4/0/0/0/0; tear sheet 261/161/20/0/54. `report.txt` differs (77.23%→22.55%). All regenerated JSON strict-parses. **Conclusion: `results_tsmom` is stale in exactly the same way; there is no current (ratio≈1) dir to narrow the set to.**

### Docs/artifacts quoting the stale figures (correction/annotation list)

Markdown (27 matching lines repo-wide for `3,182,49|77.20%|1.0883`; live-doc locations):

- `skills/quantitative-backtesting/results_capacity/README.md:34,54` — capacity table + coeff sweep ($3,182,491; +77.20%; 1.0883; sweep $6,364,982/$3,182,491/$1,591,245/$636,498).
- `skills/quantitative-backtesting/results_capacity/capacity_sensitivity.json` — tsmom block, 4 points (coeff 0.5/1.0/2.0/5.0), all gross_book 0.471609, returns +77.22/+77.20/+77.17/+77.07%, capacity_book $6,364,982/$3,182,491/$1,591,245/$636,498. (A 19th stale artifact, not a dir.)
- `skills/quantitative-backtesting/results_capacity_at_scale/README.md:19,26,27,28,35,41-43,48,56,57` + reproduction block — includes `--initial-capital 3182491` (the stale capacity used as capital) and the "edge intact at coeff=100, destroyed at coeff=1000" conclusions, which were derived under 3× notionals and must be re-derived, not just rescaled.
- `skills/quantitative-backtesting/results_capacity_impact_cost/README.md:27,28,29,148`, `comparison.md:14,28,30,59,72`, `COMPARISON_REAL_IMPACT_COST.md:20,68,69,72,90,121,156`, `REAL_IMPACT_COST_COMPARISON.md:22,34,46,62` — baseline/max-impact/regime tables ($3,182,491, $3,894,114, +77%, Sharpe 1.0883/1.0884) and the at-capacity follow-up prescribing `--initial-capital 3182491`.
- `skills/quantitative-backtesting/results_cross_sectional_book/BASELINE_CONVENTION.md:15` — quotes `results_tsmom` return/Sharpe (+77.2315%, 1.0886, DSR 0.2623) alongside the capacity dir's $3,182,491 (note: `results_tsmom` itself has capacity_book=None; the capacity figure is borrowed from row 1).
- Historical handoffs quoting them (do not rewrite history; annotate only if a future "current numbers" index cites them): `HANDOFF_SESSION_190.md:24`, `HANDOFF_SESSION_193.md:69`, `HANDOFF_SESSION_194.md:31`, and the 284/285 handoffs themselves (which already flag the staleness).
- Excluded after checking: root `CROSS_METHOD_CAPACITY_COMPARISON.md` (sma_crossover single-asset, no tsmom figures) and `FALSIFICATION_CHAIN_FINAL_REPORT.md` (tsmom mentions are V8/V16/… chain rows, not these capacity artifacts). No test pins these numbers (grep of `tests/` + `scripts/` for `3182490|0.77199094|1.088321` → no hits).

### Corrections to session 285

- 285 stated summary gross 0.471609 occurs in all 18 dirs. Actually only 12 dirs carry 0.471609; coeff200–600 carry 0.261830 and coeff800/1000 carry 0.168770, because summary gross averages over all 634 bars while with-book bars drop to 78/39 at high impact coefficients (`best_params_per_period` changes in later periods). All 18 remain stale by the per-period-max/net-fw marker above, which is the correct census criterion going forward.
- Adjacent anomaly found, **not** part of the 18 and not verified stale: `results_capacity_impact_cost/tsmom_maximpact_0005/` is named for tsmom but its config strategy is `sma_crossover` (gross 1.040541, per-period max ≈1.252, net/fw = 3.0). It needs its own classification session; do not fold it into tsmom regeneration counts.

## Verified (actually run this session)

- Census scripts over all `walk_forward_summary.json` (repo-wide): 18 tsmom summaries, per-period max gross and net/fw extracted for each (table above).
- `results_tsmom` scratch regeneration + recursive leaf diffs (above); regenerated JSON strict-parses (non-standard constants rejected).
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → 3/3 PASS.
- `/tmp/qbtvenv/bin/python -m pytest skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q` → 19 passed.
- `git status` clean apart from this handoff.

## What remains unresolved

- Whether the 18 dirs + `capacity_sensitivity.json` + ~8 live docs should be regenerated-and-overwritten or annotated-as-historical is still undecided; this census is the evidence base for that decision. Key complication: the coeff-sweep conclusions (at_scale README: "edge intact at coeff=100, destroyed at coeff=1000") were measured at 3× notionals, so impact drag at coeff 100/1000 under normalized books is *not* a simple 3× rescale — returns, capacity, and possibly `best_params_per_period` all move. Only coeff ≤5 (measurement-only, best_params proven invariant in 285 and this session) can be rescaled with confidence.
- §8.5 crypto funding-rate limitation remains open (unchanged). Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## Approaches already considered/rejected (do not repeat unchanged)

- Narrowing the stale set via a current (ratio≈1) `results_tsmom`: refuted — it regenerates with the same exact-3× pattern (vol/gross), per-period max 3.0→1.0.
- Using summary `gross_book = 0.471609` as the stale census criterion: rejected (285) — coeff200+ dirs carry 0.261830/0.168770 yet are stale by per-period max = 3.0 and net/fw = 3.0.
- Treating the misnamed `tsmom_maximpact_0005` dir (sma_crossover) as an 19th tsmom dir: rejected — strategy field is `sma_crossover`; classify separately.
- Bulk-regenerating/overwriting in the census session: still rejected — scratch-diff each distinct config group first (next task), because coeff≥100 groups may change `best_params_per_period`.

## One precise next task

**Scratch-regenerate the three distinct-config tsmom groups whose docs draw conclusions, into `/tmp` only (no overwrites):** (1) regime group — `results_capacity_impact_cost/tsmom_regime_impact` config: impact 1.0, `--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'`, panel book, triple_panel, `--end 2025-07-02`, common flags as in the census command above, output `/tmp/qbt_census287_regime`; (2) coeff100 — `results_capacity_at_scale/tsmom_coeff100_at_100k` config: `--impact-coefficient 100.0 --initial-capital 100000` (capital per at_scale README reproduction block; config records no capital), output `/tmp/qbt_census287_coeff100`; (3) coeff1000 — same with `--impact-coefficient 1000.0`, output `/tmp/qbt_census287_coeff1000`. Common flags for all three: `--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --end 2025-07-02` (from `skills/quantitative-backtesting/`, `/tmp/qbtvenv` interpreter, `env -u QUANT_ALLOW_HELDOUT`). For each: recursive leaf census vs committed (exact/drift/null→0/missing/extra), headline table (return/Sharpe/vol/capacity_book/gross/per-period-max/with-book count), and explicitly whether `best_params_per_period` changed — that determines whether at_scale README's "edge intact at 100 / destroyed at 1000" and impact_cost README's regime-capacity $3,894,114 conclusions survive normalization. Then state the regenerate-vs-annotate recommendation for all 18 dirs + `capacity_sensitivity.json` + the doc list above, with exact commands for the following session. Constraints unchanged: scratch only, no committed overwrites in this task, `QUANT_ALLOW_HELDOUT` unset, no V65, no threshold/pin/fixture moves, no CLI-default changes, do not revert `_equal_weighted_portfolio_book`, tally stays 64/64.

Recommendation recorded for that following session (not this task): regenerate-into-scratch-first, then a single reviewed overwrite of dirs + sensitivity JSON + live READMEs; annotate historical handoffs rather than rewriting them.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
