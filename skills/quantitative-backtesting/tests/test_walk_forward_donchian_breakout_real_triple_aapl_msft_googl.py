#!/usr/bin/env python3
"""Walk-forward out-of-sample falsification test for Donchian breakout
(period=20 / exit_period=10, long/short) on the committed three-asset panel
(AAPL / MSFT / GOOGL).

Donchian breakout is implemented via the ``donchian_breakout`` strategy in
``strategy_builder`` (the same implementation used by
``examples/donchian_breakout_hypothesis.py``). This test evaluates the
equal-weight per-asset book via ``generate_target_weights`` with
``panel_pricing="book"`` (true per-asset book return, costs charged on the
book). It is the single-protocol base companion for the triple panel,
mirroring the RSI mean reversion, simple-momentum, and EMA crossover triple
base tests.

It exercises the registry ``donchian_breakout`` strategy directly on the panel.
The registry strategy has multi-asset panel support (``generate_signals`` for
dict / MultiIndex input and ``generate_target_weights``) to match the SMA and
EMA crossover strategies.

Evaluates the strategy across chronological walk-forward windows (train 12 /
test 12 months, stepping 12 months) on committed fixtures only, with a
pre-registered parameter grid and the Deflated Sharpe Ratio multiple-testing
correction applied to the pooled out-of-sample record.

Verdicts are falsification outcomes, never profitability claims: the raw
out-of-sample Sharpe is negative (-0.2318) and the total return is negative
(-59.17%), and the Deflated Sharpe p-value (0.9308) is far above 0.10, so the
multiple-testing-corrected criterion fails and the honest verdict is
NOT SUPPORTED. The test does not tune to force SUPPORT.

Offline, committed fixtures only; no live network.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid matching the advertised Donchian breakout setting
# (period=20, exit_period=10) from strategy_builder.py get_strategy_defaults.
# Fixed before any result is inspected; single combo so n_trials = n_periods.
PARAM_GRID = {
    "period": [20],
    "exit_period": [10],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12

DSR_PVALUE_THRESHOLD = 0.10
RAW_SHARPE_THRESHOLD = 0.0
TOTAL_RETURN_THRESHOLD = 0.0


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(params):
    return build_strategy("donchian_breakout", json.dumps(params))


def _run_walk_forward():
    return walk_forward_analysis(
        data=_build_panel(),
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
    )


def test_walk_forward_donchian_breakout_real_triple_runs():
    for name in SYMBOLS:
        assert (SRC / name).exists()

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _run_walk_forward()

    assert isinstance(result, dict)
    assert "periods" in result and "summary" in result
    summary = result["summary"]
    assert summary["n_periods"] == 4
    assert summary["periods_with_position"] == 4
    assert summary["bias_controls_engaged"] is True
    out = buffer.getvalue()
    assert "Point-in-time validation passed" in out


def test_walk_forward_donchian_breakout_real_triple_metrics_pinned():
    """Regression guard: the advertised walk-forward run on the committed
    AAPL/MSFT/GOOGL panel must reproduce the pinned out-of-sample metrics (net
    of costs) so a silent change to the backtest numbers is caught. Relative
    tolerance only, never exact equality.

    Enforces the honest falsification discipline (do not tune to force SUPPORT):
    the raw OOS Sharpe is negative (-0.2318) and the total return is negative
    (-59.17%), and the Deflated Sharpe p-value (0.9308) is far above 0.10, so
    the multiple-testing-corrected criterion fails and the verdict is
    NOT SUPPORTED.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists()

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _run_walk_forward()

    summary = result["summary"]
    assert summary["n_periods"] == 4
    assert summary["periods_with_position"] == 4
    assert summary["bias_controls_engaged"] is True

    EXPECTED = {
        "total_oos_return": -0.591656943968816,
        "oos_sharpe": -0.23184148302708876,
        "oos_volatility": 0.5066701069055208,
        "n_positive_periods": 430.0,
        "win_rate_periods": 0.4312938816449348,
    }
    REL_TOL = 1e-6
    for key, exp in EXPECTED.items():
        assert key in summary, f"missing {key}"
        got = summary[key]
        assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
            f"{key} regression: got {got}, expected {exp}"
        )

    dsr = summary.get("deflated_sharpe") or {}
    assert dsr.get("n_trials") == 4
    dsr_p = dsr.get("p_value")
    assert dsr_p is not None
    assert abs(dsr_p - 0.9308046289687173) <= REL_TOL * max(abs(0.9308046289687173), 1e-9)

    bd = summary.get("book_diagnostic") or {}
    assert bd.get("n_periods_with_book") == 863
    assert abs(bd.get("charged_turnover", 0) - 0.2316950852557673) <= 1e-6

    raw_ok = summary["oos_sharpe"] > RAW_SHARPE_THRESHOLD
    ret_ok = summary["total_oos_return"] > TOTAL_RETURN_THRESHOLD
    dsr_ok = dsr_p < DSR_PVALUE_THRESHOLD
    verdict = "SUPPORTED" if (raw_ok and ret_ok and dsr_ok) else "NOT SUPPORTED"
    assert verdict == "NOT SUPPORTED"
    assert raw_ok is False
    assert ret_ok is False
    assert dsr_ok is False

    out = buffer.getvalue()
    assert "Point-in-time validation passed" in out


if __name__ == "__main__":
    test_walk_forward_donchian_breakout_real_triple_runs()
    test_walk_forward_donchian_breakout_real_triple_metrics_pinned()
    print("OK")