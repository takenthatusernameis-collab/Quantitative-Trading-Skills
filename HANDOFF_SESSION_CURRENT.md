# Handoff — Session — warmup-restart asymmetry analyzed

## Prior assignment executed
Investigated the warmup-restart asymmetry at `skills/quantitative-backtesting/scripts/walk_forward.py:1028-1052` by running all three regimeimpact strategies with and without `--panel-warmup`. **Complete.** Results written to `WARMUP_ASYMMETRY_ANALYSIS.md` and `/tmp/wf_warmup_*`.

## What I verified (hard evidence)
The asymmetry is **real, material, and strategy-dependent**:

| Strategy | Cold-Start (default) | Warm-Start (`--panel-warmup`) | Delta | Material? |
|----------|---------------------|------------------------------|-------|-----------|
| **CSMOM** | -1.84% return, -1.463 Sharpe | **+22.60% return, +0.273 Sharpe** | **+24.44 pp / +1.74** | **YES (Extreme)** |
| **DMOM** | **+51.93% return, +0.654 Sharpe** | +32.73% return, +0.308 Sharpe | -19.20 pp / -0.35 | **YES (Large)** |
| **TSMOM** | +139.04% return, +0.898 Sharpe | +167.23% return, +0.673 Sharpe | +28.19 pp / -0.23 | **YES (Mixed)** |

**Key insight:** The default cold-start (`panel_warmup=False`) is NOT universally conservative:
- CSMOM: Cold-start **severely understates** performance (first ~120 bars of each 6-month window flat)
- DMOM: Cold-start **accidentally overstates** risk-adjusted performance (flat bars avoid whipsaws at regime transitions)
- TSMOM: Cold-start **dampens volatility** (better Sharpe but lower return)

All three show >10 pp return differences — this is not a numerical artifact.

## Root cause (code)
`walk_forward.py:1028-1052`:
- Default: `strategy.generate_signals(test_data)` → rolling indicators need `lookback` bars → first `lookback` bars flat
- Warm: `strategy.generate_signals(pd.concat([train_data, test_data])).loc[test_data.index]` → indicators pre-warmed on train window

## What remains unresolved
- `results/` stale omega (1.3748) — **BLOCKED offline**. Do NOT retry offline.
- Default `panel_warmup=False` stays (byte-identical to published artifacts). Changing it requires a full regression-repin plan and explicit user approval.

## Approaches already failed / cautions (do not repeat)
- Do NOT change the default `panel_warmup=False` without a full regression-repin plan (190+ session artifacts would change).
- The asymmetry is strategy-dependent — no single "correct" default exists for all strategies.
- `background_process` uses a separate FS namespace — foreground `python3` only.
- `pytest` not on PATH; run tests via `python3 <file>`.

## One precise next task
**Document the finding in the skill's documentation.** Update `skills/quantitative-backtesting/SKILL.md` and/or `skills/quantitative-backtesting/README.md` (if exists) to:
1. Explain the warmup-restart asymmetry and its strategy-dependent effects
2. Document the `--panel-warmup` flag and when to use each mode
3. Note that the default `panel_warmup=False` preserves byte-identical reproduction of published artifacts
4. Recommend running both modes in future research and reporting both

**Constraints:** Do not commit unless the user explicitly asks. Offline; committed fixtures only. Outputs to `/tmp` unless approved.

(End of file)