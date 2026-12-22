# Handoff — trading_costs_sensitivity.json regenerated & reproducibility verified

## What changed
- `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json` regenerated from `trading_costs_robustness_example.py` (seed=42 data, `MC_SEED=42`); committed at HEAD `0e35c72` (empty-subject commit, matching repo pattern). The stale Monte Carlo block (e.g. `mean_sharpe` -0.2418 → -0.2269, `probability_of_ruin` 0.045 → 0.06) is replaced with deterministic values.

## What was actually verified
- Determinism: two fresh runs produced byte-identical output (`cmp` → equal).
- Committed file byte-identical to a fresh run (`cmp` → equal; sha256 match).
- Focused slice: `test_capacity_normalization_all_artifacts_regression.py` (4/4) + `test_trading_costs_robustness_example.py` (6/6) → 10 passed in 115.8s.
- `test_walk_forward_benchmark_common_window.py` → 29/29 passed (all list real-split pins: WF, CPCV, OOS green).
- `QUANT_ALLOW_HELDOUT` unset; no validation weakened; no threshold/pin/fixture/CLI-default changes.

## What remains unresolved
- No automated test asserts byte-identity of the committed `trading_costs_sensitivity.json` against a fresh deterministic run, so the reproducibility claim relies on manual verification. This is the latent defect flagged in the prior handoff.

## One precise next task
Add a regression test `test_trading_costs_sensitivity_json_byte_identical_to_regeneration` in `skills/quantitative-backtesting/tests/test_trading_costs_robustness_example.py` (or a new `test_trading_costs_sensitivity_reproducibility.py`) that:
1. Runs `trading_costs_robustness_example.py --output <tmp>` with default args (seed=42 data, `MC_SEED=42`), captures the generated JSON bytes.
2. Compares byte-for-byte against the committed `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`.
3. Fails with a clear diff message naming the stale file if they differ.
4. Runs in ≤ ~120s (one regeneration).
Constraints: `QUANT_ALLOW_HELDOUT` unset; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default changes; no commits unless explicitly asked.
