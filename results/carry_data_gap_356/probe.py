#!/usr/bin/env python3
"""Reproducible scan for committed real-market fixtures carrying a true carry field.

A true carry signal requires ``annualized_carry`` or an equivalent dividend
yield / roll-yield field. The canonical ETF schemas are OHLCV-only, so the
expected result is zero carry columns in every real-market ETF, sector, commodity,
and index-ETF fixture. Synthetic FX/futures fixtures do carry ``annualized_carry``
but are inadmissible for a real-market carry verdict.

Exit codes: 0 = gap confirmed, 1 = a real-market fixture has a carry column,
2 = scan error.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = (
    Path(__file__).resolve().parents[2]
    / "skills"
    / "quantitative-backtesting"
    / "assets"
    / "example_data"
    / "real_market_data"
)
CARRY_COLUMNS = {
    "annualized_carry",
    "carry",
    "dividend_yield",
    "dividend",
    "roll_yield",
    "roll yield",
}
SYNTHETIC_RE = re.compile(r"SYNTHETIC FIXTURES|NOT REAL-MARKET DATA", re.IGNORECASE)


def provenance_note(csv_path: Path) -> str:
    notes = []
    for jpath in sorted(csv_path.parent.glob("PROVENANCE*.json")):
        try:
            doc = json.loads(jpath.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        for key in ("raw_source_note",):
            if isinstance(doc.get(key), str):
                notes.append(doc[key])
        all_fixtures = doc.get("all_fixtures")
        if isinstance(all_fixtures, dict) and isinstance(all_fixtures.get("raw_source_note"), str):
            notes.append(all_fixtures["raw_source_note"])
    return " ".join(notes)


def is_synthetic(csv_path: Path) -> bool:
    return bool(SYNTHETIC_RE.search(provenance_note(csv_path)))


def scan(csv_path: Path):
    with csv_path.open(newline="") as handle:
        reader = csv.reader(handle)
        try:
            header = next(reader)
        except StopIteration:
            return None
        first_row = None
        last_row = None
        rows = 0
        for row in reader:
            if first_row is None:
                first_row = row
            last_row = row
            rows += 1
    normalized = {column.strip().lower() for column in header}
    carry = sorted(normalized & CARRY_COLUMNS)
    asset_class = "root" if csv_path.parent == ROOT else csv_path.parent.name
    return {
        "path": csv_path.relative_to(ROOT).as_posix(),
        "asset_class": asset_class,
        "rows": rows,
        "first_date": first_row[0] if first_row else "",
        "last_date": last_row[0] if last_row else "",
        "n_columns": len(header),
        "carry_columns": "|".join(carry),
        "synthetic": "yes" if is_synthetic(csv_path) else "no",
        "provenance_json": "|".join(
            p.name for p in sorted(csv_path.parent.glob("PROVENANCE*.json"))
        ),
    }


def main() -> int:
    files = sorted(ROOT.rglob("*.csv"))
    records = [scan(path) for path in files]
    records = [record for record in records if record]

    real_carry = [
        record
        for record in records
        if record["carry_columns"] and record["synthetic"] == "no"
    ]
    synthetic_carry = [
        record for record in records if record["carry_columns"] and record["synthetic"] == "yes"
    ]
    real_ohlcv = [record for record in records if record["synthetic"] == "no"]

    manifest = Path(__file__).resolve().parent / "manifest.tsv"
    columns = [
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
    with manifest.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, delimiter="\t")
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    **record,
                "first_date": record["first_date"],
                "last_date": record["last_date"],
                }
            )

    summary = {
        "root": str(ROOT),
        "csv_files": len(records),
        "real_market_files": len(real_ohlcv),
        "synthetic_files": len(records) - len(real_ohlcv),
        "real_market_files_with_carry": len(real_carry),
        "synthetic_files_with_carry": len(synthetic_carry),
        "real_carry_paths": [record["path"] for record in real_carry],
        "synthetic_carry_paths": len(synthetic_carry),
        "gap_confirmed": not real_carry,
        "manifest": str(manifest),
    }
    print(json.dumps(summary, indent=2))
    return 0 if summary["gap_confirmed"] else 1


if __name__ == "__main__":
    sys.exit(main())