"""Regression guard: the carry probe must not rewrite a manifest whose scan
output is unchanged.

Re-running the probe used to rewrite the committed manifest with csv's default
CRLF terminator, dirtying a tracked data file and tripping ``git diff --check``
on the next line ending. The probe now leaves a semantically identical manifest
byte-for-byte untouched and preserves the existing dominant newline style when a
real update is written.
"""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
PROBE_PATH = REPO / "results" / "carry_data_gap_356" / "probe.py"
COLUMNS = [
    "path",
    "asset_class",
    "rows",
    "first_date",
    "last_date",
    "n_columns",
    "carry_columns",
    "synthetic",
    "provenance_json",
]


def _load_probe():
    spec = importlib.util.spec_from_file_location("carry_probe", PROBE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_manifest(path: Path, records, newline: str) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=COLUMNS, delimiter="\t", lineterminator=newline
        )
        writer.writeheader()
        writer.writerows(records)


def _record(path, synthetic="no", carry=""):
    return {
        "path": path,
        "asset_class": "root",
        "rows": "1",
        "first_date": "2020-01-02",
        "last_date": "2020-01-03",
        "n_columns": "6",
        "carry_columns": carry,
        "synthetic": synthetic,
        "provenance_json": "",
    }


def test_identical_manifest_is_not_rewritten_crlf(tmp_path):
    probe = _load_probe()
    records = [_record("AAPL.csv")]
    manifest = tmp_path / "manifest.tsv"
    _write_manifest(manifest, records, "\r\n")
    before = manifest.read_bytes()

    assert probe.write_manifest(manifest, records) is False
    assert manifest.read_bytes() == before


def test_identical_manifest_is_not_rewritten_lf(tmp_path):
    probe = _load_probe()
    records = [_record("AAPL.csv")]
    manifest = tmp_path / "manifest.tsv"
    _write_manifest(manifest, records, "\n")
    before = manifest.read_bytes()

    assert probe.write_manifest(manifest, records) is False
    assert manifest.read_bytes() == before


def test_changed_manifest_is_written_and_preserves_newline_style(tmp_path):
    probe = _load_probe()
    records = [_record("AAPL.csv")]
    manifest = tmp_path / "manifest.tsv"
    _write_manifest(manifest, records, "\r\n")
    before = manifest.read_bytes()

    updated = records + [_record("MSFT.csv")]
    assert probe.write_manifest(manifest, updated) is True
    after = manifest.read_bytes()
    assert after != before
    assert after.count(b"\r\n") == after.count(b"\n")
    assert probe._read_manifest(manifest) == [
        {key: str(value) for key, value in record.items()} for record in updated
    ]


def test_probe_main_is_idempotent_end_to_end(tmp_path, capsys):
    probe = _load_probe()
    root = tmp_path / "real_market_data"
    root.mkdir()
    (root / "AAPL.csv").write_text(
        "date,open,high,low,close,volume\n2020-01-02,1,1,1,1,1\n"
    )
    synthetic_dir = root / "synthetic"
    synthetic_dir.mkdir()
    (synthetic_dir / "FX.csv").write_text(
        "date,open,high,low,close,volume,annualized_carry\n"
        "2020-01-02,1,1,1,1,1,0.01\n"
    )
    (synthetic_dir / "PROVENANCE.json").write_text(
        json.dumps({"raw_source_note": "SYNTHETIC FIXTURES"})
    )

    manifest = tmp_path / "manifest.tsv"
    assert probe.main(root=root, manifest_path=manifest) == 0
    first = manifest.read_bytes()
    summary = json.loads(capsys.readouterr().out)
    assert summary["gap_confirmed"] is True
    assert summary["real_market_files_with_carry"] == 0
    assert summary["synthetic_files_with_carry"] == 1

    assert probe.main(root=root, manifest_path=manifest) == 0
    assert manifest.read_bytes() == first
    assert summary == json.loads(capsys.readouterr().out)