#!/usr/bin/env python3
"""Regression guard: no SUPPORTED verdict record for the held-out families.

Converts the docstring premise of ``test_heldout_evaluation_top2_families.py``
("no SUPPORTED verdict exists in the training window") into an executable
invariant: scanning every ``*.json`` under the committed results roots, exactly
zero records with ``verdict == "SUPPORTED"`` may match the held-out family
substrings (``dual_momentum``, ``zscore_mean_reversion``) in their
``family`` or ``name`` field.

It does not re-run any backtest or held-out evaluation; it is a pure scanner
over committed artifacts plus synthetic positive/negative controls in temp
trees. It fails closed on unparseable JSON: the only allowed non-parseable
files are two known ASCII diagnostic-log placeholders under
`results/n_trials_diag/`, so a corrupted results JSON cannot silently escape
the verdict scan. Run with:
    python3 -m pytest tests/test_heldout_training_precondition_guard.py -q
"""

import json
import math
import tempfile
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
RESULTS_ROOTS = [SKILLS_DIR / "results", REPO_ROOT / "results"]

HELDOUT_FAMILY_SUBSTRINGS = ("dual_momentum", "zscore_mean_reversion")

# Known committed files that legitimately contain SUPPORTED records (sector-ETF
# CSMOM capacity scenarios). Any additional file with a SUPPORTED record must
# fail this guard loudly so the held-out-family precondition can be re-audited.
ALLOWLISTED_SUPPORTED_FILES = (
    REPO_ROOT / "results" / "sector_etf_csmom_capacity_joint_impact_threshold.json",
    REPO_ROOT / "results" / "sector_etf_csmom_capacity_threshold_sensitivity.json",
)

# Two files under results/n_trials_diag/ are ASCII diagnostic logs (prose
# headers plus tracebacks/snippets) misnamed *.json, not JSON data. They are
# allowlisted only so the fail-closed parseability check does not flag them;
# any other unparseable .json is corruption and must fail loudly.
NON_JSON_ALLOWLIST = (
    REPO_ROOT / "results/n_trials_diag/panel_warmup_true_2500_noeffect_oos.json",
    REPO_ROOT / "results/n_trials_diag/tsmom_grid_2500_noeffect_oos.json",
)


def _iter_json_dicts(obj):
    """Recursively yield every dict in a JSON structure (nested dicts/lists)."""
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _iter_json_dicts(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_json_dicts(item)


def iter_exact_supported_verdicts(roots):
    """Yield (path, record) for each dict with verdict exactly "SUPPORTED"."""
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for record in _iter_json_dicts(data):
                if isinstance(record, dict) and record.get("verdict") == "SUPPORTED":
                    yield path, record


def record_matches_family(record, family_substrings):
    """True if the record's family or name field contains any substring."""
    for field in ("family", "name"):
        value = record.get(field)
        if isinstance(value, str):
            for sub in family_substrings:
                if sub in value:
                    return True
    return False


def supported_records_for_families(roots, family_substrings):
    """List (path, record) pairs whose verdict is SUPPORTED and match a family."""
    return [
        (path, record)
        for path, record in iter_exact_supported_verdicts(roots)
        if record_matches_family(record, family_substrings)
    ]


def all_supported_files(roots):
    """Sorted set of file path strings containing at least one SUPPORTED record."""
    return sorted({str(path) for path, _ in iter_exact_supported_verdicts(roots)})


def iter_unparseable_json(roots):
    """Yield every *.json under roots that fails to parse as JSON."""
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.json")):
            try:
                json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                yield path


TEST_ROOTS = RESULTS_ROOTS


def _write_temp_json(tree, name, record):
    path = Path(tree) / name
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def test_clean_committed_roots_have_no_supported_heldout_family_records():
    matches = supported_records_for_families(TEST_ROOTS, HELDOUT_FAMILY_SUBSTRINGS)
    assert matches == [], (
        f"Found {len(matches)} SUPPORTED record(s) matching held-out families "
        f"{HELDOUT_FAMILY_SUBSTRINGS} in committed roots: "
        + ", ".join(str(p) for p, _ in matches)
    )


def test_scanner_detects_supported_dual_momentum_in_temp_tree():
    with tempfile.TemporaryDirectory() as tmp:
        path = _write_temp_json(
            tmp, "planted_dual_momentum.json", {"family": "dual_momentum", "verdict": "SUPPORTED"}
        )
        matches = supported_records_for_families([Path(tmp)], HELDOUT_FAMILY_SUBSTRINGS)
        assert len(matches) == 1
        assert matches[0][0] == path


def test_scanner_detects_supported_zscore_mean_reversion_in_temp_tree():
    with tempfile.TemporaryDirectory() as tmp:
        path = _write_temp_json(
            tmp,
            "planted_zscore.json",
            {"name": "zscore_mean_reversion_grid", "verdict": "SUPPORTED"},
        )
        matches = supported_records_for_families([Path(tmp)], HELDOUT_FAMILY_SUBSTRINGS)
        assert len(matches) == 1
        assert matches[0][0] == path


def test_scanner_ignores_sector_etf_csmom_supported_records():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(
            tmp,
            "sector_etf.json",
            {"family": "sector_etf_csmom", "verdict": "SUPPORTED"},
        )
        matches = supported_records_for_families([Path(tmp)], HELDOUT_FAMILY_SUBSTRINGS)
        assert matches == []


def test_scanner_ignores_not_supported_verdict():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(
            tmp,
            "not_supported.json",
            {"family": "dual_momentum", "verdict": "NOT SUPPORTED"},
        )
        matches = supported_records_for_families([Path(tmp)], HELDOUT_FAMILY_SUBSTRINGS)
        assert matches == []


def test_observed_supported_files_match_explicit_allowlist():
    observed = all_supported_files(TEST_ROOTS)
    expected = sorted(str(p) for p in ALLOWLISTED_SUPPORTED_FILES if p.exists())
    assert observed == expected, (
        f"SUPPORTED-bearing files {observed} != allowlisted {expected}; "
        "re-audit before extending the allowlist."
    )


def test_iter_exact_supported_verdicts_is_case_sensitive():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(tmp, "lower.json", {"family": "dual_momentum", "verdict": "supported"})
        _write_temp_json(
            tmp, "mixed.json", {"family": "dual_momentum", "verdict": "Supported"}
        )
        assert list(iter_exact_supported_verdicts([Path(tmp)])) == []


def test_record_matches_family_requires_string_field():
    assert record_matches_family({"verdict": "SUPPORTED"}, HELDOUT_FAMILY_SUBSTRINGS) is False
    assert record_matches_family({"family": None, "verdict": "SUPPORTED"}, HELDOUT_FAMILY_SUBSTRINGS) is False
    assert record_matches_family({"family": 123, "verdict": "SUPPORTED"}, HELDOUT_FAMILY_SUBSTRINGS) is False
    assert record_matches_family({"family": "dual_momentum", "verdict": "SUPPORTED"}, HELDOUT_FAMILY_SUBSTRINGS) is True


def test_committed_results_json_are_parseable_except_known_log_placeholders():
    observed = sorted(str(p) for p in iter_unparseable_json(TEST_ROOTS))
    allowed = sorted(str(p) for p in NON_JSON_ALLOWLIST if p.exists())
    assert observed == allowed, (
        f"unparseable JSON {observed} != known non-JSON log placeholders {allowed}; "
        "a corrupt results JSON must fail the held-out precondition guard."
    )


def test_known_non_json_log_placeholders_exist():
    for path in NON_JSON_ALLOWLIST:
        assert path.exists(), f"missing known non-JSON log placeholder: {path}"


def test_unparseable_json_outside_allowlist_is_detected():
    with tempfile.TemporaryDirectory() as tmp:
        bad = Path(tmp) / "corrupt.json"
        bad.write_text("{not json", encoding="utf-8")
        assert list(iter_unparseable_json([Path(tmp)])) == [bad]


def test_valid_json_tree_is_not_flagged_unparseable():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(tmp, "ok.json", {"verdict": "NOT SUPPORTED"})
        assert list(iter_unparseable_json([Path(tmp)])) == []
