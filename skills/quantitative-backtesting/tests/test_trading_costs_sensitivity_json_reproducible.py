#!/usr/bin/env python3
"""Regression guard for the committed trading-costs sensitivity JSON.

The committed ``trading_costs_sensitivity.json`` previously predated the
``MC_SEED=42`` fix and contained unseeded Monte Carlo results.  This guard
recomputes the example's Monte Carlo block from the synthetic fixture using the
configuration recorded in the committed metadata and asserts exact equality
with the committed block.  It fails if the committed file is stale, if the
seed is removed without regenerating, or if the example's Monte Carlo logic
changes without regenerating the artifact.

The expensive validation-mode sweeps are stubbed out so the guard runs in
about a second; the Monte Carlo block itself is produced by the example's own
``run_commission_slippage_sweeps`` path and is not reimplemented here.
"""

import contextlib
import io
import json
import sys
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "examples"))

import trading_costs_robustness_example as costs_example  # noqa: E402


COMMITTED_JSON = (
    SKILLS_DIR
    / "examples"
    / "example_output"
    / "trading_costs_robustness"
    / "trading_costs_sensitivity.json"
)

EXPECTED_MONTE_CARLO_LABELS = [
    "baseline",
    "commission=10bp",
    "slippage=5bp",
    "combined=15bp",
]


def _load_committed():
    with open(COMMITTED_JSON) as f:
        return json.load(f)


def _fresh_monte_carlo(meta):
    strategy_df, _benchmarks, _symbols = costs_example._make_universe()
    factory = lambda params: costs_example.build_strategy("sma_crossover", json.dumps(params))
    original_mode_metrics = costs_example._mode_oos_metrics
    costs_example._mode_oos_metrics = lambda *args, **kwargs: (None, None)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = costs_example.run_commission_slippage_sweeps(
                strategy_df,
                factory,
                impact_model=meta["impact_model"],
                impact_coefficient=meta["impact_coefficient"],
                regime_impact_coefficients=meta["regime_impact_coefficients"],
            )
    finally:
        costs_example._mode_oos_metrics = original_mode_metrics
    return result["monte_carlo"]


def test_committed_trading_costs_monte_carlo_matches_seeded_recomputation():
    committed = _load_committed()
    meta = committed["metadata"]
    recorded = committed["commission_slippage_sweeps"]["monte_carlo"]

    assert len(recorded) == 4
    assert [row["label"] for row in recorded] == EXPECTED_MONTE_CARLO_LABELS
    assert all(row["mean_sharpe"] is not None for row in recorded)
    assert all(row["mean_total_return"] is not None for row in recorded)
    assert all(row["probability_of_ruin"] is not None for row in recorded)

    fresh = _fresh_monte_carlo(meta)
    assert fresh == recorded, (
        "committed trading_costs_sensitivity.json Monte Carlo block does not "
        "match a fresh seeded recomputation with the recorded metadata"
    )


def test_committed_metadata_matches_example_cli_defaults():
    committed = _load_committed()
    meta = committed["metadata"]
    saved_argv = sys.argv
    try:
        sys.argv = ["trading_costs_robustness_example.py"]
        args = costs_example.parse_args()
    finally:
        sys.argv = saved_argv

    assert meta["impact_model"] == args.impact_model
    assert meta["impact_coefficient"] == args.impact_coefficient
    assert meta["regime_aware"] == args.regime_aware


TEST_REGISTRY = [
    (
        "test_committed_trading_costs_monte_carlo_matches_seeded_recomputation",
        test_committed_trading_costs_monte_carlo_matches_seeded_recomputation,
    ),
    (
        "test_committed_metadata_matches_example_cli_defaults",
        test_committed_metadata_matches_example_cli_defaults,
    ),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())