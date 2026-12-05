#!/usr/bin/env python3
"""Negative control / sensitivity check for the walk-forward determinism guard.

The determinism guard in
``test_walk_forward_end_to_end_determinism_real_triple_aapl_msft_googl.py``
asserts that two identical runs of ``walk_forward_analysis`` (time-series
momentum family, train12/test12/step12, ``family_seed=12345``) produce
bit-identical results. A guard that only checks "identical inputs -> identical
outputs" can trivially pass if the engine silently ignores its seed (an unseeded
RNG, or a seed that is never consumed). This test proves the guard is
*sensitive*:

* two runs with ``family_seed=999`` are still bit-identical (determinism holds
  for a different seed);
* the ``family_seed=999`` summary differs from the ``family_seed=12345``
  summary (changing the seed changes the result, so the seeded family bootstrap
  / Romano-Wolf RNG genuinely affects the published OOS number).

So a regression that makes the engine seed-insensitive would fail this
sensitivity check even while the determinism guard stays green. Non-vacuity
assertions on both runs guarantee the difference is not a degenerate
empty-run artifact.

No profitability or capacity claim is made: this is a reproducibility guard,
and the committed fixtures are placeholders (see PROVENANCE.json). Offline,
committed fixtures only; no live network. Direct ``python3`` runnable (pytest is
not required).
"""

import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid identical to the determinism slice under test (fixed
# before any result is inspected). Two lookback values so the grid-search /
# trial-Sharpe path is exercised; long-only so the book is non-degenerate on
# the triple panel.
PARAM_GRID = {
    "lookback": [63, 126],
    "allow_short": [False],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12

FAMILY_N_BOOTSTRAP = 200

# Baseline seed pinned by the determinism guard, and the sensitivity seed used
# to prove the guard detects real change. Do not repin either; they are the
# comparison pair, not published results.
BASELINE_SEED = 12345
SENSITIVITY_SEED = 999


def _build_panel() -> dict:
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _family_returns(index: pd.Index) -> pd.DataFrame:
    """A deterministic (T, K) family matrix on the panel dates.

    Seeded independently of the engine's ``family_seed`` so the matrix itself
    is fixed input, not part of the randomness under test.
    """
    rng = np.random.default_rng(7)
    n = len(index)
    return pd.DataFrame(
        {
            "strong_momentum": rng.normal(0.004, 0.01, n),
            "flat_signal": rng.normal(0.0, 0.01, n),
            "negative_signal": rng.normal(-0.004, 0.01, n),
        },
        index=index,
    )


def _factory(params):
    return build_strategy("time_series_momentum", json.dumps(params))


def _run(panel, family, family_seed):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
            family_returns=family,
            family_stepdown=True,
            family_seed=family_seed,
            family_n_bootstrap=FAMILY_N_BOOTSTRAP,
        )


def _canon(obj) -> str:
    """Canonical, order-independent serialization for exact comparison."""
    return json.dumps(obj, sort_keys=True, default=str)


def _assert_non_vacuous(result, label: str):
    summary = result["summary"]
    assert summary.get("periods_with_position") and summary["periods_with_position"] > 0, (
        f"silent-vacuous panel run ({label}): periods_with_position="
        f"{summary.get('periods_with_position')}"
    )
    assert len(result["periods"]) > 1, f"need more than one OOS period ({label})"
    assert np.isfinite(summary["oos_sharpe"]), (
        f"oos_sharpe must be finite ({label}), got {summary.get('oos_sharpe')}"
    )
    rc = summary.get("family_reality_check")
    assert isinstance(rc, dict) and 0.0 <= rc.get("p_value", -1.0) <= 1.0, (
        f"family_reality_check must be recorded with a p-value in [0, 1] ({label}), got {rc}"
    )
    assert summary.get("family_stepdown") is not None, (
        f"family_stepdown must be recorded when family_stepdown=True ({label})"
    )


def test_determinism_holds_for_sensitivity_seed_999():
    """Two identical runs with family_seed=999 must be bit-identical.

    Confirms determinism is not an artifact of seed 12345: the engine is still
    reproducible under a different seed, so a later determinism regression is
    not masked by a seed-specific code path.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    panel = _build_panel()
    family = _family_returns(panel["AAPL"].index)

    first = _run(panel, family, SENSITIVITY_SEED)
    second = _run(panel, family, SENSITIVITY_SEED)

    assert _canon(first["summary"]) == _canon(second["summary"]), (
        "walk_forward_analysis summary is not deterministic under family_seed=999"
    )
    first_periods = [_canon(p.get("test_returns")) for p in first["periods"]]
    second_periods = [_canon(p.get("test_returns")) for p in second["periods"]]
    assert first_periods == second_periods, (
        "per-period test_returns are not deterministic under family_seed=999"
    )
    a = np.asarray(first["oos_returns"], dtype=float)
    b = np.asarray(second["oos_returns"], dtype=float)
    assert np.array_equal(a, b, equal_nan=True), (
        "oos_returns are not deterministic under family_seed=999"
    )


def test_seed_change_alters_summary_sensitivity():
    """family_seed=999 must produce a different summary than family_seed=12345.

    This is the negative control: if the engine ignored its seed, the two
    summaries would be identical and this test fails, exposing that the
    determinism guard could pass trivially. Both runs must be non-vacuous so the
    difference reflects real pipeline output, not an empty-run artifact.
    """
    panel = _build_panel()
    family = _family_returns(panel["AAPL"].index)

    baseline = _run(panel, family, BASELINE_SEED)
    sensitivity = _run(panel, family, SENSITIVITY_SEED)

    _assert_non_vacuous(baseline, "seed=12345 baseline")
    _assert_non_vacuous(sensitivity, "seed=999 sensitivity")

    assert _canon(baseline["summary"]) != _canon(sensitivity["summary"]), (
        "walk_forward_analysis summary is insensitive to family_seed: "
        "seed=12345 and seed=999 produced identical summaries, so the "
        "determinism guard could pass trivially"
    )


TEST_REGISTRY = [
    (
        "test_determinism_holds_for_sensitivity_seed_999",
        test_determinism_holds_for_sensitivity_seed_999,
    ),
    (
        "test_seed_change_alters_summary_sensitivity",
        test_seed_change_alters_summary_sensitivity,
    ),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL  {name}: {exc}")
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
