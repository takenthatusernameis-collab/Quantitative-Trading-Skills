#!/usr/bin/env python3
"""Regression guard for the V66 DSR size-calibration result.

Pre-registration: NEXT_DIRECTION_PREREGISTRATION_V66.md (locked before measurement).

The guard:
1. validates the committed results JSON's design constants against the pre-registered
   design (T=500, alpha=0.10, master seed, 12 cells, size ceiling 0.12);
2. recomputes every Wilson 95% interval from the recorded counts and checks it matches
   the stored interval;
3. independently re-applies the pre-registered decision rule to each primary cell and
   checks the stored classification and the overall primary claim;
4. reruns the three primary cells with the locked seeds via the script's --primary-only
   mode and asserts they reproduce the committed primary cells exactly.

It does not assert that the DSR is well calibrated near 0.10; it asserts the recorded
size and the pre-registered (inflation-only) decision rule. The measured size is far
below nominal, which is a reported finding, not a failure of this guard.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
RESULTS = SKILLS_DIR / "results" / "v66_dsr_size_calibration.json"
RUNNER = SKILLS_DIR / "scripts" / "v66_dsr_size_calibration.py"

T_OBS = 500
ALPHA = 0.10
MASTER_SEED = 20261228
SIZE_MARGIN = 0.12
N_CELLS = 12
PRIMARY_KEYS = {("normal", "E1", 5), ("normal", "E1", 20), ("normal", "E1", 100)}


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _load() -> dict:
    assert RESULTS.is_file(), f"missing results artifact: {RESULTS}"
    return json.loads(RESULTS.read_text())


def test_results_json_design_and_cells():
    data = _load()
    assert data["line"] == "V66"
    design = data["design"]
    assert design["t_observations"] == T_OBS
    assert design["alpha"] == ALPHA
    assert design["master_seed"] == MASTER_SEED
    assert design["size_margin"] == SIZE_MARGIN
    assert design["annualization_factor"] == 252.0
    assert design["risk_free_rate"] == 0.0
    assert len(data["cells"]) == N_CELLS

    seen = set()
    for cell in data["cells"]:
        key = (cell["distribution"], cell["estimator"], cell["n_trials"])
        assert key not in seen, f"duplicate cell: {key}"
        seen.add(key)
        assert cell["m_replications"] > 0
        assert 0 <= cell["rejections"] <= cell["m_replications"]
        assert 0.0 <= cell["empirical_size"] <= 1.0
        assert cell["is_primary"] == (key in PRIMARY_KEYS)
        if cell["is_primary"]:
            assert cell["falsification_ceiling"] == SIZE_MARGIN
        else:
            assert cell["falsification_ceiling"] is None


def test_wilson_intervals_recompute_from_counts():
    data = _load()
    for cell in data["cells"]:
        k, n = cell["rejections"], cell["m_replications"]
        low, high = _wilson(k, n)
        assert math.isclose(cell["wilson95_low"], low, rel_tol=0, abs_tol=1e-12), cell
        assert math.isclose(cell["wilson95_high"], high, rel_tol=0, abs_tol=1e-12), cell
        assert math.isclose(cell["empirical_size"], k / n, rel_tol=0, abs_tol=0), cell


def test_primary_classification_follows_locked_rule():
    data = _load()
    primaries = [c for c in data["cells"] if c["is_primary"]]
    assert len(primaries) == 3
    for cell in primaries:
        expected = "SUPPORTED" if cell["wilson95_high"] <= SIZE_MARGIN else "FALSIFIED"
        assert cell["classification"] == expected, cell
    overall = "SUPPORTED" if all(c["classification"] == "SUPPORTED" for c in primaries) else "FALSIFIED"
    assert data["primary_claim_overall"] == overall

    # Exploratory cells must not be classified as pass/fail.
    for cell in data["cells"]:
        if not cell["is_primary"]:
            assert cell["classification"] == "EXPLORATORY", cell


def test_primary_cells_reproduce_with_locked_seeds():
    data = _load()
    committed = {
        (c["distribution"], c["estimator"], c["n_trials"]): c for c in data["cells"] if c["is_primary"]
    }
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "v66_primary_only.json"
        proc = subprocess.run(
            [sys.executable, str(RUNNER), "--primary-only", "--output", str(out)],
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert proc.returncode == 0, proc.stderr[-4000:]
        rerun = json.loads(out.read_text())

    assert rerun["primary_claim_overall"] == data["primary_claim_overall"]
    assert len(rerun["cells"]) == 3
    for cell in rerun["cells"]:
        key = (cell["distribution"], cell["estimator"], cell["n_trials"])
        assert key in committed, f"unexpected primary cell: {key}"
        expected = committed[key]
        for field in (
            "m_replications",
            "rejections",
            "empirical_size",
            "wilson95_low",
            "wilson95_high",
            "median_p_value",
            "min_p_value",
        ):
            assert math.isclose(cell[field], expected[field], rel_tol=0, abs_tol=1e-12), (
                f"{key} field {field} differs: {cell[field]} != {expected[field]}"
            )
        assert cell["classification"] == expected["classification"], key


def test_no_primary_cell_shows_size_inflation():
    """Pre-registered falsification ceiling: no primary cell may exceed 0.12."""
    data = _load()
    for cell in data["cells"]:
        if cell["is_primary"]:
            assert cell["wilson95_high"] <= SIZE_MARGIN, cell


TEST_REGISTRY = [
    ("test_results_json_design_and_cells", test_results_json_design_and_cells),
    ("test_wilson_intervals_recompute_from_counts", test_wilson_intervals_recompute_from_counts),
    ("test_primary_classification_follows_locked_rule", test_primary_classification_follows_locked_rule),
    ("test_primary_cells_reproduce_with_locked_seeds", test_primary_cells_reproduce_with_locked_seeds),
    ("test_no_primary_cell_shows_size_inflation", test_no_primary_cell_shows_size_inflation),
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