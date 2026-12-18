"""End-to-end CLI regression test for the ETF common-OOS-window benchmark parity gate.

Covers:
- the intact gate (exit 0, stdout reports "common-window benchmark parity holds.");
- a real-pipeline negative control: perturbing one implemented class's in-window
  benchmark return by 1e-9 must make the gate exit 1 with a full-precision
  "differ by" FAIL line.

No repo files are modified; perturbation is injected by monkeypatching the gate's
module loader so the perturbed `_build_benchmark` is used for exactly one class.
"""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

GATE_PATH = Path(__file__).resolve().parent / (
    "verify_etf_common_window_benchmark_parity.py"
)

_CROSS_SECTIONAL_MODULE = (
    "test_walk_forward_etf_cross_sectional_momentum_benchmark_aware"
)


def _load_gate():
    spec = importlib.util.spec_from_file_location("etf_parity_gate_cli_test", GATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_intact_gate_exits_zero_and_reports_parity(capsys):
    gate = _load_gate()
    code = gate.main()
    out = capsys.readouterr().out
    assert code == 0
    assert "common-window benchmark parity holds." in out
    assert "811 bars" in out


def test_perturbed_in_window_benchmark_exits_one(capsys, monkeypatch):
    gate = _load_gate()
    original_load_module = gate.load_module

    def patched_load_module(module_name):
        module = original_load_module(module_name)
        if module_name != _CROSS_SECTIONAL_MODULE:
            return module
        original_build = module._build_benchmark

        def perturbed_build():
            bench = original_build()
            close = bench["close"]
            in_window = close.index[
                (close.index >= pd.Timestamp("2017-12-21"))
                & (close.index <= pd.Timestamp("2024-01-01"))
            ]
            if len(in_window):
                # Perturb the last in-window close: only the pct_change *into*
                # that bar lands in the common window; the pct_change out of it
                # falls after the window, so the compounded product shifts by
                # ~1e-9 relative (above the 1e-12 tolerance).
                ts = in_window[-1]
                bench.loc[ts, "close"] = bench.loc[ts, "close"] * (1.0 + 1e-9)
            return bench

        module._build_benchmark = perturbed_build
        return module

    monkeypatch.setattr(gate, "load_module", patched_load_module)

    code = gate.main()
    out = capsys.readouterr().out
    assert code == 1
    assert "FAIL:" in out
    assert "differ by" in out
