#!/usr/bin/env python3
"""Borrow/funding cost sensitivity for cross-sectional low volatility (CSLV).

This is the CSLV counterpart of the cross-sectional momentum borrow/funding
sweep. The CSLV book is long the lowest-volatility names and short the
highest-volatility names, so its short leg carries borrow cost and its gross
book can carry funding cost. The shipped default is 2 bps commission + 1 bps
slippage with zero borrow/funding.

Design (frozen in PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md):
  * Signal: cross_sectional_low_volatility, book-priced (panel_pricing="book").
  * Panel: committed AAPL / MSFT / GOOGL triple.
  * Lookbacks: 20 / 60 / 126; long_quantile 0.2, short_quantile 0.35,
    rebalance monthly.
  * Walk-forward: 12 train / 12 test / 12 step months, four chronological folds.
  * Ladder: (0,0), (0.01,0.01), (0.03,0.03), (0.05,0.05) annualized.

For each rung, the three lookbacks are collapsed within each fold by
equal-weight averaging, the four non-overlapping folds are concatenated, and
annualized Sharpe and total return are computed net of all costs. Drag is
base-rung total return minus rung total return. No bootstrap is used, so
reruns are deterministic.

The study is a mechanics/robustness check on the committed sample. It is not
evidence about any market, not a profitability claim, and not a capacity or
impact claim.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from strategy_builder import build_strategy  # noqa: E402
from utils import _annualization_factor, build_market_model  # noqa: E402
from walk_forward import _calculate_strategy_returns  # noqa: E402

SIGNAL = "cross_sectional_low_volatility"
COMMISSION = 0.0002  # 2 bps per trade (advertised default)
SLIPPAGE = 0.0001  # 1 bps per trade (advertised default)
LOOKBACKS: Tuple[int, ...] = (20, 60, 126)
LONG_QUANTILE = 0.2
SHORT_QUANTILE = 0.35
REBALANCE_FREQ = "M"
TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12
RF_ANNUAL = 0.02
LADDER: Tuple[Tuple[float, float], ...] = (
    (0.0, 0.0),
    (0.01, 0.01),
    (0.03, 0.03),
    (0.05, 0.05),
)
SYMBOLS: Tuple[str, ...] = ("AAPL", "MSFT", "GOOGL")
DEFAULT_DATA_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
DEFAULT_OUTPUT_DIR = Path("results/cslv_borrow_funding_cost_sweep")
TOL = 1e-12


def build_panel(data_dir: Path | str = DEFAULT_DATA_DIR) -> Dict[str, pd.DataFrame]:
    """Load the committed triple panel as a dict of date-indexed OHLCV frames."""
    data_dir = Path(data_dir)
    panel: Dict[str, pd.DataFrame] = {}
    for symbol in SYMBOLS:
        path = data_dir / f"{symbol}.csv"
        if not path.exists():
            raise FileNotFoundError(f"missing committed panel fixture: {path}")
        frame = pd.read_csv(path)
        frame["date"] = pd.to_datetime(frame["date"])
        panel[symbol] = frame.set_index("date").sort_index()
    return panel


def _walk_forward_periods(
    panel: Mapping[str, pd.DataFrame],
) -> List[dict]:
    """Chronological 12/12/12 walk-forward folds, identical to the multiplicity test."""
    all_dates = None
    for frame in panel.values():
        all_dates = frame.index if all_dates is None else all_dates.intersection(frame.index)
    if all_dates is None or len(all_dates) == 0:
        raise ValueError("panel has no common dates")
    all_dates = all_dates.sort_values()
    start_date = all_dates.min()
    end_date = all_dates.max()

    periods: List[dict] = []
    train_end = start_date + pd.DateOffset(months=TRAIN_MONTHS)
    test_start = train_end
    while test_start + pd.DateOffset(months=TEST_MONTHS) <= end_date:
        test_end = test_start + pd.DateOffset(months=TEST_MONTHS)
        train_data = {
            symbol: frame[frame.index < train_end]
            for symbol, frame in panel.items()
        }
        test_data = {
            symbol: frame[
                (frame.index >= test_start) & (frame.index < test_end)
            ]
            for symbol, frame in panel.items()
        }
        if all(len(values) > 0 for values in train_data.values()) and all(
            len(values) > 0 for values in test_data.values()
        ):
            periods.append(
                {
                    "test_start": test_start,
                    "test_end": test_end,
                    "test_data": test_data,
                }
            )
        train_end = train_end + pd.DateOffset(months=STEP_MONTHS)
        test_start = train_end
    return periods


def _prepare_fold_cells(test_data: Mapping[str, pd.DataFrame]) -> Dict[int, dict]:
    """Build signals and target books once per fold/lookback (costs do not affect them)."""
    cells: Dict[int, dict] = {}
    for lookback in LOOKBACKS:
        strategy = build_strategy(
            SIGNAL,
            json.dumps(
                {
                    "lookback": lookback,
                    "long_quantile": LONG_QUANTILE,
                    "short_quantile": SHORT_QUANTILE,
                    "rebalance_freq": REBALANCE_FREQ,
                }
            ),
        )
        cells[lookback] = {
            "signals": strategy.generate_signals(test_data),
            "book_weights": strategy.generate_target_weights(test_data),
        }
    return cells


def _strategy_and_benchmark_returns(
    test_data: Mapping[str, pd.DataFrame],
    lookback: int,
    borrow_cost: float,
    funding_cost: float,
    cells: Mapping[int, dict],
) -> Tuple[pd.Series, pd.Series]:
    """Book-priced strategy returns and equal-weight benchmark returns, net of costs."""
    cell = cells[lookback]
    strategy_returns = _calculate_strategy_returns(
        data=test_data,
        signals=cell["signals"],
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=0.0,
        adv_window=20,
        borrow_cost=borrow_cost,
        funding_cost=funding_cost,
        latency=0,
        fill_rate=1.0,
        panel_pricing="book",
        book_weights=cell["book_weights"],
    )

    benchmark_returns = pd.concat(
        [build_market_model(frame)["raw_returns"] for frame in test_data.values()],
        axis=1,
    ).mean(axis=1)

    index = strategy_returns.index.intersection(benchmark_returns.index)
    strategy_returns = strategy_returns.reindex(index).dropna()
    benchmark_returns = benchmark_returns.reindex(strategy_returns.index)
    return strategy_returns, benchmark_returns


def _sharpe(series: pd.Series, ann: float) -> Optional[float]:
    """Annualized Sharpe of an excess-return series; None when undefined."""
    if len(series) < 2:
        return None
    excess = series - RF_ANNUAL / ann
    std = float(excess.std())
    if not math.isfinite(std) or std < 1e-15:
        return None
    value = float(excess.mean() / std * math.sqrt(ann))
    return value if math.isfinite(value) else None


def _total_return(series: pd.Series) -> Optional[float]:
    if len(series) == 0:
        return None
    try:
        value = float((1.0 + series).prod() - 1.0)
    except Exception:
        return None
    return value if math.isfinite(value) else None


def _metrics(net: pd.Series, positioned: pd.Series) -> dict:
    ann = _annualization_factor(net.index)
    return {
        "sharpe_ratio": _sharpe(net, ann),
        "total_return": _total_return(net),
        "n_periods": int(len(net)),
        "positioned_periods": int(positioned.sum()) if positioned is not None else 0,
        "ann_factor": float(ann),
    }


def _fold_aggregate(
    net_by_lookback: Mapping[int, pd.Series],
    bench_by_lookback: Mapping[int, pd.Series],
    positioned_by_lookback: Mapping[int, pd.Series],
) -> Tuple[pd.Series, pd.Series, pd.Series]:
    """Equal-weight average of the lookbacks on their common date index."""
    index = None
    for series in list(net_by_lookback.values()) + list(bench_by_lookback.values()):
        index = series.index if index is None else index.intersection(series.index)
    if index is None or len(index) == 0:
        raise ValueError("fold has no common dates across lookbacks")

    net_frame = pd.DataFrame(net_by_lookback).reindex(index).dropna()
    bench_frame = pd.DataFrame(bench_by_lookback).reindex(index).dropna()
    positioned_frame = pd.DataFrame(positioned_by_lookback).reindex(index).fillna(False)

    net = net_frame.mean(axis=1)
    bench = bench_frame.mean(axis=1)
    positioned = positioned_frame.mean(axis=1) > 0
    return net, bench, positioned


def run_cslv_borrow_funding_cost_sweep(
    panel: Mapping[str, pd.DataFrame],
    grid: Sequence[Tuple[float, float]] = LADDER,
    output_dir: Optional[Path | str] = None,
) -> dict:
    """Run the pre-registered CSLV borrow/funding cost sensitivity.

    Returns the record dict. When ``output_dir`` is provided, writes only
    ``record.json`` and ``summary.md`` there.
    """
    periods = _walk_forward_periods(panel)
    if len(periods) == 0:
        raise ValueError("no walk-forward folds produced")

    prepared = [
        _prepare_fold_cells(period["test_data"]) for period in periods
    ]

    fold_records = []
    for fold_index, period in enumerate(periods):
        fold_records.append(
            {
                "fold": fold_index,
                "test_start": str(period["test_start"]),
                "test_end": str(period["test_end"]),
                "n_lookbacks": len(LOOKBACKS),
            }
        )

    rungs: List[dict] = []
    for borrow_cost, funding_cost in grid:
        fold_nets = []
        fold_benches = []
        fold_positioned = []
        per_lookback = []

        for fold_index, period in enumerate(periods):
            net_by_lookback: Dict[int, pd.Series] = {}
            bench_by_lookback: Dict[int, pd.Series] = {}
            positioned_by_lookback: Dict[int, pd.Series] = {}
            for lookback in LOOKBACKS:
                net, bench = _strategy_and_benchmark_returns(
                    period["test_data"],
                    lookback,
                    borrow_cost,
                    funding_cost,
                    prepared[fold_index],
                )
                net_by_lookback[lookback] = net
                bench_by_lookback[lookback] = bench
                weights = prepared[fold_index][lookback]["book_weights"]
                positioned_by_lookback[lookback] = (
                    weights.abs().sum(axis=1, min_count=1) > 0
                ).reindex(net.index).fillna(False)
                per_lookback.append(
                    {
                        "fold": fold_index,
                        "lookback": lookback,
                        "test_start": str(period["test_start"]),
                        "test_end": str(period["test_end"]),
                        **_metrics(net, positioned_by_lookback[lookback]),
                    }
                )

            net_avg, bench_avg, positioned_avg = _fold_aggregate(
                net_by_lookback,
                bench_by_lookback,
                positioned_by_lookback,
            )
            fold_nets.append(net_avg)
            fold_benches.append(bench_avg)
            fold_positioned.append(positioned_avg)

        net = pd.concat(fold_nets).sort_index()
        bench = pd.concat(fold_benches).sort_index()
        positioned = pd.concat(fold_positioned).sort_index()
        if net.index.duplicated().any():
            raise ValueError("walk-forward folds are not chronologically disjoint")

        metrics = _metrics(net, positioned)
        bench_metrics = _metrics(bench, pd.Series(True, index=bench.index))

        rungs.append(
            {
                "borrow_cost": float(borrow_cost),
                "funding_cost": float(funding_cost),
                "borrow_cost_bps_per_year": float(borrow_cost * 10_000),
                "funding_cost_bps_per_year": float(funding_cost * 10_000),
                **metrics,
                "benchmark_sharpe_ratio": bench_metrics["sharpe_ratio"],
                "benchmark_total_return": bench_metrics["total_return"],
                "per_lookback": per_lookback,
            }
        )

    base = rungs[0]
    for index, rung in enumerate(rungs):
        previous = rungs[index - 1] if index > 0 else None
        rung["k1_pass"] = bool(
            rung["sharpe_ratio"] is not None
            and rung["total_return"] is not None
            and rung["positioned_periods"] > 0
            and rung["n_periods"] > 0
        )
        if previous is None:
            rung["k3_pass"] = True
        else:
            rung["k3_pass"] = bool(
                previous["sharpe_ratio"] is not None
                and rung["sharpe_ratio"] is not None
                and previous["total_return"] is not None
                and rung["total_return"] is not None
                and rung["sharpe_ratio"] <= previous["sharpe_ratio"] + TOL
                and rung["total_return"] <= previous["total_return"] + TOL
            )
        rung["drag_vs_base_total_return"] = (
            None
            if base["total_return"] is None or rung["total_return"] is None
            else float(base["total_return"] - rung["total_return"])
        )
        rung["drag_vs_base_sharpe"] = (
            None
            if base["sharpe_ratio"] is None or rung["sharpe_ratio"] is None
            else float(base["sharpe_ratio"] - rung["sharpe_ratio"])
        )

    k1 = all(rung["k1_pass"] for rung in rungs)
    k2 = any(
        index > 0
        and rung["drag_vs_base_total_return"] is not None
        and abs(rung["drag_vs_base_total_return"]) > TOL
        for index, rung in enumerate(rungs)
    )
    k3 = all(rung["k3_pass"] for rung in rungs)
    k4 = bool(
        base["sharpe_ratio"] is not None
        and base["total_return"] is not None
        and base["sharpe_ratio"] > 0
        and base["total_return"] > 0
    )

    if not k2:
        verdict = "NOT DISCRIMINATING"
    elif k1 and k3 and k4:
        verdict = "SUPPORTED"
    else:
        verdict = "NOT SUPPORTED"

    first_failure = None
    if not k1:
        for index, rung in enumerate(rungs):
            if not rung["k1_pass"]:
                first_failure = {"rung": index, "criterion": "K1_non_vacuity"}
                break
    if first_failure is None and not k3:
        for index, rung in enumerate(rungs):
            if not rung["k3_pass"]:
                first_failure = {"rung": index, "criterion": "K3_directional_non_improvement"}
                break
    if first_failure is None and not k4:
        first_failure = {"rung": 0, "criterion": "K4_advertised_level_sign"}
    if first_failure is None and not k2:
        first_failure = {"rung": None, "criterion": "K2_discriminating_power"}

    max_short_exposure = 0.0
    max_gross_exposure = 0.0
    for fold_cells in prepared:
        for cell in fold_cells.values():
            weights = cell["book_weights"]
            if weights is None or weights.empty:
                continue
            max_short_exposure = max(
                max_short_exposure,
                float(weights.clip(upper=0).abs().sum(axis=1).max()),
            )
            max_gross_exposure = max(
                max_gross_exposure, float(weights.abs().sum(axis=1).max())
            )

    record = {
        "signal": SIGNAL,
        "panel": "+".join(SYMBOLS),
        "panel_source": str(DEFAULT_DATA_DIR),
        "book_pricing": "book",
        "lookbacks": list(LOOKBACKS),
        "long_quantile": LONG_QUANTILE,
        "short_quantile": SHORT_QUANTILE,
        "rebalance_freq": REBALANCE_FREQ,
        "risk_free_annual": RF_ANNUAL,
        "cost_model": {
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "borrow_cost": "per rung",
            "funding_cost": "per rung",
        },
        "walk_forward": {
            "train_months": TRAIN_MONTHS,
            "test_months": TEST_MONTHS,
            "step_months": STEP_MONTHS,
            "n_folds": len(periods),
            "folds": fold_records,
        },
        "ladder": [[float(b), float(f)] for b, f in grid],
        "exposure": {
            "max_short_exposure": max_short_exposure,
            "max_gross_exposure": max_gross_exposure,
        },
        "rungs": rungs,
        "k1_non_vacuity": bool(k1),
        "k2_discriminating_power": bool(k2),
        "k3_directional_non_improvement": bool(k3),
        "k4_advertised_level_sign": bool(k4),
        "verdict": verdict,
        "first_failure": first_failure,
        "notes": (
            "Mechanics/robustness check on the committed three-asset sample. "
            "Not a profitability, capacity, or market claim. Borrow applies to "
            "short legs; funding applies to gross exposure above 1x. With "
            "long_quantile 0.2 / short_quantile 0.35 on three assets the book "
            "is 1 long / 2 short at 1/3 notional each, so gross exposure is "
            "1x and funding is inert while borrow is live."
        ),
    }

    if output_dir is not None:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        record_path = output_dir / "record.json"
        with record_path.open("w", encoding="utf-8") as handle:
            json.dump(record, handle, indent=2, sort_keys=True)
            handle.write("\n")
        (output_dir / "summary.md").write_text(
            _render_summary(record), encoding="utf-8"
        )

    return record


def _fmt_num(value: Optional[float], digits: int = 4) -> str:
    if value is None:
        return "N/A"
    return f"{float(value):.{digits}f}"


def _fmt_pct(value: Optional[float]) -> str:
    if value is None:
        return "N/A"
    return f"{float(value):.2%}"


def _render_summary(record: dict) -> str:
    lines = [
        "# CSLV borrow/funding cost sensitivity — result",
        "",
        f"Signal: `{record['signal']}` on the committed "
        f"`{record['panel']}` triple, book-priced.",
        f"Lookbacks: {record['lookbacks']}; quantiles "
        f"{record['long_quantile']}/{record['short_quantile']}; "
        f"rebalance {record['rebalance_freq']}.",
        f"Walk-forward: {record['walk_forward']['train_months']}/"
        f"{record['walk_forward']['test_months']}/"
        f"{record['walk_forward']['step_months']} months, "
        f"{record['walk_forward']['n_folds']} folds.",
        f"Risk-free rate used for Sharpe: {record['risk_free_annual']:.2%} annual.",
        "",
        "| rung | borrow/yr | funding/yr | Sharpe | total return | positioned periods | "
        "drag vs base (return) | drag vs base (Sharpe) | K1 | K3 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for index, rung in enumerate(record["rungs"]):
        lines.append(
            f"| {index} | {rung['borrow_cost']:.4f} | {rung['funding_cost']:.4f} | "
            f"{_fmt_num(rung['sharpe_ratio'])} | {_fmt_pct(rung['total_return'])} | "
            f"{rung['positioned_periods']} | "
            f"{_fmt_pct(rung['drag_vs_base_total_return'])} | "
            f"{_fmt_num(rung['drag_vs_base_sharpe'])} | "
            f"{'PASS' if rung['sharpe_ratio'] is not None and rung['total_return'] is not None and rung['positioned_periods'] > 0 else 'FAIL'} | "
            f"{'PASS' if index == 0 or (
                record['rungs'][index - 1]['sharpe_ratio'] is not None
                and rung['sharpe_ratio'] is not None
                and rung['total_return'] is not None
                and record['rungs'][index - 1]['total_return'] is not None
                and rung['sharpe_ratio'] <= record['rungs'][index - 1]['sharpe_ratio'] + 1e-12
                and rung['total_return'] <= record['rungs'][index - 1]['total_return'] + 1e-12
            ) else 'FAIL'} |"
        )

    lines += [
        "",
        "## Pre-registered criteria",
        "",
        f"- K1 non-vacuity: {'PASS' if record['k1_non_vacuity'] else 'FAIL'}",
        f"- K2 discriminating power: {'PASS' if record['k2_discriminating_power'] else 'FAIL'}",
        f"- K3 directional non-improvement: "
        f"{'PASS' if record['k3_directional_non_improvement'] else 'FAIL'}",
        f"- K4 advertised-level sign: "
        f"{'PASS' if record['k4_advertised_level_sign'] else 'FAIL'}",
        f"- **Verdict: {record['verdict']}**",
    ]
    if record["first_failure"] is not None:
        lines.append(
            f"- First failure: rung {record['first_failure']['rung']} / "
            f"{record['first_failure']['criterion']}"
        )

    lines += [
        "",
        "## Per-lookback secondary metrics",
        "",
        "| fold | lookback | Sharpe | total return | positioned periods |",
        "|---:|---:|---:|---:|---:|",
    ]
    for rung in record["rungs"]:
        for cell in rung["per_lookback"]:
            lines.append(
                f"| {cell['fold']} | {cell['lookback']} | "
                f"{_fmt_num(cell['sharpe_ratio'])} | "
                f"{_fmt_pct(cell['total_return'])} | "
                f"{cell['positioned_periods']} |"
            )

    lines += [
        "",
        "## Interpretation",
        "",
        record["notes"],
        "",
        "The verdict is a recorded pre-registered outcome, not a profitability or "
        "robustness claim. A NOT SUPPORTED or NOT DISCRIMINATING result is not "
        "suppressed and is not converted by changing the ladder, thresholds, or "
        "fixtures.",
        "",
        "## Reproduce",
        "",
        "```bash",
        "/tmp/quant_venv/bin/python run_cslv_borrow_funding_cost_sweep.py",
        "/tmp/quant_venv/bin/python -m pytest "
        "skills/quantitative-backtesting/tests/"
        "test_cslv_borrow_funding_cost_sweep_guard.py -q -p no:cacheprovider --tb=short",
        "git diff --check",
        "git status --short",
        "```",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    result = run_cslv_borrow_funding_cost_sweep(
        build_panel(), output_dir=DEFAULT_OUTPUT_DIR
    )
    print(f"verdict: {result['verdict']}")
    print(f"record: {DEFAULT_OUTPUT_DIR / 'record.json'}")
    raise SystemExit(0 if result["verdict"] in ("SUPPORTED", "NOT SUPPORTED", "NOT DISCRIMINATING") else 1)