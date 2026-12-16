#!/usr/bin/env python3
"""Directly executable parity check for the crypto benchmark-aware suite.

Recomputes the common out-of-sample window (the intersection of the five
hypothesis classes' realized OOS indexes) and compounds each class's
equal-weight buy-and-hold benchmark over that window. The check passes
only when all five classes execute, every verdict is NOT SUPPORTED, and
the five common-window benchmark returns agree within 1e-12.

This mirrors the inline gate in run_benchmark_aware_crypto_suite.py, but is a
separate, directly executable entry point so the parity invariant does not
depend on reading the runner's console output.

The crypto classes do not all share a realized OOS window: the carry and
volatility-risk-premium classes start later because their lookbacks/warmup
drop leading bars, while the cross-sectional/TSMOM/macro classes start on
the first test bar. The paired ``benchmark_total_return`` is therefore
measured over different windows (0.555460 / 0.721603 / 0.802172 in the
current run) and is not comparable across classes. This check compounds the
shared equal-weight benchmark over the intersection of the realized windows
instead, which is the same-window basis the paired numbers lack.

Usage:
    python3 skills/quantitative-backtesting/tests/
    verify_crypto_common_window_benchmark_parity.py

Exit 0 only on pass; exit 1 on any execution error, non-NOT-SUPPORTED verdict,
empty common window, missing benchmark, or benchmark-return divergence >= 1e-12.
"""
import importlib.util
import math
import sys
from pathlib import Path

import pandas as pd

TESTS_DIR = Path(__file__).parent
RUNNER_PATH = TESTS_DIR / "run_benchmark_aware_crypto_suite.py"
TOLERANCE = 1e-12


def load_runner():
    spec = importlib.util.spec_from_file_location(
        "_run_benchmark_aware_crypto_suite", RUNNER_PATH
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load runner: {RUNNER_PATH}")
    runner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = runner
    spec.loader.exec_module(runner)
    return runner


def run_all_classes(runner):
    """Load and execute the five crypto benchmark-aware class modules once.

    Uses the runner's own module loading and verdict logic. Each class is
    executed via its ``_run()`` exactly once (the result is cached and passed
    to the runner's metrics function through a tiny proxy), and the class's
    realized OOS index and equal-weight benchmark returns are read from the
    executed result/module.
    """
    results = {}
    errors = {}
    for module_name in runner.CLASS_MODULES:
        class_key = runner.extract_class_name(module_name)
        try:
            module = runner.load_module(module_name)
            run_result = module._run()
            result = run_result[0]
            output = run_result[1] if len(run_result) > 1 else ""

            class _Cached:
                def _run(self):
                    return result, output

            metrics = runner.run_class_test(_Cached())
            benchmark_returns = module._build_benchmark()["close"].pct_change()
            results[class_key] = {
                "oos_index": result["oos_returns"].index,
                "benchmark_returns": benchmark_returns,
                "benchmark_total_return": metrics["benchmark_total_return"],
                "common_window_benchmark_return": result["summary"].get(
                    "benchmark_total_return_common_window"
                ),
                "verdict": metrics["verdict"],
            }
        except Exception as exc:
            errors[class_key] = exc
    return results, errors


def compute_common_window(results, expected_class_keys):
    """Intersect every class's realized OOS index; empty if any is missing."""
    windows = []
    for class_key in expected_class_keys:
        result = results.get(class_key)
        if result is None:
            continue
        window = result.get("oos_index")
        if window is None or len(window) == 0:
            continue
        windows.append(window)
    if len(windows) != len(expected_class_keys):
        return pd.Index([])
    common = windows[0]
    for window in windows[1:]:
        common = common.intersection(window)
    return common.sort_values()


def compute_common_window_benchmark_returns(
    results, common_window, expected_class_keys
):
    """Compound each class's benchmark returns over the shared window."""
    values = {}
    if len(common_window) == 0:
        return values
    for class_key in expected_class_keys:
        result = results.get(class_key)
        if result is None:
            continue
        benchmark_returns = result.get("benchmark_returns")
        if benchmark_returns is None:
            values[class_key] = None
            continue
        benchmark_returns = benchmark_returns.reindex(common_window).dropna()
        values[class_key] = (
            float((1 + benchmark_returns).prod() - 1)
            if len(benchmark_returns) > 0
            else None
        )
    return values


def evaluate_parity(results, errors, expected_class_keys, tolerance=TOLERANCE):
    """Return a structured pass/fail report without raising."""
    issues = []
    if not expected_class_keys:
        return {
            "ok": False,
            "issues": ["no expected classes configured"],
            "common_window": pd.Index([]),
            "values": {},
            "spread": None,
            "verdicts": {},
        }

    for class_key, exc in errors.items():
        issues.append(f"{class_key}: execution failed: {exc}")
    missing = [
        key for key in expected_class_keys if key not in results and key not in errors
    ]
    if missing:
        issues.append(f"missing class results: {missing}")

    common_window = compute_common_window(results, expected_class_keys)
    if len(common_window) == 0:
        issues.append("common OOS window is empty (missing or empty class OOS windows)")

    values = compute_common_window_benchmark_returns(
        results, common_window, expected_class_keys
    )
    present = [value for value in values.values() if value is not None]
    spread = None
    if len(present) != len(expected_class_keys):
        issues.append(
            "not all classes have a common-window benchmark return "
            f"({len(present)}/{len(expected_class_keys)})"
        )
    elif not all(math.isfinite(value) for value in present):
        issues.append("common-window benchmark return is non-finite for at least one class")
    else:
        spread = max(present) - min(present)
        if spread >= tolerance:
            issues.append(
                "common-window benchmark returns differ by "
                f"{spread:.6e} (tolerance {tolerance:.1e})"
            )

    verdicts = {
        key: results[key].get("verdict")
        for key in expected_class_keys
        if key in results
    }
    unsupported = {
        key: value for key, value in verdicts.items() if value != "NOT SUPPORTED"
    }
    if unsupported:
        issues.append(f"classes not NOT SUPPORTED: {unsupported}")

    return {
        "ok": not issues,
        "issues": issues,
        "common_window": common_window,
        "values": values,
        "spread": spread,
        "verdicts": verdicts,
    }


def main():
    print("=" * 120)
    print("CRYPTO COMMON-OOS-WINDOW BENCHMARK PARITY CHECK")
    print("=" * 120)
    print()
    print("Recomputes the intersection of the five classes' realized OOS windows and")
    print("compounds each class's equal-weight buy-and-hold benchmark over it.")
    print(f"Tolerance: {TOLERANCE:.1e} on the common-window benchmark return.")
    print()

    runner = load_runner()
    expected_class_keys = [
        runner.extract_class_name(module_name)
        for module_name in runner.CLASS_MODULES
    ]
    results, errors = run_all_classes(runner)
    report = evaluate_parity(results, errors, expected_class_keys)

    if len(report["common_window"]) > 0:
        window = report["common_window"]
        print(
            "Common OOS window (intersection of all 5 classes): "
            f"{window[0].date()} to {window[-1].date()} ({len(window)} bars)"
        )
        print()

    header = (
        f"{'Hypothesis Class':<32} {'Verdict':>14} "
        f"{'BM Own':>10} {'BM Common':>12} {'BM Intended':>13}"
    )
    print(header)
    print("-" * len(header))
    for class_key in expected_class_keys:
        verdict = report["verdicts"].get(class_key, "ERROR")
        own = results.get(class_key, {}).get("benchmark_total_return")
        common = report["values"].get(class_key)
        intended = results.get(class_key, {}).get(
            "common_window_benchmark_return"
        )
        own_text = f"{own:.6f}" if own is not None else "n/a"
        common_text = f"{common:.6f}" if common is not None else "n/a"
        intended_text = (
            f"{intended:.6f}" if intended is not None and math.isfinite(intended) else "n/a"
        )
        print(
            f"{class_key.replace('_', ' ').title():<32} "
            f"{verdict:>14} {own_text:>10} {common_text:>12} {intended_text:>13}"
        )
    print("-" * len(header))
    print()

    if report["spread"] is not None:
        print(
            f"Max pairwise spread: {report['spread']:.3e} "
            f"(tolerance {TOLERANCE:.1e})"
        )
    else:
        print("Max pairwise spread: n/a (not all classes reported a value)")
    print()

    if report["ok"]:
        print("ALL NOT SUPPORTED")
        print("PARITY OK: the common-window benchmark return is identical across")
        print("all 5 classes within tolerance.")
        return 0

    print("FAIL: common-window benchmark parity check did not pass.")
    for issue in report["issues"]:
        print(f"  - {issue}")
    return 1


if __name__ == "__main__":
    sys.exit(main())