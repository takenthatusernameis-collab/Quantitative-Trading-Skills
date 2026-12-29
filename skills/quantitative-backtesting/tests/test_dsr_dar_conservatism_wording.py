#!/usr/bin/env python3
"""Guard: DSR/DAR docstrings must state the measured conservatism consistently.

V66 measured the DSR's false-positive size at 0.15%-0.60% (alpha=0.10, all
Wilson upper bounds < 0.011) and V67 confirmed it is uniformly conservative
across T=250-2500 and N=5-1000. V67's completion record therefore required
changing "slightly overstate" to "materially overstate" in the two DSR/DAR
docstrings and the reference.

This guard fails if either docstring, or the reference, reverts to "slightly
overstate" for that claim. It is a wording invariant only: it makes no claim
about any strategy result and changes no numerical behavior.
"""

from __future__ import annotations

import ast
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
WALK_FORWARD = SKILLS_DIR / "scripts" / "walk_forward.py"
VALIDATION_METHODS = SKILLS_DIR / "references" / "validation_methods.md"

PHRASE = "materially overstate"
STALE_PHRASE = "slightly overstate"


def _function_docstring(name: str) -> str:
    tree = ast.parse(WALK_FORWARD.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == name:
            docstring = ast.get_docstring(node)
            assert docstring is not None, f"{name} has no docstring"
            return docstring
    raise AssertionError(f"function not found in {WALK_FORWARD}: {name}")


def test_dsr_docstring_states_measured_conservatism():
    docstring = _function_docstring("deflated_sharpe_ratio")
    assert PHRASE in docstring, (
        "deflated_sharpe_ratio docstring must say the estimators "
        "'materially overstate' the Sharpe attainable from luck"
    )
    assert STALE_PHRASE not in docstring, (
        "deflated_sharpe_ratio docstring still contains the stale "
        "'slightly overstate' wording"
    )


def test_dar_docstring_states_measured_conservatism():
    docstring = _function_docstring("deflated_alpha_ratio")
    assert PHRASE in docstring, (
        "deflated_alpha_ratio docstring must say the estimators "
        "'materially overstate' the Sharpe attainable from luck"
    )
    assert STALE_PHRASE not in docstring, (
        "deflated_alpha_ratio docstring still contains the stale "
        "'slightly overstate' wording"
    )


def test_validation_methods_reference_states_measured_conservatism():
    text = VALIDATION_METHODS.read_text()
    assert PHRASE in text, (
        "validation_methods.md must say the estimators "
        "'materially overstate' the Sharpe attainable from luck"
    )
    assert STALE_PHRASE not in text, (
        "validation_methods.md still contains the stale 'slightly overstate' wording"
    )