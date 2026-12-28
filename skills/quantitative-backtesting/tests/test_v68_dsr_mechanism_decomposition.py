#!/usr/bin/env python3
"""Regression guard for the V68 mechanism-decomposition result.

Pre-registration: NEXT_DIRECTION_PREREGISTRATION_V68.md (definitive, locked before
the measurement).

The guard:
1. validates the committed results JSON's design constants, the overall claim, and
   the exact H3 failure pattern (four degenerate zero-count N=1000 full-grid cells);
2. independently recomputes the theory formulas and every H1-H4 row/flag from the
   committed JSON, including the zero-count binomial-SE rule;
3. reruns full-grid cell 3 (T=500, N=1000, M=500) with the locked seeds through the
   runner CLI and asserts exact reproduction of the committed cell;
4. reruns validation position 3 (T=500, N=1000, M=5000, seed offset 3000) and
   asserts exact reproduction.

Tests 3 and 4 are the reproduction checks required by pre-registration section 5;
the previous committed guard was claim-only and did not rerun any simulation.
The guard does not assert that the DSR is near nominal; H3 is expected to fail only
on the degenerate zero-count N=1000 cells. The measured result is a mechanism
diagnosis, not a trading or profitability verdict.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from scipy import special

SKILLS_DIR = Path(__file__).resolve().parent.parent
RESULT = SKILLS_DIR / "results" / "v68_dsr_mechanism_decomposition.json"
RUNNER = SKILLS_DIR / "scripts" / "v68_dsr_mechanism_decomposition.py"

T_VALUES = [250, 500, 1000, 2500]
N_VALUES = [5, 20, 100, 1000]
M_BY_N = {5: 2000, 20: 2000, 100: 2000, 1000: 500}
VALIDATION_M = {
    0: (0, 500, 5, 20000),
    1: (1, 500, 20, 20000),
    2: (2, 500, 100, 20000),
    3: (3, 500, 1000, 5000),
    4: (4, 250, 5, 20000),
    5: (12, 2500, 5, 20000),
}
MASTER_SEED = 20261228
VALIDATION_SEED_OFFSET = 3000
ALPHA = 0.10
TOL = 1e-12


def _load() -> Dict[str, Any]:
    return json.loads(RESULT.read_text())


def _close(actual: float, expected: float, label: str, abs_tol: float = TOL) -> None:
    assert math.isclose(
        float(actual), float(expected), rel_tol=0.0, abs_tol=abs_tol
    ), f"{label}: {actual!r} != {expected!r} (abs_tol={abs_tol})"


def _assert_block(actual: Dict[str, Any], expected: Dict[str, Any], label: str) -> None:
    assert set(actual) == set(expected), f"{label}: keys differ {set(actual) ^ set(expected)}"
    for key in actual:
        a, e = actual[key], expected[key]
        if isinstance(e, bool) or isinstance(a, bool):
            assert a == e, f"{label}.{key}: {a!r} != {e!r}"
        elif isinstance(e, (int, float)):
            _close(a, e, f"{label}.{key}")
        else:
            assert a == e, f"{label}.{key}: {a!r} != {e!r}"


def _assert_full_cell(actual: Dict[str, Any], expected: Dict[str, Any], label: str) -> None:
    for key in ("cell_index", "t_observations", "n_trials", "m_replications", "is_primary_e1"):
        assert key in actual and key in expected, f"{label}: missing {key}"
        assert actual[key] == expected[key], f"{label}.{key}: {actual[key]!r} != {expected[key]!r}"
    _assert_block(actual["e1"], expected["e1"], f"{label}.e1")
    for key in ("z_mean", "z_sd", "max_sigma_mean", "max_sigma_sd"):
        _close(actual[key], expected[key], f"{label}.{key}")


def _assert_validation_cell(
    actual: Dict[str, Any], expected: Dict[str, Any], label: str
) -> None:
    for key in ("validation_position", "full_cell_index", "t_observations", "n_trials", "m_replications"):
        assert key in actual and key in expected, f"{label}: missing {key}"
        assert actual[key] == expected[key], f"{label}.{key}: {actual[key]!r} != {expected[key]!r}"
    _assert_block(actual["e1"], expected["e1"], f"{label}.e1")
    for key in ("z_mean", "z_sd", "max_sigma_mean", "max_sigma_sd"):
        _close(actual[key], expected[key], f"{label}.{key}")


def _run_subset(
    full_indices: list[int],
    validation_indices: list[int],
    skip_full: bool,
    skip_validation: bool,
    tmp_path: Path,
) -> Dict[str, Any]:
    out = tmp_path / "v68_subset.json"
    cmd = [
        sys.executable,
        str(RUNNER),
        "--output",
        str(out),
    ]
    if full_indices:
        cmd += ["--full-indices", ",".join(str(i) for i in full_indices)]
    if validation_indices:
        cmd += ["--validation-indices", ",".join(str(i) for i in validation_indices)]
    if skip_full:
        cmd.append("--skip-full-grid")
    if skip_validation:
        cmd.append("--skip-validation")
    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    assert proc.returncode == 0, f"runner failed:\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    assert out.exists(), f"runner did not write {out}"
    return json.loads(out.read_text())


def _within_4se(row: Dict[str, Any]) -> bool:
    diff = abs(row["simulated_size"] - row["predicted_theory_size"])
    assert math.isclose(row["abs_diff"], diff, rel_tol=0.0, abs_tol=1e-15), (
        f"abs_diff mismatch: {row['abs_diff']!r} != {diff!r}"
    )
    se = row["binomial_se"]
    return (diff <= 4.0 * se) if se > 0.0 else (diff == 0.0)


def test_v68_design_and_claim() -> None:
    d = _load()
    design = d["design"]
    assert design["t_observations"] == T_VALUES
    assert design["n_trials"] == N_VALUES
    assert design["m_replications_by_n_trials_full_grid"] == {
        str(n): m for n, m in M_BY_N.items()
    }
    assert design["validation_m_replications"] == {
        str(pos): {
            "full_cell_index": full_idx,
            "t_observations": t_obs,
            "n_trials": n_trials,
            "m_replications": m,
        }
        for pos, (full_idx, t_obs, n_trials, m) in VALIDATION_M.items()
    }
    assert design["alpha"] == ALPHA
    assert design["master_seed"] == MASTER_SEED
    assert design["validation_seed_offset"] == VALIDATION_SEED_OFFSET
    assert len(d["theory"]) == 16
    assert len(d["full_grid"]) == 16
    assert len(d["validation"]) == 6

    overall = d["overall"]
    assert overall["claim"] == "PARTIAL_MECHANISM"
    assert overall["H1a_sr_bias_at_least_0_25"] is True
    assert overall["H1b_z_mean_within_0_10"] is True
    assert overall["H2a_sd_max_below_1"] is True
    assert overall["H2b_z_sd_within_0_05"] is True
    assert overall["H4a_n5_theoretical_t_spread_below_0_0001"] is True
    assert overall["H4b_n5_full_grid_within_4se"] is True
    assert overall["H4c_n5_validation_within_4se"] is True

    # H3 fails only on the four degenerate zero-count N=1000 full-grid cells.
    false_rows = [r for r in overall["h3_rows"] if not r["within_4se"]]
    assert len(false_rows) == 4
    assert all(r["n_trials"] == 1000 for r in false_rows)
    assert all(r["simulated_size"] == 0.0 for r in false_rows)
    assert all(r["binomial_se"] == 0.0 for r in false_rows)
    assert {r["cell_index"] for r in false_rows if r["scope"] == "full_grid"} == {3, 7, 11, 15}
    assert all(r["scope"] == "full_grid" for r in false_rows)


def test_v68_theory_and_decision_recompute() -> None:
    d = _load()
    theory = d["theory"]
    overall = d["overall"]

    for t in theory:
        n = t["n_trials"]
        tt = t["t_observations"]
        tf = math.sqrt((tt - 1) / tt)
        _close(t["analytic_sr_sigma"], math.sqrt(2.0 * math.log(n)), f"theory[{n},{tt}].analytic_sr_sigma")
        _close(
            t["sr_bias_sigma"],
            t["analytic_sr_sigma"] - t["e_max_normal"],
            f"theory[{n},{tt}].sr_bias_sigma",
        )
        _close(t["z_mean_pred"], -t["sr_bias_sigma"] * tf, f"theory[{n},{tt}].z_mean_pred")
        _close(t["z_sd_pred"], t["sd_max_normal"] * tf, f"theory[{n},{tt}].z_sd_pred")
        _close(
            t["theory_size"],
            -math.expm1(n * float(special.log_ndtr(t["threshold"]))),
            f"theory[{n},{tt}].theory_size",
        )
        _close(t["e_max_normal_grid"], t["e_max_normal"], f"theory[{n},{tt}].e_max_normal_grid")
        _close(t["sd_max_normal_grid"], t["sd_max_normal"], f"theory[{n},{tt}].sd_max_normal_grid")
        assert t["moment_quadrature_grid_agreement"] <= 1e-8

    n5_sizes = sorted(t["theory_size"] for t in theory if t["n_trials"] == 5)
    h4a_spread = n5_sizes[-1] - n5_sizes[0]
    _close(overall["h4a_n5_theory_spread"], h4a_spread, "h4a spread")
    assert overall["H4a_n5_theoretical_t_spread_below_0_0001"] == (h4a_spread < 0.0001)

    for row in overall["h1b_rows"]:
        diff = abs(row["observed_z_mean"] - row["predicted_z_mean"])
        _close(row["abs_diff"], diff, f"h1b row {row['validation_position']} abs_diff")
        assert row["pass"] == (diff <= 0.10)
    for row in overall["h2b_rows"]:
        diff = abs(row["observed_z_sd"] - row["predicted_z_sd"])
        _close(row["abs_diff"], diff, f"h2b row {row['validation_position']} abs_diff")
        assert row["pass"] == (diff <= 0.05)
    for row in overall["h3_rows"] + overall["h4b_rows"] + overall["h4c_rows"]:
        assert row["within_4se"] == _within_4se(row), f"row within_4se mismatch: {row}"

    assert overall["H1b_z_mean_within_0_10"] == all(r["pass"] for r in overall["h1b_rows"])
    assert overall["H2b_z_sd_within_0_05"] == all(r["pass"] for r in overall["h2b_rows"])
    assert overall["H3_full_grid_and_validation_within_4se"] == all(
        r["within_4se"] for r in overall["h3_rows"]
    )
    assert overall["H4b_n5_full_grid_within_4se"] == all(
        r["within_4se"] for r in overall["h4b_rows"]
    )
    assert overall["H4c_n5_validation_within_4se"] == all(
        r["within_4se"] for r in overall["h4c_rows"]
    )
    assert overall["H1a_sr_bias_at_least_0_25"] == all(
        t["sr_bias_sigma"] >= 0.25 for t in theory
    )
    assert overall["H2a_sd_max_below_1"] == all(t["sd_max_normal"] < 1.0 for t in theory)
    assert overall["H4a_n5_theoretical_t_spread_below_0_0001"] == (h4a_spread < 0.0001)
    assert overall["claim"] == "PARTIAL_MECHANISM"


def test_v68_reproduction_full_grid_n1000(tmp_path: Path) -> None:
    d = _load()
    out = _run_subset([3], [], skip_full=False, skip_validation=True, tmp_path=tmp_path)
    assert out["subset"]["full_grid"] is True
    assert out["subset"]["validation"] is False
    assert len(out["full_grid"]) == 1
    assert len(out["validation"]) == 0
    assert len(out["theory"]) == 16
    _assert_full_cell(out["full_grid"][0], d["full_grid"][3], "full-grid cell 3")
    assert out["v67_cross_check"][0]["matches_v67"] is True


def test_v68_reproduction_validation_n1000(tmp_path: Path) -> None:
    d = _load()
    out = _run_subset([], [3], skip_full=True, skip_validation=False, tmp_path=tmp_path)
    assert out["subset"]["full_grid"] is False
    assert out["subset"]["validation"] is True
    assert len(out["full_grid"]) == 0
    assert len(out["validation"]) == 1
    assert len(out["theory"]) == 16
    _assert_validation_cell(out["validation"][0], d["validation"][3], "validation position 3")