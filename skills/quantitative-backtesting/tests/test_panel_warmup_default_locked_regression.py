#!/usr/bin/env python3
"""Regression guard: lock the ``panel_warmup=False`` default and the pinned
baseline warm-vs-cold deltas.

Motivation
----------
Session 211 measured the panel cold-start (warmup) protocol across the four
signal families on the committed triple panel (AAPL/MSFT/GOOGL) at pinned
baseline protocols and found exactly one sign flip:
    time_series_momentum at 24/12/12: cold -0.1241 -> warm +0.4294
A blanket flip of the ``panel_warmup`` default would therefore flip a published
OOS verdict; the default must stay opt-in ``False`` unless a per-family,
per-protocol repin re-examines that evidence.

This test is the committed regression guard for that decision:

1. Asserts ``walk_forward_analysis(...)`` with no ``panel_warmup`` argument
   records ``summary["panel_warmup"] is False`` (default locked off;
   covers scripts/walk_forward.py:660, :1587).
2. Snapshots the warm-vs-cold OOS-Sharpe delta at each family's pinned baseline
   protocol and asserts it matches /tmp/wf_warmup_sweep/results.json within a
   loose tolerance (1e-3) — any future default-flip PR must intentionally
   update these numbers and re-examine the sign-flip evidence.
3. Non-vacuity per cell: ``periods_with_position > 0`` and finite ``oos_sharpe``
   so an empty run cannot pass trivially.

Read-only, offline, committed fixtures only, writes nothing. Run foreground::

    cd skills/quantitative-backtesting
    python3 tests/test_panel_warmup_default_locked_regression.py

Requires /tmp/wf_warmup_sweep/results.json (regenerate with
/tmp/wf_warmup_sweep/sweep_panel_warmup.py if missing).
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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
COMMISSION = 0.0002
SLIPPAGE = 0.0001
DELTA_TOL = 1e-3
RESULTS_JSON = Path("/tmp/wf_warmup_sweep/results.json")

# Pinned baseline protocols + grids (must match the pinned protocol-sensitivity
# tests and /tmp/wf_warmup_sweep/results.json cell keys).
BASELINE_CELLS = {
    "sma_crossover": (
        (24, 12, 12),
        {"fast_period": [20], "slow_period": [50]},
    ),
    "time_series_momentum": (
        (24, 12, 12),
        {"lookback": [126, 189, 252]},
    ),
    "dual_momentum": (
        (12, 12, 12),
        {"lookback": [189, 252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
    ),
    "multi_pair_zscore_mean_reversion": (
        (24, 12, 12),
        {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
    ),
}


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(family):
    def _inner(params):
        return build_strategy(family, json.dumps(params))
    return _inner


def _run_cell(family, grid, protocol, warmup=None):
    train_months, test_months, step_months = protocol
    kwargs = dict(
        data=_build_panel(),
        strategy_factory=_factory(family),
        param_grid=grid,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )
    if warmup is not None:
        kwargs["panel_warmup"] = warmup
    buffer = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buffer):
            result = walk_forward_analysis(**kwargs)
    return result["summary"]


def _load_sweep_results():
    if not RESULTS_JSON.exists():
        raise FileNotFoundError(
            f"{RESULTS_JSON} missing — regenerate it with "
            "/tmp/wf_warmup_sweep/sweep_panel_warmup.py before running this guard"
        )
    with open(RESULTS_JSON) as f:
        return json.load(f)["cells"]


def test_panel_warmup_default_is_false():
    """Default panel_warmup is False for every family (opt-in, not flipped)."""
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"
    for family, (protocol, grid) in BASELINE_CELLS.items():
        summary = _run_cell(family, grid, protocol, warmup=None)
        assert summary.get("panel_warmup") is False, (
            f"{family}: panel_warmup default flipped to {summary.get('panel_warmup')!r}; "
            f"must remain False (walk_forward.py:660, :1587)"
        )


def test_warmup_delta_matches_sweep_snapshot():
    """Warm-vs-cold OOS-Sharpe delta at each pinned baseline cell matches the
    session-211 sweep snapshot (/tmp/wf_warmup_sweep/results.json) within 1e-3.
    """
    sweep = _load_sweep_results()
    for family, (protocol, grid) in BASELINE_CELLS.items():
        cold = _run_cell(family, grid, protocol, warmup=False)
        warm = _run_cell(family, grid, protocol, warmup=True)
        c_sharpe = cold.get("oos_sharpe")
        w_sharpe = warm.get("oos_sharpe")
        assert c_sharpe is not None and np.isfinite(c_sharpe), f"{family} cold oos_sharpe not finite"
        assert w_sharpe is not None and np.isfinite(w_sharpe), f"{family} warm oos_sharpe not finite"
        delta = w_sharpe - c_sharpe
        expected = sweep[family]["delta_sharpe"]
        assert abs(delta - float(expected)) <= DELTA_TOL, (
            f"{family}: warm-cold delta {delta:+.6f} != sweep snapshot "
            f"{float(expected):+.6f} (tol {DELTA_TOL}); a default flip would change "
            f"this — re-examine the sign-flip evidence before updating"
        )


def test_warmup_baseline_cells_non_vacuous():
    """Every baseline cell (cold + warm, all four families) is non-vacuous:
    periods_with_position > 0 and finite oos_sharpe."""
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"
    for family, (protocol, grid) in BASELINE_CELLS.items():
        for warmup in (False, True):
            summary = _run_cell(family, grid, protocol, warmup=warmup)
            pwp = summary.get("periods_with_position")
            n = summary.get("n_periods")
            sharpe = summary.get("oos_sharpe")
            assert pwp is not None and pwp > 0, (
                f"{family} warmup={warmup}: vacuous (periods_with_position={pwp})"
            )
            assert n is not None and n > 0, f"{family} warmup={warmup}: n_periods={n}"
            assert sharpe is not None and np.isfinite(sharpe), (
                f"{family} warmup={warmup}: oos_sharpe not finite ({sharpe})"
            )


TEST_REGISTRY = [
    ("test_panel_warmup_default_is_false", test_panel_warmup_default_is_false),
    ("test_warmup_delta_matches_sweep_snapshot", test_warmup_delta_matches_sweep_snapshot),
    ("test_warmup_baseline_cells_non_vacuous", test_warmup_baseline_cells_non_vacuous),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL  {name}: {exc}")
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
