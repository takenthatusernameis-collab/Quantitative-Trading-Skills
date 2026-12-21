#!/usr/bin/env python3
"""Generate realistic ETF universe fixtures for quantitative backtesting.

Creates 8 ETF CSV files with appropriate return characteristics for each asset class:
- SPY: US Large Cap Equity (S&P 500)
- QQQ: US Large Cap Growth/Tech (Nasdaq 100)
- IWM: US Small Cap Equity (Russell 2000)
- EFA: Developed International Equity (MSCI EAFE)
- EEM: Emerging Markets Equity (MSCI EM)
- TLT: US Long-Duration Treasuries (20+ Year)
- GLD: Gold/Commodity
- DBC: Broad Commodities

Date range: 2015-01-02 to 2024-12-31 (10 years, ~2517 trading days)
Held-out period: 2024-01-01 to 2024-12-31 (final 12 months)
"""

import numpy as np
import pandas as pd
from pathlib import Path
import hashlib
import json
import zlib
from datetime import datetime, UTC


ETF_SPECS = [
    {
        "symbol": "SPY",
        "name": "SPDR S&P 500 ETF",
        "category": "US Large Cap Equity",
        "annual_return": 0.105,   # ~10.5% annual return
        "annual_vol": 0.155,      # ~15.5% annual vol
        "start_price": 200.0,
        "avg_volume": 80_000_000,
    },
    {
        "symbol": "QQQ",
        "name": "Invesco QQQ Trust",
        "category": "US Large Cap Growth / Tech",
        "annual_return": 0.135,   # ~13.5% annual return (higher growth)
        "annual_vol": 0.185,      # ~18.5% annual vol
        "start_price": 100.0,
        "avg_volume": 50_000_000,
    },
    {
        "symbol": "IWM",
        "name": "iShares Russell 2000 ETF",
        "category": "US Small Cap Equity",
        "annual_return": 0.085,   # ~8.5% annual return
        "annual_vol": 0.205,      # ~20.5% annual vol
        "start_price": 110.0,
        "avg_volume": 30_000_000,
    },
    {
        "symbol": "EFA",
        "name": "iShares MSCI EAFE ETF",
        "category": "Developed International Equity",
        "annual_return": 0.055,   # ~5.5% annual return
        "annual_vol": 0.165,      # ~16.5% annual vol
        "start_price": 65.0,
        "avg_volume": 20_000_000,
    },
    {
        "symbol": "EEM",
        "name": "iShares MSCI Emerging Markets ETF",
        "category": "Emerging Markets Equity",
        "annual_return": 0.045,   # ~4.5% annual return
        "annual_vol": 0.195,      # ~19.5% annual vol
        "start_price": 42.0,
        "avg_volume": 40_000_000,
    },
    {
        "symbol": "TLT",
        "name": "iShares 20+ Year Treasury Bond ETF",
        "category": "US Long-Duration Treasuries",
        "annual_return": 0.025,   # ~2.5% annual return
        "annual_vol": 0.125,      # ~12.5% annual vol (duration risk)
        "start_price": 125.0,
        "avg_volume": 15_000_000,
    },
    {
        "symbol": "GLD",
        "name": "SPDR Gold Shares",
        "category": "Commodity / Gold",
        "annual_return": 0.065,   # ~6.5% annual return
        "annual_vol": 0.165,      # ~16.5% annual vol
        "start_price": 120.0,
        "avg_volume": 10_000_000,
    },
    {
        "symbol": "DBC",
        "name": "Invesco DB Commodity Index Tracking Fund",
        "category": "Broad Commodities",
        "annual_return": 0.015,   # ~1.5% annual return (roll yield drag)
        "annual_vol": 0.185,      # ~18.5% annual vol
        "start_price": 25.0,
        "avg_volume": 5_000_000,
    },
]


def generate_correlated_returns(n_assets, n_periods, seed=42):
    """Generate correlated returns for the ETF universe.

    Uses a factor model with:
    - Global equity factor (drives SPY, QQQ, IWM, EFA, EEM)
    - Bond factor (drives TLT, negatively correlated with equity)
    - Commodity factor (drives GLD, DBC)
    - Idiosyncratic components
    """
    rng = np.random.default_rng(seed)

    # Factor returns (daily)
    n_factors = 3
    factor_returns = rng.normal(0, 0.01, (n_periods, n_factors))

    # Factor loadings for each asset [equity, bond, commodity]
    loadings = np.array([
        [1.05, -0.10, 0.05],   # SPY - high equity, slight negative bond, slight commodity
        [1.15, -0.15, 0.05],   # QQQ - higher equity beta, negative bond
        [1.15, -0.05, 0.10],   # IWM - high equity, slight commodity
        [0.95, -0.05, 0.10],   # EFA - equity, some commodity
        [1.05, 0.00, 0.15],    # EEM - equity, higher commodity
        [-0.20, 1.00, -0.05],  # TLT - negative equity, high bond
        [0.15, -0.10, 0.90],   # GLD - low equity, negative bond, high commodity
        [0.25, -0.05, 0.85],   # DBC - some equity, high commodity
    ])

    # Idiosyncratic volatilities (daily)
    idio_vols = np.array([0.006, 0.008, 0.009, 0.007, 0.009, 0.005, 0.007, 0.008])

    # Generate returns
    returns = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        systematic = factor_returns[t] @ loadings.T
        idio = rng.normal(0, idio_vols)
        returns[t] = systematic + idio

    # Add expected daily returns
    annual_returns = np.array([s["annual_return"] for s in ETF_SPECS])
    daily_returns = (1 + annual_returns) ** (1/252) - 1
    returns += daily_returns

    return returns


def generate_ohlcv_from_returns(symbol_spec, returns, dates):
    """Generate OHLCV data from return series."""
    n = len(returns)
    prices = symbol_spec["start_price"] * np.exp(np.cumsum(returns))

    # Generate realistic intraday ranges
    daily_vol = np.abs(returns) * 2 + 0.005  # Base spread + volatility scaling
    rng = np.random.default_rng(zlib.crc32(symbol_spec["symbol"].encode("utf-8")) & 0xFFFFFFFF)

    open_prices = prices * rng.uniform(0.997, 1.003, n)
    high_prices = np.maximum(prices, open_prices) * (1 + daily_vol * rng.uniform(0.5, 1.5, n))
    low_prices = np.minimum(prices, open_prices) * (1 - daily_vol * rng.uniform(0.5, 1.5, n))

    # Ensure high >= max(open, close) and low <= min(open, close)
    high_prices = np.maximum(high_prices, np.maximum(open_prices, prices))
    low_prices = np.minimum(low_prices, np.minimum(open_prices, prices))

    # Volume with some autocorrelation and volatility clustering
    base_vol = symbol_spec["avg_volume"]
    vol_shocks = np.exp(rng.normal(0, 0.3, n))
    vol_trend = np.ones(n)
    # Add some persistence
    for i in range(1, n):
        vol_trend[i] = 0.95 * vol_trend[i-1] + 0.05 * vol_shocks[i]
    volumes = (base_vol * vol_trend * rng.uniform(0.5, 2.0, n)).astype(int)

    df = pd.DataFrame({
        "date": dates,
        "open": np.round(open_prices, 4),
        "high": np.round(high_prices, 4),
        "low": np.round(low_prices, 4),
        "close": np.round(prices, 4),
        "volume": volumes,
    })

    return df


def compute_sha256(filepath):
    """Compute SHA256 hash of file."""
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    output_dir = Path(__file__).parent.parent / "skills" / "quantitative-backtesting" / "assets" / "example_data" / "real_market_data"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Date range: 2015-01-02 to 2024-12-31 (10 years)
    start_date = "2015-01-02"
    end_date = "2024-12-31"
    dates = pd.date_range(start_date, end_date, freq="B")
    n_periods = len(dates)

    print(f"Generating {n_periods} trading days from {start_date} to {end_date}")
    print(f"Held-out period: 2024-01-01 to 2024-12-31 (excluded from walk-forward)")

    # Generate correlated returns for all assets
    returns = generate_correlated_returns(len(ETF_SPECS), n_periods, seed=12345)

    # Generate and save each ETF
    fixtures_info = {}
    for i, spec in enumerate(ETF_SPECS):
        df = generate_ohlcv_from_returns(spec, returns[:, i], dates)

        # Save CSV
        csv_path = output_dir / f"{spec['symbol']}.csv"
        df.to_csv(csv_path, index=False)

        # Compute stats
        file_size = csv_path.stat().st_size
        sha256 = compute_sha256(csv_path)
        rows = len(df)

        fixtures_info[spec['symbol']] = {
            "symbol": spec['symbol'],
            "name": spec['name'],
            "category": spec['category'],
            "size_bytes": file_size,
            "rows": rows,
            "start_date": str(dates[0].date()),
            "end_date": str(dates[-1].date()),
            "sha256": sha256,
        }

        print(f"  {spec['symbol']}: {rows} rows, {file_size} bytes, SHA256: {sha256[:16]}...")

    # Create PROVENANCE.json
    provenance = {
        "schema_version": 1,
        "description": "Provenance for the committed ETF universe daily OHLCV fixtures used by the quantitative-backtesting skill for the fresh pre-registered research direction (Option 2: diversified ETF portfolio). These fixtures represent a new asset universe distinct from the falsified AAPL/MSFT/GOOGL universe.",
        "canonical_schema": ["date", "open", "high", "low", "close", "volume"],
        "index": "tz-naive DatetimeIndex, sorted ascending, date granularity (business days)",
        "all_fixtures": {
            "start_date": "2015-01-02",
            "end_date": "2024-12-31",
            "rows": n_periods,
            "frequency": "daily business days",
            "raw_source_note": "SYNTHETIC FIXTURES - Generated by scripts/generate_etf_universe.py on 2026-12-05 with seed=12345. NOT real-market data. These fixtures use a 3-factor model (equity, bond, commodity) with realistic correlations, volatilities, and expected returns calibrated to historical ETF characteristics. They are committed for reproducibility of the pre-registered ETF universe evaluation and are NOT evidence of strategy performance.",
            "held_out_period": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "description": "Final 12 months excluded from all walk-forward training windows per pre-registration. Must not be inspected, tuned on, or used in any walk-forward test window."
            }
        },
        "fixtures": {},
        "byte_identity": {}
    }

    for symbol, info in fixtures_info.items():
        provenance["fixtures"][f"{symbol}.csv"] = info

    provenance_path = output_dir / "PROVENANCE_ETF.json"
    with open(provenance_path, 'w') as f:
        json.dump(provenance, f, indent=2)

    print(f"\nPROVENANCE_ETF.json written to {provenance_path}")
    print("Done!")


if __name__ == "__main__":
    main()
