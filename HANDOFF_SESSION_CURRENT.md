# Handoff — current: capacity-normalization guard extended & mutation-verified; next: regenerate stale trading_costs_sensitivity.json

## What changed
No code change was required: the capacity-normalization guard extension (nested glob `results_*/**/walk_forward_summary.json`, `EXPECTED_ARTIFACT_COUNT = 42`, pinned discovery count test) was already implemented and committed at HEAD. Working tree is clean (`git status` clean, `git diff --stat` empty). Session work = executing the assigned task's required verification: the mutation proof.

## What was actually verified
- `python3 skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py` → **4/4 passed**:
  - `artifacts_discovered` pinned at **42** (covers all 42 capacity-bearing artifacts, including the 18 previously-unguarded gap files: `results_capacity/*`, `results_capacity_at_scale/*`, `results_capacity_impact_cost/*` cross_sectional_momentum/dual_momentum/csmom families).
  - `no_stale_raw_unit_capacity_book`, `no_stale_raw_unit_oos_sharpe`, `all_capacity_values_are_non_stale` all pass.
- **Mutation proof (required):** backed up `skills/quantitative-backtesting/results_capacity/cross_sectional_momentum/walk_forward_summary.json`, set `summary.capacity_book` to `3182491.0` → guard **FAILED** with clear path `results_capacity/cross_sectional_momentum/walk_forward_summary.json: 3182491.0`; restored original bytes → **4/4 passed**; `git status` clean, no diff for the file.
- Separately confirmed a **new bounded gap**: the committed `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json` is **STALE** vs. a fresh deterministic run of `skills/quantitative-backtesting/examples/trading_costs_robustness_example.py` (seed=42 data, `MC_SEED=42`). Monte Carlo block differs (e.g. `commission_slippage_sweeps.monte_carlo[0].mean_sharpe` new -0.2269 vs old -0.2418; `probability_of_ruin` 0.06 vs 0.045) because the committed file predates `d09b5b8` adding `MC_SEED=42`. No existing test asserts byte-identity to this committed JSON, so it is a latent reproducibility defect (cost realism / monte carlo measurement).

## What remains unresolved
- The stale committed `trading_costs_sensitivity.json` has **not** been regenerated. This breaks the reproducibility claim for that committed measurement.

## Approaches already failed / avoided (do not repeat)
- Resolution_floor code triage: blocked (October commits squashed/unreachable; see `HANDOFF_SESSION_BLOCKED.md`).
- Adding another falsification test (64/64 complete, no V65).
- Re-opening held-out / §8.5 / panel_warmup / thresholds / pins / CLI defaults.
- Amending pushed commits.

## One precise next task
Regenerate the stale committed measurement and lock reproducibility:
1. Run: `python3 skills/quantitative-backtesting/examples/trading_costs_robustness_example.py --output skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json` (expect exit 0; deterministic: seed=42 data, `MC_SEED=42`).
2. Confirm a **second run produces byte-identical output** (determinism check) — e.g. run to a temp path and `cmp` against the regenerated file.
3. Confirm the regenerated file differs from the prior committed bytes in the monte_carlo block (expected; the stale values are replaced).
4. Run the focused slice to stay green:
   `python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_trading_costs_robustness_example.py -q -p no:cacheprovider --tb=short`
5. **Leave uncommitted unless explicitly authorized** (constraint: no commits unless explicitly asked); report the exact diff: `git diff -- skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`.

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no `panel_warmup` flip; no threshold/pin/fixture/CLI-default changes other than this regeneration; no commits unless explicitly asked; all regression guards remain green.
