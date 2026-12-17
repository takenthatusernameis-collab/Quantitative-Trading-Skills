#!/usr/bin/env python3
"""Opt-in cold-start (warmup) correction for panel book walk-forward.

Verifies the ``panel_warmup`` flag of ``walk_forward_analysis``:

* default (``panel_warmup=False``) keeps the published convention -- the OOS
  signal is generated on the test window alone, so the first ``lookback`` bars
  of every window are flat and enter ``test_returns`` as ``0.0`` (cold-start
  dilution);
* ``panel_warmup=True`` prepends the training window before signal/book
  generation and slices back to the test index, so those early bars carry real
  signals and the dilution shrinks;
* the default path is deterministic and the flag is recorded in the summary.

Offline, committed fixtures only; no live network. The assertions are about the
mechanics of the correction, not a profitability claim.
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

COMMISSION = 0.0002
SLIPPAGE = 0.0001

PARAM_GRID = {
    "lookback": [20, 100],
    "top_quantile": [0.4],
    "bottom_quantile": [0.2],
}

# Momentum families documented to carry large cold-start dilution (~50% of each
# OOS window for lookback=126) in PANEL_WARMUP_DILUTION_PROBE.md and
# WARMUP_ASYMMETRY_ANALYSIS.md. Covered here as an executable invariant; the
# panel_warmup default stays False and no profitability claim is made.
MOMENTUM_FAMILY_GRIDS = {
    "time_series_momentum": {"lookback": [126]},
    "dual_momentum": {
        "lookback": [126],
        "top_quantile": [0.5],
        "risk_free_rate": [0.0],
    },
}

TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

_CACHE = {}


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
    if panel_warmup in _CACHE:
        return _CACHE[panel_warmup]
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
    _CACHE[panel_warmup] = result
    return result


def _make_factory(family):
    def _inner(params):
        return build_strategy(family, json.dumps(params))
    return _inner


def _run_family(family, grid, panel_warmup):
    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_make_factory(family),
                param_grid=grid,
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


def _leading_zeros(returns):
    n = 0
    for v in returns:
        if v == 0.0:
            n += 1
        else:
            break
    return n


def _total_leading_zeros(result):
    total = 0
    for period in result["periods"]:
        r = period.get("test_returns")
        if r is not None and len(r) > 0:
            total += _leading_zeros(r)
    return total


def test_panel_warmup_flag_recorded_in_summary():
    default = _run(panel_warmup=False)
    warm = _run(panel_warmup=True)
    assert default["summary"]["panel_warmup"] is False
    assert warm["summary"]["panel_warmup"] is True


def test_default_has_cold_start_dilution_and_warmup_reduces_it():
    default = _run(panel_warmup=False)
    warm = _run(panel_warmup=True)
    default_zeros = _total_leading_zeros(default)
    warm_zeros = _total_leading_zeros(warm)
    assert default_zeros > 0, "default path must exhibit cold-start flat bars"
    assert warm_zeros < default_zeros, (
        f"warmup must reduce cold-start dilution: default={default_zeros} "
        f"warmup={warm_zeros}"
    )


def test_warmup_changes_oos_record():
    default = _run(panel_warmup=False)
    warm = _run(panel_warmup=True)
    d = default["oos_returns"]
    w = warm["oos_returns"]
    assert len(d) > 0 and len(w) > 0
    assert not d.equals(w), "warmup must change the OOS return record"
    assert default["summary"]["oos_sharpe"] != warm["summary"]["oos_sharpe"]


def _run_fresh(panel_warmup):
    saved = _CACHE.pop(panel_warmup, None)
    try:
        return _run(panel_warmup)
    finally:
        if saved is not None:
            _CACHE[panel_warmup] = saved


def test_default_path_is_deterministic():
    a = _run_fresh(panel_warmup=False)
    b = _run_fresh(panel_warmup=False)
    assert a["oos_returns"].equals(b["oos_returns"])
    assert a["summary"]["oos_sharpe"] == b["summary"]["oos_sharpe"]


def test_momentum_families_cold_start_dilution_reduced_by_warmup():
    """TSMOM and dual_momentum exhibit leading cold-start flat bars under the
    default path, and panel_warmup=True reduces the dilution. Mirrors the
    cross_sectional_momentum guard for the two ~50%-dilution momentum families
    documented in PANEL_WARMUP_DILUTION_PROBE.md / WARMUP_ASYMMETRY_ANALYSIS.md.
    Mechanics only; no profitability claim.
    """
    for family, grid in MOMENTUM_FAMILY_GRIDS.items():
        default = _run_family(family, grid, panel_warmup=False)
        warm = _run_family(family, grid, panel_warmup=True)
        default_zeros = _total_leading_zeros(default)
        warm_zeros = _total_leading_zeros(warm)
        assert default_zeros > 0, (
            f"{family}: default path must exhibit cold-start flat bars "
            f"(default_zeros={default_zeros})"
        )
        assert warm_zeros < default_zeros, (
            f"{family}: warmup must reduce cold-start dilution: "
            f"default={default_zeros} warmup={warm_zeros}"
        )


def test_momentum_families_warmup_changes_oos_record():
    """panel_warmup=True must change the OOS return record for TSMOM and
    dual_momentum, proving the training window is actually prepended before
    signal generation (not a no-op).
    """
    for family, grid in MOMENTUM_FAMILY_GRIDS.items():
        default = _run_family(family, grid, panel_warmup=False)
        warm = _run_family(family, grid, panel_warmup=True)
        d = default["oos_returns"]
        w = warm["oos_returns"]
        assert len(d) > 0 and len(w) > 0
        assert not d.equals(w), f"{family}: warmup must change the OOS return record"


if __name__ == "__main__":
    test_panel_warmup_flag_recorded_in_summary()
    test_default_has_cold_start_dilution_and_warmup_reduces_it()
    test_warmup_changes_oos_record()
    test_default_path_is_deterministic()
    print("OK")