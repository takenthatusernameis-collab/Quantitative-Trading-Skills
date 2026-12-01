# Handoff — Next Session

## Prior assignment executed (this session)
Verified the config-recording task from HANDOFF_SESSION_194. **The code change was
already present at HEAD** — all three summary `config` blocks (`run_walk_forward`
:10804-10809, `run_cpcv` :9512-9517, `run_out_of_sample_validation` :13013-13018)
already write `panel_pricing`, `data`, `regime_impact_coefficients`,
`regime_cost_multipliers`, `max_impact`, `impact_aggregation` (present since initial
commit `97077f9`). Regenerated ONE artifact (`cross_sectional_momentum_regimeimpact`)
to `/tmp` with the exact reproduction command: six keys appear with correct values,
**no published number changed** (NaN-aware summary diff = only 3 expected key
additions), and `test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py`
passes (OK, exit 0). Tree clean. Full detail in `HANDOFF_SESSION_CURRENT.md`.

## One precise next task (bounded, evidence-based, this tree)
**Artifact refresh (only if a commit is approved):** regenerate the three
`*_regimeimpact/` artifacts IN PLACE with the current code so their `config` blocks
carry the six keys, then `git diff` to confirm the ONLY changes are the added config
keys (no metric changes), and update `results_capacity_impact_cost/comparison.md`
Session-194 note to say the artifacts are now self-reproducing. Reproduction command:
```
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"
# cross_sectional_momentum: --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}'
# dual_momentum:            --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}'
# time_series_momentum:     --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}'
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy <STRATEGY> $COMMON \
  --param-grid '<GRID>' --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output results_capacity_impact_cost/<STRATEGY>_regimeimpact
```

## Constraints
- Do not commit unless the user explicitly asks. Offline; committed fixtures only.
- Do NOT change defaults or any published/pinned number; keep a clean tree.
- `pytest` not on PATH; use direct `python3 <file>`.

## What remains unresolved (background, not this task)
- Committed `*_regimeimpact/` artifacts still lack the six keys (stale) until refreshed.
- Core question open: at coeff ~1.0 impact never binds for this high-ADV/$100k triple;
  "does any edge survive a *binding* realistic cost?" unanswered. No confirmed edge (all DSR p > 0.10).
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.
- `walk_forward.py:970` warmup-restart asymmetry — deferred (breaks pinned tests).

## Approaches already failed / cautions (do not repeat)
- Do NOT try to "add" the six config keys to the code — already present; re-adding is a no-op/regression.
- `--max-impact 0.0005` never binds; capital scaling alone does not charge impact.
- `--regime-impact-coefficients` changes capacity only, not returns.
- `background_process` uses a separate FS namespace — foreground `python3` only.
- Do NOT make `panel_warmup=True` the default without a full regression-repin plan.