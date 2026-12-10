#!/usr/bin/env python3
"""Inventory guard: falsification-chain tally consistency across docs.

The chain tally (currently 64/64 NOT SUPPORTED, V1–V64) is repeated in the
final report and the current handoff. When a new evaluation (V64+) lands,
both documents and this guard must be bumped together; this test fails until
they agree, so the tally cannot drift silently (it drifted 59→60 during the
V60 execution + book-normalization correction session).
"""
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
TALLY = "64/64"


def _read(name: str) -> str:
    path = REPO_ROOT / name
    assert path.exists(), f"missing document: {name}"
    return path.read_text()


def test_final_report_tally_matches_chain():
    report = _read("FALSIFICATION_CHAIN_FINAL_REPORT.md")
    assert TALLY in report, f"final report must state the {TALLY} tally"
    assert "V64_COMPLETION_RECORD.md" in report, "final report must list V64"
    assert "V63_COMPLETION_RECORD.md" in report, "final report must list V63"
    assert "V62_COMPLETION_RECORD.md" in report, "final report must list V62"
    assert "V61_COMPLETION_RECORD.md" in report, "final report must list V61"
    assert "59/59 NOT SUPPORTED — chain closed" not in report, (
        "stale 59/59 status line in final report"
    )
    assert "60/60 NOT SUPPORTED — chain closed" not in report, (
        "stale 60/60 status line in final report"
    )
    assert "61/61 NOT SUPPORTED — chain closed" not in report, (
        "stale 61/61 status line in final report"
    )
    assert "62/62 NOT SUPPORTED — chain closed" not in report, (
        "stale 62/62 status line in final report"
    )
    assert "63/63 NOT SUPPORTED — chain closed" not in report, (
        "stale 63/63 status line in final report"
    )


def test_latest_completion_record_exists():
    assert (REPO_ROOT / "V64_COMPLETION_RECORD.md").exists(), (
        "V64_COMPLETION_RECORD.md missing"
    )
    assert (REPO_ROOT / "V63_COMPLETION_RECORD.md").exists(), (
        "V63_COMPLETION_RECORD.md missing"
    )
    assert (REPO_ROOT / "V62_COMPLETION_RECORD.md").exists(), (
        "V62_COMPLETION_RECORD.md missing"
    )
    assert (REPO_ROOT / "V61_COMPLETION_RECORD.md").exists(), (
        "V61_COMPLETION_RECORD.md missing"
    )


def test_current_handoff_tally_matches():
    handoff = _read("HANDOFF_SESSION_CURRENT.md")
    assert TALLY in handoff, f"current handoff must state the {TALLY} tally"


def test_next_pointer_tally_matches():
    pointer = _read("HANDOFF_NEXT.md")
    assert TALLY in pointer, f"HANDOFF_NEXT.md must state the {TALLY} tally"
