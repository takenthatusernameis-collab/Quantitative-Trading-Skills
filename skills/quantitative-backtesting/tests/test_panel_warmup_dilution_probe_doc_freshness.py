#!/usr/bin/env python3
"""Guard: PANEL_WARMUP_DILUTION_PROBE.md matches the reproducible probe.

The findings document describes a read-only, offline probe of panel
walk-forward cold-start dilution. Its committed keep/drop numbers for
time_series_momentum and the pooled portfolio values were stale against the
current probe output under the committed code and fixtures. This test reruns
all four documented protocols and compares every per-strategy and pooled Sharpe
recorded in the document.

If the probe grids, fixtures, or walk_forward.py change, update the document
and these expectations together. The probe writes no results/*.json and changes
no published number. The full four-protocol probe takes ~110 s in a single
module-scoped run.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
PROBE = SKILL_DIR / "tests" / "_probe_panel_walk_forward_warmup_dilution.py"
TOL = 1e-4

# Values recorded in PANEL_WARMUP_DILUTION_PROBE.md, keyed by protocol.
EXPECTED = {
    (24, 12, 12): {
        "strategies": {
            "cross_sectional_momentum": {"keep": -0.4727, "drop": -0.4832, "warmup": 0.3651},
            "time_series_momentum": {"keep": -0.2852, "drop": -0.2694, "warmup": 0.3442},
            "dual_momentum": {"keep": -0.6419, "drop": -0.7992, "warmup": 0.0671},
        },
        "portfolio": {"keep": -0.5761, "drop": -0.4979, "warmup": 0.2819},
    },
    (36, 12, 12): {
        "strategies": {
            "cross_sectional_momentum": {"keep": -0.1116, "drop": -0.0967, "warmup": 1.6518},
            "time_series_momentum": {"keep": 0.1064, "drop": 0.2621, "warmup": 1.3902},
            "dual_momentum": {"keep": 0.0936, "drop": 0.2326, "warmup": 1.2323},
        },
        "portfolio": {"keep": 0.0440, "drop": 0.1326, "warmup": 1.4213},
    },
    (18, 12, 12): {
        "strategies": {
            "cross_sectional_momentum": {"keep": -0.4760, "drop": -0.5003, "warmup": 0.3084},
            "time_series_momentum": {"keep": 0.1056, "drop": 0.2795, "warmup": 0.3680},
            "dual_momentum": {"keep": 0.1228, "drop": 0.2628, "warmup": 0.2311},
        },
        "portfolio": {"keep": -0.0795, "drop": -0.1266, "warmup": 0.3307},
    },
    (30, 12, 12): {
        "strategies": {
            "cross_sectional_momentum": {"keep": -0.0228, "drop": 0.0100, "warmup": 0.5518},
            "time_series_momentum": {"keep": 0.8362, "drop": 1.3235, "warmup": 0.5272},
            "dual_momentum": {"keep": 0.8238, "drop": 1.2683, "warmup": 0.4293},
        },
        "portfolio": {"keep": 0.6451, "drop": 0.5526, "warmup": 0.5403},
    },
}


def _load_probe():
    spec = importlib.util.spec_from_file_location(
        "panel_warmup_probe_doc_freshness", PROBE
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def probe_results():
    probe = _load_probe()
    results = {
        protocol: {
            name: probe._run_strategy_protocol(name, grid, protocol)
            for name, grid in probe.STRATEGY_GRIDS.items()
        }
        for protocol in EXPECTED
    }
    return probe, results


def _portfolio(probe, results, variant):
    import pandas as pd

    cols = [
        r[f"{variant}_series"]
        for r in results.values()
        if r.get(f"{variant}_series") is not None and len(r[f"{variant}_series"]) > 0
    ]
    port = pd.concat(cols, axis=1).mean(axis=1)
    keep_cols = [
        r["keep_series"]
        for r in results.values()
        if r.get("keep_series") is not None and len(r["keep_series"]) > 0
    ]
    ann = probe._annualization_factor(pd.concat(keep_cols).index)
    return probe._sharpe(port, ann)


@pytest.mark.parametrize(
    "protocol,strategy,variant,expected",
    [
        (protocol, strategy, variant, expected)
        for protocol, block in EXPECTED.items()
        for strategy, variants in block["strategies"].items()
        for variant, expected in variants.items()
    ],
)
def test_strategy_sharpe_matches_document(
    probe_results, protocol, strategy, variant, expected
):
    probe, results = probe_results
    actual = results[protocol][strategy][f"sharpe_{variant}"]
    assert actual == pytest.approx(expected, abs=TOL), (
        f"{protocol} {strategy} {variant} Sharpe {actual:.6f} != document "
        f"{expected:.4f}; update PANEL_WARMUP_DILUTION_PROBE.md and this test "
        "together"
    )


@pytest.mark.parametrize(
    "protocol,variant,expected",
    [
        (protocol, variant, expected)
        for protocol, block in EXPECTED.items()
        for variant, expected in block["portfolio"].items()
    ],
)
def test_portfolio_sharpe_matches_document(
    probe_results, protocol, variant, expected
):
    probe, results = probe_results
    actual = _portfolio(probe, results[protocol], variant)
    assert actual == pytest.approx(expected, abs=TOL), (
        f"{protocol} pooled portfolio {variant} Sharpe {actual:.6f} != document "
        f"{expected:.4f}; update PANEL_WARMUP_DILUTION_PROBE.md and this test "
        "together"
    )