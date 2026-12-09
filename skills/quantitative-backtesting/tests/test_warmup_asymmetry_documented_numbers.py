#!/usr/bin/env python3
"""Regression guard for the documented panel-warmup cold-start asymmetry.

The headline numbers in ``WARMUP_ASYMMETRY_ANALYSIS.md`` (and the summary
quoted in ``SKILL.md`` under "The panel-warmup cold-start asymmetry is real
and strategy-dependent") were originally produced by ephemeral ``/tmp`` runs.
This test re-derives them from the committed triple panel
(``assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv``) with the
exact documented protocol and pins them, so the published asymmetry cannot
drift silently and the evidence is durable rather than living in ``/tmp``.

Documented protocol (see ``WARMUP_ASYMMETRY_ANALYSIS.md``):
  train/test/step = 12/6/6 months, ``--panel-pricing book``,
  commission 2bps, slippage 1bps, ``impact_coefficient=1.0``,
  ``regime_impact_coefficients={"bull_low":0.5,"bear_high":1.0}``,
  param grid ``{"lookback":[20,60,120],"top_quantile":[0.4],
  "bottom_quantile":[0.2]}``, ``apply_deflation=True``, 9 OOS periods.

The assertions are about the *mechanics and direction* of the asymmetry, not a
profitability claim: cold-start (default, ``panel_warmup=False``) dilutes each
window with leading flat bars, and the sign of the effect is strategy-dependent
(helps CSMOM, hurts DMOM, mixed for TSMOM). Offline, committed fixtures only;
no ``results/*.json`` is written and no published artifact is touched.

Run foreground from the skill dir (pytest is not on PATH in this repo)::

    cd skills/quantitative-backtesting
    python3 tests/test_warmup_asymmetry_documented_numbers.py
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

COMMISSION = 0.0002
SLIPPAGE = 0.0001
IMPACT_COEFFICIENT = 1.0
REGIME_IMPACT = {"bull_low": 0.5, "bear_high": 1.0}
PARAM_GRID = {"lookback": [20, 60, 120], "top_quantile": [0.4], "bottom_quantile": [0.2]}
TRAIN_MONTHS, TEST_MONTHS, STEP_MONTHS = 12, 6, 6

# Documented values from WARMUP_ASYMMETRY_ANALYSIS.md (cold, warm).
# total_oos_return is a fraction; oos_sharpe is the annualized Sharpe.
DOCUMENTED = {
    "cross_sectional_momentum": {
        "cold": {"ret": -0.0184, "sr": -1.463},
        "warm": {"ret": 0.2260, "sr": 0.273},
    },
    "dual_momentum": {
        "cold": {"ret": 0.5193, "sr": 0.654},
        "warm": {"ret": 0.3273, "sr": 0.308},
    },
    "time_series_momentum": {
        "cold": {"ret": 0.3711, "sr": 0.722},
        "warm": {"ret": 0.5418, "sr": 0.587},
    },
}

# Tolerances: wide enough to absorb cross-version float noise, tight enough to
# catch any real change to the asymmetry (the effect is >10pp of return).
RET_TOL = 0.01
SR_TOL = 0.05
MATERIAL_RETURN_DELTA = 0.10  # documented "all three differ by >10pp"

_CACHE = {}


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(strategy_name):
    def f(params):
        return build_strategy(strategy_name, json.dumps(params))
    return f


def _run(strategy_name, panel_warmup):
    key = (strategy_name, panel_warmup)
    if key in _CACHE:
        return _CACHE[key]
    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory(strategy_name),
                param_grid=PARAM_GRID,
                train_months=TRAIN_MONTHS,
                test_months=TEST_MONTHS,
                step_months=STEP_MONTHS,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=panel_warmup,
                apply_deflation=True,
                validate_pit=True,
                impact_coefficient=IMPACT_COEFFICIENT,
                regime_impact_coefficients=REGIME_IMPACT,
            )
    summary = result["summary"]
    out = {
        "ret": summary["total_oos_return"],
        "sr": summary["oos_sharpe"],
        "vol": summary.get("oos_volatility"),
        "n_periods": len(result["periods"]),
        "panel_warmup": summary["panel_warmup"],
    }
    _CACHE[key] = out
    return out


def test_flag_recorded_in_summary():
    for name in DOCUMENTED:
        assert _run(name, False)["panel_warmup"] is False
        assert _run(name, True)["panel_warmup"] is True


def test_nine_periods_and_material_return_delta():
    for name in DOCUMENTED:
        cold = _run(name, False)
        warm = _run(name, True)
        assert cold["n_periods"] == 9, f"{name}: expected 9 OOS periods"
        assert warm["n_periods"] == 9, f"{name}: expected 9 OOS periods"
        delta = abs(warm["ret"] - cold["ret"])
        assert delta > MATERIAL_RETURN_DELTA, (
            f"{name}: return delta {delta:.4f} must exceed "
            f"{MATERIAL_RETURN_DELTA} (documented material asymmetry)"
        )


def test_documented_numbers_reproduce():
    for name, doc in DOCUMENTED.items():
        cold = _run(name, False)
        warm = _run(name, True)
        assert abs(cold["ret"] - doc["cold"]["ret"]) <= RET_TOL, (
            f"{name} cold return {cold['ret']:+.4f} != documented "
            f"{doc['cold']['ret']:+.4f}"
        )
        assert abs(warm["ret"] - doc["warm"]["ret"]) <= RET_TOL, (
            f"{name} warm return {warm['ret']:+.4f} != documented "
            f"{doc['warm']['ret']:+.4f}"
        )
        assert abs(cold["sr"] - doc["cold"]["sr"]) <= SR_TOL, (
            f"{name} cold Sharpe {cold['sr']:+.4f} != documented "
            f"{doc['cold']['sr']:+.4f}"
        )
        assert abs(warm["sr"] - doc["warm"]["sr"]) <= SR_TOL, (
            f"{name} warm Sharpe {warm['sr']:+.4f} != documented "
            f"{doc['warm']['sr']:+.4f}"
        )


def test_strategy_dependent_direction():
    # CSMOM: warmup helps both return and Sharpe (cold-start severely understates).
    csm_cold, csm_warm = _run("cross_sectional_momentum", False), _run("cross_sectional_momentum", True)
    assert csm_warm["ret"] > csm_cold["ret"], "CSMOM warmup must raise return"
    assert csm_warm["sr"] > csm_cold["sr"], "CSMOM warmup must raise Sharpe"

    # DMOM: cold-start accidentally helps (flat bars avoid whipsaws).
    dm_cold, dm_warm = _run("dual_momentum", False), _run("dual_momentum", True)
    assert dm_warm["ret"] < dm_cold["ret"], "DMOM warmup must lower return"
    assert dm_warm["sr"] < dm_cold["sr"], "DMOM warmup must lower Sharpe"

    # TSMOM: warmup raises return but lowers risk-adjusted Sharpe.
    ts_cold, ts_warm = _run("time_series_momentum", False), _run("time_series_momentum", True)
    assert ts_warm["ret"] > ts_cold["ret"], "TSMOM warmup must raise return"
    assert ts_warm["sr"] < ts_cold["sr"], "TSMOM warmup must lower Sharpe"


def _main():
    test_flag_recorded_in_summary()
    test_nine_periods_and_material_return_delta()
    test_documented_numbers_reproduce()
    test_strategy_dependent_direction()
    print("OK")


if __name__ == "__main__":
    _main()