#!/usr/bin/env python3
"""Statistical-power assessment of the single-asset walk-forward family's
NOT SUPPORTED verdicts.

For each committed single-asset walk-forward test file this runs the shipped
(pre-registered, untuned) configuration on the committed fixtures only and
reads, from the walk-forward summary:

  * the observed OOS effect (``oos_sharpe`` / ``total_oos_return``)
  * ``summary["test_resolution"]`` -- the minimum detectable effect the
    Deflated Sharpe test could confirm at the sample actually available
    (``min_detectable_sharpe``), plus the deflated p-value.

Each NOT SUPPORTED verdict is then classified:

  * (a) near-zero/negative edge -- the observed OOS Sharpe or return is <= 0,
    so there is nothing for the test to detect;
  * (b) underpowered -- the edge is positive but below the minimum detectable
    Sharpe (the held-out sample could never have confirmed it);
  * (c) genuinely not supported -- the edge is positive and above the
    resolution floor, yet the multiple-testing-corrected p-value is still >=
    0.10 (luck / data mining, not power).

This is a measurement beside the verdict: no threshold, cost, fixture or
engine number is changed, nothing is tuned to force SUPPORTED, and no test
assertion is weakened or skipped. Offline, committed fixtures only.
"""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SKILLS_DIR = REPO_ROOT / "skills" / "quantitative-backtesting"
TESTS_DIR = SKILLS_DIR / "tests"
RESULTS_DIR = REPO_ROOT / "results"

# (label, test file, runner name). runner None => inline pair handling below.
TARGETS = [
    ("sma_crossover (AAPL)", "test_walk_forward_sma_crossover_real_aapl.py", "_run_walk_forward"),
    ("time_series_momentum (AAPL)", "test_walk_forward_time_series_momentum_real_aapl.py", "_run_walk_forward"),
    ("bollinger (AAPL)", "test_walk_forward_bollinger_real_aapl.py", "_run_walk_forward"),
    ("donchian (AAPL)", "test_walk_forward_donchian_real_aapl.py", "_run_walk_forward"),
    ("ema_crossover (AAPL)", "test_walk_forward_ema_crossover_real_aapl.py", "_run_walk_forward"),
    ("kelly_criterion (AAPL)", "test_walk_forward_kelly_criterion_real_aapl.py", "_run_walk_forward"),
    ("macd (AAPL)", "test_walk_forward_macd_real_aapl.py", "_run_walk_forward"),
    ("rsi (AAPL)", "test_walk_forward_rsi_real_aapl.py", "_run_walk_forward"),
    ("rsi_mean_reversion (AAPL)", "test_walk_forward_rsi_mean_reversion_real_aapl.py", "_run_walk_forward"),
    ("simple_momentum (AAPL)", "test_walk_forward_simple_momentum_real_aapl.py", "_run_walk_forward"),
    ("volatility_targeting (AAPL)", "test_walk_forward_volatility_targeting_real_aapl.py", "_run_walk_forward"),
    ("zscore_mean_reversion (AAPL)", "test_walk_forward_zscore_mean_reversion_real_aapl.py", "_run_walk_forward"),
    ("time_series_momentum (GOOGL)", "test_walk_forward_time_series_momentum_real_googl.py", "_run_walk_forward"),
    ("time_series_momentum (MSFT)", "test_walk_forward_time_series_momentum_real_msft.py", "_run_walk_forward"),
    ("zscore_mean_reversion pair (AAPL/MSFT)", "test_walk_forward_zscore_real_aapl_msft.py", None),
]


def _import_module(file_name: str):
    path = TESTS_DIR / file_name
    spec = importlib.util.spec_from_file_location(file_name[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _run_pair_zscore():
    """Inline the pair file's shipped config so its summary can be read."""
    sys.path.insert(0, str(SKILLS_DIR / "scripts"))
    import pandas as pd
    from walk_forward import walk_forward_analysis
    from strategy_builder import build_strategy

    SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

    def _build_pair_data():
        aapl = pd.read_csv(SRC / "AAPL.csv")
        msft = pd.read_csv(SRC / "MSFT.csv")
        aapl["date"] = pd.to_datetime(aapl["date"])
        msft["date"] = pd.to_datetime(msft["date"])
        return {
            "AAPL": aapl.set_index("date").sort_index(),
            "MSFT": msft.set_index("date").sort_index(),
        }

    def _factory(params):
        return build_strategy("zscore_mean_reversion", json.dumps(params))

    with contextlib.redirect_stdout(io.StringIO()):
        result = walk_forward_analysis(
            data=_build_pair_data(),
            strategy_factory=_factory,
            param_grid={"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
            train_months=12,
            test_months=3,
            step_months=3,
        )
    return result


def _run_one(label, file_name, runner):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            if runner is None:
                result = _run_pair_zscore()
            else:
                mod = _import_module(file_name)
                result = getattr(mod, runner)()
        summary = (result or {}).get("summary", {}) or {}
        ds = summary.get("deflated_sharpe") or {}
        tr = summary.get("test_resolution") or {}
        return {
            "label": label,
            "file": file_name,
            "error": None,
            "oos_sharpe": summary.get("oos_sharpe"),
            "total_oos_return": summary.get("total_oos_return"),
            "dsr_p_value": ds.get("p_value"),
            "dsr_ratio": ds.get("deflated_sharpe_ratio"),
            "min_detectable_sharpe": tr.get("min_detectable_sharpe"),
            "min_detectable_alpha": tr.get("min_detectable_alpha"),
            "sharpe_status": tr.get("sharpe_status"),
            "n_test_observations": tr.get("n_test_observations"),
            "n_parameter_trials": tr.get("n_parameter_trials"),
            "resolution_message": tr.get("message"),
        }
    except Exception as exc:  # pragma: no cover - keep assessing the rest
        return {"label": label, "file": file_name, "error": repr(exc)}


def _classify(row):
    if row.get("error"):
        return "error", row["error"]
    sharpe = row["oos_sharpe"]
    ret = row["total_oos_return"]
    p = row["dsr_p_value"]
    mde = row["min_detectable_sharpe"]
    try:
        sharpe = None if sharpe is None else float(sharpe)
    except (TypeError, ValueError):
        sharpe = None
    try:
        ret = None if ret is None else float(ret)
    except (TypeError, ValueError):
        ret = None
    try:
        p = None if p is None else float(p)
    except (TypeError, ValueError):
        p = None
    try:
        mde = None if mde is None else float(mde)
    except (TypeError, ValueError):
        mde = None

    edge_negative = (sharpe is not None and sharpe <= 0) or (ret is not None and ret <= 0)
    if edge_negative:
        return "near_zero_or_negative_edge", None
    if sharpe is not None and mde is not None and sharpe > 0 and sharpe < mde:
        return "underpowered", None
    if p is not None and p >= 0.10:
        return "genuinely_not_supported_multiple_testing", None
    if mde is None:
        return "resolution_not_computable", None
    return "supported_or_indeterminate", None


def _fmt(x):
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return f"{x:.6f}"
    return str(x)


def main():
    rows = [_run_one(label, fn, runner) for label, fn, runner in TARGETS]
    for row in rows:
        row["class"], row["class_reason"] = _classify(row)

    out_md = RESULTS_DIR / "single_asset_power_assessment.md"
    out_json = RESULTS_DIR / "single_asset_power_assessment.json"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    lines = []
    lines.append("# Single-asset walk-forward power assessment")
    lines.append("")
    lines.append("Measurement beside the verdict: no threshold, cost, fixture or engine")
    lines.append("number is changed; nothing is tuned to force SUPPORTED; no assertion is")
    lines.append("weakened or skipped. Offline, committed fixtures only.")
    lines.append("")
    lines.append("## Classification")
    lines.append("")
    lines.append("- **(a) near-zero/negative edge:** observed OOS Sharpe or return <= 0 --")
    lines.append("  nothing for the test to detect.")
    lines.append("- **(b) underpowered:** edge positive but below `min_detectable_sharpe` --")
    lines.append("  the held-out sample could never have confirmed it.")
    lines.append("- **(c) genuinely not supported (multiple testing):** edge positive and")
    lines.append("  above the resolution floor, yet Deflated Sharpe p >= 0.10 -- luck /")
    lines.append("  data mining, not a power problem.")
    lines.append("")
    lines.append("## Results")
    lines.append("")
    lines.append("| file | oos_sharpe | total_oos_return | DSR p-value | min_detectable_sharpe | n_obs | n_trials | sharpe_status | class |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for row in rows:
        if row.get("error"):
            lines.append(
                f"| {row['label']} | error | error | error | error | error | error | error | "
                f"ERROR ({row['error']}) |"
            )
            continue
        lines.append(
            f"| {row['label']} | {_fmt(row['oos_sharpe'])} | {_fmt(row['total_oos_return'])} | "
            f"{_fmt(row['dsr_p_value'])} | {_fmt(row['min_detectable_sharpe'])} | "
            f"{_fmt(row['n_test_observations'])} | {_fmt(row['n_parameter_trials'])} | "
            f"{_fmt(row['sharpe_status'])} | {row['class']} |"
        )

    lines.append("")
    lines.append("## Conclusion")
    lines.append("")
    counts = {}
    for row in rows:
        counts[row["class"]] = counts.get(row["class"], 0) + 1
    for cls, n in sorted(counts.items()):
        lines.append(f"- {cls}: {n}")
    lines.append("")
    lines.append("`test_resolution` is read straight from each summary's")
    lines.append("`summary[\"test_resolution\"]` block (built by `_build_test_resolution` in")
    lines.append("`scripts/walk_forward.py`); it is not re-derived here.")

    out_md.write_text("\n".join(lines) + "\n")
    out_json.write_text(json.dumps(rows, indent=2, default=str) + "\n")
    print(f"wrote {out_md}")
    print(f"wrote {out_json}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
