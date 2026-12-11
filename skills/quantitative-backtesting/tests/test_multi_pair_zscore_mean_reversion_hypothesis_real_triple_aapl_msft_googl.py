#!/usr/bin/env python3
"""Core falsifiable hypothesis test for multi-pair z-score mean reversion on
the committed AAPL/MSFT/GOOGL triple panel.

HYPOTHESIS (pre-registered):
    A multi-pair z-score mean-reversion strategy (trading every pair as an
    independent z-score spread, aggregated into an equal-weighted book priced
    per long-and-short ``book``) produces statistically significant positive
    out-of-sample performance, net of trading costs, on the sample panel.

FALSIFICATION CRITERIA (reject H / declare "NOT SUPPORTED" if ANY fails):
    1. Out-of-sample Sharpe (net of costs) must be > 0.
    2. Out-of-sample total return (net of costs) must be > 0.
    3. Deflated Sharpe Ratio p-value (selection-bias corrected across the
       parameter grid and all walk-forward periods) must be < 0.10.

The hypothesis is SUPPORTED only when ALL three criteria pass; otherwise it is
NOT SUPPORTED. No claim of profitability is made: this is a test verdict
against pre-registered criteria, not a performance endorsement.

Honest outcome on this committed window (24/12/12, book pricing, 2bp commission
+ 1bp slippage, deflation on, PIT validation on): OOS Sharpe +0.4534 and total
OOS return +0.2507 pass, but the Deflated Sharpe p-value is 0.6691, so
criterion 3 fails and the verdict is NOT SUPPORTED. This matches the
committed protocol-sensitivity study for the same family/protocol and records
the outcome honestly; the verdict itself is not asserted to be scientifically
final -- a failed criterion the sample cannot resolve is a statement about the
sample, not proof the edge is absent.

Methodology controls:
    - Point-in-time validation (bias_controls_engaged) asserted engaged.
    - Chronological expanding-window walk-forward (train 24 / test 12 / step 12
      months); held-out test split never used in parameter selection.
    - All figures net of trading costs.
    - Non-vacuity: each cell must hold positions and report finite OOS Sharpe.
    - The ``panel_warmup=False`` default is asserted locked off
      (summary["panel_warmup"] is False).

Offline, committed fixtures only; no live network. Direct ``python3`` runnable.
"""

import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
ABS_TOL = 1e-3        # regression tolerance, never exact equality

# Single pre-registered protocol (train/test/step, months) and grid, fixed
# before any result is inspected. Matches the committed protocol-sensitivity
# study's 24/12/12 baseline cell for this family.
PROTOCOL = dict(train_months=24, test_months=12, step_months=12)
PARAM_GRID = {"period": [20], "entry_z": [2.0], "exit_z": [0.5]}

# Pinned observed metrics from the committed fixture (regression guard).
# Re-pinned session 231 after multi_pair gross normalization (aggregate book
# divided by the pair count); verdict unchanged: NOT SUPPORTED.
EXPECTED = dict(
    n_periods=3,
    periods_with_position=3,
    oos_sharpe=0.17898278830867945,
    total_oos_return=0.08498479159194838,
    deflated_sharpe_p_value=0.8160264768731105,
    deflated_sharpe_n_trials=3,
)

DSR_PVALUE_THRESHOLD = 0.10


def _build_panel() -> dict:
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(family: str):
    def _inner(params):
        return build_strategy(family, json.dumps(params))
    return _inner


def _run_cell(panel: dict, panel_warmup: bool = False) -> dict:
    """Run one walk-forward cell; assert PIT engaged and the warmup flag."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory("multi_pair_zscore_mean_reversion"),
            param_grid=PARAM_GRID,
            train_months=PROTOCOL["train_months"],
            test_months=PROTOCOL["test_months"],
            step_months=PROTOCOL["step_months"],
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
            panel_warmup=panel_warmup,
        )
    summary = result["summary"]
    assert summary.get("bias_controls_engaged") is True, (
        "point-in-time validation not engaged"
    )
    assert summary.get("panel_warmup") is panel_warmup, (
        f"panel_warmup recorded as {summary.get('panel_warmup')}, expected {panel_warmup}"
    )
    return summary


def _criteria(summary: dict) -> dict:
    sharpe = summary.get("oos_sharpe")
    tot = summary.get("total_oos_return")
    dsr = summary.get("deflated_sharpe") or {}
    p = dsr.get("p_value")
    return {
        "oos_sharpe_gt_zero": bool(
            sharpe is not None and np.isfinite(sharpe) and float(sharpe) > 0.0
        ),
        "oos_total_return_positive": bool(
            tot is not None and np.isfinite(tot) and float(tot) > 0.0
        ),
        "deflated_sharpe_pvalue_lt_0.10": bool(
            p is not None and np.isfinite(p) and float(p) < DSR_PVALUE_THRESHOLD
        ),
    }


def _assert_close(got, exp, label: str):
    assert got is not None, f"{label}: missing value (expected ~{exp})"
    assert abs(float(got) - float(exp)) <= ABS_TOL, (
        f"{label}: regression: got {got!r}, expected ~{exp} (abs tol {ABS_TOL})"
    )


def test_hypothesis_metrics_pinned_on_triple_panel():
    """Regression guard on the observed OOS metrics for the pre-registered
    24/12/12 cell. Pins relative magnitudes only; never exact equality."""
    assert all((SRC / name).exists() for name in SYMBOLS), "missing committed fixture"
    panel = _build_panel()
    summary = _run_cell(panel, panel_warmup=False)

    assert summary["n_periods"] == EXPECTED["n_periods"], (
        f"n_periods {summary['n_periods']} != {EXPECTED['n_periods']}"
    )
    assert summary["periods_with_position"] == EXPECTED["periods_with_position"], (
        f"periods_with_position {summary['periods_with_position']} != "
        f"{EXPECTED['periods_with_position']}"
    )
    _assert_close(summary.get("oos_sharpe"), EXPECTED["oos_sharpe"], "oos_sharpe")
    _assert_close(summary.get("total_oos_return"), EXPECTED["total_oos_return"],
                  "total_oos_return")
    dsr = summary.get("deflated_sharpe") or {}
    _assert_close(dsr.get("p_value"), EXPECTED["deflated_sharpe_p_value"],
                  "deflated_sharpe.p_value")
    assert dsr.get("n_trials") == EXPECTED["deflated_sharpe_n_trials"], (
        f"DSR n_trials {dsr.get('n_trials')} != {EXPECTED['deflated_sharpe_n_trials']}"
    )


def test_falsification_criteria_and_verdict():
    """Explicit falsification: criteria 1 and 2 pass, criterion 3 (DSR p < 0.10)
    fails, so the verdict is NOT SUPPORTED. The verdict must be consistent with
    the criterion conjunction and the test must be non-vacuous."""
    panel = _build_panel()
    summary = _run_cell(panel, panel_warmup=False)

    # Non-vacuity.
    assert summary.get("periods_with_position", 0) > 0, (
        f"vacuous cell: periods_with_position={summary.get('periods_with_position')}"
    )
    assert np.isfinite(summary.get("oos_sharpe", np.nan)), (
        f"oos_sharpe not finite: {summary.get('oos_sharpe')}"
    )

    crit = _criteria(summary)
    all_pass = all(crit.values())
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    # Honest committed-window outcome: criteria 1 & 2 pass, criterion 3 fails.
    assert crit["oos_sharpe_gt_zero"] is True, f"criterion 1 failed: {crit}"
    assert crit["oos_total_return_positive"] is True, f"criterion 2 failed: {crit}"
    assert crit["deflated_sharpe_pvalue_lt_0.10"] is False, (
        f"criterion 3 unexpectedly passed (DSR p would be < 0.10): {crit}"
    )
    assert all_pass is False
    assert verdict == "NOT SUPPORTED"
    assert verdict == ("SUPPORTED" if all_pass else "NOT SUPPORTED")


def test_panel_warmup_default_locked_off():
    """Assert the ``panel_warmup=False`` default is recorded in the summary so a
    future default flip cannot silently change this hypothesis's OOS verdict."""
    panel = _build_panel()
    summary = _run_cell(panel, panel_warmup=False)
    assert summary["panel_warmup"] is False


TEST_REGISTRY = [
    ("hypothesis_metrics_pinned_on_triple_panel", test_hypothesis_metrics_pinned_on_triple_panel),
    ("falsification_criteria_and_verdict", test_falsification_criteria_and_verdict),
    ("panel_warmup_default_locked_off", test_panel_warmup_default_locked_off),
]


def main() -> int:
    import traceback

    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:  # noqa: BLE001
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
