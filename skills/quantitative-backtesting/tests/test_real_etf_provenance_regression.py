#!/usr/bin/env python3
"""
Regression guard for the provenance of the committed REAL-market sector and
index ETF OHLCV fixtures under
``skills/quantitative-backtesting/assets/example_data/real_market_data/``.

These fixtures back the real-market pre-registered research directions
(NEXT_DIRECTION_PREREGISTRATION_V6 and the benchmark-aware sector/index ETF
walk-forward suites), so their identity is methodologically load-bearing: if a
fixture is silently swapped or regenerated, those verdicts change without anyone
noticing. This test pins each fixture to its committed provenance manifest
(schema, date range, row count, file size, sha256), re-asserts the shared common
index, the documented held-out period, and that the held-out rows are actually
present in the raw data.

No claim is made about any market or about strategy performance; the test only
guards that the fixtures on disk match their recorded provenance. The data are
REAL-market data fetched from Yahoo Finance; they are NOT synthetic and NOT
evidence of strategy performance.

Run with: python3 skills/quantitative-backtesting/tests/test_real_etf_provenance_regression.py
Requires only the Python standard library.
"""

import csv
import datetime as _dt
import hashlib
import json
import math
import re
import sys
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
INDEX_DIR = BASE_DIR / "index_etf_real"
SECTOR_DIR = BASE_DIR / "sector_etf"
INDEX_MANIFEST = INDEX_DIR / "PROVENANCE_INDEX_ETF_REAL.json"
SECTOR_MANIFEST = SECTOR_DIR / "PROVENANCE_SECTOR_ETF.json"

HELD_OUT_START = "2024-01-01"
HELD_OUT_END = "2025-12-31"
EXPECTED_ROWS = 2765
EXPECTED_START = "2015-01-02"
EXPECTED_END = "2025-12-30"
DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

INDEX_COLUMNS = ["date", "open", "high", "low", "close", "volume", "adj_close"]
SECTOR_COLUMNS = ["date", "open", "high", "low", "close", "volume"]


def _load_json(path: Path):
    assert path.exists(), f"provenance manifest missing: {path}"
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_fixture(
    path: Path,
    expected_columns,
    expected_sha256: str,
    expected_size: int,
    expected_rows: int,
    expected_start: str,
    expected_end: str,
):
    """Parse and validate one committed CSV against its manifest entry."""
    assert path.exists(), f"fixture missing: {path}"
    assert path.stat().st_size == expected_size, (
        f"{path.name} size mismatch: {path.stat().st_size} != {expected_size}"
    )
    assert _sha256(path) == expected_sha256, (
        f"{path.name} sha256 mismatch: {_sha256(path)} != {expected_sha256}"
    )

    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        assert header == expected_columns, f"{path.name} schema mismatch: {header}"
        col = {name: i for i, name in enumerate(header)}
        dates = []
        for row in reader:
            assert len(row) >= len(expected_columns), f"{path.name} short row: {row}"
            date_str = row[col["date"]]
            assert DATE_ONLY.match(date_str), (
                f"{path.name} date is not date-only: {date_str!r}"
            )
            dates.append(date_str)
            values = {name: float(row[col[name]]) for name in expected_columns if name != "date"}
            o, h, l, c, v = (
                values["open"],
                values["high"],
                values["low"],
                values["close"],
                values["volume"],
            )
            assert all(math.isfinite(x) for x in (o, h, l, c, v)), f"{path.name} non-finite row"
            assert all(x > 0 for x in (o, h, l, c)), f"{path.name} non-positive price: {row}"
            assert v >= 0, f"{path.name} negative volume: {row}"
            assert h >= l - 1e-9, f"{path.name} high < low: {row}"
            assert l - 1e-9 <= o <= h + 1e-9, f"{path.name} open outside [low, high]: {row}"
            assert l - 1e-9 <= c <= h + 1e-9, f"{path.name} close outside [low, high]: {row}"

    assert len(dates) == expected_rows, f"{path.name} row count mismatch: {len(dates)} != {expected_rows}"
    assert dates == sorted(dates), f"{path.name} dates not sorted ascending"
    assert len(set(dates)) == len(dates), f"{path.name} duplicate dates"
    assert dates[0] == expected_start, f"{path.name} start mismatch: {dates[0]} != {expected_start}"
    assert dates[-1] == expected_end, f"{path.name} end mismatch: {dates[-1]} != {expected_end}"
    return dates


def _held_out_count(dates) -> int:
    return sum(1 for d in dates if HELD_OUT_START <= d <= HELD_OUT_END)


def test_manifests_exist_and_are_valid_json():
    index = _load_json(INDEX_MANIFEST)
    sector = _load_json(SECTOR_MANIFEST)
    assert isinstance(index, dict)
    assert isinstance(sector, dict)
    for key in ("source", "fetch_timestamp", "symbols", "files", "common_index", "held_out_verification"):
        assert key in index, f"index manifest missing {key!r}"
    for key in ("schema_version", "canonical_schema", "all_fixtures", "fixtures"):
        assert key in sector, f"sector manifest missing {key!r}"


def test_index_manifest_metadata_is_honest():
    d = _load_json(INDEX_MANIFEST)
    assert "Yahoo Finance" in d["source"], "index source must name Yahoo Finance"
    assert "chart API" in d["source"], "index source must name the chart API"
    assert str(d["fetch_timestamp"]).startswith("2026-12-06"), (
        f"index fetch_timestamp {d['fetch_timestamp']!r} is not the recorded fetch date"
    )
    assert d["fetch_parameters"].get("interval") == "1d"
    assert d["symbols"] == ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ"]
    common = d["common_index"]
    assert str(common["rows"]) == str(EXPECTED_ROWS)
    assert str(common["start"])[:10] == EXPECTED_START
    assert str(common["end"])[:10] == EXPECTED_END
    assert common.get("identical_across_all_symbols") is True
    held_out = str(d["held_out_period"])
    assert HELD_OUT_START in held_out and HELD_OUT_END in held_out
    assert "excluded" in held_out.lower()
    verification = d["held_out_verification"]
    assert verification.get("held_out_rows_present_in_raw") is True
    assert str(verification.get("held_out_start")) == HELD_OUT_START
    assert str(verification.get("held_out_end")) == HELD_OUT_END
    assert "survivorship" in str(d.get("survivorship_handling", "")).lower()


def test_sector_manifest_metadata_is_honest():
    d = _load_json(SECTOR_MANIFEST)
    description = str(d.get("description", ""))
    assert "REAL-MARKET" in description.upper()
    assert "YAHOO FINANCE" in description.upper()
    assert "NOT SYNTHETIC" in description.upper()
    allf = d["all_fixtures"]
    note = str(allf.get("raw_source_note", ""))
    assert "Yahoo Finance" in note
    assert "2026-12-06" in note
    assert "NOT SYNTHETIC" in note.upper()
    assert "NOT EVIDENCE" in note.upper()
    assert str(allf["start_date"]) == EXPECTED_START
    assert str(allf["end_date"]) == EXPECTED_END
    assert int(allf["rows"]) == EXPECTED_ROWS
    held_out = allf.get("held_out_period", {})
    assert str(held_out.get("start_date")) == HELD_OUT_START
    assert str(held_out.get("end_date")) == HELD_OUT_END
    desc = str(held_out.get("description", ""))
    assert "excluded" in desc.lower() or "walk-forward" in desc.lower()
    assert "Sector SPDR" in str(allf.get("survivorship_note", ""))
    assert "survivorship" in str(allf.get("survivorship_note", "")).lower()
    data_notes = str(allf.get("data_notes", ""))
    assert "dividend-adjusted" in data_notes.lower()
    assert "dividends" in data_notes.lower()


def test_index_fixtures_match_manifest():
    d = _load_json(INDEX_MANIFEST)
    for symbol, meta in d["files"].items():
        path = INDEX_DIR / meta["file"]
        _read_fixture(
            path,
            meta["columns"],
            meta["sha256"],
            meta["file_size_bytes"],
            meta["rows"],
            str(meta["date_range"]["start"])[:10],
            str(meta["date_range"]["end"])[:10],
        )


def test_sector_fixtures_match_manifest():
    d = _load_json(SECTOR_MANIFEST)
    for filename, meta in d["fixtures"].items():
        path = SECTOR_DIR / filename
        _read_fixture(
            path,
            SECTOR_COLUMNS,
            meta["sha256"],
            meta["size_bytes"],
            meta["rows"],
            str(meta["start_date"]),
            str(meta["end_date"]),
        )


def test_common_index_identical_across_all_symbols():
    index = _load_json(INDEX_MANIFEST)
    index_dates = None
    for symbol, meta in index["files"].items():
        dates = _read_fixture(
            INDEX_DIR / meta["file"],
            meta["columns"],
            meta["sha256"],
            meta["file_size_bytes"],
            meta["rows"],
            str(meta["date_range"]["start"])[:10],
            str(meta["date_range"]["end"])[:10],
        )
        if index_dates is None:
            index_dates = dates
        else:
            assert dates == index_dates, f"index symbol {symbol} differs from the common index"
    assert index_dates is not None
    assert len(index_dates) == EXPECTED_ROWS

    sector = _load_json(SECTOR_MANIFEST)
    sector_dates = None
    for filename, meta in sector["fixtures"].items():
        dates = _read_fixture(
            SECTOR_DIR / filename,
            SECTOR_COLUMNS,
            meta["sha256"],
            meta["size_bytes"],
            meta["rows"],
            str(meta["start_date"]),
            str(meta["end_date"]),
        )
        if sector_dates is None:
            sector_dates = dates
        else:
            assert dates == sector_dates, f"sector fixture {filename} differs from the common index"
    assert sector_dates is not None
    assert len(sector_dates) == EXPECTED_ROWS
    assert index_dates == sector_dates, "index and sector ETF common indices differ"


def test_held_out_rows_present_in_raw_data_for_every_fixture():
    index = _load_json(INDEX_MANIFEST)
    counts = []
    for meta in index["files"].values():
        dates = _read_fixture(
            INDEX_DIR / meta["file"],
            meta["columns"],
            meta["sha256"],
            meta["file_size_bytes"],
            meta["rows"],
            str(meta["date_range"]["start"])[:10],
            str(meta["date_range"]["end"])[:10],
        )
        counts.append(_held_out_count(dates))
    assert all(c > 0 for c in counts), "every index fixture must contain held-out rows"
    assert len(set(counts)) == 1, f"index held-out row counts differ: {counts}"

    sector = _load_json(SECTOR_MANIFEST)
    sector_counts = []
    for filename, meta in sector["fixtures"].items():
        dates = _read_fixture(
            SECTOR_DIR / filename,
            SECTOR_COLUMNS,
            meta["sha256"],
            meta["size_bytes"],
            meta["rows"],
            str(meta["start_date"]),
            str(meta["end_date"]),
        )
        sector_counts.append(_held_out_count(dates))
    assert all(c > 0 for c in sector_counts), "every sector fixture must contain held-out rows"
    assert len(set(sector_counts)) == 1, f"sector held-out row counts differ: {sector_counts}"
    assert counts[0] == sector_counts[0], "index/sector held-out row counts differ"


# ---------------------------------------------------------------------------
# Standalone runner (mirrors repo convention: TEST_REGISTRY + main()).
# ---------------------------------------------------------------------------

TEST_REGISTRY = [
    ("test_manifests_exist_and_are_valid_json", test_manifests_exist_and_are_valid_json),
    ("test_index_manifest_metadata_is_honest", test_index_manifest_metadata_is_honest),
    ("test_sector_manifest_metadata_is_honest", test_sector_manifest_metadata_is_honest),
    ("test_index_fixtures_match_manifest", test_index_fixtures_match_manifest),
    ("test_sector_fixtures_match_manifest", test_sector_fixtures_match_manifest),
    ("test_common_index_identical_across_all_symbols", test_common_index_identical_across_all_symbols),
    ("test_held_out_rows_present_in_raw_data_for_every_fixture", test_held_out_rows_present_in_raw_data_for_every_fixture),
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