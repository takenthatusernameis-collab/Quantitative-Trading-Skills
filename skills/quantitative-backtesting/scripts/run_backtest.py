#!/usr/bin/env python3
"""
Main entry point for running backtests with configurable parameters.

This script provides a command-line interface for running backtests
with various strategies, data sources, and configuration options.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any, List

import pandas as pd
import numpy as np

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from data_loader import (
    load_data,
    validate_data,
    load_multi_symbol,
    validate_point_in_time,
    detect_survivorship_bias,
    _compute_benchmark_total_return,
)
from strategy_builder import build_strategy
from performance import calculate_metrics, generate_report
from reporting import generate_tear_sheet
from utils import (
    _annualization_factor,
    book_capacity_estimate,
    book_cost_components,
    book_is_active,
    book_market_impact_cost,
    book_return_from_held,
    book_trade_ledger,
    build_market_model,
    compute_book_diagnostic,
    execution_warmup_metadata,
    format_impact_dilution_lines,
    held_book_weights,
    market_impact_cost,
    regime_cost_multiplier_series,
    regime_participation_rate_series,
    resolve_impact_aggregation,
    resolve_panel_pricing,
    strategy_target_weights,
    WARMUP_CONVENTION_RUN_BACKTEST,
    _print_sweep_resolution_note,
    _sweep_resolution_fields,
    _sweep_sharpe_below_resolution,
)
from walk_forward import (
    _build_test_resolution,
    _print_deflated_alpha,
    _print_test_resolution,
    _parse_regime_participation_rates,
    estimate_capacity,
    _split_train_val_test,
    _verify_split_separation,
)
from regime_detection import add_regime_analysis_to_results, RegimeConfig, regime_concentration_diagnostic, detect_combined_regime


def parse_args():
    parser = argparse.ArgumentParser(description="Run quantitative backtest")
    parser.add_argument("--data", type=str, required=True, help="Path to data file (CSV/Parquet)")
    parser.add_argument("--strategy", type=str, default="sma_crossover", help="Strategy type")
    parser.add_argument("--symbol", type=str, default="SPY", help="Symbol to backtest")
    parser.add_argument("--start", type=str, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end", type=str, help="End date (YYYY-MM-DD)")
    parser.add_argument("--commission", type=float, default=0.0002, help="Commission per trade (as decimal)")
    parser.add_argument("--commissions", type=float, nargs="+", default=None, help="List of commissions to sweep (overrides --commission)")
    parser.add_argument("--slippage", type=float, default=0.0001, help="Slippage per trade (as decimal)")
    parser.add_argument("--slippages", type=float, nargs="+", default=None, help="List of slippages to sweep (overrides --slippage)")
    parser.add_argument("--impact-coefficient", type=float, default=0.0, help="Market impact coefficient. Linear: (position_notional/ADV * coefficient). Square-root: coefficient * sqrt(position_notional/ADV). 0 to disable.")
    parser.add_argument("--impact-coefficients", type=float, nargs="+", default=None, help="List of market impact coefficients to sweep (overrides --impact-coefficient).")
    parser.add_argument("--impact-model", type=str, default="linear", choices=["linear", "sqrt"], help="Market impact model: 'linear' (default) or 'sqrt' (coefficient * sqrt(participation rate)).")
    parser.add_argument("--impact-aggregation", type=str, default="panel", choices=["panel", "notional-weighted"], help="Market-impact aggregation convention. 'panel' (default) charges the equal-weighted mean of the per-asset impact rates -- the convention every published number was produced under. 'notional-weighted' charges the dollar-consistent aggregation (the impact rate of each name applied to the notional traded in that name); default unchanged so no published number moves.")
    parser.add_argument("--regime-impact-coefficients", type=str, default=None, help="JSON dict mapping regime name (e.g. 'bull_high_vol') to a regime-specific market impact coefficient. When provided, market impact uses the regime-specific coefficient for each detected regime; regimes not in the dict fall back to --impact-coefficient. Disabled by default so no published number moves.")
    parser.add_argument("--regime-cost-multipliers", type=str, default=None, help="JSON dict mapping regime name (e.g. 'bear_high_vol') to a multiplier applied to the per-trade commission + slippage cost in that regime. Regimes not in the dict fall back to 1.0 (no change). Disabled by default so no published number moves.")
    parser.add_argument("--adv-window", type=int, default=20, help="Rolling window for Average Daily Volume calculation")
    parser.add_argument("--max-impact", type=float, default=None, help="Maximum acceptable market impact per trade (as decimal, e.g., 0.0005 = 5 bps). When set and --impact-coefficient > 0, target positions are scaled so the estimated market impact of each trade stays below this threshold (capacity-aware position cap). Opt-in; unset means no capacity-aware scaling.")
    parser.add_argument("--max-impacts", type=float, nargs="+", default=None, help="List of max-impact thresholds to sweep (overrides --max-impact).")
    parser.add_argument("--max-participation-rate", type=float, default=None, help="Maximum participation rate per trade as a fraction of ADV (e.g. 0.10 = 10%%). When set and --impact-coefficient > 0, the reported strategy capacity is the minimum of the impact-based capacity and max_participation_rate * ADV_notional; on the run_backtest path the flat rate also scales positions (net-exposure pricing) and per-asset held-book weight changes (book pricing) in the return calculation itself when --impact-coefficient > 0 and volume is available. Opt-in; unset reports the impact-based capacity only.")
    parser.add_argument("--regime-participation-rates", type=str, default=None, help="JSON mapping of regime names to maximum participation rates (fractions of ADV, e.g., '{\"bear_low\": 0.02}'). When set and --impact-coefficient > 0, the reported strategy capacity (point-in-time and trend) is capped period-by-period at the mapped rate for that bar's causal combined regime instead of the flat --max-participation-rate, falling back to --max-participation-rate for unmapped regimes (uncapped when that is also unset); on the run_backtest path the mapped rate also scales positions (net-exposure pricing) and per-asset held-book weight changes (book pricing) in the return calculation itself when --impact-coefficient > 0 and volume is available. Opt-in; unset leaves every published number unchanged. Recorded in the results config, and in the csv summary row, as regime_participation_rates.")
    parser.add_argument("--borrow-cost", type=float, default=0.0, help="Annual borrow cost rate for short positions (as decimal, e.g., 0.03 = 3%% per year)")
    parser.add_argument("--borrow-costs", type=float, nargs="+", default=None, help="List of annual borrow costs to sweep (overrides --borrow-cost).")
    parser.add_argument("--funding-cost", type=float, default=0.0, help="Annual funding cost rate for leveraged positions (as decimal, e.g., 0.02 = 2%% per year)")
    parser.add_argument("--funding-costs", type=float, nargs="+", default=None, help="List of annual funding costs to sweep (overrides --funding-cost).")
    parser.add_argument("--leverage", type=float, default=1.0, help="Gross leverage multiple of the position (default 1.0). Drives the funding-cost leg of the capacity cost drag via (leverage - 1) * funding_cost; a value above 1.0 lowers cost-aware capacity for leveraged strategies. Only affects the capacity estimate, not backtest returns (which derive leverage dynamically from positions).")
    parser.add_argument("--short-exposure", type=float, default=0.0, help="Short notional as a fraction of portfolio notional (default 0.0). Drives the borrow-cost leg of the capacity cost drag via short_exposure * borrow_cost; a value above 0.0 lowers cost-aware capacity for short strategies. Only affects the capacity estimate, not backtest returns.")
    parser.add_argument("--max-borrow-cost", type=float, default=None, help="Maximum acceptable annual borrow cost drag (as decimal, e.g., 0.05 = 5%% per year). When set, if short_exposure * borrow_cost exceeds this limit, the borrow leg of the capacity cost drag is capped at this limit (min, not proportional). Opt-in; unset means no borrow-cost-drag cap. Applies to the basket-based capacity estimate only.")
    parser.add_argument("--max-funding-cost", type=float, default=None, help="Maximum acceptable annual funding cost drag (as decimal, e.g., 0.03 = 3%% per year). When set, if (leverage - 1) * funding_cost exceeds this limit, the funding leg of the capacity cost drag is capped at this limit (min, not proportional). Opt-in; unset means no funding-cost-drag cap. Applies to the basket-based capacity estimate only.")
    parser.add_argument("--max-borrow-costs", type=float, nargs="+", default=None, help="Sweep over multiple max borrow cost drag limits; not implemented on this entry point. Use --max-borrow-cost for a single cap, or --borrow-costs to sweep the underlying cost.")
    parser.add_argument("--max-funding-costs", type=float, nargs="+", default=None, help="Sweep over multiple max funding cost drag limits; not implemented on this entry point. Use --max-funding-cost for a single cap, or --funding-costs to sweep the underlying cost.")
    parser.add_argument("--initial-capital", type=float, default=100000, help="Initial capital")
    parser.add_argument("--output", type=str, default="results", help="Output directory")
    parser.add_argument("--output-format", type=str, default="json", choices=["json", "csv"], help="Artifact format. 'json' (default) writes the JSON tear-sheet summary only. 'csv' additionally emits backtest_summary.csv with flattened per-period capacity/cost rows alongside the JSON, mirroring the walk-forward CLI.")
    parser.add_argument("--params", type=str, help="Strategy parameters as JSON string")
    parser.add_argument("--n-trials", type=int, default=None, help="Number of development trials (parameter configurations) tested; when set, report the Deflated Sharpe Ratio (multiple-testing correction) for the final Sharpe")
    parser.add_argument("--risk-free-rate", type=float, default=None, help="Annual risk-free rate (as decimal, e.g., 0.02 for 2%%)")
    parser.add_argument("--validate-point-in-time", action="store_true", help="Run point-in-time validation on the loaded data and strategy signals (temporal ordering, duplicate timestamps, signal/next-return correlation for look-ahead bias screening)")
    parser.add_argument("--point-in-time-strict", action="store_true", help="Abort with a non-zero exit code when point-in-time validation finds violations (default: warn only)")
    parser.add_argument("--lookahead-warning-threshold", type=float, default=None, help="Optional lower bound of a point-in-time warning band (0..1). When set and --validate-point-in-time is active, a signal whose next-period correlation magnitude is strictly above this value but at or below the hard look-ahead threshold (0.3) emits a warning (not a violation), surfacing sub-threshold look-ahead without failing validation. Unset (default) disables the band so no published number or warning changes.")
    parser.add_argument("--multi-symbol", action="store_true", help="Load every symbol in a multi-symbol file (with a 'symbol' or 'ticker' column) as a panel, run survivorship-bias detection, and backtest a panel. Requires a panel strategy such as cross_sectional_momentum or dual_momentum.")
    parser.add_argument("--benchmark", type=str, nargs="+", default=None, help="Path to benchmark OHLCV file(s) (e.g. SPY QQQ) for buy-and-hold baseline comparison (alpha/beta, correlation)")
    parser.add_argument("--benchmark-name", type=str, nargs="+", default=None, help="Optional name(s) for each benchmark (corresponding to --benchmark order). If omitted, derived from filename.")
    parser.add_argument("--benchmark-names", type=str, nargs="+", default=None, help="Alias for --benchmark-name (optional).")
    parser.add_argument("--total-return-benchmark", action="store_true", help="Compute benchmark returns using total return (dividends + price) when dividend/adj_close data is available, instead of price-only returns (applies to all benchmarks)")
    parser.add_argument("--benchmark-commission", type=float, default=None, help="Commission per trade for benchmark (as decimal). Defaults to strategy commission if not specified (applies to all benchmarks).")
    parser.add_argument("--benchmark-slippage", type=float, default=None, help="Slippage per trade for benchmark (as decimal). Defaults to strategy slippage if not specified (applies to all benchmarks).")
    parser.add_argument("--benchmark-expense-ratio", type=float, default=None, help="Annual expense ratio for benchmark (as decimal, e.g., 0.005 for 0.5%%). Defaults to 0 (applies to all benchmarks).")
    parser.add_argument("--benchmark-cost-is-periodic", action="store_true", help="If set, apply benchmark trading costs (commission+slippage) as periodic deductions each period instead of as a round-trip cost on total return (applies to all benchmarks).")
    parser.add_argument("--train-frac", type=float, default=None, help="Fraction of data for training (for train/val/test split). Requires --val-frac and --test-frac.")
    parser.add_argument("--val-frac", type=float, default=None, help="Fraction of data for validation (for train/val/test split). Requires --train-frac and --test-frac.")
    parser.add_argument("--test-frac", type=float, default=None, help="Fraction of data for testing (for train/val/test split). Requires --train-frac and --val-frac.")
    parser.add_argument("--run-split", type=str, choices=["train", "val", "test"], default=None, help="When using train/val/test split, run backtest on this split only.")
    parser.add_argument("--fill-rates", type=float, nargs="+", default=None, help="List of fill rates to sweep (overrides --fill-rate).")
    parser.add_argument("--fill-rate", type=float, default=1.0, help="Execution fill rate applied to the target position on every bar (1.0 = full fill, identical to no fill modeling).")
    parser.add_argument("--latencies", type=int, nargs="+", default=None, help="List of execution latencies (in periods) to sweep (overrides --latency). Delays position execution by each latency after signal generation.")
    parser.add_argument("--latency", type=int, default=0, help="Execution latency in periods; delays position execution by this many periods after signal generation.")
    parser.add_argument("--adjust-splits", action="store_true", help="Adjust prices for stock splits using the splits column if present.")
    parser.add_argument(
        "--panel-pricing",
        type=str,
        default="net-exposure",
        choices=["net-exposure", "book"],
        help=(
            "How a multi-asset panel is priced and costed. 'net-exposure' "
            "(default) prices the portfolio as net_exposure x mean(asset "
            "returns) and charges the costs on the net exposure -- the "
            "convention every published number was produced under. 'book' "
            "prices the true per-asset book return sum_i w_i r_i of the "
            "strategy's target weights, which makes a market-neutral book "
            "backtestable, and charges the costs on the book itself: "
            "commission and slippage on its gross turnover, borrow on its "
            "short legs, funding on its gross exposure, and market impact "
            "per asset against that asset's own ADV."
        ),
    )
    return parser.parse_args()


def _validate_point_in_time(data, signals, lookahead_warning_threshold=None) -> Dict[str, Any]:
    """Run point-in-time validation on the loaded data and signals.

    Single-asset data is validated together with the signal series so
    the signal/next-return correlation check can screen for look-ahead
    bias. Panel data (dict or MultiIndex columns) has no single signal
    column, so each symbol frame is validated for structural violations
    (temporal ordering, duplicate timestamps) instead.

    ``lookahead_warning_threshold`` (default None) is forwarded to
    ``validate_point_in_time``: when set, a signal whose next-period
    correlation sits in the band (warning_threshold, hard_threshold] emits a
    warning rather than passing silently. None preserves prior behavior.
    """
    if isinstance(data, pd.DataFrame) and not isinstance(data.columns, pd.MultiIndex):
        check_df = data.copy()
        check_df["_pit_signal"] = signals
        result = validate_point_in_time(
            check_df,
            signal_column="_pit_signal",
            lookahead_warning_threshold=lookahead_warning_threshold,
        )
        # The internal signal column is not user data: the "long run of
        # identical values" warning is an artifact of the check (signals are
        # sticky by design), not stale data, so drop only that artifact. The
        # look-ahead correlation warning (including the warning-zone band)
        # names the signal column too but is a genuine finding and must be
        # preserved.
        result["warnings"] = [
            w for w in result["warnings"] if "identical values" not in w
        ]
        return result

    frames = list(data.values()) if isinstance(data, dict) else [data]
    combined: Dict[str, Any] = {"passed": True, "violations": [], "warnings": []}
    for df in frames:
        result = validate_point_in_time(
            df, lookahead_warning_threshold=lookahead_warning_threshold
        )
        combined["passed"] = combined["passed"] and result["passed"]
        combined["violations"].extend(result["violations"])
        combined["warnings"].extend(result["warnings"])
    return combined


def _handle_point_in_time_results(pit_result: Dict[str, Any], strict: bool) -> bool:
    """Print point-in-time validation results to the log.

    Returns True when the run must abort (strict mode with violations).
    """
    if pit_result["violations"]:
        print("Point-in-time validation violations:")
        for violation in pit_result["violations"]:
            print(f"  - {violation}")
    if pit_result["warnings"]:
        print("Point-in-time validation warnings:")
        for warning in pit_result["warnings"]:
            print(f"  - {warning}")
    if not pit_result["violations"] and not pit_result["warnings"]:
        print("Point-in-time validation passed (no violations or warnings).")
    elif not pit_result["violations"]:
        print("Point-in-time validation passed (no violations).")
    if strict and not pit_result["passed"]:
        print("Point-in-time validation failed in strict mode; aborting.")
        return True
    return False


def _rewrite_provenance_timestamp(prov: Any) -> None:
    """Rewrite one provenance dict's ``load_timestamp`` to its source file's mtime.

    ``DataProvenance.load_timestamp`` is recorded at load time as
    ``datetime.now(UTC)`` -- wall-clock time, which differs on every run. It
    leaks into every artifact downstream (the tear sheet HTML, the JSON
    summary, the persisted ``data_provenance.json``), so two runs of the same
    backtest on the same input produced different artifacts even though every
    number in them was identical. Rewriting it to the input file's mtime makes
    the timestamp a property of the input, not of the run.

    Mutates ``prov`` in place. No-op when ``prov`` is not a provenance dict
    (no ``source_path``/``load_timestamp`` pair).
    """
    from datetime import datetime, UTC

    if not isinstance(prov, dict):
        return
    sp = prov.get("source_path") or prov.get("source")
    if not sp or "load_timestamp" not in prov:
        return
    try:
        prov["load_timestamp"] = datetime.fromtimestamp(
            Path(sp).stat().st_mtime, UTC
        ).isoformat().replace("+00:00", "Z")
    except Exception:
        pass


def _sanitize_provenance_timestamps(results: Any) -> None:
    """Rewrite every ``load_timestamp`` in ``results`` to the source file's mtime.

    Covers the single-symbol provenance dict, the per-symbol panel dict of
    provenance dicts, and the benchmark provenance list. Called once, right
    after the backtest runs and before anything downstream renders or
    persists it, so the tear sheet HTML, the JSON summary and the persisted
    ``data_provenance.json`` all carry the same sanitized timestamp.
    """
    if not isinstance(results, dict):
        return
    prov = results.get("data_provenance")
    if isinstance(prov, dict):
        # Single-symbol: {field: value}. Multi-symbol panel:
        # {symbol: {field: value}}.
        if all(isinstance(v, dict) for v in prov.values()) and prov:
            for _sym, p in prov.items():
                _rewrite_provenance_timestamp(p)
        else:
            _rewrite_provenance_timestamp(prov)
    for bp in results.get("benchmark_provenance") or []:
        _rewrite_provenance_timestamp(bp.to_dict() if hasattr(bp, "to_dict") else bp)


def _print_survivorship_report(survivorship: Dict[str, Any]) -> None:
    """Print a survivorship-bias detection report to the log."""
    print("Survivorship bias detection:")
    print(f"  bias_score: {survivorship['bias_score']:.3f}")
    print(f"  surviving symbols: {len(survivorship['surviving_symbols'])}")
    for entry in survivorship["entered_symbols"]:
        print(
            f"  entered after sample start: {entry['symbol']} "
            f"({entry['days_after_global_start']} days late)"
        )
    for entry in survivorship["exited_symbols"]:
        print(
            f"  exited before sample end: {entry['symbol']} "
            f"({entry['days_before_global_end']} days early)"
        )
    for symbol in survivorship["insufficient_data"]:
        print(f"  insufficient observations: {symbol}")
    for entry in survivorship["large_gaps"]:
        print(
            f"  large data gap: {entry['symbol']} "
            f"(max {entry['max_gap_days']} days)"
        )
    for symbol in survivorship.get("invalid_data_dropped", []):
        print(f"  dropped (data validation failed): {symbol}")


def run_backtest(data, strategy, args, data_provenance=None, benchmark=None, survivorship=None):
    """Run a vectorized backtest and return results with equity curve and trades.

    data_provenance: optional DataProvenance (or dict of them for
        multi-symbol panels) captured at load time; serialized into
        the results so the backtest is reproducible.
    benchmark: optional DataFrame of benchmark OHLCV indexed by date
        (e.g. a market index or buy-and-hold baseline). When provided,
        buy-and-hold returns are computed from the benchmark close,
        aligned to the strategy returns index on common trading dates,
        and attached as ``results["benchmark"]`` so
        ``calculate_metrics`` can report alpha/beta/correlation vs the
        market. The benchmark return for period t is the close-to-close
        return from t-1 to t (no shift), matching the strategy's
        next-period-open trading convention.
    """
    # Optional train/val/test split (chronological). The signals are generated
    # from the split data below, so every downstream series (the point-in-time
    # screen, the market model, the positions and the trade ledger) shares the
    # split's index. Generating signals from the full frame before the split
    # left `positions` on the full index while `price`/`raw_returns` were on
    # the split's, which made the trade ledger's positional indexing go
    # out of bounds on any non-train split.
    split_info = None
    train_frac = getattr(args, 'train_frac', None)
    val_frac = getattr(args, 'val_frac', None)
    test_frac = getattr(args, 'test_frac', None)
    if train_frac is not None or val_frac is not None or test_frac is not None:
        if train_frac is None or val_frac is None or test_frac is None:
            print("Must provide all of --train-frac, --val-frac, --test-frac when using splits")
            return 1
        try:
            train_data, val_data, test_data = _split_train_val_test(
                data, train_frac=train_frac, val_frac=val_frac, test_frac=test_frac
            )
        except Exception as e:
            print(f"Split error: {e}")
            return 1
        split_info = {
            "train_start": str(train_data.index[0]) if hasattr(train_data.index[0], "strftime") else str(train_data.index[0]),
            "train_end": str(train_data.index[-1]) if hasattr(train_data.index[-1], "strftime") else str(train_data.index[-1]),
            "val_start": str(val_data.index[0]) if hasattr(val_data.index[0], "strftime") else str(val_data.index[0]),
            "val_end": str(val_data.index[-1]) if hasattr(val_data.index[-1], "strftime") else str(val_data.index[-1]),
            "test_start": str(test_data.index[0]) if hasattr(test_data.index[0], "strftime") else str(test_data.index[0]),
            "test_end": str(test_data.index[-1]) if hasattr(test_data.index[-1], "strftime") else str(test_data.index[-1]),
            "train_size": len(train_data),
            "val_size": len(val_data),
            "test_size": len(test_data),
            "train_frac": args.train_frac,
            "val_frac": args.val_frac,
            "test_frac": args.test_frac,
        }
        split_info["separation_check"] = _verify_split_separation(train_data, val_data, test_data)
        run_split = getattr(args, "run_split", None) or "test"
        if run_split == "train":
            data = train_data
        elif run_split == "val":
            data = val_data
        elif run_split == "test":
            data = test_data
        print(f"Using {run_split} split: {len(data)} rows ({split_info[f'{run_split}_start']} to {split_info[f'{run_split}_end']})")

    # Generate signals from the data that will actually be backtested. For a
    # split run this is the selected split (train/val/test), so the signals,
    # the point-in-time screen, the market model, the positions and the trade
    # ledger all share one index. (Signals were previously generated from the
    # full frame before the split, which put `positions` on the full index
    # while `price`/`raw_returns` were on the split's -- an out-of-bounds
    # positional read in the trade ledger on any non-train split.)
    signals = strategy.generate_signals(data)

    # Optional point-in-time validation (look-ahead bias screening).
    # Recorded in the results so the check is reproducible downstream.
    pit_result = None
    if getattr(args, "validate_point_in_time", False):
        pit_result = _validate_point_in_time(
            data, signals, getattr(args, "lookahead_warning_threshold", None)
        )
    # Shared market model: the single definition of how a single asset, a
    # MultiIndex panel and a dict panel are priced. It is shared with
    # walk_forward.py so the two entry points return comparable results for
    # the same panel (see references/cost_models.md, "Cross-path parity").
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    price = market["price"]
    is_panel = market["is_panel"]

    # Regime detection for regime-aware market impact modeling.
    # Detect combined trend+volatility regimes on the market close prices.
    # For panels, use the first asset's close for regime detection. Mirrors
    # walk_forward.py's `_calculate_strategy_returns` so both entry points
    # charge the same regime-specific impact for the same panel.
    regimes = None
    _regime_impact_coefficients = getattr(args, "regime_impact_coefficients", None)
    if _regime_impact_coefficients is not None:
        try:
            _regime_impact_coefficients = json.loads(_regime_impact_coefficients)
        except (TypeError, ValueError):
            _regime_impact_coefficients = None
    # Regime-conditional commission/slippage multipliers (opt-in). Parsed
    # independently of the impact coefficients but sharing the same causal
    # regime labels, so one detection pass serves both cost legs.
    _regime_cost_multipliers = getattr(args, "regime_cost_multipliers", None)
    if _regime_cost_multipliers is not None:
        try:
            _regime_cost_multipliers = json.loads(_regime_cost_multipliers)
        except (TypeError, ValueError):
            _regime_cost_multipliers = None
    if _regime_impact_coefficients or _regime_cost_multipliers:
        regime_close = close.iloc[:, 0] if (is_panel and isinstance(close, pd.DataFrame) and close.shape[1] > 0) else close
        if isinstance(regime_close, pd.Series) and len(regime_close) > 0:
            try:
                regimes = detect_combined_regime(regime_close)
                # Align regimes to raw_returns index (same as position_changes/held_book index)
                regimes = regimes.reindex(raw_returns.index)
            except Exception:
                regimes = None

    # Trade at next period's open (avoid look-ahead bias)
    # Account for execution latency if specified (delay position execution by latency periods)
    latency = getattr(args, 'latency', 0) or 0
    if latency < 0:
        latency = 0
    # Account for the execution fill-rate limit: the achieved position is
    # fill_rate times the target position on every bar, so every
    # position-change-based cost (commission, slippage, market impact) and
    # every exposure-based cost (borrow, funding) scales proportionally. This
    # is a position-size (leverage) lever, not a partial-fill execution model
    # -- the held position is reset to fill_rate * target each bar instead of
    # converging toward the target, and the unfilled part of the order is not
    # charged anything.
    fill_rate = getattr(args, 'fill_rate', 1.0)
    if fill_rate is None:
        fill_rate = 1.0
    if fill_rate <= 0 or fill_rate > 1:
        raise ValueError(
            f"--fill-rate must be in (0, 1], got {fill_rate}"
        )

    # Optional participation-rate cap on the reported capacity. Validated
    # here rather than inside the capacity try/except below so a
    # misconfigured run fails loudly instead of silently reporting None.
    max_participation_rate = getattr(args, "max_participation_rate", None)
    if max_participation_rate is not None:
        if not np.isfinite(max_participation_rate) or max_participation_rate <= 0:
            raise ValueError(
                f"--max-participation-rate must be positive and finite, "
                f"got {max_participation_rate}"
            )

    # Optional regime-dependent participation rates (fail-fast parse,
    # consistent with max_participation_rate validation and with the
    # walk_forward/CPCV/OOS/optimize/Monte-Carlo slices). The imported
    # _parse_regime_participation_rates validates every mapped rate is
    # finite and > 0 and raises ValueError on invalid input. This
    # differs from the inline silencing convention for
    # regime_impact_coefficients / regime_cost_multipliers in this file.
    regime_participation_rates = _parse_regime_participation_rates(
        getattr(args, "regime_participation_rates", None)
    )
    # Engage the causal regimes for the participation-cap mapping (§20) when
    # the impact/cost legs above did not already detect them: same causal
    # first-asset detector, reindexed to raw_returns. Unset mapping leaves
    # `regimes` exactly as the block above set it.
    if regime_participation_rates and regimes is None:
        regime_close = close.iloc[:, 0] if (is_panel and isinstance(close, pd.DataFrame) and close.shape[1] > 0) else close
        if isinstance(regime_close, pd.Series) and len(regime_close) > 0:
            try:
                regimes = detect_combined_regime(regime_close).reindex(raw_returns.index)
            except Exception:
                regimes = None

    # Panel pricing mode. "net-exposure" (the default) prices the panel as
    # `net_exposure x mean(asset returns)` -- one scalar per period, the
    # convention every published number in this skill was produced under.
    # "book" prices the true per-asset book return `sum_i w_i r_i` of the
    # strategy's target weights, so a market-neutral book can be backtested
    # at all, and charges the costs on the book itself (its gross turnover,
    # its short legs, its gross exposure) instead of on the net exposure.
    panel_pricing = resolve_panel_pricing(getattr(args, "panel_pricing", None))

    # Market-impact aggregation convention. "panel" (the default) charges
    # the equal-weighted mean of the per-asset impact rates; "notional-
    # weighted" charges the dollar-consistent aggregation. Default unchanged
    # so no published number moves.
    impact_aggregation = resolve_impact_aggregation(getattr(args, "impact_aggregation", None))

    # Panel book diagnostic (measurement only). The panel path prices the
    # portfolio as `net_exposure x mean(asset returns)` -- one scalar per
    # period -- so a strategy that holds a long/short book cannot be
    # represented by that scalar. The diagnostic measures the book the
    # strategy actually holds against the framework's pricing; it changes
    # no return, cost, impact or capacity number.
    #
    # The weights are looked up here (the guard below needs them to explain
    # *why* the framework sees no position when the book is not flat); the
    # diagnostic itself is computed after the return series exists, so the
    # return gap is measured on exactly the bars the framework reports.
    book_weights = strategy_target_weights(strategy, data)

    # The book actually held on each bar, when the run prices the panel as
    # a book. It is the single source of truth for the book-mode return AND
    # the book-mode cost basis, so the two can never disagree. None when
    # the strategy exposes no book (the mode then falls back to
    # net-exposure pricing with an explicit message) or when the data is
    # not a panel.
    held_book = None
    if panel_pricing == "book" and book_weights is not None:
        held_book = held_book_weights(
            book_weights,
            market,
            lag=1 + latency,
            fill_rate=fill_rate,
        )

    # The book return, when the mode prices the book.
    book_returns = None
    if held_book is not None:
        book_returns = book_return_from_held(held_book, close)

    # Guard against strategies that never takes a position (e.g. a lookback
    # longer than the data window leaves every rolling indicator NaN, so the
    # signal stays flat at 0). Such strategies produce no trades and their
    # performance metrics are meaningless (division-by-zero Sharpe, etc.).
    #
    # The test is book-aware in "book" mode: a market-neutral book has a
    # flat net exposure but a non-zero gross book, so it *does* take a
    # position and must not be rejected. In "net-exposure" mode the test is
    # the scalar signal test, exactly as before.
    if panel_pricing == "book" and book_weights is not None:
        takes_position = book_is_active(
            book_weights,
            market,
            lag=1 + latency,
            fill_rate=fill_rate,
        )
    else:
        takes_position = signals_active(signals)

    if not takes_position:
        _book_note = ""
        if book_weights is not None:
            _book_only = compute_book_diagnostic(
                book_weights,
                market,
                positions=signals.shift(1 + latency),
                framework_returns=None,
                lag=1 + latency,
                fill_rate=fill_rate,
                impact_coefficient=args.impact_coefficient,
                adv_window=args.adv_window,
                initial_capital=args.initial_capital,
            )
            if _book_only and _book_only.get("n_periods_with_book"):
                _book_note = (
                    " The strategy does hold a book (gross book "
                    f"{_book_only['gross_book']:.4f} on average, "
                    f"{_book_only['n_periods_with_book']} of "
                    f"{_book_only['n_periods']} periods), but its net "
                    "exposure is flat, so the panel pricing convention "
                    "reports no position. See the panel book diagnostic."
                )
        raise ValueError(
            "Strategy never takes a position for the given data and "
            "parameters. Reduce the lookback/period so the indicator is "
            "defined over at least part of the window." + _book_note
        )

    positions = signals.shift(1 + latency).fillna(0)
    if fill_rate < 1.0:
        positions = positions * fill_rate

    # Capacity-aware position scaling (opt-in): when --max-impact is set and
    # impact is enabled, scale position changes so the estimated
    # market impact of each trade stays below the threshold. For net-exposure
    # pricing this scales the scalar position changes. For book pricing this
    # scales the per-asset book weight changes against each asset's own ADV.
    max_impact = getattr(args, "max_impact", None)
    if max_impact is not None:
        if max_impact <= 0:
            raise ValueError(f"--max-impact must be positive, got {max_impact}")
        if args.impact_coefficient <= 0:
            raise ValueError("--max-impact requires --impact-coefficient > 0")
        if volume is not None and held_book is None:
            equity = args.initial_capital * (1 + raw_returns).cumprod()
            adv_shares = volume.rolling(window=args.adv_window, min_periods=1).mean()
            adv_notional = adv_shares * close
            unscaled_changes = positions.diff().abs()
            impact_model = getattr(args, "impact_model", "linear")
            if impact_model == "sqrt":
                max_change = ((max_impact / float(args.impact_coefficient)) ** 2) * adv_notional.div(equity, axis=0)
            else:
                max_change = (max_impact * adv_notional).div(equity * float(args.impact_coefficient), axis=0)
            if is_panel:
                max_change = max_change.mean(axis=1)
            scale_factor = (max_change / unscaled_changes).clip(upper=1.0).fillna(1.0)
            scaled_changes = unscaled_changes * scale_factor
            first_pos = positions.iloc[0]
            scaled_positions = pd.Series(index=positions.index, dtype=float)
            scaled_positions.iloc[0] = first_pos
            for i in range(1, len(positions)):
                direction = np.sign(positions.diff().iloc[i])
                if pd.isna(direction):
                    direction = 0.0
                scaled_positions.iloc[i] = scaled_positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
            positions = scaled_positions

        # Capacity-aware position scaling for book pricing (opt-in): when
        # --max-impact is set and impact is enabled, scale per-asset book
        # weight changes so the estimated market impact of each trade in each
        # asset stays below the threshold. This mirrors the net-exposure logic
        # but applies per-asset caps based on each asset's own ADV.
        if max_impact is not None and held_book is not None:
            if volume is not None:
                equity = args.initial_capital * (1 + raw_returns).cumprod()
                adv_shares = volume.rolling(window=args.adv_window, min_periods=1).mean()
                adv_notional = adv_shares * close
                impact_model = getattr(args, "impact_model", "linear")
                # Compute per-asset max allowed weight change |dw_i|
                # Linear: impact_i = (|dw_i| * equity / ADV_notional_i) * impact_coefficient
                # Sqrt:   impact_i = impact_coefficient * sqrt(|dw_i| * equity / ADV_notional_i)
                # Solving for max |dw_i|:
                # Linear: |dw_i| <= max_impact * ADV_notional_i / (equity * impact_coefficient)
                # Sqrt:   |dw_i| <= (max_impact / impact_coefficient)^2 * ADV_notional_i / equity
                if impact_model == "sqrt":
                    max_dw = ((max_impact / float(args.impact_coefficient)) ** 2) * adv_notional.div(equity, axis=0)
                else:
                    max_dw = (max_impact * adv_notional).div(equity * float(args.impact_coefficient), axis=0)
                # held_book is a DataFrame (dates x assets); scale its weight changes
                # per asset. The held_book already includes lag and fill_rate.
                unscaled_dw = held_book.diff().abs()
                # Align max_dw to held_book index/columns
                max_dw = max_dw.reindex(index=held_book.index, columns=held_book.columns)
                # Scale factor per asset per period: min(1, max_dw / |proposed_dw|)
                scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)
                scaled_dw = unscaled_dw * scale_factor
                # Reconstruct held_book from scaled weight changes.
                # Seed from the first valid row of the original held_book.
                scaled_book = held_book.copy()
                first_valid = held_book.first_valid_index()
                if first_valid is not None:
                    first_loc = held_book.index.get_loc(first_valid)
                    for i in range(first_loc + 1, len(held_book)):
                        direction = np.sign(held_book.diff().iloc[i])
                        direction = direction.fillna(0.0)
                        scaled_book.iloc[i] = scaled_book.iloc[i - 1] + direction * scaled_dw.iloc[i]
                held_book = scaled_book
                # Recompute book_returns from the capped held_book
                book_returns = book_return_from_held(held_book, close)

    # Participation-rate-aware position scaling (opt-in, §20/§21/§22): mirror
    # of walk_forward.py's `_calculate_strategy_returns` participation block so
    # both entry points scale the same way when a regime mapping is set, and
    # when only a flat max_participation_rate is set (§21). Engaged when a
    # mapping is supplied or a flat rate is set, impact is enabled, and volume
    # exists. On net-exposure pricing (held_book is None) it scales the scalar
    # position changes; on book pricing (held_book is not None) it scales the
    # per-asset held-book weight changes under the same series/gates, mirroring
    # this file's own max_impact book block (max_impact block runs first, then
    # participation — calculator order). Neither entry point previously scaled
    # the held book for participation caps (§22 closes that gap here; the
    # calculator book path is the follow-on slice §23).
    _participation_rate_series = None
    if regime_participation_rates:
        _participation_rate_series = regime_participation_rate_series(
            regimes,
            regime_participation_rates,
            index=raw_returns.index,
            default=max_participation_rate,
        )
    # Calculator fallback (§21): when no mapped series was built (mapping
    # absent or detection failed) but a flat rate is set, build a constant
    # flat series on raw_returns.index. Mirrors walk_forward.py:3991-3996.
    if _participation_rate_series is None and max_participation_rate is not None:
        _participation_rate_series = pd.Series(
            float(max_participation_rate),
            index=raw_returns.index,
            name="regime_participation_rate",
        )
    if (
        _participation_rate_series is not None
        and args.impact_coefficient > 0
        and volume is not None
    ):
        equity = args.initial_capital * (1 + raw_returns).cumprod()
        adv_shares = volume.rolling(window=args.adv_window, min_periods=1).mean()
        adv_notional = adv_shares * close
        if held_book is None:
            # Net-exposure path: scale the scalar position changes (§20/§21).
            unscaled_changes = positions.diff().abs()
            max_change = adv_notional.mul(_participation_rate_series, axis=0).div(equity, axis=0)
            if is_panel:
                max_change = max_change.mean(axis=1)
            scale_factor = (max_change / unscaled_changes).clip(upper=1.0)
            scale_factor = scale_factor.fillna(1.0)
            scaled_changes = unscaled_changes * scale_factor
            positions = positions.copy()
            first_valid = positions.first_valid_index()
            if first_valid is not None:
                first_loc = positions.index.get_loc(first_valid)
                for i in range(first_loc + 1, len(positions)):
                    direction = np.sign(positions.diff().iloc[i])
                    if pd.isna(direction):
                        direction = 0.0
                    positions.iloc[i] = (
                        positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
                    )
        else:
            # Book path (§22): scale per-asset held-book weight changes under
            # the same series/gates, mirroring the max_impact book block
            # (:605-641): per-asset max_dw = rate(t) * ADV_notional_i(t) /
            # equity(t) (axis=0 broadcast of the rate series), scale factor
            # clip(upper=1).fillna(1), direction-preserving reconstruction
            # seeded at the first valid held-book row.
            unscaled_dw = held_book.diff().abs()
            max_dw = adv_notional.mul(_participation_rate_series, axis=0).div(equity, axis=0)
            max_dw = max_dw.reindex(index=held_book.index, columns=held_book.columns)
            scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)
            scaled_dw = unscaled_dw * scale_factor
            scaled_book = held_book.copy()
            first_valid = held_book.first_valid_index()
            if first_valid is not None:
                first_loc = held_book.index.get_loc(first_valid)
                for i in range(first_loc + 1, len(held_book)):
                    direction = np.sign(held_book.diff().iloc[i])
                    direction = direction.fillna(0.0)
                    scaled_book.iloc[i] = (
                        scaled_book.iloc[i - 1] + direction * scaled_dw.iloc[i]
                    )
            held_book = scaled_book
            book_returns = book_return_from_held(held_book, close)

    # Borrow and funding costs are annualized rates applied per period.
    # The per-period rate divides by the number of periods per year
    # inferred from the data's index (e.g. 252 for business-daily,
    # 365 for calendar-daily, 52 for weekly, 12 for monthly), matching
    # the annualization used for the performance metrics. Falls back to
    # 252 when the frequency cannot be inferred.
    ann_factor = _annualization_factor(raw_returns.index)

    if held_book is not None:
        # Book cost basis. The costs are charged on the book the strategy
        # actually holds, not on the scalar net exposure:
        #
        #   commission + slippage  on the gross turnover sum_i |dw_i|
        #   borrow                 on the short legs sum_i max(-w_i, 0)
        #   funding                on the gross exposure sum_i |w_i| > 1x
        #   market impact          per asset, against that asset's own ADV
        #
        # A market-neutral book has a flat net exposure, so the net-exposure
        # cost model would charge it nothing at all; the book basis charges
        # it for the rotation it actually pays for.
        _book_costs = book_cost_components(
            held_book,
            commission=args.commission,
            slippage=args.slippage,
            borrow_cost=args.borrow_cost,
            funding_cost=args.funding_cost,
            ann_factor=ann_factor,
            regime_cost_multipliers=_regime_cost_multipliers,
            regimes=regimes,
        )
        costs = _book_costs["total"]
        market_impact = book_market_impact_cost(
            held_book=held_book,
            raw_returns=raw_returns,
            close=close,
            volume=volume,
            impact_coefficient=args.impact_coefficient,
            adv_window=args.adv_window,
            initial_capital=args.initial_capital,
            impact_aggregation=impact_aggregation,
            impact_model=getattr(args, "impact_model", "linear"),
            regimes=regimes,
            regime_impact_coefficients=_regime_impact_coefficients,
        )
        if market_impact is not None:
            costs = costs + market_impact
    else:
        # Transaction costs: apply on position changes. run_backtest uses a
        # different warmup convention to walk_forward.py (it opens the
        # position on the first executable bar rather than dropping the
        # warmup bars) -- this difference is intentional and pinned by
        # cross-path parity tests.
        position_changes = positions.diff().abs()
        # Regime-conditional commission/slippage multiplier (opt-in). The
        # per-trade cost is scaled per period by the multiplier of the regime
        # the trade was made in; regimes not in the dict fall back to 1.0, so
        # the default leaves every published number unchanged. Point-in-time:
        # the regime labels come from the causal detector above.
        _cost_mult = regime_cost_multiplier_series(
            regimes, _regime_cost_multipliers, index=position_changes.index,
        )
        _rate = args.commission + args.slippage
        if _cost_mult is not None:
            _rate = _rate * _cost_mult
        costs = position_changes * _rate

        # Market impact model: impact = (position_notional / ADV) * impact_coefficient
        # ADV = rolling average of daily volume (in shares) * price
        #
        # The model lives in utils.market_impact_cost so that this path and
        # walk_forward.py charge the same impact for the same panel. For a
        # panel the portfolio notional is split equally over the constituents
        # and every constituent is measured against its own ADV.
        market_impact = market_impact_cost(
            position_changes=position_changes,
            raw_returns=raw_returns,
            close=close,
            volume=volume,
            is_panel=is_panel,
            impact_coefficient=args.impact_coefficient,
            adv_window=args.adv_window,
            initial_capital=args.initial_capital,
            impact_aggregation=impact_aggregation,
            impact_model=getattr(args, "impact_model", "linear"),
            regimes=regimes,
            regime_impact_coefficients=_regime_impact_coefficients,
        )
        if market_impact is not None:
            costs = costs + market_impact

        # Borrow cost for short positions
        # Applied per period on the absolute value of short positions
        if args.borrow_cost > 0:
            # Convert annual rate to per-period rate
            period_borrow_rate = args.borrow_cost / ann_factor
            # Short positions are negative; borrow cost applies to absolute short exposure
            short_positions = positions.clip(upper=0).abs()
            borrow_costs = short_positions * period_borrow_rate
            costs = costs + borrow_costs

        # Funding cost for leveraged positions (gross exposure > 1)
        # Applied per period on the amount of leverage used beyond 100% equity
        if args.funding_cost > 0:
            # Convert annual rate to per-period rate
            period_funding_rate = args.funding_cost / ann_factor
            # Gross leverage = absolute position size
            gross_exposure = positions.abs()
            # Funding cost applies to leverage beyond 1x (i.e., gross_exposure - 1 when > 1)
            leverage_excess = (gross_exposure - 1).clip(lower=0)
            funding_costs = leverage_excess * period_funding_rate
            costs = costs + funding_costs

    # Portfolio return. Two pricing conventions:
    #
    #   net-exposure (default): `positions x mean(asset returns)` -- the
    #     scalar net exposure times the equal-weighted basket return. This
    #     is the convention every published number in this skill was
    #     produced under.
    #   book: `sum_i w_i r_i` -- the true P&L of the per-asset book the
    #     strategy holds. A market-neutral book (flat net exposure, non-zero
    #     gross book) is only representable under this convention.
    #
    # The two modes also differ in their *cost* basis: the net-exposure
    # mode charges the scalar net exposure, the book mode charges the book
    # (gross turnover, short legs, gross exposure). The "Panel book
    # diagnostic" block reports both turnovers so the difference is visible.
    if book_returns is not None:
        effective_pricing = "book"
        strategy_returns = book_returns - costs
    else:
        effective_pricing = "net-exposure"
        strategy_returns = positions * raw_returns - costs
    strategy_returns = strategy_returns.fillna(0.0)
    # run_backtest drops the single leading bar whose turnover is undefined.
    strategy_returns = strategy_returns.iloc[1:]

    # Panel book diagnostic: the per-asset book the strategy actually holds
    # against the framework's net-exposure pricing, measured on exactly the
    # bars the framework reports. None for a single asset or for a strategy
    # that does not expose a book. This is a measurement only: the returns,
    # costs, impact and capacity above are unchanged by it.
    book_diagnostic = None
    if book_weights is not None:
        book_diagnostic = compute_book_diagnostic(
            book_weights,
            market,
            positions=positions,
            framework_returns=strategy_returns,
            lag=1 + latency,
            fill_rate=fill_rate,
            pricing_mode=effective_pricing,
            impact_coefficient=args.impact_coefficient,
            adv_window=args.adv_window,
            initial_capital=args.initial_capital,
            impact_aggregation=impact_aggregation,
        )

    # Build equity curve
    equity = (1 + strategy_returns).cumprod() * args.initial_capital
    equity.name = "equity"

    # Extract trade-level statistics.
    #
    # A trade boundary is any bar where the position changes. We must close the
    # previously open position and open a new one at that same bar. This matters
    # for long/short strategies that flip directly between +1 and -1 (e.g.
    # Bollinger Bands, Donchian Breakout, RSI mean reversion): a flip is a
    # position change but never reaches 0, so an exit-only heuristic would
    # silently leak the long leg and never record the short leg. Costs for the
    # round turn are already accounted for by `position_changes` above.
    position_changes_bool = positions.diff().fillna(0) != 0

    # Trade extraction must iterate over the position series, not
    # `data`: for dict panel data `len(data)` is the number of
    # symbols (not bars) and `data.index` does not exist, which
    # crashed the extractor or silently dropped every trade.
    # `positions`, `price` and the trade ledger all share the
    # common date index for single-asset, MultiIndex and dict
    # panel formats alike. `price` is the market model's representative
    # price series (the close for a single asset, the equal-weighted mean
    # of the per-asset closes for a panel), so the ledger is priced on the
    # same basket the return series is marked against.
    n_bars = len(position_changes_bool)

    if held_book is not None:
        # Book ledger: one round trip per asset and direction, priced at
        # that asset's own close. The net-exposure ledger cannot describe
        # a book -- a market-neutral book has a flat net exposure and would
        # produce no trade record at all, leaving the trade-level
        # statistics (win rate, profit factor, expectancy) empty.
        trades = book_trade_ledger(held_book, close)
    else:
        trades = []
        entry_idx = None
        entry_price = None
        entry_date = None
        entry_direction = None  # +1 for long, -1 for short
        for i in range(n_bars):
            if not position_changes_bool.iloc[i]:
                continue

            # Close any currently open position at this bar's price.
            if entry_idx is not None:
                exit_price = price.iloc[i]
                exit_date = positions.index[i]
                pnl = (exit_price - entry_price) * entry_direction
                trades.append({
                    "pnl": float(pnl),
                    "return": float(pnl / entry_price),
                    "entry_date": str(entry_date.date()),
                    "exit_date": str(exit_date.date()),
                })
                entry_idx = None
                entry_price = None
                entry_date = None
                entry_direction = None

            # Open the new position at this bar's price (if it is non-zero).
            new_pos = positions.iloc[i]
            if new_pos != 0:
                entry_idx = i
                entry_price = price.iloc[i]
                entry_date = positions.index[i]
                entry_direction = 1 if new_pos > 0 else -1

        # Mark the final open position to market at the last bar's close.
        # A strategy still holding a position when the data ends (common
        # for long-lookback momentum strategies) would otherwise record no
        # trade at all for that leg: its PnL is in the equity curve but
        # missing from the trade ledger, so trade-level stats (win rate,
        # expectancy, profit factor) understate activity and do not
        # reconcile with the equity curve. The exit is forced by the end
        # of the sample, not by a signal, so it is flagged via
        # `closed_at_end`. A position opened on the very last bar has no
        # later bar to close at and is left unrecorded.
        if entry_idx is not None and entry_idx < n_bars - 1:
            exit_price = price.iloc[-1]
            exit_date = positions.index[-1]
            pnl = (exit_price - entry_price) * entry_direction
            trades.append({
                "pnl": float(pnl),
                "return": float(pnl / entry_price),
                "entry_date": str(entry_date.date()),
                "exit_date": str(exit_date.date()),
                "closed_at_end": True,
            })

    results = {
        "equity_curve": equity,
        "returns": strategy_returns,
        "data": data,
        "strategy": strategy,
        "trades": trades,
        # Panel book diagnostic (None for a single asset or a strategy that
        # does not expose a book). Measurement only -- it does not change
        # the reported P&L.
        "book_diagnostic": book_diagnostic,
        # The pricing convention that produced the reported P&L:
        # "net-exposure" (the default) or "book". Recorded so a result can
        # never be read without knowing how the panel was priced.
        "panel_pricing": effective_pricing,
        "config": {
            "initial_capital": args.initial_capital,
            "commission": args.commission,
            "slippage": args.slippage,
            "impact_coefficient": args.impact_coefficient,
            "impact_model": getattr(args, "impact_model", "linear"),
            "impact_aggregation": impact_aggregation,
            "adv_window": args.adv_window,
            "borrow_cost": args.borrow_cost,
            "funding_cost": args.funding_cost,
            "leverage": getattr(args, "leverage", 1.0),
            "short_exposure": getattr(args, "short_exposure", 0.0),
            "max_impact": getattr(args, "max_impact", None),
            "max_participation_rate": getattr(args, "max_participation_rate", None),
            "regime_participation_rates": regime_participation_rates.copy() if regime_participation_rates is not None else None,
            "strategy": args.strategy,
            "symbol": args.symbol,
            "n_trials": getattr(args, "n_trials", None),
            "risk_free_rate": getattr(args, "risk_free_rate", None),
            "benchmark": getattr(args, "benchmark", None),
            "total_return_benchmark": getattr(args, "total_return_benchmark", False),
            "benchmark_commission": getattr(args, "benchmark_commission", None) if getattr(args, "benchmark_commission", None) is not None else args.commission,
            "benchmark_slippage": getattr(args, "benchmark_slippage", None) if getattr(args, "benchmark_slippage", None) is not None else args.slippage,
            "benchmark_expense_ratio": getattr(args, "benchmark_expense_ratio", None) if getattr(args, "benchmark_expense_ratio", None) is not None else 0.0,
            "benchmark_cost_is_periodic": getattr(args, "benchmark_cost_is_periodic", False),
            "latency": getattr(args, "latency", 0),
            "fill_rate": fill_rate,
            # The execution warmup this run applied, so a consumer of the
            # results knows how many leading bars of the window are not
            # tradable without having to re-derive the convention from the
            # return series. run_backtest zeroes the lagged position
            # instead of dropping it, so the strategy opens on the first
            # executable bar and only the bar with an undefined turnover is
            # dropped -- one bar, against walk_forward.py's two (the
            # difference is intentional and pinned by the cross-path parity
            # tests).
            **execution_warmup_metadata(WARMUP_CONVENTION_RUN_BACKTEST),
            # The requested panel pricing mode and the one that was actually
            # applied. They differ when "book" was requested for a strategy
            # that exposes no book (or for a single asset): the run then
            # falls back to the net-exposure convention.
            "panel_pricing": panel_pricing,
            "panel_pricing_effective": effective_pricing,
        },
    }

    # Opt-in cost-drag caps: validate up front so an invalid cap fails
    # loudly instead of being swallowed by the capacity try/except below
    # (which would silently report capacity=None). Record the effective
    # caps in the config only when set, so unset runs keep the exact
    # default artifact shape.
    _max_borrow_cost = getattr(args, "max_borrow_cost", None)
    _max_funding_cost = getattr(args, "max_funding_cost", None)
    for _label, _value in (
        ("max_borrow_cost", _max_borrow_cost),
        ("max_funding_cost", _max_funding_cost),
    ):
        if _value is not None and (not np.isfinite(_value) or _value <= 0):
            print(f"error: {_label} must be positive and finite, got {_value}")
            return 1
    if _max_borrow_cost is not None or _max_funding_cost is not None:
        results["config"]["max_borrow_cost"] = _max_borrow_cost
        results["config"]["max_funding_cost"] = _max_funding_cost

    # Optional data provenance (the CLI captures DataProvenance at
    # load time) so results are reproducible from the artifacts.
    if data_provenance is not None:
        if isinstance(data_provenance, dict):
            results["data_provenance"] = {
                sym: prov.to_dict() for sym, prov in data_provenance.items()
            }
        else:
            results["data_provenance"] = data_provenance.to_dict()

    # Optional point-in-time validation outcome.
    if pit_result is not None:
        results["point_in_time_validation"] = pit_result
    if split_info is not None:
        results["train_val_test_split"] = split_info

    # Optional survivorship-bias report artifact (multi-symbol panels).
    if survivorship is not None:
        results["survivorship_bias"] = survivorship

    # Bias-controls engagement flag (point-in-time validation and/or
    # survivorship screening on this path). Multiple-testing deflation
    # (Deflated Sharpe) is recorded separately in metrics; this flag is
    # about bias controls engaged during backtest setup/validation.
    if pit_result is not None or survivorship is not None:
        results["bias_controls_engaged"] = True

    # Surface market-impact capacity estimate in the results summary so the
    # single-backtest path reports capacity consistently with walk-forward/
    # CPCV/out-of-sample paths. Build a close/volume frame from the aligned
    # series (handles single-asset, MultiIndex and dict-panel inputs).
    #
    # For a panel the frame keeps one column per constituent, so
    # estimate_capacity applies the same equal-weighted basket rule used by
    # the walk-forward paths: each constituent carries 1/n_assets of the
    # portfolio notional and the *least liquid* constituent binds the
    # portfolio capacity. (The previous code collapsed the panel into a
    # pseudo-asset built from the mean close and the mean volume, which
    # overstated the panel's liquidity and made the two paths disagree.)
    try:
        if is_panel:
            _cap_frame = (
                pd.concat({"close": close, "volume": volume}, axis=1)
                if volume is not None
                else None
            )
        else:
            _cap_frame = pd.DataFrame({"close": close, "volume": volume})
        if _cap_frame is None:
            results["capacity"] = None
            results["capacity_trend"] = None
        else:
            _cap = estimate_capacity(
                _cap_frame, args.impact_coefficient, adv_window=args.adv_window,
                max_participation_rate=max_participation_rate,
                regime_participation_rates=regime_participation_rates,
                borrow_cost=args.borrow_cost, funding_cost=args.funding_cost,
                leverage=getattr(args, "leverage", 1.0),
                short_exposure=getattr(args, "short_exposure", 0.0),
                max_borrow_cost=_max_borrow_cost,
                max_funding_cost=_max_funding_cost,
                regime_impact_coefficients=_regime_impact_coefficients,
            )
            results["capacity"] = _cap.get("estimated_capacity")
            # Capacity trend: the per-period capacity distribution over the
            # backtest window, so a liquidity squeeze inside the window is
            # visible instead of being hidden behind the last bar's
            # point-in-time reading. None when impact is disabled or ADV is
            # not estimable.
            results["capacity_trend"] = _cap.get("capacity_trend")
    except Exception:
        results["capacity"] = None
        results["capacity_trend"] = None

    # Book-based capacity: the capacity implied by the trade sizes the
    # strategy actually executes, next to the basket-based estimate above
    # (which assumes an equal-weight basket rebalancing 1/n per
    # constituent). A book that trades more per period than that supports
    # less capital, a book that trades less supports more; the two agree
    # exactly for a book that trades 1/n per constituent every period.
    #
    # Reported in the "book" pricing mode only, so the default net-exposure
    # path keeps a single capacity number. None when the mode is not "book",
    # when impact is disabled, when the panel carries no volume, or when
    # the strategy exposes no book. Two book-based capacities are reported
    # side by side: the panel ("|dw|") rule and the dollar-consistent
    # "notional-weighted" ("dw^2") rule, which is the capacity consistent
    # with the notional-weighted impact charge.
    results["capacity_book"] = None
    results["capacity_book_trend"] = None
    results["capacity_notional_weighted"] = None
    results["capacity_notional_weighted_trend"] = None
    if held_book is not None:
        try:
            _book_cap = book_capacity_estimate(
                held_book,
                close,
                volume,
                impact_coefficient=args.impact_coefficient,
                adv_window=args.adv_window,
                impact_aggregation=impact_aggregation,
            )
            results["capacity_book"] = _book_cap.get("estimated_capacity")
            results["capacity_book_trend"] = _book_cap.get("capacity_trend")
            results["capacity_notional_weighted"] = _book_cap.get(
                "estimated_capacity_notional_weighted"
            )
            results["capacity_notional_weighted_trend"] = _book_cap.get(
                "capacity_notional_weighted_trend"
            )
        except Exception:
            results["capacity_book"] = None
            results["capacity_book_trend"] = None
            results["capacity_notional_weighted"] = None
            results["capacity_notional_weighted_trend"] = None

    try:
        _regime_results = add_regime_analysis_to_results(
            {"returns": strategy_returns},
            data,
            returns_key="returns",
            close_key="close",
            config=RegimeConfig(),
        )
        results["regime_analysis"] = _regime_results.get("regime_analysis")
    except Exception:
        results["regime_analysis"] = None

    # Regime-concentration robustness diagnostic: whether the strategy's edge
    # is diversified across regimes or concentrated in a single one. A
    # measurement only; it changes no return, cost, impact or capacity number.
    try:
        results["regime_robustness"] = regime_concentration_diagnostic(
            results.get("regime_analysis") or {},
        )
    except Exception:
        results["regime_robustness"] = None

    # Optional buy-and-hold benchmark baseline(s).
    # The benchmark return for period t is the close-to-close return
    # from t-1 to t (no shift): the strategy already trades at the next
    # period's open, so this is an apples-to-apples comparison window.
    # Align to the strategy returns index on common trading dates (inner
    # join handles a benchmark that is a strict superset of the strategy
    # date range without misaligning).
    # When multiple benchmarks are provided, each is processed separately.
    if benchmark is not None:
        # Handle multiple benchmarks
        if isinstance(benchmark, list):
            # Process each benchmark separately
            benchmark_results = []
            for i, bench in enumerate(benchmark):
                if getattr(args, "total_return_benchmark", False):
                    benchmark_returns = _compute_benchmark_total_return(bench)
                else:
                    benchmark_returns = bench["close"].pct_change()
                _, aligned_benchmark = strategy_returns.align(benchmark_returns, join="inner")
                if len(aligned_benchmark) > 0:
                    benchmark_results.append(aligned_benchmark)
                else:
                    benchmark_results.append(None)
            # When exactly one benchmark is provided, keep the single-benchmark
            # path so calculate_metrics() emits the non-prefixed keys
            # (alpha, beta, benchmark_total_return, ...) expected by
            # existing callers and tests. The multi-benchmark path
            # (benchmark_list + Deflated Alpha correction) is only used
            # when 2+ benchmarks are supplied.
            if len(benchmark_results) == 1 and benchmark_results[0] is not None:
                results["benchmark"] = benchmark_results[0]
            elif len(benchmark_results) > 1:
                results["benchmark_list"] = benchmark_results
        else:
            # Single benchmark (backward compatibility)
            if getattr(args, "total_return_benchmark", False):
                benchmark_returns = _compute_benchmark_total_return(benchmark)
            else:
                benchmark_returns = benchmark["close"].pct_change()
            _, aligned_benchmark = strategy_returns.align(benchmark_returns, join="inner")
            if len(aligned_benchmark) > 0:
                results["benchmark"] = aligned_benchmark

    return results


def signals_active(signals: pd.Series) -> bool:
    """Return True if the signal series ever takes a non-zero position.

    A strategy that never takes a position (e.g. a lookback longer than the
    data window leaves every rolling indicator NaN, so the signal stays flat
    at 0) produces no trades and meaningless zero returns. Callers should
    skip such parameter sets rather than ranking them as "optimal".

    NaN values are explicitly excluded: a signal that is entirely NaN
    (e.g., from an indicator with a lookback longer than the data) is
    treated as flat, not active.
    """
    return bool((signals.notna() & (signals != 0)).any())


def _run_backtest_sweep_coefficient(args, data, strategy, provenance, benchmark,
                                   impact_coefficient=None, borrow_cost=None,
                                   funding_cost=None, commission=None,
                                   slippage=None, fill_rate=None,
                                   latency=None, max_impact=None,
                                   survivorship=None):
    """Run backtest for a single cost coefficient.

    No file I/O or stdout; returns per-coefficient metrics dict.
    """
    if impact_coefficient is None:
        impact_coefficient = args.impact_coefficient
    if borrow_cost is None:
        borrow_cost = args.borrow_cost
    if funding_cost is None:
        funding_cost = args.funding_cost
    if commission is None:
        commission = args.commission
    if slippage is None:
        slippage = args.slippage
    if fill_rate is None:
        fill_rate = args.fill_rate
    if latency is None:
        latency = args.latency
    if max_impact is None:
        max_impact = getattr(args, "max_impact", None)

    class SweepArgs:
        def __init__(self, base):
            for k, v in base.__dict__.items():
                setattr(self, k, v)
            self.impact_coefficient = impact_coefficient
            self.borrow_cost = borrow_cost
            self.funding_cost = funding_cost
            self.commission = commission
            self.slippage = slippage
            self.fill_rate = fill_rate
            self.latency = latency
            self.max_impact = max_impact

    sweep_args = SweepArgs(args)
    results = run_backtest(data, strategy, sweep_args,
                           data_provenance=provenance, benchmark=benchmark, survivorship=survivorship)

    rfr = getattr(args, "risk_free_rate", None)
    metrics = calculate_metrics(results) if rfr is None else calculate_metrics(results, risk_free_rate=rfr)

    # Same resolution block the single-run path attaches, built on the very
    # return series the Deflated Sharpe Ratio was computed on.
    metrics["test_resolution"] = _build_test_resolution(
        metrics, results.get("returns")
    )

    return {
        "impact_coefficient": impact_coefficient,
        "borrow_cost": borrow_cost,
        "funding_cost": funding_cost,
        "commission": commission,
        "slippage": slippage,
        "fill_rate": fill_rate,
        "latency": latency,
        "max_impact": max_impact,
        "total_return": metrics.get("total_return", 0.0),
        "annualized_return": metrics.get("annualized_return", 0.0),
        "sharpe_ratio": metrics.get("sharpe_ratio", 0.0),
        "max_drawdown": metrics.get("max_drawdown", 0.0),
        "test_resolution": metrics.get("test_resolution"),
        # Whether this sweep point's Sharpe is below the resolution of this
        # sweep point's own statistics: a statement about the sample, not a
        # verdict on the point. None when the run carried no significance test
        # (or the resolution could not be computed) -- "unknown", never "no".
        "sharpe_below_resolution": _sweep_sharpe_below_resolution(
            metrics.get("sharpe_ratio"), metrics.get("test_resolution")
        ),
    }


def _print_sweep_table(
    title: str,
    first_header: str,
    leads: List[str],
    results: List[Dict[str, Any]],
) -> None:
    """Print a cost-sweep table with each point's resolution beside its Sharpe.

    ``leads`` holds the already-formatted leading column of each sweep point
    (the swept coefficient), in the same order as ``results``.
    """
    print(f"\n{title}:")
    print(f"{first_header}\treturn\tann_ret\tSharpe\tmaxDD\tminSR\tnote")
    for lead, result in zip(leads, results):
        min_sharpe, note = _sweep_resolution_fields(result)
        print(
            f"{lead}\t{result['total_return']:.4f}\t"
            f"{result['annualized_return']:.4f}\t"
            f"{result['sharpe_ratio']:.4f}\t"
            f"{result['max_drawdown']:.4f}\t{min_sharpe}\t{note}"
        )
    _print_sweep_resolution_note(results)


def main():
    args = parse_args()

    # Fail fast on the cap-sweep flags. They are declared (so the error is
    # explicit) but no handler consumes them; accepting them would run an
    # uncapped backtest while the researcher believes a cap sweep executed.
    _max_borrow_costs = getattr(args, "max_borrow_costs", None)
    _max_funding_costs = getattr(args, "max_funding_costs", None)
    if _max_borrow_costs is not None or _max_funding_costs is not None:
        _requested = []
        if _max_borrow_costs is not None:
            _requested.append(f"--max-borrow-costs {list(_max_borrow_costs)}")
        if _max_funding_costs is not None:
            _requested.append(f"--max-funding-costs {list(_max_funding_costs)}")
        print(
            "error: " + " and ".join(_requested) + " (the cap-sweep variants) are "
            "not implemented and would be silently ignored. Use --max-borrow-cost / "
            "--max-funding-cost for a single cap, or --borrow-costs / --funding-costs "
            "to sweep the underlying cost instead.",
            file=sys.stderr,
        )
        return 1

    print(f"Loading data from {args.data}...")
    survivorship = None
    if getattr(args, "multi_symbol", False):
        print("Multi-symbol mode: loading the full symbol universe...")
        data, provenance, dropped = load_multi_symbol(
            args.data,
            return_provenance=True,
            return_dropped=True,
            adjust_splits=getattr(args, "adjust_splits", False),
        )
        if dropped:
            print(
                f"  WARNING: {len(dropped)} symbol(s) dropped due to data "
                f"validation failures and excluded from the loaded universe: "
                f"{dropped}"
            )
        if not data:
            print("No symbols could be loaded from the multi-symbol file!")
            return 1
        survivorship = detect_survivorship_bias(data, dropped_symbols=dropped)
        _print_survivorship_report(survivorship)
        for sym, prov in provenance.items():
            print(
                f"  {sym}: {prov.final_shape[0]} rows, "
                f"checksum {prov.checksum}"
            )
    else:
        data, provenance = load_data(
            args.data,
            symbol=args.symbol,
            start=args.start,
            end=args.end,
            return_provenance=True,
            adjust_splits=getattr(args, "adjust_splits", False),
        )
        print(
            f"Loaded {provenance.final_shape[0]} rows x "
            f"{provenance.final_shape[1]} columns "
            f"(checksum {provenance.checksum})"
        )

    # Multi-symbol frames are validated per symbol inside
    # load_multi_symbol (failing symbols are dropped there).
    if not isinstance(data, dict) and not validate_data(data):
        print("Data validation failed!")
        return 1

    # Optional benchmark baseline (buy-and-hold comparison).
    # --benchmark accepts one or more paths (nargs="+"), so args.benchmark
    # is a list. Each path is loaded separately and the resulting
    # DataFrames are passed as a list to run_backtest(), which aligns
    # each one independently and supports multiple-testing correction
    # across benchmarks.
    benchmark = None
    benchmark_provenance = None
    benchmark_provenances = []
    benchmark_paths = getattr(args, "benchmark", None)
    if benchmark_paths:
        # Normalize to a list of paths for uniform handling.
        if isinstance(benchmark_paths, str):
            benchmark_paths = [benchmark_paths]
        benchmark_frames = []
        benchmark_provenances = []
        # Resolve benchmark names
        bench_names = getattr(args, "benchmark_names", None) or getattr(args, "benchmark_name", None)
        if bench_names:
            if len(bench_names) != len(benchmark_paths):
                # If lengths mismatch, try to be tolerant - pad/truncate
                if len(bench_names) < len(benchmark_paths):
                    bench_names = bench_names + [None] * (len(benchmark_paths) - len(bench_names))
                else:
                    bench_names = bench_names[:len(benchmark_paths)]
        else:
            bench_names = [None] * len(benchmark_paths)
        for i, path in enumerate(benchmark_paths):
            print(f"Loading benchmark data from {path}...")
            bench_df, bench_prov = load_data(path, return_provenance=True, adjust_splits=getattr(args, "adjust_splits", False))
            print(
                f"Loaded benchmark: {bench_prov.final_shape[0]} rows "
                f"(checksum {bench_prov.checksum}, "
                f"total_return_type: {bench_prov.total_return_type})"
            )
            if getattr(args, "total_return_benchmark", False):
                if bench_prov.total_return_type == "total":
                    print("Using total-return benchmark (dividends/adj_close included)")
                else:
                    print("Warning: --total-return-benchmark requested but benchmark data has no dividends/adj_close column; falling back to price-only returns")
            if not validate_data(bench_df):
                print("Benchmark data validation failed!")
                return 1
            # Attach name to provenance
            if hasattr(bench_prov, '__dict__'):
                name = bench_names[i]
                if name is None:
                    try:
                        name = Path(path).stem
                    except Exception:
                        name = str(path)
                try:
                    # Set attribute if possible
                    setattr(bench_prov, 'name', name)
                except Exception:
                    pass
            benchmark_frames.append(bench_df)
            benchmark_provenances.append(bench_prov)
        # Pass the list of benchmark DataFrames to run_backtest();
        # a single-element list is also accepted (backward compatible).
        benchmark = benchmark_frames if len(benchmark_frames) > 1 else benchmark_frames[0]
        # Keep all provenances (preserves traceability for multi-benchmark runs).
        benchmark_provenance = benchmark_provenances
        # Stash all provenances on args so downstream code can serialize them.
        args._benchmark_provenances = benchmark_provenances

    print(f"Building strategy: {args.strategy}...")
    strategy = build_strategy(args.strategy, args.params)


    # Cost sweeps: when a list of coefficients/costs is provided, run once per
    # value, write a sweep artifact, and return. Single-float behavior unchanged.
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    if getattr(args, "impact_coefficients", None) is not None and len(args.impact_coefficients) > 1:
        sweep_results = []
        for coeff in args.impact_coefficients:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, coeff,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_impact_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"impact_coefficients": args.impact_coefficients, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        # Print degradation table
        if sweep_results:
            _print_sweep_table(
                "Impact coefficient sweep",
                "coeff",
                [f"{r['impact_coefficient']:.4f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "borrow_costs", None) is not None and len(args.borrow_costs) > 1:
        sweep_results = []
        for cost in args.borrow_costs:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, args.impact_coefficient, borrow_cost=cost,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_borrow_cost_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"borrow_costs": args.borrow_costs, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Borrow cost sweep",
                "cost",
                [f"{r['borrow_cost']:.4f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "funding_costs", None) is not None and len(args.funding_costs) > 1:
        sweep_results = []
        for cost in args.funding_costs:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, args.impact_coefficient, borrow_cost=args.borrow_cost, funding_cost=cost,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_funding_cost_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"funding_costs": args.funding_costs, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Funding cost sweep",
                "cost",
                [f"{r['funding_cost']:.4f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "commissions", None) is not None and len(args.commissions) > 1:
        sweep_results = []
        for cost in args.commissions:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, commission=cost,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_commission_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"commissions": args.commissions, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Commission sweep",
                "comm",
                [f"{r['commission']:.6f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "slippages", None) is not None and len(args.slippages) > 1:
        sweep_results = []
        for cost in args.slippages:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, slippage=cost,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_slippage_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"slippages": args.slippages, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Slippage sweep",
                "slip",
                [f"{r['slippage']:.6f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "fill_rates", None) is not None and len(args.fill_rates) > 1:
        sweep_results = []
        for rate in args.fill_rates:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, fill_rate=rate,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_fill_rate_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"fill_rates": args.fill_rates, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Fill rate sweep",
                "rate",
                [f"{r['fill_rate']:.4f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "latencies", None) is not None and len(args.latencies) > 1:
        sweep_results = []
        for lat in args.latencies:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, latency=lat,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_latency_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"latencies": args.latencies, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Latency sweep",
                "lat",
                [f"{r['latency']}" for r in sweep_results],
                sweep_results,
            )
        return 0

    if getattr(args, "max_impacts", None) is not None and len(args.max_impacts) > 1:
        sweep_results = []
        for val in args.max_impacts:
            sweep_results.append(
                _run_backtest_sweep_coefficient(
                    args, data, strategy, provenance, benchmark, max_impact=val,
                    survivorship=survivorship,
                )
            )
        sweep_path = output_dir / "run_backtest_max_impact_sweep.json"
        with open(sweep_path, "w") as f:
            json.dump({"max_impacts": args.max_impacts, "results": sweep_results}, f, indent=2)
        print(f"Sweep results saved to: {sweep_path}")
        if sweep_results:
            _print_sweep_table(
                "Max impact sweep",
                "max_impact",
                [f"{r['max_impact']:.6f}" for r in sweep_results],
                sweep_results,
            )
        return 0

    print("Running backtest...")
    results = run_backtest(data, strategy, args, data_provenance=provenance, benchmark=benchmark, survivorship=survivorship)
    if isinstance(results, int):
        return results
    # Thread benchmark provenance through results for downstream serialization
    try:
        if benchmark_provenance is not None:
            results["benchmark_provenance"] = benchmark_provenance
    except Exception:
        pass

    # Rewrite the load_timestamp (wall-clock time at load) to the input
    # file's mtime BEFORE anything downstream renders or persists it.
    # The tear sheet HTML, the JSON summary and the persisted
    # data_provenance.json all carry this timestamp, so sanitizing here is
    # the single point that makes the whole artifact set reproducible.
    _sanitize_provenance_timestamps(results)

    # Surface point-in-time validation results in the logs and
    # abort in strict mode before investing more in the run.
    pit = results.get("point_in_time_validation")
    if pit is not None and _handle_point_in_time_results(
        pit, getattr(args, "point_in_time_strict", False)
    ):
        return 1

    print("Calculating performance metrics...")
    rfr = getattr(args, "risk_free_rate", None)
    metrics = calculate_metrics(results, risk_free_rate=rfr) if rfr is not None else calculate_metrics(results)
    metrics["capacity"] = results.get("capacity")
    metrics["capacity_trend"] = results.get("capacity_trend")
    # Book-based capacity: the capacity implied by the strategy's own trade
    # sizes (book pricing mode only). None in the net-exposure mode.
    metrics["capacity_book"] = results.get("capacity_book")
    metrics["capacity_book_trend"] = results.get("capacity_book_trend")
    # Panel book diagnostic: the per-asset book the strategy holds against
    # the framework's net-exposure pricing. None for a single asset or a
    # strategy without a book.
    metrics["book_diagnostic"] = results.get("book_diagnostic")
    book_diagnostic = results.get("book_diagnostic")

    # What the significance tests this run reports could have detected at the
    # sample size actually available: the smallest confirmable effect. The
    # statistic is read straight out of `metrics` (the Deflated Sharpe Ratio
    # `calculate_metrics` attached, and the aggregate Deflated Alpha Ratio it
    # attached for a multi-benchmark run) and inverted on the very return
    # series those statistics were computed on -- `results["returns"]`, the
    # same series `calculate_metrics` passes to `deflated_sharpe_ratio` -- so
    # the resolution reported is the resolution of *that* statistic and not of
    # some other series. A measurement, not a correction: no p-value, no
    # verdict and no other reported number is changed.
    metrics["test_resolution"] = _build_test_resolution(
        metrics, results.get("returns")
    )

    # Panel pricing mode: which convention produced the reported P&L. It is
    # printed before every number so a result can never be read without
    # knowing how the panel was priced.
    _requested_pricing = (results.get("config") or {}).get("panel_pricing", "net-exposure")
    _effective_pricing = results.get("panel_pricing", _requested_pricing)
    if _effective_pricing == "book":
        print(
            "Panel pricing mode: book (the portfolio return is the true "
            "per-asset book return sum_i w_i r_i, and the costs are charged "
            "on the book: gross turnover, short legs and gross exposure)."
        )
    elif _requested_pricing == "book":
        print(
            "Panel pricing mode: net-exposure (FALLBACK: --panel-pricing "
            "book was requested, but this strategy/data exposes no per-asset "
            "book, so the run used the net-exposure convention)."
        )
    else:
        print(
            "Panel pricing mode: net-exposure (the portfolio return is "
            "net_exposure x mean(asset returns))."
        )

    # Execution warmup: how many leading bars of the window are not
    # tradable under the convention this run applied. Printed next to the
    # pricing mode so a result can never be read without knowing it.
    _warmup = (results.get("config") or {}).get("warmup_convention")
    _warmup_bars = (results.get("config") or {}).get("execution_warmup_bars")
    if _warmup is not None and _warmup_bars is not None:
        print(
            f"Execution warmup: {_warmup} ({_warmup_bars} bar(s) dropped "
            "from the front of the window; the position is opened on the "
            "first executable bar)."
        )

    if book_diagnostic:
        if _effective_pricing == "book":
            print(
                "Panel Book Diagnostic (the reported P&L uses the book "
                "convention; the net-exposure pricing is shown for "
                "comparison):"
            )
        else:
            print(
                "Panel Book Diagnostic (measurement only -- the reported P&L "
                "is unchanged):"
            )
        print(f"  Gross book (mean sum|w|):     {book_diagnostic['gross_book']:.4f}")
        print(f"  Net exposure (book):          {book_diagnostic['net_exposure']:.4f}")
        print(f"  Net exposure (framework):      {book_diagnostic['framework_net_exposure']:.4f}")
        print(f"  Gross turnover (book):         {book_diagnostic['gross_turnover']:.4f}")
        print(
            "  Turnover charged by the model: "
            f"{book_diagnostic.get('charged_turnover', book_diagnostic['framework_turnover']):.4f}"
            f"  (cost basis: {book_diagnostic.get('cost_basis', 'net-exposure')})"
        )
        print(
            f"  Periods with a book:           "
            f"{book_diagnostic['n_periods_with_book']}/{book_diagnostic['n_periods']}"
        )
        _gap_bps = book_diagnostic.get("return_gap_bps")
        _gap_total = book_diagnostic.get("return_gap_total")
        if _gap_bps is not None:
            print(
                f"  Return gap (framework - book): {_gap_bps:.2f} bps/period "
                f"({_gap_total:.2%} cumulative, pre-cost)"
            )
            print(
                f"  Book return (pre-cost):        "
                f"{book_diagnostic['book_total_return']:.2%}; reported "
                f"(net of costs): "
                f"{book_diagnostic.get('reported_total_return', book_diagnostic['framework_total_return_after_costs']):.2%}"
            )
        if _effective_pricing == "book":
            print(
                "  Cost basis: book. Commission and slippage are charged on "
                "the book's gross turnover (the charged turnover above now "
                "equals the gross turnover), borrow on its short legs and "
                "funding on its gross exposure. The trade ledger is built "
                "from the book, one round trip per asset."
            )
            print(
                "  Residual approximation: the market-impact model charges "
                "the equal-weighted mean of the per-asset impacts over the "
                "whole panel, so a period in which only some names trade is "
                "charged less than the participation actually consumed (see "
                "the impact participation block below)."
            )
        else:
            print(
                "  NOTE: the costs are charged on the net exposure "
                "(|d net exposure|), so the book's own rotation is "
                "under-charged (compare gross turnover with the charged "
                "turnover above). Use --panel-pricing book to price and "
                "cost the book itself."
            )
        for _line in format_impact_dilution_lines(book_diagnostic):
            print(_line)

    # Capacity: the basket-based estimate (the framework's convention) and,
    # in the book pricing mode, the book-based estimate next to it. Printed
    # in the book mode only, so the default path's output is unchanged.
    _capacity_basket = results.get("capacity")
    _capacity_book = results.get("capacity_book")
    if _effective_pricing == "book" and _capacity_book is not None:
        print("Capacity (market impact):")
        if _capacity_basket is not None:
            print(
                "  Basket-based (equal 1/n per constituent): "
                f"{_capacity_basket:,.2f}"
            )
        print(
            "  Book-based (the strategy's own trade sizes): "
            f"{_capacity_book:,.2f}"
        )
        _cap_book_trend = results.get("capacity_book_trend") or {}
        _cap_book_min = _cap_book_trend.get("min_capacity")
        if _cap_book_min is not None:
            print(
                "  Book-based, worst reading in the window:    "
                f"{_cap_book_min:,.2f}"
            )
        print(
            "  The book-based estimate is the equity level at which one of "
            "the strategy's own rebalances reaches the impact threshold; "
            "the basket-based estimate assumes an equal-weight basket that "
            "rebalances 1/n per constituent. The two agree exactly for a "
            "book that rebalances 1/n per constituent every period."
        )
        if _capacity_book > 0:
            print(
                f"  The strategy trades {args.initial_capital:,.2f} of "
                f"equity: {args.initial_capital / _capacity_book:.2f}x the "
                "book-based capacity."
            )

    # Single-strategy Sharpe significance (Probabilistic Sharpe Ratio).
    psr = metrics.get("probabilistic_sharpe")
    if psr is not None:
        print(
            f"Probabilistic Sharpe Ratio: {psr['probabilistic_sharpe_ratio']:.4f} "
            f"(p-value {psr['p_value']:.4f} vs SR*={psr.get('benchmark_sharpe', 0.0):.4f}, "
            f"{psr['n_observations']} obs)"
        )
    # Multiple-testing correction: when the number of development
    # trials was reported (--n-trials), echo the Deflated Sharpe
    # Ratio that calculate_metrics attached to the metrics.
    dsr = metrics.get("deflated_sharpe")
    if dsr is not None:
        print(
            f"Deflated Sharpe Ratio: {dsr['deflated_sharpe_ratio']:.4f} "
            f"(p-value {dsr['p_value']:.4f}, expected max Sharpe "
            f"{dsr['expected_max_sharpe']:.4f}, {dsr['n_trials']} trials)"
        )
    # The aggregate Deflated Alpha Ratio (multi-benchmark runs): the
    # statistic the alpha resolution below belongs to.
    _print_deflated_alpha(metrics.get("deflated_alpha"))
    # What the significance tests could have detected at the sample size
    # actually available: the smallest confirmable effect. A measurement, not
    # a correction -- it changes no verdict and no reported number.
    _print_test_resolution(metrics.get("test_resolution"))

    print("Generating report...")
    generate_report(metrics, args.output, symbol=args.symbol, strategy_name=args.strategy)
    generate_tear_sheet(results, metrics, args.output, symbol=args.symbol, strategy_name=args.strategy)

    # Persist provenance and survivorship artifacts alongside the
    # other outputs so the backtest can be reproduced and audited.
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    prov_path = output_dir / "data_provenance.json"
    prov_data = results.get("data_provenance")
    # Sanitize load_timestamp for reproducibility (use source file mtime if available)
    try:
        from datetime import datetime, UTC
        if isinstance(prov_data, dict):
            # Single symbol case or multi-symbol dict
            if all(isinstance(v, dict) for v in prov_data.values()) and len(prov_data) > 0:
                for k, v in prov_data.items():
                    sp = v.get("source_path") or v.get("source")
                    if sp and "load_timestamp" in v:
                        try:
                            v["load_timestamp"] = datetime.fromtimestamp(
                                Path(sp).stat().st_mtime, UTC
                            ).isoformat().replace("+00:00", "Z")
                        except Exception:
                            pass
            elif "source_path" in prov_data:
                sp = prov_data.get("source_path")
                if sp and "load_timestamp" in prov_data:
                    try:
                        prov_data["load_timestamp"] = datetime.fromtimestamp(
                            Path(sp).stat().st_mtime, UTC
                        ).isoformat().replace("+00:00", "Z")
                    except Exception:
                        pass
    except Exception:
        pass
    with open(prov_path, "w") as f:
        json.dump(prov_data, f, indent=2, default=str)
    print(f"Data provenance saved to: {prov_path}")

    if benchmark_provenance is not None or len(benchmark_provenances) > 0:
        bench_prov_path = output_dir / "benchmark_provenance.json"
        # Build the data
        bench_data = None
        if len(benchmark_provenances) == 1:
            bench_data = benchmark_provenances[0].to_dict()
        elif len(benchmark_provenances) > 1:
            bench_data = [p.to_dict() for p in benchmark_provenances]
        elif isinstance(benchmark_provenance, list):
            if len(benchmark_provenance) == 1:
                p = benchmark_provenance[0]
                bench_data = p.to_dict() if hasattr(p, 'to_dict') else p
            else:
                bench_data = [p.to_dict() if hasattr(p, 'to_dict') else p for p in benchmark_provenance]
        else:
            bp = benchmark_provenance
            bench_data = bp.to_dict() if hasattr(bp, 'to_dict') else bp
        # Sanitize
        try:
            from datetime import datetime, UTC
            def sanitize_b(d):
                if isinstance(d, dict):
                    sp = d.get("source_path")
                    if sp and "load_timestamp" in d:
                        try:
                            d["load_timestamp"] = datetime.fromtimestamp(
                                Path(sp).stat().st_mtime, UTC
                            ).isoformat().replace("+00:00", "Z")
                        except Exception:
                            pass
                return d
            if isinstance(bench_data, list):
                for b in bench_data:
                    sanitize_b(b)
            else:
                sanitize_b(bench_data)
        except Exception:
            pass
        with open(bench_prov_path, "w") as f:
            json.dump(bench_data, f, indent=2, default=str)
        print(f"Benchmark provenance saved to: {bench_prov_path}")

    if survivorship is not None:
        surv_path = output_dir / "survivorship_bias.json"
        with open(surv_path, "w") as f:
            json.dump(survivorship, f, indent=2, default=str)
        print(f"Survivorship bias report saved to: {surv_path}")

    # Optionally emit a flattened capacity/cost CSV so the cost-aware capacity
    # breakdown (point-in-time capacity plus the per-window trend distribution)
    # is directly consumable by spreadsheet/analysis tools alongside the JSON
    # tear-sheet summary. Mirrors the walk-forward CLI's --output-format csv:
    # the JSON artifact is always written; csv mode adds backtest_summary.csv.
    # A single backtest has one capacity reading (the last bar's ADV), so this
    # is a single flattened row keyed on the run's symbol/strategy rather than
    # the per-period rows the walk-forward path emits.
    if getattr(args, "output_format", "json") == "csv":
        _cap = results.get("capacity")
        _trend = results.get("capacity_trend") or {}
        _parsed_regime_rates = (results.get("config") or {}).get("regime_participation_rates")
        _summary_row = {
            "symbol": args.symbol,
            "strategy": args.strategy,
            "capacity": _cap,
            "impact_coefficient": args.impact_coefficient,
            "borrow_cost": args.borrow_cost,
            "funding_cost": args.funding_cost,
            "leverage": getattr(args, "leverage", 1.0),
            "short_exposure": getattr(args, "short_exposure", 0.0),
            "max_participation_rate": getattr(args, "max_participation_rate", None),
            "regime_participation_rates": json.dumps(_parsed_regime_rates) if _parsed_regime_rates is not None else None,
            "capacity_book": results.get("capacity_book"),
            "capacity_notional_weighted": results.get("capacity_notional_weighted"),
            "trend_n_periods": _trend.get("n_periods"),
            "trend_min_capacity": _trend.get("min_capacity"),
            "trend_median_capacity": _trend.get("median_capacity"),
            "trend_max_capacity": _trend.get("max_capacity"),
            "trend_last_capacity": _trend.get("last_capacity"),
            "trend_min_to_median_ratio": _trend.get("min_to_median_ratio"),
            "trend_last_to_median_ratio": _trend.get("last_to_median_ratio"),
        }
        csv_path = output_dir / "backtest_summary.csv"
        pd.DataFrame([_summary_row]).to_csv(csv_path, index=False)
        print(f"Backtest capacity CSV saved to: {csv_path}")

    print(f"Backtest complete! Results saved to {args.output}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())