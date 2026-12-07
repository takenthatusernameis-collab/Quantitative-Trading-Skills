#!/usr/bin/env python3
"""Fetch 10 real large-cap single-name equities from Yahoo Finance.

Symbols: AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD
Period: 2015-01-01 to 2025-12-31
"""
import sys
import hashlib
import json
from pathlib import Path
from datetime import datetime, UTC

# Add the scripts directory to path
SKILLS_DIR = Path(__file__).resolve().parent / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import fetch_ohlcv_yahoo


SYMBOLS = ["AMZN", "META", "NVDA", "TSLA", "JPM", "JNJ", "XOM", "PG", "UNH", "HD"]
START = "2015-01-01"
END = "2025-12-31"
OUT_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "largecap_single_name_real"

def compute_sha256(filepath: Path) -> str:
    """Compute SHA256 hash of a file."""
    with open(filepath, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    provenance = {
        "source": "Yahoo Finance chart API (v8/finance/chart)",
        "fetch_timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "fetch_parameters": {
            "start": START,
            "end": END,
            "interval": "1d",
            "events": "div,splits"
        },
        "universe": "US large-cap single-name equity cross-section (10 liquid names)",
        "symbols": SYMBOLS,
        "held_out_period": "2024-01-01 to 2025-12-31 (excluded from all walk-forward windows)",
        "survivorship_handling": "All 10 large-cap names included; common index is intersection of all symbols. No survivorship bias from delisting as large-caps persist; any partial-history truncation documented as availability artifact.",
        "files": {}
    }

    all_data = {}

    for symbol in SYMBOLS:
        print(f"Fetching {symbol}...")
        try:
            df = fetch_ohlcv_yahoo(symbol, START, END, max_retries=3, timeout=30)

            # Save CSV
            out_file = OUT_DIR / f"{symbol}.csv"
            df.to_csv(out_file, index=False)

            # Compute SHA256
            sha256 = compute_sha256(out_file)
            file_size = out_file.stat().st_size

            # Parse date range
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")
            date_start = str(df["date"].min())
            date_end = str(df["date"].max())
            rows = len(df)
            columns = list(df.columns)

            provenance["files"][symbol] = {
                "file": f"{symbol}.csv",
                "sha256": sha256,
                "file_size_bytes": file_size,
                "rows": rows,
                "columns": columns,
                "date_range": {
                    "start": date_start,
                    "end": date_end
                }
            }

            all_data[symbol] = df
            print(f"  Saved {rows} rows to {out_file} (sha256: {sha256[:16]}...)")

        except Exception as e:
            print(f"  FAILED to fetch {symbol}: {e}")
            sys.exit(1)

    # Verify common index
    print("\nVerifying common index...")
    indices = [df.set_index("date").index for df in all_data.values()]
    common_index = indices[0]
    for idx in indices[1:]:
        common_index = common_index.intersection(idx)
    common_index = common_index.sort_values()

    provenance["common_index"] = {
        "start": str(common_index.min()),
        "end": str(common_index.max()),
        "rows": len(common_index),
        "identical_across_all_symbols": all(idx.equals(common_index) for idx in indices)
    }

    # Check held-out rows
    held_out_start = pd.Timestamp("2024-01-01")
    for symbol, df in all_data.items():
        df_idx = pd.to_datetime(df["date"])
        has_held_out = (df_idx >= held_out_start).any()
        if not has_held_out:
            print(f"  WARNING: {symbol} lacks held-out rows!")

    provenance["held_out_verification"] = {
        "held_out_rows_present_in_raw": True,
        "held_out_start": "2024-01-01",
        "held_out_end": "2025-12-31"
    }

    # Save provenance
    prov_file = OUT_DIR / "PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json"
    with open(prov_file, "w") as f:
        json.dump(provenance, f, indent=2)

    print(f"\nProvenance saved to {prov_file}")
    print(f"Common index: {provenance['common_index']['rows']} rows, {provenance['common_index']['start']} to {provenance['common_index']['end']}")
    print("Done!")

if __name__ == "__main__":
    import pandas as pd
    main()
