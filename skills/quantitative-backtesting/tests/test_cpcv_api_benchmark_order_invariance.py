#!/usr/bin/env python3
"""API test: multi-benchmark Deflated Alpha correction is invariant to benchmark order.

WHAT THIS IS
    A robustness check on ``_benchmark_list_alpha_correction`` (walk_forward.py),
    the shared cross-benchmark Deflated Alpha correction used by the CPCV and
    walk-forward pipelines. This is machinery coverage only: no strategy,
    security, market, profitability claim, or real-data verdict.

    Per the documented contract, the aggregate ``deflated_alpha`` is computed
    for the primary (first) benchmark, so the aggregate is not itself invariant
    to reordering: swapping benchmarks swaps which per-benchmark DAR surfaces
    as the aggregate. What *is* order-invariant:

      * ``n_benchmarks`` is the same in both orderings,
      * every benchmark's per-benchmark stats (alpha, corrected p-value,
        deflated_alpha, expected_max_alpha, ...) are identical regardless of
        position in the list, and
      * in each ordering the aggregate equals that ordering's primary
        benchmark's per-benchmark Deflated Alpha.

    Both runs use fast, deterministic synthetic fixtures (offline; no live
    network).
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import _benchmark_list_alpha_correction  # noqa: E402


def _make_benchmark_data(periods: int = 252, seed: int = 99) -> pd.DataFrame:
    """Deterministic benchmark OHLCV (no splits column -> plain stats path)."""
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    rng = np.random.default_rng(seed)
    close = 100.0 * np.cumprod(1.0 + rng.normal(0.0003, 0.01, periods))
    return pd.DataFrame(
        {
            "open": close * 0.999,
            "high": close * 1.002,
            "low": close * 0.998,
            "close": close,
            "volume": rng.integers(900000, 1100000, periods),
        },
        index=dates,
    )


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


def _positional_inverse(left, right) -> bool:
    """per_benchmark[i] under ordering [b1, b2] matches per_benchmark[1-i] under [b2, b1]."""
    if len(left) != len(right):
        return False
    return all(_close(left[i], right[len(left) - 1 - i]) for i in range(len(left)))


def test_benchmark_list_alpha_correction_order_invariance():
    """Reordering the benchmark list must not change any benchmark's corrected
    stats or the benchmark count; the aggregate tracks the primary benchmark."""
    periods = 252
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    bench1 = _make_benchmark_data(periods=periods, seed=99)
    bench2 = _make_benchmark_data(periods=periods, seed=7)
    strategy_returns = pd.Series(
        np.random.default_rng(123).normal(0.0005, 0.012, periods), index=dates
    )

    forward = _benchmark_list_alpha_correction(
        strategy_returns, [bench1, bench2],
        benchmark_commission=0.001, benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )
    reverse = _benchmark_list_alpha_correction(
        strategy_returns, [bench2, bench1],
        benchmark_commission=0.001, benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )

    # Benchmark count is order-independent.
    assert forward["n_benchmarks"] == 2
    assert reverse["n_benchmarks"] == 2

    # Per-benchmark stats are identical regardless of list position.
    fwd_pb = forward["per_benchmark"]
    rev_pb = reverse["per_benchmark"]
    assert len(fwd_pb) == 2 and len(rev_pb) == 2
    for stats in fwd_pb + rev_pb:
        assert stats is not None
        for key in ("alpha", "alpha_pvalue", "alpha_pvalue_original",
                    "deflated_alpha", "expected_max_alpha"):
            assert key in stats, f"per-benchmark stats missing {key}"
    assert _positional_inverse(fwd_pb, rev_pb), (
        "per-benchmark corrected stats depend on benchmark order"
    )

    # Aggregate Deflated Alpha tracks the primary (first) benchmark in each
    # ordering, so swapping benchmarks swaps which per-benchmark DAR surfaces.
    da_keys = ("deflated_alpha_ratio", "p_value", "alpha", "expected_max_alpha",
               "n_benchmarks", "n_observations")
    for result, pb in ((forward, fwd_pb), (reverse, rev_pb)):
        da = result["deflated_alpha"]
        assert isinstance(da, dict), "Expected aggregate deflated_alpha dict"
        for key in da_keys:
            assert key in da, f"aggregate deflated_alpha missing {key}"
        assert da["n_benchmarks"] == 2
        assert 0.0 <= float(da["deflated_alpha_ratio"]) <= 1.0
        assert 0.0 <= float(da["p_value"]) <= 1.0
        primary = pb[0]
        assert _close(da["deflated_alpha_ratio"], primary["deflated_alpha"]), (
            "aggregate deflated_alpha_ratio disagrees with primary benchmark's per-benchmark value"
        )
        assert _close(da["p_value"], primary["alpha_pvalue"]), (
            "aggregate p_value disagrees with primary benchmark's corrected p-value"
        )

    # The two aggregates across orderings correspond to the two different
    # primaries: the set of aggregate DARs equals the set of per-benchmark DARs.
    fwd_ratio = float(forward["deflated_alpha"]["deflated_alpha_ratio"])
    rev_ratio = float(reverse["deflated_alpha"]["deflated_alpha_ratio"])
    pb_ratios = {float(s["deflated_alpha"]) for s in fwd_pb}
    assert fwd_ratio in pb_ratios and rev_ratio in pb_ratios, (
        "aggregate DAR does not match any per-benchmark DAR"
    )


TESTS = [
    test_benchmark_list_alpha_correction_order_invariance,
]


def main() -> int:
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"PASS {test.__name__}")
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print(f"FAIL {test.__name__}: {exc}")
    print("OK" if failed == 0 else f"FAILED {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
