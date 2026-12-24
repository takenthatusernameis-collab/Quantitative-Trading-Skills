#!/usr/bin/env python3
"""Regression guard: panel warm-up eliminates leading cold-start flat bars.

Pins both sides of the panel-warmup dilution comparison for
``cross_sectional_momentum`` on the committed triple panel
(assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv):

* cold-start (``panel_warmup=False``): the OOS signal is generated on the
  test window alone, so the first ``lookback`` bars of every period are flat
  (0.0 return) and dilute the window; leading flat fraction > 0 per period.
* warm-start (``panel_warmup=True``): the training window is prepended before
  signal/book generation and sliced back to the test index, so the early OOS
  bars carry real signals; leading flat fraction == 0.0 for every period.

Mechanics only; no profitability claim. Read-only, offline, committed fixtures
only; no live network. Does NOT flip the ``panel_warmup=False`` default and
does NOT change any existing pin/fixture/CLI-default.

Probe evidence (committed triple panel, CSMOM, lookback grid [10, 50, 100],
train/test/step 6/12/12, panel_pricing="book"):
- cold-start leading flat fraction per period: 0.396, 0.396, 0.198, 0.197, 0.198 (all > 0)
- warm-start leading flat fraction per period: 0.0 for every period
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

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Handoff-specified configuration: CSMOM, lookback grid [10, 50, 100],
# train/test/step 6/12/12 months, panel book pricing.
PARAM_GRID = {
    "lookback": [10, 50, 100],
    "top_quantile": [0.4],
    "bottom_quantile": [0.2],
}

TRAIN_MONTHS = 6
TEST_MONTHS = 12
STEP_MONTHS = 12


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[Path(name).stem] = df
    return panel


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


def _run(panel_warmup):
    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory,
                param_grid=PARAM_GRID,
                train_months=TRAIN_MONTHS,
                test_months=TEST_MONTHS,
                step_months=STEP_MONTHS,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=panel_warmup,
                apply_deflation=False,
                validate_pit=True,
            )
    return result


def _leading_flat_frac(returns):
    """Fraction of leading bars that are flat (0.0 return)."""
    n = 0
    for v in returns:
        if v == 0.0:
            n += 1
        else:
            break
    return n / len(returns) if len(returns) else None


def _period_fracs(result):
    fracs = []
    for period in result["periods"]:
        r = period.get("test_returns")
        if r is None or len(r) == 0:
            continue
        fracs.append(_leading_flat_frac(r))
    return fracs


def test_panel_warmup_flag_recorded_in_summary():
    default = _run(panel_warmup=False)
    warm = _run(panel_warmup=True)
    assert default["summary"]["panel_warmup"] is False
    assert warm["summary"]["panel_warmup"] is True


def test_cold_start_dilution_present_every_period():
    """Cold-start path must exhibit leading cold-start flat bars in every
    period (leading flat fraction > 0). Re-pins the cold-start side."""
    result = _run(panel_warmup=False)
    fracs = _period_fracs(result)
    assert len(fracs) > 0, "no periods with test_returns"
    for i, frac in enumerate(fracs):
        assert frac is not None and frac > 0.0, (
            f"period {i}: cold-start leading flat fraction {frac} must be > 0 "
            "(dilution present)"
        )


def test_warmup_eliminates_leading_cold_start_flat_every_period():
    """Warm-start path must eliminate leading cold-start flat bars in every
    period (leading flat fraction == 0.0)."""
    result = _run(panel_warmup=True)
    fracs = _period_fracs(result)
    assert len(fracs) > 0, "no periods with test_returns"
    for i, frac in enumerate(fracs):
        assert frac is not None and frac == 0.0, (
            f"period {i}: warm-start leading flat fraction {frac} must be 0.0 "
            "(warm-up must remove leading cold-start flat bars)"
        )


def test_warmup_changes_oos_record():
    default = _run(panel_warmup=False)
    warm = _run(panel_warmup=True)
    d = default["oos_returns"]
    w = warm["oos_returns"]
    assert len(d) > 0 and len(w) > 0
    assert not d.equals(w), "warmup must change the OOS return record"
    assert default["summary"]["oos_sharpe"] != warm["summary"]["oos_sharpe"]


if __name__ == "__main__":
    test_panel_warmup_flag_recorded_in_summary()
    test_cold_start_dilution_present_every_period()
    test_warmup_eliminates_leading_cold_start_flat_every_period()
    test_warmup_changes_oos_record()
    print("OK")
