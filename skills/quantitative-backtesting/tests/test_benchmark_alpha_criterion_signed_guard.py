#!/usr/bin/env python3
"""Static guard: the benchmark-alpha criterion must be SIGNED.

Skill versus a benchmark requires a positive alpha that is statistically
significant. A p-value-only rule would wrongly count a significantly NEGATIVE
alpha as passing (the commodity CSMR case measured alpha = -0.0803 with
p = 0.0403).

This guard parses the diagnostic runners/verifiers and the one pytest-based
parity test that build the four-criteria set at runtime, and asserts that the
``benchmark_alpha_pvalue_lt_0.05`` entry references both a positive alpha and
a p-value below 0.05. It also fails if the old p-value-only expression returns.

Run with: python3 -m pytest tests/test_benchmark_alpha_criterion_signed_guard.py -q
Standard library + pytest only; no backtests are executed.
"""

import ast
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "scripts"

KEY = "benchmark_alpha_pvalue_lt_0.05"

COVERED = [
    "run_benchmark_aware_crypto_real_suite.py",
    "run_benchmark_aware_crypto_suite.py",
    "run_benchmark_aware_etf_suite.py",
    "run_benchmark_aware_futures_suite.py",
    "run_benchmark_aware_fx_real_suite.py",
    "run_benchmark_aware_fx_suite.py",
    "run_benchmark_aware_sector_etf_suite.py",
    "run_benchmark_aware_triple_suite.py",
    "verify_crypto_common_window_benchmark_parity.py",
    "verify_etf_common_window_benchmark_parity.py",
    "verify_futures_common_window_benchmark_parity.py",
    "test_simple_momentum_benchmark_real_aapl_msft.py",
]

P_VALUE_ONLY_EXPRESSION = (
    "alpha_pvalue < 0.05 if alpha_pvalue is not None else False"
)

# Canonical consolidated runners under scripts/ have historically carried a
# separate copy of the criteria logic that was not covered by TESTS_DIR. They
# must use the same signed alpha rule.
SCRIPTS_COVERED = [
    "run_benchmark_aware_etf_suite.py",
    "run_benchmark_aware_futures_suite.py",
]


def _criterion_value_nodes(tree):
    """Yield the value node for every criteria dict/list entry named KEY."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if isinstance(key, ast.Constant) and key.value == KEY:
                    yield value
        elif isinstance(node, ast.Tuple) and len(node.elts) == 2:
            key, value = node.elts
            # Skip human-readable description tuples such as
            # ("benchmark_alpha_pvalue_lt_0.05", "alpha > 0 AND ...").
            if (
                isinstance(key, ast.Constant)
                and key.value == KEY
                and not isinstance(value, ast.Constant)
            ):
                yield value


def _criterion_sources(path: Path):
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    return [
        ast.get_source_segment(source, value)
        for value in _criterion_value_nodes(tree)
        if value is not None
    ]


def _assert_signed_alpha_criterion(path: Path):
    assert path.exists(), f"{path}: missing"
    sources = _criterion_sources(path)
    assert sources, f"{path}: alpha criterion entry not found"
    for source in sources:
        assert "alpha" in source, (
            f"{path}: alpha criterion does not reference alpha:\n{source}"
        )
        assert "float(alpha) > 0.0" in source, (
            f"{path}: alpha criterion is not signed (missing alpha > 0):\n{source}"
        )
        assert "float(alpha_pvalue) < 0.05" in source, (
            f"{path}: alpha criterion is not significant (missing p < 0.05):\n{source}"
        )


@pytest.mark.parametrize("name", COVERED)
def test_alpha_criterion_requires_positive_alpha(name):
    _assert_signed_alpha_criterion(TESTS_DIR / name)


@pytest.mark.parametrize("name", SCRIPTS_COVERED)
def test_alpha_criterion_requires_positive_alpha_scripts_runner(name):
    _assert_signed_alpha_criterion(SCRIPTS_DIR / name)


def test_no_p_value_only_alpha_rule_remains():
    """The old p-value-only expression must not survive in any covered file."""
    for base, names in ((TESTS_DIR, COVERED), (SCRIPTS_DIR, SCRIPTS_COVERED)):
        for name in names:
            text = (base / name).read_text(encoding="utf-8")
            assert P_VALUE_ONLY_EXPRESSION not in text, (
                f"{base / name} still uses a p-value-only alpha rule; a "
                "significant negative alpha would be miscounted as passing"
            )