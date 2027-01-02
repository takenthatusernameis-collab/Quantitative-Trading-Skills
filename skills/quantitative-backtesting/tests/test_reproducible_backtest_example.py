#!/usr/bin/env python3
"""Regression guard: the reproducible backtest example regenerates its full
committed artifact set from the shipped fixture.

The example runs from a scratch copy with a clean output directory, so stale
committed files cannot mask missing or extra outputs. When matplotlib is
available, all seven committed artifacts are compared: the two PNGs and the
metrics/report core must be byte-identical, and the three provenance/HTML
documents must match after normalizing only the two inherently
environment-dependent provenance fields (absolute source path and source
mtime). Without matplotlib the optional plot artifacts cannot be produced, so
the full-artifact comparison is skipped with a clear reason while the
deterministic core is still checked.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

try:
    import pytest

    _SKIP = pytest.skip.Exception
except ImportError:  # direct execution without pytest installed
    class _SKIP(Exception):
        pass

SKILLS_DIR = Path(__file__).resolve().parent.parent
COMMITTED_DIR = SKILLS_DIR / "examples" / "example_reproducible_output"
COMMITTED_FILES = sorted(p.name for p in COMMITTED_DIR.iterdir() if p.is_file())
COMMITTED_METRICS = (COMMITTED_DIR / "metrics.json").read_bytes()
COMMITTED_REPORT = (COMMITTED_DIR / "report.txt").read_bytes()
PLOT_FILES = {"equity_curve.png", "returns_distribution.png"}
ASSET_SUFFIX = "assets/example_data/sample_ohlcv.csv"

TEST_REGISTRY = []

_TEST_ROOT = None


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _scratch_skill():
    global _TEST_ROOT
    if _TEST_ROOT is None:
        root = Path(tempfile.mkdtemp(prefix="repro_example_"))
        skill = root / "skill"
        for name in ("examples", "scripts", "assets"):
            shutil.copytree(
                SKILLS_DIR / name, skill / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        _TEST_ROOT = root
    return _TEST_ROOT / "skill"


def _run_example(skill):
    """Run the example against a clean output directory.

    Removing the copied committed output first ensures a stale file cannot make
    a missing or extra generated file look correct.
    """
    out = skill / "examples" / "example_reproducible_output"
    if out.exists():
        shutil.rmtree(out)
    result = subprocess.run(
        [sys.executable, str(skill / "examples" / "reproducible_backtest_example.py")],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    return out


def _json_strings(path, keys):
    """Collect string values for the given object keys anywhere in a JSON doc."""
    data = json.loads(path.read_text(encoding="utf-8"))
    found = set()

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key in keys and isinstance(value, str):
                    found.add(value)
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)
    return found


def _provenance_values(path):
    return _json_strings(path, {"source_path", "load_timestamp"})


def _replacements(generated_values, committed_values):
    replacements = {}
    for value in generated_values | committed_values:
        if value.endswith(ASSET_SUFFIX):
            replacements[value] = "<SOURCE_PATH>"
        else:
            replacements[value] = "<LOAD_TIMESTAMP>"
    return replacements


def _normalize(text, replacements):
    for value, placeholder in replacements.items():
        text = text.replace(value, placeholder)
    return text


def _have_matplotlib():
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return False
    return True


def test_reproducible_metrics_byte_identical():
    skill = _scratch_skill()
    out1 = _run_example(skill)
    h1 = _hash(out1 / "metrics.json")
    out2 = _run_example(skill)
    h2 = _hash(out2 / "metrics.json")
    assert h1 == h2, f"metrics changed between runs: {h1} vs {h2}"
    assert h1 == _hash(COMMITTED_DIR / "metrics.json"), (
        "regenerated metrics.json is not byte-identical to the committed artifact"
    )
    assert (out2 / "report.txt").read_bytes() == COMMITTED_REPORT, (
        "regenerated report.txt is not byte-identical to the committed artifact"
    )
    summary = json.loads((out2 / "tear_sheet_summary.json").read_text())
    pit = summary.get("point_in_time_validation")
    assert pit and pit.get("passed", False), f"point-in-time validation did not pass: {pit}"


def test_full_committed_artifact_set_is_reproducible():
    if not _have_matplotlib():
        raise _SKIP(
            "matplotlib is not installed; the example's optional plot artifacts "
            "cannot be regenerated (see examples/README.md). The deterministic "
            "core is still covered by test_reproducible_metrics_byte_identical."
        )

    skill = _scratch_skill()
    out = _run_example(skill)

    generated_files = sorted(p.name for p in out.iterdir() if p.is_file())
    assert generated_files == COMMITTED_FILES, (
        "generated artifact set differs from the committed set: "
        f"missing={sorted(set(COMMITTED_FILES) - set(generated_files))} "
        f"extra={sorted(set(generated_files) - set(COMMITTED_FILES))}"
    )

    generated_values = set()
    committed_values = set()
    for name in ("data_provenance.json", "tear_sheet_summary.json"):
        generated_values |= _provenance_values(out / name)
        committed_values |= _provenance_values(COMMITTED_DIR / name)
    replacements = _replacements(generated_values, committed_values)

    for name in COMMITTED_FILES:
        generated_path = out / name
        committed_path = COMMITTED_DIR / name
        if name in PLOT_FILES or name in ("metrics.json", "report.txt"):
            assert generated_path.read_bytes() == committed_path.read_bytes(), (
                f"{name} is not byte-identical to the committed artifact"
            )
        else:
            generated_text = _normalize(generated_path.read_text(encoding="utf-8"), replacements)
            committed_text = _normalize(committed_path.read_text(encoding="utf-8"), replacements)
            assert generated_text == committed_text, (
                f"{name} differs from the committed artifact after normalizing "
                "the absolute source path and load timestamp"
            )


def test_committed_example_artifacts_are_self_consistent():
    summary = json.loads((COMMITTED_DIR / "tear_sheet_summary.json").read_text())
    listed = list(summary.get("plot_files", []))
    present = sorted(p.name for p in COMMITTED_DIR.glob("*.png"))
    assert sorted(listed) == present, (
        f"tear_sheet_summary.json plot_files={listed!r} does not match "
        f"committed PNGs {present!r}"
    )
    html = (COMMITTED_DIR / "tear_sheet.html").read_text(encoding="utf-8")
    for name in listed:
        assert f"src='{name}'" in html or f'src="{name}"' in html, (
            f"tear_sheet.html does not reference plot {name!r}"
        )


TEST_REGISTRY = [
    ("reproducible_metrics_byte_identical", test_reproducible_metrics_byte_identical),
    ("full_committed_artifact_set_is_reproducible", test_full_committed_artifact_set_is_reproducible),
    ("committed_example_artifacts_are_self_consistent", test_committed_example_artifacts_are_self_consistent),
]


def main() -> int:
    failures = 0
    skipped = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except _SKIP as exc:
            skipped += 1
            print(f"SKIP  {name}: {exc}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures - skipped}/{len(TEST_REGISTRY)} tests passed, {skipped} skipped")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
