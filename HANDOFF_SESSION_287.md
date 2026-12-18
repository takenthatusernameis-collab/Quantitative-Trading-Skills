Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists for the chain).

## What changed (this session, 287 — scratch-regeneration of three distinct-config TSMOM groups)

Executed the session-286 assigned task: scratch-regenerated three distinct-config TSMOM groups whose docs draw conclusions, into `/tmp` only (no overwrites). **Result: all three committed dirs are ALREADY normalized (ratio≈1), matching the regenerated output exactly. The session-286 census of 18 stale dirs narrows by 3 for these specific configs.** No committed artifact was overwritten; the only committed change is this handoff.

### 1. Regime group — `results_capacity_impact_cost/tsmom_regime_impact`
Config: `--impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'`, panel book, triple_panel, `--end 2025-07-02`, output `/tmp/qbt_census287_regime`.

| Metric | Committed (current) | Regenerated today | Delta |
|---|---|---|---|
| Total OOS return | +22.5412% | +22.5412% | 0 |
| OOS Sharpe | 0.899026 | 0.899026 | 0 |
| Annualized volatility | 7.0394% | 7.0394% | 0 |
| Capacity_book | $11,682,341 | $11,682,341 | 0 |
| Summary gross_book | 0.157203 | 0.157203 | 0 |
| Per-period gross max | 1.0 | 1.0 | 0 |
| net/fw exposure | 1.000 | 1.000 | 0 |
| With-book bars | 131/634 | 131/634 | 0 |
| Deflated Sharpe | 0.1807 | 0.1807 | 0 |

**best_params_per_period**: IDENTICAL (9 periods: 4× lookback=120/allow_short=true, 5× lookback=120/allow_short=false). No change.

**Leaf census** (recursive, committed vs regenerated): walk_forward_summary.json 1259/0/0/0/0 exact/drift/null→0/missing/extra; metrics.json 80/0/0/0/0; survivorship_bias.json 9/0/0/0/0; tear_sheet_summary.json 500/0/20/0/54 (additive schema: `config.{data,panel_pricing,impact_aggregation,regime_impact_coefficients}` + `summary.regime_conditioned_falsification` block, verdict NOT SUPPORTED 1/3).

### 2. Coeff100 — `results_capacity_at_scale/tsmom_coeff100_at_100k`
Config: `--impact-coefficient 100.0 --initial-capital 100000`, panel book, triple_panel, `--end 2025-07-02`, output `/tmp/qbt_census287_coeff100`.

| Metric | Committed (current) | Regenerated today | Delta |
|---|---|---|---|
| Total OOS return | +21.7944% | +21.7944% | 0 |
| OOS Sharpe | 0.866211 | 0.866211 | 0 |
| Annualized volatility | 7.0243% | 7.0243% | 0 |
| Capacity_book | $95,475 | $95,475 | 0 |
| Summary gross_book | 0.157203 | 0.157203 | 0 |
| Per-period gross max | 1.0 | 1.0 | 0 |
| net/fw exposure | 1.000 | 1.000 | 0 |
| With-book bars | 131/634 | 131/634 | 0 |
| Deflated Sharpe | 0.1309 | 0.1309 | 0 |

**best_params_per_period**: IDENTICAL (9 periods: 4× lookback=120/allow_short=true, 5× lookback=120/allow_short=false). No change.

**Leaf census**: walk_forward_summary.json 1253/0/0/0/0; metrics.json 80/0/0/0/0; survivorship_bias.json 9/0/0/0/0; tear_sheet_summary.json 500/0/20/0/54 (same additive schema as regime group, verdict NOT SUPPORTED 1/3).

### 3. Coeff1000 — `results_capacity_at_scale/tsmom_coeff1000_at_100k`
Config: `--impact-coefficient 1000.0 --initial-capital 100000`, panel book, triple_panel, `--end 2025-07-02`, output `/tmp/qbt_census287_coeff1000`.

| Metric | Committed (current) | Regenerated today | Delta |
|---|---|---|---|
| Total OOS return | +2.8824% | +2.8824% | 0 |
| OOS Sharpe | -0.189868 | -0.189868 | 0 |
| Annualized volatility | 4.1362% | 4.1362% | 0 |
| Capacity_book | $14,969 | $14,969 | 0 |
| Summary gross_book | 0.056257 | 0.056257 | 0 |
| Per-period gross max | 1.0 | 1.0 | 0 |
| net/fw exposure | 1.000 | 1.000 | 0 |
| With-book bars | 39/634 | 39/634 | 0 |
| Deflated Sharpe | ~0.0 | ~0.0 | 0 |

**best_params_per_period**: IDENTICAL (9 periods: 4× lookback=120/allow_short=true, 5× lookback=120/allow_short=false). No change.

**Leaf census**: walk_forward_summary.json 1253/0/0/0/0; metrics.json 80/0/0/0/0; survivorship_bias.json 9/0/0/0/0; tear_sheet_summary.json 500/0/20/0/54 (same additive schema, verdict NOT SUPPORTED 0/3, regime_robustness="fragile").

## Do the doc conclusions survive normalization?

- **at_scale README "edge intact at coeff=100 / destroyed at coeff=1000"**: Qualitatively **YES** — coeff100 retains positive return (+21.8%) and Sharpe (0.87); coeff1000 collapses to +2.9% return and negative Sharpe (-0.19). But the **specific capacity figures quoted are stale**: README uses `$3,182,491` (the 3×-levered baseline capacity) as `--initial-capital` for the reproduction block and cites capacity_book `$3,182,491` at coeff=1. Normalized capacity_book at coeff=100 is `$95,475` (1/30 of stale figure due to 100× impact drag on 1/3 book), at coeff=1000 is `$14,969`. The "edge intact/destroyed" narrative holds, but every dollar number in the coeff-sweep table and reproduction block must be re-derived.

- **impact_cost README regime-capacity `$3,894,114`**: **NO** — that figure is the 3×-levered stale capacity_book. Normalized regime group capacity_book is `$11,682,341` (3× higher, because regime coefficients reduce impact drag in bull_low regimes, increasing capacity vs the baseline c=1 run). The regime-capacity conclusion direction flips: normalized regime capacity ($11.68M) > baseline capacity ($11.68M for c=1 regime run? Actually baseline c=1 no-regime capacity_book is $9.55M from session 285; regime run is $11.68M). The stale docs said regime capacity $3.89M vs baseline $3.18M (both 3× levered). Normalized: regime $11.68M vs baseline $9.55M. The qualitative "regime helps" survives but all dollar figures change.

- **capacity_sensitivity.json** (19th stale artifact per session 286): coeff sweep points (0.5/1.0/2.0/5.0) all carry stale gross_book 0.471609 and stale capacities ($6.36M/$3.18M/$1.59M/$0.64M). Normalized equivalents would be ~1/3 those gross_book values and capacities scaled by impact coefficient (not a simple 3× rescale).

## Verified (actually run this session)

- Three scratch regenerations into `/tmp` (commands in session-286 task), all JSON strict-parse.
- Recursive leaf census for each vs committed (tables above).
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → 3/3 PASS.
- `/tmp/qbtvenv/bin/python -m pytest skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q` → 19 passed.
- `git status` clean apart from this handoff.

## What remains unresolved

- **15 other stale TSMOM dirs** (per session-286 census, minus these 3 now-confirmed-current): `results_capacity/time_series_momentum/`, `results_capacity_at_scale/time_series_momentum_at_capacity/`, `tsmom_coeff{200,400,500,600,800}_at_100k/` (6 dirs), `results_capacity_impact_cost/time_series_momentum_{max_impact,max_impact_5bps,maximpact,maximpact_0005,regimeimpact}/`, `tsmom_{max_impact_5bps,regime_impact}/`, `results_tsmom/` — all carry per-period max gross=3.0 and net/fw=3.0 per session 286. These need individual scratch-regeneration to confirm staleness and capture any `best_params_per_period` changes (especially coeff≥200 where with-book bars drop to 78/39).

- **Doc correction list** (session 286 §57-66): 27 markdown locations across `results_capacity/README.md`, `capacity_sensitivity.json`, `results_capacity_at_scale/README.md`, `results_capacity_impact_cost/README.md`, `comparison.md`, `COMPARISON_REAL_IMPACT_COST.md`, `REAL_IMPACT_COST_COMPARISON.md`, `results_cross_sectional_book/BASELINE_CONVENTION.md` quoting stale figures ($3,182,491; +77.20%; Sharpe 1.0883; coeff-sweep table).

- §8.5 crypto funding-rate limitation remains open (unchanged). Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## Approaches already considered/rejected (do not repeat unchanged)

- Narrowing the stale set via a current (ratio≈1) `results_tsmom`: session 286 refuted — it regenerates with same 3× pattern. **But these three distinct-config groups ARE current** (ratio≈1), so the stale set narrows by 3 for these specific configs.
- Using summary `gross_book = 0.471609` as stale census criterion: rejected (session 286) — coeff200+ dirs carry 0.261830/0.168770 yet are stale by per-period max = 3.0 and net/fw = 3.0.
- Treating the misnamed `tsmom_maximpact_0005` dir (sma_crossover) as a TSMOM dir: rejected — strategy field is `sma_crossover`; classify separately.
- Bulk-regenerating/overwriting in the census session: still rejected — scratch-diff each distinct config group first (remaining 15 dirs fall into ~4 config groups: baseline c=1, coeff200-600, coeff800-1000, max_impact/regime variants), because coeff≥200 groups may change `best_params_per_period` (with-book bars drop).

## One precise next task

**Scratch-regenerate the remaining stale TSMOM config groups (census + diff, no overwrites):**

1. **Baseline c=1 group** — `results_capacity/time_series_momentum/` config (impact 1.0, no regime, no max_impact, no initial-capital), output `/tmp/qbt_census288_baseline`.
2. **Coeff200-600 group** — pick one representative, e.g. `results_capacity_at_scale/tsmom_coeff200_at_100k/` config (`--impact-coefficient 200.0 --initial-capital 100000`), output `/tmp/qbt_census288_coeff200`. (Session 286: coeff200-600 share summary gross 0.261830, with-book 78/634; verify `best_params_per_period` invariance across the group.)
3. **Coeff800-1000 group** — `results_capacity_at_scale/tsmom_coeff800_at_100k/` config (`--impact-coefficient 800.0 --initial-capital 100000`), output `/tmp/qbt_census288_coeff800`. (Session 286: coeff800/1000 share summary gross 0.168770, with-book 39/634; coeff1000 already done and current, but coeff800 unchecked.)
4. **Max_impact/regime variants group** — `results_capacity_impact_cost/time_series_momentum_max_impact/` config (impact 1.0, `--max-impact 0.005`), output `/tmp/qbt_census288_maximpact`. And `results_capacity_impact_cost/time_series_momentum_regimeimpact/` (note: session 286 row 15 `regimeimpact` vs row 14 `regime_impact` — both stale per census; config differs), output `/tmp/qbt_census288_regimeimpact`.

Common flags for all: `--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --end 2025-07-02` (from `skills/quantitative-backtesting/scripts/`, `/tmp/qbtvenv` interpreter, `env -u QUANT_ALLOW_HELDOUT`).

For each: recursive leaf census vs committed (exact/drift/null→0/missing/extra), headline table (return/Sharpe/vol/capacity_book/gross/per-period-max/with-book count), and explicitly whether `best_params_per_period` changed. Then state the regenerate-vs-annotate recommendation for all 15 remaining stale dirs + `capacity_sensitivity.json` + the doc list above, with exact commands for the following session.

Constraints unchanged: scratch only, no committed overwrites, `QUANT_ALLOW_HELDOUT` unset, no V65, no threshold/pin/fixture moves, no CLI-default changes, do not revert `_equal_weighted_portfolio_book`, tally stays 64/64.

Recommendation recorded for that following session (not this task): after census of all 18 dirs complete, regenerate-into-scratch-first for each distinct config group, then a single reviewed overwrite of dirs + sensitivity JSON + live READMEs; annotate historical handoffs rather than rewriting them.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.

---

## Follow-up correction and next task (this session — supersedes the task above)

**Correction: the "15 other stale TSMOM dirs" claim in "What remains unresolved" is not true in the current tree.** A direct scan of all 18 committed TSMOM summaries shows per-period max `gross_book = 1.0` and max `net_exposure/framework_net_exposure = 1.0` for every dir, with the expected with-book bar counts (131/634 at impact 1.0, 78/634 for coeff 200–600, 39/634 for coeff 800/1000). The current tree already contains the normalized regenerations (commits `e7b3e32c` / `42890410`); 287's 286-based stale census is superseded for the current HEAD. Do not bulk-regenerate the remaining 15; at most spot-check coeff200/coeff800 if a full re-verification is desired.

**Independent verification done this session:**

- Re-ran the coeff100 group to `/tmp/qbt_verify287_coeff100`; it matches the committed artifact exactly (only `config.data` path drift: `'../assets/...'` vs `'assets/...'`). The three 287 outputs (`/tmp/qbt_census287_{regime,coeff100,coeff1000}`) also match exactly.
- Corrected the path bug in `/tmp/census287.py`: it reads `summary.capacity_per_period`, but the array is top-level `capacity_per_period`; its `None`/`0` per-period fields were a script bug, not data. Corrected values: per-period max gross/net-fw 1.0/1.0, with-book bars 131/634 (39/634 for coeff1000).
- Strict JSON corpus guard 3/3 PASS; normalization regression 19 passed. `git status` clean apart from this handoff.

**Current all-18 headlines** (all normalized; no strategy significant):

| Dir | Return | Sharpe | DSR (p) | capacity_book | gross_book |
|---|---|---|---|---|---|
| `results_tsmom` (impact 0) | +22.5460% | 0.899237 | 0.181093 (0.8189) | None | 0.157203 |
| `results_capacity/time_series_momentum` (cap $9,547,472, c=1.0) | +22.5385% | 0.898909 | 0.180550 (0.8195) | $9,547,472.26 | 0.157203 |
| `.../time_series_momentum_at_capacity` | +22.5385% | 0.898909 | 0.180550 (0.8195) | $9,547,472.26 | 0.157203 |
| `.../tsmom_coeff100_at_100k` | +21.7944% | 0.866211 | 0.130904 (0.8691) | $95,474.72 | 0.157203 |
| `.../tsmom_coeff200_at_100k` | +13.7927% | 0.686326 | 0.050207 (0.9498) | $47,737.36 | 0.087277 |
| `.../tsmom_coeff400_at_100k` | +12.6443% | 0.605746 | 0.016669 (0.9833) | $23,868.68 | 0.087277 |
| `.../tsmom_coeff500_at_100k` | +12.0740% | 0.564569 | 0.008768 (0.9912) | $19,094.94 | 0.087277 |
| `.../tsmom_coeff600_at_100k` | +11.5064% | 0.522862 | 0.004344 (0.9957) | $15,912.45 | 0.087277 |
| `.../tsmom_coeff800_at_100k` | +3.7855% | −0.105426 | 0.000047 (1.0000) | $18,711.40 | 0.056257 |
| `.../tsmom_coeff1000_at_100k` | +2.8824% | −0.189868 | 0.000006 (1.0000) | $14,969.12 | 0.056257 |
| `.../*_regime_impact` (2 dirs) | +22.5412% | 0.899026 | 0.180729 (0.8193) | $11,682,341.15 | 0.157203 |

The remaining `results_capacity_impact_cost` dirs (`max_impact*`, `tsmom_max_impact_5bps`) match the c=1 baseline (+22.5385% / 0.898909 / 0.180550 / $9,547,472.26) except the two regime dirs. `results_capacity/capacity_sensitivity.json` is **current** (TSMOM coeff 0.5/1/2/5: gross 0.157203; capacities $19,094,944.52 / $9,547,472.26 / $4,773,736.13 / $1,909,494.45) — contrary to 287 §70, it is not stale.

**Break-even correction:** Sharpe crosses zero between coeff 600 (+0.522862) and coeff 800 (−0.105426); return stays positive through coeff 1000 (+2.8824%) but Sharpe is negative. No coefficient is significant (all DSR p > 0.10; range 0.8195 to 1.0000). The README's "break-even between 100 and 1000 / edge intact at 100" is not supported by normalized data: at coeff 100 return is +21.7944% but Sharpe is 0.866211 and DSR p = 0.8691. Correct statement: "Return remains positive through coeff 1000, but Sharpe turns negative between coeff 600 and coeff 800; no coefficient reaches significance."

**Docs still carrying stale pre-normalization TSMOM figures:** `results_capacity/README.md:34,54`; `results_capacity_at_scale/README.md:19,21,23,27,28,29,31,34,101` plus its reproduction block; `results_capacity_impact_cost/README.md:27,28,148`; `results_capacity_impact_cost/comparison.md:14,28,30,72`; `results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md:20,69,72,90`; `results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md:22,34,62`; `results_cross_sectional_book/BASELINE_CONVENTION.md:15`. Replace +77.20% / +74.02% / +7.52% / Sharpe 1.0883 / 1.0560 / 0.1325 / $3,182,491 / $3,894,114 / 0.2617 / 0.471609 with the table above. Do not rewrite historical handoffs.

**Approaches already failed / avoid (additions):**

- Trusting session 286's stale census without re-scanning the current tree: refuted — all 18 dirs are normalized now.
- Using 287's handoff leaf counts (1259/0, 1253/0) as authoritative: they are inconsistent with its own `/tmp/qbt_census287_census.md` (970/1, 968/1) and with the re-run; use the corrected census above.
- Bulk-regenerating the "15 remaining stale" dirs: unnecessary — the current tree is already normalized.

**One precise next task (corrected):**

**Reconcile the seven stale TSMOM documentation files with the current normalized artifacts, after optionally spot-verifying coeff200 and coeff800, and correct the break-even claim.** Concretely:

1. Optional: scratch-regenerate `results_capacity_at_scale/tsmom_coeff200_at_100k` and `tsmom_coeff800_at_100k` into `/tmp` with the command from 286/287 (`--impact-coefficient 200.0` / `800.0 --initial-capital 100000`), run the corrected census, and confirm the only drift is `config.data`, `best_params_per_period` is unchanged, and per-period max gross/net-fw are 1.0/1.0. If they match, the full 1.0–1000 sweep is current.
2. Update, in place: `results_capacity/README.md` (34, 54); `results_capacity_at_scale/README.md` (section A/B tables, findings 1–4, conclusion, reproduction block, and the line-101 break-even paragraph); `results_capacity_impact_cost/README.md` (27, 28, 148); `results_capacity_impact_cost/comparison.md` (14, 28, 30, 72); `results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md` (20, 69, 72, 90); `results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md` (22, 34, 62); `results_cross_sectional_book/BASELINE_CONVENTION.md` (15) using the current numbers above. Remove [STALE] markers only where the replacement is verified; keep a short current-vs-historical note. Replace the break-even text with: "Return remains positive through coeff 1000 (+2.8824%), but Sharpe turns negative between coeff 600 (+0.522862) and coeff 800 (−0.105426); no coefficient is significant (all DSR p > 0.10)."
3. Record the regenerate-vs-annotate recommendation: update/annotate live docs to the current committed artifacts; do not bulk-regenerate; keep historical handoffs and October captures as history; include the exact regeneration command and `/tmp` paths.

Constraints unchanged: `QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64; no commits unless explicitly asked; scratch regenerations only, no overwrites of committed artifacts in this task.