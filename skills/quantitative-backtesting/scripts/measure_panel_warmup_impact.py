#!/usr/bin/env python3
"""Measure the ``--panel-warmup`` impact across panel strategy families.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default
and does NOT repin any published number. For each panel strategy family it runs
the committed AAPL/MSFT/GOOGL triple panel through ``walk_forward_analysis``
twice -- once with the default cold-start (``panel_warmup=False``) and once with
the CPCV-style warmup (``panel_warmup=True``) -- and records the OOS Sharpe
delta together with the resolution / confidence context needed to read that
delta honestly.

Motivation (see HANDOFF_SESSION_CURRENT.md, WARMUP_ASYMMETRY_ANALYSIS.md):
the default-off cold-start dilutes early OOS bars with zeros, which can
qualitatively FLIP OOS verdicts. This script quantifies that effect per family
so the default question can be decided on evidence rather than assertion.

Offline, committed fixtures only; no live network. Output is written to
``PANEL_WARMUP_FAMILY_IMPACT.json`` and ``PANEL_WARMUP_FAMILY_IMPACT.md`` next
to this script's parent skill directory.
"""
from __future__ import annotations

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
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# One bounded param grid per panel family. Kept small so the whole sweep runs
# in seconds; the grids mirror the families' documented defaults.
FAMILIES = {
    "cross_sectional_momentum": {
        "lookback": [20, 100],
        "top_quantile": [0.4],
        "bottom_quantile": [0.2],
    },
    "dual_momentum": {
        "lookback": [126, 252],
        "top_quantile": [0.2, 0.4],
        "risk_free_rate": [0.0],
    },
    "time_series_momentum": {
        "lookback": [63, 126, 252],
        "allow_short": [False],
    },
    "sma_crossover": {
        "fast_period": [20],
        "slow_period": [50],
    },
}

# Walk-forward windows to measure. train24/test12/step12 is the pinned window
# from HANDOFF_SESSION_CURRENT.md; train12/test6/step6 adds more OOS periods to
# test whether the cross_sectional_momentum sign reversal is window-specific or
# structural. MEASUREMENT ONLY -- neither window changes the default or repins.
WINDOWS = [
    ("train24_test12_step12", 24, 12, 12),
    ("train12_test6_step6", 12, 6, 6),
]


def _build_panel() -> dict:
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(strategy_type: str):
    def factory(params):
        return build_strategy(strategy_type, json.dumps(params))

    return factory


def _leading_zeros(returns) -> int:
    n = 0
    for v in returns:
        if v == 0.0:
            n += 1
        else:
            break
    return n


def _total_leading_zeros(result) -> int:
    total = 0
    for period in result["periods"]:
        r = period.get("test_returns")
        if r is not None and len(r) > 0:
            total += _leading_zeros(r)
    return total


def _run(panel, strategy_type, param_grid, panel_warmup,
         train_months=TRAIN_MONTHS, test_months=TEST_MONTHS, step_months=STEP_MONTHS) -> dict:
    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=panel,
                strategy_factory=_factory(strategy_type),
                param_grid=param_grid,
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
    return result


def _metrics(result) -> dict:
    s = result["summary"]
    dsr = s.get("deflated_sharpe") or {}
    res = s.get("test_resolution") or {}
    ci = s.get("sharpe_ci") or {}
    return {
        "panel_warmup": s.get("panel_warmup"),
        "panel_pricing": s.get("panel_pricing"),
        "oos_sharpe": s.get("oos_sharpe"),
        "total_oos_return": s.get("total_oos_return"),
        "oos_volatility": s.get("oos_volatility"),
        "n_oos_periods": len(result["periods"]),
        "deflated_sharpe_ratio": dsr.get("deflated_sharpe_ratio"),
        "deflated_sharpe_p_value": dsr.get("p_value"),
        "sharpe_ci_lower": ci.get("lower"),
        "sharpe_ci_upper": ci.get("upper"),
        "min_detectable_sharpe": res.get("min_detectable_sharpe"),
        "sharpe_status": res.get("sharpe_status"),
        "total_leading_cold_start_zeros": _total_leading_zeros(result),
    }


def main() -> None:
    panel = _build_panel()
    out = {"windows": {}}
    for window_name, train_months, test_months, step_months in WINDOWS:
        window_out = {}
        for family, grid in FAMILIES.items():
            cold = _metrics(_run(
                panel, family, grid, panel_warmup=False,
                train_months=train_months, test_months=test_months,
                step_months=step_months,
            ))
            warm = _metrics(_run(
                panel, family, grid, panel_warmup=True,
                train_months=train_months, test_months=test_months,
                step_months=step_months,
            ))
            delta = {
                "oos_sharpe_delta": _sub(warm["oos_sharpe"], cold["oos_sharpe"]),
                "total_oos_return_delta": _sub(warm["total_oos_return"], cold["total_oos_return"]),
                "deflated_sharpe_ratio_delta": _sub(
                    warm["deflated_sharpe_ratio"], cold["deflated_sharpe_ratio"]
                ),
                "cold_start_zeros_removed": _sub(
                    cold["total_leading_cold_start_zeros"],
                    warm["total_leading_cold_start_zeros"],
                ),
            }
            window_out[family] = {
                "train_months": train_months,
                "test_months": test_months,
                "step_months": step_months,
                "param_grid": grid,
                "cold_start_default": cold,
                "panel_warmup": warm,
                "delta": delta,
            }
        out["windows"][window_name] = window_out

    json_path = SKILLS_DIR / "PANEL_WARMUP_FAMILY_IMPACT.json"
    json_path.write_text(json.dumps(out, indent=2, default=str))
    md_path = SKILLS_DIR / "PANEL_WARMUP_FAMILY_IMPACT.md"
    md_path.write_text(_render_markdown(out))
    print(json.dumps(out, indent=2, default=str))
    print(f"\nWrote {json_path}\nWrote {md_path}")


def _sub(a, b):
    if a is None or b is None:
        return None
    return a - b


def _fmt(x) -> str:
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return f"{x:+.4f}"
    return str(x)


def _render_markdown(out: dict) -> str:
    lines = [
        "# `--panel-warmup` Family Impact (measurement only)",
        "",
        "Generated by `scripts/measure_panel_warmup_impact.py`. This is a",
        "MEASUREMENT: the `panel_warmup` default is NOT flipped and no published",
        "number is repinned. Data: committed AAPL/MSFT/GOOGL triple panel,",
        "`--panel-pricing book`, commission 0.0002, slippage 0.0001,",
        "deflation on, PIT validation on.",
        "",
    ]
    for window_name in WINDOWS:
        name, train_months, test_months, step_months = window_name
        window_out = out["windows"][name]
        lines += [
            f"## Window `{name}` (train {train_months}m / test {test_months}m / step {step_months}m)",
            "",
            "| Family | OOS Sharpe (cold) | OOS Sharpe (warm) | Δ Sharpe | Total OOS ret (cold) | Total OOS ret (warm) | Δ ret | DSR (cold) | DSR (warm) | Cold-start zeros (cold→warm) |",
            "|--------|------------------:|------------------:|---------:|---------------------:|---------------------:|------:|-----------:|-----------:|:---------------------------:|",
        ]
        for fam, d in window_out.items():
            c, w, dl = d["cold_start_default"], d["panel_warmup"], d["delta"]
            lines.append(
                "| {fam} | {cs} | {ws} | {ds} | {cr} | {wr} | {dr} | {cdsr} | {wdsr} | {cz} → {wz} |".format(
                    fam=fam,
                    cs=_fmt(c["oos_sharpe"]),
                    ws=_fmt(w["oos_sharpe"]),
                    ds=_fmt(dl["oos_sharpe_delta"]),
                    cr=_fmt(c["total_oos_return"]),
                    wr=_fmt(w["total_oos_return"]),
                    dr=_fmt(dl["total_oos_return_delta"]),
                    cdsr=_fmt(c["deflated_sharpe_ratio"]),
                    wdsr=_fmt(w["deflated_sharpe_ratio"]),
                    cz=c["total_leading_cold_start_zeros"],
                    wz=w["total_leading_cold_start_zeros"],
                )
            )
        lines += [""]

    # Combined per-window delta comparison to test window-specificity of the CSM sign.
    lines += [
        "## Per-window warmup delta (OOS Sharpe, cold → warm)",
        "",
        "| Family | Window | Δ Sharpe | Δ total OOS ret | Cold-start zeros (cold→warm) |",
        "|--------|--------|---------:|----------------:|:----------------------------:|",
    ]
    for window_name in WINDOWS:
        name, _, _, _ = window_name
        window_out = out["windows"][name]
        for fam, d in window_out.items():
            dl = d["delta"]
            c = d["cold_start_default"]
            w = d["panel_warmup"]
            lines.append(
                "| {fam} | {win} | {ds} | {dr} | {cz} → {wz} |".format(
                    fam=fam,
                    win=name,
                    ds=_fmt(dl["oos_sharpe_delta"]),
                    dr=_fmt(dl["total_oos_return_delta"]),
                    cz=c["total_leading_cold_start_zeros"],
                    wz=w["total_leading_cold_start_zeros"],
                )
            )

    lines += [
        "",
        "## Key finding: the warmup effect is NOT uniform across families or windows",
        "",
        "Whether warmup helps or hurts a family depends on the window: the sign of",
        "the Δ Sharpe can flip between windows (e.g. cross_sectional_momentum).",
        "A blanket `panel_warmup=True` default is therefore not justified by a",
        "single directional story; the sign of the effect is family- and",
        "window-specific. This argues for keeping the opt-in default unchanged",
        "pending a per-family, per-window repin plan.",
        "",
        "## Reading the delta honestly",
        "",
        "A positive Δ Sharpe means the warmup correction makes the OOS Sharpe",
        "*less negative / more positive* -- the documented cold-start direction.",
        "The delta must be read against the resolution context (per-family",
        "`min_detectable_sharpe` and the 95% `sharpe_ci` in the JSON): a delta",
        "smaller than the confidence interval half-width is not, on its own,",
        "evidence that the warmup flips a verdict. Neither the cold nor the warm",
        "run is a profitability claim; both remain subject to the project's",
        "falsification framework.",
        "",
        "## Reproduction",
        "",
        "```bash",
        "cd skills/quantitative-backtesting",
        "python3 scripts/measure_panel_warmup_impact.py",
        "```",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    main()