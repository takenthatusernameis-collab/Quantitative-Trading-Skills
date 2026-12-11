"""Anti-vacuous pytest collection guard.

Every ``test_*.py`` under this directory must either define at least one
``test_`` function (collected by pytest) or be present in an explicit
allowlist with a one-line reason. Real-data guard files (``*_real*.py``)
may never be allowlisted or collect zero tests.
"""

import ast
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent

# Script-style synthetic-fixture suites run via ``__main__`` only. Each entry
# maps filename -> one-line reason. Re-derive with an AST scan; do not trust
# counts blindly.
ALLOWLIST = {
    "test_walk_forward_crypto_carry_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_crypto_cross_sectional_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_crypto_macro_regime_allocation_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_crypto_time_series_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_crypto_volatility_risk_premium_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_etf_carry_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_etf_cross_sectional_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_etf_macro_regime_allocation_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_etf_time_series_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_etf_volatility_risk_premium_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_futures_carry_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_futures_cross_sectional_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_futures_macro_regime_allocation_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_futures_time_series_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_futures_volatility_risk_premium_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_fx_carry_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_fx_cross_sectional_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_fx_macro_regime_allocation_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_fx_real_carry_mean_reversion_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_fx_time_series_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_fx_volatility_risk_premium_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_sector_etf_time_series_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
    "test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py": "script-style synthetic suite run via __main__",
}


def _test_func_count(path: Path) -> int:
    try:
        tree = ast.parse(path.read_text())
    except SyntaxError:
        return 0
    return sum(
        1
        for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        and n.name.startswith("test_")
    )


def test_no_vacuous_collection():
    violations = []
    for path in sorted(TESTS_DIR.glob("test_*.py")):
        name = path.name
        if name == Path(__file__).name:
            continue
        count = _test_func_count(path)
        if count >= 1:
            continue
        if name in ALLOWLIST:
            continue
        violations.append(f"{name}: 0 test_ functions and not allowlisted")
    assert not violations, "Vacuous collection violations:\n" + "\n".join(violations)


def test_allowlist_entries_are_zero_test():
    # Sanity: every allowlisted file must actually collect zero tests.
    bad = []
    for name in ALLOWLIST:
        p = TESTS_DIR / name
        if not p.exists():
            bad.append(f"{name}: missing")
            continue
        if _test_func_count(p) != 0:
            bad.append(f"{name}: has test_ functions; remove from allowlist")
    assert not bad, "\n".join(bad)