# Handoff — Session 301: CSMOM capacity on `sector_etf` complete (NOT SUPPORTED, impact-bound); carry capacity data-blocked; next = impact-model sensitivity

**Status:** The pre-registered cross-sectional momentum capacity test on the committed `sector_etf` panel (9 sector ETFs) is complete. Verdict **NOT SUPPORTED** (1 of 5 criteria passed). The binding constraint is the impact model, not liquidity or participation. The session-300 suggestion "carry-strategy capacity on `futures_real`" was investigated and found **data-blocked** (no committed panel carries `annualized_carry`; `CarryStrategy` would fall back to a momentum proxy and mislabel the signal — so it was not run).

---

## What changed (4 new untracked files; no tracked file modified; no commit made)

- `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_CAPACITY.md` — locked grid/criteria/cost model/walk-forward/capacity params, authored BEFORE measurement (so the result was not tuned to the outcome).
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_hypothesis.py` — clean CSMOM capacity test on the 9-ETF panel (multiplier=1, true cross-sectional signal on the full panel; suppresses only the engine's benign per-asset PIT-probe warning, verified the WF uses the full panel).
- `results/sector_etf_csmom_capacity_hypothesis.json` — results artifact (9 periods, 2246 OOS bars, PIT passed, Sharpe −0.228, total +11.49%, 1/5 criteria).
- `SECTOR_ETF_CSMOM_CAPACITY_RESULT.md` — full outcome note, cross-class table, honesty disclosure, and the next task.

---

## What was actually verified (evidence)

Executed the pre-registered grid on committed real fixtures only (`quant-alow-heldout` unset; `QUANT_ALLOW_HELDOUT` unset; no held-out; no V65):

- **Verdict:** NOT SUPPORTED — 1/5 criteria passed (basket capacity-trend min/median 0.790 > 0.5); other 4 FAIL.
- **Capacity:** final basket $18,944,129 / book $18,032,549; oos_min basket $11,040,228 / book $8,416,534; binding asset XLB, ADV notional $421,005,695, price $45.73.
- **Binding mechanism:** impact capacity $18,945,256 ≪ participation capacity $378,905,126 → **impact binds**, not liquidity/participation.
- **Participation sweep:** capacity flat at $18,944,129 across 5/10/15/20% → impact binds at every level (regression guard holds: non-increasing as participation is relaxed).
- **Determinism:** two full runs (before/after an extraction-key fix that did not touch capacity logic) gave identical capacity numbers ($18.94M final / $11.04M min / trend 0.790).
- **Signal integrity:** verified the walk-forward uses the full 9-asset panel with true cross-sectional momentum; the "single-asset fallback" warning is the engine's per-asset PIT probe (`walk_forward.py:917-919`), not the WF signal.
- **Regression:** `test_walk_forward_book_diagnostic_max_impact.py` passes (OK); no engine/fixture/threshold/pin/CLI-default changes. Full pytest not installed in default `python3` (no `/tmp/venv`); ran the direct test file instead.
- **Compile:** new example passes `py_compile`.

---

## What remains unresolved

- Whether the impact-binding / NOT SUPPORTED conclusion is **robust to impact-model tightness** or an artifact of the locked 0.1 coefficient / 5 bps max impact. (Sector ETFs have high ADV — XLB $421M — yet still cap at ~$19M impact capacity, so "illiquid" is NOT the explanation; the impact model is.)
- OOS total return +11.49% coexists with Sharpe −0.228 (volatile path); both reported, neither implies profitability.
- `results/resolution_floor/` HEAD recapture remains DIVERGED/blocked (prior handoff, not this strand); §18 dead-vintage provenance files remain labelled/do-not-regenerate.

---

## Approaches already failed / avoided (do not repeat unchanged)

- Do NOT run "carry capacity" on `futures_real` using `CarryStrategy` — it lacks `annualized_carry` and falls back to a 12m momentum proxy (`strategy_builder.py:3043`), conflating carry with momentum. Only viable with real carry data (none committed) or a fresh decision.
- Do NOT treat capacity as profitability/production-readiness; capacity ≠ returns.
- Do NOT re-run identical grids and call it new evidence (deterministic/already recorded).
- Do NOT change the locked grid/thresholds/pins/CLI defaults to move a verdict; do NOT extend the 64/64 chain.
- Do NOT suppress warnings broadly — only the one known-benign per-asset PIT-probe message, with explanation (the real WF uses the full panel).
- pytest not installed in default `python3` and no `/tmp/venv`; use direct `python3 tests/<file>.py` or install/point to a venv.

---

## One precise next task

**Pre-register (before any measurement) and execute an impact-model sensitivity for CSMOM capacity on `sector_etf`.**

- Question: is the impact-binding / NOT SUPPORTED conclusion robust to impact-model tightness, or is the ~$19M capacity an artifact of the locked 0.1 impact coefficient / 5 bps max impact?
- Design (locked in a new pre-registration before measuring): vary `impact_coefficient` and/or `max_impact` over a small pre-registered plausible grid (e.g., coefficient {0.05, 0.1, 0.2}, max_impact {2.5, 5, 10 bps}) on the same 9-ETF panel / CSMOM grid / cost model / walk-forward; hold everything else fixed; report capacity + binding asset + whether the constraint shifts from impact to participation/liquidity at each level; pre-register the falsification criteria (e.g., does the verdict flip at any level? does the binding asset/constraint change?).
- Frame as a separate pre-registered experiment (not a rewrite of the locked grid or this result); do NOT change CLI defaults/thresholds/pins/fixtures; do NOT extend 64/64; real data only; no commits unless explicitly asked.

**Constraints (preserve):** `QUANT_ALLOW_HELDOUT` unset; offline/committed real fixtures only; no V65; no validation weakening; no `panel_warmup` flip; no threshold/pin/fixture/CLI-default moves; real data only; no fabricated data (no carry proxy); no commits unless explicitly asked; keep the locked audit, prior capacity results, and the commodity fixed-selection diagnostic untouched.

(End of file)