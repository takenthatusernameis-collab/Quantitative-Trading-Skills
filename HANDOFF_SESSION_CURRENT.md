# Handoff — Read-only `panel_warmup` protocol sweep across signal families COMPLETE

## What was executed
Ran a read-only `--panel-warmup` ON vs OFF comparison for four signal families on the committed AAPL/MSFT/GOOGL triple panel, at their pinned baseline protocols and parameter grids from the existing `test_walk_forward_*_protocol_sensitivity*` files. All runs used `--panel-pricing book`, commission 2 bps, slippage 1 bps, `apply_deflation=True`, `validate_pit=True`. Outputs written to `/tmp/warmup_sweep_results.json`; no repo files modified.

| Strategy | Baseline Protocol | Param Grid (pinned) | Cold Sharpe | Warm Sharpe | Δ Sharpe | Cold Return | Warm Return | Δ Return | Sign Flip (Sharpe) | Sign Flip (Return) |
|----------|-------------------|---------------------|-------------|-------------|----------|-------------|-------------|----------|---------------------|---------------------|
| sma_crossover | (24, 12, 12) | fast=20, slow=50 | **+0.1315** | **+0.0602** | **−0.0713** | **−0.0404** | **−0.1653** | **−0.1249** | No | No |
| time_series_momentum | (24, 12, 12) | lookback=[126,189,252] | **−0.1241** | **+0.4294** | **+0.5534** | **−0.1443** | **+0.3807** | **+0.5250** | **YES** | **YES** |
| dual_momentum | (12, 12, 12) | lookback=[189,252], top_q=0.5 | **+0.9481** | **+0.7477** | **−0.2004** | **+0.3914** | **+0.8726** | **+0.4812** | No | No |
| multi_pair_zscore_mean_reversion | (24, 12, 12) | period=20, entry_z=2.0, exit_z=0.5 | **+0.4534** | **+0.5673** | **+0.1139** | **+0.2507** | **+0.3189** | **+0.0682** | No | No |

## Key findings
1. **Strategy-dependent direction**: Warmup helps TSMOM and multi-pair z-score (both Sharpe & return), hurts SMA crossover (both), and has mixed effects on dual momentum (lowers Sharpe but raises return).
2. **Critical sign flip**: **Time-series momentum flips sign in BOTH Sharpe and total return** at its pinned baseline protocol (24/12/12). Cold: Sharpe −0.124, Return −0.144 → Warm: Sharpe +0.429, Return +0.381. This means the default `panel_warmup=False` produces a qualitatively opposite OOS verdict for TSMOM at this protocol.
3. **Dual momentum divergence**: Warmup increases total return (+0.48) but decreases Sharpe (−0.20) because it adds a 4th period with position (cold had 3/4, warm has 4/4) that increases volatility more than return.
4. **SMA crossover**: Unique in that warmup hurts both metrics; the cold-start flat bars accidentally help this long-only trend strategy.

## What remains unresolved
- The TSMOM sign flip at the pinned (24,12,12) protocol is a **material methodological concern**: the default cold-start protocol produces a negative OOS Sharpe/return, while the methodologically-correct warmup produces positive. This mirrors the protocol-sensitivity finding that TSMOM verdicts are protocol-dependent.
- Whether `panel_warmup=True` should become the default is still deferred. The sign flip in TSMOM (and the mixed effects across families) means a blanket default change would change published numbers inconsistently.
- Full protocol-sweep of warmup effects (across all protocols in each family's matrix) not done — only baseline protocols tested here.

## Approaches already failed / cautions (do not repeat)
- Do NOT change `panel_warmup` default without a full regression-repin plan (this sweep shows mixed/strategy-dependent effects).
- Do NOT run the full quant gate in-session (~60+ min); use focused slices.
- `background_process` repo not visible — run foreground `python3` with extended timeout.

## One precise next task for the next agent
**Decide on the `panel_warmup` default policy** given the evidence:
- TSMOM has a sign flip at its pinned baseline protocol (cold negative → warm positive).
- CSMOM (from prior WARMUP_IMPACT.md) warmup helps both Sharpe & return at lookbacks 10/20/50 on 24/12/12.
- Dual momentum warmup hurts Sharpe but helps return.
- Multi-pair z-score warmup helps both.
- SMA crossover warmup hurts both.

Options:
1. Keep default `False` (preserves all existing pinned numbers, documents cold-start limitation).
2. Make default `True` for panel book strategies (methodologically correct) and schedule a full regression-repin session for all affected pinned tests.
3. Make it strategy-specific default (complex, not recommended).

**Recommendation**: Given the TSMOM sign flip and mixed effects, keep default `False` but add a prominent warning in the CLI help and SKILL.md that `panel_warmup=True` is the methodologically-correct mode for panel book strategies and can change OOS verdicts qualitatively. Schedule a dedicated repin session only if the team decides to flip the default.

(End of file)