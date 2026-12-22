#!/usr/bin/env python3
"""Guards for the §8.4 per-combo extension on ``parameter_optimization``.

The measurement is in-sample selection only: ``parameter_optimization`` prices
every grid combination on the full sample and has no pooled OOS record (its
``n_splits`` argument is documented but unused). This module therefore pins a
separate, opt-in report keyed by combination params, labelled
``in_sample_parameter_selection`` and explicitly not out-of-sample evidence.
It does not change the ranking, selected parameters, or any existing result
key. Offline, committed fixtures only; no live network, no held-out data.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILLS_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from regime_detection import (  # noqa: E402
    RegimeConfig,
    detect_trend_regime,
    regime_conditioned_falsification,
)
import walk_forward  # noqa: E402
from walk_forward import (  # noqa: E402
    _calculate_strategy_returns,
    _make_strategy_factory,
    parameter_optimization,
)

WALK_FORWARD_CLI = SCRIPTS_DIR / "walk_forward.py"
SAMPLE_DATA = SKILLS_DIR / "assets" / "example_data" / "sample_ohlcv.csv"

# Same costs as parameter_optimization's defaults; the CLI uses the same
# defaults, so the independent recomputation matches the measured run.
COSTS = dict(
    commission=0.0002,
    slippage=0.0001,
    impact_coefficient=0.0,
    adv_window=20,
    borrow_cost=0.0,
    funding_cost=0.0,
    latency=0,
    fill_rate=1.0,
    initial_capital=100000,
)

MEANINGFUL_GRID = {"fast_period": [5, 10], "slow_period": [20, 30]}


def _make_trendy(periods=900, seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-01", periods=periods, freq="B")
    rets = np.concatenate([
        np.full(300, 0.002), np.full(300, -0.002), np.full(300, 0.0),
    ]) + rng.normal(0, 0.005, periods)
    close = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(periods, 1_000_000),
        },
        index=dates,
    )


def _key(params):
    return json.dumps(params, sort_keys=True, default=str)


def _series(data, benchmark=None):
    """Return (strategy data, benchmark, regime series) for the measurement."""
    bench = data if benchmark is None else benchmark
    cfg = RegimeConfig()
    regimes = detect_trend_regime(
        data["close"],
        cfg.trend_ma_short,
        cfg.trend_ma_long,
        cfg.trend_threshold,
    )
    bench_returns = bench["close"].pct_change()
    return data, bench, bench_returns, regimes


def _recompute_entry(data, params, bench_returns, regimes):
    """Independently recompute one combination's RCF from its parameters."""
    factory = _make_strategy_factory("sma_crossover")
    returns = _calculate_strategy_returns(
        data,
        factory(params).generate_signals(data),
        **COSTS,
    )
    return regime_conditioned_falsification(
        returns, bench_returns, regimes
    )


def _assert_entry_matches(entry, recomputed):
    stored = entry["regime_conditioned_falsification"]
    assert stored is not None, f"expected a RCF record, got error={entry['error']}"
    assert entry["error"] is None
    assert stored["verdict"] == recomputed["verdict"]
    assert stored["n_regimes_won"] == recomputed["n_regimes_won"]
    assert stored["n_regimes_evaluated"] == recomputed["n_regimes_evaluated"]
    assert set(stored["regimes"]) == set(recomputed["regimes"])
    for regime, detail in recomputed["regimes"].items():
        got = stored["regimes"][regime]
        assert got["strategy"]["sharpe_ratio"] == detail["strategy"]["sharpe_ratio"]
        assert got["benchmark"]["sharpe_ratio"] == detail["benchmark"]["sharpe_ratio"]
        assert got["strategy"]["n_observations"] == detail["strategy"]["n_observations"]
        assert got["benchmark"]["n_observations"] == detail["benchmark"]["n_observations"]
        assert got["strategy_beats_benchmark_sharpe"] == (
            detail["strategy_beats_benchmark_sharpe"]
        )


def test_parameter_optimization_default_parity_and_per_combo_record():
    data = _make_trendy()
    factory = _make_strategy_factory("sma_crossover")
    grid = MEANINGFUL_GRID

    baseline = parameter_optimization(
        data=data,
        strategy_factory=factory,
        param_grid=grid,
        benchmark=data,
        **COSTS,
    )
    report = {}
    with_report = parameter_optimization(
        data=data,
        strategy_factory=factory,
        param_grid=grid,
        benchmark=data,
        regime_conditioned_falsification_report=report,
        **COSTS,
    )

    # Default parity: the measurement changes no ranking value or key.
    assert baseline == with_report
    for row in baseline:
        assert "regime_conditioned_falsification" not in row

    assert report["scope"] == "in_sample_parameter_selection"
    assert "not out-of-sample evidence" in report["message"]
    assert report["n_combinations"] == len(baseline)
    assert report["top_params"] == baseline[0]["params"]
    assert report["top_sharpe_ratio"] == baseline[0]["sharpe_ratio"]
    assert set(report["combinations"]) == {_key(r["params"]) for r in baseline}

    _, bench, bench_returns, regimes = _series(data)
    for row in baseline:
        entry = report["combinations"][_key(row["params"])]
        assert entry["params"] == row["params"]
        _assert_entry_matches(entry, _recompute_entry(data, row["params"], bench_returns, regimes))

    top_key = _key(baseline[0]["params"])
    assert report["top_regime_conditioned_falsification"] == (
        report["combinations"][top_key]["regime_conditioned_falsification"]
    )


def test_per_combo_rcf_recomputes_for_every_evaluated_combination():
    data = _make_trendy()
    factory = _make_strategy_factory("sma_crossover")
    report = {}
    results = parameter_optimization(
        data=data,
        strategy_factory=factory,
        param_grid=MEANINGFUL_GRID,
        benchmark=data,
        regime_conditioned_falsification_report=report,
        **COSTS,
    )
    assert len(results) == len(report["combinations"]) == 4
    _, bench, bench_returns, regimes = _series(data)
    for row in results:
        entry = report["combinations"][_key(row["params"])]
        _assert_entry_matches(entry, _recompute_entry(data, row["params"], bench_returns, regimes))


def test_optimize_cli_opt_in_artifact_and_default_parity():
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    grid_json = json.dumps(MEANINGFUL_GRID)
    common = [
        sys.executable,
        str(WALK_FORWARD_CLI),
        "optimize",
        "--data",
        str(SAMPLE_DATA),
        "--benchmark",
        str(SAMPLE_DATA),
        "--strategy",
        "sma_crossover",
        "--param-grid",
        grid_json,
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        default_out = tmpdir / "default"
        rcf_out = tmpdir / "rcf"

        default = subprocess.run(
            common + ["--output", str(default_out)],
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert default.returncode == 0, default.stderr[-2000:]
        rcf = subprocess.run(
            common + ["--output", str(rcf_out), "--regime-conditioned-falsification"],
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert rcf.returncode == 0, rcf.stderr[-2000:]

        default_ranking = json.loads((default_out / "parameter_optimization.json").read_text())
        rcf_ranking = json.loads((rcf_out / "parameter_optimization.json").read_text())
        assert isinstance(default_ranking, list) and default_ranking
        # Default artifact set has no new record; opt-in adds only that file.
        assert not (default_out / "parameter_optimization_regime_conditioned_falsification.json").exists()
        assert (rcf_out / "parameter_optimization_regime_conditioned_falsification.json").is_file()

        # The ranking itself is unchanged and remains a plain list.
        assert default_ranking == rcf_ranking
        for row in rcf_ranking:
            assert "regime_conditioned_falsification" not in row

        record = json.loads(
            (rcf_out / "parameter_optimization_regime_conditioned_falsification.json").read_text()
        )
        assert record["scope"] == "in_sample_parameter_selection"
        assert "not out-of-sample evidence" in record["message"]
        assert record["n_combinations"] == len(rcf_ranking)
        assert set(record["combinations"]) == {_key(r["params"]) for r in rcf_ranking}

        data = pd.read_csv(SAMPLE_DATA, parse_dates=["date"]).set_index("date")
        _, bench, bench_returns, regimes = _series(data)
        for row in rcf_ranking:
            entry = record["combinations"][_key(row["params"])]
            assert entry["params"] == row["params"]
            _assert_entry_matches(entry, _recompute_entry(data, row["params"], bench_returns, regimes))


def test_optimize_cli_without_benchmark_records_explicit_unavailable_state():
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    grid_json = json.dumps(MEANINGFUL_GRID)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        default_out = tmpdir / "default"
        rcf_out = tmpdir / "rcf"
        common = [
            sys.executable,
            str(WALK_FORWARD_CLI),
            "optimize",
            "--data",
            str(SAMPLE_DATA),
            "--strategy",
            "sma_crossover",
            "--param-grid",
            grid_json,
        ]
        default = subprocess.run(
            common + ["--output", str(default_out)],
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert default.returncode == 0, default.stderr[-2000:]
        rcf = subprocess.run(
            common + ["--output", str(rcf_out), "--regime-conditioned-falsification"],
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert rcf.returncode == 0, rcf.stderr[-2000:]

        default_ranking = json.loads((default_out / "parameter_optimization.json").read_text())
        record = json.loads(
            (rcf_out / "parameter_optimization_regime_conditioned_falsification.json").read_text()
        )
        assert default_ranking == json.loads((rcf_out / "parameter_optimization.json").read_text())
        assert len(record["combinations"]) == len(default_ranking)
        for entry in record["combinations"].values():
            assert entry["regime_conditioned_falsification"] is None
            assert "no first-benchmark return series available" in (entry["error"] or "")


if __name__ == "__main__":
    test_parameter_optimization_default_parity_and_per_combo_record()
    print("PASS  test_parameter_optimization_default_parity_and_per_combo_record")
    test_per_combo_rcf_recomputes_for_every_evaluated_combination()
    print("PASS  test_per_combo_rcf_recomputes_for_every_evaluated_combination")
    test_optimize_cli_opt_in_artifact_and_default_parity()
    print("PASS  test_optimize_cli_opt_in_artifact_and_default_parity")
    test_optimize_cli_without_benchmark_records_explicit_unavailable_state()
    print("PASS  test_optimize_cli_without_benchmark_records_explicit_unavailable_state")
    print("OK")