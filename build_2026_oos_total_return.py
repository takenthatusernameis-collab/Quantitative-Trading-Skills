#!/usr/bin/env python3
"""Audit (and optionally regenerate) the 2026 total-return dataset from Yahoo.

The price-only 2026 OOS study uses split-adjusted closes with dividends
excluded. This script builds the companion total-return dataset by applying
Yahoo's dividend/split-adjusted close (``adj_close``) to the same 2020-2026
OHLCV panel used by the price-only study.

Method
------
- Fetch AAPL/MSFT daily bars 2020-01-02..2026-12-24 from the Yahoo chart API
  with ``events=div,splits``; the response includes ``adj_close``.
- Verify the fetched raw ``close`` exactly matches the committed 2020-2025
  fixtures and the committed 2026 snapshot for every shared date. Any mismatch
  aborts rather than producing a mixed basis.
- Use exactly the 1754 dates of the price-only panel (the extra 2025-12-31 bar
  Yahoo returns is deliberately excluded so the two studies share one date
  index and split).
- For each row, scale open/high/low/close by ``adj_close / close``. Volume is
  unchanged (share count, not dollar volume). ``raw_close`` is retained for
  audit and for raw-price-basis capacity calculations; the backtest engine
  uses ``close`` (total return) and ignores ``raw_close``.

Default behavior is non-destructive: the freshly built frames are compared to
the committed CSVs. If every CSV hash matches, the script prints OK and writes
nothing. If Yahoo has revised ``adj_close`` (observed as small relative
differences, typically <1e-6), the script reports the differences and exits 2
without modifying the committed snapshot. The committed snapshot is the
authoritative, hash-pinned input to the runner and guard; pass ``--write`` only
for an explicit, deliberate regeneration, which requires re-pinning the
hashes/record and a new pre-registration review.

The transformation is deterministic given the same Yahoo adjustment history;
the committed snapshot is what makes the study reproducible offline.
"""
import argparse
import hashlib
import json
import sys
import tempfile
from datetime import datetime, UTC
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "quantitative-backtesting"
REAL = SKILL / "assets" / "example_data" / "real_market_data"
OUT = REAL / "2026_oos_total_return"
SNAPSHOT = REAL / "2026_oos"
SYMBOLS = ("AAPL", "MSFT")
START = "2020-01-02"
END = "2026-12-24"
FETCH_END = "2026-12-27"

sys.path.insert(0, str(SKILL / "scripts"))
from data_loader import fetch_ohlcv_yahoo  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_raw_panel(symbol: str) -> pd.DataFrame:
    committed = pd.read_csv(REAL / f"{symbol}.csv", parse_dates=["date"])
    snap = pd.read_csv(SNAPSHOT / f"{symbol}_2026.csv", parse_dates=["date"])
    panel = pd.concat([committed, snap], ignore_index=True)
    panel = panel.sort_values("date").reset_index(drop=True)
    if panel["date"].duplicated().any():
        raise ValueError(f"{symbol}: duplicate dates in raw panel")
    return panel


def build_symbol(symbol: str) -> pd.DataFrame:
    raw_panel = load_raw_panel(symbol)
    fetched = fetch_ohlcv_yahoo(symbol, START, FETCH_END, max_retries=3, timeout=30)
    fetched = fetched[fetched["date"].isin(raw_panel["date"])].copy()
    if len(fetched) != len(raw_panel):
        raise ValueError(
            f"{symbol}: fetched {len(fetched)} rows, expected {len(raw_panel)}"
        )
    merged = raw_panel.merge(
        fetched, on="date", suffixes=("_raw", "_fx"), how="left", validate="one_to_one"
    )
    if merged["close_fx"].isna().any():
        raise ValueError(f"{symbol}: missing fetched rows for the raw panel")
    max_mismatch = float((merged["close_raw"] - merged["close_fx"]).abs().max())
    if max_mismatch != 0.0:
        raise ValueError(
            f"{symbol}: raw close mismatch vs Yahoo ({max_mismatch}); "
            "the price basis changed, aborting"
        )
    factor = (merged["adj_close"] / merged["close_fx"]).astype(float)
    if (factor <= 0).any():
        raise ValueError(f"{symbol}: non-positive adjustment factor")
    return pd.DataFrame(
        {
            "date": merged["date"],
            "open": merged["open_raw"] * factor,
            "high": merged["high_raw"] * factor,
            "low": merged["low_raw"] * factor,
            "close": merged["adj_close"],
            "volume": merged["volume_raw"],
            "raw_close": merged["close_raw"],
        }
    )


def provenance_for(frames: dict[str, pd.DataFrame], fetched_at: str) -> dict:
    provenance = {
        "source": "Yahoo Finance chart API (v8/finance/chart) via "
        "skills/quantitative-backtesting/scripts/data_loader.fetch_ohlcv_yahoo",
        "fetch_timestamp": fetched_at,
        "fetch_parameters": {
            "start": START,
            "end": FETCH_END,
            "interval": "1d",
            "events": "div,splits",
            "retries": 3,
            "timeout": 30,
        },
        "universe": "AAPL (strategy), MSFT (second benchmark)",
        "price_basis": "total return: Yahoo adj_close (splits and dividends) applied "
        "to the committed split-adjusted price-only OHLCV; volume is share count",
        "construction": (
            "For each row, factor = adj_close / raw_close; open/high/low/close are "
            "scaled by factor; volume is unchanged; raw_close is retained. The "
            "1754-date panel is identical to the price-only 2026 OOS panel "
            "(2020-01-02..2026-12-24); Yahoo's extra 2025-12-31 bar is excluded "
            "so both studies share one date index."
        ),
        "consistency_checks": {
            "raw_close_matches_committed_and_snapshot": True,
            "panel_rows": 1754,
            "date_range": {"start": START, "end": END},
            "max_abs_raw_close_mismatch": 0.0,
        },
        "known_limitations": [
            "Yahoo adj_close is adjusted using the dividend/split history available "
            "at fetch time; daily returns equal total returns including dividends "
            "paid in each interval.",
            "Volume is unadjusted share volume; capacity for this study is computed "
            "on the raw-price basis because ADV is a raw-dollar quantity.",
            "Single pair (AAPL vs MSFT), single ~1-year 2026 test window; not a "
            "cross-section and not a production-readiness claim.",
        ],
        "files": {},
    }
    for symbol, out in frames.items():
        csv_bytes = out.to_csv(index=False).encode()
        provenance["files"][symbol] = {
            "file": f"{symbol}.csv",
            "sha256": hashlib.sha256(csv_bytes).hexdigest(),
            "file_size_bytes": len(csv_bytes),
            "rows": len(out),
            "columns": list(out.columns),
            "date_range": {
                "start": str(out["date"].min().date()),
                "end": str(out["date"].max().date()),
            },
            "raw_close_source_sha256": sha256(REAL / f"{symbol}.csv"),
            "snapshot_2026_source_sha256": sha256(SNAPSHOT / f"{symbol}_2026.csv"),
            "dividend_adjusted_rows": int(
                ((out["close"] / out["raw_close"]) < 1 - 1e-12).sum()
            ),
        }
    return provenance


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="explicitly overwrite the committed snapshot and provenance "
        "(requires re-pinning hashes/record and review)",
    )
    args = parser.parse_args()

    frames = {symbol: build_symbol(symbol) for symbol in SYMBOLS}
    fetched_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")

    mismatches = []
    for symbol, out in frames.items():
        path = OUT / f"{symbol}.csv"
        if not path.exists():
            mismatches.append((symbol, "missing", None, None))
            continue
        new_buf = tempfile.SpooledTemporaryFile(max_size=10_000_000)
        out.to_csv(new_buf, index=False)
        new_buf.seek(0)
        new_bytes = new_buf.read()
        new_buf.close()
        old_bytes = path.read_bytes()
        if new_bytes != old_bytes:
            old = pd.read_csv(path)
            max_rel = float(
                ((out["close"] - old["close"]).abs() / old["close"]).max()
            )
            mismatches.append((symbol, "csv differs", max_rel, len(out)))

    if mismatches:
        print("Fresh Yahoo build differs from the committed snapshot:", file=sys.stderr)
        for symbol, reason, max_rel, rows in mismatches:
            if reason == "csv differs":
                print(
                    f"  {symbol}: {reason}; max relative close difference "
                    f"{max_rel:.3e}; rows {rows}",
                    file=sys.stderr,
                )
            else:
                print(f"  {symbol}: {reason}", file=sys.stderr)
        print(
            "Committed snapshot left unchanged. The runner/guard use the "
            "hash-pinned snapshot. If this is an intentional regeneration, "
            "review and re-pin the hashes/record explicitly (--write).",
            file=sys.stderr,
        )
        if not args.write:
            return 2

    prov = provenance_for(frames, fetched_at)
    if args.write:
        for symbol, out in frames.items():
            out.to_csv(OUT / f"{symbol}.csv", index=False)
        (OUT / "PROVENANCE_2026_OOS_TOTAL_RETURN.json").write_text(
            json.dumps(prov, indent=2, default=str) + "\n"
        )
        print("Wrote regenerated total-return dataset and provenance (--write).")
        return 0

    print("OK: committed total-return snapshot matches the fresh Yahoo build "
          "(CSV hashes identical).")
    return 0


if __name__ == "__main__":
    sys.exit(main())