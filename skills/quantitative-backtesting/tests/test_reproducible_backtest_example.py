#!/usr/bin/env python3
"""Regression test: reproducible backtest example regenerates byte-identical metrics."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
METRICS = SKILLS_DIR / "examples" / "example_reproducible_output" / "metrics.json"
COMMITTED_METRICS = METRICS.read_bytes()
TEST_REGISTRY = []

_TEST_ROOT = None


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scratch_skill():
    global _TEST_ROOT
    if _TEST_ROOT is None:
        root = Path(tempfile.mkdtemp(prefix="repro_example_"))
        skill = root / "skill"
        for name in ("examples", "scripts", "assets"):
            shutil.copytree(
                SKILLS_DIR / name, skill / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        _TEST_ROOT = root
    return _TEST_ROOT / "skill"


def _run_example():
    skill = _scratch_skill()
    result = subprocess.run(
        [sys.executable, str(skill / "examples" / "reproducible_backtest_example.py")],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    return skill / "examples" / "example_reproducible_output"


def test_reproducible_metrics_byte_identical():
    out1 = _run_example()
    h1 = _hash(out1 / "metrics.json")
    out2 = _run_example()
    h2 = _hash(out2 / "metrics.json")
    assert h1 == h2, f"metrics changed between runs: {h1} vs {h2}"
    assert (out1 / "metrics.json").read_bytes() == COMMITTED_METRICS, (
        "regenerated metrics.json is not byte-identical to the committed artifact"
    )
    summary = json.loads((out2 / "tear_sheet_summary.json").read_text())
    pit = summary.get("point_in_time_validation")
    assert pit and pit.get("passed", False), f"point-in-time validation did not pass: {pit}"

TEST_REGISTRY.append(("reproducible_metrics_byte_identical", test_reproducible_metrics_byte_identical))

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
    sys.exit(main())
