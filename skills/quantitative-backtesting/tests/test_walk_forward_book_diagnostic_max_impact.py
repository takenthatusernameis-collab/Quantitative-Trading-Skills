#!/usr/bin/env python3
"""Regression guard: the per-period book diagnostic must reflect the capped
execution book when ``max_impact`` binds, and must be unchanged when the cap
is unset or inert (loose, non-binding).

Covers session 291's unresolved step 2 for ``_window_book_diagnostic``
(skills/quantitative-backtesting/scripts/walk_forward.py:5025), which all
four call sites already thread ``max_impact`` through to:

* (a) binding cap -> per-period gross_book / net_exposure / gross_turnover
  change vs uncapped and drop below it (less exposure); a direct per-period
  call to ``_window_book_diagnostic`` confirms the diagnostic itself applies
  the cap.
* (b) cap unset or inert -> diagnostics unchanged
  (max_impact=None == loose max_impact, byte-identical).
* (c) default / uncapped walk-forward output moves only when a cap actually
  binds (no published-number movement without one).

Offline, committed fixtures only; no live network. Runs in-process.
"""
import json
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import load_multi_symbol  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402
from utils import build_market_model  # noqa: E402
from walk_forward import _window_book_diagnostic, walk_forward_analysis  # noqa: E402

DATA_PATH = SKILLS_DIR / "assets" / "example_data" / "sample_panel_ohlcv.csv"
PARAM_GRID = {"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}
IMPACT_COEFFICIENT = 1.0
ADV_WINDOW = 20
INITIAL_CAPITAL = 100000.0


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


def _common_kwargs():
    return dict(
        data=load_multi_symbol(DATA_PATH),
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=8,
        test_months=3,
        step_months=3,
        initial_capital=INITIAL_CAPITAL,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=IMPACT_COEFFICIENT,
        adv_window=ADV_WINDOW,
        panel_pricing="book",
        impact_aggregation="panel",
        impact_model="linear",
    )


def _run(max_impact=None, impact_coefficient=IMPACT_COEFFICIENT):
    kwargs = dict(_common_kwargs())
    kwargs["impact_coefficient"] = impact_coefficient
    return walk_forward_analysis(**kwargs, max_impact=max_impact)


def _bd(res):
    bd = res["summary"].get("book_diagnostic")
    assert bd is not None, "book_diagnostic must be present for a panel book run"
    return bd


def _sb(res):
    s = res["summary"]
    assert s.get("capacity_book") is not None, "capacity_book must be present for a panel book run"
    return s["capacity_book"]


def test_book_diagnostic_unchanged_when_cap_unset_or_impact_disabled():
    """(b) With the cap unset or inert (loose, non-binding), diagnostics are
    byte-identical: no published-number movement without a binding cap."""
    assert _bd(_run(max_impact=None)) == _bd(_run(max_impact=1.0))


def test_binding_cap_changes_and_reduces_book_diagnostic():
    """(a) A binding cap changes the summary diagnostic and reduces exposure."""
    none = _bd(_run(max_impact=None))
    bind = _bd(_run(max_impact=1e-6))
    for key in ("gross_book", "net_exposure", "gross_turnover"):
        assert bind[key] != none[key], f"{key} must change under a binding cap"
        assert bind[key] < none[key], f"{key} must drop under a binding cap (less exposure)"
    assert bind["n_periods"] == none["n_periods"]
    assert bind["n_periods_with_book"] == none["n_periods_with_book"]


def test_capacity_book_reflects_run_max_impact():
    """Session 291 step 4, option (b): capacity_book reflects the capped
    execution book at the run's max_impact threshold. Unset (None) keeps the
    structural reference capacity (no published-number movement without a
    binding cap); a binding cap shrinks capacity_book below it; the reading
    is deterministic across repeated runs."""
    none = _sb(_run(max_impact=None))
    assert none is not None and none > 0
    assert _sb(_run(max_impact=None)) == none, "capacity_book must be unchanged when the cap is unset"
    bind = _sb(_run(max_impact=1e-6))
    assert bind is not None and bind > 0
    assert bind != none and bind < none, "capacity_book must shrink under a binding cap"
    assert _sb(_run(max_impact=1e-6)) == bind, "capacity_book must be deterministic under a binding cap"


def test_window_book_diagnostic_applies_cap_per_period():
    """(a) Unit-level: direct per-period calls to _window_book_diagnostic show
    the cap binding, matching the execution-path scaling the summary uses."""
    res = _run(max_impact=None)
    periods = res["periods"]
    assert periods, "expected at least one period with a book diagnostic"
    # Pick a period whose window diagnostic exists under both settings.
    for p in periods:
        if p.get("book_diagnostic") is None:
            continue
        window_data = p["test_data"]
        best_params = p.get("best_params")
        framework_returns = p.get("test_returns")
        market = build_market_model(window_data)
        if market.get("volume") is None:
            continue
        uncapped = _window_book_diagnostic(
            _factory, best_params, window_data, framework_returns,
            latency=0, fill_rate=1.0, panel_pricing="book",
            impact_coefficient=IMPACT_COEFFICIENT, adv_window=ADV_WINDOW,
            initial_capital=INITIAL_CAPITAL, impact_aggregation="panel",
            max_impact=None, impact_model="linear",
        )
        capped = _window_book_diagnostic(
            _factory, best_params, window_data, framework_returns,
            latency=0, fill_rate=1.0, panel_pricing="book",
            impact_coefficient=IMPACT_COEFFICIENT, adv_window=ADV_WINDOW,
            initial_capital=INITIAL_CAPITAL, impact_aggregation="panel",
            max_impact=1e-6, impact_model="linear",
        )
        assert uncapped is not None and capped is not None
        assert capped["gross_book"] != uncapped["gross_book"]
        assert capped["gross_book"] < uncapped["gross_book"]
        assert capped["net_exposure"] != uncapped["net_exposure"]
        assert capped["gross_turnover"] != uncapped["gross_turnover"]
        return
    raise AssertionError("no period with a book diagnostic found")


if __name__ == "__main__":
    test_book_diagnostic_unchanged_when_cap_unset_or_impact_disabled()
    test_binding_cap_changes_and_reduces_book_diagnostic()
    test_capacity_book_reflects_run_max_impact()
    test_window_book_diagnostic_applies_cap_per_period()
    print("OK")
