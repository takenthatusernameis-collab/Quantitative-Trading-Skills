#!/usr/bin/env python3
"""Regression guard: the committed hypothesis record matches a fresh root-script run.

``simple_momentum_hypothesis.py`` is the actively maintained generator for
``results/simple_momentum_hypothesis.json``. The committed record must not
silently lag the generator: re-running the script with ``--output-json`` to a
temp path must reproduce every field except the allowlisted wall-clock
``generated_at`` stamp.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
ROOT_SCRIPT = REPO_ROOT / "simple_momentum_hypothesis.py"
COMMITTED_RECORD = REPO_ROOT / "results" / "simple_momentum_hypothesis.json"


def _load(path):
    with path.open() as f:
        return json.load(f)


def test_committed_record_matches_root_script_modulo_generated_at(tmp_path):
    """The committed record equals a fresh root-script run modulo generated_at."""
    with tempfile.TemporaryDirectory() as tmpdir:
        fresh_path = Path(tmpdir) / "record.json"
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT_SCRIPT),
                "--output-json",
                str(fresh_path),
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"root script failed: {result.stderr}"

        committed = _load(COMMITTED_RECORD)
        fresh = _load(fresh_path)
        committed.pop("generated_at", None)
        fresh.pop("generated_at", None)

    assert committed.get("metrics", {}).get("train_val_test_split") is not None, (
        "committed record predates the metrics.train_val_test_split block; "
        "regenerate it with the root script or pin the legacy schema explicitly"
    )
    assert committed == fresh, (
        "committed results/simple_momentum_hypothesis.json drifted from a fresh "
        "root-script run (all fields except generated_at must match)"
    )