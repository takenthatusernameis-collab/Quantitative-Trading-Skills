# Handoff — panel_warmup window-extension measurement COMPLETE (this session)

## What changed
- Extended `skills/quantitative-backtesting/scripts/measure_panel_warmup_impact.py` to run a
  second walk-forward window (`train12/test6/step6`, 9 OOS periods) alongside the pinned
  `train24/test12/step12` window (3 OOS periods), on the same committed AAPL/MSFT/GOOGL
  triple panel (`--panel-pricing book`, commission 2bps, slippage 1bps, deflation on,
  PIT validation on). Output now reports per-window cold/warm OOS Sharpe, total OOS return,
  DSR, 95% CI, min-detectable-Sharpe, cold-start leading zeros, and per-window deltas.
- Regenerated `PANEL_WARMUP_FAMILY_IMPACT.json` and `PANEL_WARMUP_FAMILY_IMPACT.md` with
  both windows plus a combined per-window delta table.
- NO existing file modified. `panel_warmup` default stays `False`; no published number repinned.

## What was actually verified
- `python3 scripts/measure_panel_warmup_impact.py` runs (~4 min), exit 0; re-run is
  **byte-identical** (deterministic): JSON and MD diffs empty.
- `py_compile` + `ast.parse` OK.

## Result (answers the assigned question)
The cross_sectional_momentum warmup sign reversal is **window-specific, not structural**:
| Family | Δ Sharpe (train24/test12/step12) | Δ Sharpe (train12/test6/step6) |
|---|---|---|
| cross_sectional_momentum | -0.1278 (warmup worse) | +0.3655 (warmup better) |
| dual_momentum | +0.5916 | n/a (cold-start degenerate: lookback 252 > 6m test window → empty test returns; warm = +0.2677) |
| time_series_momentum | +0.5543 | -0.5137 (warmup worse) |

Conclusion: a blanket `panel_warmup=True` default is NOT justified; effect is family- and
window-specific. Keep opt-in default `False` pending a per-family, per-window repin plan.
Cold-start zeros removed by warmup: e.g. CSM 297→0 (train24), 651→0 (train12).
Caveat: train24 min-detectable-Sharpe ~1.6–2.4, CI half-widths often exceed deltas → deltas
are directional, not verdict-flipping proof (except the clear CSM sign flip across windows).

## What remains unresolved
- `results/` stale omega regeneration still blocked offline (needs never-committed 2515-row
  AAPL.csv + matplotlib). Do NOT retry offline.
- Dual momentum cold-start is degenerate in short test windows (no trades) — a real
  measurement artifact worth noting if warmup is ever revisited for DMOM.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default (contradicted by non-uniform sign across
  families AND windows).
- Do NOT recover the 2515-row data or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT visible — run
  scripts/tests foreground with `python3`.
- `pytest-timeout` not installed (harmless "Unknown config option" warnings).
- Do not commit unless explicitly asked.

## One precise next task
The warmup default question is now answered with evidence (keep `panel_warmup=False` opt-in).
Next bounded task: pick a different methodological robustness gap rather than another warmup
variation — e.g. extend the capacity-sensitivity sweep or a walk-forward reproducibility
slice. Keep it measurement-only, on committed fixtures, offline, and do not change defaults
or repinned numbers. Evidence: `scripts/measure_panel_warmup_impact.py`,
`PANEL_WARMUP_FAMILY_IMPACT.md`, `WARMUP_ASYMMETRY_ANALYSIS.md`.

(End of file)
