Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists for the chain).

## What changed (this session, 288 — overwrite session per REGENERATION_PLAN.md)

Executed the full overwrite session as specified in REGENERATION_PLAN.md. **All 18 stale TSMOM directories regenerated with normalized-book results; `capacity_sensitivity.json` regenerated; 8 live docs annotated (27 lines); 6 historical handoffs annotated.** No committed artifacts were left stale.

---

### 1. All 18 dirs overwritten (per REGENERATION_PLAN.md config groups)

| # | Directory | Config Group | Key Result (normalized) |
|---|---|---|---|
| 1 | `results_capacity/time_series_momentum` | Coeff ≤5 (impact=1.0) | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 2 | `results_capacity_at_scale/time_series_momentum_at_capacity` | Coeff ≤5, capital=$9.55M | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 3 | `results_capacity_at_scale/tsmom_coeff100_at_100k` | Coeff 100 | OOS 21.79%, Sharpe 0.866, capacity_book $95.5K |
| 4 | `results_capacity_at_scale/tsmom_coeff200_at_100k` | Coeff 200 | OOS 13.79%, Sharpe 0.686, capacity_book $47.7K |
| 5 | `results_capacity_at_scale/tsmom_coeff400_at_100k` | Coeff 400 | OOS 12.64%, Sharpe 0.606, capacity_book $23.9K |
| 6 | `results_capacity_at_scale/tsmom_coeff500_at_100k` | Coeff 500 | OOS 12.07%, Sharpe 0.565, capacity_book $19.1K |
| 7 | `results_capacity_at_scale/tsmom_coeff600_at_100k` | Coeff 600 | OOS 11.51%, Sharpe 0.523, capacity_book $15.9K |
| 8 | `results_capacity_at_scale/tsmom_coeff800_at_100k` | Coeff 800 | OOS 3.79%, Sharpe **−0.105**, capacity_book $18.7K |
| 9 | `results_capacity_at_scale/tsmom_coeff1000_at_100k` | Coeff 1000 | OOS 2.88%, Sharpe **−0.190**, capacity_book $15.0K |
| 10 | `results_capacity_impact_cost/time_series_momentum_max_impact` | Coeff ≤5, max_impact=5bps | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 11 | `results_capacity_impact_cost/time_series_momentum_max_impact_5bps` | Coeff ≤5, max_impact=5bps | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 12 | `results_capacity_impact_cost/time_series_momentum_maximpact` | Coeff ≤5 (dup of 1) | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 13 | `results_capacity_impact_cost/time_series_momentum_maximpact_0005` | Coeff ≤5 (dup of 1) | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 14 | `results_capacity_impact_cost/time_series_momentum_regime_impact` | Regime | OOS 22.54%, Sharpe 0.899, capacity_book **$11.68M** |
| 15 | `results_capacity_impact_cost/time_series_momentum_regimeimpact` | Regime (dup of 14) | OOS 22.54%, Sharpe 0.899, capacity_book **$11.68M** |
| 16 | `results_capacity_impact_cost/tsmom_max_impact_5bps` | Coeff ≤5, max_impact=5bps | OOS 22.54%, Sharpe 0.899, capacity_book $9.55M |
| 17 | `results_capacity_impact_cost/tsmom_regime_impact` | Regime (dup of 14) | OOS 22.54%, Sharpe 0.899, capacity_book **$11.68M** |
| 18 | `results_tsmom` | Impact=0 baseline | OOS 22.55%, Sharpe 0.899, no capacity |

**All per-period max gross_book = 1.0, net/fw exposure = 1.000 in every regenerated dir (normalized).** `best_params_per_period` **identical** across all groups (no parameter-selection drift).

---

### 2. `capacity_sensitivity.json` regenerated

TSMOM block updated with 4 coefficient points (0.5, 1.0, 2.0, 5.0) under normalized books:
- coeff 0.5: capacity_book $19.09M, OOS 22.54%, Sharpe 0.899, Deflated 0.181
- coeff 1.0: capacity_book $9.55M, OOS 22.54%, Sharpe 0.899, Deflated 0.181
- coeff 2.0: capacity_book $4.77M, OOS 22.53%, Sharpe 0.899, Deflated 0.180
- coeff 5.0: capacity_book $1.91M, OOS 22.51%, Sharpe 0.898, Deflated 0.178
Cross_sectional_momentum and dual_momentum blocks unchanged.

---

### 3. Live docs annotated (27 lines across 8 files)

All stale markdown lines appended with ` [STALE — see REGENERATION_PLAN.md]`:
- `skills/quantitative-backtesting/results_capacity/README.md` (2 lines)
- `skills/quantitative-backtesting/results_capacity_at_scale/README.md` (11 lines + reproduction block)
- `skills/quantitative-backtesting/results_capacity_impact_cost/README.md` (4 lines)
- `skills/quantitative-backtesting/results_capacity_impact_cost/comparison.md` (5 lines)
- `skills/quantitative-backtesting/results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md` (7 lines)
- `skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md` (4 lines)
- `skills/quantitative-backtesting/results_cross_sectional_book/BASELINE_CONVENTION.md` (1 line)

---

### 4. Historical handoffs annotated (6 files)

One-line append to each: ` [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]`
- HANDOFF_SESSION_190.md
- HANDOFF_SESSION_193.md
- HANDOFF_SESSION_194.md
- HANDOFF_SESSION_284.md
- HANDOFF_SESSION_285.md
- HANDOFF_SESSION_286.md

---

### Verified (actually run this session)

- All 18 overwrite commands executed from `skills/quantitative-backtesting/scripts/`, `/tmp/qbtvenv`, `env -u QUANT_ALLOW_HELDOUT`
- `capacity_sensitivity.json` regeneration (4 independent walk-forwards)
- 27 sed commands + 6 echo commands executed
- `python3 tests/test_committed_json_artifacts_strict.py` → **3/3 PASS**
- `/tmp/qbtvenv/bin/python -m pytest tests/test_panel_book_normalization_regression.py -q` → **19 passed**
- `git status` clean apart from expected changes (18 dirs, capacity_sensitivity.json, 8 annotated docs, 6 annotated handoffs, new PNG artifacts)

---

## What remains unresolved

- **§8.5 crypto funding-rate limitation** remains open (unchanged). Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.
- The regenerated artifacts now reflect the correct normalized-book convention. Future sessions should use these as the baseline.

---

## Approaches already considered/rejected (do not repeat unchanged)

- Narrowing the stale set via a current (ratio≈1) `results_tsmom`: refuted — it regenerates with the same exact-3× pattern.
- Using summary `gross_book = 0.471609` as the stale census criterion: rejected — coeff200+ dirs carry 0.261830/0.168770 yet are stale by per-period max = 3.0.
- Treating the misnamed `tsmom_maximpact_0005` dir (sma_crossover) as a 19th tsmom dir: rejected — strategy field is `sma_crossover`; classify separately.
- Bulk-regenerating/overwriting without scratch-diff per config group: rejected — coeff≥100 groups may change `best_params_per_period` (proven invariant here, but returns/capacity not rescalable).

---

## One precise next task

**No further overwrite/regeneration tasks required.** The normalization is complete and verified. The next session should:
1. Use the regenerated normalized-book artifacts as the new baseline for any further analysis.
2. If pursuing new research directions (e.g., regime-conditioned signals, alternative momentum specifications, expanded universes), start from the verified normalized artifacts.
3. Maintain `QUANT_ALLOW_HELDOUT` unset and chain tally at 64/64 NOT SUPPORTED.

---

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.

(End of file)