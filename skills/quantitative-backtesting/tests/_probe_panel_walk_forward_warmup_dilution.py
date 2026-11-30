#!/usr/bin/env python3
"""Read-only probe: panel walk-forward cold-start dilution for cross-sectional,
time-series, and dual momentum on the committed AAPL/MSFT/GOOGL triple.

Mirrors _probe_walk_forward_warmup_dilution.py but for panel strategies, where
the cold-start is the strategy lookback (252 bars) rather than a slow SMA.
Reports per-period length and pooled OOS Sharpe for the published convention.
No published numbers changed; no results/*.json written.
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
from utils import _annualization_factor  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
COMMISSION = 0.0002
SLIPPAGE = 0.0001

STRATEGIES = {
    "cross_sectional_momentum": {"lookback": [10, 20], "top_quantile": [0.4], "bottom_quantile": [0.2]},
    "time_series_momentum": {"lookback": [20, 60], "allow_short": [False]},
    "dual_momentum": {"lookback": [20, 60], "top_quantile": [0.2]},
}


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[Path(name).stem] = df
    return panel


def _factory(strategy, params):
    def f(p):
        return build_strategy(strategy, json.dumps(p))
    return f


def _sharpe(returns, ann):
    if returns is None or len(returns) < 2:
        return None
    excess = returns - 0.02 / ann
    std = excess.std()
    if std == 0 or not np.isfinite(std):
        return None
    return float(excess.mean() / std * np.sqrt(ann))


def _run(strategy, params):
    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory(strategy, params),
                param_grid=params,
                train_months=12,
                test_months=12,
                step_months=12,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                apply_deflation=False,
                validate_pit=True,
            )
    return result


def main() -> int:
    print("=" * 78)
    print("PANEL WALK-FORWARD COLD-START DILUTION PROBE  [read-only]")
    print("=" * 78)
    for strategy, grid in STRATEGIES.items():
        print(f"\n### {strategy}")
        result = _run(strategy, grid)
        periods = result["periods"]
        print(f"n_periods={result['summary'].get('n_periods')} "
              f"oos_sharpe={result['summary'].get('oos_sharpe')}")
        for i, p in enumerate(periods):
            tr = p.get("test_returns")
            n = len(tr) if tr is not None else 0
            print(f"  period {i}: len={n}  best_params={p.get('best_params')}")
    print("\nNo published number changed; no results/*.json written.")
    return 0


if __name__ == "__main__":
    sys.exit(main())