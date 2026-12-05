# Handoff — panel_warmup family impact MEASURED (this session)

## What changed
- Added `skills/quantitative-backtesting/scripts/measure_panel_warmup_impact.py`: a
  reproducible MEASUREMENT utility. For each panel family it runs the committed
  AAPL/MSFT/GOOGL triple panel through `walk_forward_analysis` twice
  (`panel_warmup=False` cold-start default vs `panel_warmup=True` CPCV warmup),
  `--panel-pricing book`, train24/test12/step12, commission 2bps, slippage 1bps,
  deflation on, and records OOS Sharpe / total OOS return / DSR / 95% Sharpe CI /
  min-detectable-Sharpe / cold-start leading-zero counts + the warmup−cold delta.
- Generated `skills/quantitative-backtesting/PANEL_WARMUP_FAMILY_IMPACT.md` and
  `.json` (committed fixtures only, offline).
- NO existing file modified. `panel_warmup` default stays `False`; no published
  number repinned. (3 new untracked files only — see git status.)

## What was actually verified
- `python3 scripts/measure_panel_warmup_impact.py` runs in ~seconds; re-run is
  byte-identical (deterministic): cold/warm OOS Sharpe —
  cross_sectional_momentum -0.3834 / -0.5112 (Δ **-0.1278**),
  dual_momentum -0.8699 / -0.2783 (Δ **+0.5916**),
  time_series_momentum -0.1591 / +0.3952 (Δ **+0.5543**).
- Cold-start leading zeros removed by warmup: 297→0 (CSM), 392→43 (DM, TSMOM).
- `ast.parse` OK; existing `tests/test_walk_forward_panel_warmup_optin.py` →
  **4 passed** (80s). No regression.

## Key finding (the evidence the default question needed)
- The warmup effect is **NOT uniform**: it flips TSMOM (-0.16→+0.40, matching the
  documented -0.12→+0.43 direction) and dual_momentum sharply positive, but makes
  cross_sectional_momentum **worse** (-0.38→-0.51) in this window. Removing
  zero-dilution helps only when the real early-bar signals would have gained;
  here CSM's early bars would have lost. => A blanket `panel_warmup=True` default
  is not justified by a single directional story. Keep opt-in default unchanged.
- Caveat: 3 OOS periods / 747 test obs; min-detectable-Sharpe ~1.6–2.4 and 95% CI
  half-widths often exceed the delta, so these deltas are directional, not
  verdict-flipping proof (except TSMOM, whose warm CI still straddles 0).

## What remains unresolved
- `results/` stale omega regeneration still blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- Default-flip decision deferred: evidence now says do NOT flip globally; a
  per-family repin plan would be required and is out of scope here.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default (breaks pinned panel numbers; now
  also contradicted by the non-uniform sign above).
- Do NOT recover the 2515-row data from git or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run scripts/tests foreground with `python3`.
- `pytest-timeout` not installed (harmless "Unknown config option" warnings).
- Do not commit unless explicitly asked.

## One precise next task
- Extend the measurement to a second data window / more OOS periods to test
  whether the cross_sectional_momentum sign reversal is window-specific or
  structural. Concretely: parametrize `measure_panel_warmup_impact.py` with
  alternate `(train,test,step)` (e.g. train12/test6/step6 to get more OOS periods)
  on the same triple panel and add the per-window deltas to the report. This is
  MEASUREMENT ONLY — do not flip the default or repin numbers. Evidence:
  `scripts/measure_panel_warmup_impact.py`, `PANEL_WARMUP_FAMILY_IMPACT.md`,
  `WARMUP_ASYMMETRY_ANALYSIS.md`. Feasibility: per-run ~1s; 3 families × 2
  settings × 2 windows ≈ seconds. Confirm determinism by re-running.

(End of file)