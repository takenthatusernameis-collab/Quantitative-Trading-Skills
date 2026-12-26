#!/usr/bin/env python3
"""Regression guard: Romano-Wolf must be run against a single config-independent benchmark.

Bug fixed this session: the multiplicity-control studies accumulated the benchmark
across parameter combos (``bench_ref = bench_ref.add(bench_ex, ...)``) and passed
``K * benchmark`` to ``utils.romano_wolf_stepdown``. That function computes
``performance - benchmark``, so the excess returns were ``strategy - K*benchmark``
instead of ``strategy - benchmark``, inflating the Romano-Wolf adjusted p-values
(overly conservative) and invalidating the reported FWER statistics.

The benchmark is config-independent (built from each fold's test_data only), so the
correct call passes one copy. This guard fails if the accumulation idiom returns,
and dynamically checks the shared harness passes a single benchmark (not K x).
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TESTS_DIR = Path(__file__).resolve().parent
SKILLS_DIR = TESTS_DIR.parent
for _p in (str(TESTS_DIR), str(SKILLS_DIR / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import _multiplicity_control_harness as harness  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

FORBIDDEN_IDIOMS = (
    "bench_ref.add",
    "bench_ref = bench_ex if bench_ref is None else",
)

CONTROL_FILES = sorted(TESTS_DIR.glob("*multiplicity_control*.py"))


def test_no_benchmark_accumulation_idiom_in_any_multiplicity_study():
    assert len(CONTROL_FILES) >= 14, (
        "expected the harness + 13 local multiplicity-control studies, found "
        f"{len(CONTROL_FILES)}: {[f.name for f in CONTROL_FILES]}"
    )
    for path in CONTROL_FILES:
        src = path.read_text()
        for bad in FORBIDDEN_IDIOMS:
            assert bad not in src, (
                f"{path.name} still accumulates the benchmark across combos: {bad!r}"
            )
        assert "romano_wolf_stepdown(" in src or "run_family" in src, (
            f"{path.name} should exercise romano_wolf_stepdown (directly or via harness run_family)"
        )


def _expected_single_benchmarks(grid, build_fn, label_fn):
    """Recompute the correct single (config-independent) benchmark per fold."""
    panel = harness._build_panel()
    periods = harness._walk_forward_periods(panel)
    out = []
    for period in periods:
        cols = {}
        bench_single = None
        for cfg in grid:
            strat_ex, bench_ex = harness._strategy_and_benchmark_excess(
                period["test_data"], build_fn, cfg
            )
            cols[label_fn(cfg)] = strat_ex
            if bench_single is None:
                bench_single = bench_ex
        perf = pd.concat(cols, axis=1)
        idx = perf.index.intersection(bench_single.dropna().index)
        perf = perf.reindex(idx).dropna()
        out.append(bench_single.reindex(perf.index).values)
    return out


def test_harness_passes_single_benchmark_not_k_times(monkeypatch):
    captured = []
    original = harness.romano_wolf_stepdown

    def wrapper(performance, benchmark=None, **kw):
        captured.append(None if benchmark is None else np.asarray(benchmark, dtype=float))
        return original(performance, benchmark=benchmark, **kw)

    monkeypatch.setattr(harness, "romano_wolf_stepdown", wrapper)

    def _build(cfg):
        return build_strategy("sma_crossover", json.dumps(cfg))

    def _label(cfg):
        return f"{cfg['fast_period']}_{cfg['slow_period']}"

    grid = [{"fast_period": 10, "slow_period": 40}, {"fast_period": 20, "slow_period": 50}]
    build_fn = _build
    label_fn = _label

    old_rw, old_nb = harness.RW_BOOTSTRAP, harness.N_BOOTSTRAP
    harness.RW_BOOTSTRAP, harness.N_BOOTSTRAP = 40, 40
    try:
        harness.run_family("sma_crossover", grid, build_fn, label_fn)
    finally:
        harness.RW_BOOTSTRAP, harness.N_BOOTSTRAP = old_rw, old_nb

    assert len(captured) == len(harness._walk_forward_periods(harness._build_panel()))
    expected = _expected_single_benchmarks(grid, build_fn, label_fn)
    for i, (got, want) in enumerate(zip(captured, expected)):
        assert got is not None
        assert np.allclose(got, want), (
            f"fold {i}: passed benchmark is not the single config-independent "
            "benchmark (possible K x accumulation)"
        )
        assert not np.allclose(got, len(grid) * want), (
            f"fold {i}: benchmark looks scaled by K={len(grid)}"
        )