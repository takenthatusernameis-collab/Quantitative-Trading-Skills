# Handoff — Next Session

## Prior assignment executed (this session)
Artifact refresh (`*_regimeimpact/` config six-key refresh) is **already complete at HEAD** (commits `84eea24` + `fb90e0d`); verified all six keys with correct values in all three artifacts, metrics match `comparison.md` Part (b), no published number changed, tree clean. No code change required.

Binding-cost experiment **executed** this session: all three strategies with `--impact-coefficient 1000` (impact binds). Result: **no edge survives binding cost** — TSMOM Sharpe 1.0884→0.1325 (return +77.21%→+7.52%), CSMOM -1.4628→-1.8982, DMOM -0.3518→-1.6091; all DSR p=1.0000; capacity_book collapses ~1000× confirming impact binds. Outputs in `/tmp/wf_bind_<strategy>` (uncommitted). Falsifies "any edge survives realistic impact" on this universe.

## One precise next task (bounded, evidence-based, this tree)
Investigate the warmup-restart asymmetry at `skills/quantitative-backtesting/scripts/walk_forward.py:1028-1052`:
- Default `panel_warmup=False`: OOS signal generated on test window alone → first `lookback` bars flat (signal 0 → 0.0 return) → dilutes the window.
- `panel_warmup=True`: training window prepended, result sliced back to test index → early OOS bars carry real signals (CPCF-style warmup). Default branch is byte-identical to published behaviour.

Bounded work: (1) run the three regimeimpact strategies with and without `--panel-warmup`, compare `total_oos_return` and first-bar returns to quantify the asymmetry; (2) document whether it is material; (3) if material, propose a test-repin plan for changing the default. Reproduction command template (same settings as regimeimpact artifacts, add `--panel-warmup`):
```
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 1.0 --regime-impact-coefficients '{\"bull_low\":0.5,\"bear_high\":1.0}'"
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy cross_sectional_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' \
  --panel-warmup --output /tmp/wf_warmup_csmom
# compare vs /tmp/wf_smoke_csmom (no --panel-warmup) total_oos_return
```

## Constraints
- Do not commit unless the user explicitly asks. Offline; committed fixtures only.
- Do NOT change defaults or any published/pinned number; default path must stay byte-identical unless a repin plan is approved.
- `pytest` not on PATH; use direct `python3 <file>`.
- `background_process` uses a separate FS namespace — foreground `python3` only.
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.

## What remains unresolved (background, not this task)
- `results/` stale omega (1.3748) — BLOCKED offline.
