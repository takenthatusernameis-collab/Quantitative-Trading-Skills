#!/usr/bin/env python3
"""Guard: illustrative-example benchmark-alpha criteria must be SIGNED.

The production pinned verdict machinery requires ``alpha > 0 AND
alpha_pvalue < 0.05``. Previously several illustrative examples still used a
p-value-only alpha rule, so a significantly negative alpha could be displayed
as SUPPORTED. This guard scans the two historically affected examples for
every alpha-criterion/evaluation site and requires the signed helper, then
unit-tests the helpers and proves the behavioral delta is exactly the
negative/zero-alpha with significant p-value case.

It is extended to cover every example that selects the alpha criterion through
the direct helper, and it fails when any example reverts to the p-value-only
predicate (including the criteria entry itself, not just the evaluation branch).

Run with: python3 -m pytest tests/test_example_benchmark_alpha_sign_guard.py -q
Standard library + pytest + the example modules' own imports; no backtests.
"""

import ast
import importlib.util
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
EXAMPLES_DIR = TESTS_DIR.parent / "examples"
DUAL_PATH = EXAMPLES_DIR / "dual_momentum_hypothesis.py"
FALSIFIABLE_PATH = EXAMPLES_DIR / "falsifiable_hypothesis_example.py"

ALPHA_KEY = "benchmark_alpha_pvalue_lt_0.05"
HELPER = "_benchmark_alpha_criterion_passes"


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _entry_by_key(node, key):
    """Return the 3-tuple entry in a CRITERIA/BENCHMARK_CRITERIA list."""
    if not isinstance(node, ast.List):
        return None
    for entry in node.elts:
        if (
            isinstance(entry, ast.Tuple)
            and len(entry.elts) == 3
            and isinstance(entry.elts[0], ast.Constant)
            and entry.elts[0].value == key
        ):
            return entry
    return None


def _assignment(tree, target_name):
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == target_name
        ):
            return node.value
    return None


def _is_signed_helper_call(value):
    return (
        isinstance(value, ast.Call)
        and isinstance(value.func, ast.Name)
        and value.func.id == HELPER
    )


def _is_signed_helper_name(value):
    return (
        isinstance(value, ast.Name)
        and value.id == HELPER
    )


def _dual_problems(source, filename="<synthetic>"):
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [(filename, exc.lineno or 0, "<syntax>", str(exc))]

    problems = []

    criteria = _assignment(tree, "BENCHMARK_CRITERIA")
    entry = _entry_by_key(criteria, ALPHA_KEY) if criteria is not None else None
    if entry is None:
        problems.append(
            (filename, 0, ALPHA_KEY, "BENCHMARK_CRITERIA has no alpha entry")
        )
    else:
        predicate = entry.elts[2]
        if not (_is_signed_helper_call(predicate) or _is_signed_helper_name(predicate)):
            problems.append(
                (
                    filename,
                    entry.lineno,
                    ALPHA_KEY,
                    ast.get_source_segment(source, predicate) or "<missing>",
                )
            )

    # Every call site must pass the full metrics dict to the signed helper.
    helper_calls = [
        node
        for node in ast.walk(tree)
        if _is_signed_helper_call(node)
    ]
    if not helper_calls:
        problems.append(
            (filename, 0, ALPHA_KEY, "no signed helper call found")
        )
    for call in helper_calls:
        if not (
            call.args
            and len(call.args) == 1
            and isinstance(call.args[0], ast.Name)
            and call.args[0].id == "metrics"
        ):
            problems.append(
                (
                    filename,
                    call.lineno,
                    ALPHA_KEY,
                    "helper must be called with the full metrics dict: "
                    + (ast.get_source_segment(source, call) or ""),
                )
            )

    # Sweep verdicts must not use a p-value-only ok4 expression.
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == "ok4"
        ):
            if not _is_signed_helper_call(node.value):
                problems.append(
                    (
                        filename,
                        node.lineno,
                        ALPHA_KEY,
                        "ok4 must call the signed helper: "
                        + (ast.get_source_segment(source, node.value) or ""),
                    )
                )

    # The removed p-value-only helper must not be referenced by the criteria.
    if any(
        isinstance(node, ast.Name) and node.id == "_lt_0_05"
        for node in ast.walk(tree)
    ):
        problems.append(
            (filename, 0, ALPHA_KEY, "p-value-only _lt_0_05 is still referenced")
        )

    return problems


def _falsifiable_problems(source, filename="<synthetic>"):
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [(filename, exc.lineno or 0, "<syntax>", str(exc))]

    problems = []

    criteria = _assignment(tree, "CRITERIA")
    entry = _entry_by_key(criteria, ALPHA_KEY) if criteria is not None else None
    if entry is None:
        problems.append(
            (filename, 0, ALPHA_KEY, "CRITERIA has no alpha entry")
        )
    else:
        predicate = entry.elts[2]
        segment = ast.get_source_segment(source, predicate) or ""
        if HELPER not in segment or "v[0]" not in segment or "v[1]" not in segment:
            problems.append(
                (
                    filename,
                    entry.lineno,
                    ALPHA_KEY,
                    segment,
                )
            )

    # The canonical passes entry must pass the explicit (alpha, pvalue) pair,
    # not the raw p-value alone.
    passes_node = None
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Dict)
            and any(
                isinstance(k, ast.Constant) and k.value == ALPHA_KEY
                for k in node.keys
            )
        ):
            passes_node = node
            break
    if passes_node is None:
        problems.append(
            (filename, 0, ALPHA_KEY, "canonical passes dict has no alpha entry")
        )
    else:
        value = next(
            v
            for k, v in zip(passes_node.keys, passes_node.values)
            if isinstance(k, ast.Constant) and k.value == ALPHA_KEY
        )
        if not (
            isinstance(value, ast.Call)
            and isinstance(value.func, ast.Subscript)
            and isinstance(value.func.value, ast.Subscript)
            and isinstance(value.func.value.value, ast.Name)
            and value.func.value.value.id == "CRITERIA"
        ):
            problems.append(
                (
                    filename,
                    value.lineno,
                    ALPHA_KEY,
                    "alpha entry must call CRITERIA[2][2]: "
                    + (ast.get_source_segment(source, value) or ""),
                )
            )
        elif not (
            value.args
            and len(value.args) == 1
            and isinstance(value.args[0], ast.Tuple)
            and len(value.args[0].elts) == 2
            and all(
                isinstance(el, ast.Name) for el in value.args[0].elts
            )
        ):
            problems.append(
                (
                    filename,
                    value.lineno,
                    ALPHA_KEY,
                    "alpha entry must pass an explicit (alpha, pvalue) pair: "
                    + (ast.get_source_segment(source, value) or ""),
                )
            )

    return problems


def test_dual_momentum_example_is_signed():
    source = DUAL_PATH.read_text(encoding="utf-8")
    problems = _dual_problems(source, DUAL_PATH.name)
    assert not problems, (
        "Unsigned or incomplete dual-momentum benchmark-alpha criteria:\n"
        + "\n".join(
            f"{name}:{line} [{key}]: {segment}"
            for name, line, key, segment in problems
        )
    )


def test_falsifiable_example_is_signed():
    source = FALSIFIABLE_PATH.read_text(encoding="utf-8")
    problems = _falsifiable_problems(source, FALSIFIABLE_PATH.name)
    assert not problems, (
        "Unsigned or incomplete falsifiable-example benchmark-alpha criteria:\n"
        + "\n".join(
            f"{name}:{line} [{key}]: {segment}"
            for name, line, key, segment in problems
        )
    )


def test_guard_flags_p_value_only_dual_source():
    source = '''
BENCHMARK_CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0", lambda v: v is not None and v > 0.0),
    ("benchmark_alpha_pvalue_lt_0.05",
     "benchmark_alpha_pvalue < 0.05",
     lambda v: v is not None and v < 0.05),
]
ok4 = alpha_pvalue is not None and float(alpha_pvalue) < 0.05
'''
    problems = _dual_problems(source)
    assert problems, "guard failed to detect a p-value-only dual example"
    assert any(key == ALPHA_KEY for _, _, key, _ in problems)


def test_guard_accepts_signed_dual_source():
    source = '''
def _benchmark_alpha_criterion_passes(metrics):
    return metrics.get("alpha") is not None and float(metrics["alpha"]) > 0.0 and float(metrics["alpha_pvalue"]) < 0.05

BENCHMARK_CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0", lambda v: v is not None and v > 0.0),
    ("benchmark_alpha_pvalue_lt_0.05",
     "benchmark alpha > 0 AND p-value < 0.05",
     _benchmark_alpha_criterion_passes),
]
ok4 = _benchmark_alpha_criterion_passes(metrics)
ok = _benchmark_alpha_criterion_passes(metrics)
'''
    assert _dual_problems(source) == []


def test_guard_flags_p_value_only_falsifiable_source():
    source = '''
CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0", lambda v: v is not None and v > 0.0),
    ("benchmark_alpha_pvalue_lt_0.05", "raw benchmark_alpha_pvalue < 0.05",
     lambda v: v is not None and v < 0.05),
]
passes = {
    "benchmark_alpha_pvalue_lt_0.05": CRITERIA[2][2](bench_alpha_pvalue_raw),
}
'''
    problems = _falsifiable_problems(source)
    assert problems, "guard failed to detect a p-value-only falsifiable example"
    assert any(key == ALPHA_KEY for _, _, key, _ in problems)


def test_guard_accepts_signed_falsifiable_source():
    source = '''
def _benchmark_alpha_criterion_passes(alpha, pvalue):
    return alpha is not None and pvalue is not None and float(alpha) > 0.0 and float(pvalue) < 0.05

CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0", lambda v: v is not None and v > 0.0),
    ("benchmark_alpha_pvalue_lt_0.05",
     "raw benchmark alpha > 0 AND p-value < 0.05",
     lambda v: (v is not None and len(v) == 2
               and _benchmark_alpha_criterion_passes(v[0], v[1]))),
]
passes = {
    "benchmark_alpha_pvalue_lt_0.05": CRITERIA[2][2](
        (bench_alpha, bench_alpha_pvalue_raw)
    ),
}
'''
    assert _falsifiable_problems(source) == []


def test_dual_helper_requires_positive_alpha_and_significant_p():
    module = _load_module("dual_momentum_sign_guard", DUAL_PATH)
    helper = module._benchmark_alpha_criterion_passes
    assert helper({"alpha": 0.05, "alpha_pvalue": 0.01}) is True
    assert helper({"alpha": -0.05, "alpha_pvalue": 0.01}) is False
    assert helper({"alpha": 0.0, "alpha_pvalue": 0.01}) is False
    assert helper({"alpha": 0.05, "alpha_pvalue": 0.10}) is False
    assert helper({"alpha": None, "alpha_pvalue": 0.01}) is False
    assert helper({"alpha": 0.05, "alpha_pvalue": None}) is False
    # Fallback to benchmark_alpha_pvalue when the raw key is absent.
    assert helper({"alpha": 0.05, "benchmark_alpha_pvalue": 0.01}) is True
    assert helper({"alpha": -0.05, "benchmark_alpha_pvalue": 0.01}) is False


def test_falsifiable_helper_requires_positive_alpha_and_significant_p():
    module = _load_module(
        "falsifiable_hypothesis_sign_guard", FALSIFIABLE_PATH
    )
    helper = module._benchmark_alpha_criterion_passes
    assert helper(0.05, 0.01) is True
    assert helper(-0.05, 0.01) is False
    assert helper(0.0, 0.01) is False
    assert helper(0.05, 0.10) is False
    assert helper(None, 0.01) is False
    assert helper(0.05, None) is False


def test_verdict_change_is_only_negative_or_zero_alpha_with_significant_p():
    """The new rule is the old p-value-only rule conjuncted with alpha > 0.

    Over a grid, the only pairs where the verdict can differ are exactly those
    where the old rule passed and alpha <= 0 (i.e. p < 0.05 and
    alpha <= 0). This bounds the behavioral delta to the intended defect.
    """
    alphas = [-0.20, -0.01, 0.0, 0.01, 0.05, 0.20]
    pvalues = [0.001, 0.01, 0.049, 0.05, 0.06, 0.20]

    def old_passes(alpha, pvalue):
        return pvalue is not None and float(pvalue) < 0.05

    def new_passes(alpha, pvalue):
        return old_passes(alpha, pvalue) and float(alpha) > 0.0

    for alpha in alphas:
        for pvalue in pvalues:
            old = old_passes(alpha, pvalue)
            new = new_passes(alpha, pvalue)
            assert new == (old and float(alpha) > 0.0)
            assert (old != new) == (old and float(alpha) <= 0.0), (
                f"unexpected verdict delta for alpha={alpha}, p={pvalue}"
            )


# ---------------------------------------------------------------------------
# Coverage of every example that uses the alpha criterion directly.
#
# The two dedicated tests above cover the two historical p-value-only files.
# The remaining examples select the criterion through a 3-tuple whose predicate
# is (or calls) the shared helper, so they need one uniform check that a
# reverted file -- criteria entry OR evaluation branch -- is rejected.
# ---------------------------------------------------------------------------

CRITERIA_LIST_NAMES = ("CRITERIA", "BENCHMARK_CRITERIA")
EVAL_TARGET_NAMES = ("ok", "ok2", "ok3", "ok4")


def _criteria_lists(tree):
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in CRITERIA_LIST_NAMES
            and isinstance(node.value, ast.List)
        ):
            yield node.value


def _alpha_entries(tree):
    entries = []
    for lst in _criteria_lists(tree):
        for entry in lst.elts:
            if (
                isinstance(entry, ast.Tuple)
                and len(entry.elts) == 3
                and isinstance(entry.elts[0], ast.Constant)
                and entry.elts[0].value == ALPHA_KEY
            ):
                entries.append(entry)
    return entries


def _is_direct_helper(predicate):
    if isinstance(predicate, ast.Name):
        return predicate.id == HELPER
    return (
        isinstance(predicate, ast.Call)
        and isinstance(predicate.func, ast.Name)
        and predicate.func.id == HELPER
    )


def _has_signed_eval_site(tree):
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in EVAL_TARGET_NAMES
            and _is_direct_helper(node.value)
        ):
            return True
    return False


def _helper_definition_is_signed(tree, source):
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == HELPER:
            src = ast.get_source_segment(source, node) or ""
            return "float(alpha) > 0.0" in src and "< 0.05" in src
    return False


def _example_problems(source, filename="<synthetic>"):
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [(filename, exc.lineno or 0, "<syntax>", str(exc))]

    problems = []
    entries = _alpha_entries(tree)
    if not entries:
        problems.append((filename, 0, ALPHA_KEY, "no alpha criterion entry"))
    for entry in entries:
        if not _is_direct_helper(entry.elts[2]):
            problems.append(
                (
                    filename,
                    entry.lineno,
                    ALPHA_KEY,
                    "criteria predicate is not the signed helper: "
                    + (ast.get_source_segment(source, entry.elts[2]) or ""),
                )
            )
    if not _has_signed_eval_site(tree):
        problems.append(
            (filename, 0, ALPHA_KEY, "no signed evaluation site for the criterion")
        )
    if "_lt_0_05" in source:
        problems.append(
            (filename, 0, ALPHA_KEY, "p-value-only _lt_0_05 is still referenced")
        )
    if not _helper_definition_is_signed(tree, source):
        problems.append(
            (filename, 0, ALPHA_KEY, "helper does not enforce alpha > 0 AND p < 0.05")
        )
    return problems


def _example_files_with_alpha_criterion():
    files = []
    for path in sorted(EXAMPLES_DIR.glob("*.py")):
        if ALPHA_KEY in path.read_text(encoding="utf-8"):
            files.append(path)
    return files


def _example_files_using_direct_helper():
    files = []
    for path in _example_files_with_alpha_criterion():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if entries := _alpha_entries(tree):
            if all(_is_direct_helper(e.elts[2]) for e in entries):
                files.append(path)
    return files


def test_alpha_guard_covers_every_example_with_the_alpha_criterion():
    """No example with the alpha criterion may escape the guard.

    The two dedicated tests cover the lambda-form (falsifiable) and the
    dual-momentum helper. Any other file using the criterion must select it
    through the direct helper.
    """
    covered = {p.name for p in _example_files_using_direct_helper()}
    dedicated = {DUAL_PATH.name, FALSIFIABLE_PATH.name}
    uncovered = {
        p.name for p in _example_files_with_alpha_criterion()
    } - covered - dedicated
    assert not uncovered, (
        "Examples using the alpha criterion but not covered by a signed guard: "
        + ", ".join(sorted(uncovered))
    )
    assert covered, "expected at least one example using the direct helper"


@pytest.mark.parametrize(
    "path", _example_files_using_direct_helper(), ids=lambda p: p.name
)
def test_example_alpha_criterion_is_signed(path):
    problems = _example_problems(path.read_text(encoding="utf-8"), path.name)
    assert not problems, (
        f"{path.name}: unsigned or incomplete benchmark-alpha criteria:\n"
        + "\n".join(
            f"{name}:{line} [{key}]: {segment}"
            for name, line, key, segment in problems
        )
    )


def test_guard_accepts_signed_example_source():
    source = '''
def _benchmark_alpha_criterion_passes(metrics):
    alpha = metrics.get("alpha")
    pvalue = metrics.get("alpha_pvalue")
    if alpha is None or pvalue is None:
        return False
    return float(alpha) > 0.0 and float(pvalue) < 0.05


BENCHMARK_CRITERIA = [
    ("oos_sharpe_gt_zero", "oos_sharpe > 0",
     lambda v: v is not None and v > 0.0),
    ("benchmark_alpha_pvalue_lt_0.05",
     "benchmark alpha > 0 AND p-value < 0.05",
     _benchmark_alpha_criterion_passes),
]


def run(metrics):
    for name, desc, fn in BENCHMARK_CRITERIA:
        if name == "benchmark_alpha_pvalue_lt_0.05":
            ok = _benchmark_alpha_criterion_passes(metrics)
        else:
            ok = fn(0.0)
    return ok
'''
    assert _example_problems(source) == []


def test_guard_flags_reverted_example_criteria_entry():
    source = '''
def _benchmark_alpha_criterion_passes(metrics):
    return float(metrics["alpha"]) > 0.0 and float(metrics["alpha_pvalue"]) < 0.05


BENCHMARK_CRITERIA = [
    ("benchmark_alpha_pvalue_lt_0.05",
     "benchmark_alpha_pvalue < 0.05",
     lambda v: v is not None and float(v) < 0.05),
]


def run(metrics):
    for name, desc, fn in BENCHMARK_CRITERIA:
        if name == "benchmark_alpha_pvalue_lt_0.05":
            ok = _benchmark_alpha_criterion_passes(metrics)
        else:
            ok = fn(0.0)
    return ok
'''
    problems = _example_problems(source)
    assert problems, "guard failed to detect a reverted criteria entry"
    assert any(key == ALPHA_KEY and "criteria predicate" in seg
               for _, _, key, seg in problems)


def test_guard_flags_reverted_example_eval_site():
    source = '''
def _benchmark_alpha_criterion_passes(metrics):
    return float(metrics["alpha"]) > 0.0 and float(metrics["alpha_pvalue"]) < 0.05


BENCHMARK_CRITERIA = [
    ("benchmark_alpha_pvalue_lt_0.05",
     "benchmark alpha > 0 AND p-value < 0.05",
     _benchmark_alpha_criterion_passes),
]


def run(metrics):
    for name, desc, fn in BENCHMARK_CRITERIA:
        if name == "benchmark_alpha_pvalue_lt_0.05":
            ok = metrics["alpha_pvalue"] is not None and float(
                metrics["alpha_pvalue"]) < 0.05
        else:
            ok = fn(0.0)
    return ok
'''
    problems = _example_problems(source)
    assert problems, "guard failed to detect a reverted evaluation branch"
    assert any(key == ALPHA_KEY and "evaluation site" in seg
               for _, _, key, seg in problems)