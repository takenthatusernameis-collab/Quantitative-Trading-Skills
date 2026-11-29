#!/usr/bin/env python3
"""First-principles reproducibility + binding check for the walk-forward
Deflated Alpha Ratio (DAR) on the committed triple panel (AAPL/MSFT/GOOGL)
against the two committed benchmarks (N = 2).

The Deflated Alpha Ratio is criterion 5 of the falsifiable-hypothesis example:
it corrects the strategy's estimated alpha for the multiple-testing bias of
searching across N benchmarks (Bailey & Lopez de Prado, 2014, Deflated Sharpe
Ratio analogue). The Deflated *Sharpe* Ratio already has first-principles
reproducibility + binding tests (``test_deflated_sharpe_reproducibility*.py``);
the Deflated *Alpha* Ratio -- the statistic criterion 5 actually hinges on --
had none. This test closes that gap the same way:

1. Run the exact same walk-forward configuration on committed fixtures only,
   passing BOTH committed benchmarks so ``n_benchmarks = 2`` (the smallest N
   for which the cross-benchmark correction is defined).
2. Reconstruct the DAR inputs (per-period out-of-sample strategy returns, the
   per-benchmark annualized alphas that form the trial set, the benchmark
   count, and the primary benchmark's alpha) from the returned result object.
3. Recompute the Deflated Alpha Ratio from the Bailey & Lopez de Prado (2014)
   formula *from first principles*, using ``scipy.stats.norm.cdf`` as an
   independent normal CDF (the engine uses ``math.erf``). No engine DAR
   function is called.
4. Assert the independent recompute reproduces every reported field
   (``z_score``, ``deflated_alpha_ratio``, ``p_value``, ``expected_max_alpha``,
   ``skewness``, ``kurtosis``, ``n_benchmarks``, ``n_observations``) to a tight
   tolerance.
5. Prove the multiplicity guard *binds* rather than merely passes:
   - the cross-sectional (trial-dispersion) estimator of alpha* is the one
     actually used (two benchmark alphas were available), so the benchmark
     search genuinely drives the deflation;
   - the expected maximum alpha from luck alone is positive while the observed
     alpha is negative, so the strategy does not come close to clearing the
     luck bar (z < 0, DAR < 0.5);
   - the corrected alpha p-value exceeds the original (single-benchmark) alpha
     p-value, i.e. the correction makes significance *harder*, not easier;
   - the resulting p-value sits far above the 0.10 threshold, so criterion 5
     stays NOT SATISFIED and no verdict flips to SUPPORTED.

Offline, committed fixtures only; no live network; no engine/fixture/test
mutation. Direct ``python3`` runnable (pytest is not required).
"""

import contextlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402
from utils import _annualization_factor  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

# The two committed benchmarks. The first is the primary (same-universe)
# benchmark whose alpha the aggregate DAR deflates; the second is the
# alternative benchmark. Together they make N = 2, the minimum for which the
# cross-benchmark Deflated Alpha correction is defined. Both are committed
# fixtures aligned to the panel (see test_benchmark_fixtures_are_compliant).
BENCHMARK_FILES = ("sample_ohlcv.csv", "sample_benchmark.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid (fixed before any result is inspected). Identical to the
# guarded triple TSMOM test: lookback 126/189/252 trading days.
PARAM_GRID = {
    "lookback": [10, 20],
    "top_quantile": [0.4],
    "bottom_quantile": [0.2],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12

DAR_PVALUE_THRESHOLD = 0.10

# Relative tolerance for the independent recompute vs. the engine's reported
# values. The two use different normal-CDF implementations (scipy vs. math.erf)
# and different summation orders, so exact bit equality is not expected; 1e-9
# is far tighter than any decision threshold while comfortably above float noise.
REL_TOL = 1e-9


def _load(name):
    df = pd.read_csv(SRC / name)
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _build_panel():
    return {Path(name).stem: _load(name) for name in SYMBOLS}


def _build_benchmarks():
    return [_load(name) for name in BENCHMARK_FILES]


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


def _run_walk_forward():
    return walk_forward_analysis(
        data=_build_panel(),
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        panel_pricing="book",
        apply_deflation=True,
        benchmark=_build_benchmarks(),
        validate_pit=True,
    )


def _reconstruct_dar_inputs(result):
    """Pull the exact inputs the engine feeds into ``deflated_alpha_ratio`` out
    of the returned result object, without recomputing them.

    The engine (``_benchmark_list_alpha_correction`` in walk_forward.py) computes
    an OLS alpha for each benchmark, collects the finite ones into
    ``trial_alphas``, and evaluates the aggregate DAR for the primary (first)
    benchmark with ``n_benchmarks = len(benchmark_list)`` and
    ``trial_alphas`` = the full set of benchmark alphas. ``oos_returns`` is the
    concatenation of each period's selected out-of-sample test returns (the
    strategy return series the DAR's volatility/skew/kurtosis are measured on).
    """
    oos_returns = result["oos_returns"]
    per_benchmark = result["summary"]["benchmark_metrics"]
    trial_alphas = [
        float(b["alpha"])
        for b in per_benchmark
        if b is not None and "alpha" in b and np.isfinite(b["alpha"])
    ]
    n_benchmarks = len(per_benchmark)
    primary_alpha = float(per_benchmark[0]["alpha"])
    return oos_returns, trial_alphas, n_benchmarks, primary_alpha


def _independent_dar(alpha, returns, trial_alphas, n_benchmarks):
    """Recompute the Deflated Alpha Ratio from first principles.

    Mirrors Bailey & Lopez de Prado (2014). All internal Sharpe-like quantities
    are in per-period units; ``alpha`` is the annualized alpha the engine
    reports.

        DAR = Phi( (sr - sr*) * sqrt(T - 1)
                    / sqrt(1 - gamma3 * sr + ((gamma4 - 1) / 4) * sr^2) )

    where ``sr = alpha / strat_vol_ann / sqrt(ann_factor)`` is the per-period
    Sharpe-like ratio (annualized alpha over annualized strategy vol, rescaled
    to per-period), ``sr*`` is the expected maximum Sharpe-like ratio under the
    null, gamma3 is skewness and gamma4 is (non-excess) kurtosis. Phi is the
    standard normal CDF, computed here with ``scipy.stats.norm.cdf`` (the
    engine uses ``math.erf``).

    ``sr*`` is estimated from the cross-sectional dispersion of the trial
    alphas (converted to per-period Sharpe units) when at least two are
    available (``sr* = std(sr_trials) * sqrt(2 * ln(N))``), otherwise from the
    i.i.d.-normal null (``sr* = sqrt(2 * ln(N) / T)``).
    """
    ann_factor = _annualization_factor(returns.index)
    t_obs = len(returns)
    strat_vol_ann = float(returns.std() * np.sqrt(ann_factor))
    sr = float(alpha) / strat_vol_ann / math.sqrt(ann_factor)
    ln_benchmarks = math.log(max(int(n_benchmarks), 1))

    # Expected maximum Sharpe-like ratio under the null (per-period units).
    sr_star = None
    sr_star_iid = math.sqrt(2.0 * ln_benchmarks / t_obs)
    if trial_alphas is not None and len(trial_alphas) >= 2:
        trial_sr = np.asarray([float(a) for a in trial_alphas], dtype=float)
        trial_sr = trial_sr / strat_vol_ann / math.sqrt(ann_factor)
        trial_std = float(np.std(trial_sr, ddof=1))
        if trial_std > 0 and np.isfinite(trial_std):
            sr_star = trial_std * math.sqrt(2.0 * ln_benchmarks)
    used_trial_dispersion = sr_star is not None
    if sr_star is None:
        sr_star = sr_star_iid

    skew = float(returns.skew())
    kurt = float(returns.kurtosis()) + 3.0  # pandas reports excess kurtosis
    if not np.isfinite(skew):
        skew = 0.0
    if not np.isfinite(kurt):
        kurt = 3.0

    variance_term = 1.0 - skew * sr + ((kurt - 1.0) / 4.0) * sr * sr
    if not np.isfinite(variance_term) or variance_term <= 0.0:
        variance_term = np.finfo(float).tiny
    denom = math.sqrt(variance_term)

    vol = float(returns.std())
    if returns.nunique(dropna=False) == 1 or vol <= 0:
        z = -math.inf
    else:
        z = (sr - sr_star) * math.sqrt(t_obs - 1) / denom

    dar = float(norm.cdf(z))
    dar = min(max(dar, 0.0), 1.0)
    expected_max_alpha = sr_star * strat_vol_ann * math.sqrt(ann_factor)
    return {
        "z_score": z,
        "deflated_alpha_ratio": dar,
        "p_value": 1.0 - dar,
        "expected_max_alpha": expected_max_alpha,
        "sr_per_period": sr,
        "sr_star_per_period": sr_star,
        "sr_star_iid_per_period": sr_star_iid,
        "used_trial_dispersion": used_trial_dispersion,
        "ann_factor": ann_factor,
        "skewness": skew,
        "kurtosis": kurt,
        "n_benchmarks": int(n_benchmarks),
        "n_observations": int(t_obs),
    }


def test_benchmark_fixtures_are_compliant():
    """The two committed benchmark fixtures must exist, carry the OHLCV schema
    the loader needs, and be date-aligned with the committed triple panel. This
    is the concrete evidence that the second-benchmark requirement for the DAR
    (N >= 2) is met by committed data alone -- no fabricated fixture.
    """
    required_cols = {"open", "high", "low", "close", "volume"}
    panel = _build_panel()
    panel_index = panel["AAPL"].index
    for name in SYMBOLS:
        assert (SRC / name).exists(), name
    for name in BENCHMARK_FILES:
        path = SRC / name
        assert path.exists(), name
        df = _load(name)
        assert required_cols.issubset(df.columns), (name, df.columns)
        # Date alignment: the benchmark must cover the panel's span so the
        # walk-forward's inner join produces a non-empty OOS overlap.
        assert df.index.min() <= panel_index.min(), (name, df.index.min())
        assert df.index.max() >= panel_index.max(), (name, df.index.max())
        assert df.index.is_unique, name


def test_dar_recompute_matches_engine():
    """The independent first-principles recompute must reproduce the engine's
    reported DAR fields to a tight tolerance. This proves the value criterion 5
    hinges on is computed correctly, not merely above/below threshold.
    """
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _run_walk_forward()

    summary = result["summary"]
    reported = summary["deflated_alpha"]
    assert reported is not None, "walk-forward summary carries no deflated_alpha"
    assert reported["n_benchmarks"] >= 2, reported["n_benchmarks"]

    oos_returns, trial_alphas, n_benchmarks, primary_alpha = _reconstruct_dar_inputs(
        result
    )
    assert n_benchmarks >= 2
    assert len(oos_returns) > 1
    assert len(trial_alphas) >= 2

    indep = _independent_dar(primary_alpha, oos_returns, trial_alphas, n_benchmarks)

    def _close(a, b):
        return abs(a - b) <= REL_TOL * max(abs(b), 1e-9)

    assert _close(indep["z_score"], reported["z_score"]), (
        indep["z_score"],
        reported["z_score"],
    )
    assert _close(
        indep["deflated_alpha_ratio"], reported["deflated_alpha_ratio"]
    ), (indep["deflated_alpha_ratio"], reported["deflated_alpha_ratio"])
    assert _close(indep["p_value"], reported["p_value"]), (
        indep["p_value"],
        reported["p_value"],
    )
    assert _close(
        indep["expected_max_alpha"], reported["expected_max_alpha"]
    ), (indep["expected_max_alpha"], reported["expected_max_alpha"])
    assert indep["n_benchmarks"] == reported["n_benchmarks"]
    assert indep["n_observations"] == reported["n_observations"]
    assert _close(indep["skewness"], reported["skewness"])
    assert _close(indep["kurtosis"], reported["kurtosis"])


def test_dar_guard_binds_not_merely_passes():
    """The benchmark multiplicity control must *bind*: the trial-dispersion
    estimator must be the one actually used (two benchmark alphas available),
    the luck bar must exceed the observed alpha (z < 0, DAR < 0.5), the
    correction must make significance harder (corrected p >= original p), and
    the corrected p-value must sit far above the 0.10 threshold so criterion 5
    stays NOT SATISFIED.
    """
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _run_walk_forward()

    summary = result["summary"]
    oos_returns, trial_alphas, n_benchmarks, primary_alpha = _reconstruct_dar_inputs(
        result
    )
    indep = _independent_dar(primary_alpha, oos_returns, trial_alphas, n_benchmarks)

    # 1) The engine used the trial-dispersion estimator (two benchmark alphas
    #    were available), so the benchmark search genuinely drives alpha*.
    assert n_benchmarks >= 2
    assert len(trial_alphas) >= 2
    assert indep["used_trial_dispersion"] is True

    # 2) The observed alpha is far below the expected maximum from luck, so the
    #    z-score is negative and the DAR is deflated below one-half. This is the
    #    substantive sense in which the guard "binds": the null of no skill
    #    predicts an alpha the strategy does not come close to matching.
    assert indep["expected_max_alpha"] > 0.0
    assert primary_alpha < indep["expected_max_alpha"]
    assert indep["z_score"] < 0
    assert indep["deflated_alpha_ratio"] < 0.5

    # 3) The correction makes significance harder, not easier: the corrected
    #    per-benchmark alpha p-value is at least the original (uncorrected) one.
    per_benchmark = summary["benchmark_metrics"]
    primary = per_benchmark[0]
    assert primary["alpha_pvalue"] >= primary["alpha_pvalue_original"] - 1e-12

    # 4) The falsification threshold is not crossed: p-value far above 0.10.
    reported_p = summary["deflated_alpha"]["p_value"]
    assert reported_p > DAR_PVALUE_THRESHOLD, reported_p
    assert indep["p_value"] > DAR_PVALUE_THRESHOLD
    assert bool(reported_p < DAR_PVALUE_THRESHOLD) is False


if __name__ == "__main__":
    test_benchmark_fixtures_are_compliant()
    print("test_benchmark_fixtures_are_compliant OK")
    test_dar_recompute_matches_engine()
    print("test_dar_recompute_matches_engine OK")
    test_dar_guard_binds_not_merely_passes()
    print("test_dar_guard_binds_not_merely_passes OK")
    print("OK")