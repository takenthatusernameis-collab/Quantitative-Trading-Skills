#!/usr/bin/env python3
"""Static guard: pinned benchmark-alpha criteria must be SIGNED.

Skill versus a benchmark requires a positive alpha that is statistically
significant. A p-value-only rule would wrongly count a significantly NEGATIVE
alpha as passing (the commodity CSMR case measured alpha = -0.0803 with
p = 0.0403). This guard scans every test module (the pinned verdict machinery)
for a criteria entry named ``benchmark_alpha_pvalue_lt_0.05`` or
``primary_benchmark_alpha_pvalue_lt_0.05`` and requires one of:

* the value is a signed expression containing an alpha > 0 check and a
  p-value threshold;
* the value calls a same-file ``_benchmark_alpha_criterion_passes`` helper
  that is itself signed;
* the same dict has a sibling ``*_positive`` criterion requiring alpha > 0.

It also proves the checker is not vacuous by feeding it synthetic signed and
p-value-only sources. Run with: python3 -m pytest tests/test_benchmark_alpha_sign_consistency_guard.py -q
Standard library + pytest only; no backtests are executed.
"""

import ast
import importlib.util
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
HELDOUT_PATH = TESTS_DIR / "test_heldout_evaluation_top2_families.py"

KEYS = ("benchmark_alpha_pvalue_lt_0.05", "primary_benchmark_alpha_pvalue_lt_0.05")
HELPER = "_benchmark_alpha_criterion_passes"


def _has_signed_helper(tree, source):
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == HELPER:
            segment = ast.get_source_segment(source, node) or ""
            if "> 0" in segment and (
                "ALPHA_PVALUE_THRESHOLD" in segment or "< 0.05" in segment
            ):
                return True
    return False


def _signed_value(value, source, helpers):
    if (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == HELPER
    ):
        return helpers
    segment = ast.get_source_segment(source, value) or ""
    return "> 0" in segment and (
        "ALPHA_PVALUE_THRESHOLD" in segment or "< 0.05" in segment
    )


def _check_dict(node, source, helpers, filename):
    problems = []
    for key, value in zip(node.keys, node.values):
        if not (
            isinstance(key, ast.Constant)
            and key.value in KEYS
            and not isinstance(value, ast.Constant)
        ):
            continue
        if _signed_value(value, source, helpers):
            continue
        sibling_positive = any(
            isinstance(k2, ast.Constant)
            and "positive" in str(k2.value)
            and "> 0" in (ast.get_source_segment(source, v2) or "")
            for k2, v2 in zip(node.keys, node.values)
        )
        if sibling_positive:
            continue
        problems.append(
            (
                filename,
                node.lineno,
                key.value,
                ast.get_source_segment(source, value) or "",
            )
        )
    return problems


def _problems_in_source(source, filename="<synthetic>"):
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [(filename, exc.lineno or 0, "<syntax>", str(exc))]
    helpers = _has_signed_helper(tree, source)
    problems = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            problems.extend(_check_dict(node, source, helpers, filename))
    return problems


def test_no_unsigned_pinned_alpha_criteria_remain():
    problems = []
    for path in sorted(TESTS_DIR.glob("*.py")):
        source = path.read_text(encoding="utf-8")
        problems.extend(_problems_in_source(source, path.name))
    assert not problems, (
        "Unsigned benchmark-alpha criteria (a significant negative alpha would "
        "be miscounted as passing):\n"
        + "\n".join(
            f"{name}:{line} [{key}]: {segment}" for name, line, key, segment in problems
        )
    )


def test_guard_accepts_signed_helper_call():
    source = '''
def _benchmark_alpha_criterion_passes(metrics):
    return (
        metrics["alpha"] is not None
        and float(metrics["alpha"]) > 0.0
        and float(metrics["alpha_pvalue"]) < ALPHA_PVALUE_THRESHOLD
    )

criteria = {"benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(metrics)}
'''
    assert _problems_in_source(source) == []


def test_guard_flags_p_value_only_entry():
    source = '''
criteria = {
    "benchmark_alpha_pvalue_lt_0.05": metrics["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD,
}
'''
    problems = _problems_in_source(source)
    assert problems, "guard failed to detect a p-value-only alpha criterion"
    filename, line, key, segment = problems[0]
    assert filename == "<synthetic>"
    assert line > 0
    assert key == "benchmark_alpha_pvalue_lt_0.05"
    assert "alpha_pvalue" in segment


def _load_heldout_module():
    spec = importlib.util.spec_from_file_location("heldout_top2_guard", HELDOUT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_heldout_alpha_helper_requires_positive_alpha():
    module = _load_heldout_module()
    helper = module._benchmark_alpha_criterion_passes
    assert helper({"alpha": 0.5, "alpha_pvalue": 0.01}) is True
    assert helper({"alpha": -0.5, "alpha_pvalue": 0.01}) is False
    assert helper({"alpha": 0.5, "alpha_pvalue": 0.10}) is False
    assert helper({"alpha": None, "alpha_pvalue": 0.01}) is False
    assert helper({"alpha": 0.5, "alpha_pvalue": None}) is False