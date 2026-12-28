#!/usr/bin/env python3
"""Regression guard for the V67 DSR conservatism-calibration result.

Pre-registration: NEXT_DIRECTION_PREREGISTRATION_V67.md (definitive, locked before
the valid measurement).

The guard:
1. validates the committed results JSON's design constants against the pre-registered
   design (T/N grids, M by N, master seed, alpha, 16 fixed cells, E1 primary/exploratory
   roles, E2 exploratory-only);
2. recomputes every Wilson 95% interval from the recorded counts for every E1 and E2
   block and checks it matches the stored interval;
3. independently re-applies the per-cell E1 classification rule and verifies E2 is never
   classified pass/fail;
4. recomputes the overall primary claim and summary counts from the 12 primary E1 cells;
5. checks that cells 0-3 E1 reproduce V66's E1 cells at T=500, N=5/20/100/1000 exactly;
6. reruns a locked subset (cells 0,1,2,3,15) with locked seeds via the runner and asserts
   exact reproduction (1e-12).

It does not assert that the DSR is near nominal; it asserts the recorded size and the
pre-registered closeness-to-nominal rule. The measured result is uniformly conservative,
which is a reported finding, not a failure of this guard.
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
RESULTS = SKILLS_DIR / "results" / "v67_dsr_size_calibration.json"
V66_RESULTS = SKILLS_DIR / "results" / "v66_dsr_size_calibration.json"
RUNNER = SKILLS_DIR / "scripts" / "v67_dsr_size_calibration.py"

T_VALUES = [250, 500, 1000, 2500]
N_VALUES = [5, 20, 100, 1000]
M_BY_N = {5: 2000, 20: 2000, 100: 2000, 1000: 500}
MASTER_SEED = 20261228
ALPHA = 0.10
N_CELLS = 16
PRIMARY_E1_INDICES = {0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14}
CELL_ORDER = [
    (500, 5),
    (500, 20),
    (500, 100),
    (500, 1000),
    (250, 5),
    (250, 20),
    (250, 100),
    (250, 1000),
    (1000, 5),
    (1000, 20),
    (1000, 100),
    (1000, 1000),
    (2500, 5),
    (2500, 20),
    (2500, 100),
    (2500, 1000),
]
SUBSET_INDICES = [0, 1, 2, 3, 15]


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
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


def _cell_blocks(cell: dict) -> List[Tuple[str, dict, int]]:
    return [
        (cell["e1"]["estimator"], cell["e1"], cell["m_replications"]),
        (cell["e2"]["estimator"], cell["e2"], cell["m_replications"]),
    ]


def test_results_json_design_and_cells():
    data = _load()
    assert data["line"] == "V67"
    design = data["design"]
    assert design["t_observations"] == T_VALUES
    assert design["n_trials"] == N_VALUES
    assert design["m_replications_by_n_trials"] == {str(k): v for k, v in M_BY_N.items()}
    assert design["alpha"] == ALPHA
    assert design["master_seed"] == MASTER_SEED
    assert design["annualized_vol"] == 0.10
    assert design["risk_free_rate"] == 0.0
    assert design["annualization_factor"] == 252.0
    assert design["primary_e1_indices"] == sorted(PRIMARY_E1_INDICES)
    assert len(data["cells"]) == N_CELLS
    assert data["subset"] is False
    assert data["overall"] is not None

    seen = set()
    for idx, cell in enumerate(data["cells"]):
        assert cell["cell_index"] == idx
        assert (cell["t_observations"], cell["n_trials"]) == CELL_ORDER[idx]
        assert cell["m_replications"] == M_BY_N[cell["n_trials"]]
        assert cell["is_primary_e1"] == (idx in PRIMARY_E1_INDICES)
        key = (cell["t_observations"], cell["n_trials"])
        assert key not in seen, f"duplicate cell: {key}"
        seen.add(key)
        for _, block, m in _cell_blocks(cell):
            assert 0 <= block["rejections"] <= m
            assert 0.0 <= block["empirical_size"] <= 1.0
            assert block["empirical_size"] == block["rejections"] / m


def test_wilson_intervals_recompute_from_counts():
    data = _load()
    for cell in data["cells"]:
        for _, block, n in _cell_blocks(cell):
            k = block["rejections"]
            low, high = _wilson(k, n)
            assert math.isclose(block["wilson95_low"], low, rel_tol=0, abs_tol=1e-12), cell
            assert math.isclose(block["wilson95_high"], high, rel_tol=0, abs_tol=1e-12), cell


def test_e1_classification_follows_locked_rule_and_e2_is_exploratory():
    data = _load()
    for cell in data["cells"]:
        e1 = cell["e1"]
        expected = _classify(e1["wilson95_low"], e1["wilson95_high"])
        assert e1["classification"] == expected, cell
        assert e1["classification"] in {
            "CONSERVATIVE",
            "INFLATED",
            "CONSISTENT_WITH_NOMINAL",
        }
        e2 = cell["e2"]
        assert e2["classification"] == "EXPLORATORY", cell
        assert e2["estimator"] == "E2"


def test_overall_follows_locked_rule():
    data = _load()
    primary = [c for c in data["cells"] if c["is_primary_e1"]]
    assert len(primary) == 12
    classifications = [c["e1"]["classification"] for c in primary]
    if any(c == "INFLATED" for c in classifications):
        expected_claim = "ANY_INFLATION"
    elif all(c == "CONSERVATIVE" for c in classifications):
        expected_claim = "UNIFORMLY_CONSERVATIVE"
    else:
        expected_claim = "MIXED"

    overall = data["overall"]
    assert overall["claim"] == expected_claim
    assert overall["n_primary_e1_cells"] == 12
    assert overall["n_conservative_primary"] == sum(c == "CONSERVATIVE" for c in classifications)
    assert overall["n_inflated_primary"] == sum(c == "INFLATED" for c in classifications)
    assert overall["n_consistent_primary"] == sum(c == "CONSISTENT_WITH_NOMINAL" for c in classifications)
    assert overall["max_e1_size_all_cells"] == max(c["e1"]["empirical_size"] for c in data["cells"])
    assert overall["max_e1_size_primary_cells"] == max(c["e1"]["empirical_size"] for c in primary)
    assert overall["max_e1_wilson_high_primary_cells"] == max(
        c["e1"]["wilson95_high"] for c in primary
    )


def test_cells_0_3_reproduce_v66_e1_exactly():
    data = _load()
    v66 = json.loads(V66_RESULTS.read_text())
    v66_e1 = {
        c["n_trials"]: c
        for c in v66["cells"]
        if c["distribution"] == "normal" and c["estimator"] == "E1"
    }
    assert set(v66_e1) == {5, 20, 100, 1000}
    for idx in range(4):
        cell = data["cells"][idx]
        assert cell["t_observations"] == 500
        expected = v66_e1[cell["n_trials"]]
        for field in (
            "rejections",
            "empirical_size",
            "wilson95_low",
            "wilson95_high",
            "median_p_value",
            "min_p_value",
        ):
            assert math.isclose(
                cell["e1"][field], expected[field], rel_tol=0, abs_tol=1e-12
            ), (idx, field, cell["e1"][field], expected[field])


def test_locked_subset_reproduces_with_locked_seeds():
    data = _load()
    by_index = {c["cell_index"]: c for c in data["cells"]}
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "v67_subset.json"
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
        for field in ("t_observations", "n_trials", "m_replications", "is_primary_e1"):
            assert actual[field] == expected[field], (idx, field)
        for block_name in ("e1", "e2"):
            for field in (
                "rejections",
                "empirical_size",
                "wilson95_low",
                "wilson95_high",
                "median_p_value",
                "min_p_value",
            ):
                assert math.isclose(
                    actual[block_name][field],
                    expected[block_name][field],
                    rel_tol=0,
                    abs_tol=1e-12,
                ), (idx, block_name, field)
            assert actual[block_name]["classification"] == expected[block_name]["classification"], (
                idx,
                block_name,
            )


TEST_REGISTRY = [
    ("test_results_json_design_and_cells", test_results_json_design_and_cells),
    ("test_wilson_intervals_recompute_from_counts", test_wilson_intervals_recompute_from_counts),
    ("test_e1_classification_follows_locked_rule_and_e2_is_exploratory", test_e1_classification_follows_locked_rule_and_e2_is_exploratory),
    ("test_overall_follows_locked_rule", test_overall_follows_locked_rule),
    ("test_cells_0_3_reproduce_v66_e1_exactly", test_cells_0_3_reproduce_v66_e1_exactly),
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