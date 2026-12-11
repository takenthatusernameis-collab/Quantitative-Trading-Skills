#!/usr/bin/env python3
"""Anti-vacuous collection guard.

Ensures every ``test_*.py`` file in the test directory either:
  * defines at least one ``test_`` function (collectable by pytest), OR
  * appears in the explicit allowlist below with a one-line reason.

The allowlist is seeded with the 22 script-style synthetic ``__main__`` suites
that are NOT real-data guard files (i.e., do not contain ``_real`` in the name).
Real-data guard files (any ``*_real*.py``) must NEVER be allowlisted and must
collect at least one test; this test fails if either condition is violated.
"""
import ast
import os
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent

# Allowlist: script-style synthetic __main__ suites that are NOT real-data files.
# Each entry: (filename, reason).
# Derived by AST scan: files with zero test_ functions and a __main__ block.
ALLOWLIST = {
    "test_walk_forward_crypto_carry_benchmark_aware.py":
        "Script-style synthetic suite for crypto carry benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_crypto_cross_sectional_momentum_benchmark_aware.py":
        "Script-style synthetic suite for crypto cross-sectional momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_crypto_macro_regime_allocation_benchmark_aware.py":
        "Script-style synthetic suite for crypto macro regime allocation benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_crypto_time_series_momentum_benchmark_aware.py":
        "Script-style synthetic suite for crypto time-series momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_crypto_volatility_risk_premium_benchmark_aware.py":
        "Script-style synthetic suite for crypto volatility risk premium benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_etf_carry_benchmark_aware.py":
        "Script-style synthetic suite for ETF carry benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_etf_cross_sectional_momentum_benchmark_aware.py":
        "Script-style synthetic suite for ETF cross-sectional momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_etf_macro_regime_allocation_benchmark_aware.py":
        "Script-style synthetic suite for ETF macro regime allocation benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_etf_time_series_momentum_benchmark_aware.py":
        "Script-style synthetic suite for ETF time-series momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_etf_volatility_risk_premium_benchmark_aware.py":
        "Script-style synthetic suite for ETF volatility risk premium benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_futures_carry_benchmark_aware.py":
        "Script-style synthetic suite for futures carry benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_futures_cross_sectional_momentum_benchmark_aware.py":
        "Script-style synthetic suite for futures cross-sectional momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_futures_macro_regime_allocation_benchmark_aware.py":
        "Script-style synthetic suite for futures macro regime allocation benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_futures_time_series_momentum_benchmark_aware.py":
        "Script-style synthetic suite for futures time-series momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_futures_volatility_risk_premium_benchmark_aware.py":
        "Script-style synthetic suite for futures volatility risk premium benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_fx_carry_benchmark_aware.py":
        "Script-style synthetic suite for FX carry benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_fx_cross_sectional_momentum_benchmark_aware.py":
        "Script-style synthetic suite for FX cross-sectional momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_fx_macro_regime_allocation_benchmark_aware.py":
        "Script-style synthetic suite for FX macro regime allocation benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_fx_time_series_momentum_benchmark_aware.py":
        "Script-style synthetic suite for FX time-series momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_fx_volatility_risk_premium_benchmark_aware.py":
        "Script-style synthetic suite for FX volatility risk premium benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_sector_etf_time_series_momentum_benchmark_aware.py":
        "Script-style synthetic suite for sector ETF time-series momentum benchmark-aware evaluation (runs via __main__)",
    "test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py":
        "Script-style synthetic suite for sector ETF volatility-managed momentum benchmark-aware evaluation (runs via __main__)",
}


def _has_test_functions(filepath: Path) -> bool:
    """Return True if the file defines at least one test_ function."""
    try:
        content = filepath.read_text(encoding="utf-8")
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                return True
    except Exception:
        pass
    return False


def _has_main_block(filepath: Path) -> bool:
    """Return True if the file has an __main__ block."""
    try:
        content = filepath.read_text(encoding="utf-8")
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.If):
                if isinstance(node.test, ast.Compare):
                    left = node.test.left
                    if isinstance(left, ast.Name) and left.id == "__name__":
                        for comp in node.test.comparators:
                            if isinstance(comp, ast.Constant) and comp.value == "__main__":
                                return True
    except Exception:
        pass
    return False


def test_no_real_data_file_in_allowlist():
    """Real-data guard files (*_real*.py) must never be in the allowlist."""
    for fname in ALLOWLIST:
        assert "_real" not in fname, (
            f"Real-data file {fname!r} is in the allowlist; "
            "real-data guard files must never be allowlisted"
        )


def test_allowlist_entries_exist_and_are_script_style():
    """Every allowlisted file exists and is a script-style __main__ suite."""
    for fname, reason in ALLOWLIST.items():
        fpath = TEST_DIR / fname
        assert fpath.exists(), f"Allowlisted file {fname!r} does not exist"
        assert _has_main_block(fpath), (
            f"Allowlisted file {fname!r} has no __main__ block; "
            "allowlist is for script-style synthetic suites only"
        )
        assert not _has_test_functions(fpath), (
            f"Allowlisted file {fname!r} has test_ functions; "
            "it should not need an allowlist entry"
        )
        assert "_real" not in fname, (
            f"Allowlisted file {fname!r} is a real-data file; "
            "real-data files must not be allowlisted"
        )
        assert reason and isinstance(reason, str), (
            f"Allowlist entry for {fname!r} must have a non-empty string reason"
        )


def test_every_test_file_has_tests_or_is_allowlisted():
    """Every test_*.py file either has test_ functions or is in the allowlist."""
    violations = []
    real_data_zero_tests = []

    for fname in sorted(os.listdir(TEST_DIR)):
        if not (fname.startswith("test_") and fname.endswith(".py")):
            continue

        fpath = TEST_DIR / fname
        has_tests = _has_test_functions(fpath)
        is_allowlisted = fname in ALLOWLIST
        is_real_data = "_real" in fname

        if has_tests:
            continue

        if is_allowlisted:
            continue

        if is_real_data:
            real_data_zero_tests.append(fname)
        else:
            violations.append(fname)

    assert not violations, (
        f"{len(violations)} test file(s) have zero test_ functions and are not allowlisted:\n"
        + "\n".join(f"  {v}" for v in violations)
        + "\nEither add test_ functions or add to ALLOWLIST with a reason."
    )

    assert not real_data_zero_tests, (
        f"{len(real_data_zero_tests)} real-data guard file(s) (*_real*.py) "
        f"collect zero tests:\n"
        + "\n".join(f"  {v}" for v in real_data_zero_tests)
        + "\nReal-data guard files must have at least one test_ function "
        "and must not be allowlisted."
    )


def test_allowlist_count_matches_derived_script_style_suites():
    """The allowlist count should match the derived non-real script-style suites."""
    derived = []
    for fname in sorted(os.listdir(TEST_DIR)):
        if not (fname.startswith("test_") and fname.endswith(".py")):
            continue
        fpath = TEST_DIR / fname
        if _has_main_block(fpath) and not _has_test_functions(fpath) and "_real" not in fname:
            derived.append(fname)

    assert set(ALLOWLIST.keys()) == set(derived), (
        f"Allowlist ({len(ALLOWLIST)} entries) does not match derived "
        f"non-real script-style suites ({len(derived)} entries).\n"
        f"Allowlist only: {set(ALLOWLIST.keys()) - set(derived)}\n"
        f"Derived only: {set(derived) - set(ALLOWLIST.keys())}"
    )


if __name__ == "__main__":
    import sys
    import pytest
    sys.exit(pytest.main([__file__, "-v"]))
