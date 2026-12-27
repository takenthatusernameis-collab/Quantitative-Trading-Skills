#!/usr/bin/env python3
"""Regression guard: no nondeterministic / wall-clock fields in committed JSON artifacts.

Committed result artifacts must be reproducible and diffable: re-running a
backtest should not silently change the on-disk JSON because a producer
stamped a wall-clock field (``elapsed_s``, ``load_timestamp``,
``generated_at``, ``created_at``, ``wall_clock``, ``generated_at_utc``,
``run_at``, ``executed_at``) into a record. This guard scans every
``*.json`` under the committed results roots
``skills/quantitative-backtesting/results`` and ``results`` and fails loudly
on any dict key whose lowercased name contains one of the forbidden
fragments, at any nesting depth.

Pre-existing legacy nondeterministic fields (run timings written before this
guard existed) are documented as explicit exceptions in
``ALLOWLISTED_NONDETERMINISTIC``. The guard passes only when the observed
set equals that allowlist exactly: any new hit or any allowlisted entry that
no longer appears fails the test, so the allowlist cannot silently grow or
shrink.

It does not re-run any backtest; it is a pure scanner over committed
artifacts plus synthetic positive/negative controls in temp trees. Run with:
    python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py
or:
    python3 -m pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py -q
"""

import json
import tempfile
import traceback
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
RESULTS_ROOTS = [SKILLS_DIR / "results", REPO_ROOT / "results"]

FORBIDDEN_FRAGMENTS = (
    "elapsed",
    "timestamp",
    "generated_at",
    "created_at",
    "wall_clock",
    "generated_at_utc",
    "run_at",
    "executed_at",
)

# Pre-existing legacy nondeterministic fields committed before this guard
# existed (run timings `elapsed_s`, data load stamps `load_timestamp`,
# generation stamp `generated_at`). Documented exceptions: any observed
# (relative file path, normalized key path) outside this set fails loudly;
# any allowlisted entry with zero observed hits also fails so the list stays
# honest. Normalized paths use `[]` for list indices so they are stable
# across re-runs with different row counts.
ALLOWLISTED_NONDETERMINISTIC = {
    ("results/commodity_fixed_selection.json", "rows.[].elapsed_s"),
    ("results/commodity_fixed_selection_fold3.json", "rows.[].elapsed_s"),
    ("results/commodity_fixed_selection_fold3_only.json", "rows.[].elapsed_s"),
    ("results/commodity_fixed_selection_fold3_pin_sensitivity.json", "normal_rows.[].elapsed_s"),
    ("results/commodity_fixed_selection_fold3_pin_sensitivity.json", "rows.[].elapsed_s"),
    ("results/cross_asset_borrow_cost_realism.json", "rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.commodity.fixed_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.commodity.free_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.futures.fixed_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.futures.free_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.fx.fixed_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.fx.free_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.index_etf.fixed_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.index_etf.free_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.largecap_single_name.fixed_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.largecap_single_name.free_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.sector_etf.fixed_rows.[].elapsed_s"),
    ("results/fixed_selection_all_classes.json", "class_results.sector_etf.free_rows.[].elapsed_s"),
    ("results/simple_momentum_hypothesis.json", "generated_at"),
    ("skills/quantitative-backtesting/results/benchmark_provenance.json", "load_timestamp"),
    ("skills/quantitative-backtesting/results/data_provenance.json", "load_timestamp"),
}


def _iter_json_dicts(obj):
    """Recursively yield every dict in a JSON structure (nested dicts/lists)."""
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _iter_json_dicts(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_json_dicts(item)


def _forbidden_key(key):
    """True if a JSON key carries a nondeterministic/wall-clock fragment."""
    if not isinstance(key, str):
        return False
    lowered = key.lower()
    return any(fragment in lowered for fragment in FORBIDDEN_FRAGMENTS)


def _collect_hits(obj, stack, out):
    """Recursively collect (normalized_dotted_path, value) for forbidden keys."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            path = stack + [key]
            if _forbidden_key(key):
                out.append((".".join(path), value))
            _collect_hits(value, path, out)
    elif isinstance(obj, list):
        for value in obj:
            _collect_hits(value, stack + ["[]"], out)


def iter_nondeterministic_keys(roots):
    """Yield (relative_file_path, normalized_key_path, value) for every hit."""
    for root in roots:
        root = Path(root)
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            hits = []
            _collect_hits(data, [], hits)
            for normalized_path, value in hits:
                try:
                    rel = str(path.relative_to(REPO_ROOT))
                except ValueError:
                    rel = str(path)
                yield (rel, normalized_path, value)


def observed_nondeterministic(roots=RESULTS_ROOTS):
    """Set of (relative_file_path, normalized_key_path) observed in roots."""
    return {(rel, path) for rel, path, _ in iter_nondeterministic_keys(roots)}


def _write_temp_json(tree, name, record):
    path = Path(tree) / name
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def test_committed_roots_have_only_allowlisted_nondeterministic_keys():
    observed = observed_nondeterministic()
    expected = set(ALLOWLISTED_NONDETERMINISTIC)
    new_hits = sorted(observed - expected)
    stale_entries = sorted(expected - observed)
    assert not new_hits and not stale_entries, (
        "Nondeterministic key set drifted from the documented allowlist. "
        f"New unallowlisted hits ({len(new_hits)}): "
        + ", ".join(f"{rel}#{path}" for rel, path in new_hits)
        + f"; stale allowlisted entries with zero observed hits ({len(stale_entries)}): "
        + ", ".join(f"{rel}#{path}" for rel, path in stale_entries)
    )


def test_scanned_committed_corpus_is_substantial():
    roots = RESULTS_ROOTS
    files = [p for root in roots for p in Path(root).rglob("*.json")] if all(Path(r).exists() for r in roots) else []
    assert len(files) > 10, f"expected a substantial committed corpus, found {len(files)}"


def test_scanner_detects_elapsed_s_in_temp_tree():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(tmp, "planted.json", {"rows": [{"elapsed_s": 1.5}]})
        hits = {(rel, path) for rel, path, _ in iter_nondeterministic_keys([Path(tmp)])}
        assert any(path.endswith("rows.[].elapsed_s") for _, path in hits), hits


def test_scanner_detects_all_forbidden_fragments_in_temp_tree():
    record = {
        "generated_at_utc": "2026-01-01T00:00:00Z",
        "wall_clock": 1.0,
        "run_at": "2026-01-01",
        "executed_at": "2026-01-01",
        "created_at": "2026-01-01",
        "timestamp": "2026-01-01",
        "load_timestamp": "2026-01-01",
    }
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(tmp, "fragments.json", record)
        hits = {path for _, path, _ in iter_nondeterministic_keys([Path(tmp)])}
    expected = {
        "generated_at_utc",
        "wall_clock",
        "run_at",
        "executed_at",
        "created_at",
        "timestamp",
        "load_timestamp",
    }
    assert expected.issubset(set(hits)), f"missing fragments: {expected - set(hits)}"


def test_scanner_ignores_clean_record():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(
            tmp,
            "clean.json",
            {"sharpe": -0.2834251087, "verdict": "NOT SUPPORTED", "rows": [{"lookback": 126}]},
        )
        hits = {(rel, path) for rel, path, _ in iter_nondeterministic_keys([Path(tmp)])}
        assert hits == set(), hits


def test_scanner_is_case_insensitive_on_key():
    with tempfile.TemporaryDirectory() as tmp:
        _write_temp_json(tmp, "caps.json", {"Elapsed_s": 1.0, "Generated_At": "2026-01-01"})
        hits = {path for _, path, _ in iter_nondeterministic_keys([Path(tmp)])}
        assert hits == {"Elapsed_s", "Generated_At"}, hits


TEST_REGISTRY = [
    ("committed_roots_only_allowlisted_nondeterministic_keys", test_committed_roots_have_only_allowlisted_nondeterministic_keys),
    ("scanned_committed_corpus_is_substantial", test_scanned_committed_corpus_is_substantial),
    ("scanner_detects_elapsed_s_in_temp_tree", test_scanner_detects_elapsed_s_in_temp_tree),
    ("scanner_detects_all_forbidden_fragments_in_temp_tree", test_scanner_detects_all_forbidden_fragments_in_temp_tree),
    ("scanner_ignores_clean_record", test_scanner_ignores_clean_record),
    ("scanner_is_case_insensitive_on_key", test_scanner_is_case_insensitive_on_key),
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
    raise SystemExit(main())
