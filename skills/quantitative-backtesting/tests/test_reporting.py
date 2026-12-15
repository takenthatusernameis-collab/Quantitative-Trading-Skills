#!/usr/bin/env python3
"""
Tests for report generation functionality in performance module.
"""

import json
import os
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

# Add scripts directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from performance import generate_report
from reporting import generate_tear_sheet, generate_parameter_heatmap

try:
    import matplotlib
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


class TestReporting(unittest.TestCase):
    def test_generate_report_creates_files_with_metrics(self):
        """Test that generate_report creates output directory and writes both files."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {
                "total_return": 0.1,
                "annualized_return": 0.15,
                "sharpe_ratio": 1.2,
                "total_trades": 2,
                "winning_trades": 1,
                "losing_trades": 1,
                "win_rate": 0.5,
            }
            generate_report(metrics, tmpdir, symbol="SPY", strategy_name="SMA")

            # Check files were created
            metrics_path = os.path.join(tmpdir, "metrics.json")
            report_path = os.path.join(tmpdir, "report.txt")
            self.assertTrue(os.path.exists(metrics_path))
            self.assertTrue(os.path.exists(report_path))

            # Check metrics.json contains the passed metrics
            import json
            with open(metrics_path, "r") as f:
                loaded_metrics = json.load(f)
            self.assertEqual(loaded_metrics["total_return"], 0.1)
            self.assertEqual(loaded_metrics["sharpe_ratio"], 1.2)
            self.assertEqual(loaded_metrics["total_trades"], 2)

    def test_generate_report_contains_expected_headers(self):
        """Test that report.txt contains expected section headers."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {"total_return": 0.05, "sharpe_ratio": 0.8}
            generate_report(metrics, tmpdir, symbol="AAPL", strategy_name="MACD")

            report_path = os.path.join(tmpdir, "report.txt")
            with open(report_path, "r") as f:
                content = f.read()

            self.assertIn("BACKTEST PERFORMANCE REPORT", content)
            self.assertIn("Return Metrics", content)

    def test_generate_report_includes_trade_analytics_when_trades_present(self):
        """Test that report includes Trade-Level Analytics when total_trades present."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {
                "total_return": 0.2,
                "total_trades": 10,
                "winning_trades": 6,
                "losing_trades": 4,
                "win_rate": 0.6,
            }
            generate_report(metrics, tmpdir, symbol="TSLA", strategy_name="RSI")

            report_path = os.path.join(tmpdir, "report.txt")
            with open(report_path, "r") as f:
                content = f.read()

            self.assertIn("BACKTEST PERFORMANCE REPORT", content)
            self.assertIn("Return Metrics", content)
            self.assertIn("Trade-Level Analytics", content)

    def test_generate_report_surfaces_end_of_sample_closes(self):
        """When `trades_closed_at_end` is present, the report surfaces it.

        Regression: the extractor flags a trade `closed_at_end` when its
        exit was forced by the end of the sample rather than by a signal,
        but no consumer previously exposed the flag, so a backtest whose
        ledger is end-of-sample artifact reported nothing about it.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {
                "total_return": 0.1,
                "total_trades": 4,
                "trades_closed_at_end": 1,
                "pct_trades_closed_at_end": 0.25,
            }
            generate_report(metrics, tmpdir, symbol="SPY", strategy_name="Mom")

            report_path = os.path.join(tmpdir, "report.txt")
            with open(report_path, "r") as f:
                content = f.read()

            self.assertIn("End-of-Sample Closes", content)
            self.assertIn("Trades Closed at End", content)
            self.assertIn("% of Trades Closed at End", content)

    def test_generate_report_omits_end_of_sample_section_when_absent(self):
        """Without `trades_closed_at_end`, the section is omitted entirely."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {
                "total_return": 0.1,
                "total_trades": 4,
            }
            generate_report(metrics, tmpdir, symbol="SPY", strategy_name="Mom")

            report_path = os.path.join(tmpdir, "report.txt")
            with open(report_path, "r") as f:
                content = f.read()

            self.assertNotIn("End-of-Sample Closes", content)

    def test_generate_report_surfaces_deflated_sharpe(self):
        """When `deflated_sharpe` is present, the report surfaces it."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {
                "total_return": 0.1,
                "sharpe_ratio": 0.8,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.42,
                    "p_value": 0.58,
                    "expected_max_sharpe": 1.5,
                    "z_score": -0.3,
                    "n_trials": 50,
                    "n_observations": 252,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
            }
            generate_report(metrics, tmpdir, symbol="SPY", strategy_name="SMA")

            report_path = os.path.join(tmpdir, "report.txt")
            with open(report_path, "r") as f:
                content = f.read()

            self.assertIn("Multiple-Testing Correction", content)
            self.assertIn("Deflated Sharpe Ratio", content)
            self.assertIn("P-Value", content)
            self.assertIn("Expected Max Sharpe", content)
            self.assertIn("Z-Score", content)
            self.assertIn("Number of Trials", content)
            self.assertIn("Observations", content)
            self.assertIn("50", content)
            self.assertIn("252", content)

    def test_generate_report_omits_deflated_sharpe_section_when_absent(self):
        """Without `deflated_sharpe`, the section is omitted entirely."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {"total_return": 0.1, "sharpe_ratio": 0.8}
            generate_report(metrics, tmpdir, symbol="SPY", strategy_name="SMA")

            report_path = os.path.join(tmpdir, "report.txt")
            with open(report_path, "r") as f:
                content = f.read()

            self.assertNotIn("Multiple-Testing Correction", content)

    def test_generate_report_handles_empty_metrics_dict(self):
        """Test that passing an empty metrics dict does not crash."""
        with tempfile.TemporaryDirectory() as tmpdir:
            metrics = {}
            # Should not raise exception
            generate_report(metrics, tmpdir, symbol="ES", strategy_name="Breakout")

            metrics_path = os.path.join(tmpdir, "metrics.json")
            report_path = os.path.join(tmpdir, "report.txt")
            self.assertTrue(os.path.exists(metrics_path))
            self.assertTrue(os.path.exists(report_path))

    def test_generate_report_creates_directory_if_not_exists(self):
        """Test that generate_report creates output directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_dir = os.path.join(tmpdir, "subdir", "nested")
            metrics = {"total_return": 0.1}
            generate_report(metrics, nested_dir, symbol="QQQ", strategy_name="Momentum")

            self.assertTrue(os.path.exists(nested_dir))
            self.assertTrue(os.path.exists(os.path.join(nested_dir, "metrics.json")))
            self.assertTrue(os.path.exists(os.path.join(nested_dir, "report.txt")))


class TestTearSheet(unittest.TestCase):
    """Smoke tests for generate_tear_sheet (matplotlib optional)."""

    def _make_results(self, periods: int = 60, seed: int = 7) -> dict:
        rng = np.random.default_rng(seed)
        dates = pd.date_range("2020-01-01", periods=periods, freq="B")
        returns = pd.Series(rng.normal(0.0005, 0.015, periods), index=dates)
        equity = (1 + returns).cumprod() * 100000
        return {
            "equity_curve": equity,
            "returns": returns,
            "config": {"initial_capital": 100000},
        }

    def _make_walk_forward_results(self, include_dsr: bool = False) -> dict:
        summary = {
            "n_periods": 2,
            "total_oos_return": 0.10,
            "oos_sharpe": 0.85,
            "oos_volatility": 0.15,
            "win_rate_periods": 0.60,
            "avg_period_return": 0.02,
        }
        if include_dsr:
            summary["deflated_sharpe"] = {
                "deflated_sharpe_ratio": 0.42,
                "p_value": 0.58,
                "expected_max_sharpe": 1.5,
                "z_score": -0.3,
                "n_trials": 20,
                "n_observations": 50,
                "skewness": 0.1,
                "kurtosis": 3.0,
            }
        return {
            "periods": [
                {"best_params": {"period": 10, "exit_period": 5}, "best_sharpe": 1.2},
                {"best_params": {"period": 20, "exit_period": 10}, "best_sharpe": 0.85},
            ],
            "best_params_per_period": [
                {"period": 10, "exit_period": 5},
                {"period": 20, "exit_period": 10},
            ],
            "oos_returns": pd.Series(
                [0.01, 0.02, -0.01, 0.03, -0.005],
                index=pd.date_range("2020-01-01", periods=5, freq="B"),
            ),
            "summary": summary,
        }

    def _make_cpcv_results(self, include_dsr: bool = False) -> dict:
        summary = {
            "n_folds": 3,
            "total_oos_return": 0.08,
            "oos_sharpe": 0.72,
            "overfitting_risk": "low",
            "avg_param_stability": 0.67,
        }
        if include_dsr:
            summary["deflated_sharpe"] = {
                "deflated_sharpe_ratio": 0.38,
                "p_value": 0.62,
                "expected_max_sharpe": 1.4,
                "n_trials": 15,
                "n_observations": 45,
                "skewness": 0.05,
                "kurtosis": 3.1,
                "z_score": -0.5,
            }
        return {
            "folds": [
                {"fold": 0, "best_params": {"period": 10}, "best_sharpe": 1.1},
                {"fold": 1, "best_params": {"period": 10}, "best_sharpe": 0.95},
                {"fold": 2, "best_params": {"period": 20}, "best_sharpe": 0.88},
            ],
            "best_params_per_fold": [
                {"period": 10}, {"period": 10}, {"period": 20}
            ],
            "oos_returns": pd.Series(
                [0.01, 0.02, -0.01, 0.03, -0.005],
                index=pd.date_range("2020-01-01", periods=5, freq="B"),
            ),
            "summary": summary,
            "param_stability": {
                "period": {
                    "unique_values": 2,
                    "most_common": 10,
                    "stability_ratio": 0.67,
                },
            },
        }

    def _make_monte_carlo_results(self) -> dict:
        dates = pd.date_range("2020-01-01", periods=5, freq="B")
        return {
            "simulated_equity_curves": [
                pd.Series([1.0, 1.02, 0.99, 1.05, 1.03], index=dates),
                pd.Series([1.0, 0.98, 1.01, 1.02, 0.99], index=dates),
                pd.Series([1.0, 1.05, 1.03, 1.07, 1.06], index=dates),
            ],
            "metric_distributions": {"sharpe_ratio": np.array([0.8, 0.9, 1.0])},
            "confidence_intervals": {
                "sharpe_ratio": {
                    0.90: (0.5, 1.2),
                    0.95: (0.3, 1.5),
                    0.99: (0.1, 2.0),
                },
                "total_return": {
                    0.90: (0.05, 0.15),
                    0.95: (0.02, 0.20),
                    0.99: (0.01, 0.30),
                },
            },
            "probability_of_ruin": 0.03,
            "ruin_threshold": 0.5,
            "summary": {
                "sharpe_ratio": {
                    "mean": 0.85, "std": 0.1, "median": 0.84, "min": 0.5, "max": 1.2,
                },
                "total_return": {
                    "mean": 0.10, "std": 0.03, "median": 0.09, "min": 0.02, "max": 0.18,
                },
            },
            "n_simulations": 3,
            "base_observations": 5,
        }

    def test_generate_tear_sheet_creates_html_and_summary(self):
        """Tear sheet writes HTML and JSON summary files even without matplotlib."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1, "total_trades": 5, "win_rate": 0.6}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA"
            )
            self.assertTrue(os.path.exists(html_path))
            self.assertTrue(html_path.endswith("tear_sheet.html"))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "tear_sheet_summary.json")))
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertEqual(summary["symbol"], "SPY")
            self.assertEqual(summary["strategy"], "SMA")

    def test_generate_tear_sheet_inf_sentinels_strict_json(self):
        """inf Sortino/Omega/Tail/Calmar serialize as null, HTML shows inf.

        calculate_metrics emits +inf sentinels for no-loss/no-drawdown
        series. The tear-sheet JSON summary must map them to null
        (strict JSON, no Infinity token) while the HTML table renders
        the literal ``inf`` via fmt_num.
        """
        def _reject_constant(constant):
            raise AssertionError(f"non-strict JSON constant emitted: {constant}")

        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {
                "total_return": 0.1,
                "sharpe_ratio": 1.5,
                "sortino_ratio": float("inf"),
                "calmar_ratio": float("inf"),
                "omega_ratio": float("inf"),
                "tail_ratio": float("inf"),
            }
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA"
            )
            summary_path = os.path.join(tmpdir, "tear_sheet_summary.json")
            with open(summary_path) as f:
                raw = f.read()
            self.assertNotIn("Infinity", raw)
            summary = json.loads(raw, parse_constant=_reject_constant)
            for key in ("sortino_ratio", "calmar_ratio", "omega_ratio", "tail_ratio"):
                self.assertIsNone(summary["metrics"][key], key)
            self.assertEqual(summary["metrics"]["sharpe_ratio"], 1.5)
            with open(html_path) as f:
                html = f.read()
            self.assertIn(">inf<", html)

    def test_generate_tear_sheet_save_plots_false_omits_plots(self):
        """When save_plots=False, no plot files are created and plot_files list is empty."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1, "total_trades": 5, "win_rate": 0.6}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA", save_plots=False
            )
            self.assertTrue(os.path.exists(html_path))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "tear_sheet_summary.json")))
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("plot_files", summary)
            self.assertEqual(summary["plot_files"], [])
            # No plot files should exist on disk
            for fname in os.listdir(tmpdir):
                self.assertFalse(fname.endswith(".png"), f"Plot file {fname} should not exist when save_plots=False")

    def test_generate_tear_sheet_save_plots_true_when_matplotlib_unavailable(self):
        """When save_plots=True but matplotlib is unavailable, tear sheet still
        generates HTML/JSON with empty plot_files and no plot files on disk.

        This pins the optional-dep contract for the broader tear-sheet pipeline:
        the function must not crash and must return valid output even when the
        plotting dependency is missing.
        """
        import sys
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1, "total_trades": 5, "win_rate": 0.6}

            # Simulate matplotlib being unavailable
            with patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
                html_path = generate_tear_sheet(
                    results, metrics, tmpdir, symbol="SPY", strategy_name="SMA", save_plots=True
                )

            self.assertTrue(os.path.exists(html_path))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "tear_sheet_summary.json")))
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)

            self.assertIn("plot_files", summary)
            self.assertEqual(summary["plot_files"], [], "plot_files should be empty when matplotlib unavailable")
            self.assertEqual(summary["symbol"], "SPY")
            self.assertEqual(summary["strategy"], "SMA")

            # No plot files should exist on disk
            for fname in os.listdir(tmpdir):
                self.assertFalse(fname.endswith(".png"), f"Plot file {fname} should not exist when matplotlib unavailable")

    def test_generate_tear_sheet_param_grid_degrades_when_matplotlib_unavailable(self):
        """When save_plots=True, a two-varying-parameter optimization grid is
        present, and matplotlib is unavailable, the tear sheet still produces
        valid HTML/JSON with empty plot_files and no heatmap (or any plot) on disk.

        Scope note: with matplotlib absent, ``generate_tear_sheet`` fails at the
        ``import matplotlib`` guard (reporting.py:1448) and is handled by the
        outer ``except ImportError`` (reporting.py:1599); the inner heatmap branch
        (reporting.py:1453-1478) is pre-empted and therefore not reached here.
        This test pins that a populated ``parameter_optimization`` grid does not
        break the matplotlib-absent degradation path. The ``if fig is not None``
        guard at reporting.py:1476 is covered separately by
        ``test_generate_tear_sheet_omits_heatmap_when_heatmap_returns_none``.
        """
        import sys
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["parameter_optimization"] = [
                {"params": {"period": 10, "exit_period": 5}, "sharpe_ratio": 1.2, "total_return": 0.15, "n_periods": 100},
                {"params": {"period": 10, "exit_period": 10}, "sharpe_ratio": 0.8, "total_return": 0.10, "n_periods": 100},
                {"params": {"period": 20, "exit_period": 5}, "sharpe_ratio": 1.5, "total_return": 0.20, "n_periods": 100},
                {"params": {"period": 20, "exit_period": 10}, "sharpe_ratio": 0.5, "total_return": 0.05, "n_periods": 100},
            ]
            metrics = {"total_return": 0.1, "total_trades": 5, "win_rate": 0.6}

            with patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
                html_path = generate_tear_sheet(
                    results, metrics, tmpdir, symbol="SPY", strategy_name="Donchian", save_plots=True
                )

            self.assertTrue(os.path.exists(html_path))
            summary_path = os.path.join(tmpdir, "tear_sheet_summary.json")
            self.assertTrue(os.path.exists(summary_path))
            with open(summary_path) as f:
                summary = json.load(f)
            self.assertEqual(summary["plot_files"], [],
                             "plot_files should be empty when matplotlib unavailable")
            self.assertFalse(os.path.exists(os.path.join(tmpdir, "parameter_heatmap.png")),
                             "no heatmap should be written when matplotlib unavailable")
            for fname in os.listdir(tmpdir):
                self.assertFalse(fname.endswith(".png"),
                                 f"Plot file {fname} should not exist when matplotlib unavailable")

    def test_generate_tear_sheet_surfaces_end_of_sample_closes(self):
        """The tear sheet renders the end-of-sample close rows in the Trade
        Analytics table and surfaces them in the JSON summary.

        Regression: ``calculate_metrics`` flags a trade ``closed_at_end`` when
        its exit was forced by the end of the sample rather than by a signal,
        and the tear sheet's Trade Analytics table carries those rows -- but no
        test previously exercised that path, so a silent drop of the rows in the
        HTML (or of the keys in the summary) would go unnoticed. The report.txt
        path already covers this; this closes the tear-sheet gap.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {
                "total_return": 0.1,
                "total_trades": 4,
                "winning_trades": 2,
                "losing_trades": 2,
                "win_rate": 0.5,
                "trades_closed_at_end": 1,
                "pct_trades_closed_at_end": 0.25,
            }
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="Mom"
            )
            with open(html_path) as f:
                html = f.read()

            self.assertIn("Trade Analytics", html)
            self.assertIn("Trades Closed at End", html)
            self.assertIn("% of Trades Closed at End", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("trades_closed_at_end", summary["metrics"])
            self.assertEqual(summary["metrics"]["trades_closed_at_end"], 1)
            self.assertAlmostEqual(
                summary["metrics"]["pct_trades_closed_at_end"], 0.25
            )

    def test_generate_tear_sheet_omits_end_of_sample_when_absent(self):
        """Without ``trades_closed_at_end`` the rows are omitted from the HTML
        and the keys are absent from the JSON summary (backward compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {
                "total_return": 0.1,
                "total_trades": 4,
                "winning_trades": 2,
                "losing_trades": 2,
                "win_rate": 0.5,
            }
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="Mom"
            )
            with open(html_path) as f:
                html = f.read()

            self.assertNotIn("Trades Closed at End", html)
            self.assertNotIn("% of Trades Closed at End", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("trades_closed_at_end", summary["metrics"])
            self.assertNotIn("pct_trades_closed_at_end", summary["metrics"])

    def test_generate_tear_sheet_surfaces_deflated_sharpe(self):
        """The tear sheet renders the DSR and surfaces it in the JSON summary."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {
                "total_return": 0.1,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.42,
                    "p_value": 0.58,
                    "expected_max_sharpe": 1.5,
                    "z_score": -0.3,
                    "n_trials": 50,
                    "n_observations": 252,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
            }
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA"
            )
            with open(html_path, "r") as f:
                html = f.read()

            self.assertIn("Multiple-Testing Correction", html)
            self.assertIn("Deflated Sharpe Ratio", html)
            self.assertIn("Number of Trials", html)
            self.assertIn("Observations", html)

            # The DSR is a dict, so it is filtered out of the scalar-only
            # `metrics` field and surfaced as a top-level summary key.
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("deflated_sharpe", summary)
            self.assertEqual(summary["deflated_sharpe"]["n_trials"], 50)
            self.assertAlmostEqual(
                summary["deflated_sharpe"]["deflated_sharpe_ratio"], 0.42
            )

    def test_generate_tear_sheet_omits_deflated_sharpe_when_absent(self):
        """Without `deflated_sharpe`, the section and summary key are absent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA"
            )
            with open(html_path, "r") as f:
                html = f.read()

            self.assertNotIn("Multiple-Testing Correction", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("deflated_sharpe", summary)

    def test_generate_tear_sheet_includes_benchmark_section(self):
        """The tear sheet renders the Benchmark Comparison section (including
        annualized return) and surfaces benchmark metrics in the JSON summary
        when benchmark_total_return is present in metrics."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {
                "total_return": 0.10,
                "benchmark_total_return": 0.12,
                "benchmark_annualized_return": 0.18,
                "correlation_with_benchmark": 0.85,
                "alpha": 0.02,
                "beta": 1.1,
                "alpha_tstat": 1.9,
                "alpha_pvalue": 0.06,
                "r_squared": 0.72,
            }
            html_path = generate_tear_sheet(
                results, metrics, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Benchmark Comparison", html)
            self.assertIn("Benchmark Total Return", html)
            self.assertIn("Benchmark Annualized Return", html)
            self.assertIn("Correlation", html)
            self.assertIn("Alpha", html)
            self.assertIn("Beta", html)
            self.assertIn("Alpha t-statistic", html)
            self.assertIn("Alpha p-value", html)
            self.assertIn("R-squared", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            for key in ("benchmark_total_return", "benchmark_annualized_return",
                        "correlation_with_benchmark", "alpha", "beta"):
                self.assertIn(key, summary["metrics"])
            for key in ("alpha_tstat", "alpha_pvalue", "r_squared"):
                self.assertIn(key, summary["metrics"])
    def test_generate_tear_sheet_includes_benchmark_metrics_with_corrected_pvalues(self):
        """When multiple benchmarks are present, the tear sheet summary includes
        benchmark_metrics with corrected p-value fields (alpha_pvalue,
        alpha_pvalue_original, deflated_alpha, expected_max_alpha)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {
                "total_return": 0.10,
                "benchmark_total_return": 0.12,
                "benchmark_annualized_return": 0.18,
                "correlation_with_benchmark": 0.85,
                "alpha": 0.02,
                "beta": 1.1,
                "alpha_tstat": 1.9,
                "alpha_pvalue": 0.06,
                "r_squared": 0.72,
                "benchmark_0_alpha_pvalue": 0.08,
                "benchmark_0_alpha_pvalue_original": 0.06,
                "benchmark_0_deflated_alpha": 0.5,
                "benchmark_0_expected_max_alpha": 0.04,
                "benchmark_1_alpha_pvalue": 0.09,
                "benchmark_1_alpha_pvalue_original": 0.07,
                "benchmark_1_deflated_alpha": 0.6,
                "benchmark_1_expected_max_alpha": 0.05,
                "deflated_alpha": {
                    "deflated_alpha_ratio": 0.5,
                    "p_value": 0.08,
                    "n_benchmarks": 2,
                },
            }
            html_path = generate_tear_sheet(
                results, metrics, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            self.assertIsNotNone(html_path)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("benchmark_metrics", summary)
            self.assertEqual(len(summary["benchmark_metrics"]), 2)
            bm0 = summary["benchmark_metrics"][0]
            self.assertIn("alpha_pvalue", bm0)
            self.assertIn("alpha_pvalue_original", bm0)
            self.assertIn("deflated_alpha", bm0)
            self.assertIn("expected_max_alpha", bm0)
            self.assertAlmostEqual(bm0["alpha_pvalue"], 0.08, places=12)
            self.assertAlmostEqual(bm0["deflated_alpha"], 0.5, places=12)
            bm1 = summary["benchmark_metrics"][1]
            self.assertAlmostEqual(bm1["alpha_pvalue"], 0.09, places=12)


    def test_generate_tear_sheet_omits_benchmark_when_absent(self):
        """Without benchmark metrics, the Benchmark Comparison section is omitted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.10}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Benchmark Comparison", html)

    def _make_provenance(self, symbol="SPY", checksum="abc123def456"):
        """Build a DataProvenance-style dict matching DataProvenance.to_dict()."""
        return {
            "source_path": "data.csv",
            "load_timestamp": "2026-01-01T00:00:00Z",
            "file_format": ".csv",
            "file_size_bytes": 1234,
            "symbol_filter": symbol,
            "start_date_filter": None,
            "end_date_filter": None,
            "original_shape": [500, 6],
            "final_shape": [500, 6],
            "columns_original": ["date", "open", "high", "low", "close", "volume"],
            "columns_final": ["date", "open", "high", "low", "close", "volume"],
            "date_range_original": ["2020-01-01", "2022-01-01"],
            "date_range_final": ["2020-01-01", "2022-01-01"],
            "validation_passed": True,
            "validation_messages": [],
            "transformations_applied": ["sorted_by_date"],
            "checksum": checksum,
        }

    def test_generate_tear_sheet_includes_data_provenance_section(self):
        """Data Provenance section renders source path, checksum, date range,
        filters, and validation outcome when results['data_provenance'] is present."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            prov = self._make_provenance(symbol="SPY", checksum="deadbeef")
            results["data_provenance"] = prov
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Data Provenance", html)
            self.assertIn("source_path", html)
            self.assertIn("data.csv", html)
            self.assertIn("checksum", html)
            self.assertIn("deadbeef", html)
            self.assertIn("date_range_final", html)
            self.assertIn("symbol_filter", html)
            self.assertIn("validation_passed", html)
            self.assertIn("validation_messages", html)
            self.assertIn("transformations_applied", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("data_provenance", summary)
            self.assertEqual(summary["data_provenance"]["source_path"], "data.csv")
            self.assertEqual(summary["data_provenance"]["checksum"], "deadbeef")

    def test_generate_tear_sheet_omits_data_provenance_when_absent(self):
        """Without results['data_provenance'], the section and summary key are omitted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Data Provenance", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("data_provenance", summary)
            self.assertNotIn("point_in_time_validation", summary)

    def test_generate_tear_sheet_data_provenance_per_symbol_panel(self):
        """Per-symbol panel provenance renders each symbol's fields."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            provs = {
                "SPY": self._make_provenance(symbol="SPY", checksum="ck1"),
                "TLT": self._make_provenance(symbol="TLT", checksum="ck2"),
            }
            results["data_provenance"] = provs
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Data Provenance", html)
            self.assertIn("SPY / source_path", html)
            self.assertIn("TLT / source_path", html)
            self.assertIn("ck1", html)
            self.assertIn("ck2", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("data_provenance", summary)
            self.assertIn("SPY", summary["data_provenance"])
            self.assertIn("TLT", summary["data_provenance"])

    def test_generate_tear_sheet_surfaces_point_in_time_validation(self):
        """Point-in-time validation outcome at results level is surfaced
        in both HTML and JSON summary."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["data_provenance"] = self._make_provenance(checksum="deadbeef")
            results["point_in_time_validation"] = {
                "passed": True, "violations": [], "warnings": [],
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("point_in_time", html)
            self.assertIn("passed", html)
            self.assertIn("violations", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("point_in_time_validation", summary)
            self.assertTrue(summary["point_in_time_validation"]["passed"])

    def test_generate_tear_sheet_surfaces_bias_controls_engaged(self):
        """The bias-controls engagement flag is surfaced in both HTML and
        JSON summary when present at the results level."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["bias_controls_engaged"] = True
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("bias_controls_engaged", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("bias_controls_engaged", summary)
            self.assertTrue(summary["bias_controls_engaged"])

    def test_generate_tear_sheet_surfaces_bias_controls_engaged_from_analysis(self):
        """When the flag lives on an analysis-result summary (walk-forward /
        CPCV / Monte Carlo) rather than at the results level, it is still
        surfaced in the tear-sheet JSON."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            analysis = {
                "walk_forward": {
                    "summary": {
                        "n_periods": 2,
                        "bias_controls_engaged": True,
                    },
                    "best_params_per_period": [],
                },
            }
            generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("bias_controls_engaged", summary)
            self.assertTrue(summary["bias_controls_engaged"])

    def test_generate_tear_sheet_omits_bias_controls_engaged_when_absent(self):
        """Without bias_controls_engaged anywhere, the key is omitted from
        the JSON summary (backward compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("bias_controls_engaged", summary)

    def test_generate_tear_sheet_surfaces_survivorship_bias(self):
        """The survivorship-bias detection artifact is surfaced in both HTML
        and JSON summary when present at the results level (multi-symbol
        panel backtests)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["survivorship_bias"] = {
                "bias_score": 0.42,
                "surviving_symbols": ["SURV"],
                "entered_symbols": [{"symbol": "LATE", "start_date": "2020-03-01"}],
                "exited_symbols": [{"symbol": "EARLY", "end_date": "2021-06-01"}],
                "insufficient_data": ["LOW"],
                "large_gaps": [{"symbol": "GAP", "max_gap_days": 45}],
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Survivorship Bias Detection", html)
            self.assertIn("bias_score", html)
            self.assertIn("surviving_symbols", html)
            self.assertIn("entered_symbols", html)
            self.assertIn("exited_symbols", html)
            self.assertIn("insufficient_data", html)
            self.assertIn("large_gaps", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("survivorship_bias", summary)
            self.assertEqual(summary["survivorship_bias"]["bias_score"], 0.42)
            self.assertEqual(summary["survivorship_bias"]["surviving_symbols"], ["SURV"])

    def test_generate_tear_sheet_omits_survivorship_bias_when_absent(self):
        """Without survivorship_bias, the section and summary key are omitted
        (backward compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("survivorship_bias", summary)

    def test_generate_tear_sheet_surfaces_survivorship_bias_without_provenance(self):
        """The survivorship section renders even when no data provenance /
        point-in-time / bias-controls artifacts are present (the common
        panel-backtest case)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["survivorship_bias"] = {
                "bias_score": 0.1,
                "surviving_symbols": ["A", "B"],
                "entered_symbols": [],
                "exited_symbols": [],
                "insufficient_data": [],
                "large_gaps": [],
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Survivorship Bias Detection", html)

    def test_generate_tear_sheet_surfaces_capacity_in_walk_forward(self):
        """The tear sheet renders the market-impact capacity row in the
        Walk-Forward Analysis table and surfaces it in the JSON summary when
        the walk-forward summary carries a capacity value."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            analysis = {
                "walk_forward": {
                    "summary": {
                        "n_periods": 3,
                        "total_oos_return": 0.12,
                        "capacity": 4_250_000.0,
                    },
                    "best_params_per_period": [],
                },
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Strategy Capacity", html)
            self.assertIn("4250000", html.replace(",", ""))

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("walk_forward", summary)
            self.assertEqual(summary["walk_forward"]["summary"]["capacity"], 4_250_000.0)

    def test_generate_tear_sheet_omits_capacity_when_absent(self):
        """Without a capacity value in the walk-forward summary, the capacity
        row is omitted from the HTML and the JSON summary (backward
        compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            analysis = {
                "walk_forward": {
                    "summary": {
                        "n_periods": 3,
                        "total_oos_return": 0.12,
                    },
                    "best_params_per_period": [],
                },
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Strategy Capacity", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("capacity", summary["walk_forward"]["summary"])

    def test_generate_tear_sheet_surfaces_per_period_capacity(self):
        """The walk-forward per-period table renders the per-period market
        impact capacity, so capacity degradation across regimes is visible in
        the tear sheet instead of only in the aggregate summary."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            wf = self._make_walk_forward_results()
            wf["periods"][0]["capacity"] = 4_250_000.0
            wf["periods"][1]["capacity"] = 1_100_000.0
            analysis = {"walk_forward": wf}

            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Capacity (Notional)", html)
            self.assertIn("4250000", html.replace(",", ""))
            self.assertIn("1100000", html.replace(",", ""))

    def test_generate_tear_sheet_surfaces_per_fold_capacity(self):
        """The CPCV per-fold table renders the per-fold market impact
        capacity, so capacity degradation across folds/regimes is visible."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            cpcv = self._make_cpcv_results()
            cpcv["folds"][0]["capacity"] = 3_600_000.0
            cpcv["folds"][1]["capacity"] = 900_000.0
            cpcv["folds"][2]["capacity"] = 900_000.0
            analysis = {"cpcv": cpcv}

            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Capacity (Notional)", html)
            self.assertIn("3600000", html.replace(",", ""))
            self.assertIn("900000", html.replace(",", ""))

    def test_generate_tear_sheet_period_capacity_absent_renders_na(self):
        """When a period/fold carries no capacity estimate (impact disabled
        or ADV not estimable) the cell renders N/A instead of a stale or
        zero value."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            wf = self._make_walk_forward_results()
            cpcv = self._make_cpcv_results()
            analysis = {"walk_forward": wf, "cpcv": cpcv}

            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Capacity (Notional)", html)
            self.assertIn("N/A", html)
            self.assertNotIn("Strategy Capacity", html)

    def test_generate_tear_sheet_surfaces_capacity_in_summary_metrics(self):
        """The tear sheet renders a Strategy Capacity row in the Summary Metrics
        table and surfaces it in the JSON summary when the metrics dict carries
        a capacity value (single-backtest / run_backtest path)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1, "capacity": 4_250_000.0}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Strategy Capacity", html)
            self.assertIn("4250000", html.replace(",", ""))

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertEqual(summary["metrics"]["capacity"], 4_250_000.0)

    def test_generate_tear_sheet_omits_capacity_in_summary_metrics_when_absent(self):
        """Without a capacity value in the metrics dict, the Summary Metrics
        capacity row is omitted (backward compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Strategy Capacity", html)

            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("capacity", summary["metrics"])

    def test_generate_tear_sheet_surfaces_capacity_trend(self):
        """The tear sheet renders the capacity trend: a "Strategy Capacity Min"
        summary row and a "Capacity Min (Notional)" column in the per-period /
        per-fold tables, so a liquidity squeeze inside a window is visible
        next to the point-in-time capacity reading."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            wf = self._make_walk_forward_results()
            wf["summary"]["capacity"] = 4_250_000.0
            wf["summary"]["capacity_trend"] = {
                "n_periods": 60,
                "min_capacity": 900_000.0,
                "median_capacity": 3_000_000.0,
                "max_capacity": 4_250_000.0,
                "last_capacity": 4_250_000.0,
                "min_to_median_ratio": 0.3,
                "last_to_median_ratio": 1.4166666666666667,
            }
            wf["periods"][0]["capacity"] = 4_250_000.0
            wf["periods"][0]["capacity_trend"] = {
                "min_capacity": 1_100_000.0,
                "median_capacity": 3_000_000.0,
                "last_capacity": 4_250_000.0,
            }
            wf["periods"][1]["capacity"] = 1_100_000.0
            cpcv = self._make_cpcv_results()
            cpcv["summary"]["capacity"] = 3_600_000.0
            cpcv["summary"]["capacity_trend"] = {
                "min_capacity": 900_000.0,
                "median_capacity": 2_000_000.0,
                "last_capacity": 3_600_000.0,
            }
            cpcv["folds"][0]["capacity"] = 3_600_000.0
            cpcv["folds"][0]["capacity_trend"] = {"min_capacity": 900_000.0}
            analysis = {"walk_forward": wf, "cpcv": cpcv}

            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Strategy Capacity Min (Notional)", html)
            self.assertIn("Capacity Min (Notional)", html)
            self.assertIn("900000", html.replace(",", ""))
            self.assertIn("1100000", html.replace(",", ""))

    def test_generate_tear_sheet_omits_capacity_trend_when_absent(self):
        """Without a capacity trend the "Strategy Capacity Min" row and the
        "Capacity Min (Notional)" column stay absent (backward compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            wf = self._make_walk_forward_results()
            wf["summary"]["capacity"] = 4_250_000.0
            analysis = {"walk_forward": wf}

            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
                analysis_results=analysis,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Strategy Capacity (Notional)", html)
            # No summary row for the trend, and the per-period cells of the
            # trend column render N/A (the column itself is always present,
            # exactly like the point-in-time capacity column).
            self.assertNotIn("Strategy Capacity Min", html)
            self.assertIn("Capacity Min (Notional)", html)
            self.assertIn("N/A", html)

    def test_generate_tear_sheet_handles_missing_equity(self):
        """Tear sheet does not crash when results lack equity_curve."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = {"returns": pd.Series([0.01, -0.02, 0.005])}
            html_path = generate_tear_sheet(
                results, {}, tmpdir, symbol="ES", strategy_name="Breakout"
            )
            self.assertTrue(os.path.exists(html_path))

    def test_generate_tear_sheet_creates_output_dir(self):
        """Tear sheet creates nested output directories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested = os.path.join(tmpdir, "a", "b", "c")
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.05}, nested, symbol="QQQ"
            )
            self.assertTrue(os.path.exists(nested))
            self.assertTrue(os.path.exists(html_path))

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_tear_sheet_includes_parameter_heatmap_when_two_varying_params(self):
        """Integration test: tear sheet generates and embeds parameter_heatmap.png
        when results['parameter_optimization'] has exactly two varying parameters
        and save_plots=True.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create synthetic parameter optimization results with 2 varying params (period, exit_period)
            param_opt_results = [
                {
                    "params": {"period": 10, "exit_period": 5},
                    "sharpe_ratio": 1.2,
                    "total_return": 0.15,
                    "n_periods": 100,
                },
                {
                    "params": {"period": 10, "exit_period": 10},
                    "sharpe_ratio": 0.8,
                    "total_return": 0.10,
                    "n_periods": 100,
                },
                {
                    "params": {"period": 20, "exit_period": 5},
                    "sharpe_ratio": 1.5,
                    "total_return": 0.20,
                    "n_periods": 100,
                },
                {
                    "params": {"period": 20, "exit_period": 10},
                    "sharpe_ratio": 0.5,
                    "total_return": 0.05,
                    "n_periods": 100,
                },
            ]

            results = self._make_results()
            results["parameter_optimization"] = param_opt_results
            metrics = {"total_return": 0.1, "total_trades": 5, "win_rate": 0.6}

            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="Donchian", save_plots=True
            )

            # Verify heatmap file was created
            heatmap_path = os.path.join(tmpdir, "parameter_heatmap.png")
            self.assertTrue(os.path.exists(heatmap_path), "parameter_heatmap.png should be created")

            # Verify heatmap is referenced in the HTML
            with open(html_path, "r") as f:
                html = f.read()
            self.assertIn("parameter_heatmap.png", html, "HTML should reference the heatmap image")

            # Verify plot_files in JSON summary includes the heatmap
            summary_path = os.path.join(tmpdir, "tear_sheet_summary.json")
            with open(summary_path, "r") as f:
                summary = json.load(f)
            self.assertIn("plot_files", summary)
            plot_files = summary["plot_files"]
            self.assertTrue(any("parameter_heatmap.png" in p for p in plot_files),
                           "JSON summary should list parameter_heatmap.png")

    def test_generate_tear_sheet_omits_heatmap_when_not_two_varying_params(self):
        """Tear sheet should not create heatmap when parameter_optimization
        has fewer or more than two varying parameters.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Only one varying parameter
            param_opt_results = [
                {"params": {"period": 10}, "sharpe_ratio": 1.0},
                {"params": {"period": 20}, "sharpe_ratio": 1.2},
            ]

            results = self._make_results()
            results["parameter_optimization"] = param_opt_results
            metrics = {"total_return": 0.1}

            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA", save_plots=True
            )

            heatmap_path = os.path.join(tmpdir, "parameter_heatmap.png")
            self.assertFalse(os.path.exists(heatmap_path),
                           "parameter_heatmap.png should NOT be created for non-2D grid")

            with open(html_path, "r") as f:
                html = f.read()
            self.assertNotIn("parameter_heatmap.png", html,
                           "HTML should not reference heatmap when grid is invalid")

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_tear_sheet_omits_heatmap_when_heatmap_returns_none(self):
        """When save_plots=True and a two-varying-parameter grid is present but
        ``generate_parameter_heatmap`` returns None, the tear sheet must not
        crash, must not reference or list a heatmap, and must still write valid
        HTML/JSON (other plots such as the equity curve may still be produced).

        This exercises the ``if fig is not None`` guard at reporting.py:1476,
        which is otherwise unreachable through the public API: the only way
        ``generate_parameter_heatmap`` returns None is when matplotlib is
        unavailable, but that case is pre-empted by the tear sheet's own
        ``import matplotlib`` guard (reporting.py:1448) before the heatmap branch
        is reached. Patching the function to return None simulates an internal
        heatmap failure so the defensive guard is actually covered.
        """
        import reporting
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["parameter_optimization"] = [
                {"params": {"period": 10, "exit_period": 5}, "sharpe_ratio": 1.2, "total_return": 0.15, "n_periods": 100},
                {"params": {"period": 10, "exit_period": 10}, "sharpe_ratio": 0.8, "total_return": 0.10, "n_periods": 100},
                {"params": {"period": 20, "exit_period": 5}, "sharpe_ratio": 1.5, "total_return": 0.20, "n_periods": 100},
                {"params": {"period": 20, "exit_period": 10}, "sharpe_ratio": 0.5, "total_return": 0.05, "n_periods": 100},
            ]
            metrics = {"total_return": 0.1, "total_trades": 5, "win_rate": 0.6}

            with patch.object(reporting, "generate_parameter_heatmap", return_value=None) as mock_heatmap:
                html_path = generate_tear_sheet(
                    results, metrics, tmpdir, symbol="SPY", strategy_name="Donchian", save_plots=True
                )

            # The heatmap branch must actually be entered (2 varying params detected)
            # so this test cannot pass vacuously if that detection later changes.
            mock_heatmap.assert_called_once()
            self.assertFalse(os.path.exists(os.path.join(tmpdir, "parameter_heatmap.png")),
                             "no heatmap should be written when generate_parameter_heatmap returns None")
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("parameter_heatmap.png", html,
                             "HTML should not reference a heatmap that was not generated")
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertFalse(any("parameter_heatmap.png" in p for p in summary["plot_files"]),
                             "plot_files must not list a heatmap that was not generated")

    def test_tear_sheet_includes_panel_book_diagnostic_section(self):
        """The panel book diagnostic is rendered as its own HTML section."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["book_diagnostic"] = {
                "n_periods": 100,
                "n_periods_with_book": 80,
                "n_assets": 4,
                "gross_book": 0.5233,
                "net_exposure": 0.1748,
                "framework_net_exposure": 0.1748,
                "gross_turnover": 0.1694,
                "framework_turnover": 0.0039,
                "return_gap_bps": -12.5,
                "return_gap_total": -0.088,
                "book_total_return": -0.022,
                "framework_total_return": 0.066,
                "framework_total_return_after_costs": 0.065,
            }
            metrics = {"total_return": 0.065}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="PANEL", strategy_name="CSM",
                save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Panel Book Diagnostic", html)
            self.assertIn("Gross Book (mean sum|w|)", html)
            self.assertIn("Turnover Charged by Model", html)
            self.assertIn("Return Gap (framework - book, bps/period)", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("book_diagnostic", summary)
            self.assertEqual(summary["book_diagnostic"]["gross_book"], 0.5233)

    def test_tear_sheet_omits_panel_book_diagnostic_when_absent(self):
        """Without a book diagnostic (single asset, or a strategy without a
        book) the section is omitted entirely."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir, symbol="SPY",
                save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Panel Book Diagnostic", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("book_diagnostic", summary)

    def test_tear_sheet_renders_the_impact_participation_measurement(self):
        """The market-impact participation measurement is rendered next to
        the rest of the panel book diagnostic."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["book_diagnostic"] = {
                "n_periods": 100,
                "n_periods_with_book": 80,
                "n_assets": 4,
                "gross_book": 0.5233,
                "net_exposure": 0.1748,
                "framework_net_exposure": 0.1748,
                "gross_turnover": 0.1694,
                "framework_turnover": 0.0039,
                "return_gap_bps": -12.5,
                "return_gap_total": -0.088,
                "book_total_return": -0.022,
                "framework_total_return": 0.066,
                "framework_total_return_after_costs": 0.065,
                "impact_charged_bps": 0.58,
                "impact_traded_only_bps": 1.31,
                "impact_notional_weighted_bps": 0.58,
                "impact_dilution_bps": -0.73,
                "impact_panel_dilution_bps": -0.73,
                "impact_gross_book_return_bps": 2.33,
                "impact_dilution_fraction_of_gross_return": -0.3133,
                "impact_participation_ratio": 0.44,
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.065}, tmpdir, symbol="PANEL",
                strategy_name="CSM", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Impact Charged by Model (bps/period)", html)
            self.assertIn("Impact Traded Names Would Pay (bps/period)", html)
            self.assertIn("Impact Notional-Weighted (bps/period)", html)
            self.assertIn("Impact Understatement (bps/period)", html)
            self.assertIn("Impact Understatement (% of gross book return)", html)
            self.assertIn("Names Trading per Period (participation)", html)

    def test_tear_sheet_omits_the_impact_rows_without_an_impact_model(self):
        """Without an impact model there is nothing to render, so the rows
        are omitted (the default tear sheet stays unchanged)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["book_diagnostic"] = {
                "n_periods": 100,
                "n_periods_with_book": 80,
                "n_assets": 4,
                "gross_book": 0.5233,
                "net_exposure": 0.1748,
                "framework_net_exposure": 0.1748,
                "gross_turnover": 0.1694,
                "framework_turnover": 0.0039,
                "impact_charged_bps": None,
                "impact_traded_only_bps": None,
                "impact_dilution_bps": None,
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.065}, tmpdir, symbol="PANEL",
                strategy_name="CSM", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Panel Book Diagnostic", html)
            self.assertNotIn("Impact Charged by Model (bps/period)", html)

    def test_tear_sheet_includes_walk_forward_section(self):
        """Walk-forward analysis results are rendered as an HTML section."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1, "total_trades": 5}
            wf = self._make_walk_forward_results(include_dsr=True)
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA",
                analysis_results={"walk_forward": wf}, save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Walk-Forward Analysis", html)
            self.assertIn("Number of Periods", html)
            self.assertIn("Total OOS Return", html)
            self.assertIn("OOS Sharpe Ratio", html)
            self.assertIn("Best Parameters Per Period", html)
            self.assertIn("Walk-Forward Multiple-Testing Correction", html)
            self.assertIn("Deflated Sharpe Ratio", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("walk_forward", summary)
            self.assertEqual(summary["walk_forward"]["summary"]["n_periods"], 2)
            self.assertIn("best_params_per_period", summary["walk_forward"])

    def test_tear_sheet_omits_walk_forward_when_absent(self):
        """Without walk_forward analysis, the section is omitted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir, symbol="SPY",
                save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Walk-Forward Analysis", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("walk_forward", summary)

    def test_tear_sheet_includes_cpcv_section(self):
        """CPCV analysis results are rendered as an HTML section."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            cpcv = self._make_cpcv_results(include_dsr=True)
            html_path = generate_tear_sheet(
                results, {"total_return": 0.08}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"cpcv": cpcv}, save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("CPCV Analysis", html)
            self.assertIn("Number of Folds", html)
            self.assertIn("Overfitting Risk", html)
            self.assertIn("low", html)
            self.assertIn("Parameter Stability", html)
            self.assertIn("Best Parameters Per Fold", html)
            self.assertIn("CPCV Multiple-Testing Correction", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("cpcv", summary)
            self.assertEqual(summary["cpcv"]["summary"]["n_folds"], 3)
            self.assertIn("param_stability", summary["cpcv"])

    def test_tear_sheet_omits_cpcv_when_absent(self):
        """Without CPCV analysis, the section is omitted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir, symbol="SPY",
                save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("CPCV Analysis", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("cpcv", summary)

    def test_tear_sheet_includes_monte_carlo_section(self):
        """Monte Carlo results are rendered as an HTML section."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            mc = self._make_monte_carlo_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"monte_carlo": mc}, save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Monte Carlo Simulation", html)
            self.assertIn("Number of Simulations", html)
            self.assertIn("Probability of Ruin", html)
            self.assertIn("Confidence Intervals", html)
            self.assertIn("Metric Distributions", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("monte_carlo", summary)
            self.assertEqual(summary["monte_carlo"]["n_simulations"], 3)
            self.assertAlmostEqual(summary["monte_carlo"]["probability_of_ruin"], 0.03)

    def test_generate_tear_sheet_surfaces_capacity_in_monte_carlo(self):
        """The Monte Carlo tear-sheet JSON summary surfaces the
        market-impact capacity estimate (capacity / capacity_trend) carried
        in the Monte Carlo summary, matching the walk-forward / CPCV paths."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            mc = self._make_monte_carlo_results()
            mc["summary"]["capacity"] = 4_250_000.0
            mc["summary"]["capacity_trend"] = {
                "min_capacity": 900_000.0,
                "median_capacity": 3_000_000.0,
                "max_capacity": 4_250_000.0,
                "last_capacity": 4_250_000.0,
            }
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"monte_carlo": mc}, save_plots=False,
            )
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("monte_carlo", summary)
            self.assertEqual(
                summary["monte_carlo"]["summary"]["capacity"], 4_250_000.0
            )
            self.assertEqual(
                summary["monte_carlo"]["summary"]["capacity_trend"]["min_capacity"],
                900_000.0,
            )

    def test_tear_sheet_omits_monte_carlo_when_absent(self):
        """Without Monte Carlo analysis, the section is omitted."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir, symbol="SPY",
                save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Monte Carlo Simulation", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("monte_carlo", summary)

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_tear_sheet_mc_fan_chart_generated(self):
        """Monte Carlo equity fan chart is generated and embedded when save_plots=True."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            mc = self._make_monte_carlo_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"monte_carlo": mc}, save_plots=True,
            )
            fan_path = os.path.join(tmpdir, "monte_carlo_equity_curve.png")
            self.assertTrue(
                os.path.exists(fan_path),
                "monte_carlo_equity_curve.png should be created",
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("monte_carlo_equity_curve.png", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertTrue(
                any("monte_carlo_equity_curve.png" in p for p in summary["plot_files"]),
                "JSON summary should list monte_carlo_equity_curve.png",
            )

    def test_tear_sheet_backward_compatible_without_analysis_results(self):
        """generate_tear_sheet works identically when analysis_results is not passed."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            metrics = {"total_return": 0.1, "sharpe_ratio": 1.2, "total_trades": 5}
            html_path = generate_tear_sheet(
                results, metrics, tmpdir, symbol="SPY", strategy_name="SMA",
                save_plots=False,
            )
            self.assertTrue(os.path.exists(html_path))
            self.assertTrue(os.path.exists(os.path.join(tmpdir, "tear_sheet_summary.json")))
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Walk-Forward Analysis", html)
            self.assertNotIn("CPCV Analysis", html)
            self.assertNotIn("Monte Carlo Simulation", html)

    def test_tear_sheet_mc_section_without_equity_curves(self):
        """Monte Carlo HTML section renders even when simulated_equity_curves is absent."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            mc = self._make_monte_carlo_results()
            del mc["simulated_equity_curves"]
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"monte_carlo": mc}, save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Monte Carlo Simulation", html)
            self.assertIn("Probability of Ruin", html)

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_tear_sheet_wf_equity_curve_generated(self):
        """Walk-forward equity curve is generated and embedded when save_plots=True."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            wf = self._make_walk_forward_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"walk_forward": wf}, save_plots=True,
            )
            wf_path = os.path.join(tmpdir, "walk_forward_equity_curve.png")
            self.assertTrue(
                os.path.exists(wf_path),
                "walk_forward_equity_curve.png should be created",
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("walk_forward_equity_curve.png", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertTrue(
                any("walk_forward_equity_curve.png" in p for p in summary["plot_files"]),
                "JSON summary should list walk_forward_equity_curve.png",
            )

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_tear_sheet_cpcv_equity_curve_generated(self):
        """CPCV equity curve is generated and embedded when save_plots=True."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            cpcv = self._make_cpcv_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"cpcv": cpcv}, save_plots=True,
            )
            cpcv_path = os.path.join(tmpdir, "cpcv_equity_curve.png")
            self.assertTrue(
                os.path.exists(cpcv_path),
                "cpcv_equity_curve.png should be created",
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("cpcv_equity_curve.png", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertTrue(
                any("cpcv_equity_curve.png" in p for p in summary["plot_files"]),
                "JSON summary should list cpcv_equity_curve.png",
            )

    def test_tear_sheet_omits_wf_equity_curve_when_no_oos_returns(self):
        """Walk-forward equity curve is not created when oos_returns is empty."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            wf = self._make_walk_forward_results()
            wf["oos_returns"] = pd.Series(dtype=float)  # Empty returns
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"walk_forward": wf}, save_plots=True,
            )
            wf_path = os.path.join(tmpdir, "walk_forward_equity_curve.png")
            self.assertFalse(
                os.path.exists(wf_path),
                "walk_forward_equity_curve.png should NOT be created for empty oos_returns",
            )

    def test_tear_sheet_omits_cpcv_equity_curve_when_no_oos_returns(self):
        """CPCV equity curve is not created when oos_returns is empty."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            cpcv = self._make_cpcv_results()
            cpcv["oos_returns"] = pd.Series(dtype=float)  # Empty returns
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA",
                analysis_results={"cpcv": cpcv}, save_plots=True,
            )
            cpcv_path = os.path.join(tmpdir, "cpcv_equity_curve.png")
            self.assertFalse(
                os.path.exists(cpcv_path),
                "cpcv_equity_curve.png should NOT be created for empty oos_returns",
            )

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_tear_sheet_survives_individual_plot_failure(self):
        """When one plot generation raises an exception (e.g. savefig fails),
        the tear sheet still completes, writes valid HTML/JSON, omits the
        failing plot from plot_files/HTML, and continues generating other plots.

        This exercises the per-plot try/except blocks at reporting.py:1554,
        1575, 1596 which catch Exception and continue.
        """
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmpdir:
            # Provide all three analysis results so all three plot branches run
            mc = self._make_monte_carlo_results()
            wf = self._make_walk_forward_results()
            cpcv = self._make_cpcv_results()
            analysis = {"monte_carlo": mc, "walk_forward": wf, "cpcv": cpcv}
            results = self._make_results()
            metrics = {"total_return": 0.1}

            # Patch plt.savefig to raise on 3rd call (Monte Carlo fan chart):
            # 1st = equity_curve.png, 2nd = returns_distribution.png,
            # 3rd = monte_carlo_equity_curve.png (inside try/except)
            original_savefig = None
            call_count = [0]

            def flaky_savefig(*args, **kwargs):
                call_count[0] += 1
                if call_count[0] == 3:
                    raise RuntimeError("Simulated savefig failure")
                return original_savefig(*args, **kwargs)

            import matplotlib.pyplot as plt
            original_savefig = plt.savefig

            with patch.object(plt, "savefig", side_effect=flaky_savefig):
                html_path = generate_tear_sheet(
                    results, metrics, tmpdir,
                    symbol="SPY", strategy_name="SMA",
                    analysis_results=analysis, save_plots=True,
                )

            # Tear sheet must complete without raising
            self.assertTrue(os.path.exists(html_path))
            summary_path = os.path.join(tmpdir, "tear_sheet_summary.json")
            self.assertTrue(os.path.exists(summary_path))

            # Verify JSON summary is valid
            with open(summary_path) as f:
                summary = json.load(f)
            self.assertEqual(summary["symbol"], "SPY")
            self.assertEqual(summary["strategy"], "SMA")

            # Monte Carlo plot should be absent from plot_files and HTML
            plot_files = summary.get("plot_files", [])
            mc_plot_present = any("monte_carlo_equity_curve.png" in p for p in plot_files)
            self.assertFalse(mc_plot_present, "Failed Monte Carlo plot must not be listed in plot_files")

            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("monte_carlo_equity_curve.png", html,
                             "HTML must not reference failed Monte Carlo plot")

            # Walk-forward and CPCV plots should still be generated
            wf_path = os.path.join(tmpdir, "walk_forward_equity_curve.png")
            cpcv_path = os.path.join(tmpdir, "cpcv_equity_curve.png")
            self.assertTrue(os.path.exists(wf_path), "Walk-forward plot should still be created")
            self.assertTrue(os.path.exists(cpcv_path), "CPCV plot should still be created")
            self.assertTrue(any("walk_forward_equity_curve.png" in p for p in plot_files),
                           "Walk-forward plot should be listed in plot_files")
            self.assertTrue(any("cpcv_equity_curve.png" in p for p in plot_files),
                           "CPCV plot should be listed in plot_files")

            # Equity curve and returns distribution should also be present
            eq_path = os.path.join(tmpdir, "equity_curve.png")
            dist_path = os.path.join(tmpdir, "returns_distribution.png")
            self.assertTrue(os.path.exists(eq_path), "Equity curve should still be created")
            self.assertTrue(os.path.exists(dist_path), "Returns distribution should still be created")

    def _make_regime_analysis(self) -> dict:
        """Build a regime_analysis dict matching regime_performance_summary output."""
        return {
            "config": {
                "trend_ma_short": 50,
                "trend_ma_long": 200,
                "trend_threshold": 0.02,
                "vol_window": 63,
                "vol_quantile_high": 0.75,
                "vol_quantile_low": 0.25,
                "min_regime_length": 21,
            },
            "trend_regime_performance": {
                "bull": {
                    "n_observations": 120,
                    "total_return": 0.18,
                    "annualized_return": 0.24,
                    "annualized_volatility": 0.14,
                    "sharpe_ratio": 1.71,
                    "max_drawdown": -0.06,
                    "win_rate": 0.62,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
                "bear": {
                    "n_observations": 90,
                    "total_return": -0.10,
                    "annualized_return": -0.14,
                    "annualized_volatility": 0.22,
                    "sharpe_ratio": -0.64,
                    "max_drawdown": -0.18,
                    "win_rate": 0.40,
                    "skewness": -0.5,
                    "kurtosis": 4.2,
                },
            },
            "volatility_regime_performance": {
                "high": {
                    "n_observations": 80,
                    "annualized_return": -0.04,
                    "annualized_volatility": 0.28,
                    "sharpe_ratio": -0.14,
                    "max_drawdown": -0.14,
                    "win_rate": 0.48,
                },
                "low": {
                    "n_observations": 130,
                    "annualized_return": 0.16,
                    "annualized_volatility": 0.10,
                    "sharpe_ratio": 1.60,
                    "max_drawdown": -0.04,
                    "win_rate": 0.60,
                },
            },
            "combined_regime_performance": {
                "bull_low_vol": {
                    "n_observations": 70,
                    "annualized_return": 0.28,
                    "annualized_volatility": 0.09,
                    "sharpe_ratio": 3.11,
                    "max_drawdown": -0.03,
                    "win_rate": 0.66,
                },
                "bear_high_vol": {
                    "n_observations": 55,
                    "annualized_return": -0.22,
                    "annualized_volatility": 0.30,
                    "sharpe_ratio": -0.73,
                    "max_drawdown": -0.24,
                    "win_rate": 0.33,
                },
            },
            "regime_periods": [
                {
                    "regime": "bull_low_vol",
                    "start_date": "2020-01-01",
                    "end_date": "2020-03-31",
                    "length": 62,
                    "metrics": {},
                },
                {
                    "regime": "bear_high_vol",
                    "start_date": "2020-04-01",
                    "end_date": "2020-06-30",
                    "length": 59,
                    "metrics": {},
                },
            ],
            "regime_distribution": {"bull_low_vol": 62, "bear_high_vol": 59},
        }

    def test_tear_sheet_includes_regime_analysis_section(self):
        """The tear sheet renders the Regime Analysis section (distribution,
        per-regime performance, and regime periods) when results carry a
        regime_analysis dict, and surfaces it in the JSON summary."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            results["regime_analysis"] = self._make_regime_analysis()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertIn("Regime Analysis", html)
            self.assertIn("Regime Distribution", html)
            self.assertIn("Trend Regime Performance", html)
            self.assertIn("Volatility Regime Performance", html)
            self.assertIn("Combined Regime Performance", html)
            self.assertIn("Regime Periods", html)
            self.assertIn("bull", html)
            self.assertIn("bear", html)
            self.assertIn("62", html)
            self.assertIn("59", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertIn("regime_analysis", summary)
            self.assertEqual(
                summary["regime_analysis"]["regime_distribution"],
                {"bull_low_vol": 62, "bear_high_vol": 59},
            )
            self.assertEqual(
                summary["regime_analysis"]["combined_regime_performance"][
                    "bull_low_vol"
                ]["sharpe_ratio"],
                3.11,
            )

    def test_tear_sheet_omits_regime_analysis_when_absent(self):
        """Without results['regime_analysis'], the section and summary key
        are omitted entirely (backward compatible)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            results = self._make_results()
            html_path = generate_tear_sheet(
                results, {"total_return": 0.1}, tmpdir,
                symbol="SPY", strategy_name="SMA", save_plots=False,
            )
            with open(html_path) as f:
                html = f.read()
            self.assertNotIn("Regime Analysis", html)
            self.assertNotIn("Regime Distribution", html)
            self.assertNotIn("Trend Regime Performance", html)
            with open(os.path.join(tmpdir, "tear_sheet_summary.json")) as f:
                summary = json.load(f)
            self.assertNotIn("regime_analysis", summary)


class TestParameterHeatmap(unittest.TestCase):
    """Tests for generate_parameter_heatmap function."""

    def _make_optimization_results(self) -> list:
        """Create synthetic parameter optimization results for a 2x2 grid."""
        return [
            {
                "params": {"period": 10, "exit_period": 5},
                "sharpe_ratio": 1.2,
                "total_return": 0.15,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.8,
                    "p_value": 0.2,
                    "expected_max_sharpe": 1.5,
                    "z_score": 0.5,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
            },
            {
                "params": {"period": 10, "exit_period": 10},
                "sharpe_ratio": 0.8,
                "total_return": 0.10,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.4,
                    "p_value": 0.6,
                    "expected_max_sharpe": 1.5,
                    "z_score": -0.2,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
            },
            {
                "params": {"period": 20, "exit_period": 5},
                "sharpe_ratio": 1.5,
                "total_return": 0.20,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 1.0,
                    "p_value": 0.1,
                    "expected_max_sharpe": 1.5,
                    "z_score": 1.0,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
            },
            {
                "params": {"period": 20, "exit_period": 10},
                "sharpe_ratio": 0.5,
                "total_return": 0.05,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.2,
                    "p_value": 0.8,
                    "expected_max_sharpe": 1.5,
                    "z_score": -0.8,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.1,
                    "kurtosis": 3.0,
                },
            },
        ]

    def _make_degenerate_optimization_results(self) -> list:
        """Create synthetic results with constant returns (degenerate DSR)."""
        return [
            {
                "params": {"period": 10, "exit_period": 5},
                "sharpe_ratio": 0.0,
                "total_return": 0.0,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.0,
                    "p_value": 1.0,
                    "expected_max_sharpe": 1.5,
                    "z_score": None,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.0,
                    "kurtosis": 3.0,
                },
            },
            {
                "params": {"period": 10, "exit_period": 10},
                "sharpe_ratio": 0.0,
                "total_return": 0.0,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.0,
                    "p_value": 1.0,
                    "expected_max_sharpe": 1.5,
                    "z_score": None,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.0,
                    "kurtosis": 3.0,
                },
            },
            {
                "params": {"period": 20, "exit_period": 5},
                "sharpe_ratio": 0.0,
                "total_return": 0.0,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.0,
                    "p_value": 1.0,
                    "expected_max_sharpe": 1.5,
                    "z_score": None,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.0,
                    "kurtosis": 3.0,
                },
            },
            {
                "params": {"period": 20, "exit_period": 10},
                "sharpe_ratio": 0.0,
                "total_return": 0.0,
                "n_periods": 100,
                "deflated_sharpe": {
                    "deflated_sharpe_ratio": 0.0,
                    "p_value": 1.0,
                    "expected_max_sharpe": 1.5,
                    "z_score": None,
                    "n_trials": 4,
                    "n_observations": 100,
                    "skewness": 0.0,
                    "kurtosis": 3.0,
                },
            },
        ]

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_parameter_heatmap_creates_figure(self):
        """Test that heatmap figure is created for valid 2D grid."""
        results = self._make_optimization_results()
        fig = generate_parameter_heatmap(
            results, param_x="period", param_y="exit_period", metric="sharpe_ratio"
        )
        self.assertIsNotNone(fig)
        # Clean up
        import matplotlib.pyplot as plt
        plt.close(fig)

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_parameter_heatmap_saves_to_file(self):
        """Test that heatmap saves to file when save_path provided."""
        import tempfile
        results = self._make_optimization_results()
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = os.path.join(tmpdir, "heatmap.png")
            fig = generate_parameter_heatmap(
                results,
                param_x="period",
                param_y="exit_period",
                metric="sharpe_ratio",
                save_path=save_path,
            )
            self.assertIsNotNone(fig)
            self.assertTrue(os.path.exists(save_path))
            import matplotlib.pyplot as plt
            plt.close(fig)

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_parameter_heatmap_handles_degenerate_dsr(self):
        """Test heatmap handles degenerate DSR dict (z_score=None) without crash."""
        results = self._make_degenerate_optimization_results()
        fig = generate_parameter_heatmap(
            results,
            param_x="period",
            param_y="exit_period",
            metric="deflated_sharpe_ratio",
        )
        # Should not crash; figure created but all values NaN so masked
        self.assertIsNotNone(fig)
        import matplotlib.pyplot as plt
        plt.close(fig)

    def test_generate_parameter_heatmap_returns_none_for_non_rectangular_grid(self):
        """Test returns None when grid doesn't have exactly two varying params."""
        # Only one varying parameter
        results = [
            {"params": {"period": 10}, "sharpe_ratio": 1.0},
            {"params": {"period": 20}, "sharpe_ratio": 1.2},
        ]
        fig = generate_parameter_heatmap(results, param_x="period", param_y="exit_period")
        self.assertIsNone(fig)

        # Three varying parameters
        results = [
            {"params": {"a": 1, "b": 2, "c": 3}, "sharpe_ratio": 1.0},
            {"params": {"a": 2, "b": 2, "c": 3}, "sharpe_ratio": 1.2},
        ]
        fig = generate_parameter_heatmap(results, param_x="a", param_y="b")
        self.assertIsNone(fig)

    def test_generate_parameter_heatmap_returns_none_for_empty_results(self):
        """Test returns None for empty results list."""
        fig = generate_parameter_heatmap([], param_x="a", param_y="b")
        self.assertIsNone(fig)

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_parameter_heatmap_supports_total_return_metric(self):
        """Test heatmap works with total_return metric."""
        results = self._make_optimization_results()
        fig = generate_parameter_heatmap(
            results, param_x="period", param_y="exit_period", metric="total_return"
        )
        self.assertIsNotNone(fig)
        import matplotlib.pyplot as plt
        plt.close(fig)

    @unittest.skipIf(not HAS_MATPLOTLIB, "matplotlib is not available")
    def test_generate_parameter_heatmap_custom_cmap_and_title(self):
        """Test heatmap accepts custom cmap and title."""
        results = self._make_optimization_results()
        fig = generate_parameter_heatmap(
            results,
            param_x="period",
            param_y="exit_period",
            metric="sharpe_ratio",
            cmap="viridis",
            title="Custom Title",
        )
        self.assertIsNotNone(fig)
        self.assertEqual(fig.axes[0].get_title(), "Custom Title")
        import matplotlib.pyplot as plt
        plt.close(fig)

    def test_generate_parameter_heatmap_returns_none_when_matplotlib_unavailable(self):
        """Regression test: when matplotlib is not importable, the function
        returns None silently (the documented matplotlib-absent contract at
        reporting.py:50-55). This pins the contract so a future env without
        matplotlib fails loudly in the test suite rather than only via the
        optional-dep path.
        """
        import sys
        from unittest.mock import patch

        results = self._make_optimization_results()

        # Simulate matplotlib being unavailable by patching the import
        with patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
            fig = generate_parameter_heatmap(
                results, param_x="period", param_y="exit_period", metric="sharpe_ratio"
            )
            self.assertIsNone(
                fig,
                "generate_parameter_heatmap must return None when matplotlib is unavailable",
            )


if __name__ == "__main__":
    unittest.main()
