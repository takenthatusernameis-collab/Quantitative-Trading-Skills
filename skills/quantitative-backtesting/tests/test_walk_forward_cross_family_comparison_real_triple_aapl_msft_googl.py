#!/usr/bin/env python3
"""Cross-family walk-forward comparison on the committed triple panel
(AAPL / MSFT / GOOGL).

Evaluates each of the four signal families at their pinned panel protocol
using the walk-forward harness with panel_pricing="book" and
panel_warmup=False. Asserts non-vacuity (periods_with_position > 0,
finite oos_sharpe) and records OOS Sharpe / total return in a JSON
artifact. Mirrors the falsification style of
test_walk_forward_time_series_momentum_real_triple_aapl_msft_googl.py.

The four families and their pinned panel protocols (train/test/step months):
- time_series_momentum:    (24, 12, 12) with lookback grid [126, 189, 252]
- volatility_targeting:    (24, 12, 12) with target_vol=0.15, lookback=63
- rsi_mean_reversion:      (12, 12, 12) with period=14, oversold=30, overbought=70, neutral=50
- sma_crossover:           (24, 12, 12) with fast_period [20,30], slow_period [50,80]

All runs use commission=2 bps, slippage=1 bps, apply_deflation=True,
validate_pit=True, panel_pricing="book", panel_warmup=False.

Offline, committed fixtures only; no live network.
"""
import contextlib
import io
import json
import sys
import warnings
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

# Family configurations: signal name, param grid, and pinned train/test/step months.
FAMILIES = {
    "time_series_momentum": dict(
        signal="time_series_momentum",
        param_grid={"lookback": [126, 189, 252]},
        train_months=24,
        test_months=12,
        step_months=12,
    ),
    "volatility_targeting": dict(
        signal="volatility_targeting",
        param_grid={"target_vol": [0.15], "lookback": [63]},
        train_months=24,
        test_months=12,
        step_months=12,
    ),
    "rsi_mean_reversion": dict(
        signal="rsi_mean_reversion",
        param_grid={"period": [14], "oversold": [30], "overbought": [70], "neutral": [50]},
        train_months=12,
        test_months=12,
        step_months=12,
    ),
    "sma_crossover": dict(
        signal="sma_crossover",
        param_grid={"fast_period": [20, 30], "slow_period": [50, 80]},
        train_months=24,
        test_months=12,
        step_months=12,
    ),
}

FAMILY_ORDER = ["time_series_momentum", "volatility_targeting",
                "rsi_mean_reversion", "sma_crossover"]


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(signal, params):
    return build_strategy(signal, json.dumps(params))


def _run_walk_forward(family_name):
    """Run walk-forward for one family, return summary and full result."""
    cfg = FAMILIES[family_name]
    buffer = io.StringIO()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=lambda params: _factory(cfg["signal"], params),
                param_grid=cfg["param_grid"],
                train_months=cfg["train_months"],
                test_months=cfg["test_months"],
                step_months=cfg["step_months"],
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=False,
                apply_deflation=True,
                validate_pit=True,
            )
    summary = result["summary"]
    out = buffer.getvalue()
    return summary, result, out, caught


def test_cross_family_walk_forward_runs():
    """Each family runs on the triple panel with non-vacuous positions."""
    for name in SYMBOLS:
        assert (SRC / name).exists()

    for family in FAMILY_ORDER:
        summary, _, out, caught = _run_walk_forward(family)

        assert isinstance(summary, dict), f"{family}: summary not a dict"
        assert summary["n_periods"] >= 1, f"{family}: no walk-forward periods"
        assert summary["periods_with_position"] > 0, (
            f"{family}: periods_with_position == 0 (vacuous)"
        )
        assert summary.get("bias_controls_engaged") is True, (
            f"{family}: bias controls not engaged"
        )
        assert "Point-in-time validation passed" in out, (
            f"{family}: PIT validation not passed"
        )

        # Methodological guard: no flat-signal warning
        flat_warnings = [
            str(w.message) for w in caught
            if "flat (zero) portfolio signal" in str(w.message)
        ]
        assert flat_warnings == [], f"{family}: unexpected flat-signal warning: {flat_warnings}"

        # Finite OOS Sharpe
        oos_sharpe = summary.get("oos_sharpe")
        assert oos_sharpe is not None, f"{family}: missing oos_sharpe"
        assert isinstance(oos_sharpe, (int, float)), f"{family}: oos_sharpe not numeric"
        assert abs(float(oos_sharpe)) < 1e6, f"{family}: oos_sharpe not finite: {oos_sharpe}"

        print(f"{family}: n_periods={summary['n_periods']}, "
              f"periods_with_position={summary['periods_with_position']}, "
              f"oos_sharpe={oos_sharpe:.4f}")


def test_cross_family_oos_metrics_recorded_in_json(tmp_path):
    """Record OOS Sharpe and total return for each family in a JSON artifact."""
    for name in SYMBOLS:
        assert (SRC / name).exists()

    records = []
    for family in FAMILY_ORDER:
        summary, _, _, _ = _run_walk_forward(family)

        record = {
            "family": family,
            "signal": FAMILIES[family]["signal"],
            "protocol": {
                "train_months": FAMILIES[family]["train_months"],
                "test_months": FAMILIES[family]["test_months"],
                "step_months": FAMILIES[family]["step_months"],
            },
            "param_grid": FAMILIES[family]["param_grid"],
            "n_periods": summary.get("n_periods"),
            "periods_with_position": summary.get("periods_with_position"),
            "oos_sharpe": summary.get("oos_sharpe"),
            "oos_volatility": summary.get("oos_volatility"),
            "total_oos_return": summary.get("total_oos_return"),
            "deflated_sharpe_pvalue": summary.get("deflated_sharpe", {}).get("p_value"),
            "deflated_sharpe_ratio": summary.get("deflated_sharpe", {}).get("deflated_sharpe_ratio"),
            "n_trials": summary.get("deflated_sharpe", {}).get("n_trials"),
        }
        records.append(record)

        # Assert non-vacuity per family
        assert record["periods_with_position"] > 0, f"{family}: vacuous (no positions)"
        assert record["oos_sharpe"] is not None, f"{family}: missing oos_sharpe"
        assert abs(float(record["oos_sharpe"])) < 1e6, f"{family}: non-finite oos_sharpe"

    # Write JSON artifact
    artifact_path = tmp_path / "cross_family_walk_forward_oos_metrics.json"
    artifact_path.write_text(json.dumps(records, indent=2, default=str))
    print(f"Cross-family OOS metrics artifact written to: {artifact_path}")

    # Verify artifact is valid JSON with expected keys
    loaded = json.loads(artifact_path.read_text())
    assert len(loaded) == 4
    for rec in loaded:
        assert rec["family"] in FAMILY_ORDER
        assert rec["periods_with_position"] > 0
        assert rec["oos_sharpe"] is not None
        assert abs(float(rec["oos_sharpe"])) < 1e6


if __name__ == "__main__":
    import tempfile
    test_cross_family_walk_forward_runs()
    with tempfile.TemporaryDirectory() as tmp:
        test_cross_family_oos_metrics_recorded_in_json(Path(tmp))
    print("OK")
