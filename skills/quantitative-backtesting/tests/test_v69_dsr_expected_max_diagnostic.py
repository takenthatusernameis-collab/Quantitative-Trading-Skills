#!/usr/bin/env python3
"""Regression guard for the V69 DSR corrected-expected-max diagnostic result.

Pre-registration: NEXT_DIRECTION_PREREGISTRATION_V69.md (locked before
the measurement).

The guard:
1. validates the committed results JSON's design constants against the
   pre-registered design (T/N grids, M by N, master seed, alpha, 16 fixed
   cells, the three C1/C2/C3 variant blocks per cell, primary/exploratory
   roles);
2. recomputes every Wilson 95% interval from the recorded counts for every
   variant block and checks it matches the stored interval;
3. independently re-applies the locked CONSERVATIVE / INFLATED /
   CONSISTENT_WITH_NOMINAL classification rule to every variant block;
4. recomputes the per-variant descriptive summary (counts, max size, max
   Wilson high, any-inflated) from the cells and checks it matches;
5. reruns a locked subset (cells 0,1,2,3,15) with locked seeds via the
   runner's --indices mode and asserts exact reproduction (1e-12) of every
   block field.

It does not assert that any variant is near nominal; it asserts the recorded
sizes and the pre-registered descriptive rule. C1 is uniformly conservative,
while C2/C3 show inflation in some cells — those are reported findings, not
failures of this guard.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

SKILLS_DIR = Path(__file__).resolve().parent.parent
RESULTS = SKILLS_DIR / "results" / "v69_dsr_expected_max_diagnostic.json"
RUNNER = SKILLS_DIR / "scripts" / "v69_dsr_expected_max_diagnostic.py"

T_VALUES = [250, 500, 1000, 2500]
N_VALUES = [5, 20, 100, 1000]
M_BY_N = {5: 2000, 20: 2000, 100: 2000, 1000: 500}
MASTER_SEED = 20261228
ALPHA = 0.10
WILSON_Z = 1.959963984540054
N_CELLS = 16
VARIANTS = ("C1", "C2", "C3")
EXPLORATORY_N = {1000}
PRIMARY_INDICES = {i for i in range(N_CELLS) if N_VALUES[i % len(N_VALUES)] not in EXPLORATORY_N}
CELL_ORDER = [(t, n) for t in T_VALUES for n in N_VALUES]
SUBSET_INDICES = [0, 1, 2, 3, 15]


def _wilson(k: int, n: int, z: float = WILSON_Z) -> Tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _classify(low: float, high: float, nominal: float = ALPHA) -> str:
    if high < nominal:
        return "CONSERVATIVE"
    if low > nominal:
        return "INFLATED"
    return "CONSISTENT_WITH_NOMINAL"


def _load() -> dict:
    assert RESULTS.is_file(), f"missing results artifact: {RESULTS}"
    return json.loads(RESULTS.read_text())


def test_results_json_design_and_cells():
    data = _load()
    assert data["line"] == "V69"
    assert data["subset"] is False
    assert data["overall"] is None
    design = data["design"]
    assert design["t_observations"] == T_VALUES
    assert design["n_trials"] == N_VALUES
    assert design["m_replications_by_n_trials"] == {str(k): v for k, v in M_BY_N.items()}
    assert design["alpha"] == ALPHA
    assert design["master_seed"] == MASTER_SEED
    assert design["annualized_vol"] == 0.10
    assert design["risk_free_rate"] == 0.0
    assert design["annualization_factor"] == 252.0
    assert set(design["variants"]) == set(VARIANTS)
    assert design["exploratory_n_trials"] == sorted(EXPLORATORY_N)
    assert len(data["cells"]) == N_CELLS

    seen = set()
    for idx, cell in enumerate(data["cells"]):
        assert cell["cell_index"] == idx
        assert (cell["t_observations"], cell["n_trials"]) == CELL_ORDER[idx]
        assert cell["m_replications"] == M_BY_N[cell["n_trials"]]
        assert cell["is_primary"] == (cell["n_trials"] not in EXPLORATORY_N)
        key = (cell["t_observations"], cell["n_trials"])
        assert key not in seen, f"duplicate cell: {key}"
        seen.add(key)
        assert set(cell["blocks"].keys()) == set(VARIANTS), cell
        for variant, block in cell["blocks"].items():
            assert block["variant"] == variant
            assert 0 <= block["rejections"] <= cell["m_replications"]
            assert 0.0 <= block["empirical_size"] <= 1.0
            assert block["empirical_size"] == block["rejections"] / cell["m_replications"]
            assert block["classification"] in {
                "CONSERVATIVE",
                "INFLATED",
                "CONSISTENT_WITH_NOMINAL",
            }


def test_wilson_intervals_recompute_from_counts():
    data = _load()
    for cell in data["cells"]:
        n = cell["m_replications"]
        for variant in VARIANTS:
            block = cell["blocks"][variant]
            k = block["rejections"]
            low, high = _wilson(k, n)
            assert math.isclose(block["wilson95_low"], low, rel_tol=0, abs_tol=1e-12), (
                cell,
                variant,
            )
            assert math.isclose(block["wilson95_high"], high, rel_tol=0, abs_tol=1e-12), (
                cell,
                variant,
            )
            assert math.isclose(block["empirical_size"], k / n, rel_tol=0, abs_tol=0), (
                cell,
                variant,
            )


def test_classification_follows_locked_rule():
    data = _load()
    for cell in data["cells"]:
        for variant in VARIANTS:
            block = cell["blocks"][variant]
            expected = _classify(block["wilson95_low"], block["wilson95_high"])
            assert block["classification"] == expected, (cell, variant)


def test_summary_matches_cells():
    data = _load()
    for variant in VARIANTS:
        classes = [c["blocks"][variant]["classification"] for c in data["cells"]]
        sizes = [c["blocks"][variant]["empirical_size"] for c in data["cells"]]
        highs = [c["blocks"][variant]["wilson95_high"] for c in data["cells"]]
        lows = [c["blocks"][variant]["wilson95_low"] for c in data["cells"]]
        summary = data["summary"][variant]
        assert summary["variant"] == variant
        assert summary["n_cells"] == N_CELLS
        assert summary["n_conservative"] == sum(c == "CONSERVATIVE" for c in classes)
        assert summary["n_inflated"] == sum(c == "INFLATED" for c in classes)
        assert (
            summary["n_consistent_with_nominal"]
            == sum(c == "CONSISTENT_WITH_NOMINAL" for c in classes)
        )
        assert math.isclose(summary["max_empirical_size"], max(sizes), rel_tol=0, abs_tol=0)
        assert math.isclose(summary["max_wilson95_high"], max(highs), rel_tol=0, abs_tol=1e-12)
        assert math.isclose(summary["min_wilson95_low"], min(lows), rel_tol=0, abs_tol=1e-12)
        assert summary["any_inflated"] == any(c == "INFLATED" for c in classes)
        assert summary["classification_counts"]["CONSERVATIVE"] == sum(
            c == "CONSERVATIVE" for c in classes
        )
        assert summary["classification_counts"]["INFLATED"] == sum(c == "INFLATED" for c in classes)
        assert summary["classification_counts"]["CONSISTENT_WITH_NOMINAL"] == sum(
            c == "CONSISTENT_WITH_NOMINAL" for c in classes
        )


def test_locked_subset_reproduces_with_locked_seeds():
    data = _load()
    by_index = {c["cell_index"]: c for c in data["cells"]}
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "v69_subset.json"
        proc = subprocess.run(
            [
                sys.executable,
                str(RUNNER),
                "--indices",
                ",".join(str(i) for i in SUBSET_INDICES),
                "--output",
                str(out),
            ],
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert proc.returncode == 0, proc.stderr[-4000:]
        rerun = json.loads(out.read_text())

    assert rerun["subset"] is True
    assert rerun["overall"] is None
    assert {c["cell_index"] for c in rerun["cells"]} == set(SUBSET_INDICES)
    for idx in SUBSET_INDICES:
        expected = by_index[idx]
        actual = next(c for c in rerun["cells"] if c["cell_index"] == idx)
        for field in (
            "t_observations",
            "n_trials",
            "m_replications",
            "is_primary",
            "expected_max_sharpe",
            "sd_max_sharpe",
        ):
            assert math.isclose(actual[field], expected[field], rel_tol=0, abs_tol=1e-12), (
                idx,
                field,
            )
        for variant in VARIANTS:
            exp_block = expected["blocks"][variant]
            act_block = actual["blocks"][variant]
            for field in (
                "rejections",
                "empirical_size",
                "wilson95_low",
                "wilson95_high",
                "median_p_value",
                "min_p_value",
            ):
                assert math.isclose(
                    act_block[field], exp_block[field], rel_tol=0, abs_tol=1e-12
                ), (idx, variant, field)
            assert act_block["classification"] == exp_block["classification"], (
                idx,
                variant,
            )


TEST_REGISTRY = [
    ("test_results_json_design_and_cells", test_results_json_design_and_cells),
    ("test_wilson_intervals_recompute_from_counts", test_wilson_intervals_recompute_from_counts),
    ("test_classification_follows_locked_rule", test_classification_follows_locked_rule),
    ("test_summary_matches_cells", test_summary_matches_cells),
    ("test_locked_subset_reproduces_with_locked_seeds", test_locked_subset_reproduces_with_locked_seeds),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            import traceback

            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
