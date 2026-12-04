#!/usr/bin/env python3
"""Walk-forward parameter-selection (data-mining) bias for z-score mean reversion
on committed AAPL fixture."""
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
DSR_PVALUE_THRESHOLD = 0.10

FIXED_GRID = {"period": [20], "entry_z": [2.0], "exit_z": [0.5]}
PARAM_GRID = {"period": [20, 15], "entry_z": [2.0, 1.5, 2.5], "exit_z": [0.5, 0.3, 0.7]}


def _build_data():
    df = pd.read_csv(SRC / "AAPL.csv")
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _factory(params):
    return build_strategy("zscore_mean_reversion", json.dumps(params))


def _run(param_grid):
    return walk_forward_analysis(
        data=_build_data(),
        strategy_factory=_factory,
        param_grid=param_grid,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        apply_deflation=True,
        validate_pit=True,
    )


def _summary(result):
    return result["summary"]


def test_parameter_selection_runs_and_passes_pit():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        fixed = _run(FIXED_GRID)
        grid = _run(PARAM_GRID)
    out = buffer.getvalue()
    for label, res in (("fixed", fixed), ("grid", grid)):
        s = _summary(res)
        assert s["bias_controls_engaged"] is True, label
    assert out.count("Point-in-time validation passed") == 2, out


def test_data_mining_bias_quantified_and_deflation_keeps_not_supported():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        fixed = _run(FIXED_GRID)
        grid = _run(PARAM_GRID)
    fs, gs = _summary(fixed), _summary(grid)
    fixed_oos = fs.get("oos_sharpe")
    grid_oos = gs.get("oos_sharpe")
    assert fixed_oos is not None and grid_oos is not None
    f_dsr = fs.get("deflated_sharpe") or {}
    g_dsr = gs.get("deflated_sharpe") or {}
    f_n = f_dsr.get("n_trials")
    g_n = g_dsr.get("n_trials")
    f_p = f_dsr.get("p_value")
    g_p = g_dsr.get("p_value")
    assert g_n >= f_n
    selection_bias = grid_oos - fixed_oos
    print(f"[data-mining bias] fixed oos_sharpe={fixed_oos:+.6f} grid oos_sharpe={grid_oos:+.6f} selection_bias={selection_bias:+.6f} fixed_p={f_p} grid_p={g_p}")
    assert g_p is not None
    assert float(g_p) >= DSR_PVALUE_THRESHOLD


if __name__ == "__main__":
    test_parameter_selection_runs_and_passes_pit()
    test_data_mining_bias_quantified_and_deflation_keeps_not_supported()
    print("OK")
