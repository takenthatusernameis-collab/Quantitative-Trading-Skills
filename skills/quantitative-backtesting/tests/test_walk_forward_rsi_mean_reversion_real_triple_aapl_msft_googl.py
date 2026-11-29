#!/usr/bin/env python3
"""Walk-forward out-of-sample falsification test for RSI mean reversion on the
committed three-asset panel (AAPL / MSFT / GOOGL).

RSI mean reversion supports multi-asset panel data via a per-asset target book
(generate_target_weights) priced with panel_pricing="book" (true per-asset book
return, costs charged on the book). This extends the base walk-forward coverage
from the single-asset AAPL guard and the AAPL/GOOGL pair panel to the committed
triple panel, so the triple-panel base family (SMA crossover, cross-sectional
momentum, time-series momentum, z-score, dual momentum) is complete for RSI mean
reversion as well. It is the single-protocol base companion to the
protocol-sensitivity study
(``test_walk_forward_rsi_mean_reversion_protocol_sensitivity_real_triple_aapl_msft_googl.py``),
which varies the train/test window lengths; this test pins the advertised
12/12/12 protocol.

Evaluates the strategy across chronological walk-forward windows (train 12 /
test 12 months, stepping 12 months) on committed fixtures only, with a
pre-registered parameter grid and the Deflated Sharpe Ratio multiple-testing
correction applied to the pooled out-of-sample record.

Verdicts are falsification outcomes, never profitability claims: metrics are
pinned (net of costs) and the honest verdict is NOT SUPPORTED. The raw OOS
Sharpe is positive (+0.1489) but total return is negative (-7.91%) and the
Deflated Sharpe p-value (0.6445) is far above 0.10, so the multiple-testing
corrected criterion fails. The test does not tune to force SUPPORT.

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

# Pre-registered narrow grid at the advertised RSI mean reversion settings
# (period=14, oversold=30, overbought=70, neutral=50). Fixed before any
# result is inspected; small enough to stay fast in CI.
PARAM_GRID = {
    "period": [14],
    "oversold": [30],
    "overbought": [70],
    "neutral": [50],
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
    return build_strategy("rsi_mean_reversion", json.dumps(params))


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


def test_walk_forward_rsi_mean_reversion_real_triple_runs():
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


def test_walk_forward_rsi_mean_reversion_real_triple_metrics_pinned():
    """Regression guard: the advertised walk-forward run on the committed
    AAPL/MSFT/GOOGL panel must reproduce the pinned out-of-sample metrics (net
    of costs) so a silent change to the backtest numbers is caught. Relative
    tolerance only, never exact equality.

    Enforces the honest falsification discipline (do not tune to force SUPPORT):
    the raw OOS Sharpe is positive (+0.1489) but total return is negative
    (-7.91%), and the Deflated Sharpe p-value (0.6445) is far above 0.10, so
    the multiple-testing-corrected criterion fails and the verdict is NOT
    SUPPORTED.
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
        "total_oos_return": -0.07910283243297545,
        "oos_sharpe": 0.14885471352891366,
        "oos_volatility": 0.4690659331720153,
        "n_positive_periods": 433.0,
        "win_rate_periods": 0.43430290872617855,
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
    assert abs(dsr_p - 0.6444623739365354) <= REL_TOL * max(abs(0.6444623739365354), 1e-9)

    bd = summary.get("book_diagnostic") or {}
    assert bd.get("n_periods_with_book") == 856
    assert abs(bd.get("charged_turnover", 0) - 0.21263791374122368) <= 1e-6

    raw_ok = summary["oos_sharpe"] > RAW_SHARPE_THRESHOLD
    ret_ok = summary["total_oos_return"] > TOTAL_RETURN_THRESHOLD
    dsr_ok = dsr_p < DSR_PVALUE_THRESHOLD
    verdict = "SUPPORTED" if (raw_ok and ret_ok and dsr_ok) else "NOT SUPPORTED"
    assert verdict == "NOT SUPPORTED"
    assert raw_ok is True
    assert ret_ok is False
    assert dsr_ok is False

    out = buffer.getvalue()
    assert "Point-in-time validation passed" in out


if __name__ == "__main__":
    test_walk_forward_rsi_mean_reversion_real_triple_runs()
    test_walk_forward_rsi_mean_reversion_real_triple_metrics_pinned()
    print("OK")