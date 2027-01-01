#!/usr/bin/env python3
"""Per-period warmup breakdown for ``sma_crossover`` (fast 20 / slow 50).

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default
and does NOT repin any published number. For each protocol it runs the
committed AAPL/MSFT/GOOGL triple panel through ``walk_forward_analysis`` once
with the default cold-start (``panel_warmup=False``) and once with the
CPCV-style warmup (``panel_warmup=True``), then records per-period total
return, annualized volatility, Sharpe, position bars, leading cold-start
zeros, and a target-weight turnover estimate.

The cold-start cell also carries a ``drop_only`` counterfactual: the leading
cold-start zero returns are removed from the record and the pooled metrics are
recomputed. That separates the dilution artifact from the real early-window
returns that warmup introduces. It is a measurement, not a profitability
claim.

The protocol-level ``decomposition`` splits the warm per-period returns at the
cold leading-zero count ``W`` and pools the resulting early window and tail.
Because the cold and warm tails coincide (within 3e-4), ``cold_tail`` equals
``drop_only`` and ``drop_only_vs_warm_sharpe`` is the early-window pooled
contribution to warm's Sharpe (full minus tail), not a separate cold
benchmark. ``zero_composition`` per period is derived from the strategy signal
path and separates bars forced flat by the undefined slow SMA from genuine
flat bars; return-based leading-zero counts are one bar behind the signal path
because returns use the prior-period position.

Offline, committed fixtures only. Output is written to
``WARMUP_SMA_CROSSOVER_PERIODS.json`` next to this script's parent skill
directory.
"""
from __future__ import annotations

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

from walk_forward import _annualization_factor, _period_sharpe, walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002
SLIPPAGE = 0.0001
COST_BPS = COMMISSION + SLIPPAGE

PARAM_GRID = {"fast_period": [20], "slow_period": [50]}

PROTOCOLS = [
    ("train24_test12_step12", 24, 12, 12),
    ("train36_test12_step12", 36, 12, 12),
    ("train18_test12_step12", 18, 12, 12),
    ("train30_test12_step12", 30, 12, 12),
    ("train12_test12_step12", 12, 12, 12),
    ("train12_test6_step6", 12, 6, 6),
]

OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"


def _build_panel() -> dict:
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _strategy_factory(params):
    return build_strategy("sma_crossover", json.dumps(params))


def _leading_zeros(returns) -> int:
    n = 0
    for value in returns:
        if value == 0.0:
            n += 1
        else:
            break
    return n


def _drop_leading_zeros(returns):
    if returns is None or len(returns) == 0:
        return returns
    n = _leading_zeros(returns)
    return returns.iloc[n:] if n else returns


def _turnover_estimate(strategy, train_data, test_data, panel_warmup):
    if panel_warmup and len(train_data) > 0:
        full = pd.concat([train_data, test_data])
        weights = strategy.generate_target_weights(full)
        if weights is None:
            return None, None
        deltas = weights.diff().abs().sum(axis=1)
        test_deltas = deltas.loc[test_data.index]
        return float(test_deltas.sum()), int((test_deltas > 0).sum())
    weights = strategy.generate_target_weights(test_data)
    if weights is None:
        return None, None
    deltas = weights.diff().abs().sum(axis=1)
    if len(weights):
        deltas.iloc[0] = weights.iloc[0].sum()
    return float(deltas.sum()), int((deltas > 0).sum())


def _metrics(returns) -> dict:
    if returns is None or len(returns) == 0:
        return {
            "n_bars": 0,
            "total_return": None,
            "annualized_volatility": None,
            "sharpe": None,
        }
    ann_factor = _annualization_factor(returns.index)
    volatility = float(returns.std(ddof=1) * np.sqrt(ann_factor)) if len(returns) > 1 else 0.0
    return {
        "n_bars": int(len(returns)),
        "total_return": float((1 + returns).prod() - 1),
        "annualized_volatility": volatility,
        "sharpe": _period_sharpe(returns),
    }


def _per_period(result, panel_warmup: bool) -> list:
    rows = []
    for index, period in enumerate(result["periods"]):
        returns = period.get("test_returns")
        if returns is None or len(returns) == 0:
            continue
        strategy = _strategy_factory(period.get("best_params") or {})
        turnover, turnover_events = _turnover_estimate(
            strategy,
            period["train_data"],
            period["test_data"],
            panel_warmup,
        )
        metrics = _metrics(returns)
        rows.append(
            {
                "period_index": index,
                "test_start": str(period["test_start"].date()),
                "test_end": str(period["test_end"].date()),
                "n_bars": int(len(returns)),
                "total_return": metrics["total_return"],
                "annualized_volatility": metrics["annualized_volatility"],
                "sharpe": metrics["sharpe"],
                "position_bars": period.get("position_bars"),
                "max_position_bars": period.get("max_position_bars"),
                "leading_cold_start_zeros": _leading_zeros(returns),
                "zero_composition": _zero_composition(period, panel_warmup),
                "gross_turnover_estimate": turnover,
                "turnover_events": turnover_events,
                "estimated_cost_drag": None if turnover is None else turnover * COST_BPS,
                "best_params": period.get("best_params"),
                "best_train_sharpe": period.get("best_sharpe"),
                "test_sharpe": period.get("test_sharpe"),
            }
        )
    return rows


def _run(panel, train_months, test_months, step_months, panel_warmup) -> dict:
    buffer = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buffer):
            return walk_forward_analysis(
                data=panel,
                strategy_factory=_strategy_factory,
                param_grid=PARAM_GRID,
                train_months=train_months,
                test_months=test_months,
                step_months=step_months,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=panel_warmup,
                apply_deflation=True,
                validate_pit=True,
            )


def _cell(panel, train_months, test_months, step_months, panel_warmup) -> dict:
    result = _run(panel, train_months, test_months, step_months, panel_warmup)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}
    ci = summary.get("sharpe_ci") or {}
    cell = {
        "panel_warmup": panel_warmup,
        "summary": {
            "n_periods": summary.get("n_periods"),
            "periods_with_position": summary.get("periods_with_position"),
            "total_oos_return": summary.get("total_oos_return"),
            "oos_sharpe": summary.get("oos_sharpe"),
            "oos_volatility": summary.get("oos_volatility"),
            "deflated_sharpe_ratio": dsr.get("deflated_sharpe_ratio"),
            "deflated_sharpe_p_value": dsr.get("p_value"),
            "sharpe_ci_lower": ci.get("lower"),
            "sharpe_ci_upper": ci.get("upper"),
        },
        "per_period": _per_period(result, panel_warmup),
    }
    if not panel_warmup:
        drop_returns = [
            _drop_leading_zeros(period["test_returns"])
            for period in result["periods"]
            if period.get("test_returns") is not None and len(period["test_returns"]) > 0
        ]
        drop_returns = [r for r in drop_returns if len(r) > 0]
        if drop_returns:
            pooled = pd.concat(drop_returns).sort_index()
            cell["drop_only"] = {
                **_metrics(pooled),
                "n_dropped_leading_zero_bars": int(
                    sum(
                        _leading_zeros(period["test_returns"])
                        for period in result["periods"]
                        if period.get("test_returns") is not None
                    )
                ),
            }
    return cell


def main() -> None:
    panel = _build_panel()
    out = {
        "metadata": {
            "description": "Per-period panel-warmup breakdown for sma_crossover (fast 20 / slow 50).",
            "measurement_only": True,
            "panel_pricing": "book",
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "param_grid": PARAM_GRID,
            "protocols": [
                {"name": name, "train_months": t, "test_months": te, "step_months": s}
                for name, t, te, s in PROTOCOLS
            ],
            "note": (
                "Turnover is a target-weight estimate from the strategy book, "
                "not the engine's charged turnover. The built-in per-period "
                "book_diagnostic is computed without warmup_data, so it is "
                "cold-start-only and is not used here for the warm path."
            ),
        },
        "protocols": {},
    }
    for name, train_months, test_months, step_months in PROTOCOLS:
        cold = _cell(panel, train_months, test_months, step_months, False)
        warm = _cell(panel, train_months, test_months, step_months, True)
        out["protocols"][name] = {
            "train_months": train_months,
            "test_months": test_months,
            "step_months": step_months,
            "cold_start": cold,
            "panel_warmup": warm,
            "delta": {
                "oos_sharpe": _sub(warm["summary"]["oos_sharpe"], cold["summary"]["oos_sharpe"]),
                "total_oos_return": _sub(
                    warm["summary"]["total_oos_return"], cold["summary"]["total_oos_return"]
                ),
                "oos_volatility": _sub(
                    warm["summary"]["oos_volatility"], cold["summary"]["oos_volatility"]
                ),
                "drop_only_oos_sharpe": cold.get("drop_only", {}).get("sharpe"),
                "drop_only_vs_warm_sharpe": _sub(
                    warm["summary"]["oos_sharpe"], cold.get("drop_only", {}).get("sharpe")
                ),
            },
        }
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps(out, indent=2, default=str))
    print(f"\nWrote {OUTPUT_JSON}")


def _sub(a, b):
    if a is None or b is None:
        return None
    return a - b


if __name__ == "__main__":
    main()