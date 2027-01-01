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
The cold and warm per-bar tails coincide within 3e-4, but their pooled metrics
drift by the accumulated difference; ``cold_tail`` equals ``drop_only`` exactly,
``drop_only_vs_warm_sharpe`` is full minus cold tail, and
``full_minus_tail_sharpe`` is full minus warm tail. The two Sharpe contributions
differ by that tail drift. ``zero_composition`` per period is derived from the
strategy signal path and separates bars forced flat by the undefined slow SMA
from genuine flat bars; return-based leading-zero counts are one bar behind the
signal path because returns use the prior-period position.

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


def _pooled_returns(result) -> pd.Series:
    pieces = [
        period["test_returns"]
        for period in result["periods"]
        if period.get("test_returns") is not None and len(period["test_returns"]) > 0
    ]
    if not pieces:
        return pd.Series(dtype=float)
    return pd.concat(pieces).sort_index()


def _close_frame(data) -> pd.DataFrame:
    if isinstance(data, dict):
        if not data:
            return pd.DataFrame()
        symbol = next(iter(data))
        return data[symbol][["close"]]
    if isinstance(data, pd.DataFrame):
        if isinstance(data.columns, pd.MultiIndex):
            close = data.xs("close", axis=1, level=0)
            return close.iloc[:, [0]]
        if "close" in data.columns:
            return data[["close"]]
    return pd.DataFrame()


def _sma_defined_at_bar(close: pd.DataFrame, when, fast_period: int, slow_period: int):
    if close.empty or when not in close.index:
        return False, False
    series = close.iloc[:, 0]
    fast = series.rolling(fast_period).mean()
    slow = series.rolling(slow_period).mean()
    fast_value = fast.loc[when]
    slow_value = slow.loc[when]
    return (not pd.isna(fast_value)), (not pd.isna(slow_value))


def _zero_composition(period, panel_warmup: bool) -> dict:
    best_params = period.get("best_params") or {}
    fast_period = int(best_params.get("fast_period", 20))
    slow_period = int(best_params.get("slow_period", 50))
    test_data = period["test_data"]
    train_data = period.get("train_data")
    if panel_warmup and train_data is not None and len(train_data) > 0:
        input_data = pd.concat([train_data, test_data])
        history_bars = int(len(train_data))
    else:
        input_data = test_data
        history_bars = 0

    strategy = _strategy_factory(best_params)
    signals = strategy.generate_signals(input_data)
    if signals is None or len(signals) == 0:
        return {
            "panel_warmup": bool(panel_warmup),
            "signal_leading_zeros": None,
            "forced_sma_warmup_bars": None,
            "genuine_flat_bars": None,
            "slow_sma_defined_at_test_start": None,
            "fast_sma_defined_at_test_start": None,
            "train_history_bars": history_bars,
            "test_bars": int(len(test_data)),
        }

    test_signals = signals.loc[test_data.index]
    signal_leading_zeros = _leading_zeros(test_signals)
    fast_defined, slow_defined = _sma_defined_at_bar(
        _close_frame(input_data), test_data.index[0], fast_period, slow_period
    )
    forced = 0 if panel_warmup else min(max(slow_period - 1, 0), len(test_data))
    if panel_warmup and not slow_defined:
        forced = min(max(slow_period - 1, 0), len(test_data))
    genuine = max(0, int(signal_leading_zeros) - int(forced))
    return {
        "panel_warmup": bool(panel_warmup),
        "signal_leading_zeros": int(signal_leading_zeros),
        "forced_sma_warmup_bars": int(forced),
        "genuine_flat_bars": int(genuine),
        "slow_sma_defined_at_test_start": bool(slow_defined),
        "fast_sma_defined_at_test_start": bool(fast_defined),
        "train_history_bars": history_bars,
        "test_bars": int(len(test_data)),
    }


def _metrics_equal(a, b, tol=1e-12) -> bool:
    if a is None or b is None:
        return a is None and b is None
    for key in ("n_bars", "total_return", "annualized_volatility", "sharpe"):
        left = a.get(key)
        right = b.get(key)
        if key == "n_bars":
            if left != right:
                return False
            continue
        if left is None or right is None:
            if left is not right:
                return False
        elif abs(left - right) > tol:
            return False
    return True


def _decomposition(cold_result, warm_result, include_series: bool = False) -> dict:
    cold_periods = [
        period
        for period in cold_result["periods"]
        if period.get("test_returns") is not None and len(period["test_returns"]) > 0
    ]
    warm_periods = [
        period
        for period in warm_result["periods"]
        if period.get("test_returns") is not None and len(period["test_returns"]) > 0
    ]
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm period counts differ")

    early_parts = []
    tail_parts = []
    cold_tail_parts = []
    alignment_parts = []
    leading_zero_bars = []
    for cold_period, warm_period in zip(cold_periods, warm_periods):
        cold_returns = cold_period["test_returns"]
        warm_returns = warm_period["test_returns"]
        if len(cold_returns) != len(warm_returns):
            raise ValueError("Cold and warm test windows differ in length")
        W = _leading_zeros(cold_returns)
        leading_zero_bars.append(int(W))
        early_parts.append(warm_returns.iloc[:W])
        tail_parts.append(warm_returns.iloc[W:])
        cold_tail_parts.append(cold_returns.iloc[W:])
        if W < len(cold_returns):
            alignment_parts.append(
                (cold_returns.iloc[W:] - warm_returns.iloc[W:]).dropna()
            )

    early = pd.concat(early_parts).sort_index() if early_parts else pd.Series(dtype=float)
    tail = pd.concat(tail_parts).sort_index() if tail_parts else pd.Series(dtype=float)
    cold_tail = (
        pd.concat(cold_tail_parts).sort_index() if cold_tail_parts else pd.Series(dtype=float)
    )
    alignment = pd.concat(alignment_parts) if alignment_parts else pd.Series(dtype=float)
    detail = {
        "early": _metrics(early),
        "tail": _metrics(tail),
        "full": _metrics(_pooled_returns(warm_result)),
        "cold_full": _metrics(_pooled_returns(cold_result)),
        "cold_tail": _metrics(cold_tail),
        "warm_tail": _metrics(tail),
        "early_bars": int(sum(leading_zero_bars)),
        "tail_bars": int(len(tail)),
        "leading_zero_bars_per_period": leading_zero_bars,
        "alignment_max_abs_diff": float(alignment.abs().max()) if len(alignment) else 0.0,
        "alignment_later_diff_sum": float(alignment.sum()) if len(alignment) else 0.0,
        "alignment_later_abs_diff_sum": float(alignment.abs().sum()) if len(alignment) else 0.0,
    }
    if include_series:
        return {
            **detail,
            "early_returns": early,
            "tail_returns": tail,
            "full_returns": _pooled_returns(warm_result),
            "cold_full_returns": _pooled_returns(cold_result),
            "cold_tail_returns": cold_tail,
            "warm_tail_returns": tail,
            "drop_only_returns": cold_tail,
        }
    return detail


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


def _cell(panel, train_months, test_months, step_months, panel_warmup) -> tuple[dict, dict]:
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
    return cell, result


def build_output(include_series: bool = False) -> dict:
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
            "measurement_notes": [
                "decomposition.early/tail/full/cold_full/cold_tail are pooled over the protocol's non-empty test periods; early uses the first W cold return-leading-zero bars per period and tail uses the remainder.",
                "decomposition.drop_only is an alias of cold_start.drop_only and equals decomposition.cold_tail. cold_tail and warm_tail are the same post-W bars: per-bar agreement is <=3e-4, but their pooled metrics can drift by the accumulated difference (observed <=0.0015 total return / <=0.0027 Sharpe), so delta.drop_only_vs_warm_sharpe (full minus cold_tail) and decomposition.full_minus_tail_sharpe (full minus warm_tail) are not identical.",
                "zero_composition is derived from the strategy signal path: forced_sma_warmup_bars are the leading bars with an undefined slow SMA on the cold-only input; genuine_flat_bars are the remaining leading zeros.",
            ],
        },
        "protocols": {},
    }
    for name, train_months, test_months, step_months in PROTOCOLS:
        cold, cold_result = _cell(panel, train_months, test_months, step_months, False)
        warm, warm_result = _cell(panel, train_months, test_months, step_months, True)
        decomposition = _decomposition(
            cold_result, warm_result, include_series=include_series
        )
        decomposition["drop_only"] = decomposition["cold_tail"]
        decomposition["drop_only_matches_cold_tail"] = _metrics_equal(
            cold.get("drop_only"), decomposition["cold_tail"]
        )
        decomposition["drop_only_vs_warm_sharpe"] = _sub(
            decomposition["full"]["sharpe"], decomposition["cold_tail"]["sharpe"]
        )
        decomposition["full_minus_tail_sharpe"] = _sub(
            decomposition["full"]["sharpe"], decomposition["tail"]["sharpe"]
        )
        out["protocols"][name] = {
            "train_months": train_months,
            "test_months": test_months,
            "step_months": step_months,
            "cold_start": cold,
            "panel_warmup": warm,
            "decomposition": decomposition,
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
    return out


def main() -> None:
    out = build_output()
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    print(json.dumps(out, indent=2, default=str))
    print(f"\nWrote {OUTPUT_JSON}")


def _sub(a, b):
    if a is None or b is None:
        return None
    return a - b


if __name__ == "__main__":
    main()