# Handoff — Session 194 — Regenerated the three `*_regimeimpact/` artifacts with a non-`_vol` dict (fix now binds; capacity_book +22.4%)

## Prior assignment executed
`HANDOFF_SESSION_193.md` left one precise next task: *regenerate the three
`results_capacity_impact_cost/*_regimeimpact/` artifacts with a NON-`_vol` dict now
that the Session 193 full-history regime fix binds, diff against the committed
versions, and document the delta in `comparison.md`.* Done.

## What changed (uncommitted — no commit without user request)
- **Regenerated 3 artifact dirs in place** (21 files) with the correct non-`_vol`
  dict `--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'` under the
  Session 193 fix, via the `walk-forward` CLI (`--panel-pricing book`,
  `--impact-coefficient 1.0`, committed param grids unchanged):
  - `cross_sectional_momentum_regimeimpact/` (grid `lookback[20,60,120],top_quantile[0.4],bottom_quantile[0.2]`)
  - `dual_momentum_regimeimpact/` (grid `lookback[20,60,120],top_quantile[0.2,0.3],risk_free_rate[0.0]`)
  - `time_series_momentum_regimeimpact/` (grid `lookback[20,60,120],allow_short[true,false]`)
- **`comparison.md`**: Part (b) table + new delta table; Finding 1 **corrected**
  (it was backwards — it claimed `_vol` names were required; the detector emits
  non-`_vol`); Conclusion updated; new **Session 194** closing note with the exact
  reproduction command.
- **`README.md`**: Part (b) + headline table + findings + reproduction (non-`_vol`)
  + caveats updated.
- **`REGIME_AWARE_IMPACT_AUDIT.md`**: Session 194 regeneration note added to the
  status banner.

## The delta (regenerated regime vs flat baseline; all from committed data)
| Strategy | capacity_book flat | capacity_book regime | Δ | Δ OOS return |
|---|---:|---:|---:|---:|
| cross_sectional_momentum | $11,200,065 | **$13,704,463** | +$2,504,398 (+22.4%) | +1.67e-05 |
| dual_momentum | $4,989,708 | **$6,105,434** | +$1,115,727 (+22.4%) | +2.81e-05 |
| time_series_momentum | $3,182,491 | **$3,894,114** | +$711,623 (+22.4%) | +1.15e-04 |

Direction is an **increase**: the realistic dict lowers the coefficient to 0.5 in
`bull_low` (base 1.0 elsewhere) → ADV-weighted effective coefficient 1.0 → 0.7377 →
book capacity rises. Basket `impact_capacity` 14,609,278 → 19,802,578. Returns move
only ~1e-4 (charged impact is negligible at coeff ~1.0 for this high-ADV triple).

## Verified (exact)
- **Default-path byte-identity**: re-ran each strategy with `--regime-impact-coefficients`
  OMITTED to a temp dir; summary fields (`total_oos_return, annualized_return,
  sharpe_ratio, capacity_book, sortino, calmar, max_drawdown, probabilistic_sharpe`)
  **identical to `git HEAD`** for all three. The fix is opt-in.
- **Config fidelity**: regenerated `config` dict matches HEAD for all three
  (strategy, windows, costs, `impact_coefficient`, `adv_window`, `deflate`,
  `param_grid`, `multi_symbol`); only the regime dict differs (intended).
- `pytest tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py
  tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py` → **5 passed** (98 s).
- All regenerated `*.json` parse; `git diff` confined to expected files (no strays).
- Fast probe confirmed magnitude before regenerating: full-series effective coeff
  0.737746; narrow-grid capacity_book $5,601,223 → $6,853,688.

## Approaches already failed / cautions (do not repeat)
- The original README/repro used `_vol` names (`bull_low_vol`) — a **double no-op**
  (wrong label scheme + short-window bug). Use **non-`_vol`** names.
- `comparison.md` Finding 1 was **backwards** (claimed `_vol` required) until this
  session; do not re-introduce it.
- First `dual_momentum` regen used the wrong param grid (xsec's); corrected to
  `top_quantile[0.2,0.3],risk_free_rate[0.0]`. Always match the committed `config`.
- `background_process` runs in a separate FS namespace — run foreground `python3`.
- bash `timeout` is in **milliseconds**; `pytest` via `python3 -m pytest`.

## What remains unresolved
- **Config-recording gap (pre-existing, minor):** `walk_forward_summary.json`'s
  `config` block does NOT record `panel_pricing`, `data`, `regime_impact_coefficients`,
  `max_impact`, or `impact_aggregation` (only `summary["panel_pricing"]` is set).
  This makes artifacts hard to reproduce from the file alone. Not fixed here.
- **The core question is still unanswered:** the regime dict moves *capacity* (+22.4%)
  but NOT charged impact (returns ~1e-4). At coeff ~1.0 impact never binds for this
  high-ADV / $100k triple, so "does any edge survive a *binding* realistic cost?" is
  not answered. No strategy has a confirmed edge (all Deflated Sharpe p > 0.10; TSMOM
  min-detectable Sharpe 2.3695 > observed 1.0884).

## One precise next task for the next agent
**Close the config-recording gap so `*_regimeimpact/` (and all) artifacts are
self-reproducing: add `panel_pricing`, `data`, `regime_impact_coefficients`,
`regime_cost_multipliers`, `max_impact`, and `impact_aggregation` to the `config`
dict written in `walk_forward_analysis` (and the sibling `cpcv_analysis` /
`out_of_sample_validation` config blocks).** Then regenerate one artifact and confirm
the new keys appear with the values used, and that the default path stays
byte-identical (`test_capacity_book_regime_aware_...` + a JSON-key check). Evidence:
this handoff + `comparison.md` Session 194 note + the config dump above. Constraints:
do not change defaults or any published number; keep a clean tree; commit only if the
user asks. (Alternative if that is judged out of scope: run the *binding*-cost
experiment — a much larger `--impact-coefficient` or a low-ADV universe — to finally
answer whether any edge survives a cost that actually binds.)

## Working tree
Uncommitted (per no-commit-without-request rule): modified 3 doc files
(`results_capacity_impact_cost/{README.md,comparison.md,REGIME_AWARE_IMPACT_AUDIT.md}`)
+ regenerated 3 `*_regimeimpact/` dirs (21 files). No secrets/caches. Next agent:
inspect `git status` before checkpointing. [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
