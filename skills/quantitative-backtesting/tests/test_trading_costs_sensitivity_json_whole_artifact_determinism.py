#!/usr/bin/env python3
"""Slow whole-artifact determinism guard for the committed trading_costs_sensitivity.json.

Regenerates the full example to a temp path via its own CLI (default grids,
seed=42 data, MC_SEED=42) and asserts byte identity and deep equality of the
entire JSON against the committed artifact. This locks reproducibility of the
committed measurement: any change to the example's grids, seed, cost logic, or
Monte Carlo without regenerating the artifact fails this guard, and any
serialization/formatting change that only survives a re-pretty-print is caught
too.

Runtime: ~75s (full production grids). A slow, occasionally-run guard, not part
of the fast focused slice. Data is synthetic; no profitability claim is made.
"""

import json
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
EXAMPLE = SKILLS_DIR / "examples" / "trading_costs_robustness_example.py"
COMMITTED_JSON = (
    SKILLS_DIR
    / "examples"
    / "example_output"
    / "trading_costs_robustness"
    / "trading_costs_sensitivity.json"
)


def _regenerate_to_tmp():
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "trading_costs_sensitivity.json"
        proc = subprocess.run(
            [sys.executable, str(EXAMPLE), "--output", str(out)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise AssertionError(
                "example run failed (exit %d)\nSTDOUT:\n%s\nSTDERR:\n%s"
                % (proc.returncode, proc.stdout, proc.stderr)
            )
        return out.read_bytes()


def _load_committed_bytes():
    return COMMITTED_JSON.read_bytes()


def _json_loads(raw):
    return json.loads(raw)


def test_whole_artifact_matches_committed_regeneration():
    committed_bytes = _load_committed_bytes()
    regenerated_bytes = _regenerate_to_tmp()
    committed = _json_loads(committed_bytes)
    regenerated = _json_loads(regenerated_bytes)

    assert regenerated_bytes == committed_bytes, (
        "regenerated trading_costs_sensitivity.json is not byte-identical to the "
        "committed artifact; regenerate the committed file with the seeded example "
        "or the example changed without regenerating"
    )
    assert regenerated == committed, (
        "regenerated trading_costs_sensitivity.json differs from the committed "
        "artifact; regenerate the committed file with the seeded example, or the "
        "example changed without regenerating"
    )


TEST_REGISTRY = [
    (
        "test_whole_artifact_matches_committed_regeneration",
        test_whole_artifact_matches_committed_regeneration,
    ),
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
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
