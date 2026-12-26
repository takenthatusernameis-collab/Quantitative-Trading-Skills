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
import json
from pathlib import Path

import pytest

SKILL_DIR = Path(__file__).resolve().parent.parent
PROBE = SKILL_DIR / "tests" / "_probe_panel_walk_forward_warmup_dilution.py"
TOL = 1e-4

# Expected keep/drop/warmup Sharpe values, keyed by protocol.
# Loaded from the committed probe snapshot PANEL_WARMUP_DILUTION_PROBE_EXPECTED.json
# (regenerated together with PANEL_WARMUP_DILUTION_PROBE.md when the probe changes).
EXPECTED_JSON = SKILL_DIR / "PANEL_WARMUP_DILUTION_PROBE_EXPECTED.json"


def _protocol_from_key(key):
    return tuple(int(part) for part in key.split("_"))


def _load_expected():
    raw = json.loads(EXPECTED_JSON.read_text())
    expected = {}
    for key, block in raw.items():
        protocol = _protocol_from_key(key)
        expected[protocol] = {
            "strategies": {
                name: {"keep": v["keep"], "drop": v["drop"], "warmup": v["warmup"]}
                for name, v in block["strategies"].items()
            },
            "portfolio": {
                "keep": block["portfolio"]["keep"],
                "drop": block["portfolio"]["drop"],
                "warmup": block["portfolio"]["warmup"],
            },
        }
    return expected


EXPECTED = _load_expected()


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