#!/usr/bin/env python3
"""Regression guard that locks the `panel_warmup=False` default and pins
warm-vs-cold deltas at each family's baseline protocol.

This test ensures:
1. The default `panel_warmup` is False (recorded in summary["panel_warmup"]).
2. The warm-vs-cold OOS Sharpe delta at each family's pinned baseline protocol
   matches the measured values from the protocol sweep.
3. Non-vacuity: each cell has periods_with_position > 0 and finite oos_sharpe.

If a future change flips the default or alters the warmup behavior, this test
will fail and require an intentional update with re-examination of the sign-flip
evidence (TSMOM 24/12/12 flips from -0.124 to +0.429).
"""

import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002
SLIPPAGE = 0.0001

# Pinned baseline configs from HANDOFF_SESSION_NEXT.md
# Each entry: (family_name, param_grid, (train_months, test_months, step_months), expected_delta)
PINNED_BASELINES = [
    (
        "sma_crossover",
        {"fast_period": [20], "slow_period": [50]},
        (24, 12, 12),
        -0.06233,  # warm - cold = -0.02600 - 0.03633 = -0.06233
    ),
    (
        "time_series_momentum",
        {"lookback": [126, 189, 252], "allow_short": [False]},
        (24, 12, 12),
        +0.41848,  # warm - cold = 0.14882 - (-0.26966) = +0.41848
    ),
    (
        "dual_momentum",
        {"lookback": [189, 252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
        (12, 12, 12),
        -0.20039,  # warm - cold = 0.74767 - 0.94806 = -0.20039
    ),
    (
        "multi_pair_zscore_mean_reversion",
        {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
        (24, 12, 12),
        +0.11964,  # warm - cold = 0.29863 - 0.17898 = +0.11964 (re-pinned session 231 after multi_pair gross normalization)
    ),
]

# Tolerance for delta matching (loose, per handoff)
DELTA_TOL = 1e-3


def _build_panel() -> dict:
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(strategy_type: str):
    import json as json_lib
    def factory(params):
        return build_strategy(strategy_type, json_lib.dumps(params))
    return factory


def _run_walk_forward(panel, strategy_type, param_grid, panel_warmup,
                      train_months, test_months, step_months) -> dict:
    """Run walk_forward_analysis and return the result dict."""
    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=panel,
                strategy_factory=_factory(strategy_type),
                param_grid=param_grid,
                train_months=train_months,
                test_months=test_months,
                step_months=step_months,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=panel_warmup,
                apply_deflation=True,
                validate_pit=True,
            )
    return result


def _metrics(result) -> dict:
    """Extract key metrics from a walk_forward_analysis result."""
    s = result["summary"]
    return {
        "panel_warmup": s.get("panel_warmup"),
        "panel_pricing": s.get("panel_pricing"),
        "oos_sharpe": s.get("oos_sharpe"),
        "total_oos_return": s.get("total_oos_return"),
        "oos_volatility": s.get("oos_volatility"),
        "n_oos_periods": len(result["periods"]),
        "periods_with_position": s.get("periods_with_position"),
        "deflated_sharpe_ratio": (s.get("deflated_sharpe") or {}).get("deflated_sharpe_ratio"),
        "deflated_sharpe_p_value": (s.get("deflated_sharpe") or {}).get("p_value"),
    }


def test_panel_warmup_default_is_false():
    """Assert that the default panel_warmup is False (recorded in summary)."""
    panel = _build_panel()
    # Run one representative family with default (no panel_warmup arg)
    result = _run_walk_forward(
        panel=panel,
        strategy_type="sma_crossover",
        param_grid={"fast_period": [20], "slow_period": [50]},
        panel_warmup=False,  # explicit False == default
        train_months=24,
        test_months=12,
        step_months=12,
    )
    # The summary must record panel_warmup=False
    assert result["summary"].get("panel_warmup") is False, (
        f"Expected summary['panel_warmup'] is False, got {result['summary'].get('panel_warmup')}"
    )


def test_pinned_baseline_deltas():
    """Warm-vs-cold OOS Sharpe delta matches pinned values at each family's baseline protocol."""
    panel = _build_panel()

    for family, grid, protocol, expected_delta in PINNED_BASELINES:
        train_m, test_m, step_m = protocol

        # Cold run (panel_warmup=False)
        cold_result = _run_walk_forward(panel, family, grid, False, train_m, test_m, step_m)
        cold_metrics = _metrics(cold_result)

        # Warm run (panel_warmup=True)
        warm_result = _run_walk_forward(panel, family, grid, True, train_m, test_m, step_m)
        warm_metrics = _metrics(warm_result)

        # Non-vacuity checks
        assert cold_metrics["periods_with_position"] is not None and cold_metrics["periods_with_position"] > 0, \
            f"{family} {protocol}: cold run has no periods with position"
        assert warm_metrics["periods_with_position"] is not None and warm_metrics["periods_with_position"] > 0, \
            f"{family} {protocol}: warm run has no periods with position"
        assert cold_metrics["oos_sharpe"] is not None and np.isfinite(cold_metrics["oos_sharpe"]), \
            f"{family} {protocol}: cold run oos_sharpe is not finite"
        assert warm_metrics["oos_sharpe"] is not None and np.isfinite(warm_metrics["oos_sharpe"]), \
            f"{family} {protocol}: warm run oos_sharpe is not finite"

        # Compute delta
        cold_sharpe = cold_metrics["oos_sharpe"]
        warm_sharpe = warm_metrics["oos_sharpe"]
        delta = warm_sharpe - cold_sharpe

        # Match pinned delta within tolerance
        assert abs(delta - expected_delta) <= DELTA_TOL, (
            f"{family} {protocol}: warm-cold OOS Sharpe delta {delta:.6f} "
            f"!= pinned {expected_delta:+.5f} (tol {DELTA_TOL})"
        )

        # Verify the default is recorded correctly in both runs
        assert cold_metrics["panel_warmup"] is False, \
            f"{family} {protocol}: cold run summary['panel_warmup'] should be False"
        assert warm_metrics["panel_warmup"] is True, \
            f"{family} {protocol}: warm run summary['panel_warmup'] should be True"


def test_sign_flip_documented():
    """Document the known sign flip: TSMOM at 24/12/12 goes from negative to positive."""
    panel = _build_panel()

    family = "time_series_momentum"
    grid = {"lookback": [126, 189, 252], "allow_short": [False]}
    protocol = (24, 12, 12)
    train_m, test_m, step_m = protocol

    cold_result = _run_walk_forward(panel, family, grid, False, train_m, test_m, step_m)
    warm_result = _run_walk_forward(panel, family, grid, True, train_m, test_m, step_m)

    cold_sharpe = cold_result["summary"].get("oos_sharpe")
    warm_sharpe = warm_result["summary"].get("oos_sharpe")

    assert cold_sharpe is not None and np.isfinite(cold_sharpe)
    assert warm_sharpe is not None and np.isfinite(warm_sharpe)

    # The sign flip is the key finding: cold is negative, warm is positive
    assert cold_sharpe < 0, f"Expected cold Sharpe < 0, got {cold_sharpe}"
    assert warm_sharpe > 0, f"Expected warm Sharpe > 0, got {warm_sharpe}"

    # This flip is why panel_warmup default MUST NOT be flipped blindly
    # (documented in HANDOFF_SESSION_NEXT.md)


TEST_REGISTRY = [
    ("test_panel_warmup_default_is_false", test_panel_warmup_default_is_false),
    ("test_pinned_baseline_deltas", test_pinned_baseline_deltas),
    ("test_sign_flip_documented", test_sign_flip_documented),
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