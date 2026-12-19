# Handoff — Session 302: CSMOM capacity on `sector_etf`, impact-model sensitivity complete (NOT ROBUST)

## What changed

Executed the session-301 assigned task: pre-registered and ran an impact-model sensitivity for CSMOM capacity on `sector_etf` (committed real fixtures only, 9 sector ETFs). No tracked file was modified; no commit made. Four new untracked artifacts:

- `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_IMPACT_SENSITIVITY.md` — pre-registration locked before measurement (9-arm full factorial: impact_coefficient {0.05, 0.10, 0.20} × max_impact {2.5, 5, 10 bps}; A5 = 0.10/5bps = session-301 baseline as internal consistency check).
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_impact_sensitivity.py` — implements arms A1–A9 exactly as locked (each arm re-runs walk-forward + per-period capacity + full-panel detail + participation sweep).
- `results/sector_etf_csmom_capacity_impact_sensitivity.json` — 24-row-equivalent per-arm artifact; sha not yet recorded.
- `CSMOM_SECTOR_ETF_IMPACT_SENSITIVITY_OUTCOME.md` — honest outcome note.

No engine code, fixture, threshold, pin, CLI default, locked audit, prior capacity result, or the commodity fixed-selection diagnostic was touched.

## What was actually verified (evidence)

All 9 arms ran; PIT passed at every arm; runtime ~12 min; deterministic (session-301 confirmed two identical runs; this grid reproduced bit-identical numbers across the two executions of the baseline arm).

Per-arm (final capacity / oos_min / trend / binding / impact binds / arm check):
- A1 0.05/2.5bps: $18.94M / $11.04M / 0.79 / XLB / yes / PASS
- A2 0.05/5bps: $37.89M / $22.08M / 0.79 / XLB / yes / PASS
- A3 0.05/10bps: $75.78M / $44.16M / 0.79 / XLB / yes / **FAIL** (c3, c4)
- A4 0.10/2.5bps: $9.47M / $5.52M / 0.79 / XLB / yes / PASS
- A5 0.10/5bps **baseline**: $18.94M / $11.04M / 0.79 / XLB / yes / **PASS** — reproduces session 301 exactly
- A6 0.10/10bps: $37.89M / $22.08M / 0.79 / XLB / yes / PASS
- A7 0.20/2.5bps: $4.74M / $2.76M / 0.79 / XLB / yes / PASS
- A8 0.20/5bps: $9.47M / $5.52M / 0.79 / XLB / yes / PASS
- A9 0.20/10bps: $18.94M / $11.04M / 0.79 / XLB / yes / PASS

Criteria:
- C1 baseline reproduces session 301: PASS (whole-dollar rounding vs $18,944,129 / $11,040,228 / 0.790 / XLB / impact binds).
- C2 impact binds at every arm: PASS (impact_capacity ≪ participation_capacity; XLB ADV $421M throughout; never shifts to participation/liquidity).
- C3 NOT SUPPORTED at every arm (final ≤ $50M): FAIL — A3 = $75.78M.
- C4 oos_min ≤ $25M at every arm: FAIL — A3 = $44.16M.
- C5 monotonicity: PASS (capacity ∝ max_impact / impact_coefficient; all 12 adjacent pairs monotone).

**Overall verdict: NOT ROBUST.** Impact-binding is robust; the below-threshold / NOT SUPPORTED verdict is configuration-sensitive — a looser but still-plausible impact model (0.05 / 10 bps) more than doubles capacity past $50M. Capacity-only result; no profitability claim; not a V-number; the 64/64 chain is unchanged (this impact sensitivity is a separate non-numbered strand).

Failed approach during this session (fixed, do not repeat): the c1 check initially used a 1e-9 relative tolerance, which spuriously failed baseline A5 (actual $18,944,128.66 vs reported whole-dollar $18,944,129). Fixed to whole-dollar rounding; re-ran the full grid; c1 now PASS; all measured numbers identical (deterministic). No code approach failed otherwise.

## What remains unresolved

None for this strand. The session-301 open question (is ~$19M an artifact of tight 0.1/5bps impact params?) is answered: yes, partly — looser impact models clear $50M, but impact remains the binding constraint throughout.

## One precise next task (commodity fixed-selection diagnostic)

Per `HANDOFF_SESSION_CURRENT.md` (cross-asset borrow/cost audit, still outstanding) and preserved in session-301 constraints ("keep ... the commodity fixed-selection diagnostic untouched"):

**Pre-register (before any measurement), then run, a fixed-selection diagnostic for the commodity fold-3 selection artifact:**
- Panel: committed `commodity_real` fixtures only (the audit's locked grid commodity class).
- Hold fold 3 at the frictionless lookback 126 (freeze the frictionless selection); sweep borrow/funding at the locked cost levels (0.00, 0.01, 0.03, 0.05).
- Pre-register falsification criteria before measuring, e.g.: does the 0.00→0.01 Sharpe uptick (−0.2834 → −0.2751) disappear under fixed selection? Do the remaining adjacent pairs still decline (−0.3435, −0.4119 at 0.03/0.05)? Is the c1 failure selection-induced or a genuine finite-sample/cost-model effect?
- Deliver: pre-registration, fixed-selection results table, honest classification (selection-induced c1 failure vs genuine effect). If the uptick persists under fixed selection, it's a new methodological finding; if it disappears, annotate the locked audit's c1 FAIL as selection-induced without rewriting the locked historical results (`results/cross_asset_borrow_cost_realism.json`, `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`).

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed real fixtures only; do NOT modify the locked audit grid, its thresholds/pins/fixtures/CLI defaults, or its historical results; no V65; no `panel_warmup=True`; no commits unless explicitly asked; real data only; no fabricated results.

Secondary follow-on (not this session): CPCV list-branch real-split pin (`HANDOFF_SESSION_NEXT.md` §8.5: `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper`); probe at `/home/runner/work/_temp/kilo-tmp/kilo/probe_246_next.py`.
