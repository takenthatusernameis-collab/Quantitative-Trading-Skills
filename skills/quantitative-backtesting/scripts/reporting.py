#!/usr/bin/env python3
"""
Automated tear sheet and report generation for backtesting.

Creates visual and textual summaries of strategy performance including
equity curves, return distributions, drawdown analysis, and trade breakdowns.
"""

import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, Any, Union, Optional, List, Tuple


def generate_parameter_heatmap(
    optimization_results: List[Dict[str, Any]],
    param_x: str,
    param_y: str,
    metric: str = "sharpe_ratio",
    save_path: Optional[Union[str, Path]] = None,
    cmap: str = "RdYlGn",
    title: Optional[str] = None,
) -> Optional[Any]:
    """
    Generate a 2D parameter sensitivity heatmap from optimization results.

    Args:
        optimization_results: List of result dicts from parameter_optimization,
            each containing 'params', 'sharpe_ratio', 'total_return', and
            optionally 'deflated_sharpe' with 'deflated_sharpe_ratio'.
        param_x: Name of the parameter for the x-axis.
        param_y: Name of the parameter for the y-axis.
        metric: Metric to visualize. Options: 'sharpe_ratio', 'deflated_sharpe_ratio',
            'total_return'. Default: 'sharpe_ratio'.
        save_path: Optional path to save the figure. If None, figure is returned
            without saving.
        cmap: Matplotlib colormap name. Default: 'RdYlGn'.
        title: Optional custom title. If None, generated from metric name.

    Returns:
        Matplotlib figure object, or None if matplotlib is unavailable or
        the grid is invalid.

    Notes:
        - Handles non-rectangular grids (missing combos appear as NaN/white).
        - Degenerate DSR dicts (z_score=None) are treated as NaN for coloring.
        - Requires exactly two varying parameters in the grid; returns None otherwise.
    """
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None

    if not optimization_results:
        return None

    # Extract the two varying parameter names from results
    all_params = [r.get("params", {}) for r in optimization_results]
    param_names = set()
    for p in all_params:
        param_names.update(p.keys())

    # Verify exactly two varying parameters
    varying_params = []
    for name in param_names:
        values = set(p.get(name) for p in all_params if name in p)
        if len(values) > 1:
            varying_params.append(name)

    if len(varying_params) != 2:
        return None

    # Verify requested params are in the varying set
    if param_x not in varying_params or param_y not in varying_params:
        return None

    # Build coordinate arrays
    x_vals = sorted(set(p.get(param_x) for p in all_params if param_x in p))
    y_vals = sorted(set(p.get(param_y) for p in all_params if param_y in p))

    # Create value grid
    grid = np.full((len(y_vals), len(x_vals)), np.nan)
    x_to_idx = {v: i for i, v in enumerate(x_vals)}
    y_to_idx = {v: i for i, v in enumerate(y_vals)}

    for r in optimization_results:
        params = r.get("params", {})
        x = params.get(param_x)
        y = params.get(param_y)
        if x is None or y is None:
            continue

        if metric == "deflated_sharpe_ratio":
            dsr = r.get("deflated_sharpe")
            if dsr is None:
                val = np.nan
            else:
                val = dsr.get("deflated_sharpe_ratio")
                # Degenerate DSR (z_score=None) treated as NaN for coloring
                if dsr.get("z_score") is None:
                    val = np.nan
        elif metric == "sharpe_ratio":
            val = r.get("sharpe_ratio")
        elif metric == "total_return":
            val = r.get("total_return")
        else:
            val = r.get(metric)

        if val is not None and np.isfinite(val):
            ix = x_to_idx.get(x)
            iy = y_to_idx.get(y)
            if ix is not None and iy is not None:
                grid[iy, ix] = val

    # Create figure
    fig, ax = plt.subplots(figsize=(8, 6))

    # Mask NaN values for transparent coloring
    masked_grid = np.ma.masked_invalid(grid)

    im = ax.imshow(
        masked_grid,
        aspect="auto",
        origin="lower",
        cmap=cmap,
        interpolation="nearest",
    )

    # Colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label(metric.replace("_", " ").title(), rotation=270, labelpad=15)

    # Ticks and labels
    ax.set_xticks(range(len(x_vals)))
    ax.set_xticklabels([str(v) for v in x_vals])
    ax.set_yticks(range(len(y_vals)))
    ax.set_yticklabels([str(v) for v in y_vals])
    ax.set_xlabel(param_x)
    ax.set_ylabel(param_y)

    if title is None:
        title = f"Parameter Sensitivity: {metric.replace('_', ' ').title()}"
    ax.set_title(title)

    # Annotate cells with values
    for iy in range(len(y_vals)):
        for ix in range(len(x_vals)):
            val = grid[iy, ix]
            if not np.isnan(val):
                ax.text(
                    ix,
                    iy,
                    f"{val:.3f}",
                    ha="center",
                    va="center",
                    color="black" if val > np.nanmean(grid) else "white",
                    fontsize=9,
                )

    plt.tight_layout()

    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(save_path, dpi=150, bbox_inches="tight")

    return fig


def _json_safe(obj: Any) -> Any:
    """Recursively convert numpy/pandas scalar types to JSON-safe Python types."""
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        val = float(obj)
        return val if np.isfinite(val) else None
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (int, float, str, bool, type(None))):
        if isinstance(obj, float) and not np.isfinite(obj):
            return None
        return obj
    return str(obj)


def _fmt_prov(v: Any) -> str:
    """Format a provenance/survivorship value for the tear sheet table.

    Mirrors the inline formatter previously defined inside the Data
    Provenance section; hoisted to module level so the Survivorship Bias
    Detection section can reuse it without duplicating the logic.
    """
    if v is None:
        return "N/A"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (dict, list)):
        return json.dumps(v)
    if isinstance(v, (int, float)):
        return str(v)
    return str(v)


def _format_params(params: Optional[Dict[str, Any]]) -> str:
    """Format a params dict as a readable 'k1=v1, k2=v2' string."""
    if not params:
        return "N/A"
    return ", ".join(f"{k}={v}" for k, v in params.items())


def _fmt_sharpe(val: Any) -> str:
    """Format a Sharpe ratio value, handling None/NaN/np types."""
    if val is None:
        return "N/A"
    if isinstance(val, (int, float, np.floating)) and np.isfinite(float(val)):
        return f"{float(val):.4f}"
    return "N/A"


def _extract_benchmark_metrics(metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Reconstruct the per-benchmark stats list from ``metrics``.

    Two sources are possible, in priority order:

    (a) ``benchmark_metrics`` — a list of per-benchmark stat dicts surfaced
        directly by the validation pipelines (walk-forward / CPCV / OOS /
        Monte Carlo) on their summaries.
    (b) ``benchmark_N_*`` keys — produced by ``calculate_metrics`` when
        ``results["benchmark_list"]`` has 2+ entries (the run_backtest CLI
        path). Reconstruct rows from those prefixed keys so both shapes are
        handled uniformly by the HTML tear sheet and the JSON summary.

    Returns an empty list when no benchmark metrics are present.
    """
    bench_metrics_list = metrics.get("benchmark_metrics")
    if isinstance(bench_metrics_list, list) and bench_metrics_list:
        return bench_metrics_list
    reconstructed: List[Dict[str, Any]] = []
    i = 0
    while True:
        prefix = f"benchmark_{i}_"
        # Look for any prefixed key to detect the index exists
        has_any = any(k.startswith(prefix) for k in metrics.keys())
        if not has_any:
            break
        row = {
            k[len(prefix):]: v
            for k, v in metrics.items()
            if k.startswith(prefix)
        }
        reconstructed.append(row)
        i += 1
        if i > 20:  # safety bound
            break
    return reconstructed


def generate_tear_sheet(
    results: Dict[str, Any],
    metrics: Dict[str, Any],
    output_dir: Union[str, Path],
    symbol: str = "N/A",
    strategy_name: str = "N/A",
    save_plots: bool = True,
    analysis_results: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Generate a comprehensive tear sheet for a backtest.

    Args:
        results: Dictionary containing backtest results including:
            - 'equity_curve': Series or DataFrame of portfolio values
            - 'returns': Series of period returns
            - 'data': original market data DataFrame
            - 'config': backtest configuration
        metrics: Dictionary of calculated performance metrics
        output_dir: Directory to save the tear sheet and plots
        symbol: Symbol that was backtested
        strategy_name: Name of the strategy
        save_plots: If True, attempt to save matplotlib plots
        analysis_results: Optional dict with keys 'walk_forward', 'cpcv',
            and/or 'monte_carlo' containing respective analysis outputs to
            render as additional tear-sheet sections.

    Returns:
        Path to the generated tear sheet HTML file
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    equity = results.get("equity_curve")
    returns = results.get("returns")
    data = results.get("data")

    if equity is not None:
        if isinstance(equity, pd.DataFrame):
            equity_values = equity.iloc[:, 0]
        else:
            equity_values = equity
    else:
        equity_values = None

    if returns is None and equity_values is not None:
        returns = equity_values.pct_change().dropna()

    # Build HTML tear sheet
    html_parts = []
    html_parts.append(f"""<!DOCTYPE html>
<html>
<head>
    <title>Backtest Tear Sheet</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #2980b9; margin-top: 30px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 15px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; }}
        th {{ background: #3498db; color: white; }}
        tr:nth-child(even) {{ background: #f9f9f9; }}
        .metric {{ font-family: monospace; }}
        .positive {{ color: #27ae60; }}
        .negative {{ color: #e74c3c; }}
        .chart {{ margin: 20px 0; text-align: center; }}
        .chart img {{ max-width: 100%; border-radius: 4px; }}
    </style>
</head>
<body>
<div class="container">
<h1>Backtest Tear Sheet</h1>
<p><strong>Symbol:</strong> {symbol}</p>
<p><strong>Strategy:</strong> {strategy_name}</p>
<p><strong>Periods:</strong> {len(returns) if returns is not None else 'N/A'}</p>
""")

    # Summary metrics table
    html_parts.append("<h2>Summary Metrics</h2>")
    html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")

    def fmt_pct(val):
        if isinstance(val, (int, float)):
            return f"{val:.2%}"
        return str(val)

    def fmt_num(val, decimals=2):
        if isinstance(val, (int, float)):
            if val == float("inf"):
                return "inf"
            if val == float("-inf"):
                return "-inf"
            return f"{val:.{decimals}f}"
        return str(val)

    def book_diagnostic_section(diag, heading="Panel Book Diagnostic"):
        """Render the panel book diagnostic as a small table.

        The diagnostic compares the per-asset book a strategy actually holds
        with the framework's net-exposure pricing of the panel. Omitted
        entirely when the diagnostic is absent (single asset, or a strategy
        that does not expose a book).
        """
        if not isinstance(diag, dict):
            return []
        n_with = diag.get("n_periods_with_book")
        n_total = diag.get("n_periods")
        rows = [
            ("Gross Book (mean sum|w|)", diag.get("gross_book"), fmt_num),
            ("Net Exposure (book)", diag.get("net_exposure"), fmt_num),
            ("Net Exposure (framework)", diag.get("framework_net_exposure"), fmt_num),
            ("Gross Turnover (book)", diag.get("gross_turnover"), fmt_num),
            ("Turnover Charged by Model", diag.get("framework_turnover"), fmt_num),
            ("Turnover Actually Charged", diag.get("charged_turnover"), fmt_num),
            ("Cost Basis", diag.get("cost_basis"), str),
            (
                "Periods With a Book",
                None if n_with is None or n_total is None else f"{n_with}/{n_total}",
                str,
            ),
            ("Return Gap (framework - book, bps/period)", diag.get("return_gap_bps"), fmt_num),
            ("Return Gap (cumulative, pre-cost)", diag.get("return_gap_total"), fmt_pct),
            ("Book Total Return (pre-cost)", diag.get("book_total_return"), fmt_pct),
            (
                "Reported Total Return (net of costs)",
                diag.get("reported_total_return")
                if diag.get("reported_total_return") is not None
                else diag.get("framework_total_return_after_costs"),
                fmt_pct,
            ),
        ]
        # The market-impact participation measurement, rendered only when it
        # exists (impact enabled), so the default tear sheet is unchanged.
        if diag.get("impact_charged_bps") is not None:
            rows.extend(
                [
                    (
                        "Impact Charged by Model (bps/period)",
                        diag.get("impact_charged_bps"),
                        fmt_num,
                    ),
                    (
                        "Impact Traded Names Would Pay (bps/period)",
                        diag.get("impact_traded_only_bps"),
                        fmt_num,
                    ),
                    (
                        "Impact Notional-Weighted (bps/period)",
                        diag.get("impact_notional_weighted_bps"),
                        fmt_num,
                    ),
                    (
                        "Impact Understatement (bps/period)",
                        diag.get("impact_dilution_bps"),
                        fmt_num,
                    ),
                    (
                        "Impact Understatement (% of gross book return)",
                        diag.get("impact_dilution_fraction_of_gross_return"),
                        fmt_pct,
                    ),
                    (
                        "Names Trading per Period (participation)",
                        diag.get("impact_participation_ratio"),
                        fmt_pct,
                    ),
                ]
            )
        out = [f"<h2>{heading}</h2>", "<table><tr><th>Metric</th><th>Value</th></tr>"]
        for label, value, fmt in rows:
            display = fmt(value) if value is not None else "N/A"
            out.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
        out.append("</table>")
        if diag.get("cost_basis") == "book":
            out.append(
                "<p><em>The reported P&amp;L and the costs both use the book "
                "convention: the return is sum_i w_i r_i and the costs are "
                "charged on the book (gross turnover, short legs, gross "
                "exposure). The net-exposure numbers above are shown for "
                "comparison.</em></p>"
            )
        else:
            out.append(
                "<p><em>Measurement only: the panel path prices a portfolio as "
                "net exposure x mean asset return and charges the costs on "
                "the net exposure, so a long/short book cannot be represented "
                "by that scalar. The reported P&amp;L is unchanged by this "
                "diagnostic.</em></p>"
            )
        return out

    def panel_pricing_section(mode):
        """Render the panel pricing convention that produced the P&L.

        A panel return is not interpretable without it: the net-exposure and
        book conventions can differ by more than the transaction costs (and
        the sign of the gap is not stable across windows). Omitted when the
        mode is unknown (e.g. a single-asset run).
        """
        if not mode:
            return []
        out = ["<h2>Panel Pricing</h2>", "<table><tr><th>Metric</th><th>Value</th></tr>"]
        out.append(
            f"<tr><td>Panel Pricing Mode</td><td class='metric'>{mode}</td></tr>"
        )
        out.append("</table>")
        if mode == "book":
            out.append(
                "<p><em>The reported P&amp;L is the true per-asset book "
                "return sum_i w_i r_i, and the costs are charged on the book: "
                "commission and slippage on its gross turnover sum_i |dw_i|, "
                "borrow on its short legs, funding on its gross exposure, and "
                "market impact per asset against that asset's own ADV. "
                "Residual approximation: the impact is the equal-weighted "
                "mean of the per-asset impacts over the whole panel (so a "
                "period in which only some names trade is charged less than "
                "the participation actually consumed). The capacity is "
                "reported twice: the basket-based estimate (an equal-weight "
                "basket that rebalances 1/n per constituent, least liquid "
                "name binding) and, next to it, the book-based estimate "
                "computed from the strategy's own trade sizes. The impact "
                "participation measurement in the panel book diagnostic "
                "above quantifies the residual approximation of the impact "
                "model (the equal-weighted mean of the per-asset impacts "
                "over the whole panel).</em></p>"
            )
        else:
            out.append(
                "<p><em>The reported P&amp;L is net_exposure x mean(asset "
                "returns), and the costs are charged on the net exposure. A "
                "long/short book is not representable by that scalar: see the "
                "panel book diagnostic above.</em></p>"
            )
        return out

    def regime_analysis_section(ra):
        """Render regime-dependent performance analysis.

        Discloses how strategy performance varies across market regimes
        (trend, volatility, combined) so a backtest result is never read as
        a single number without its regime context. Omitted entirely when
        results carry no regime_analysis.
        """
        if not isinstance(ra, dict):
            return []
        out = ["<h2>Regime Analysis</h2>"]
        dist = ra.get("regime_distribution")
        if isinstance(dist, dict) and dist:
            out.append("<h3>Regime Distribution</h3>")
            out.append("<table><tr><th>Regime</th><th>Bars</th></tr>")
            for regime, count in dist.items():
                out.append(
                    f"<tr><td>{regime}</td><td class='metric'>{count}</td></tr>"
                )
            out.append("</table>")
        perf_headings = [
            ("Trend Regime Performance", "trend_regime_performance"),
            ("Volatility Regime Performance", "volatility_regime_performance"),
            ("Combined Regime Performance", "combined_regime_performance"),
        ]
        for heading, key in perf_headings:
            perf = ra.get(key)
            if not isinstance(perf, dict) or not perf:
                continue
            out.append(f"<h3>{heading}</h3>")
            out.append(
                "<table><tr><th>Regime</th><th>Obs</th><th>Ann. Return</th>"
                "<th>Ann. Vol</th><th>Sharpe</th><th>Max Drawdown</th>"
                "<th>Win Rate</th></tr>"
            )
            for regime, m in perf.items():
                if not isinstance(m, dict):
                    continue
                ann_ret = m.get("annualized_return")
                ann_vol = m.get("annualized_volatility")
                sharpe = m.get("sharpe_ratio")
                mdd = m.get("max_drawdown")
                win = m.get("win_rate")
                out.append(
                    f"<tr><td>{regime}</td>"
                    f"<td class='metric'>{m.get('n_observations', 'N/A')}</td>"
                    f"<td class='metric'>{fmt_pct(ann_ret) if isinstance(ann_ret, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_pct(ann_vol) if isinstance(ann_vol, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_num(sharpe) if isinstance(sharpe, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_pct(mdd) if isinstance(mdd, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_pct(win) if isinstance(win, (int, float)) else 'N/A'}</td></tr>"
                )
            out.append("</table>")
        periods = ra.get("regime_periods")
        if isinstance(periods, list) and periods:
            out.append("<h3>Regime Periods</h3>")
            out.append("<table><tr><th>Regime</th><th>Start</th><th>End</th><th>Length</th></tr>")
            for p in periods:
                if not isinstance(p, dict):
                    continue
                out.append(
                    f"<tr><td>{p.get('regime', 'N/A')}</td>"
                    f"<td>{p.get('start_date', 'N/A')}</td>"
                    f"<td>{p.get('end_date', 'N/A')}</td>"
                    f"<td class='metric'>{p.get('length', 'N/A')}</td></tr>"
                )
            out.append("</table>")
        return out

    def regime_robustness_section(rr):
        """Render the regime-concentration / regime-robustness diagnostic.

        ``regime_concentration_diagnostic`` classifies whether a strategy's
        edge is diversified across regimes or concentrated in a single one
        (``robust`` / ``moderate`` / ``fragile`` / ``insufficient_data``).
        It is the decision-relevant summary of the Regime Analysis above:
        a reader can see at a glance whether the per-regime Sharpe table
        supports a robust edge or a regime-dependent one. Omitted entirely
        when results carry no ``regime_robustness`` dict (backward
        compatible).
        """
        if not isinstance(rr, dict):
            return []
        classification = rr.get("regime_robustness")
        if classification is None:
            return []
        out = ["<h3>Regime Robustness</h3>"]
        out.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        # The classification is the headline; colour it by severity so the
        # verdict is legible without reading the per-regime table.
        cls = {
            "robust": "positive",
            "moderate": "",
            "fragile": "negative",
            "insufficient_data": "",
        }.get(classification, "")
        out.append(
            f"<tr><td>Regime Robustness</td>"
            f"<td class='metric {cls}'>{classification}</td></tr>"
        )
        out.append(
            f"<tr><td>Edge Concentrated in One Regime</td>"
            f"<td class='metric'>{bool(rr.get('is_regime_concentrated'))}</td></tr>"
        )
        out.append(
            f"<tr><td>Regimes Traded</td>"
            f"<td class='metric'>{fmt_num(rr.get('n_regimes_traded'))}</td></tr>"
        )
        out.append(
            f"<tr><td>Positive-Sharpe Regimes</td>"
            f"<td class='metric'>{fmt_num(rr.get('n_regimes_positive'))}</td></tr>"
        )
        out.append(
            f"<tr><td>Negative-Sharpe Regimes</td>"
            f"<td class='metric'>{fmt_num(rr.get('n_regimes_negative'))}</td></tr>"
        )
        out.append(
            f"<tr><td>Best Regime</td>"
            f"<td class='metric'>{rr.get('best_regime', 'N/A')}</td></tr>"
        )
        best_sharpe = rr.get("best_sharpe")
        out.append(
            f"<tr><td>Best Regime Sharpe</td>"
            f"<td class='metric'>{fmt_num(best_sharpe) if isinstance(best_sharpe, (int, float)) else 'N/A'}</td></tr>"
        )
        out.append(
            f"<tr><td>Worst Regime</td>"
            f"<td class='metric'>{rr.get('worst_regime', 'N/A')}</td></tr>"
        )
        worst_sharpe = rr.get("worst_sharpe")
        out.append(
            f"<tr><td>Worst Regime Sharpe</td>"
            f"<td class='metric'>{fmt_num(worst_sharpe) if isinstance(worst_sharpe, (int, float)) else 'N/A'}</td></tr>"
        )
        spread = rr.get("sharpe_spread")
        out.append(
            f"<tr><td>Sharpe Spread (Best - Worst)</td>"
            f"<td class='metric'>{fmt_num(spread) if isinstance(spread, (int, float)) else 'N/A'}</td></tr>"
        )
        out.append(
            f"<tr><td>Dominant Regime (Most Obs)</td>"
            f"<td class='metric'>{rr.get('dominant_regime', 'N/A')}</td></tr>"
        )
        message = rr.get("message")
        if message:
            out.append(
                f"<tr><td>Interpretation</td><td class='metric'>{message}</td></tr>"
            )
        out.append("</table>")
        return out


    summary_metrics = [
        ("Total Return", "total_return", fmt_pct),
        ("Annualized Return", "annualized_return", fmt_pct),
        ("Annualized Volatility", "annualized_volatility", fmt_pct),
        ("Sharpe Ratio", "sharpe_ratio", fmt_num),
        ("Sortino Ratio", "sortino_ratio", fmt_num),
        ("Calmar Ratio", "calmar_ratio", fmt_num),
        ("Max Drawdown", "max_drawdown", fmt_pct),
        ("Omega Ratio", "omega_ratio", fmt_num),
        ("Skewness", "skewness", fmt_num),
        ("Kurtosis", "kurtosis", fmt_num),
        ("VaR (95%)", "var_95", fmt_pct),
        ("CVaR (95%)", "cvar_95", fmt_pct),
    ]

    for label, key, fmt in summary_metrics:
        if key in metrics:
            val = fmt(metrics[key])
            cls = ""
            if key in ("total_return", "annualized_return") and isinstance(metrics.get(key), (int, float)):
                cls = "positive" if metrics[key] > 0 else "negative"
            if key == "max_drawdown":
                cls = "negative" if metrics[key] < 0 else "positive"
            html_parts.append(f"<tr><td>{label}</td><td class='metric {cls}'>{val}</td></tr>")
    # Market-impact capacity: surfaced in the summary metrics when impact
    # is enabled and ADV is estimable. Omitted entirely when None/absent
    # (backward compatible; capacity is a multi-period validation concept
    # and is also rendered per-analysis in the Walk-Forward / CPCV tables).
    #
    # The pricing convention is needed here: under the "book" convention the
    # capacity estimate is still the basket-based one (equal 1/n per
    # constituent, least liquid name binding), which is an approximation for
    # a book whose weights differ -- so the label says so at the point of
    # use.
    _pricing = results.get("panel_pricing")
    if _pricing is None:
        _pricing = (results.get("config") or {}).get("panel_pricing_effective")
    capacity = metrics.get("capacity")
    if capacity is not None:
        _capacity_label = (
            "Strategy Capacity (Notional, basket-based)"
            if _pricing == "book"
            else "Strategy Capacity (Notional)"
        )
        html_parts.append(
            f"<tr><td>{_capacity_label}</td>"
            f"<td class='metric'>{fmt_num(capacity)}</td></tr>"
        )
    # Book-based capacity: the equity level at which the strategy's own
    # rebalances reach the impact threshold, next to the basket-based
    # number above. Reported in the book pricing mode only.
    capacity_book = metrics.get("capacity_book")
    if capacity_book is not None:
        html_parts.append(
            f"<tr><td>Strategy Capacity (Notional, book-based)</td>"
            f"<td class='metric'>{fmt_num(capacity_book)}</td></tr>"
        )
    # Capacity trend: the worst capacity reading inside the backtest window.
    # The point-in-time row above only reads the last bar, so a liquidity
    # squeeze inside the window is invisible to it.
    _metrics_trend = metrics.get("capacity_trend") or {}
    _metrics_min_capacity = _metrics_trend.get("min_capacity")
    if _metrics_min_capacity is not None:
        html_parts.append(
            f"<tr><td>Strategy Capacity Min (Notional)</td>"
            f"<td class='metric'>{fmt_num(_metrics_min_capacity)}</td></tr>"
        )
    # The same distribution for the book-based capacity.
    _metrics_book_trend = metrics.get("capacity_book_trend") or {}
    _metrics_min_capacity_book = _metrics_book_trend.get("min_capacity")
    if _metrics_min_capacity_book is not None:
        html_parts.append(
            f"<tr><td>Strategy Capacity Min (Notional, book-based)</td>"
            f"<td class='metric'>{fmt_num(_metrics_min_capacity_book)}</td></tr>"
        )
    # Notional-weighted capacity: the ``max_impact * ADV_i / (coefficient *
    # dw_i^2)`` rule, which is the capacity consistent with the
    # notional-weighted impact charge. Reported alongside the book-based
    # ``|dw|`` rule above whenever the book pricing mode exposes a book and
    # impact is enabled; None (row omitted) for the square-root model, for
    # net-exposure pricing, or when no book is available.
    _metrics_nw = metrics.get("capacity_notional_weighted")
    if _metrics_nw is not None:
        html_parts.append(
            f"<tr><td>Strategy Capacity (Notional, notional-weighted)</td>"
            f"<td class='metric'>{fmt_num(_metrics_nw)}</td></tr>"
        )
    _metrics_nw_trend = metrics.get("capacity_notional_weighted_trend") or {}
    _metrics_min_capacity_nw = _metrics_nw_trend.get("min_capacity")
    if _metrics_min_capacity_nw is not None:
        html_parts.append(
            f"<tr><td>Strategy Capacity Min (Notional, notional-weighted)</td>"
            f"<td class='metric'>{fmt_num(_metrics_min_capacity_nw)}</td></tr>"
        )
    html_parts.append("</table>")

    # Panel book diagnostic: the per-asset book the strategy holds against
    # the framework's net-exposure pricing. Omitted entirely when absent
    # (single asset, or a strategy that does not expose a book).
    _book_diag = results.get("book_diagnostic")
    if not isinstance(_book_diag, dict):
        _book_diag = metrics.get("book_diagnostic")
    html_parts.extend(book_diagnostic_section(_book_diag))

    # Panel pricing convention: the reported P&L is not interpretable
    # without it (the net-exposure and book conventions can differ by more
    # than the transaction costs).
    html_parts.extend(panel_pricing_section(_pricing))

    # Regime-dependent performance: how the strategy behaves across market
    # regimes (trend, volatility, combined), so a backtest is never read as
    # a single number without its regime context. Omitted when absent.
    html_parts.extend(regime_analysis_section(results.get("regime_analysis")))
    # Regime robustness: the classification of whether the per-regime edge
    # is diversified or concentrated. Rendered next to the Regime Analysis
    # so the verdict is legible without reading the per-regime table; the
    # same dict is already carried by the JSON summary. Omitted when absent.
    html_parts.extend(regime_robustness_section(results.get("regime_robustness")))

    # Trade analytics
    if "total_trades" in metrics:
        html_parts.append("<h2>Trade Analytics</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        trade_metrics = [
            ("Total Trades", "total_trades", fmt_num),
            ("Winning Trades", "winning_trades", fmt_num),
            ("Losing Trades", "losing_trades", fmt_num),
            ("Win Rate", "win_rate", fmt_pct),
            ("Avg Win", "avg_win", fmt_pct),
            ("Avg Loss", "avg_loss", fmt_pct),
            ("Profit Factor", "profit_factor", fmt_num),
            ("Expectancy", "expectancy", lambda v: f"{v:.4f}" if isinstance(v, (int, float)) else str(v)),
            ("Trades Closed at End", "trades_closed_at_end", fmt_num),
            ("% of Trades Closed at End", "pct_trades_closed_at_end", fmt_pct),
        ]
        for label, key, fmt in trade_metrics:
            if key in metrics:
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{fmt(metrics[key])}</td></tr>")
        html_parts.append("</table>")

    # Multiple-testing correction: surfaced only when the backtest
    # reported the number of development trials behind it.
    dsr = metrics.get("deflated_sharpe")
    if dsr is not None:
        html_parts.append("<h2>Multiple-Testing Correction</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        z_score = dsr.get("z_score")
        dsr_rows = [
            ("Deflated Sharpe Ratio", dsr.get("deflated_sharpe_ratio"), lambda v: f"{v:.4f}"),
            ("P-Value", dsr.get("p_value"), lambda v: f"{v:.4f}"),
            ("Expected Max Sharpe", dsr.get("expected_max_sharpe"), lambda v: f"{v:.4f}"),
            ("Z-Score", z_score, lambda v: f"{v:.4f}"),
            ("Number of Trials", dsr.get("n_trials"), lambda v: f"{int(v)}"),
            ("Observations", dsr.get("n_observations"), lambda v: f"{int(v)}"),
        ]
        for label, val, fmt in dsr_rows:
            display = fmt(val) if val is not None else "N/A"
            html_parts.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
        html_parts.append("</table>")

    # Single-strategy Sharpe significance (Probabilistic Sharpe Ratio):
    # surfaced whenever computed; unlike Deflated Sharpe, it does not require
    # a trial count (it is not a multiple-testing correction). Rendered next
    # to the DSR so the tear sheet carries the same single-strategy Sharpe
    # significance the CLI prints and the JSON summary carries.
    psr = metrics.get("probabilistic_sharpe")
    if psr is not None:
        html_parts.append("<h2>Sharpe Significance (Probabilistic Sharpe Ratio)</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        psr_z = psr.get("z_score")
        psr_rows = [
            ("Probabilistic Sharpe Ratio", psr.get("probabilistic_sharpe_ratio"), lambda v: f"{v:.4f}"),
            ("P-Value (vs SR*)", psr.get("p_value"), lambda v: f"{v:.4f}"),
            ("Benchmark Sharpe (SR*)", psr.get("benchmark_sharpe"), lambda v: f"{v:.4f}"),
            ("Z-Score", psr_z, lambda v: f"{v:.4f}"),
            ("Observations", psr.get("n_observations"), lambda v: str(int(v))),
            ("Skewness", psr.get("skewness"), lambda v: f"{v:.4f}"),
            ("Kurtosis", psr.get("kurtosis"), lambda v: f"{v:.4f}"),
        ]
        for label, val, fmt in psr_rows:
            display = fmt(val) if val is not None else "N/A"
            html_parts.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
        html_parts.append("</table>")

    # Benchmark comparison
    if "benchmark_total_return" in metrics:
        html_parts.append("<h2>Benchmark Comparison</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        bench_metrics = [
            ("Benchmark Total Return", "benchmark_total_return", fmt_pct),
            ("Benchmark Annualized Return", "benchmark_annualized_return", fmt_pct),
            ("Benchmark Return Type", "benchmark_total_return_type", lambda v: str(v)),
            ("Benchmark Commission", "benchmark_commission", lambda v: f"{v:.4f}"),
            ("Benchmark Slippage", "benchmark_slippage", lambda v: f"{v:.4f}"),
            ("Correlation", "correlation_with_benchmark", fmt_num),
            ("Alpha", "alpha", fmt_pct),
            ("Beta", "beta", fmt_num),
        ]
        for label, key, fmt in bench_metrics:
            if key in metrics:
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{fmt(metrics[key])}</td></tr>")
        sig_metrics = [
            ("Alpha t-statistic", "alpha_tstat", fmt_num),
            ("Alpha p-value", "alpha_pvalue", fmt_num),
            ("R-squared", "r_squared", fmt_num),
        ]
        for label, key, fmt in sig_metrics:
            if key in metrics:
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{fmt(metrics[key])}</td></tr>")
        html_parts.append("</table>")

    # Multiple-testing correction across benchmarks: surfaced by
    # ``calculate_metrics`` when ``results["benchmark_list"]`` has 2+ entries
    # (the canonical Deflated Alpha Ratio). Distinct from the single-benchmark
    # ``deflated_sharpe`` section above, which is trial-count based.
    da = metrics.get("deflated_alpha")
    if isinstance(da, dict):
        html_parts.append("<h2>Multiple-Testing Correction (Deflated Alpha)</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        da_rows = [
            ("Deflated Alpha Ratio", da.get("deflated_alpha_ratio"), lambda v: f"{v:.4f}"),
            ("P-Value", da.get("p_value"), lambda v: f"{v:.4f}"),
            ("Expected Max Alpha", da.get("expected_max_alpha"), lambda v: f"{v:.4f}"),
            ("Z-Score", da.get("z_score"), lambda v: f"{v:.4f}"),
            ("Number of Benchmarks", da.get("n_benchmarks"), lambda v: str(int(v))),
            ("Observations", da.get("n_observations"), lambda v: str(int(v))),
            ("Skewness", da.get("skewness"), lambda v: f"{v:.4f}"),
            ("Kurtosis", da.get("kurtosis"), lambda v: f"{v:.4f}"),
        ]
        for label, val, fmt in da_rows:
            display = fmt(val) if val is not None else "N/A"
            html_parts.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
        html_parts.append("</table>")

        # Per-benchmark detail. Two sources are possible:
        #   (a) ``benchmark_metrics`` — a list of per-benchmark stat dicts, surfaced
        #       directly by the validation pipelines (CPCV/walk-forward/OOS/Monte Carlo)
        #       on their summaries and passed through to the tear sheet.
        #   (b) ``benchmark_N_*`` keys — produced by ``calculate_metrics`` when
        #       ``results["benchmark_list"]`` has 2+ entries (e.g. the Monte Carlo
        #       tear sheet built from ``mc_base_results``). Reconstruct rows from
        #       those prefixed keys so the detail section renders either way.
        bench_metrics_list = _extract_benchmark_metrics(metrics)
        if bench_metrics_list:
            html_parts.append("<h3>Per-Benchmark Comparison</h3>")
            html_parts.append(
                "<table><tr><th>Benchmark</th><th>Alpha</th><th>Beta</th>"
                "<th>Correlation</th><th>Alpha P-Value</th><th>Deflated Alpha</th>"
                "<th>Expected Max Alpha</th></tr>"
            )
            for i, bm in enumerate(bench_metrics_list):
                if not isinstance(bm, dict):
                    continue
                alpha = bm.get("alpha")
                beta = bm.get("beta")
                corr = bm.get("correlation_with_benchmark", bm.get("correlation"))
                pval = bm.get("alpha_pvalue", bm.get("alpha_pvalue_original"))
                da_val = bm.get("deflated_alpha")
                ema = bm.get("expected_max_alpha")
                html_parts.append(
                    f"<tr><td>Benchmark {i}</td>"
                    f"<td class='metric'>{fmt_pct(alpha) if isinstance(alpha, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_num(beta) if isinstance(beta, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_num(corr) if isinstance(corr, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_num(pval) if isinstance(pval, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_num(da_val) if isinstance(da_val, (int, float)) else 'N/A'}</td>"
                    f"<td class='metric'>{fmt_num(ema) if isinstance(ema, (int, float)) else 'N/A'}</td>"
                    "</tr>"
                )
            html_parts.append("</table>")

    # Test resolution (minimum detectable effect): what the significance
    # statistics could have confirmed at the available sample size. A
    # measurement, not a correction — it changes no p-value and no verdict.
    tr = metrics.get("test_resolution")
    if isinstance(tr, dict):
        html_parts.append("<h2>Test Resolution (Minimum Detectable Effect)</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        tr_rows = [
            ("Test Observations", tr.get("n_test_observations"), str),
            ("Parameter Trials", tr.get("n_parameter_trials"), str),
            ("Benchmarks", tr.get("n_benchmarks"), str),
            ("Sharpe Status", tr.get("sharpe_status"), str),
            ("Min Detectable Sharpe", tr.get("min_detectable_sharpe"), fmt_num),
            ("Observed Ann. Sharpe", tr.get("observed_annualized_sharpe"), fmt_num),
            ("Sharpe Beyond Plausible Bound", tr.get("sharpe_beyond_plausible_bound"), str),
            ("Alpha Status", tr.get("alpha_status"), str),
            ("Min Detectable Alpha", tr.get("min_detectable_alpha"), fmt_pct),
            ("Observed Ann. Alpha", tr.get("observed_annualized_alpha"), fmt_pct),
            ("Alpha Beyond Plausible Bound", tr.get("alpha_beyond_plausible_bound"), str),
            ("Realized Ann. Volatility", tr.get("realized_annualized_volatility"), fmt_pct),
        ]
        for label, val, fmt in tr_rows:
            display = fmt(val) if val is not None else "N/A"
            html_parts.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
        if tr.get("message"):
            html_parts.append(f"<tr><td>Interpretation</td><td class='metric'>{tr.get('message')}</td></tr>")
        html_parts.append("</table>")

    # Analysis results: walk-forward, CPCV, Monte Carlo
    analysis = analysis_results or {}

    wf_results = analysis.get("walk_forward")
    if wf_results:
        wf_summary = wf_results.get("summary", {})
        html_parts.append("<h2>Walk-Forward Analysis</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        wf_metrics = [
            ("Number of Periods", "n_periods", fmt_num),
            ("Total OOS Return", "total_oos_return", fmt_pct),
            ("OOS Sharpe Ratio", "oos_sharpe", fmt_num),
            ("OOS Volatility", "oos_volatility", fmt_pct),
            ("OOS Win Rate", "win_rate_periods", fmt_pct),
            ("Avg Period Return", "avg_period_return", fmt_pct),
        ]
        for label, key, fmt in wf_metrics:
            if key in wf_summary:
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{fmt(wf_summary[key])}</td></tr>")
        # Market-impact capacity: surfaced in the summary when impact is
        # enabled and estimable; None/absent when impact is disabled or ADV
        # is not estimable (backward compatible — row omitted entirely).
        capacity = wf_summary.get("capacity")
        if capacity is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity (Notional)</td>"
                f"<td class='metric'>{fmt_num(capacity)}</td></tr>"
            )
        # Book-based capacity: the capacity implied by the trade sizes the
        # strategy actually executed out of sample (book pricing mode only).
        capacity_book = wf_summary.get("capacity_book")
        if capacity_book is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity (Notional, book-based)</td>"
                f"<td class='metric'>{fmt_num(capacity_book)}</td></tr>"
            )
        # Capacity trend: the worst capacity reading inside the sample. The
        # point-in-time row above only reads the last bar, so a liquidity
        # squeeze inside the sample is invisible to it.
        _wf_trend = wf_summary.get("capacity_trend") or {}
        _wf_min_capacity = _wf_trend.get("min_capacity")
        if _wf_min_capacity is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity Min (Notional)</td>"
                f"<td class='metric'>{fmt_num(_wf_min_capacity)}</td></tr>"
            )
        _wf_book_trend = wf_summary.get("capacity_book_trend") or {}
        _wf_min_capacity_book = _wf_book_trend.get("min_capacity")
        if _wf_min_capacity_book is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity Min (Notional, book-based)</td>"
                f"<td class='metric'>{fmt_num(_wf_min_capacity_book)}</td></tr>"
            )
        # Notional-weighted capacity: the ``max_impact * ADV_i / (coefficient
        # * dw_i^2)`` rule, consistent with the notional-weighted impact
        # charge. Reported alongside the book-based ``|dw|`` rule above in
        # book pricing mode; None (row omitted) for the square-root model,
        # for net-exposure pricing, or when no book is available.
        _wf_nw = wf_summary.get("capacity_notional_weighted")
        if _wf_nw is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity (Notional, notional-weighted)</td>"
                f"<td class='metric'>{fmt_num(_wf_nw)}</td></tr>"
            )
        _wf_nw_trend = wf_summary.get("capacity_notional_weighted_trend") or {}
        _wf_min_capacity_nw = _wf_nw_trend.get("min_capacity")
        if _wf_min_capacity_nw is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity Min (Notional, notional-weighted)</td>"
                f"<td class='metric'>{fmt_num(_wf_min_capacity_nw)}</td></tr>"
            )
        html_parts.append("</table>")

        # Panel book diagnostic for the walk-forward sample (aggregated over
        # the out-of-sample windows). Omitted when absent.
        html_parts.extend(
            book_diagnostic_section(
                wf_summary.get("book_diagnostic"),
                heading="Panel Book Diagnostic (Walk-Forward)",
            )
        )
        html_parts.extend(panel_pricing_section(wf_summary.get("panel_pricing")))

        periods = wf_results.get("periods", [])
        if periods:
            html_parts.append("<h3>Best Parameters Per Period</h3>")
            # The book-based capacity column is only added when at least one
            # window produced one (book pricing mode), so the default
            # tear sheet is unchanged.
            _show_book_capacity = any(
                p.get("capacity_book") is not None for p in periods
            )
            _book_capacity_header = (
                "<th>Capacity Book (Notional)</th>" if _show_book_capacity else ""
            )
            html_parts.append(
                "<table><tr><th>Period</th><th>Best Params</th>"
                "<th>In-Sample Sharpe</th><th>Capacity (Notional)</th>"
                "<th>Capacity Min (Notional)</th>"
                f"{_book_capacity_header}</tr>"
            )
            for i, p in enumerate(periods):
                params_str = _format_params(p.get("best_params"))
                sharpe_str = _fmt_sharpe(p.get("best_sharpe"))
                # Per-period capacity makes capacity degradation across
                # regimes visible; omitted (N/A) when impact is disabled or
                # ADV is not estimable.
                cap = p.get("capacity")
                cap_str = fmt_num(cap) if cap is not None else "N/A"
                # Per-period capacity trend: the worst liquidity reading
                # inside the period's test window (N/A when unavailable).
                _p_trend = p.get("capacity_trend") or {}
                _p_min_capacity = _p_trend.get("min_capacity")
                cap_min_str = (
                    fmt_num(_p_min_capacity) if _p_min_capacity is not None else "N/A"
                )
                _book_capacity_cell = ""
                if _show_book_capacity:
                    _cap_book = p.get("capacity_book")
                    _book_capacity_cell = (
                        f"<td class='metric'>"
                        f"{fmt_num(_cap_book) if _cap_book is not None else 'N/A'}"
                        f"</td>"
                    )
                html_parts.append(
                    f"<tr><td>{i + 1}</td><td>{params_str}</td>"
                    f"<td class='metric'>{sharpe_str}</td>"
                    f"<td class='metric'>{cap_str}</td>"
                    f"<td class='metric'>{cap_min_str}</td>"
                    f"{_book_capacity_cell}</tr>"
                )
            html_parts.append("</table>")

        wf_dsr = wf_summary.get("deflated_sharpe")
        if wf_dsr:
            html_parts.append("<h3>Walk-Forward Multiple-Testing Correction</h3>")
            html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
            wf_dsr_rows = [
                ("Deflated Sharpe Ratio", wf_dsr.get("deflated_sharpe_ratio"), lambda v: f"{v:.4f}"),
                ("P-Value", wf_dsr.get("p_value"), lambda v: f"{v:.4f}"),
                ("Expected Max Sharpe", wf_dsr.get("expected_max_sharpe"), lambda v: f"{v:.4f}"),
                ("Z-Score", wf_dsr.get("z_score"), lambda v: f"{v:.4f}"),
                ("Number of Trials", wf_dsr.get("n_trials"), lambda v: str(int(v))),
                ("Observations", wf_dsr.get("n_observations"), lambda v: str(int(v))),
            ]
            for label, val, fmt in wf_dsr_rows:
                display = fmt(val) if val is not None else "N/A"
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
            html_parts.append("</table>")

        # Walk-Forward Regime Analysis: disclose regime-dependent performance
        # for the walk-forward out-of-sample windows, so the aggregate OOS
        # result is not read as a single number without regime context.
        html_parts.extend(
            regime_analysis_section(wf_summary.get("regime_analysis"))
        )
        # Walk-Forward Regime Robustness: the classification of whether the
        # OOS edge is diversified or concentrated, rendered next to the
        # Regime Analysis so the verdict is legible without reading the
        # per-regime table. Omitted when absent.
        html_parts.extend(
            regime_robustness_section(wf_summary.get("regime_robustness"))
        )

    # Data provenance: surface source path, checksum, date range, filters,
    # transformations, and validation outcome so each tear sheet is
    # traceable to its input. Handles the single-asset (flat dict) and
    # per-symbol panel (dict of {symbol: prov_dict}) provenance forms, and
    # also surfaces the point-in-time validation outcome captured at the
    # results level (not inside the DataProvenance dict itself).
    data_prov = results.get("data_provenance")
    pit_val = results.get("point_in_time_validation")
    # Bias-controls engagement flag (point-in-time validation, survivorship
    # screening, and multiple-testing deflation). Mirrors the JSON summary
    # key so the HTML tear sheet is traceable to the same signal.
    bias_flag = results.get("bias_controls_engaged")
    if bias_flag is None:
        # Fall back to the analysis-result summaries (walk-forward / CPCV /
        # Monte Carlo) when the flag was recorded there rather than at the
        # top-level results dict.
        for _analysis in (analysis or {}).values():
            if isinstance(_analysis, dict) and isinstance(_analysis.get("summary"), dict):
                bias_flag = _analysis["summary"].get("bias_controls_engaged")
                if bias_flag is not None:
                    break
    if data_prov or pit_val or bias_flag is not None or isinstance(results.get("train_val_test_split"), dict):
        html_parts.append("<h2>Data Provenance</h2>")
        html_parts.append("<table><tr><th>Field</th><th>Value</th></tr>")

        prov_fields = [
            "source_path", "load_timestamp", "file_format", "file_size_bytes",
            "symbol_filter", "start_date_filter", "end_date_filter",
            "date_range_original", "date_range_final", "original_shape",
            "final_shape", "columns_original", "columns_final",
            "validation_passed", "validation_messages",
            "transformations_applied", "checksum",
        ]

        # Per-symbol panel provenance: dict of {symbol: prov_dict}
        first_val = next(iter(data_prov.values()), None) if data_prov else None
        is_panel = (
            isinstance(data_prov, dict)
            and isinstance(first_val, dict)
            and "source_path" in first_val
        )
        if is_panel:
            for sym, prov in data_prov.items():
                for field in prov_fields:
                    if field in prov:
                        html_parts.append(
                            f"<tr><td>{sym} / {field}</td><td class='metric'>{_fmt_prov(prov[field])}</td></tr>"
                        )
        elif isinstance(data_prov, dict):
            for field in prov_fields:
                if field in data_prov:
                    html_parts.append(
                        f"<tr><td>{field}</td><td class='metric'>{_fmt_prov(data_prov[field])}</td></tr>"
                    )

        if pit_val is not None:
            for field in ["passed", "violations", "warnings"]:
                if field in pit_val:
                    html_parts.append(
                        f"<tr><td>point_in_time / {field}</td><td class='metric'>{_fmt_prov(pit_val[field])}</td></tr>"
                    )

        if bias_flag is not None:
            html_parts.append(
                f"<tr><td>bias_controls_engaged</td>"
                f"<td class='metric'>{_fmt_prov(bool(bias_flag))}</td></tr>"
            )

        # The chronological train/validation/test split the run was executed
        # on, with the executable separation invariant, so a split result is
        # never quoted without saying which split it is and whether the three
        # splits were pairwise disjoint and ordered.
        _split = results.get("train_val_test_split")
        if isinstance(_split, dict):
            for field in [
                "train_start", "train_end", "val_start", "val_end",
                "test_start", "test_end", "train_size", "val_size",
                "test_size", "train_frac", "val_frac", "test_frac",
            ]:
                if field in _split:
                    html_parts.append(
                        f"<tr><td>train_val_test_split / {field}</td>"
                        f"<td class='metric'>{_fmt_prov(_split[field])}</td></tr>"
                    )
            _sep = _split.get("separation_check")
            if isinstance(_sep, dict):
                for field in ["disjoint", "chronological", "train_val_overlap",
                              "val_test_overlap", "train_test_overlap"]:
                    if field in _sep:
                        html_parts.append(
                            f"<tr><td>train_val_test_split / separation_check / {field}</td>"
                            f"<td class='metric'>{_fmt_prov(_sep[field])}</td></tr>"
                        )

        html_parts.append("</table>")

    # Survivorship-bias detection artifact (multi-symbol panels). Threaded
    # onto results["survivorship_bias"] by the run_backtest CLI path; the
    # tear sheet surfaces it so a panel backtest is traceable to the
    # entered/exited/insufficient/gap analysis that flagged universe
    # selection risk. Rendered in its own section so it appears even when
    # no data provenance / point-in-time / bias-controls artifacts are
    # present (the common case for a panel backtest run without --validate-point-in-time).
    surv = results.get("survivorship_bias")
    if isinstance(surv, dict):
        html_parts.append("<h2>Survivorship Bias Detection</h2>")
        html_parts.append("<table><tr><th>Field</th><th>Value</th></tr>")
        for field in [
            "bias_score", "surviving_symbols", "entered_symbols",
            "exited_symbols", "insufficient_data", "large_gaps",
        ]:
            if field in surv:
                html_parts.append(
                    f"<tr><td>{field}</td>"
                    f"<td class='metric'>{_fmt_prov(surv[field])}</td></tr>"
                )
        html_parts.append("</table>")

    cpcv_results = analysis.get("cpcv")
    if cpcv_results:
        cpcv_summary = cpcv_results.get("summary", {})
        html_parts.append("<h2>CPCV Analysis</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        cpcv_metrics = [
            ("Number of Folds", "n_folds", fmt_num),
            ("Total OOS Return", "total_oos_return", fmt_pct),
            ("OOS Sharpe Ratio", "oos_sharpe", fmt_num),
            ("OOS Volatility", "oos_volatility", fmt_pct),
            ("OOS Win Rate", "win_rate_folds", fmt_pct),
            ("Avg Fold Return", "avg_fold_return", fmt_pct),
            ("Avg Parameter Stability", "avg_param_stability", fmt_pct),
            ("Overfitting Risk", "overfitting_risk", lambda v: "unknown" if v is None else str(v)),
        ]
        for label, key, fmt in cpcv_metrics:
            if key in cpcv_summary:
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{fmt(cpcv_summary[key])}</td></tr>")
        # Market-impact capacity (surfaced in the summary when impact is
        # enabled and estimable; row omitted when impact is disabled or ADV
        # is not estimable — backward compatible).
        cpcv_capacity = cpcv_summary.get("capacity")
        if cpcv_capacity is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity (Notional)</td>"
                f"<td class='metric'>{fmt_num(cpcv_capacity)}</td></tr>"
            )
        # Capacity trend: the worst capacity reading inside the sample (the
        # point-in-time row above only reads the last bar).
        _cpcv_trend = cpcv_summary.get("capacity_trend") or {}
        _cpcv_min_capacity = _cpcv_trend.get("min_capacity")
        if _cpcv_min_capacity is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity Min (Notional)</td>"
                f"<td class='metric'>{fmt_num(_cpcv_min_capacity)}</td></tr>"
            )
        # Book-based capacity: the capacity implied by the trade sizes the
        # strategy actually executed out of sample (book pricing mode only).
        cpcv_capacity_book = cpcv_summary.get("capacity_book")
        if cpcv_capacity_book is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity (Notional, book-based)</td>"
                f"<td class='metric'>{fmt_num(cpcv_capacity_book)}</td></tr>"
            )
        _cpcv_book_trend = cpcv_summary.get("capacity_book_trend") or {}
        _cpcv_min_capacity_book = _cpcv_book_trend.get("min_capacity")
        if _cpcv_min_capacity_book is not None:
            html_parts.append(
                f"<tr><td>Strategy Capacity Min (Notional, book-based)</td>"
                f"<td class='metric'>{fmt_num(_cpcv_min_capacity_book)}</td></tr>"
            )
        html_parts.append("</table>")

        # Panel book diagnostic for the CPCV sample (aggregated over the
        # out-of-sample folds). Omitted when absent.
        html_parts.extend(
            book_diagnostic_section(
                cpcv_summary.get("book_diagnostic"),
                heading="Panel Book Diagnostic (CPCV)",
            )
        )
        html_parts.extend(panel_pricing_section(cpcv_summary.get("panel_pricing")))

        param_stability = cpcv_results.get("param_stability", {})
        if param_stability:
            html_parts.append("<h3>Parameter Stability</h3>")
            html_parts.append("<table><tr><th>Parameter</th><th>Unique Values</th><th>Most Common</th><th>Stability Ratio</th></tr>")
            for name, stats in param_stability.items():
                if isinstance(stats, dict):
                    html_parts.append(
                        f"<tr><td>{name}</td><td>{stats.get('unique_values', 'N/A')}</td>"
                        f"<td>{stats.get('most_common', 'N/A')}</td>"
                        f"<td class='metric'>{fmt_pct(stats.get('stability_ratio', 0))}</td></tr>"
                    )
            html_parts.append("</table>")

        folds = cpcv_results.get("folds", [])
        if folds:
            html_parts.append("<h3>Best Parameters Per Fold</h3>")
            # The book-based capacity column is only added when at least one
            # fold produced one (book pricing mode), so the default tear
            # sheet is unchanged.
            _show_book_capacity = any(
                f.get("capacity_book") is not None for f in folds
            )
            _book_capacity_header = (
                "<th>Capacity Book (Notional)</th>" if _show_book_capacity else ""
            )
            html_parts.append(
                "<table><tr><th>Fold</th><th>Best Params</th>"
                "<th>Best Sharpe</th><th>Capacity (Notional)</th>"
                "<th>Capacity Min (Notional)</th>"
                f"{_book_capacity_header}</tr>"
            )
            for f in folds:
                params_str = _format_params(f.get("best_params"))
                sharpe_str = _fmt_sharpe(f.get("best_sharpe"))
                # Per-fold capacity makes capacity degradation across
                # folds/regimes visible; omitted (N/A) when impact is
                # disabled or ADV is not estimable.
                cap = f.get("capacity")
                cap_str = fmt_num(cap) if cap is not None else "N/A"
                # Per-fold capacity trend: the worst liquidity reading inside
                # the fold's test window (N/A when unavailable).
                _f_trend = f.get("capacity_trend") or {}
                _f_min_capacity = _f_trend.get("min_capacity")
                cap_min_str = (
                    fmt_num(_f_min_capacity) if _f_min_capacity is not None else "N/A"
                )
                _book_capacity_cell = ""
                if _show_book_capacity:
                    _cap_book = f.get("capacity_book")
                    _book_capacity_cell = (
                        f"<td class='metric'>"
                        f"{fmt_num(_cap_book) if _cap_book is not None else 'N/A'}"
                        f"</td>"
                    )
                html_parts.append(
                    f"<tr><td>{f.get('fold', '?')}</td><td>{params_str}</td>"
                    f"<td class='metric'>{sharpe_str}</td>"
                    f"<td class='metric'>{cap_str}</td>"
                    f"<td class='metric'>{cap_min_str}</td>"
                    f"{_book_capacity_cell}</tr>"
                )
            html_parts.append("</table>")

        cpcv_dsr = cpcv_summary.get("deflated_sharpe")
        if cpcv_dsr:
            html_parts.append("<h3>CPCV Multiple-Testing Correction</h3>")
            html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
            cpcv_dsr_rows = [
                ("Deflated Sharpe Ratio", cpcv_dsr.get("deflated_sharpe_ratio"), lambda v: f"{v:.4f}"),
                ("P-Value", cpcv_dsr.get("p_value"), lambda v: f"{v:.4f}"),
                ("Expected Max Sharpe", cpcv_dsr.get("expected_max_sharpe"), lambda v: f"{v:.4f}"),
                ("Number of Trials", cpcv_dsr.get("n_trials"), lambda v: str(int(v))),
            ]
            for label, val, fmt in cpcv_dsr_rows:
                display = fmt(val) if val is not None else "N/A"
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{display}</td></tr>")
            html_parts.append("</table>")

        # CPCV Regime Analysis: disclose regime-dependent performance for
        # the CPCV out-of-sample folds.
        html_parts.extend(
            regime_analysis_section(cpcv_summary.get("regime_analysis"))
        )
        # CPCV Regime Robustness: the classification of whether the OOS
        # edge is diversified or concentrated, rendered next to the
        # Regime Analysis. Omitted when absent.
        html_parts.extend(
            regime_robustness_section(cpcv_summary.get("regime_robustness"))
        )

    mc_results = analysis.get("monte_carlo")
    if mc_results:
        html_parts.append("<h2>Monte Carlo Simulation</h2>")
        html_parts.append("<table><tr><th>Metric</th><th>Value</th></tr>")
        for label, key, fmt in [
            ("Number of Simulations", "n_simulations", fmt_num),
            ("Base Observations", "base_observations", fmt_num),
            ("Probability of Ruin", "probability_of_ruin", fmt_pct),
            ("Ruin Threshold", "ruin_threshold", fmt_pct),
        ]:
            if key in mc_results and mc_results[key] is not None:
                html_parts.append(f"<tr><td>{label}</td><td class='metric'>{fmt(mc_results[key])}</td></tr>")
        html_parts.append("</table>")

        cis = mc_results.get("confidence_intervals", {})
        if cis:
            html_parts.append("<h3>Confidence Intervals</h3>")
            html_parts.append("<table><tr><th>Metric</th><th>90%</th><th>95%</th><th>99%</th></tr>")
            for metric, level_cis in cis.items():
                cells = []
                for level in [0.90, 0.95, 0.99]:
                    ci = level_cis.get(level)
                    if ci and len(ci) == 2:
                        cells.append(f"[{ci[0]:.4f}, {ci[1]:.4f}]")
                    else:
                        cells.append("N/A")
                html_parts.append(f"<tr><td>{metric}</td><td>{cells[0]}</td><td>{cells[1]}</td><td>{cells[2]}</td></tr>")
            html_parts.append("</table>")

        mc_summary = mc_results.get("summary", {})
        if mc_summary:
            html_parts.append("<h3>Metric Distributions</h3>")
            html_parts.append("<table><tr><th>Metric</th><th>Mean</th><th>Std</th><th>Median</th><th>Min</th><th>Max</th></tr>")
            for metric, stats in mc_summary.items():
                if isinstance(stats, dict):
                    cells = []
                    for field in ["mean", "std", "median", "min", "max"]:
                        v = stats.get(field)
                        if isinstance(v, (int, float, np.floating)) and np.isfinite(float(v)):
                            cells.append(f"{float(v):.4f}")
                        else:
                            cells.append("N/A")
                    html_parts.append(f"<tr><td>{metric}</td>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            html_parts.append("</table>")

        # Monte Carlo Regime Analysis: disclose regime-dependent performance
        # for the base strategy returns used in the simulation.
        html_parts.extend(
            regime_analysis_section(mc_summary.get("regime_analysis"))
        )
        # Monte Carlo Regime Robustness: the classification of whether the
        # base edge is diversified or concentrated, rendered next to the
        # Regime Analysis. Omitted when absent.
        html_parts.extend(
            regime_robustness_section(mc_summary.get("regime_robustness"))
        )

    # Generate plots if matplotlib is available
    plot_files = []
    if save_plots:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt

            # Parameter sensitivity heatmap (from parameter_optimization results)
            param_opt_results = results.get("parameter_optimization")
            if param_opt_results:
                # Detect the two varying parameters
                all_params = [r.get("params", {}) for r in param_opt_results]
                param_names = set()
                for p in all_params:
                    param_names.update(p.keys())
                varying_params = []
                for name in param_names:
                    values = set(p.get(name) for p in all_params if name in p)
                    if len(values) > 1:
                        varying_params.append(name)

                if len(varying_params) == 2:
                    param_x, param_y = varying_params[0], varying_params[1]
                    heatmap_path = output_dir / "parameter_heatmap.png"
                    fig = generate_parameter_heatmap(
                        param_opt_results,
                        param_x=param_x,
                        param_y=param_y,
                        metric="sharpe_ratio",
                        save_path=heatmap_path,
                    )
                    if fig is not None:
                        plt.close(fig)
                        plot_files.append(heatmap_path)

            if returns is not None:
                # Equity curve plot
                if equity_values is not None:
                    fig, ax = plt.subplots(figsize=(12, 4))
                    ax.plot(equity_values.index, equity_values.values)
                    ax.set_title("Equity Curve")
                    ax.set_ylabel("Portfolio Value")
                    ax.set_xlabel("Date")
                    ax.grid(True, alpha=0.3)
                    plt.tight_layout()
                    equity_path = output_dir / "equity_curve.png"
                    plt.savefig(equity_path, dpi=150)
                    plt.close()
                    plot_files.append(equity_path)

                # Returns distribution
                fig, ax = plt.subplots(figsize=(10, 4))
                ax.hist(returns.values, bins=50, alpha=0.7, edgecolor="black")
                ax.axvline(returns.mean(), color="red", linestyle="--", label=f"Mean: {returns.mean():.4f}")
                ax.set_title("Return Distribution")
                ax.set_xlabel("Returns")
                ax.set_ylabel("Frequency")
                ax.legend()
                ax.grid(True, alpha=0.3)
                plt.tight_layout()
                dist_path = output_dir / "returns_distribution.png"
                plt.savefig(dist_path, dpi=150)
                plt.close()
                plot_files.append(dist_path)

                # Monte Carlo equity curve fan chart
                mc_results = analysis.get("monte_carlo")
                if mc_results and mc_results.get("simulated_equity_curves"):
                    mc_curves = mc_results["simulated_equity_curves"]
                    valid_curves = [
                        c for c in mc_curves
                        if isinstance(c, (pd.Series, pd.DataFrame))
                        and len(c.dropna()) > 0
                    ]
                    if valid_curves:
                        try:
                            curve_series = []
                            for c in valid_curves:
                                if isinstance(c, pd.DataFrame):
                                    c = c.iloc[:, 0]
                                curve_series.append(c)
                            curve_df = pd.concat(curve_series, axis=1)
                            if not curve_df.empty:
                                fig, ax = plt.subplots(figsize=(12, 4))
                                percentiles = [5, 25, 50, 75, 95]
                                bands = {
                                    p: curve_df.quantile(p / 100, axis=1)
                                    for p in percentiles
                                }
                                ax.fill_between(
                                    curve_df.index, bands[5], bands[95],
                                    alpha=0.2, color="steelblue", label="90% CI",
                                )
                                ax.fill_between(
                                    curve_df.index, bands[25], bands[75],
                                    alpha=0.3, color="steelblue", label="50% CI",
                                )
                                ax.plot(curve_df.index, bands[50], color="steelblue",
                                        label="Median", linewidth=1.5)
                                ax.set_title("Monte Carlo Equity Curve Distribution")
                                ax.set_ylabel("Normalized Equity")
                                ax.set_xlabel("Date")
                                ax.legend()
                                ax.grid(True, alpha=0.3)
                                plt.tight_layout()
                                mc_path = output_dir / "monte_carlo_equity_curve.png"
                                plt.savefig(mc_path, dpi=150, bbox_inches="tight")
                                plt.close()
                                plot_files.append(mc_path)
                        except Exception as e:
                            import traceback; traceback.print_exc()

                # Walk-forward equity curve plot
                wf_results = analysis.get("walk_forward")
                if wf_results and wf_results.get("oos_returns") is not None:
                    wf_oos_returns = wf_results["oos_returns"]
                    if isinstance(wf_oos_returns, pd.Series) and len(wf_oos_returns) > 0:
                        try:
                            wf_equity = (1 + wf_oos_returns).cumprod() * 100000
                            fig, ax = plt.subplots(figsize=(12, 4))
                            ax.plot(wf_equity.index, wf_equity.values, color="darkgreen")
                            ax.set_title("Walk-Forward Out-of-Sample Equity Curve")
                            ax.set_ylabel("Portfolio Value")
                            ax.set_xlabel("Date")
                            ax.grid(True, alpha=0.3)
                            plt.tight_layout()
                            wf_path = output_dir / "walk_forward_equity_curve.png"
                            plt.savefig(wf_path, dpi=150)
                            plt.close()
                            plot_files.append(wf_path)
                        except Exception as e:
                            import traceback; traceback.print_exc()

                # CPCV equity curve plot
                cpcv_results = analysis.get("cpcv")
                if cpcv_results and cpcv_results.get("oos_returns") is not None:
                    cpcv_oos_returns = cpcv_results["oos_returns"]
                    if isinstance(cpcv_oos_returns, pd.Series) and len(cpcv_oos_returns) > 0:
                        try:
                            cpcv_equity = (1 + cpcv_oos_returns).cumprod() * 100000
                            fig, ax = plt.subplots(figsize=(12, 4))
                            ax.plot(cpcv_equity.index, cpcv_equity.values, color="darkorange")
                            ax.set_title("CPCV Out-of-Sample Equity Curve")
                            ax.set_ylabel("Portfolio Value")
                            ax.set_xlabel("Date")
                            ax.grid(True, alpha=0.3)
                            plt.tight_layout()
                            cpcv_path = output_dir / "cpcv_equity_curve.png"
                            plt.savefig(cpcv_path, dpi=150)
                            plt.close()
                            plot_files.append(cpcv_path)
                        except Exception as e:
                            import traceback; traceback.print_exc()

        except ImportError:
            pass  # matplotlib not available, skip plots

    # Add plot images to HTML
    for plot_path in plot_files:
        rel_path = plot_path.name
        html_parts.append(
            f"<div class='chart'><img src='{rel_path}' alt='{plot_path.stem}'></div>"
        )

    # Close HTML
    html_parts.append("""
</div>
</body>
</html>
""")

    # Write HTML file
    html_path = output_dir / "tear_sheet.html"
    with open(html_path, "w") as f:
        f.write("\n".join(html_parts))

    # Also write a JSON summary
    summary_path = output_dir / "tear_sheet_summary.json"
    # Plot paths are stored relative to the output directory, not absolute:
    # an absolute path embeds the caller's working directory, so two runs of
    # the same backtest from different directories produced different
    # tear_sheet_summary.json even though every number in them was identical.
    summary = {
        "symbol": symbol,
        "strategy": strategy_name,
        # _json_safe maps the inf sentinels in sortino/omega/tail/calmar
        # to None so the summary is strict JSON (json.dump would
        # otherwise emit the non-standard Infinity token).
        "metrics": _json_safe({k: v for k, v in metrics.items() if isinstance(v, (str, int, float, bool, type(None)))}),
        "plot_files": [p.name for p in plot_files],
    }
    # The Deflated Sharpe Ratio is a dict, so it is filtered out of
    # the scalar-only `metrics` field above; surface it explicitly.
    if "deflated_sharpe" in metrics:
        summary["deflated_sharpe"] = metrics["deflated_sharpe"]
    # Probabilistic Sharpe Ratio is a dict (single-strategy Sharpe
    # significance, not a multiple-testing correction); surface explicitly.
    if "probabilistic_sharpe" in metrics:
        summary["probabilistic_sharpe"] = _json_safe(metrics["probabilistic_sharpe"])
    # The aggregate Deflated Alpha Ratio (multiple-benchmark correction) is a
    # dict, so it is likewise filtered out of the scalar-only `metrics` field;
    # surface it explicitly so the run_backtest CLI tear sheet carries the same
    # aggregate correction the walk-forward / CPCV / OOS summaries emit.
    if "deflated_alpha" in metrics:
        summary["deflated_alpha"] = _json_safe(metrics["deflated_alpha"])
    # Panel book diagnostic: a dict, so it is filtered out of the
    # scalar-only `metrics` field above; surface it explicitly so the JSON
    # summary carries the same measurement as the HTML section.
    _book_diag_json = results.get("book_diagnostic")
    if not isinstance(_book_diag_json, dict):
        _book_diag_json = metrics.get("book_diagnostic")
    if isinstance(_book_diag_json, dict):
        summary["book_diagnostic"] = _json_safe(_book_diag_json)
    # The book-based capacity trend is a dict, so it is filtered out of the
    # scalar-only `metrics` field above; surface it explicitly so the JSON
    # summary carries the same distribution the HTML rows show.
    _capacity_book_trend = metrics.get("capacity_book_trend")
    if isinstance(_capacity_book_trend, dict):
        summary["capacity_book_trend"] = _json_safe(_capacity_book_trend)
    # The panel pricing convention that produced the reported P&L. A panel
    # return is not interpretable without it: the net-exposure and book
    # conventions can differ by more than the transaction costs.
    _panel_pricing = results.get("panel_pricing")
    if _panel_pricing is None:
        _panel_pricing = (results.get("config") or {}).get("panel_pricing_effective")
    if _panel_pricing is not None:
        summary["panel_pricing"] = _panel_pricing

    # Surface the chronological train/validation/test split the run was
    # executed on, including the executable separation invariant
    # (`separation_check`), so a split result can never be read without
    # knowing which split it is and whether the splits were disjoint.
    _split = results.get("train_val_test_split")
    if isinstance(_split, dict):
        summary["train_val_test_split"] = _json_safe(_split)

    # Surface analysis results in the JSON summary (JSON-safe extraction only).
    if analysis:
        wf = analysis.get("walk_forward")
        if wf:
            summary["walk_forward"] = {
                "summary": _json_safe(wf.get("summary", {})),
                "best_params_per_period": _json_safe(wf.get("best_params_per_period", [])),
            }
        cpcv = analysis.get("cpcv")
        if cpcv:
            summary["cpcv"] = {
                "summary": _json_safe(cpcv.get("summary", {})),
                "param_stability": _json_safe(cpcv.get("param_stability", {})),
                "best_params_per_fold": _json_safe(cpcv.get("best_params_per_fold", [])),
            }
        mc = analysis.get("monte_carlo")
        if mc:
            summary["monte_carlo"] = {
                "summary": _json_safe(mc.get("summary", {})),
                "confidence_intervals": _json_safe(mc.get("confidence_intervals", {})),
                "probability_of_ruin": mc.get("probability_of_ruin"),
                "ruin_threshold": mc.get("ruin_threshold"),
                "n_simulations": mc.get("n_simulations"),
                "base_observations": mc.get("base_observations"),
            }

    # Surface the per-benchmark Deflated Alpha metrics in the JSON summary
    # when 2+ benchmarks were tested (the canonical multiple-testing
    # correction). ``calculate_metrics`` only emits the ``benchmark_N_*``
    # prefixed scalar keys for the run_backtest CLI path, so reconstruct the
    # per-benchmark dicts here (mirroring the HTML reconstruction below) and
    # expose them as ``benchmark_metrics`` — the same key the walk-forward /
    # CPCV / OOS summaries use, so downstream consumers see one shape.
    # Omitted when fewer than 2 benchmarks are present, exactly as the
    # walk-forward path does (single-benchmark runs keep the non-prefixed
    # ``alpha`` / ``beta`` / ``correlation_with_benchmark`` keys).
    bench_metrics_list = _extract_benchmark_metrics(metrics)
    # Associate each benchmark_metrics row with its provenance so downstream
    # consumers can trace corrected alpha/deflated alpha back to the exact
    # benchmark file/checksum without relying on list order alone.
    bp = results.get("benchmark_provenance")
    if bp is not None and isinstance(bench_metrics_list, list) and bench_metrics_list:
        if not isinstance(bp, list):
            bp_list = [bp]
        else:
            bp_list = bp
        prov_dicts = []
        for p in bp_list:
            prov_dicts.append(p.to_dict() if hasattr(p, "to_dict") else (p if isinstance(p, dict) else p))
        if len(prov_dicts) == len(bench_metrics_list):
            for row, prov in zip(bench_metrics_list, prov_dicts):
                if isinstance(row, dict):
                    row["benchmark_provenance"] = prov
    if len(bench_metrics_list) >= 2:
        summary["benchmark_metrics"] = _json_safe(bench_metrics_list)

    # Surface data provenance and point-in-time validation outcome in JSON
    # summary, if present (backward compatible: omitted when absent).
    if results.get("data_provenance"):
        summary["data_provenance"] = _json_safe(results["data_provenance"])
    # Surface benchmark provenance (full list when multiple, single dict when one).
    bp = results.get("benchmark_provenance")
    if bp is not None:
        if isinstance(bp, list):
            if len(bp) == 1:
                p = bp[0]
                summary["benchmark_provenance"] = _json_safe(p.to_dict() if hasattr(p, "to_dict") else p)
            else:
                summary["benchmark_provenance"] = _json_safe([p.to_dict() if hasattr(p, "to_dict") else p for p in bp])
        elif hasattr(bp, "to_dict"):
            summary["benchmark_provenance"] = _json_safe(bp.to_dict())
        else:
            # If it's already a dict/list, preserve appropriate shape? but dict means single
            summary["benchmark_provenance"] = _json_safe(bp)
    if results.get("point_in_time_validation"):
        summary["point_in_time_validation"] = _json_safe(
            results["point_in_time_validation"]
        )
    # Survivorship-bias detection artifact (multi-symbol panels). Threaded
    # onto results["survivorship_bias"] by the run_backtest CLI path; the
    # tear-sheet JSON carries it so a panel backtest is traceable to the
    # entered/exited/insufficient/gap analysis that flagged universe
    # selection risk. Omitted when absent (backward compatible).
    if results.get("survivorship_bias"):
        summary["survivorship_bias"] = _json_safe(results["survivorship_bias"])
    # Surface regime-dependent performance analysis so the tear-sheet JSON
    # carries the same regime disclosure as the HTML section. Omitted when
    # absent (backward compatible).
    if results.get("regime_analysis"):
        summary["regime_analysis"] = _json_safe(results["regime_analysis"])
    if results.get("regime_robustness") is not None:
        summary["regime_robustness"] = _json_safe(results["regime_robustness"])
    # Bias-controls engagement flag (PIT + deflation controls). Mirrors the
    # walk-forward / CPCV / Monte Carlo summaries so the tear-sheet JSON is
    # traceable to the same signal; omitted when absent (backward compatible).
    bias_flag = results.get("bias_controls_engaged")
    if bias_flag is None:
        for _analysis in (analysis or {}).values():
            if isinstance(_analysis, dict) and isinstance(_analysis.get("summary"), dict):
                bias_flag = _analysis["summary"].get("bias_controls_engaged")
                if bias_flag is not None:
                    break
    if bias_flag is not None:
        summary["bias_controls_engaged"] = bool(bias_flag)

    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"Tear sheet saved to: {html_path}")
    print(f"Summary saved to: {summary_path}")
    return str(html_path)


def compute_capacity_frontier(
    measured: dict, trend_threshold: float = 0.5
) -> dict:
    """
    Compute the capacity decision-threshold frontier from a capacity measurement.

    Pure-Python helper used by capacity reporting. Given a `measured` dict with
    the basket- and book-based capacity point estimates, returns the binding
    aggregates, the continuous frontier (strict `>` comparisons), the
    per-criterion flip thresholds, and whether impact is the binding constraint.

    Args:
        measured: dict with keys
            - `final_capacity` (float|None): basket-based final capacity.
            - `final_capacity_book` (float|None): book-based final capacity.
            - `oos_min_capacity` (float|None): worst out-of-sample capacity.
            - `oos_min_capacity_book` (float|None): worst OOS book capacity.
            - `capacity_trend` (dict|None): with `min_to_median_ratio`.
            - `impact_capacity`, `participation_capacity`, `binding_asset` (optional).
        trend_threshold: fixed trend criterion (not swept; independent of thresholds).

    Returns:
        dict with `binding`, `continuous_frontier`, `grid_rule`,
        `per_criterion_flip_thresholds`, `impact_binding`, `trend_criterion`.
        Missing/inestimable capacities are reported as None (never treated as a
        pass); a None binding aggregate yields a None frontier bound.
    """

    def _bind(*values):
        """Binding aggregate = min of non-None values, or None if all None."""
        vals = [v for v in values if isinstance(v, (int, float))]
        return min(vals) if vals else None

    final_capacity = measured.get("final_capacity")
    final_capacity_book = measured.get("final_capacity_book")
    oos_min_capacity = measured.get("oos_min_capacity")
    oos_min_capacity_book = measured.get("oos_min_capacity_book")

    binding_final = _bind(final_capacity, final_capacity_book)
    binding_oos = _bind(oos_min_capacity, oos_min_capacity_book)

    trend = measured.get("capacity_trend") or {}
    min_to_median = trend.get("min_to_median_ratio")
    if min_to_median is None:
        min_to_median = measured.get("trend_min_to_median_ratio")

    impact_capacity = measured.get("impact_capacity")
    participation_capacity = measured.get("participation_capacity")
    impact_binding = None
    if isinstance(impact_capacity, (int, float)) and isinstance(
        participation_capacity, (int, float)
    ):
        impact_binding = impact_capacity < participation_capacity

    flip_thresholds = {
        "final_capacity_gt_threshold": {
            "flips_at": final_capacity,
            "passes_when": "T_final < final_capacity",
        },
        "final_capacity_book_gt_threshold": {
            "flips_at": final_capacity_book,
            "passes_when": "T_final < final_capacity_book",
        },
        "oos_min_capacity_gt_threshold": {
            "flips_at": oos_min_capacity,
            "passes_when": "T_oos_min < oos_min_capacity",
        },
        "oos_min_capacity_book_gt_threshold": {
            "flips_at": oos_min_capacity_book,
            "passes_when": "T_oos_min < oos_min_capacity_book",
        },
        "capacity_trend_min_to_median_gt_threshold": {
            "flips_at": None,
            "passes_when": (
                f"fixed: {min_to_median} > {trend_threshold}; "
                "the swept thresholds do not enter this criterion"
            )
            if isinstance(min_to_median, (int, float))
            else "N/A: min_to_median_ratio not reported",
        },
    }

    return {
        "binding": {
            "final_capacity": binding_final,
            "final_capacity_book": binding_final,
            "oos_min_capacity": binding_oos,
            "oos_min_capacity_book": binding_oos,
            "note": "binding aggregate for T_final is min(final_capacity, final_capacity_book); "
            "for T_oos_min it is min(oos_min_capacity, oos_min_capacity_book)",
        },
        "continuous_frontier": {
            "rule": "SUPPORTED requires T_final < binding_final and T_oos_min < binding_oos, "
            "with the trend criterion independent of thresholds",
            "t_final_max_exclusive": binding_final,
            "t_oos_min_max_exclusive": binding_oos,
            "strict": True,
        },
        "grid_rule": "a grid point is SUPPORTED only when T_final < binding_final and "
        "T_oos_min < binding_oos and the fixed trend criterion passes",
        "per_criterion_flip_thresholds": flip_thresholds,
        "impact_binding": impact_binding,
        "binding_asset": measured.get("binding_asset"),
        "trend_criterion": {
            "threshold": trend_threshold,
            "min_to_median_ratio": min_to_median,
            "passes": (
                min_to_median > trend_threshold
                if isinstance(min_to_median, (int, float))
                else None
            ),
        },
    }


def _impact_grid_range_problems(result: dict) -> list[str]:
    """Return problems with the impact-grid range block, or [] if acceptable.

    The range must be either embedded in the current measurement
    (``used_in_measurement`` true with min/max/arms) or an explicitly labeled
    prior-context cross-reference (``prior_context`` with a source path and
    SHA-256). A bare min/max block that does not say which it is does not
    satisfy the convention: readers must be able to tell a new measurement
    from a cited prior one.
    """
    summary = result.get("summary") or {}
    block = (
        result.get("impact_grid_range")
        or summary.get("impact_grid_range")
        or result.get("impact_grid_range_summary")
        or summary.get("impact_grid_range_summary")
    )
    if not isinstance(block, dict):
        arms = result.get("arms")
        if (
            isinstance(arms, list)
            and len(arms) >= 2
            and all(
                isinstance(arm, dict)
                and isinstance(
                    (arm.get("capacity_analysis") or {}).get("final_capacity"),
                    (int, float),
                )
                for arm in arms
            )
        ):
            return []
        return ["impact-grid range of the capacity level"]

    problems: list[str] = []
    min_capacity = block.get("min_capacity")
    max_capacity = block.get("max_capacity")
    if not isinstance(min_capacity, (int, float)) or not isinstance(
        max_capacity, (int, float)
    ):
        problems.append("impact-grid range min/max capacity")
    elif min_capacity > max_capacity:
        problems.append("impact-grid range min > max")

    has_arm_labels = bool(block.get("min_arm") or block.get("max_arm"))
    arms = block.get("arms")
    if not has_arm_labels and not (isinstance(arms, list) and len(arms) >= 2):
        problems.append("impact-grid range min_arm/max_arm or arm list")

    if block.get("used_in_measurement") is True:
        return problems

    prior = block.get("prior_context")
    if not isinstance(prior, dict):
        problems.append(
            "impact-grid block must set used_in_measurement=true or carry a "
            "labeled prior_context with source path/sha256"
        )
        return problems

    source = prior.get("source")
    if isinstance(source, dict):
        source_path = source.get("path") or prior.get("source_path")
        source_sha = source.get("sha256") or prior.get("source_sha256")
    else:
        source_path = prior.get("source_path")
        source_sha = prior.get("source_sha256")
    if not source_path:
        problems.append("impact-grid prior context source path")
    if not source_sha:
        problems.append("impact-grid prior context source sha256")
    return problems


def _capacity_report_scopes(result: dict) -> list[dict]:
    """Return the reporting scopes for a capacity artifact.

    Single-arm artifacts expose one scope from ``summary``/``measured`` (or
    ``measured_a5``). Multi-arm artifacts expose one scope per arm, reading the
    arm's own ``measured``/``summary`` so a missing element is attributed to
    that arm rather than silently borrowing a neighbouring arm's values.
    """
    arms = result.get("arms")
    if isinstance(arms, list) and arms and any(
        isinstance(arm, dict) and ("measured" in arm or "summary" in arm)
        for arm in arms
    ):
        scopes: list[dict] = []
        for index, arm in enumerate(arms):
            label = f"arms[{index}]"
            if isinstance(arm, dict) and arm.get("arm"):
                label = f"{label} ({arm['arm']})"
            summary = arm.get("summary") if isinstance(arm, dict) else None
            measured = arm.get("measured") if isinstance(arm, dict) else None
            summary = summary if isinstance(summary, dict) else {}
            measured = measured if isinstance(measured, dict) else {}
            scopes.append(
                {
                    "label": label,
                    "summary": summary,
                    "measured": measured,
                    "locked": summary.get("locked_combo")
                    or (arm.get("locked_combo") if isinstance(arm, dict) else None),
                    "frontier": summary.get("frontier") or {},
                    "per_criterion_flip_thresholds": summary.get(
                        "per_criterion_flip_thresholds"
                    )
                    or {},
                }
            )
        return scopes

    summary = result.get("summary")
    measured = result.get("measured_a5") or result.get("measured")
    summary = summary if isinstance(summary, dict) else {}
    measured = measured if isinstance(measured, dict) else {}
    return [
        {
            "label": "result",
            "summary": summary,
            "measured": measured,
            "locked": summary.get("locked_combo") or result.get("locked_pair"),
            "frontier": summary.get("frontier") or {},
            "per_criterion_flip_thresholds": summary.get(
                "per_criterion_flip_thresholds"
            )
            or result.get("per_criterion_flip_thresholds")
            or {},
        }
    ]


def validate_capacity_reporting_convention(result: dict) -> list[str]:
    """
    Validate that a capacity result artifact reports the three convention elements.

    Returns a list of missing/absent field descriptions; an empty list means the
    artifact satisfies the convention. This is a structural check (presence of
    the required sections), not a verdict on the measured values.

    Single-arm artifacts are checked once. Multi-arm artifacts are checked per
    arm, so a missing point estimate, locked verdict, or frontier in any one arm
    is reported against that arm instead of being masked by a complete arm.

    Required:
        (a) point estimates at locked thresholds: final_capacity,
            final_capacity_book, oos_min_capacity, oos_min_capacity_book,
            plus a locked verdict / thresholds block.
        (b) threshold frontier: continuous_frontier (or equivalent binding
            aggregates + flip thresholds).
        (c) impact-grid range: a machine-readable block with min/max and arm labels,
        either embedded in the current measurement
        (``used_in_measurement=true``) or an explicitly labeled prior-context
        cross-reference (``prior_context`` with source path/sha256).
    """
    missing: list[str] = []

    for scope in _capacity_report_scopes(result):
        label = scope["label"]
        summary = scope["summary"]
        measured = scope["measured"]

        # (a) Point estimates at locked thresholds.
        for key in (
            "final_capacity",
            "final_capacity_book",
            "oos_min_capacity",
            "oos_min_capacity_book",
        ):
            if key not in measured and key not in summary:
                missing.append(f"{label} point estimate {key}")

        locked = scope["locked"]
        if not locked:
            missing.append(f"{label} locked thresholds / locked_combo verdict block")
        elif "verdict" not in locked:
            missing.append(f"{label} locked_combo verdict")

        # (b) Threshold frontier.
        frontier = scope["frontier"]
        continuous = frontier.get("continuous") or {}
        if not continuous.get("t_final_max_exclusive") and not continuous.get(
            "t_oos_min_max_exclusive"
        ):
            if not scope["per_criterion_flip_thresholds"]:
                missing.append(
                    f"{label} threshold frontier (continuous bounds or flip thresholds)"
                )

    # (c) Impact-grid range (embedded or explicitly labeled prior context).
    missing.extend(_impact_grid_range_problems(result))

    return missing


if __name__ == "__main__":
    # Test with sample data
    np.random.seed(42)
    dates = pd.date_range("2020-01-01", periods=252, freq="B")
    sample_returns = pd.Series(np.random.normal(0.0005, 0.015, 252), index=dates)
    sample_equity = (1 + sample_returns).cumprod() * 100000

    sample_results = {
        "equity_curve": sample_equity,
        "returns": sample_returns,
        "config": {"initial_capital": 100000},
    }

    from performance import calculate_metrics

    sample_metrics = calculate_metrics(sample_results)
    generate_tear_sheet(sample_results, sample_metrics, "test_output", symbol="SPY", strategy_name="SMA Crossover")
    print("Tear sheet generation complete.")
