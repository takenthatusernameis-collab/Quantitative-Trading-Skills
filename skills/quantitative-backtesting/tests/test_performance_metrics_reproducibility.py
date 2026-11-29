#!/usr/bin/env python3
"""First-principles reproducibility for the core ``performance.calculate_metrics``
return and risk metrics.

``tests/test_performance.py`` exercises the engine's own behaviour (total
return, annualization, trade analytics, benchmark alpha) but never
independently recomputes the core risk/return statistics. A regression that
flipped a sign, switched a percentile convention, used population instead of
sample standard deviation, or reported raw instead of excess kurtosis would
leave every existing test green. This file closes that gap the same way the
Deflated Sharpe / Deflated Alpha reproducibility tests do: it builds one
deterministic, non-degenerate return series, recomputes every metric from first
principles with numpy/scipy (an independent code path -- no engine formula
helper is called), and asserts ``calculate_metrics`` reproduces each value to a
tight tolerance.

Metrics pinned here (all documented in ``references/metrics_definitions.md``):
``total_return``, ``annualized_return``, ``annualized_volatility``,
``sharpe_ratio``, ``sortino_ratio``, ``calmar_ratio``, ``max_drawdown``,
``avg_drawdown``, ``var_95``, ``cvar_95``, ``var_99``, ``cvar_99``,
``skewness``, ``kurtosis``, ``tail_ratio`` and ``omega_ratio``.

Non-vacuity is asserted explicitly (the series has both signs, a real
drawdown, and the metrics take distinct finite values), so a degenerate input
cannot make the comparisons pass trivially.

Known deviation (documented, not silently endorsed): the engine's
``omega_ratio`` adds 1 to the gain sum -- ``(1 + sum(gains)) / |sum(losses)|``
(``performance.py:634``) -- while the documented textbook formula is
``sum(gains) / |sum(losses)|`` (``metrics_definitions.md:137``). The two differ
materially for realistic samples. ``test_omega_ratio_deviation_from_documented``
characterizes the current behaviour and will fail (forcing a deliberate
code + doc + example-artifact update) if the formula is ever corrected.

Offline, committed fixtures only; no network. Direct ``python3`` runnable
(pytest is not required).
"""

import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kurtosis as _sp_kurtosis
from scipy.stats import skew as _sp_skew

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from performance import RISK_FREE_RATE, calculate_metrics  # noqa: E402
from utils import _annualization_factor  # noqa: E402

# Relative tolerance for the independent recompute vs. the engine. Both use
# IEEE-754 doubles and the same sample (ddof=1) conventions; the only
# difference is summation order, so agreement is expected to ~1e-12. 1e-9 is
# far tighter than any decision threshold while comfortably above float noise.
REL_TOL = 1e-9

SEED = 12345
N = 504


def _make_returns() -> pd.Series:
    """A deterministic, non-degenerate daily return series.

    Mixed signs (so every gain/loss split is non-empty), a sustained injected
    drawdown (so ``max_drawdown < 0``, ``avg_drawdown`` is defined and the
    Calmar ratio is finite), and enough observations for the sample skew /
    excess-kurtosis corrections to be well defined.
    """
    rng = np.random.default_rng(SEED)
    r = rng.normal(0.0005, 0.01, N)
    # Inject a sustained drawdown so the drawdown branch is exercised.
    r[100:140] -= 0.004
    idx = pd.bdate_range("2020-01-02", periods=N)
    return pd.Series(r, index=idx)


def _equity_curve(returns: pd.Series, initial: float = 100000.0) -> pd.Series:
    return initial * (1.0 + returns).cumprod()


def _independent_metrics(returns: pd.Series, equity: pd.Series):
    """Recompute every pinned metric from first principles.

    numpy/scipy only; the engine's ``calculate_metrics`` is never called here.
    ``_annualization_factor`` is reused (it is the frequency-inference helper,
    separately pinned by ``test_performance.test_annualization_factors``), not a
    metric formula under test.
    """
    r = returns.to_numpy(dtype=float)
    eq = equity.to_numpy(dtype=float)
    ann = _annualization_factor(returns.index)

    total_return = float(np.prod(1.0 + r) - 1.0)
    annualized_return = float((1.0 + total_return) ** (ann / len(r)) - 1.0)
    ann_vol = float(np.std(r, ddof=1) * np.sqrt(ann))

    excess = r - RISK_FREE_RATE / ann
    sharpe = float(np.mean(excess) / np.std(excess, ddof=1) * np.sqrt(ann))

    downside = excess[excess < 0]
    downside_std = float(np.std(downside, ddof=1))
    sortino = float(np.mean(excess) / downside_std * np.sqrt(ann))

    cummax = np.maximum.accumulate(eq)
    drawdown = (eq - cummax) / cummax
    max_dd = float(drawdown.min())
    avg_dd = float(drawdown[drawdown < 0].mean())
    calmar = float(abs(annualized_return / max_dd))

    var_95 = float(np.quantile(r, 0.05))
    cvar_95 = float(r[r <= var_95].mean())
    var_99 = float(np.quantile(r, 0.01))
    cvar_99 = float(r[r <= var_99].mean())

    skew = float(_sp_skew(r, bias=False))
    kurt = float(_sp_kurtosis(r, fisher=True, bias=False))

    tail_ratio = float(np.quantile(r, 0.9) / abs(np.quantile(r, 0.1)))

    gains = float(r[r > 0].sum())
    losses = float(abs(r[r < 0].sum()))
    omega_engine = float((1.0 + gains) / losses)
    omega_documented = float(gains / losses)

    return {
        "total_return": total_return,
        "annualized_return": annualized_return,
        "annualized_volatility": ann_vol,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "calmar_ratio": calmar,
        "max_drawdown": max_dd,
        "avg_drawdown": avg_dd,
        "var_95": var_95,
        "cvar_95": cvar_95,
        "var_99": var_99,
        "cvar_99": cvar_99,
        "skewness": skew,
        "kurtosis": kurt,
        "tail_ratio": tail_ratio,
        "omega_ratio": omega_engine,
        "omega_ratio_documented": omega_documented,
    }


def _run_engine(returns: pd.Series, equity: pd.Series):
    return calculate_metrics(
        {"returns": returns, "equity_curve": equity},
        risk_free_rate=RISK_FREE_RATE,
    )


def _close(a: float, b: float) -> bool:
    return abs(a - b) <= REL_TOL * max(abs(b), 1e-9)


def test_core_metrics_recompute_from_first_principles():
    """Every pinned metric the engine reports must equal an independent
    first-principles recompute to ``REL_TOL``. This is the regression guard:
    a sign flip, a wrong percentile, a population-vs-sample std switch, or a
    raw-vs-excess kurtosis change would break at least one comparison.
    """
    returns = _make_returns()
    equity = _equity_curve(returns)
    indep = _independent_metrics(returns, equity)
    got = _run_engine(returns, equity)

    for key in (
        "total_return",
        "annualized_return",
        "annualized_volatility",
        "sharpe_ratio",
        "sortino_ratio",
        "calmar_ratio",
        "max_drawdown",
        "avg_drawdown",
        "var_95",
        "cvar_95",
        "var_99",
        "cvar_99",
        "skewness",
        "kurtosis",
        "tail_ratio",
        "omega_ratio",
    ):
        assert key in got, f"engine omitted metric {key!r}"
        assert _close(got[key], indep[key]), (
            f"{key}: engine {got[key]!r} != independent {indep[key]!r}"
        )


def test_metrics_are_non_vacuous():
    """Guard against a degenerate fixture making the comparisons trivial.

    The series must have both signs, a real (negative) max drawdown, and the
    metrics must take distinct, finite values -- otherwise ``_close`` could
    pass on ``0 == 0`` or ``inf`` coincidences.
    """
    returns = _make_returns()
    equity = _equity_curve(returns)
    indep = _independent_metrics(returns, equity)
    got = _run_engine(returns, equity)

    r = returns.to_numpy()
    assert (r > 0).any() and (r < 0).any(), "fixture must have both signs"
    assert indep["max_drawdown"] < 0.0, "fixture must produce a real drawdown"
    assert got["max_drawdown"] < 0.0

    for key in (
        "total_return",
        "annualized_return",
        "annualized_volatility",
        "sharpe_ratio",
        "sortino_ratio",
        "calmar_ratio",
        "max_drawdown",
        "avg_drawdown",
        "var_95",
        "cvar_95",
        "var_99",
        "cvar_99",
        "skewness",
        "kurtosis",
        "tail_ratio",
        "omega_ratio",
    ):
        assert np.isfinite(got[key]), f"{key} is not finite: {got[key]!r}"

    # The metrics must not all collapse to the same value (a vacuous fixture).
    distinct = {round(got[k], 6) for k in ("sharpe_ratio", "sortino_ratio", "calmar_ratio", "omega_ratio")}
    assert len(distinct) >= 3, f"metrics are degenerate/not distinct: {distinct}"


def test_omega_ratio_deviation_from_documented():
    """Characterization test: the engine's ``omega_ratio`` adds 1 to the gain
    sum, deviating from the documented textbook formula.

    ``metrics_definitions.md:137`` documents
    ``omega = sum(r_t[r_t > 0]) / abs(sum(r_t[r_t < 0]))`` but
    ``performance.py:634`` computes ``(1 + sum(gains)) / abs(sum(losses))``.
    This test pins the *current* behaviour and asserts it differs from the
    documented value, so the deviation is explicit rather than hidden. If the
    formula is ever corrected to the documented one, this test fails and forces
    a deliberate update to the code comment, the doc note and the committed
    example artifacts (``examples/example_reproducible_output``,
    ``results/``) that currently carry the inflated value.
    """
    returns = _make_returns()
    equity = _equity_curve(returns)
    indep = _independent_metrics(returns, equity)
    got = _run_engine(returns, equity)

    assert _close(got["omega_ratio"], indep["omega_ratio"]), (
        got["omega_ratio"],
        indep["omega_ratio"],
    )
    # The engine value must NOT equal the documented formula (they differ by the
    # additive 1 in the numerator); if they ever coincide the deviation note is
    # stale and this assertion is the signal to update it.
    assert not _close(got["omega_ratio"], indep["omega_ratio_documented"]), (
        "omega_ratio now matches the documented formula -- update the "
        "deviation note in this file, metrics_definitions.md and the committed "
        f"example artifacts (engine={got['omega_ratio']!r}, "
        f"documented={indep['omega_ratio_documented']!r})"
    )


def test_main_registers_every_module_level_test():
    """main() must register every module-level ``test_*`` function.

    Structural guard so a test defined but never added to ``TEST_REGISTRY``
    (dead code that can never fail) is caught. No test is executed here.
    """
    import inspect

    module_tests = {
        obj
        for name, obj in list(globals().items())
        if name.startswith("test_")
        and inspect.isfunction(obj)
        and obj.__module__ == __name__
    }
    registered = {fn for _, fn in TEST_REGISTRY}

    missing = module_tests - registered
    assert not missing, (
        "test functions defined but not registered in TEST_REGISTRY: "
        f"{sorted(f.__name__ for f in missing)}"
    )
    phantom = registered - module_tests
    assert not phantom, (
        "entries in TEST_REGISTRY that are not module-level test_* functions: "
        f"{sorted(f.__name__ for f in phantom)}"
    )
    labels = [name for name, _ in TEST_REGISTRY]
    assert len(labels) == len(set(labels)), (
        f"TEST_REGISTRY has duplicate labels: "
        f"{[l for l in labels if labels.count(l) > 1]}"
    )


TEST_REGISTRY = [
    ("core_metrics_recompute_from_first_principles", test_core_metrics_recompute_from_first_principles),
    ("metrics_are_non_vacuous", test_metrics_are_non_vacuous),
    ("omega_ratio_deviation_from_documented", test_omega_ratio_deviation_from_documented),
    ("main_registers_every_module_level_test", test_main_registers_every_module_level_test),
]


def main() -> int:
    tests = TEST_REGISTRY

    failures = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()

    print(f"\n{len(tests) - failures}/{len(tests)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())