# Handoff — Cross-asset borrow/cost audit report complete; next task: methodological pre-registration for resolution_floor HEAD recapture

## What changed

- **Audit report already committed**: `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` (commit 1d33914) contains the full per-class results table, directional-claim pass/fail, commodity failure highlighted, and explicit "no profitability claim" — exactly as specified in `HANDOFF_SESSION_CURRENT.md`.
- Working tree clean (`git status` clean). No uncommitted changes.
- All regression guards green (22/22 tests pass: 3 `test_committed_json_artifacts_strict.py` + 19 `test_panel_book_normalization_regression.py`).

## What was actually verified (evidence)

- Cross-asset borrow/cost audit executed per pre-registration `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md` (chronology respected).
- 6 asset classes × 4 cost levels = 24 walk-forwards completed on committed real fixtures only.
- Directional claim (higher cost → lower Sharpe & return) holds for **5/6 classes**; **FAILS for commodity** (Sharpe rises −0.2834 → −0.2751 at 0.00→0.01).
- No class passes c4 (DSR p < 0.10) or c5 (alpha p < 0.05) at any level; consistent with equity baseline.
- No profitability claim made; honest sensitivity analysis on committed fixtures only.
- Falsification chain closed: 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset; crypto funding-rate limitation chronology-locked.

## What remains unresolved

- **Methodological pre-registration needed** for the `resolution_floor/` skill-copy non-reproduction at HEAD (187 differing leaves; documented in `REGENERATION_PLAN.md` §18). The Oct-captured `results/resolution_floor/` artifacts do not reproduce at current HEAD; a `capture_resolution_floor.py` HEAD recapture is a separate task, not an overwrite.
- Commodity directional-claim failure remains an open methodological question (could warrant a follow-up pre-registration if pursued).
- §18 documented gaps: `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled, do not regenerate in place).

## Approaches already failed / avoided (do not repeat)

- No code changes were needed for the audit (measurement-only); report generation already complete.
- Do not re-open the 64/64 falsification tally or author V65.
- Do not weaken validation, flip `panel_warmup=True`, or move thresholds/pins/fixtures/CLI defaults.
- Do not run held-out evaluation (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED class exists).
- Do not touch the labelled dead-vintage provenance files.

## One precise next task

**Produce a methodological pre-registration (grid + criteria locked BEFORE any measurement) for the `resolution_floor/` HEAD recapture.**

- Target: Re-capture the resolution floor measurements at current HEAD using `skills/quantitative-backtesting/scripts/capture_resolution_floor.py` with the same parameters as the committed captures (`cost_sweep_2500_5000_10000.json` and `wf_window_sweep_real_504.json`).
- Pre-registration must specify: exact command(s) to run, sample sizes, seeds, cost regimes, series, walk-forward windows, plausibility bounds, and pass/fail criteria for reproduction (e.g., max allowable divergence in `min_detectable_sharpe`, `expected_max_sharpe`, `min_detectable_alpha`, `expected_max_alpha` per rung).
- Frame as a pre-registration, **not** an overwrite of the existing skill copies. The existing Oct captures remain as historical reference; the new capture goes to a new path (e.g., `results/resolution_floor_HEAD_<date>/`).
- Do not modify `data_provenance.json`/`benchmark_provenance.json` (dead vintage, labelled per §18).
- Constraints: `QUANT_ALLOW_HELDOUT` unset; no V65; no validation weakening; real data only; no commits unless explicitly asked.

## Constraints (preserve)

- `QUANT_ALLOW_HELDOUT` unset
- Offline, committed fixtures only; no live network
- No V65; falsification chain 64/64 unchanged
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- All 22+ regression guards remain green
- Real data only for evaluations; no profitability claims

(End of file)