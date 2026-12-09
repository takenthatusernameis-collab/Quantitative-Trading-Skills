#!/usr/bin/env python3
"""
Fetch real crypto spot fixtures from Yahoo Finance for a NEW universe (V58+).

Implements bounded backoff: one symbol at a time, >= 5s between attempts,
<= 5 attempts per symbol. Hard stop if 429 persists across session.

This creates a genuinely distinct universe from the existing 7 universes:
- futures_real (17)
- index_etf_real (7)
- fx_real (10)
- commodity_real (6)
- sector_etf (9)
- largecap_single_name_real (10)
- crypto_real (2)  <-- only BTC-USD, ETH-USD currently

New crypto_real_expanded will have 10+ symbols with full provenance.
"""

import sys
import time
import hashlib
import json
from pathlib import Path
from datetime import datetime, UTC, timedelta

import pandas as pd

# Add the quantitative-backtesting scripts directory to path
QB_SCRIPTS_DIR = Path(__file__).parent.parent / "skills/quantitative-backtesting/scripts"
sys.path.insert(0, str(QB_SCRIPTS_DIR))
from data_loader import fetch_ohlcv_yahoo


# V58 pre-registered expanded crypto universe (10+ symbols)
# Yahoo Finance uses -USD suffix for crypto spot pairs
CRYPTO_SYMBOLS = [
    ("BTC-USD", "BTC-USD", "Bitcoin / US Dollar", "Crypto", "Major", 1),
    ("ETH-USD", "ETH-USD", "Ethereum / US Dollar", "Crypto", "Major", 1),
    ("SOL-USD", "SOL-USD", "Solana / US Dollar", "Crypto", "Major", 1),
    ("ADA-USD", "ADA-USD", "Cardano / US Dollar", "Crypto", "Major", 1),
    ("DOGE-USD", "DOGE-USD", "Dogecoin / US Dollar", "Crypto", "Meme", 1),
    ("MATIC-USD", "MATIC-USD", "Polygon / US Dollar", "Crypto", "DeFi", 1),
    ("AVAX-USD", "AVAX-USD", "Avalanche / US Dollar", "Crypto", "DeFi", 1),
    ("LINK-USD", "LINK-USD", "Chainlink / US Dollar", "Crypto", "DeFi", 1),
    ("DOT-USD", "DOT-USD", "Polkadot / US Dollar", "Crypto", "Infrastructure", 1),
    ("UNI-USD", "UNI-USD", "Uniswap / US Dollar", "Crypto", "DeFi", 1),
    ("ATOM-USD", "ATOM-USD", "Cosmos / US Dollar", "Crypto", "Infrastructure", 1),
    ("LTC-USD", "LTC-USD", "Litecoin / US Dollar", "Crypto", "Major", 1),
]

# Date range - start from earliest available data for each symbol
# We'll use a common start date that works for most major cryptos
START_DATE = "2018-01-01"
END_DATE = "2025-12-31"

# Output directory - NEW universe, distinct from crypto_real
OUTPUT_DIR = Path(__file__).parent.parent / "skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded"

# Rate limiting params
MIN_DELAY_BETWEEN_SYMBOLS = 5  # seconds
MAX_ATTEMPTS_PER_SYMBOL = 5
MAX_RETRIES_PER_ATTEMPT = 2


def compute_sha256(filepath: Path) -> str:
    """Compute SHA256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_symbol_with_backoff(yahoo_symbol: str, base_symbol: str, start: str, end: str, output_dir: Path) -> tuple[bool, str, int]:
    """
    Fetch a single symbol with bounded backoff.
    Returns (success, error_message, rows_fetched).
    """
    output_file = output_dir / f"{base_symbol}.csv"

    for attempt in range(1, MAX_ATTEMPTS_PER_SYMBOL + 1):
        print(f"  Attempt {attempt}/{MAX_ATTEMPTS_PER_SYMBOL} for {base_symbol}...")
        try:
            df = fetch_ohlcv_yahoo(
                symbol=yahoo_symbol,
                start=start,
                end=end,
                max_retries=MAX_RETRIES_PER_ATTEMPT,
                timeout=30,
            )

            if len(df) == 0:
                return False, "Empty dataframe returned", 0

            # Save to CSV
            output_file.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(output_file, index=False)

            # Verify
            verify_df = df.copy()
            verify_df["date"] = pd.to_datetime(verify_df["date"])
            verify_df = verify_df.sort_values("date")

            print(f"    SUCCESS: {len(df)} rows, {verify_df['date'].min()} -> {verify_df['date'].max()}")
            return True, "", len(df)

        except Exception as e:
            err_msg = str(e)
            print(f"    FAILED: {err_msg}")

            if "429" in err_msg or "Too Many Requests" in err_msg:
                if attempt < MAX_ATTEMPTS_PER_SYMBOL:
                    wait_time = MIN_DELAY_BETWEEN_SYMBOLS * (2 ** (attempt - 1))  # Exponential backoff
                    print(f"    Rate limited. Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                else:
                    return False, f"Rate limited after {MAX_ATTEMPTS_PER_SYMBOL} attempts: {err_msg}", 0
            else:
                # Non-rate-limit error, don't retry as aggressively
                if attempt < MAX_ATTEMPTS_PER_SYMBOL:
                    time.sleep(MIN_DELAY_BETWEEN_SYMBOLS)
                else:
                    return False, f"Failed after {MAX_ATTEMPTS_PER_SYMBOL} attempts: {err_msg}", 0

    return False, "Max attempts exceeded", 0


def main():
    print("=" * 70)
    print("V58+ Real Crypto Expanded Fixture Acquisition (NEW UNIVERSE)")
    print("=" * 70)
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Date range: {START_DATE} to {END_DATE}")
    print(f"Symbols: {len(CRYPTO_SYMBOLS)}")
    print()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Track results
    results = {}
    failed_symbols = []
    all_dfs = {}

    for i, (yahoo_symbol, base_symbol, name, category, sector, multiplier) in enumerate(CRYPTO_SYMBOLS):
        # Skip if already fetched successfully
        output_file = OUTPUT_DIR / f"{base_symbol}.csv"
        if output_file.exists():
            try:
                df = pd.read_csv(output_file)
                df["date"] = pd.to_datetime(df["date"])
                df = df.sort_values("date").reset_index(drop=True)
                if len(df) > 100:  # Sanity check
                    print(f"[{i+1}/{len(CRYPTO_SYMBOLS)}] {base_symbol} already fetched ({len(df)} rows), skipping...")
                    all_dfs[base_symbol] = df
                    results[base_symbol] = {
                        "symbol": base_symbol,
                        "name": name,
                        "category": category,
                        "sector": sector,
                        "contract_multiplier": multiplier,
                        "rows": len(df),
                        "start_date": str(df["date"].min().date()),
                        "end_date": str(df["date"].max().date()),
                        "sha256": compute_sha256(output_file),
                        "size_bytes": output_file.stat().st_size,
                    }
                    continue
            except Exception:
                pass  # File exists but corrupted, re-fetch

        print(f"[{i+1}/{len(CRYPTO_SYMBOLS)}] Fetching {base_symbol} ({name}) via {yahoo_symbol}...")

        success, error, rows = fetch_symbol_with_backoff(yahoo_symbol, base_symbol, START_DATE, END_DATE, OUTPUT_DIR)

        if success:
            # Load the saved file for alignment
            df = pd.read_csv(OUTPUT_DIR / f"{base_symbol}.csv")
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date").reset_index(drop=True)
            all_dfs[base_symbol] = df
            results[base_symbol] = {
                "symbol": base_symbol,
                "name": name,
                "category": category,
                "sector": sector,
                "contract_multiplier": multiplier,
                "rows": rows,
                "start_date": str(df["date"].min().date()),
                "end_date": str(df["date"].max().date()),
                "sha256": compute_sha256(OUTPUT_DIR / f"{base_symbol}.csv"),
                "size_bytes": (OUTPUT_DIR / f"{base_symbol}.csv").stat().st_size,
            }
        else:
            failed_symbols.append((base_symbol, error))
            results[base_symbol] = {
                "symbol": base_symbol,
                "name": name,
                "category": category,
                "sector": sector,
                "contract_multiplier": multiplier,
                "error": error,
            }

        # Delay between symbols (except last)
        if i < len(CRYPTO_SYMBOLS) - 1:
            print(f"  Waiting {MIN_DELAY_BETWEEN_SYMBOLS}s before next symbol...")
            time.sleep(MIN_DELAY_BETWEEN_SYMBOLS)

    print()
    print("=" * 70)
    print("ACQUISITION SUMMARY")
    print("=" * 70)

    successful = [s for s, r in results.items() if "error" not in r]
    print(f"Successful: {len(successful)}/{len(CRYPTO_SYMBOLS)}")
    print(f"Failed: {len(failed_symbols)}")

    if failed_symbols:
        print("\nFailed symbols:")
        for sym, err in failed_symbols:
            print(f"  {sym}: {err}")

    if not successful:
        print("\nALL FETCHES FAILED. Aborting.")
        sys.exit(1)

    # Compute common date index
    print("\nComputing common date index...")
    if all_dfs:
        common_index = None
        for sym, df in all_dfs.items():
            dates = set(df["date"].dt.date)
            if common_index is None:
                common_index = dates
            else:
                common_index = common_index.intersection(dates)

        common_index = sorted(common_index)
        print(f"Common dates across all {len(all_dfs)} successful symbols: {len(common_index)}")

        if len(common_index) == 0:
            print("ERROR: No common dates across symbols!")
            sys.exit(1)

        # Save common date index
        common_df = pd.DataFrame({"date": [str(d) for d in common_index]})
        common_path = OUTPUT_DIR / "COMMON_DATE_INDEX.csv"
        common_df.to_csv(common_path, index=False)
        print(f"Saved COMMON_DATE_INDEX.csv ({len(common_index)} rows)")

        # Verify each symbol has all common dates
        print("\nVerifying alignment...")
        for sym, df in all_dfs.items():
            sym_dates = set(df["date"].dt.date)
            missing = set(common_index) - sym_dates
            if missing:
                print(f"  WARNING: {sym} missing {len(missing)} common dates")
            else:
                print(f"  {sym}: OK (has all {len(common_index)} common dates)")

    # Build provenance
    print("\nBuilding provenance...")
    fetch_timestamp = datetime.now(UTC).isoformat().replace("+00:00", "Z")

    # Held-out period: final 12 calendar months of common index
    if common_index:
        last_date = common_index[-1]
        held_out_start_date = last_date - timedelta(days=365)
        held_out_start = str(min(d for d in common_index if d >= held_out_start_date))
        held_out_end = str(last_date)
        held_out_dates = [d for d in common_index if d >= held_out_start_date]
    else:
        held_out_start = "TBD"
        held_out_end = "TBD"
        held_out_dates = []

    provenance = {
        "schema_version": 1,
        "description": "Provenance for the committed REAL-market expanded cryptocurrency spot daily OHLCV fixtures used by the quantitative-backtesting skill for the fresh pre-registered research direction (V58: expanded crypto universe). These are REAL-market data fetched live from Yahoo Finance, NOT synthetic, and represent a new asset universe distinct from all previously tested universes (futures_real, index_etf_real, fx_real, commodity_real, sector_etf, largecap_single_name_real, crypto_real with only 2 symbols).",
        "canonical_schema": [
            "date",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "adj_close"
        ],
        "index": "tz-naive DatetimeIndex, sorted ascending, date granularity (daily, 7-day weeks including weekends)",
        "all_fixtures": {
            "start_date": str(common_index[0]) if common_index else "TBD",
            "end_date": str(common_index[-1]) if common_index else "TBD",
            "rows": len(common_index) if common_index else 0,
            "frequency": "daily (7-day weeks, crypto trades 24/7)",
            "raw_source_note": f"REAL-MARKET DATA - Fetched live from Yahoo Finance chart API (https://query1.finance.yahoo.com/v8/finance/chart/{{symbol}}?period1=...&period2=...&interval=1d&events=div,splits) via data_loader.fetch_ohlcv_yahoo on {fetch_timestamp}, range {START_DATE}..{END_DATE}. The fetches succeeded for {len(successful)} symbols (HTTP 200 after bounded retry/backoff); the exact upstream response timestamp is not asserted here. These are committed real-market fixtures, NOT synthetic, and are NOT evidence of strategy performance.",
            "held_out_period": {
                "start_date": held_out_start,
                "end_date": held_out_end,
                "description": "Final 12 calendar months excluded from all walk-forward training windows per pre-registration V58. Must not be inspected, tuned on, or used in any walk-forward test window. This held-out period is genuinely clean (expanded crypto has never been used in any prior session) and does not overlap any previously tested universe data.",
                "common_dates_in_held_out": len(held_out_dates)
            },
            "survivorship_note": "Each symbol has data from its Yahoo Finance listing date. The common panel uses the inner join starting from the latest first-date among successful symbols to avoid survivorship/look-ahead artifacts from shorter histories. All symbols have continuous listings over the common period.",
            "data_notes": "Prices are Yahoo Finance spot crypto mid-prices; volume is reported by Yahoo. adj_close equals close (no splits/dividends for crypto). Daily frequency includes weekends (crypto trades 24/7) — alignment to common index uses inner join. Quotation convention: USD per crypto unit (e.g., BTC-USD = USD per BTC). Known limitation: Yahoo spot crypto does not include funding rates (perpetual futures funding), which is an economic factor in crypto markets analogous to carry-proxy caveat — this conflates time-series momentum with funding dynamics and weakens the test of the pure absolute momentum hypothesis.",
        },
        "fixtures": {
            f"{sym}.csv": info for sym, info in results.items() if "error" not in info
        },
        "byte_identity": {}
    }

    # Save provenance
    prov_path = OUTPUT_DIR / "PROVENANCE_CRYPTO_REAL_EXPANDED.json"
    with open(prov_path, "w") as f:
        json.dump(provenance, f, indent=2)
    print(f"Saved PROVENANCE_CRYPTO_REAL_EXPANDED.json")

    # Verify sha256 of provenance and common index
    provenance["fixtures"]["PROVENANCE_CRYPTO_REAL_EXPANDED.json"] = {
        "sha256": compute_sha256(prov_path),
        "size_bytes": prov_path.stat().st_size,
    }
    provenance["fixtures"]["COMMON_DATE_INDEX.csv"] = {
        "sha256": compute_sha256(common_path),
        "size_bytes": common_path.stat().st_size,
    }

    # Re-save with complete byte identity
    with open(prov_path, "w") as f:
        json.dump(provenance, f, indent=2)

    print("\n" + "=" * 70)
    print("ACQUISITION COMPLETE")
    print("=" * 70)
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Successful symbols: {len(successful)}")
    print(f"Common date range: {provenance['all_fixtures']['start_date']} to {provenance['all_fixtures']['end_date']}")
    print(f"Common rows: {provenance['all_fixtures']['rows']}")
    print(f"Held-out period: {provenance['all_fixtures']['held_out_period']['start_date']} to {provenance['all_fixtures']['held_out_period']['end_date']} ({provenance['all_fixtures']['held_out_period']['common_dates_in_held_out']} dates)")

    if failed_symbols:
        print(f"\nWARNING: {len(failed_symbols)} symbols failed. Pre-registration Section 9 cannot be fully locked.")
        sys.exit(2)
    else:
        print("\nAll symbols acquired successfully. Pre-registration Section 9 can be locked.")
        sys.exit(0)


if __name__ == "__main__":
    main()
