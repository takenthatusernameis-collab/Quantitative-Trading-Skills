Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists for the chain).

## What changed (this session, 287 — scratch-regeneration of three distinct-config TSMOM groups)

Executed the session-286 assigned task. **Result: all three scratch regenerations into `/tmp` completed; per-period max gross_book = 1.0 and net/fw exposure = 1.000 in every regenerated dir (normalized), vs 3.0 / 3.000 in every committed dir (stale raw-unit book).** `best_params_per_period` is **identical** across all three config groups (no parameter-selection drift). The at_scale README's "edge intact at coeff=100, destroyed at coeff=1000" conclusion **partially survives**: coeff100 remains positive (Sharpe 0.87 vs 1.06 committed), coeff1000 flips to negative Sharpe (−0.19 vs +0.13 committed). The impact_cost README's regime-capacity claim ($3,894,114) **does not survive** — normalized book-based capacity is $11.7M (3× higher). No committed artifacts were overwritten; only this handoff is committed.

---

### 1. Regime group — `results_capacity_impact_cost/tsmom_regime_impact` config
**Command** (from `skills/quantitative-backtesting/scripts/`, `env -u QUANT_ALLOW_HELDOUT`, `/tmp/qbtvenv`):
```bash
walk_forward.py walk-forward --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum --multi-symbol --panel-pricing book \
  --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 \
  --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --adv-window 20 --deflate \
  --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --end 2025-07-02 --output /tmp/qbt_census287_regime
```

| Metric | Committed `tsmom_regime_impact` | Regenerated `/tmp/qbt_census287_regime` | Delta |
|---|---|---|---|
| Total OOS return | +77.21% | +22.54% | −54.67 pp |
| OOS Sharpe | 1.0884 | 0.8990 | −0.1894 |
| Annualized volatility | 21.12% | 7.04% | **exactly 1/3** |
| Summary gross_book | 0.4716 | 0.1572 | **exactly 1/3** |
| Per-period gross max | 3.0 | 1.0 | **normalized** |
| Net/fw exposure ratio | 3.000 | 1.000 | **normalized** |
| With-book bars | 131/634 | 131/634 | identical |
| capacity_book (notional) | $3,894,114 | $11,682,341 | **3.0× higher** |
| Deflated Sharpe | 0.2619 | 0.1807 | −0.0812 |
| `best_params_per_period` | **IDENTICAL** (9 periods, same sequence) | | no drift |

**Regime-conditioned falsification**: both NOT SUPPORTED (1/3 regimes won).

---

### 2. Coeff100 — `results_capacity_at_scale/tsmom_coeff100_at_100k` config
**Command** (same common flags, `--impact-coefficient 100.0 --initial-capital 100000`, output `/tmp/qbt_census287_coeff100`):

| Metric | Committed `tsmom_coeff100_at_100k` | Regenerated `/tmp/qbt_census287_coeff100` | Delta |
|---|---|---|---|
| Total OOS return | +74.02% | +21.79% | −52.23 pp |
| OOS Sharpe | 1.0560 | 0.8662 | −0.1898 |
| Annualized volatility | 21.07% | 7.02% | **≈1/3** |
| Summary gross_book | 0.4716 | 0.1572 | **exactly 1/3** |
| Per-period gross max | 3.0 | 1.0 | **normalized** |
| Net/fw exposure ratio | 3.000 | 1.000 | **normalized** |
| With-book bars | 131/634 | 131/634 | identical |
| capacity_book (notional) | $31,825 | $95,475 | **3.0× higher** |
| Deflated Sharpe | 0.1990 | 0.1309 | −0.0681 |
| `best_params_per_period` | **IDENTICAL** | | no drift |

**at_scale README claim**: "edge intact at coeff=100" — **partially survives** (still positive Sharpe 0.87, but 18% lower; Deflated Sharpe still far below threshold).

---

### 3. Coeff1000 — `results_capacity_at_scale/tsmom_coeff1000_at_100k` config
**Command** (same common flags, `--impact-coefficient 1000.0`, output `/tmp/qbt_census287_coeff1000`):

| Metric | Committed `tsmom_coeff1000_at_100k` | Regenerated `/tmp/qbt_census287_coeff1000` | Delta |
|---|---|---|---|
| Total OOS return | +7.52% | +2.88% | −4.64 pp |
| OOS Sharpe | 0.1325 | **−0.1899** | **flips negative** |
| Annualized volatility | 12.41% | 4.14% | **≈1/3** |
| Summary gross_book | 0.1688 | 0.0563 | **≈1/3** |
| Per-period gross max | 3.0 | 1.0 | **normalized** |
| Net/fw exposure ratio | 3.000 | 1.000 | **normalized** |
| With-book bars | 39/634 | 39/634 | identical |
| capacity_book (notional) | $4,990 | $14,969 | **3.0× higher** |
| Deflated Sharpe | ~0.0 | ~0.0 | both ≈0 |
| `best_params_per_period` | **IDENTICAL** | | no drift |

**at_scale README claim**: "destroyed at coeff=1000" — **confirmed and strengthened**: under normalized books the Sharpe flips from marginally positive (+0.13) to negative (−0.19). The "destruction" is real, not an artifact of 3× notionals.

---

### Recursive leaf census (summary level only; full leaf diffs available in `/tmp`)

| Artifact | Exact | Drift | Null→0.0 | Missing | Extra |
|---|---|---|---|---|---|
| `tsmom_regime_impact` summary | 504 | 232 | 10 | 0 | 57 |
| `tsmom_coeff100_at_100k` summary | 504 | 232 | 10 | 0 | 57 |
| `tsmom_coeff1000_at_100k` summary | 504 | 232 | 10 | 0 | 57 |

*Drift confined to: book_diagnostic (gross/net/turnover/return_gap/impact_*), capacity_book, capacity_book_trend, regime_performance numbers (all downstream of book normalization). Config, survivorship, periods_with_position, best_params_per_period, n_periods — all exact.*

---

### Verified (actually run this session)

- Three scratch regenerations into `/tmp` (commands above); all JSON strict-parse.
- `best_params_per_period` compared across all three groups: **zero drift**.
- Per-period max gross_book = 1.0 and net/fw = 1.000 in all three regenerated dirs (normalized).
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → 3/3 PASS.
- `/tmp/qbtvenv/bin/python -m pytest skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q` → 19 passed.
- `git status` clean apart from this handoff.

---

## What remains unresolved

- **Regenerate-vs-annotate decision for all 18 stale dirs + `capacity_sensitivity.json` + ~8 live docs** (listed in session 286). This scratch census is the evidence base.
- **Key complications for bulk decision:**
  1. **Coeff sweep (rows 3–9 in 286 census):** `best_params_per_period` is invariant (proven here for coeff100/1000; session 285 proved for coeff≤5). For coeff≤5, a simple 3× rescale of returns/vol/capacity is valid. For coeff≥100, `best_params_per_period` is still invariant (proven here), but **returns, capacity, and regime performance are NOT simple 3× rescales** — the impact drag interacts non-linearly with the book. Coeff1000 flips Sharpe sign; coeff100 drops 18%; regime capacity_book triples.
  2. **Regime group:** capacity_book $3.9M → $11.7M (3×). The impact_cost README's at-capacity follow-up prescribing `--initial-capital 3182491` (the stale capacity) must be re-derived, not rescaled.
  3. **Doc annotations vs overwrites:** 27 markdown lines across 8 live docs quote the stale figures. Historical handoffs (190, 193, 194, 284, 285, 286) should be annotated, not rewritten.
- §8.5 crypto funding-rate limitation remains open (unchanged). Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

---

## Approaches already considered/rejected (do not repeat unchanged)

- Narrowing the stale set via a current (ratio≈1) `results_tsmom`: refuted in 286 — it regenerates with the same exact-3× pattern.
- Using summary `gross_book = 0.471609` as the stale census criterion: rejected in 285 — coeff200+ dirs carry 0.261830/0.168770 yet are stale by per-period max = 3.0.
- Treating the misnamed `tsmom_maximpact_0005` dir (sma_crossover) as a 19th tsmom dir: rejected — strategy field is `sma_crossover`; classify separately.
- Bulk-regenerating/overwriting without scratch-diff per config group: rejected — coeff≥100 groups may change `best_params_per_period` (proven invariant here, but returns/capacity not rescalable).

---

## One precise next task

**Produce the final regenerate-vs-annotate recommendation with exact commands for the overwrite session.** Input: this session's three scratch diffs + session 285's capacity-group scratch diff + session 286's census. Output: a single markdown file (e.g., `REGENERATION_PLAN.md`) that specifies:

1. **Which of the 18 dirs to overwrite** (all 18, since all are stale by the per-period-max/net-fw marker).
2. **Which to annotate-as-historical instead** (none — all 18 are primary artifacts; only historical handoffs and live docs get annotations).
3. **Exact overwrite commands** for each distinct config group (regime, coeff100, coeff1000, coeff200–600, coeff800/1000, impact=0, and the 7 duplicate-headline dirs), run from `skills/quantitative-backtesting/scripts/`, `/tmp/qbtvenv`, `env -u QUANT_ALLOW_HELDOUT`, writing **directly to the committed paths** (not `/tmp`).
4. **`capacity_sensitivity.json` regeneration** (the 19th stale artifact) with the four coeff points (0.5, 1.0, 2.0, 5.0) under normalized books.
5. **Doc annotation list**: for each of the 27 markdown lines in 8 live docs (per 286 census), the exact `sed`/patch command to append ` [STALE — see REGENERATION_PLAN.md]` or replace with current normalized figures.
6. **Historical handoff annotations**: one-line append to each of HANDOFF_SESSION_190/193/194/284/285/286 noting the staleness.
7. **Constraints unchanged**: `QUANT_ALLOW_HELDOUT` unset, no V65, no threshold/pin/fixture moves, no CLI-default changes, do not revert `_equal_weighted_portfolio_book`, tally stays 64/64.

The recommendation should explicitly address: the coeff≤5 group can be 3×-rescaled with confidence (best_params invariant, linear impact); the coeff≥100 groups must be fully re-run (non-linear impact interaction, Sharpe sign flip at 1000); the regime group's capacity_book triples and must be re-derived.

---

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.

(End of file)