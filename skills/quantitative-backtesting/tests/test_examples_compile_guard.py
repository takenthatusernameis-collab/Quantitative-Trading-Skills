#!/usr/bin/env python3
"""Compile guard: every example module in examples/ must parse cleanly.

A prior commit introduced a syntax error in
``examples/sma_crossover_hypothesis.py`` (an un-indented ``elif``) that broke
import and every benchmark-aware SMA test until it was repaired. This guard
makes that class of regression fail fast (standard library only, no backtests).
"""
from pathlib import Path

import pytest

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


@pytest.mark.parametrize("path", sorted(EXAMPLES_DIR.glob("*.py")))
def test_example_module_parses(path):
    source = path.read_text(encoding="utf-8")
    compile(source, str(path), "exec")