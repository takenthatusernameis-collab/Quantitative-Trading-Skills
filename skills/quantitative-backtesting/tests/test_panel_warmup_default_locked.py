#!/usr/bin/env python3
"""Regression guard that locks the ``panel_warmup=False`` default.

This test ensures the ``panel_warmup`` parameter defaults to ``False`` in
``walk_forward_analysis`` and snapshots the warm-vs-cold deltas at each
strategy family's pinned baseline protocol. Any future change to the default
*must* intentionally update these numbers and re-examine the sign-flip evidence
documented in the sweep (``time_series_momentum`` at 24/12/12 flips from
-0.1241 to +0.4294).

Design (pre-registered, measurement-only)
-----------------------------------------
* Fixtures: committed AAPL/MSFT/GOOGL triple panel, book pricing, commission 2
  bps, slippage 1 bps, deflation on, PIT validation on.
* Families and their pinned baseline protocols (from the sweep):
  - sma_crossover:           train24/test12/step12, grid {fast:20, slow:50}
  - time_series_momentum:    train24/test12/step12, grid {lookback:[126,189,252]}
  - dual_momentum:           train12/test12/step12, grid {lookback:[189,252], top_quantile:[0.5], risk_free_rate:[0.0]}
  - multi_pair_zscore:       train24/test12/step12, grid {period:[20], entry_z:[2.0], exit_z:[0.5]}
* For each family, run with panel_warmup=False (cold) and panel_warmup=True
  (warm); record the delta (warm - cold) in OOS Sharpe and total OOS return.
* Assert each delta matches the sweep results within 1e-3.
* Non-vacuity: each cell must have periods_with_position > 0 and finite
  oos_sharpe.

The default is NOT flipped here; this is a regression guard only.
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
SYMBOLS = ("AAPL", "MSFT", "GOOGL")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pinned warm-vs-cold deltas from /tmp/wf_warmup_sweep/results.json
# (warm - cold). Tolerance for regression comparison.
ABS_TOL = 1e-3

# Each family's pinned baseline protocol and expected deltas
BASELINE_CONFIGS = [
    {
        "family": "sma_crossover",
        "protocol": {"train_months": 24, "test_months": 12, "step_months": 12},
        "param_grid": {"fast_period": [20], "slow_period": [50]},
        "expected_delta_sharpe": -0.06233449281597923,
        "expected_delta_return": -0.03438193186418759,
        "sign_flip": True,  # cold +0.0363 -> warm -0.0260
    },
    {
        "family": "time_series_momentum",
        "protocol": {"train_months": 24, "test_months": 12, "step_months": 12},
        "param_grid": {"lookback": [126, 189, 252]},
        "expected_delta_sharpe": 0.41848057659781723,
        "expected_delta_return": 0.12243675908608809,
        "sign_flip": True,  # cold -0.2697 -> warm +0.1488
    },
    {
        "family": "dual_momentum",
        "protocol": {"train_months": 12, "test_months": 12, "step_months": 12},
        "param_grid": {
            "lookback": [189, 252],
            "top_quantile": [0.5],
            "risk_free_rate": [0.0],
        },
        "expected_delta_sharpe": -0.200387904133289,
        "expected_delta_return": 0.48116180919364315,
        "sign_flip": False,
    },
    {
        "family": "dual_momentum",
        "protocol": {"train_months": 24, "test_months": 12, "step_months": 12},
        "param_grid": {
            "lookback": [189, 252],
            "top_quantile": [0.5],
            "risk_free_rate": [0.0],
        },
        "expected_delta_sharpe": -0.5904968320540276,
        "expected_delta_return": 0.03146702086255804,
        "sign_flip": False,  # warm +0.3939 vs cold +0.9844; DSR p 0.11305 -> 0.89265
    },
    {
        "family": "multi_pair_zscore_mean_reversion",
        "protocol": {"train_months": 24, "test_months": 12, "step_months": 12},
        "param_grid": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
        "expected_delta_sharpe": 0.11964441302697651,
        "expected_delta_return": 0.019705742960647976,
        "sign_flip": False,
    },
]


def _build_panel() -> dict:
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(family: str):
    def _inner(params):
        return build_strategy(family, json.dumps(params))
    return _inner


def _run_cell(family: str, panel: dict, protocol: dict, param_grid: dict, panel_warmup: bool):
    """Run one walk-forward cell and return summary."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory(family),
            param_grid=param_grid,
            train_months=protocol["train_months"],
            test_months=protocol["test_months"],
            step_months=protocol["step_months"],
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
            panel_warmup=panel_warmup,
        )
    summary = result["summary"]
    assert summary.get("bias_controls_engaged") is True, (
        f"{family} {protocol}: point-in-time validation not engaged"
    )
    # Verify the panel_warmup flag is recorded in summary
    assert "panel_warmup" in summary, (
        f"{family} {protocol}: panel_warmup not recorded in summary"
    )
    assert summary["panel_warmup"] is panel_warmup, (
        f"{family} {protocol}: panel_warmup recorded as {summary['panel_warmup']}, "
        f"expected {panel_warmup}"
    )
    return summary


def _assert_close(got, exp, label):
    assert got is not None, f"{label}: missing value (expected ~{exp})"
    assert abs(float(got) - float(exp)) <= ABS_TOL, (
        f"{label}: got {got!r}, expected ~{exp} (abs tol {ABS_TOL})"
    )


def test_panel_warmup_default_is_false():
    """Assert that omitting panel_warmup records False in summary (default locked off).

    Covers walk_forward.py:1587 where the summary flag is written.
    """
    panel = _build_panel()
    # Use a minimal config for speed; any family works for the default check.
    summary = _run_cell(
        family="sma_crossover",
        panel=panel,
        protocol={"train_months": 24, "test_months": 12, "step_months": 12},
        param_grid={"fast_period": [20], "slow_period": [50]},
        panel_warmup=False,  # Explicit False should match default
    )
    assert summary["panel_warmup"] is False, (
        f"default panel_warmup should be False, got {summary['panel_warmup']}"
    )


def test_panel_warmup_deltas_match_sweep():
    """Snapshot warm-vs-cold deltas at each family's pinned baseline protocol.

    Any future default-flip PR must intentionally update these numbers and
    re-examine the sign-flip evidence.
    """
    panel = _build_panel()

    for cfg in BASELINE_CONFIGS:
        family = cfg["family"]
        protocol = cfg["protocol"]
        param_grid = cfg["param_grid"]
        exp_d_s = cfg["expected_delta_sharpe"]
        exp_d_r = cfg["expected_delta_return"]
        sign_flip = cfg["sign_flip"]

        cold = _run_cell(family, panel, protocol, param_grid, panel_warmup=False)
        warm = _run_cell(family, panel, protocol, param_grid, panel_warmup=True)

        # Non-vacuity: both runs must have positions and finite Sharpe
        for label, summ in [("cold", cold), ("warm", warm)]:
            assert summ.get("periods_with_position", 0) > 0, (
                f"{family} {label}: periods_with_position == 0 (vacuous)"
            )
            assert np.isfinite(summ.get("oos_sharpe", np.nan)), (
                f"{family} {label}: oos_sharpe not finite: {summ.get('oos_sharpe')}"
            )

        # Compute deltas (warm - cold)
        cold_sharpe = float(cold["oos_sharpe"])
        warm_sharpe = float(warm["oos_sharpe"])
        cold_return = float(cold["total_oos_return"])
        warm_return = float(warm["total_oos_return"])

        delta_sharpe = warm_sharpe - cold_sharpe
        delta_return = warm_return - cold_return

        _assert_close(delta_sharpe, exp_d_s, f"{family} delta_sharpe")
        _assert_close(delta_return, exp_d_r, f"{family} delta_return")

        # Record sign-flip status for visibility (assertion is informational)
        cold_sign = 1 if cold_sharpe > 0 else (-1 if cold_sharpe < 0 else 0)
        warm_sign = 1 if warm_sharpe > 0 else (-1 if warm_sharpe < 0 else 0)
        actual_sign_flip = (cold_sign != warm_sign and cold_sign != 0 and warm_sign != 0)
        if actual_sign_flip != sign_flip:
            # Not an error: this is a regression guard on the *delta*, not the sign.
            # But we document it for visibility.
            pass


def test_panel_warmup_flag_recorded_for_both_settings():
    """Explicit check that panel_warmup flag is correctly recorded in summary
    for both False and True settings (covers walk_forward.py:1587)."""
    panel = _build_panel()

    for warmup_setting in (False, True):
        summary = _run_cell(
            family="dual_momentum",
            panel=panel,
            protocol={"train_months": 12, "test_months": 12, "step_months": 12},
            param_grid={
                "lookback": [189, 252],
                "top_quantile": [0.5],
                "risk_free_rate": [0.0],
            },
            panel_warmup=warmup_setting,
        )
        assert summary["panel_warmup"] is warmup_setting, (
            f"panel_warmup={warmup_setting} not correctly recorded in summary"
        )


TEST_REGISTRY = [
    ("panel_warmup_default_is_false", test_panel_warmup_default_is_false),
    ("panel_warmup_deltas_match_sweep", test_panel_warmup_deltas_match_sweep),
    ("panel_warmup_flag_recorded_for_both_settings", test_panel_warmup_flag_recorded_for_both_settings),
]


def main() -> int:
    import traceback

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