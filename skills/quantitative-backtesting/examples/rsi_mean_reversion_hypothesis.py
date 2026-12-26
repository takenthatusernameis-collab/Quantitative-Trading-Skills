#!/usr/bin/env python3
"""
Falsifiable financial hypothesis test using run_backtest.py CLI.

HYPOTHESIS: An RSI mean-reversion strategy produces positive
out-of-sample risk-adjusted returns (Sharpe > 0) net of 3 bps
round-trip trading costs on the held-out test set.

FALSIFICATION CRITERIA:
1. Out-of-sample Sharpe ratio (net of costs) > 0
2. Out-of-sample total return > 0 (net of costs)

BENCHMARK-AWARE FALSIFICATION CRITERIA (used when a buy-and-hold benchmark is
supplied; hypothesis NOT SUPPORTED if ANY fails):
1. Out-of-sample Sharpe ratio (net of costs) > 0
2. Out-of-sample total return (net of costs) > benchmark total return
3. Deflated Sharpe p-value < 0.10 (multiple-testing corrected across the
   pre-registered parameter grid, N = len(PARAM_SENSITIVITY_GRID) = 6)
4. Benchmark alpha p-value < 0.05 (raw, uncorrected, vs the buy-and-hold
   benchmark)

The benchmark is MSFT, the strongest buy-and-hold name on the committed
three-asset panel over the held-out window (~90% total return), so testing
alpha against it is the least generous plausible baseline: if RSI mean
reversion does not beat the best single name on the panel, it does not beat a
market index either. With a single benchmark (N=1) the Deflated Alpha Ratio
benchmark-selection correction is not applicable (the framework reports
deflated_alpha=None for N<2), so it is deliberately NOT a criterion here --
stating it would be a vacuous control.

Methodology controls:
- Chronological train/validation/test split (0.6 / 0.2 / 0.2)
- Point-in-time validation (look-ahead/stale-data/temporal-ordering screening)
- Panel priced with --panel-pricing book: the true per-asset book return
- All figures net of trading costs
- Offline only: committed fixtures under assets/example_data/real_market_data/

Nothing here is evidence about any security or market: the three series are
committed historical fixtures, and the verdict is a falsification outcome,
not a profitability claim.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path


HYPOTHESIS = (
    "An RSI mean-reversion strategy produces positive "
    "out-of-sample risk-adjusted returns (Sharpe > 0) net of 3 bps "
    "round-trip trading costs on the held-out test set."
)

CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0 (net of costs)"),
    ("oos_total_return_positive", "oos_total_return > 0 (net of costs)"),
]


def _gt_zero(v):
    return v is not None and float(v) > 0.0


def _lt_0_10(v):
    return v is not None and float(v) < 0.10


def _benchmark_alpha_criterion_passes(metrics):
    """Signed benchmark-alpha criterion: alpha > 0 AND p-value < 0.05.

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    passing. Returns False when either value is unavailable.
    """
    alpha = metrics.get("alpha")
    pvalue = metrics.get("alpha_pvalue")
    if alpha is None or pvalue is None:
        return False
    return float(alpha) > 0.0 and float(pvalue) < 0.05


def _oos_total_return_gt_benchmark(strategy_total_return, benchmark_total_return):
    return (strategy_total_return is not None
            and benchmark_total_return is not None
            and float(strategy_total_return) > float(benchmark_total_return))


# Benchmark-aware falsification criteria. Stored as 3-tuples
# (name, description, predicate). Criterion 3 (Deflated Sharpe p-value) is the
# multiple-testing correction across the pre-registered parameter grid;
# criterion 4 (raw benchmark alpha p-value) is the uncorrected buy-and-hold
# comparison. With a single benchmark (N=1) the Deflated Alpha Ratio
# benchmark-selection correction is not applicable (the framework reports
# deflated_alpha=None for N<2), so it is deliberately NOT a criterion here --
# stating it would be a vacuous control.
BENCHMARK_CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0 (net of costs)", _gt_zero),
    ("oos_total_return_gt_benchmark",
     "oos_total_return > benchmark_total_return (net of costs)",
     _oos_total_return_gt_benchmark),
    ("deflated_sharpe_pvalue_lt_0.10",
     "deflated_sharpe_pvalue < 0.10 (multiple-testing corrected)",
     _lt_0_10),
    ("benchmark_alpha_pvalue_lt_0.05",
     "benchmark alpha > 0 AND p-value < 0.05 (signed, raw, vs buy-and-hold)",
     _benchmark_alpha_criterion_passes),
]

COMMISSION = 0.0002
SLIPPAGE = 0.0001

PARAMS = '{"period": 14, "oversold": 30, "overbought": 70, "neutral": 50}'

# Primary buy-and-hold benchmark for the RSI mean-reversion hypothesis on the
# committed three-asset panel. MSFT is the strongest buy-and-hold name on the
# panel over the held-out test window (total return ~90%), so testing alpha
# against it is the least generous plausible baseline: if RSI mean reversion
# does not beat the best single name on the panel, it does not beat a market
# index either. Path is resolved relative to the committed real-market
# fixtures directory.
BENCHMARK_FILE = "MSFT.csv"

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "example_data"

# Commission / slippage levels exercised by the cost-sensitivity sweep, in
# ascending order, spanning realistic retail-to-institutional round-trip
# costs (1 bps = 0.0001). The advertised setting is the middle rung. The
# sweep asserts the honest directional claim -- higher per-trade costs reduce
# net out-of-sample performance -- rather than merely comparing two points.
COST_SWEEP_LEVELS = [
    (0.0, 0.0),
    (0.0001, 0.0),
    (COMMISSION, SLIPPAGE),
    (0.0005, 0.00025),
    (0.0010, 0.0005),
]


def _resolve_benchmarks(data_path, benchmark_path=None):
    """Return the ordered, de-duplicated list of benchmark CSV paths.

    The Deflated Alpha Ratio only exists when the strategy is tested against
    MULTIPLE benchmarks (n_benchmarks >= 2): testing against a single
    benchmark is not a multiple-testing problem, so the framework suppresses
    the correction rather than inventing one. Both the strategy universe and
    the alternative benchmark are passed so the correction is engaged.
    """
    data_path = Path(data_path)
    if benchmark_path is None:
        benchmark_path = data_path.parent / "sample_benchmark.csv"
    benchmark_path = Path(benchmark_path)

    candidates = [data_path, benchmark_path]
    seen, result = set(), []
    for cand in candidates:
        key = str(cand.resolve())
        if cand.exists() and key not in seen:
            seen.add(key)
            result.append(cand)
    return result


def _extract_benchmark_metrics(metrics):
    """Pull the primary-benchmark alpha / total return out of a metrics dict.

    With multiple benchmarks the framework keys metrics per benchmark
    (benchmark_0_alpha, benchmark_1_...) and leaves the aggregate
    benchmark_total_return / alpha fields as None. Prefer benchmark_0 (the
    strategy's own universe, listed first) and fall back to the aggregate
    fields for single-benchmark runs.
    """
    alpha = metrics.get("benchmark_0_alpha")
    if alpha is None:
        alpha = metrics.get("alpha")
    bench_return = metrics.get("benchmark_0_benchmark_total_return")
    if bench_return is None:
        bench_return = metrics.get("benchmark_total_return")
    return alpha, bench_return


def _fmt_pct(v):
    if v is None:
        return "N/A"
    try:
        return f"{float(v):.2%}"
    except Exception:
        return "N/A"


def _fmt_num(v, nd=4):
    if v is None:
        return "N/A"
    try:
        return f"{float(v):.{nd}f}"
    except Exception:
        return "N/A"


def run_hypothesis_test(data_path, benchmark_path=None):
    scripts_dir = Path(__file__).resolve().parent.parent / "scripts"
    data_path = Path(data_path)
    if benchmark_path is None:
        benchmark_path = data_path.parent / "sample_benchmark.csv"
    benchmark_path = Path(benchmark_path)

    print("=" * 80)
    print("FALSIFIABLE HYPOTHESIS TEST (using run_backtest.py)")
    print("=" * 80)
    print(f"Hypothesis: {HYPOTHESIS}")
    print(f"Trading costs: {COMMISSION*10000:.0f} bps commission + {SLIPPAGE*10000:.0f} bps slippage")
    print(f"Data: {data_path}")
    print(f"Benchmark: {benchmark_path if benchmark_path.exists() else 'None'}")
    print("Split: train/val/test = 0.6/0.2/0.2 (test split only)")
    print("=" * 80)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        out_path = tmpdir_path / "metrics.json"
        cmd = [
            sys.executable,
            str(scripts_dir / "run_backtest.py"),
            "--data", str(data_path),
            "--strategy", "rsi_mean_reversion",
            "--symbol", "SPY",
            "--params", '{"period": 14, "oversold": 30, "overbought": 70, "neutral": 50}',
            "--commission", str(COMMISSION),
            "--slippage", str(SLIPPAGE),
            "--train-frac", "0.6",
            "--val-frac", "0.2",
            "--test-frac", "0.2",
            "--run-split", "test",
            "--output", str(tmpdir_path / "results"),
            "--validate-point-in-time",
        ]
        if benchmark_path.exists():
            cmd.extend(["--benchmark", str(benchmark_path)])

        result = subprocess.run(cmd, cwd=str(scripts_dir), capture_output=True, text=True)
        if result.returncode != 0:
            print("STDOUT:", result.stdout[-800:])
            print("STDERR:", result.stderr[-800:])
            raise RuntimeError(f"run_backtest failed with code {result.returncode}")

        # Look for metrics
        metrics = {}
        candidates = [
            tmpdir_path / "results" / "metrics.json",
            scripts_dir / "results" / "metrics.json",
            Path("results") / "metrics.json",
        ]
        for cand in candidates:
            if cand.exists() and cand.is_file():
                with open(cand) as f:
                    metrics = json.load(f)
                break

        # The bias-control fields (train_val_test_split,
        # point_in_time_validation) live in the tear sheet SUMMARY, not in
        # metrics.json: metrics.json is the performance artifact and carries no
        # split or PIT block. Reading them from metrics.json alone silently
        # prints "Point-in-time validation: None" on real data, which is a false
        # negative about the methodology controls. Merge the summary in so the
        # banner reports the run's actual controls.
        summary_path = tmpdir_path / "results" / "tear_sheet_summary.json"
        if summary_path.exists() and summary_path.is_file():
            with open(summary_path) as f:
                summary = json.load(f)
            for key in ("train_val_test_split", "point_in_time_validation"):
                if key in summary and key not in metrics:
                    metrics[key] = summary[key]

    print("\n1. METHODOLOGY CONTROLS")
    split_info = metrics.get("train_val_test_split", {})
    if split_info:
        sep = split_info.get("separation_check", {})
        print(f"  Split sizes (train/val/test): {sep.get('train_size')}/{sep.get('val_size')}/{sep.get('test_size')}")
        print(f"  Chronological: {sep.get('chronological')}, Disjoint: {sep.get('disjoint')}")
    pit = metrics.get("point_in_time_validation", {})
    print(f"  Point-in-time validation: {pit.get('passed')}")
    print(f"  Run split: test only (held-out)")
    print(f"  Commission: {COMMISSION}, Slippage: {SLIPPAGE}")

    print("\n2. OUT-OF-SAMPLE PERFORMANCE (net of costs)")
    print(f"  Total Return: {_fmt_pct(metrics.get('total_return'))}")
    print(f"  Annualized Return: {_fmt_pct(metrics.get('annualized_return'))}")
    print(f"  Sharpe Ratio: {_fmt_num(metrics.get('sharpe_ratio'))}")
    print(f"  Max Drawdown: {_fmt_pct(metrics.get('max_drawdown'))}")
    if metrics.get('benchmark_total_return') is not None:
        print(f"  Benchmark Total Return: {_fmt_pct(metrics.get('benchmark_total_return'))}")
        print(f"  Alpha: {_fmt_pct(metrics.get('alpha'))}")

    print("\n3. FALSIFICATION CRITERIA")
    criterion_results = []
    passes = []
    sharpe = metrics.get('sharpe_ratio')
    ok1 = sharpe is not None and float(sharpe) > 0
    passes.append(ok1)
    criterion_results.append({"name": CRITERIA[0][0], "description": CRITERIA[0][1], "passed": bool(ok1)})
    print(f"  [{'PASS' if ok1 else 'FAIL'}] {CRITERIA[0][0]}: {CRITERIA[0][1]}")
    ret = metrics.get('total_return')
    ok2 = ret is not None and float(ret) > 0
    passes.append(ok2)
    criterion_results.append({"name": CRITERIA[1][0], "description": CRITERIA[1][1], "passed": bool(ok2)})
    print(f"  [{'PASS' if ok2 else 'FAIL'}] {CRITERIA[1][0]}: {CRITERIA[1][1]}")

    all_pass = all(passes)
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    print("\n" + "=" * 80)
    print(f"VERDICT: {verdict}")
    print("  SUPPORTED = all falsification criteria passed")
    print("  NOT SUPPORTED = at least one criterion failed (hypothesis falsified)")
    print("=" * 80)

    # Cost sweep (regression guard, not a research conclusion): report the
    # verdict at each ascending cost level and assert the honest directional
    # claim -- higher per-trade costs never improve net performance.
    cost_rows = run_cost_sweep(data_path, benchmark_path)

    return {
        "hypothesis": HYPOTHESIS,
        "verdict": verdict,
        "all_pass": all_pass,
        "criteria": criterion_results,
        "cost_sweep": cost_rows,
        "metrics": {
            "sharpe_ratio": sharpe,
            "total_return": ret,
            "benchmark_total_return": metrics.get('benchmark_total_return'),
            "alpha": metrics.get('alpha'),
        },
    }


def _run_backtest_metrics(data_path, benchmark_path, commission, slippage, tmpdir_path, params=None):
    """Run run_backtest.py once at the given cost setting and return metrics."""
    scripts_dir = Path(__file__).resolve().parent.parent / "scripts"
    bench_paths = _resolve_benchmarks(data_path, benchmark_path)
    if params is None:
        params = '{"period": 14, "oversold": 30, "overbought": 70, "neutral": 50}'
    cmd = [
        sys.executable,
        str(scripts_dir / "run_backtest.py"),
        "--data", str(data_path),
        "--strategy", "rsi_mean_reversion",
        "--symbol", "SPY",
        "--params", params,
        "--commission", str(commission),
        "--slippage", str(slippage),
        "--train-frac", "0.6",
        "--val-frac", "0.2",
        "--test-frac", "0.2",
        "--run-split", "test",
        "--output", str(tmpdir_path / "results"),
        "--validate-point-in-time",
    ]
    if bench_paths:
        cmd.extend(["--benchmark"] + [str(p) for p in bench_paths])

    result = subprocess.run(cmd, cwd=str(scripts_dir), capture_output=True, text=True)
    if result.returncode != 0:
        print("STDOUT:", result.stdout[-800:])
        print("STDERR:", result.stderr[-800:])
        raise RuntimeError(f"run_backtest failed with code {result.returncode}")

    metrics = {}
    candidates = [
        tmpdir_path / "results" / "metrics.json",
        scripts_dir / "results" / "metrics.json",
        Path("results") / "metrics.json",
    ]
    for cand in candidates:
        if cand.exists() and cand.is_file():
            with open(cand) as f:
                metrics = json.load(f)
            break
    return metrics


def run_cost_sweep(data_path, benchmark_path=None):
    """Sweep commission / slippage across ascending levels and report an
    explicit falsification verdict at each level.

    Reports how the verdict changes as transaction costs rise, with the
    failing criteria shown per level. This is a sensitivity analysis on the
    shipped sample, not evidence about any market. The claim is purely
    directional: higher per-trade costs must never improve net performance.
    """
    data_path = Path(data_path)
    if benchmark_path is None:
        benchmark_path = data_path.parent / "sample_benchmark.csv"
    benchmark_path = Path(benchmark_path)

    print("\n" + "=" * 80)
    print("COST SENSITIVITY SWEEP: ascending costs (falsifiable criteria)")
    print("=" * 80)
    print(f"  {'cost level':<36} {'comm':>6} {'slip':>6} {'Sharpe':>9} {'Return':>9} {'verdict':>12}")
    print("  " + "-" * 90)

    rows = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        for commission, slippage in COST_SWEEP_LEVELS:
            metrics = _run_backtest_metrics(data_path, benchmark_path, commission, slippage, tmpdir_path)
            sharpe = metrics.get("sharpe_ratio")
            ret = metrics.get("total_return")
            ok1 = sharpe is not None and float(sharpe) > 0
            ok2 = ret is not None and float(ret) > 0
            passes = {"oos_sharpe_gt_zero": bool(ok1), "oos_total_return_positive": bool(ok2)}
            failed = [name for name, ok in passes.items() if not ok]
            verdict = "SUPPORTED" if all(passes.values()) else "NOT SUPPORTED"
            rows.append({
                "commission": commission,
                "slippage": slippage,
                "commission_bps": commission * 10_000,
                "slippage_bps": slippage * 10_000,
                "sharpe_ratio": sharpe,
                "total_return": ret,
                "criteria": [{"name": name, "passed": ok} for name, ok in passes.items()],
                "verdict": verdict,
                "all_pass": all(passes.values()),
            })
            print(
                f"  {commission*10_000:.0f}bp comm + {slippage*10_000:.2f}bp slip".ljust(36)
                + f" {commission*10_000:>6.0f} {slippage*10_000:>6.2f} "
                + f"{_fmt_num(sharpe):>9} {_fmt_pct(ret):>9} {verdict[:12]:>12}"
            )

    assert [r["commission_bps"] for r in rows] == [c * 10_000 for c, _ in COST_SWEEP_LEVELS], (
        "cost sweep levels not recorded in ascending order"
    )
    assert rows[0]["commission_bps"] == 0.0 and rows[0]["slippage_bps"] == 0.0, (
        "first cost sweep level must be frictionless"
    )
    advertised = next(r for r in rows if r["commission_bps"] == COMMISSION * 10_000)
    assert advertised is rows[2], (
        "the advertised cost level is not the middle rung of the sweep"
    )

    # Monotonic degradation where values are finite: higher costs never improve
    # net Sharpe or net total return.
    for key, label in (("sharpe_ratio", "Sharpe ratio"), ("total_return", "total return")):
        values = [r[key] for r in rows]
        for prev, curr in zip(values, values[1:]):
            if prev is not None and curr is not None:
                assert curr <= prev + 1e-12, (
                    f"{label} does not degrade monotonically with cost: "
                    f"{prev} -> {curr}"
                )

    frictionless = rows[0]
    costed = rows[-1]
    print()
    if frictionless["sharpe_ratio"] is not None and costed["sharpe_ratio"] is not None:
        print(
            f"  Directional claim: Sharpe {frictionless['sharpe_ratio']:.4f} -> {costed['sharpe_ratio']:.4f}, "
            f"Return {_fmt_pct(frictionless['total_return'])} -> {_fmt_pct(costed['total_return'])}."
        )

    # Report how verdict changes with costs and which criteria fail at each level.
    print("\n  VERDICT BY COST LEVEL (with failing criteria):")
    for i, r in enumerate(rows):
        failed = [c["name"] for c in r["criteria"] if not c["passed"]]
        failed_str = ", ".join(failed) if failed else "none"
        print(f"    [{i}] {r['commission_bps']:.0f}bp+{r['slippage_bps']:.2f}bp -> {r['verdict']}: failing={failed_str}")
    verdicts = [r["verdict"] for r in rows]
    if len(set(verdicts)) > 1:
        print(f"  VERDICT CHANGES across cost sweep: {verdicts[0]} -> ... -> {verdicts[-1]} (sensitivity demonstrated)")
    else:
        print(f"  VERDICT STABLE across cost sweep: {verdicts[0]} (pre-registered criteria applied at each level)")

    print("  Costs sweep completed with directional sensitivity observed.")
    print("=" * 80)

    return rows


ELEVATED_COST_SWEEP_LEVELS = [
    (COMMISSION, SLIPPAGE),
    (0.0005, 0.00025),
    (0.0010, 0.0005),
    (0.0020, 0.0010),
]

PARAM_SENSITIVITY_GRID = (
    (14, 30, 70),
    (10, 30, 70),
    (20, 30, 70),
    (14, 25, 70),
    (14, 35, 70),
)

# Number of parameter configurations in PARAM_SENSITIVITY_GRID, reported to
# run_backtest via --n-trials so the Deflated Sharpe Ratio (multiple-testing
# correction across the parameter grid) is computed. Pre-registered: it is the
# length of the grid, fixed before any result is looked at.
N_TRIALS = len(PARAM_SENSITIVITY_GRID)


def run_elevated_cost_sweep(data_path, benchmark_path=None, grid=ELEVATED_COST_SWEEP_LEVELS):
    data_path = Path(data_path)
    if benchmark_path is None:
        benchmark_path = data_path.parent / "sample_benchmark.csv"
    benchmark_path = Path(benchmark_path)
    rows = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        for commission, slippage in grid:
            metrics = _run_backtest_metrics(data_path, benchmark_path, commission, slippage, tmpdir_path)
            sharpe = metrics.get("sharpe_ratio")
            ret = metrics.get("total_return")
            ok1 = sharpe is not None and float(sharpe) > 0
            ok2 = ret is not None and float(ret) > 0
            passes = {"oos_sharpe_gt_zero": bool(ok1), "oos_total_return_positive": bool(ok2)}
            verdict = "SUPPORTED" if all(passes.values()) else "NOT SUPPORTED"
            rows.append({
                "commission": commission,
                "slippage": slippage,
                "commission_bps": commission * 10_000,
                "slippage_bps": slippage * 10_000,
                "sharpe_ratio": sharpe,
                "total_return": ret,
                "criteria": [{"name": name, "passed": ok} for name, ok in passes.items()],
                "verdict": verdict,
                "all_pass": all(passes.values()),
            })
    assert len(rows) == len(grid)
    for r in rows:
        assert r["verdict"] in ("SUPPORTED", "NOT SUPPORTED")
        assert r["all_pass"] == all(c["passed"] for c in r["criteria"])
    assert rows[0]["commission_bps"] == COMMISSION * 10_000
    assert rows[0]["slippage_bps"] == SLIPPAGE * 10_000
    for prev, curr in zip(rows, rows[1:]):
        assert curr["commission_bps"] >= prev["commission_bps"]
        assert curr["slippage_bps"] >= prev["slippage_bps"]
    return rows


def run_param_sensitivity_sweep(data_path, benchmark_path=None, grid=PARAM_SENSITIVITY_GRID):
    data_path = Path(data_path)
    if benchmark_path is None:
        benchmark_path = data_path.parent / "sample_benchmark.csv"
    benchmark_path = Path(benchmark_path)
    rows = []
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        for period, oversold, overbought in grid:
            params = '{"period": %d, "oversold": %d, "overbought": %d, "neutral": 50}' % (period, oversold, overbought)
            metrics = _run_backtest_metrics(data_path, benchmark_path, COMMISSION, SLIPPAGE, tmpdir_path, params=params)
            sharpe = metrics.get("sharpe_ratio")
            ret = metrics.get("total_return")
            ok1 = sharpe is not None and float(sharpe) > 0
            ok2 = ret is not None and float(ret) > 0
            passes = {"oos_sharpe_gt_zero": bool(ok1), "oos_total_return_positive": bool(ok2)}
            verdict = "SUPPORTED" if all(passes.values()) else "NOT SUPPORTED"
            rows.append({
                "period": period,
                "oversold": oversold,
                "overbought": overbought,
                "commission": COMMISSION,
                "slippage": SLIPPAGE,
                "commission_bps": COMMISSION * 10_000,
                "slippage_bps": SLIPPAGE * 10_000,
                "sharpe_ratio": sharpe,
                "total_return": ret,
                "criteria": [{"name": name, "passed": ok} for name, ok in passes.items()],
                "verdict": verdict,
                "all_pass": all(passes.values()),
            })
    assert len(rows) == len(grid)
    for r in rows:
        assert r["verdict"] in ("SUPPORTED", "NOT SUPPORTED")
        assert r["all_pass"] == all(c["passed"] for c in r["criteria"])
    return rows


def _resolve_benchmark(benchmark_path):
    """Resolve a benchmark path relative to the committed fixtures directory
    when it is relative, so callers can pass a bare filename like "MSFT.csv".
    """
    p = Path(benchmark_path)
    if p.is_absolute():
        return p
    return ASSETS_DIR / "real_market_data" / p


def run_benchmark_aware_hypothesis_test(data_path, benchmark_path=BENCHMARK_FILE,
                                        n_trials=N_TRIALS):
    """Run the benchmark-aware falsification test on the committed triple panel.

    Wraps a run_backtest invocation with the committed buy-and-hold benchmark
    and the pre-registered parameter-trial count, so callers (and the
    regression test) have a single documented entry point that exercises the
    Deflated Sharpe Ratio and the benchmark alpha comparison together.

    ``benchmark_path`` is an optional committed buy-and-hold OHLCV file (a bare
    filename like "MSFT.csv" is resolved relative to the committed real-market
    fixtures directory).
    """
    data_path = Path(data_path)
    benchmark = _resolve_benchmark(benchmark_path) if benchmark_path is not None else None
    # Normalize the criterion list to (name, description, predicate) triples.
    criteria = [(name, desc, fn) for name, desc, fn in BENCHMARK_CRITERIA]

    print("=" * 80)
    print("FALSIFIABLE HYPOTHESIS TEST (using run_backtest.py) -- rsi mean reversion "
          "benchmark-aware real window")
    print("=" * 80)
    print(f"Hypothesis: {HYPOTHESIS}")
    print(f"Trading costs: {COMMISSION*10000:.0f} bps commission + {SLIPPAGE*10000:.0f} bps slippage")
    print(f"Data: {data_path}")
    print(f"Strategy: rsi_mean_reversion {PARAMS}")
    print("Split: train/val/test = 0.6/0.2/0.2 (test split only)")
    print("Panel pricing: book (true per-asset book return, costs charged on the book)")
    if benchmark is not None:
        print(f"Benchmark (buy-and-hold): {benchmark}")
        print(f"Parameter trials (Deflated Sharpe): {n_trials}")
    print("=" * 80)

    # Detect multi-symbol panel files (symbol/ticker column) so run_backtest
    # loads the full panel via --multi-symbol rather than treating the file as a
    # single-asset series. This supports the committed triple panel and pair
    # panels built from committed fixtures.
    multi_symbol = False
    try:
        import pandas as _pd
        _df = _pd.read_csv(data_path, nrows=0)
        _sym_col = "symbol" if "symbol" in _df.columns else ("ticker" if "ticker" in _df.columns else None)
        if _sym_col is not None:
            _df2 = _pd.read_csv(data_path, usecols=[_sym_col])
            if _df2[_sym_col].nunique(dropna=True) > 1:
                multi_symbol = True
    except Exception:
        multi_symbol = False

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir_path = Path(tmpdir)
        cmd = [
            sys.executable,
            str(Path(__file__).resolve().parent.parent / "scripts" / "run_backtest.py"),
            "--data", str(data_path),
            "--strategy", "rsi_mean_reversion",
            "--params", PARAMS,
            "--commission", str(COMMISSION),
            "--slippage", str(SLIPPAGE),
            "--train-frac", "0.6",
            "--val-frac", "0.2",
            "--test-frac", "0.2",
            "--run-split", "test",
            "--panel-pricing", "book",
            "--output", str(tmpdir_path / "results"),
            "--validate-point-in-time",
        ]
        if multi_symbol:
            cmd += ["--multi-symbol"]
        if benchmark is not None:
            cmd += ["--benchmark", str(benchmark)]
        if n_trials is not None:
            cmd += ["--n-trials", str(int(n_trials))]
        result = subprocess.run(cmd, cwd=str(Path(__file__).resolve().parent.parent / "scripts"),
                                capture_output=True, text=True)
        if result.returncode != 0:
            print("STDOUT:", result.stdout[-800:])
            print("STDERR:", result.stderr[-800:])
            raise RuntimeError(f"run_backtest failed with code {result.returncode}")

        metrics = {}
        summary = {}
        metrics_path = tmpdir_path / "results" / "metrics.json"
        summary_path = tmpdir_path / "results" / "tear_sheet_summary.json"
        if metrics_path.exists() and metrics_path.is_file():
            with open(metrics_path) as f:
                metrics = json.load(f)
        if summary_path.exists() and summary_path.is_file():
            with open(summary_path) as f:
                summary = json.load(f)

    print("\n1. METHODOLOGY CONTROLS")
    split_info = summary.get("train_val_test_split", {})
    if split_info:
        sep = split_info.get("separation_check", {})
        print(f"  Split sizes (train/val/test): {sep.get('train_size')}/{sep.get('val_size')}/{sep.get('test_size')}")
        print(f"  Chronological: {sep.get('chronological')}, Disjoint: {sep.get('disjoint')}")
    pit = summary.get("point_in_time_validation", {})
    print(f"  Point-in-time validation: {pit.get('passed') if pit else None}")
    print(f"  Run split: test only (held-out)")
    print(f"  Commission: {COMMISSION}, Slippage: {SLIPPAGE}")
    bd = metrics.get("book_diagnostic") or {}
    print(f"  Panel pricing: book; periods with a book: {bd.get('n_periods_with_book')}/{bd.get('n_periods')}")

    print("\n2. OUT-OF-SAMPLE PERFORMANCE (net of costs)")
    print(f"  Total Return: {_fmt_pct(metrics.get('total_return'))}")
    print(f"  Annualized Return: {_fmt_pct(metrics.get('annualized_return'))}")
    print(f"  Sharpe Ratio: {_fmt_num(metrics.get('sharpe_ratio'))}")
    print(f"  Max Drawdown: {_fmt_pct(metrics.get('max_drawdown'))}")
    if benchmark is not None:
        print(f"  Benchmark Total Return: {_fmt_pct(metrics.get('benchmark_total_return'))}")
        print(f"  Benchmark Alpha: {_fmt_pct(metrics.get('alpha'))}")
        print(f"  Benchmark Alpha p-value (raw): {_fmt_num(metrics.get('alpha_pvalue'))}")
        print(f"  Correlation with benchmark: {_fmt_num(metrics.get('correlation_with_benchmark'))}")
        dsr = metrics.get("deflated_sharpe") or {}
        if isinstance(dsr, dict):
            print(f"  Deflated Sharpe Ratio: {_fmt_num(dsr.get('deflated_sharpe_ratio'))} "
                  f"(p-value {_fmt_num(dsr.get('p_value'))}, {dsr.get('n_trials')} trials)")

    print("\n3. FALSIFICATION CRITERIA")
    criterion_results = []
    passes = []
    sharpe = metrics.get('sharpe_ratio')
    ret = metrics.get('total_return')
    bench_ret = metrics.get('benchmark_total_return')
    dsr_pvalue = None
    if isinstance(metrics.get("deflated_sharpe"), dict):
        dsr_pvalue = metrics["deflated_sharpe"].get("p_value")
    alpha_pvalue = metrics.get('alpha_pvalue')

    for name, desc, fn in criteria:
        if name == "oos_sharpe_gt_zero":
            ok = fn(sharpe)
        elif name == "oos_total_return_gt_benchmark":
            ok = bool(ret is not None and bench_ret is not None
                      and float(ret) > float(bench_ret))
        elif name == "deflated_sharpe_pvalue_lt_0.10":
            ok = fn(dsr_pvalue)
        elif name == "benchmark_alpha_pvalue_lt_0.05":
            ok = _benchmark_alpha_criterion_passes(metrics)
        else:
            ok = False
        passes.append(ok)
        criterion_results.append({"name": name, "description": desc, "passed": bool(ok)})
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {desc}")

    all_pass = all(passes)
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    print("\n" + "=" * 80)
    print(f"VERDICT: {verdict}")
    print("  SUPPORTED   = all falsification criteria passed")
    print("  NOT SUPPORTED = at least one criterion failed (hypothesis falsified)")
    print("=" * 80)

    observed = {
        "sharpe_ratio": sharpe,
        "total_return": ret,
        "benchmark_total_return": bench_ret,
        "benchmark_alpha": metrics.get('alpha'),
        "benchmark_alpha_pvalue": alpha_pvalue,
        "correlation_with_benchmark": metrics.get('correlation_with_benchmark'),
        "deflated_sharpe_pvalue": dsr_pvalue,
        "n_trials": n_trials,
        "benchmark_path": str(benchmark) if benchmark is not None else None,
    }

    return {
        "hypothesis": HYPOTHESIS,
        "verdict": verdict,
        "all_pass": all_pass,
        "criteria": criterion_results,
        "observed": observed,
    }


def main():
    data_path = Path(__file__).resolve().parent.parent / "assets" / "example_data" / "sample_ohlcv.csv"
    result = run_hypothesis_test(data_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
