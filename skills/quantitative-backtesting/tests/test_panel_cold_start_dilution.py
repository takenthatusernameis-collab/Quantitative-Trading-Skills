#!/usr/bin/env python3
"""Regression guard for panel walk-forward cold-start dilution.

PANEL_WARMUP_DILUTION_PROBE.md measured that panel momentum strategies with
lookback=126 over ~250-bar OOS windows carry roughly 50% cold-start dilution
(leading bars where lookback returns are NaN and the strategy stays flat),
while cross-sectional momentum selects shorter lookbacks and shows lower,
variable dilution.

This test pins those mechanics so they cannot drift silently. Read-only,
offline, committed fixtures only; makes no profitability claim.
"""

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

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
PROTOCOL = (6, 12, 12)  # train / test / step months -> ~250-bar OOS windows

# Time-series and dual momentum consistently select lookback=126, so roughly
# half of every ~250-bar OOS window is cold-start flat (dilution ~0.50).
TS_DM_DILUTION_MIN = 0.48
TS_DM_DILUTION_MAX = 0.52
# Cross-sectional momentum selects shorter lookbacks (10-100), so dilution is
# lower and variable; keep it materially below the TS/DM band.
CSMOM_DILUTION_MAX = 0.45


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(strategy):
    def build(params):
        return build_strategy(strategy, json.dumps(params))
    return build


def _cold_start_dilution(test_data, lookback):
    close = test_data["close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    return float(close.pct_change(lookback).isna().mean())


def _run(strategy, grid):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = walk_forward_analysis(
            data=_build_panel(),
            strategy_factory=_factory(strategy),
            param_grid=grid,
            train_months=PROTOCOL[0],
            test_months=PROTOCOL[1],
            step_months=PROTOCOL[2],
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=False,
            validate_pit=True,
        )
    lookbacks, dilutions = [], []
    for period in result.get("periods", []):
        bp = period.get("best_params")
        td = period.get("test_data")
        if bp is None or td is None:
            continue
        lookbacks.append(int(bp.get("lookback", 252)))
        dilutions.append(_cold_start_dilution(td, lookbacks[-1]))
    return lookbacks, dilutions


def test_tsmom_lookback_and_dilution_pinned():
    """TS momentum selects lookback=126 with ~50% cold-start dilution."""
    lookbacks, dilutions = _run(
        "time_series_momentum",
        {"lookback": [126, 252], "allow_short": [False]},
    )
    assert lookbacks, "no periods produced"
    assert all(lb == 126 for lb in lookbacks), f"lookbacks not pinned to 126: {sorted(set(lookbacks))}"
    assert all(TS_DM_DILUTION_MIN <= d <= TS_DM_DILUTION_MAX for d in dilutions), (
        f"TSMOM dilution outside [0.48, 0.52]: {[round(d, 3) for d in dilutions]}"
    )


def test_dmom_lookback_and_dilution_pinned():
    """Dual momentum selects lookback=126 with ~50% cold-start dilution."""
    lookbacks, dilutions = _run(
        "dual_momentum",
        {"lookback": [126, 252], "top_quantile": [0.5]},
    )
    assert lookbacks, "no periods produced"
    assert all(lb == 126 for lb in lookbacks), f"lookbacks not pinned to 126: {sorted(set(lookbacks))}"
    assert all(TS_DM_DILUTION_MIN <= d <= TS_DM_DILUTION_MAX for d in dilutions), (
        f"DMOM dilution outside [0.48, 0.52]: {[round(d, 3) for d in dilutions]}"
    )


def test_csmom_dilution_lower_and_variable():
    """CSMOM selects shorter lookbacks with dilution below the TS/DM band."""
    lookbacks, dilutions = _run(
        "cross_sectional_momentum",
        {"lookback": [10, 50, 100, 252], "top_quantile": [0.4], "bottom_quantile": [0.2]},
    )
    assert lookbacks, "no periods produced"
    assert all(d < CSMOM_DILUTION_MAX for d in dilutions), (
        f"CSMOM dilution not below {CSMOM_DILUTION_MAX}: {[round(d, 3) for d in dilutions]}"
    )


TEST_REGISTRY = [
    ("tsmom_lookback_and_dilution_pinned", test_tsmom_lookback_and_dilution_pinned),
    ("dmom_lookback_and_dilution_pinned", test_dmom_lookback_and_dilution_pinned),
    ("csmom_dilution_lower_and_variable", test_csmom_dilution_lower_and_variable),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            import traceback
            traceback.print_exc()
            print(f"FAIL  {name}")
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
