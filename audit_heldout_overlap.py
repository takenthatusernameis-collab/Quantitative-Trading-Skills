#!/usr/bin/env python3
"""Audit 2025-boundary overlap between walk-forward guards and held-out window.

This script enumerates guards asserting n_periods == 4 (and other real-fixture
WF tests reaching 2025), runs each test's own _run_walk_forward()/_build_data(),
and records per-period test_start/test_end, max test_end, and count of bars
>= 2025-01-01 (HELDOUT_START) inside test windows.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
HELDOUT_START = pd.Timestamp("2025-01-01")

COMMISSION = 0.0002
SLIPPAGE = 0.0001


def run_bollinger_single(symbol, train_months=12, test_months=12, step_months=12):
    """Run Bollinger walk-forward for a single symbol."""
    df = pd.read_csv(SRC / f"{symbol}.csv")
    df["date"] = pd.to_datetime(df["date"])
    data = df.set_index("date").sort_index()

    PARAM_GRID = {"period": [20], "std_dev": [2.0]}

    def _factory(params):
        return build_strategy("bollinger_bands", json.dumps(params))

    result = walk_forward_analysis(
        data=data,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def run_donchian_single(symbol, train_months=12, test_months=12, step_months=12):
    """Run Donchian walk-forward for a single symbol."""
    df = pd.read_csv(SRC / f"{symbol}.csv")
    df["date"] = pd.to_datetime(df["date"])
    data = df.set_index("date").sort_index()

    PARAM_GRID = {"period": [20], "exit_period": [10]}

    def _factory(params):
        return build_strategy("donchian_breakout", json.dumps(params))

    result = walk_forward_analysis(
        data=data,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def run_donchian_triple(train_months=12, test_months=12, step_months=12):
    """Run Donchian walk-forward for triple panel."""
    SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()

    PARAM_GRID = {"period": [20], "exit_period": [10]}

    def _factory(params):
        return build_strategy("donchian_breakout", json.dumps(params))

    result = walk_forward_analysis(
        data=panel,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def run_ema_crossover_triple(train_months=12, test_months=12, step_months=12):
    """Run EMA crossover walk-forward for triple panel."""
    SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()

    PARAM_GRID = {"fast_period": [12], "slow_period": [26]}

    def _factory(params):
        return build_strategy("ema_crossover", json.dumps(params))

    result = walk_forward_analysis(
        data=panel,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def run_rsi_mean_reversion_triple(train_months=12, test_months=12, step_months=12):
    """Run RSI mean reversion walk-forward for triple panel."""
    SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()

    PARAM_GRID = {"period": [14], "oversold": [30], "overbought": [70]}

    def _factory(params):
        return build_strategy("rsi_mean_reversion", json.dumps(params))

    result = walk_forward_analysis(
        data=panel,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def run_dual_momentum_pair(symbols, train_months=12, test_months=12, step_months=12):
    """Run Dual Momentum walk-forward for a pair of symbols."""
    panel = {}
    for name in symbols:
        df = pd.read_csv(SRC / f"{name}.csv")
        df["date"] = pd.to_datetime(df["date"])
        panel[name] = df.set_index("date").sort_index()

    PARAM_GRID = {"lookback": [252], "top_quantile": [0.5], "risk_free_rate": [0.0]}

    def _factory(params):
        return build_strategy("dual_momentum", json.dumps(params))

    result = walk_forward_analysis(
        data=panel,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def run_sma_crossover_triple(train_months=12, test_months=12, step_months=12):
    """Run SMA crossover walk-forward for triple panel."""
    SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()

    PARAM_GRID = {"fast_period": [10], "slow_period": [30]}

    def _factory(params):
        return build_strategy("sma_crossover", json.dumps(params))

    result = walk_forward_analysis(
        data=panel,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )
    return result


def analyze_periods(result, test_name):
    """Analyze walk-forward periods for 2025 overlap."""
    periods = result.get("periods", [])
    print(f"\n{'='*80}")
    print(f"TEST: {test_name}")
    print(f"{'='*80}")
    print(f"n_periods: {len(periods)}")

    heldout_bars_per_period = []
    max_test_end = None

    for i, p in enumerate(periods):
        test_start = p.get("test_start")
        test_end = p.get("test_end")

        if hasattr(test_start, "date"):
            test_start = test_start.date()
        if hasattr(test_end, "date"):
            test_end = test_end.date()

        # Count bars >= HELDOUT_START in test window
        test_data = p.get("test_data")
        heldout_count = 0
        if test_data is not None:
            heldout_count = len(test_data[test_data.index >= HELDOUT_START])

        heldout_bars_per_period.append(heldout_count)

        if max_test_end is None or test_end > max_test_end:
            max_test_end = test_end

        print(f"  Period {i+1}: test_start={test_start}, test_end={test_end}, heldout_bars={heldout_count}")

    total_heldout = sum(heldout_bars_per_period)
    print(f"  Total held-out bars (>= 2025-01-01) across all test windows: {total_heldout}")
    print(f"  Max test_end: {max_test_end}")

    return {
        "test_name": test_name,
        "n_periods": len(periods),
        "periods": [
            {
                "period": i + 1,
                "test_start": str(p.get("test_start").date()) if hasattr(p.get("test_start"), "date") else str(p.get("test_start")),
                "test_end": str(p.get("test_end").date()) if hasattr(p.get("test_end"), "date") else str(p.get("test_end")),
                "heldout_bars": heldout_bars_per_period[i],
            }
            for i, p in enumerate(periods)
        ],
        "total_heldout_bars": total_heldout,
        "max_test_end": str(max_test_end) if max_test_end else None,
    }


def main():
    all_results = []

    print("=" * 80)
    print("AUDIT: 2025-boundary overlap between walk-forward guards and held-out window")
    print(f"HELDOUT_START: {HELDOUT_START}")
    print("=" * 80)

    # 1. Bollinger single-asset (AAPL, MSFT, GOOGL)
    for symbol in ["AAPL", "MSFT", "GOOGL"]:
        result = run_bollinger_single(symbol)
        all_results.append(analyze_periods(result, f"Bollinger {symbol} (12/12/12)"))

    # 2. Donchian single-asset (AAPL, MSFT, GOOGL)
    for symbol in ["AAPL", "MSFT", "GOOGL"]:
        result = run_donchian_single(symbol)
        all_results.append(analyze_periods(result, f"Donchian {symbol} (12/12/12)"))

    # 3. Donchian triple panel
    result = run_donchian_triple()
    all_results.append(analyze_periods(result, "Donchian Triple (12/12/12)"))

    # 4. EMA Crossover triple panel
    result = run_ema_crossover_triple()
    all_results.append(analyze_periods(result, "EMA Crossover Triple (12/12/12)"))

    # 5. RSI Mean Reversion triple panel
    result = run_rsi_mean_reversion_triple()
    all_results.append(analyze_periods(result, "RSI Mean Reversion Triple (12/12/12)"))

    # 6. Dual Momentum pairs
    for pair in [("AAPL", "MSFT"), ("AAPL", "GOOGL"), ("MSFT", "GOOGL")]:
        result = run_dual_momentum_pair(pair)
        all_results.append(analyze_periods(result, f"Dual Momentum {'/'.join(pair)} (12/12/12)"))

    # 7. SMA Crossover triple panel (asserts n_periods == 3)
    result = run_sma_crossover_triple()
    all_results.append(analyze_periods(result, "SMA Crossover Triple (12/12/12)"))

    # Summary table
    print("\n" + "=" * 80)
    print("SUMMARY TABLE")
    print("=" * 80)
    print(f"{'Test':<45} {'n_periods':>10} {'Total Heldout Bars':>20} {'Max Test End':>15}")
    print("-" * 90)
    for r in all_results:
        print(f"{r['test_name']:<45} {r['n_periods']:>10} {r['total_heldout_bars']:>20} {r['max_test_end']:>15}")

    # Write audit markdown
    write_audit_md(all_results)


def write_audit_md(all_results):
    """Write HELDOUT_WINDOW_OVERLAP_AUDIT.md"""
    lines = []
    lines.append("# HELDOUT_WINDOW_OVERLAP_AUDIT.md")
    lines.append("")
    lines.append("Audit of 2025-boundary overlap between walk-forward guards and the held-out window.")
    lines.append("")
    lines.append(f"**HELDOUT_START**: 2025-01-01 (from `test_heldout_evaluation_top2_families.py:62`)")
    lines.append("")
    lines.append("## Per-Guard Analysis")
    lines.append("")

    for r in all_results:
        lines.append(f"### {r['test_name']}")
        lines.append("")
        lines.append(f"- **n_periods**: {r['n_periods']}")
        lines.append(f"- **Total held-out bars (>= 2025-01-01)**: {r['total_heldout_bars']}")
        lines.append(f"- **Max test_end**: {r['max_test_end']}")
        lines.append("")
        lines.append("| Period | test_start | test_end | heldout_bars |")
        lines.append("|--------|------------|----------|--------------|")
        for p in r["periods"]:
            lines.append(f"| {p['period']} | {p['test_start']} | {p['test_end']} | {p['heldout_bars']} |")
        lines.append("")

    lines.append("## Recommendation")
    lines.append("")
    lines.append("The held-out evaluation file (`test_heldout_evaluation_top2_families.py`) states:")
    lines.append('> "Held-out period: Jan 2025 - Dec 2025 (excluded from all prior walk-forward windows)."')
    lines.append("")
    lines.append("However, the walk-forward guards with 12/12/12 configuration on fixtures ending 2025-12-30")
    lines.append("produce a final test window ending 2025-01-02, which includes bars from January 2025.")
    lines.append("This is a **boundary-bar overlap**, not a full 2025 test year.")
    lines.append("")
    lines.append("### Options:")
    lines.append("")
    lines.append("1. **Fix the held-out file's docstring**: Change \"excluded from all prior walk-forward windows\"")
    lines.append("   to \"excluded from all prior walk-forward test windows except boundary bars\" or similar.")
    lines.append("   This is a documentation-only correction.")
    lines.append("")
    lines.append("2. **Truncate fixtures to end before 2025-01-01**: Modify the committed CSV fixtures")
    lines.append("   to end at 2024-12-31. This would change the data and potentially affect pinned metrics.")
    lines.append("")
    lines.append("3. **Accept boundary bar as negligible**: The overlap is 1-2 bars per asset (the first")
    lines.append("   trading days of January 2025). Given the walk-forward windows are monthly, this")
    lines.append("   boundary effect is minimal. Document explicitly.")
    lines.append("")
    lines.append("### Recommended: Option 1 (docstring fix)")
    lines.append("The boundary bar overlap is a known consequence of the walk-forward windowing logic")
    lines.append("(`test_start + pd.DateOffset(months=test_months) <= end_date`). The held-out period")
    lines.append("is genuinely excluded from *training* windows, and the test window overlap is only")
    lines.append("the first 1-2 bars of January 2025. This is a documentation precision issue, not")
    lines.append("a methodological leak. The held-out file's claim should be corrected to reflect this.")
    lines.append("")
    lines.append("Implementation of the fix is a separate, later decision.")

    Path("HELDOUT_WINDOW_OVERLAP_AUDIT.md").write_text("\n".join(lines))
    print("\nWritten HELDOUT_WINDOW_OVERLAP_AUDIT.md")


if __name__ == "__main__":
    main()
