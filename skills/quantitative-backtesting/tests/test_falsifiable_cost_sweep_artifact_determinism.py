#!/usr/bin/env python3
"""Determinism guard for the falsifiable hypothesis example's cost-sweep JSON artifact.

Regenerates the example to two temp paths via its own CLI (default sample data,
BENCHMARK_FILES headline benchmark set, N=2) and asserts deep equality of the
``cost_sweep`` block and headline verdict across runs. This locks reproducibility
of the cost-sensitivity artifact: any change to the sweep logic, grids, cost
levels, or benchmark resolution that alters the durable output fails this guard.

Runtime: ~15s (two example runs). Data is committed fixtures only; no network;
no profitability claim is made. The verdict itself (SUPPORTED / NOT SUPPORTED)
is not asserted here -- only its stability across runs.
"""

import json
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
EXAMPLE = SKILLS_DIR / "examples" / "falsifiable_hypothesis_example.py"


def _run_to_tmp(td, suffix=""):
    out = Path(td) / ("artifact%s.json" % suffix)
    proc = subprocess.run(
        [sys.executable, str(EXAMPLE), "--output-json", str(out)],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(
            "example run failed (exit %d)\nSTDOUT:\n%s\nSTDERR:\n%s"
            % (proc.returncode, proc.stdout, proc.stderr)
        )
    with open(out) as f:
        return json.load(f)


def test_cost_sweep_artifact_is_deterministic_across_runs():
    with tempfile.TemporaryDirectory() as td:
        first = _run_to_tmp(td, "a")
        second = _run_to_tmp(td, "b")

    rows_a = first.get("cost_sweep")
    rows_b = second.get("cost_sweep")
    assert rows_a is not None and isinstance(rows_a, list), (
        "first artifact must carry a cost_sweep list; got %r" % (rows_a,)
    )
    assert rows_b is not None and isinstance(rows_b, list), (
        "second artifact must carry a cost_sweep list; got %r" % (rows_b,)
    )
    assert len(rows_a) == len(rows_b), (
        "cost sweep row count differs across runs: %d vs %d"
        % (len(rows_a), len(rows_b))
    )
    # Headline verdict must be stable across runs.
    assert first.get("verdict") == second.get("verdict"), (
        "headline verdict differs across runs: %r vs %r"
        % (first.get("verdict"), second.get("verdict"))
    )
    # Every sweep row must reproduce identically.
    for ra, rb in zip(rows_a, rows_b):
        assert ra == rb, (
            "cost sweep row differs across runs: %r vs %r" % (ra, rb)
        )
    # Re-assert the artifact contract on the reproduced block (default sweep
    # evaluates the headline benchmark set, N >= 2, with a finite DAR each level).
    for r in rows_a:
        assert r.get("n_benchmarks") is not None and r["n_benchmarks"] >= 2, (
            "default sweep rows must test >= 2 benchmarks, got %r"
            % (r.get("n_benchmarks"),)
        )
        assert r.get("deflated_alpha_ratio_evaluable") is True, (
            "default sweep rows must report DAR evaluable, got %r"
            % (r.get("deflated_alpha_ratio_evaluable"),)
        )
        assert r.get("deflated_alpha_ratio") is not None, (
            "default sweep rows must carry a Deflated Alpha Ratio, got %r"
            % (r.get("deflated_alpha_ratio"),)
        )


TEST_REGISTRY = [
    ("test_cost_sweep_artifact_is_deterministic_across_runs", test_cost_sweep_artifact_is_deterministic_across_runs),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
