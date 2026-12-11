Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists).

## What changed (this session, 236)

- **Corrected a defective "correction" at HEAD (`967977b`)** in `FALSIFICATION_CHAIN_FINAL_REPORT.md`: HEAD had replaced the §5.1 walk-forward alpha first size (50,000 bars) with "Below bound at all measured sizes" and changed its alpha floor 0.084 → 0.052. That conflated two different aggregations of the same ladder (`results/resolution_floor/ladder_2500_to_50000_recapture.json`, numerically identical to `tests/fixtures/resolution_ladder_2500_to_50000_recapture.json`):
  - §5.1 "First Size (all within bound)" and "Floor at 50k" are **all-draws/max** statistics: smallest rung where every draw's `min_detectable_*` is within bound; floor = max `expected_max_*` at 50,000 bars (`summarize()` in `measure_resolution_vs_sample_size.py`).
  - The §8.1 extrapolation fits the **median** `min_detectable_*` series.
  - Walk-forward alpha: median ~0.05 at all rungs (below 0.10; median fit `c=-0.012`, no median crossing) **but** maximum draw 0.213/0.148/0.127/0.1002 at 2,500/5,000/10,000/25,000 bars, 0.094 at 50,000 — so the all-draws first size **is** 50,000 bars.
- Restored §5.1 WF row to `5,000 | 50,000 | 0.87 | 0.084`, added explicit definitions under the table, rewrote §5.2 (both bullets) and §8.1/§9 repetitions to keep median vs all-draws distinct. All other §5.1 cells verified correct by recomputation (OOS 10,000/10,000/0.93/0.011; CPCV 2,500/25,000/0.66/0.016).
- New regression guard `skills/quantitative-backtesting/tests/test_final_report_resolution_table_regression.py` recomputes every §5.1 cell from the committed ladder fixture and pins the median-vs-all-draws distinction.

## Verified (actually run)

- Recomputation from both root ladder and fixture: identical first-size/floor cells for all 3 paths (script output this session).
- New guard + inventory regression: 6 passed. **Mutation check:** guard run against HEAD's erroneous report version → 2 failed; against fixed version → 2 passed.
- Focused resolution subset (`-k "alpha_crossing or floor_when_it_stops or resolution_improves or crossing_is_not"`): 6 passed, 73 deselected (111s). `test_anti_vacuous_collection_guard.py`: 4 passed.
- Not run: full suite / `test_examples_coverage.py` (slow; unrelated to this docs+guard change — do not claim green).

## Approaches tried / failed — do not repeat

- (Failed, at HEAD) Taking the prior handoff's "ladder shows ~0.05 at all rungs, replace 50,000 with below-bound-at-all-sizes" at face value: ~0.05 is the **median**; the column it edited is defined over **all draws**. Always recompute the named column's aggregation from the fixture before editing a pinned table.
- (Caution) The `a + c/√T` extrapolation form is locked by pre-registration; "no median crossing" (negative c) is a correct median-series statement and must not be re-fit or merged into all-draws reporting.

## One precise next task (§8.2, Panel Warmup Asymmetry Documentation)

Formalize warmup asymmetry into a references document: `WARMUP_ASYMMETRY_ANALYSIS.md` (219 lines, repo root) plus `skills/quantitative-backtesting/PANEL_WARMUP_FAMILY_IMPACT.md` and `PANEL_WARMUP_VERIFICATION.md` currently live outside `references/`; `references/validation_methods.md` covers execution warmup but does not carry the panel-warmup family/window findings. Deliverable: a `references/` section (or new reference file linked from `SKILL.md`) stating (a) why no single `panel_warmup` default is correct across strategy classes (sign of Δ Sharpe flips by family/window), (b) practitioner guidance for choosing warmup mode, (c) requirement to report both modes — with a small guard test pinning the headline deltas to the source docs. Do not flip the `panel_warmup=False` default or move any pin.

Constraints (unchanged): `QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
