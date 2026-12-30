#!/usr/bin/env python3
"""Run the pre-registered CSLV borrow/funding cost sensitivity.

Frozen design: PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md. The sweep
covers the committed AAPL/MSFT/GOOGL triple with cross-sectional low-volatility
books (lookbacks 20/60/126, long 0.2 / short 0.35, monthly rebalance) and the
ladder (0,0), (0.01,0.01), (0.03,0.03), (0.05,0.05) annualized borrow/funding.
For each rung, the three lookbacks are averaged within each walk-forward fold,
the four non-overlapping folds are concatenated, and annualized Sharpe and
total return are reported net of commission, slippage, borrow, and funding.

The outcome is a recorded result (SUPPORTED / NOT SUPPORTED / NOT DISCRIMINATING),
not a profitability claim. The default output directory is
results/cslv_borrow_funding_cost_sweep/ (record.json and summary.md only).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "skills" / "quantitative-backtesting" / "examples"))

from cslv_borrow_funding_cost_sweep import (  # noqa: E402
    DEFAULT_DATA_DIR,
    DEFAULT_OUTPUT_DIR,
    build_panel,
    run_cslv_borrow_funding_cost_sweep,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="CSLV borrow/funding cost sensitivity (pre-registered)."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing the committed AAPL.csv/MSFT.csv/GOOGL.csv panel.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for record.json and summary.md (default: results/cslv_borrow_funding_cost_sweep).",
    )
    args = parser.parse_args()

    panel = build_panel(args.data_dir)
    result = run_cslv_borrow_funding_cost_sweep(panel, output_dir=args.output_dir)

    print(
        f"{'rung':<5}{'borrow/yr':>11}{'funding/yr':>12}"
        f"{'Sharpe':>10}{'TotalRet':>11}{'PosPeriods':>12}"
        f"{'DragRet':>11}{'K1':>6}{'K3':>6}"
    )
    print("-" * 74)
    for index, rung in enumerate(result["rungs"]):
        print(
            f"{index:<5}{rung['borrow_cost']:>11.4f}{rung['funding_cost']:>12.4f}"
            f"{rung['sharpe_ratio']:>10.4f}{rung['total_return']:>11.4%}"
            f"{rung['positioned_periods']:>12d}"
            f"{rung['drag_vs_base_total_return']:>11.4%}"
            f"{'PASS' if rung['k1_pass'] else 'FAIL':>6}"
            f"{'PASS' if rung['k3_pass'] else 'FAIL':>6}"
        )

    print()
    print(f"K1 non-vacuity:                {'PASS' if result['k1_non_vacuity'] else 'FAIL'}")
    print(f"K2 discriminating power:       {'PASS' if result['k2_discriminating_power'] else 'FAIL'}")
    print(f"K3 non-improvement:            {'PASS' if result['k3_directional_non_improvement'] else 'FAIL'}")
    print(f"K4 advertised-level sign:      {'PASS' if result['k4_advertised_level_sign'] else 'FAIL'}")
    print(f"Verdict: {result['verdict']}")
    if result["first_failure"] is not None:
        print(
            "First failure: "
            f"rung {result['first_failure']['rung']} / "
            f"{result['first_failure']['criterion']}"
        )
    print(f"Record: {args.output_dir / 'record.json'}")
    print(f"Summary: {args.output_dir / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())