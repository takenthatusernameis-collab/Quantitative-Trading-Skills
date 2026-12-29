#!/usr/bin/env python3
"""Provenance consistency guard for the V69 completion record.

The completion record pins the sha256 of four V69 artifacts. This guard
recomputes those hashes from the working tree and asserts they match the
record, and that the Artifacts block cites the locked full pre-registration
rather than the sha256 of the pre-upgrade stub.

It does not modify any artifact and makes no claim about V69 results.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
RECORD = REPO_ROOT / "V69_COMPLETION_RECORD.md"

ARTIFACT_PATHS = {
    "Pre-registration": REPO_ROOT / "NEXT_DIRECTION_PREREGISTRATION_V69.md",
    "Runner": SKILLS_DIR / "scripts" / "v69_dsr_expected_max_diagnostic.py",
    "Results": SKILLS_DIR / "results" / "v69_dsr_expected_max_diagnostic.json",
    "Guard": SKILLS_DIR / "tests" / "test_v69_dsr_expected_max_diagnostic.py",
}
ARTIFACT_LABELS = set(ARTIFACT_PATHS)

LOCKED_SHA256 = "f883007d64bc2dfb53dea4d81e7e67a2b06366f43d65aab9f40f46835d777fdf"
STUB_SHA256 = "94b3c3e85cef8aa0d3c6a996e973cd75a68ab83b450240f31a24b3373883fd72"
SECTION_RE = re.compile(
    r"^- (Pre-registration|Runner|Results|Guard):.*?\(sha256 `([0-9a-f]{64})`\)",
    re.MULTILINE,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _artifacts_section() -> str:
    assert RECORD.is_file(), f"missing completion record: {RECORD}"
    text = RECORD.read_text()
    assert "## Artifacts" in text, "completion record has no Artifacts section"
    assert "## Verification" in text, "completion record has no Verification section"
    return text.split("## Artifacts", 1)[1].split("## Verification", 1)[0]


def _recorded_hashes() -> dict[str, str]:
    found = dict(SECTION_RE.findall(_artifacts_section()))
    assert set(found) == ARTIFACT_LABELS, found
    return found


def test_completion_record_artifact_hashes_match_files():
    recorded = _recorded_hashes()
    for label, path in ARTIFACT_PATHS.items():
        assert path.is_file(), f"missing V69 artifact: {path}"
        assert recorded[label] == _sha256(path), (
            f"{label} sha256 mismatch: record={recorded[label]} file={_sha256(path)}"
        )


def test_completion_record_pre_registration_hash_is_locked_not_stub():
    recorded = _recorded_hashes()
    section = _artifacts_section()
    assert recorded["Pre-registration"] == LOCKED_SHA256
    assert STUB_SHA256 not in section
    assert LOCKED_SHA256 in RECORD.read_text()
    text = RECORD.read_text()
    assert "two internal inconsistencies" in text
    assert "Do not silently edit the locked pre-registration" in text