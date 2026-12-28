#!/usr/bin/env python3
"""
Regression guard for the provenance of the remaining committed REAL-market OHLCV
fixture families under
``skills/quantitative-backtesting/assets/example_data/real_market_data/``:

  commodity_real, crypto_real, futures_real, fx_real,
  largecap_single_name_real, crypto_real_expanded.

These fixtures back the real-market pre-registered research directions (V7-V10,
V58 and the benchmark-aware walk-forward suites), so their identity is
methodologically load-bearing: if a fixture is silently swapped or regenerated,
those verdicts change without anyone noticing. This test pins each fixture to
its committed provenance manifest (schema, date range, row count, file size,
sha256), re-asserts the shared/common index and the documented held-out
period, and that held-out rows are actually present in the raw data.

No claim is made about any market or about strategy performance; the test only
guards that the fixtures on disk match their recorded provenance. The data are
REAL-market data fetched from Yahoo Finance; they are NOT synthetic and NOT
evidence of strategy performance.

Run with: python3 skills/quantitative-backtesting/tests/test_real_market_provenance_regression.py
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

FAMILIES = ["commodity_real", "crypto_real", "futures_real", "fx_real",
            "largecap_single_name_real", "crypto_real_expanded"]

DATE_ONLY = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CORE_COLS = ["date", "open", "high", "low", "close", "volume"]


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


def _read_csv(path: Path, expected_sha256: str, expected_size: int,
              expected_rows: int, expected_start: str, expected_end: str,
              required_cols=None):
    """Parse and validate one committed CSV against its manifest entry."""
    if required_cols is None:
        required_cols = CORE_COLS
    assert path.exists(), f"fixture missing: {path}"
    if expected_size is not None:
        assert path.stat().st_size == expected_size, (
            f"{path.name} size mismatch: {path.stat().st_size} != {expected_size}"
        )
    actual_sha = _sha256(path)
    assert actual_sha == expected_sha256, (
        f"{path.name} sha256 mismatch: {actual_sha} != {expected_sha256}"
    )

    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        for c in required_cols:
            assert c in header, f"{path.name} missing column {c!r}: {header}"
        col = {name: i for i, name in enumerate(header)}
        dates = []
        has_ohlc = all(c in header for c in ("open", "high", "low", "close", "volume"))
        for row in reader:
            assert len(row) >= len(required_cols), f"{path.name} short row: {row}"
            date_str = row[col["date"]]
            assert DATE_ONLY.match(date_str), (
                f"{path.name} date is not date-only: {date_str!r}"
            )
            dates.append(date_str)
            if has_ohlc:
                o = float(row[col["open"]]); h = float(row[col["high"]])
                l = float(row[col["low"]]); c = float(row[col["close"]])
                v = float(row[col["volume"]])
                assert all(math.isfinite(x) for x in (o, h, l, c, v)), f"{path.name} non-finite row"
                assert v >= 0, f"{path.name} negative volume: {row}"
                assert h >= l - 1e-9, f"{path.name} high < low: {row}"

    assert len(dates) == expected_rows, (
        f"{path.name} row count mismatch: {len(dates)} != {expected_rows}"
    )
    assert dates == sorted(dates), f"{path.name} dates not sorted ascending"
    assert len(set(dates)) == len(dates), f"{path.name} duplicate dates"
    assert dates[0] == expected_start, (
        f"{path.name} start mismatch: {dates[0]} != {expected_start}"
    )
    assert dates[-1] == expected_end, (
        f"{path.name} end mismatch: {dates[-1]} != {expected_end}"
    )
    return dates


def _held_out_count(dates, start, end):
    return sum(1 for d in dates if start <= d <= end)


def _manifest_path(family):
    d = BASE_DIR / family
    cands = list(d.glob("PROVENANCE*.json"))
    assert cands, f"no provenance manifest in {d}"
    return cands[0]


# ---------------------------------------------------------------------------
# Top-level: manifests exist and parse
# ---------------------------------------------------------------------------

def test_manifests_exist_and_are_valid_json():
    for fam in FAMILIES:
        m = _load_json(_manifest_path(fam))
        assert isinstance(m, dict), f"{fam} manifest is not an object"
        assert "fixtures" in m or "files" in m, f"{fam} manifest has no fixtures/files"


def test_source_notes_are_honest_real_market():
    for fam in FAMILIES:
        m = _load_json(_manifest_path(fam))
        # schema (a): fixtures keyed by filename (commodity/crypto/futures/fx/crypto_expanded)
        if "fixtures" in m and isinstance(m["fixtures"], dict) and m["fixtures"] and \
                all(isinstance(v, dict) and ("size_bytes" in v or "sha256" in v) for v in m["fixtures"].values()):
            af = m.get("all_fixtures", {})
            note = str(af.get("raw_source_note", "") if isinstance(af, dict) else "")
            if note:
                assert "Yahoo" in note or "yahoo" in note.lower(), f"{fam}: note missing Yahoo source"
                assert "NOT synthetic" in note.upper() or "not synthetic" in note.lower(), (
                    f"{fam}: note must state real/not synthetic"
                )
                assert "NOT evidence" in note.upper() or "not evidence" in note.lower(), (
                    f"{fam}: note must decline performance evidence"
                )
        # schema (b): largecap (source/files/symbols/common_index)
        if "source" in m:
            assert "Yahoo" in str(m["source"]) or "yahoo" in str(m["source"]).lower(), (
                f"{fam}: source must name Yahoo"
            )
            assert str(m.get("fetch_timestamp", "")).startswith("2026-12-"), (
                f"{fam}: fetch_timestamp must be recorded"
            )


# ---------------------------------------------------------------------------
# commodity_real
# ---------------------------------------------------------------------------

def test_commodity_fixtures_match_manifest():
    fam = "commodity_real"
    d = BASE_DIR / fam
    m = _load_json(_manifest_path(fam))
    cols = m["canonical_schema"]
    af = m["all_fixtures"]
    held_start = af["held_out_period"]["start_date"]
    held_end = af["held_out_period"]["end_date"]
    expected_held = af["held_out_period"]["common_dates_in_held_out"]
    dates0 = None
    for filename, meta in m["fixtures"].items():
        dates = _read_csv(
            d / filename, meta["sha256"], meta["size_bytes"], meta["rows"],
            meta["start_date"], meta["end_date"], cols,
        )
        if dates0 is None:
            dates0 = dates
        else:
            assert dates == dates0, f"{fam}: {filename} differs from common index"
    assert dates0 is not None
    # common index file
    ci_path = d / "COMMON_DATE_INDEX.csv"
    assert ci_path.exists()
    ci_dates = _read_csv(
        ci_path, _sha256(ci_path), ci_path.stat().st_size, len(dates0),
        dates0[0], dates0[-1], ["date"],
    )
    assert ci_dates == dates0, f"{fam}: COMMON_DATE_INDEX differs from fixtures"
    assert len(dates0) == af["rows"]
    assert dates0[0] == af["start_date"] and dates0[-1] == af["end_date"]
    assert _held_out_count(dates0, held_start, held_end) == expected_held


# ---------------------------------------------------------------------------
# crypto_real (no common index file; ETH is the common panel)
# ---------------------------------------------------------------------------

def test_crypto_real_fixtures_match_manifest():
    fam = "crypto_real"
    d = BASE_DIR / fam
    m = _load_json(_manifest_path(fam))
    cols = m["canonical_schema"]
    af = m["all_fixtures"]
    rows_per = af["rows_per_symbol"]
    for filename, meta in m["fixtures"].items():
        _read_csv(
            d / filename, meta["sha256"], None, meta["rows"],
            meta["start_date"], meta["end_date"], cols,
        )
    # ETH is the common panel
    eth_dates = _read_csv(
        d / "ETH-USD.csv", m["fixtures"]["ETH-USD.csv"]["sha256"],
        None,
        m["fixtures"]["ETH-USD.csv"]["rows"],
        m["fixtures"]["ETH-USD.csv"]["start_date"],
        m["fixtures"]["ETH-USD.csv"]["end_date"], cols,
    )
    btc_dates = _read_csv(
        d / "BTC-USD.csv", m["fixtures"]["BTC-USD.csv"]["sha256"],
        None,
        m["fixtures"]["BTC-USD.csv"]["rows"],
        m["fixtures"]["BTC-USD.csv"]["start_date"],
        m["fixtures"]["BTC-USD.csv"]["end_date"], cols,
    )
    assert len(eth_dates) == af["common_panel_rows"]
    assert eth_dates[0] == af["common_panel_start"] and eth_dates[-1] == af["common_panel_end"]
    assert set(eth_dates) <= set(btc_dates), "ETH common panel must be subset of BTC"
    assert rows_per["ETH-USD.csv"] == len(eth_dates)
    assert rows_per["BTC-USD.csv"] == len(btc_dates)
    ho = af["held_out_period"]
    assert _held_out_count(eth_dates, ho["start_date"], ho["end_date"]) > 0


# ---------------------------------------------------------------------------
# futures_real
# ---------------------------------------------------------------------------

def test_futures_fixtures_match_manifest():
    fam = "futures_real"
    d = BASE_DIR / fam
    m = _load_json(_manifest_path(fam))
    cols = m["canonical_schema"]
    af = m["all_fixtures"]
    # validate every CSV entry (skip the manifest JSON itself)
    csv_entries = {k: v for k, v in m["fixtures"].items() if k.endswith(".csv")}
    symbol_entries = {k: v for k, v in csv_entries.items()
                      if k != "COMMON_DATE_INDEX.csv"}
    dates0 = None
    for filename, meta in symbol_entries.items():
        dates = _read_csv(
            d / filename, meta["sha256"], meta["size_bytes"], meta["rows"],
            meta["start_date"], meta["end_date"], cols,
        )
        if dates0 is None:
            dates0 = dates
    # common index
    ci_meta = csv_entries["COMMON_DATE_INDEX.csv"]
    ci_dates = _read_csv(
        d / "COMMON_DATE_INDEX.csv", ci_meta["sha256"],
        ci_meta.get("size_bytes"), ci_meta.get("rows", af["rows"]),
        ci_meta.get("start_date", af["start_date"]),
        ci_meta.get("end_date", af["end_date"]), ["date"],
    )
    # intersection of all symbol dates == common index
    sets = []
    for filename in symbol_entries:
        # re-read dates (already validated); recompute
        pass
    # recompute intersection from disk
    all_sets = []
    for filename in symbol_entries:
        with open(d / filename, newline="") as fh:
            r = csv.reader(fh); next(r)
            all_sets.append({row[0] for row in r})
    inter = sorted(set.intersection(*all_sets))
    assert inter == ci_dates, f"{fam}: intersection of symbols != COMMON_DATE_INDEX"
    assert len(ci_dates) == af["rows"]
    assert ci_dates[0] == af["start_date"] and ci_dates[-1] == af["end_date"]
    ho = af["held_out_period"]
    assert _held_out_count(ci_dates, ho["start_date"], ho["end_date"]) == \
        ho["common_dates_in_held_out"]


# ---------------------------------------------------------------------------
# fx_real
# ---------------------------------------------------------------------------

def test_fx_fixtures_match_manifest():
    fam = "fx_real"
    d = BASE_DIR / fam
    m = _load_json(_manifest_path(fam))
    cols = m["canonical_schema"]
    af = m["all_fixtures"]
    rows_per = af["rows_per_symbol"]
    for filename, meta in m["fixtures"].items():
        dates = _read_csv(
            d / filename, meta["sha256"], meta["size_bytes"], meta["rows"],
            meta["start_date"], meta["end_date"], cols,
        )
        assert meta["rows"] == rows_per[filename], (
            f"{fam}: {filename} row count mismatch with manifest"
        )
        assert dates[0] == af["start_date"][:10] or dates[0] == af["start_date"]
        assert dates[-1] == af["end_date"][:10] or dates[-1] == af["end_date"]
        assert _held_out_count(dates, af["held_out_period"]["start_date"],
                               af["held_out_period"]["end_date"]) > 0


# ---------------------------------------------------------------------------
# largecap_single_name_real
# ---------------------------------------------------------------------------

def test_largecap_fixtures_match_manifest():
    fam = "largecap_single_name_real"
    d = BASE_DIR / fam
    m = _load_json(_manifest_path(fam))
    assert "Yahoo" in str(m["source"]) or "yahoo" in str(m["source"]).lower()
    common = m["common_index"]
    held = m["held_out_verification"]
    symbols = m["symbols"]
    assert symbols == list(m["files"].keys()) or set(symbols) == set(m["files"].keys())
    dates0 = None
    for symbol, meta in m["files"].items():
        path = d / meta["file"]
        dates = _read_csv(
            path, meta["sha256"], meta["file_size_bytes"], meta["rows"],
            str(meta["date_range"]["start"])[:10],
            str(meta["date_range"]["end"])[:10],
            meta["columns"],
        )
        if dates0 is None:
            dates0 = dates
        else:
            assert dates == dates0, f"{fam}: {symbol} differs from common index"
    assert dates0 is not None
    assert len(dates0) == common["rows"]
    assert dates0[0] == str(common["start"])[:10]
    assert dates0[-1] == str(common["end"])[:10]
    assert common.get("identical_across_all_symbols") is True
    assert held.get("held_out_rows_present_in_raw") is True
    ho_start = str(held["held_out_start"])
    ho_end = str(held["held_out_end"])
    assert _held_out_count(dates0, ho_start, ho_end) > 0
    assert _held_out_count(dates0, ho_start, ho_end) == 501


# ---------------------------------------------------------------------------
# crypto_real_expanded
# ---------------------------------------------------------------------------

def test_crypto_expanded_fixtures_match_manifest():
    fam = "crypto_real_expanded"
    d = BASE_DIR / fam
    m = _load_json(_manifest_path(fam))
    cols = m["canonical_schema"]
    af = m["all_fixtures"]
    csv_entries = {k: v for k, v in m["fixtures"].items() if k.endswith(".csv")}
    symbol_entries = {k: v for k, v in csv_entries.items()
                      if k != "COMMON_DATE_INDEX.csv"}
    for filename, meta in symbol_entries.items():
        _read_csv(
            d / filename, meta["sha256"], meta["size_bytes"], meta["rows"],
            meta["start_date"], meta["end_date"], cols,
        )
    ci_meta = csv_entries["COMMON_DATE_INDEX.csv"]
    ci_dates = _read_csv(
        d / "COMMON_DATE_INDEX.csv", ci_meta["sha256"],
        ci_meta.get("size_bytes"), ci_meta.get("rows", af["rows"]),
        ci_meta.get("start_date", af["start_date"]),
        ci_meta.get("end_date", af["end_date"]), ["date"],
    )
    all_sets = []
    for filename in symbol_entries:
        with open(d / filename, newline="") as fh:
            r = csv.reader(fh); next(r)
            all_sets.append({row[0] for row in r})
    inter = sorted(set.intersection(*all_sets))
    assert inter == ci_dates, f"{fam}: intersection of symbols != COMMON_DATE_INDEX"
    assert len(ci_dates) == af["rows"]
    assert ci_dates[0] == af["start_date"] and ci_dates[-1] == af["end_date"]
    ho = af["held_out_period"]
    assert _held_out_count(ci_dates, ho["start_date"], ho["end_date"]) == \
        ho["common_dates_in_held_out"]


# ---------------------------------------------------------------------------
# Standalone runner
# ---------------------------------------------------------------------------

TEST_REGISTRY = [
    ("test_manifests_exist_and_are_valid_json", test_manifests_exist_and_are_valid_json),
    ("test_source_notes_are_honest_real_market", test_source_notes_are_honest_real_market),
    ("test_commodity_fixtures_match_manifest", test_commodity_fixtures_match_manifest),
    ("test_crypto_real_fixtures_match_manifest", test_crypto_real_fixtures_match_manifest),
    ("test_futures_fixtures_match_manifest", test_futures_fixtures_match_manifest),
    ("test_fx_fixtures_match_manifest", test_fx_fixtures_match_manifest),
    ("test_largecap_fixtures_match_manifest", test_largecap_fixtures_match_manifest),
    ("test_crypto_expanded_fixtures_match_manifest", test_crypto_expanded_fixtures_match_manifest),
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
PY