#!/usr/bin/env python3
"""CLI test: multi-benchmark CPCV results must be invariant to benchmark order.

WHAT THIS IS
    A robustness check on the CLI wiring and the cross-benchmark Deflated Alpha
    correction, not on any strategy, security or market.

    The aggregate Deflated Alpha is a multiple-testing correction over the
    supplied benchmark set. It must not depend on the order in which those
    benchmarks are passed on the command line: reordering the list must not
    change the verdict or the per-benchmark results. This test runs the same
    CLI twice with the two benchmark files swapped and asserts that:

      * the list-mode surface is identical (benchmark_count, multiple_benchmarks),
      * the set of per-benchmark metric rows is identical, and
      * the aggregate Deflated Alpha (p_value, ratio, alpha, n_benchmarks,
        n_observations) is identical up to floating-point summation noise.

    Both runs use the committed ``sample_ohlcv.csv`` fixture and two derived
    benchmark CSVs (offline, committed fixtures only; no live network). This is
    machinery coverage only: no profitability claim and no real-data verdict.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
WALK_FORWARD_CLI = SKILLS_DIR / "scripts" / "walk_forward.py"
SAMPLE_DATA = SKILLS_DIR / "assets" / "example_data" / "sample_ohlcv.csv"

MEANINGFUL_GRID = '{"fast_period": [5, 10], "slow_period": [20, 30]}'


def _write_benchmark(path: Path, scale: float) -> None:
    """Write a valid, date-aligned benchmark CSV by uniformly scaling OHLC."""
    df = pd.read_csv(SAMPLE_DATA)
    for col in ("open", "high", "low", "close"):
        df[col] = df[col] * scale
    df.to_csv(path, index=False)


def _run_cpcv_cli(benchmarks, output_dir: Path) -> dict:
    cmd = [
        sys.executable,
        str(WALK_FORWARD_CLI),
        "cpcv",
        "--data",
        str(SAMPLE_DATA),
        "--strategy",
        "sma_crossover",
        "--param-grid",
        MEANINGFUL_GRID,
        "--n-splits",
        "5",
        "--test-size",
        "0.2",
        "--benchmark",
        *[str(b) for b in benchmarks],
        "--output",
        str(output_dir),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    assert result.returncode == 0, (
        f"cpcv CLI exited {result.returncode}\n"
        f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-3000:]}"
    )
    artifact_path = output_dir / "cpcv_summary.json"
    assert artifact_path.is_file(), "cpcv_summary.json not written"
    return json.loads(artifact_path.read_text())["summary"]


def _close(a, b, rel_tol=1e-9, abs_tol=1e-12) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k], rel_tol, abs_tol) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_close(x, y, rel_tol, abs_tol) for x, y in zip(a, b))
    return a == b


def _rows_equal_multiset(left, right) -> bool:
    if len(left) != len(right):
        return False
    unused = list(right)
    for row in left:
        for i, candidate in enumerate(unused):
            if _close(row, candidate):
                unused.pop(i)
                break
        else:
            return False
    return True


def test_cpcv_cli_benchmark_order_invariance():
    """Swapping the benchmark list must not change list-mode results or the
    aggregate cross-benchmark Deflated Alpha (beyond floating-point noise)."""
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_a.csv"
        b2 = tmpdir / "benchmark_b.csv"
        _write_benchmark(b1, scale=1.0)
        _write_benchmark(b2, scale=1.05)

        forward = _run_cpcv_cli([b1, b2], tmpdir / "forward")
        reverse = _run_cpcv_cli([b2, b1], tmpdir / "reverse")

        # List-mode surface is order-independent.
        assert forward.get("benchmark_count") == 2
        assert reverse.get("benchmark_count") == 2
        assert forward.get("multiple_benchmarks") is True
        assert reverse.get("multiple_benchmarks") is True

        # Per-benchmark rows are the same set, independent of order.
        fwd_rows = forward.get("benchmark_metrics")
        rev_rows = reverse.get("benchmark_metrics")
        assert isinstance(fwd_rows, list) and isinstance(rev_rows, list)
        assert len(fwd_rows) == len(rev_rows) == 2
        assert _rows_equal_multiset(fwd_rows, rev_rows), (
            "per-benchmark metrics depend on benchmark order"
        )

        # Aggregate Deflated Alpha is invariant up to floating-point noise.
        fwd_da = forward.get("deflated_alpha")
        rev_da = reverse.get("deflated_alpha")
        assert isinstance(fwd_da, dict) and isinstance(rev_da, dict)
        assert fwd_da.get("n_benchmarks") == 2, (
            f"expected aggregate deflated_alpha.n_benchmarks 2, got {fwd_da.get('n_benchmarks')!r}"
        )
        assert rev_da.get("n_benchmarks") == 2
        assert fwd_da.get("p_value") is not None, "aggregate deflated_alpha missing p_value"
        assert rev_da.get("p_value") is not None
        for key in ("p_value", "deflated_alpha_ratio", "alpha", "n_benchmarks", "n_observations"):
            assert key in fwd_da and key in rev_da, f"deflated_alpha missing {key}"
            assert _close(fwd_da[key], rev_da[key]), (
                f"aggregate deflated_alpha.{key} depends on benchmark order: "
                f"{fwd_da[key]!r} vs {rev_da[key]!r}"
            )


if __name__ == "__main__":
    test_cpcv_cli_benchmark_order_invariance()
    print("PASS  test_cpcv_cli_benchmark_order_invariance")
    print("OK")