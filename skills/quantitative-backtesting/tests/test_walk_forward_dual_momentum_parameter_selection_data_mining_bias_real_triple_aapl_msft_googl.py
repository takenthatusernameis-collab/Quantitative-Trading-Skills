#!/usr/bin/env python3
"""Walk-forward parameter-selection (data-mining) bias on the committed triple
panel (AAPL / MSFT / GOOGL), using dual momentum.

Compares out-of-sample performance of two walk-forward runs on the same data:

  (a) fixed lookback = 189 (single configuration, no in-sample selection)
  (b) grid lookback in {189, 252, 280} with in-sample per-window selection and
      the Deflated Sharpe Ratio multiple-testing correction
      (n_trials aggregated across windows)

Both runs hold the pre-registered ``top_quantile = 0.5`` and
``risk_free_rate = 0.0`` and price per long-and-short ``book`` so the portfolio
takes a genuine directional net position. The grid is the lookback axis of the
pre-registered ``PARAM_SENSITIVITY_GRID`` pinned in
``test_dual_momentum_param_sensitivity_real_triple`` (lookbacks 189 / 252 / 280);
the fixed lookback 189 is the shortest member of that grid. ``top_quantile`` is
held fixed because the committed param-sensitivity sweep shows it does not change
dual-momentum OOS metrics on this panel, so lookback is the parameter the family
is actually sensitive to.

In-sample selection picks the lookback that looked best on train, so the raw
(undeflated) out-of-sample Sharpe of (b) is the data-mining-biased estimate.
Data-mining bias = grid OOS Sharpe minus fixed OOS Sharpe.

Honest finding (committed fixtures, offline): in-sample selection is *stable* on
this panel -- every walk-forward window picks lookback 189 -- so the grid's raw
OOS Sharpe equals the fixed-189 OOS Sharpe and the measured selection bias is
0.0. Selection does not inflate OOS here, but the Deflated Sharpe p-value still
exceeds 0.10 (p ~ 0.113 >= 0.10), so the verdict remains NOT SUPPORTED. No
profitability or performance claim is made; the study quantifies selection
inflation only and regression-guards that deflation keeps the verdict honest.

The grid is pre-registered (fixed before any result is inspected).

Offline, committed fixtures only (AAPL/MSFT/GOOGL); no live network.
"""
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
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
DSR_PVALUE_THRESHOLD = 0.10

# Pre-registered dual-momentum parameters (top-quantile 0.5, risk-free 0.0) held
# fixed; only the lookback is swept, matching the param-sensitivity study.
TOP_QUANTILE = 0.5
RISK_FREE_RATE = 0.0

FIXED_LOOKBACK = 189
GRID_LOOKBACKS = [189, 252, 280]

FIXED_GRID = {
    "lookback": [FIXED_LOOKBACK],
    "top_quantile": [TOP_QUANTILE],
    "risk_free_rate": [RISK_FREE_RATE],
}
PARAM_GRID = {
    "lookback": GRID_LOOKBACKS,
    "top_quantile": [TOP_QUANTILE],
    "risk_free_rate": [RISK_FREE_RATE],
}


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(params):
    return build_strategy("dual_momentum", json.dumps(params))


def _run(param_grid):
    return walk_forward_analysis(
        data=_build_panel(),
        strategy_factory=_factory,
        param_grid=param_grid,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )


def _summary(result):
    assert isinstance(result, dict)
    assert "periods" in result and "summary" in result
    return result["summary"]


def test_parameter_selection_runs_and_passes_pit_on_triple_panel():
    for name in SYMBOLS:
        assert (SRC / name).exists()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        fixed = _run(FIXED_GRID)
        grid = _run(PARAM_GRID)
    out = buffer.getvalue()
    for label, res in (("fixed", fixed), ("grid", grid)):
        summary = _summary(res)
        assert summary["n_periods"] == 3, label
        assert summary["bias_controls_engaged"] is True, label
        assert "Point-in-time validation passed" in out, label
    assert out.count("Point-in-time validation passed") == 2, out


def test_data_mining_bias_quantified_and_deflation_keeps_not_supported():
    for name in SYMBOLS:
        assert (SRC / name).exists()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        fixed = _run(FIXED_GRID)
        grid = _run(PARAM_GRID)
    fs, gs = _summary(fixed), _summary(grid)

    fixed_oos_sharpe = fs.get("oos_sharpe")
    grid_oos_sharpe = gs.get("oos_sharpe")
    assert fixed_oos_sharpe is not None and grid_oos_sharpe is not None

    f_dsr = fs.get("deflated_sharpe") or {}
    g_dsr = gs.get("deflated_sharpe") or {}
    f_n = f_dsr.get("n_trials")
    g_n = g_dsr.get("n_trials")
    f_p = f_dsr.get("p_value")
    g_p = g_dsr.get("p_value")
    assert f_n is not None and g_n is not None
    assert g_n >= f_n, (f_n, g_n)

    # Data-mining bias = change in raw OOS Sharpe from in-sample selection.
    selection_bias = grid_oos_sharpe - fixed_oos_sharpe
    print(
        "[data-mining bias] fixed lookback=189 oos_sharpe="
        f"{fixed_oos_sharpe:+.6f} total_return={float(fs.get('total_oos_return') or 0.0):+.6f} "
        f"grid lookbacks={GRID_LOOKBACKS} oos_sharpe={grid_oos_sharpe:+.6f} "
        f"total_return={float(gs.get('total_oos_return') or 0.0):+.6f} "
        f"selection_bias={selection_bias:+.6f} "
        f"fixed_n_trials={f_n} fixed_p={f_p} grid_n_trials={g_n} grid_p={g_p}"
    )

    # Honest reporting: deflation must keep the multiplicity-corrected grid
    # record NOT SUPPORTED regardless of the raw (selection-biased) OOS Sharpe.
    assert g_p is not None
    assert float(g_p) >= DSR_PVALUE_THRESHOLD, (
        f"grid deflated Sharpe p-value {g_p} below threshold; "
        "selection bias survived deflation"
    )


if __name__ == "__main__":
    test_parameter_selection_runs_and_passes_pit_on_triple_panel()
    test_data_mining_bias_quantified_and_deflation_keeps_not_supported()
    print("OK")