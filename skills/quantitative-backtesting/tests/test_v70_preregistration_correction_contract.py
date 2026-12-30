#!/usr/bin/env python3
"""Contract guard for the V70 V69-text correction pre-registration.

V70 is a documentation correction, not a new measurement. This guard checks that
it pins the corrected ascending V69 cell order, the corrected annualized C3
formula, and the frozen V69 artifact hashes, and that it explicitly withholds
execution authorization. It makes no claim about any V69 result.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
V70 = REPO_ROOT / "NEXT_DIRECTION_PREREGISTRATION_V70.md"
V69_PREREG = REPO_ROOT / "NEXT_DIRECTION_PREREGISTRATION_V69.md"
V69_RUNNER = SKILLS_DIR / "scripts" / "v69_dsr_expected_max_diagnostic.py"
V69_RESULTS = SKILLS_DIR / "results" / "v69_dsr_expected_max_diagnostic.json"
V69_GUARD = SKILLS_DIR / "tests" / "test_v69_dsr_expected_max_diagnostic.py"

V69_PREREG_SHA256 = "f883007d64bc2dfb53dea4d81e7e67a2b06366f43d65aab9f40f46835d777fdf"
V69_RUNNER_SHA256 = "2f0baae15bd69409fdc6d25cd24f0b20146f4adc43177d1064d05087cce40e4a"
V69_RESULTS_SHA256 = "6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4"
V69_GUARD_SHA256 = "302e13adfa6ba43d4c28cfe3e4f18a44cc8c4f62ca93ff3750b6196b1dda80ac"

CELL_ROW_RE = re.compile(
    r"^\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*(primary|exploratory)\s*\|\s*(\d+)\s*\|\s*$",
    re.MULTILINE,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _v70_text() -> str:
    assert V70.is_file(), f"missing V70 pre-registration: {V70}"
    return V70.read_text()


def _parsed_cells() -> list[tuple[int, int, int, str, int]]:
    rows = [
        (int(index), int(t), int(n), role, int(m))
        for index, t, n, role, m in CELL_ROW_RE.findall(_v70_text())
    ]
    assert len(rows) == 16, f"expected 16 cell rows, found {len(rows)}"
    return rows


def test_v70_is_a_correction_with_no_measurement_or_execution_authorization():
    text = _v70_text()
    assert "CORRECTION PRE-REGISTRATION" in text
    assert "does not authorize execution" in text
    assert "reports no V70 measurement" in text
    assert "no V70 measurement" in text


def test_v70_cell_order_is_ascending_t_and_inner_n():
    rows = _parsed_cells()
    expected = [
        (index, t, n, role, m)
        for index, (t, n, role, m) in enumerate(
            [
                (250, 5, "primary", 2000),
                (250, 20, "primary", 2000),
                (250, 100, "primary", 2000),
                (250, 1000, "exploratory", 500),
                (500, 5, "primary", 2000),
                (500, 20, "primary", 2000),
                (500, 100, "primary", 2000),
                (500, 1000, "exploratory", 500),
                (1000, 5, "primary", 2000),
                (1000, 20, "primary", 2000),
                (1000, 100, "primary", 2000),
                (1000, 1000, "exploratory", 500),
                (2500, 5, "primary", 2000),
                (2500, 20, "primary", 2000),
                (2500, 100, "primary", 2000),
                (2500, 1000, "exploratory", 500),
            ]
        )
    ]
    assert rows == expected


def test_v70_uses_annualized_c3_and_marks_sqrt_t_form_invalid():
    text = _v70_text()
    assert "p = 1 - Phi(SR_annualized)^N" in text
    assert "is **not** used and is invalid when `T != 252`" in text


def test_v70_does_not_edit_frozen_v69_artifacts():
    assert _sha256(V69_PREREG) == V69_PREREG_SHA256
    assert _sha256(V69_RUNNER) == V69_RUNNER_SHA256
    assert _sha256(V69_RESULTS) == V69_RESULTS_SHA256
    assert _sha256(V69_GUARD) == V69_GUARD_SHA256
