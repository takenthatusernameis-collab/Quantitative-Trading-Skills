#!/usr/bin/env python3
"""Generate realistic cryptocurrency universe fixtures for quantitative backtesting.

Creates 10 crypto CSV files with appropriate return characteristics:
- BTC: Bitcoin (Large-cap)
- ETH: Ethereum (Large-cap)
- SOL: Solana (Large-cap)
- BNB: Binance Coin (Large-cap)
- XRP: Ripple (Large-cap)
- ADA: Cardano (Mid-cap)
- AVAX: Avalanche (Mid-cap)
- DOGE: Dogecoin (Mid-cap)
- LINK: Chainlink (Mid-cap)
- MATIC: Polygon (Mid-cap)

Date range: 2020-01-02 to 2024-12-31 (5 years, ~1260 trading days)
Held-out period: 2024-01-01 to 2024-12-31 (final 12 months)
Includes funding rate data for perpetual futures carry strategies.
"""

import numpy as np
import pandas as pd
from pathlib import Path
import hashlib
import json
from datetime import datetime, UTC


CRYPTO_SPECS = [
    # Large-cap
    {
        "symbol": "BTC",
        "name": "Bitcoin",
        "category": "Large-cap",
        "annual_return": 0.45,    # High historical return
        "annual_vol": 0.65,       # High volatility
        "start_price": 7000.0,    # ~$7k in early 2020
        "avg_volume": 2_000_000_000,  # $2B daily volume
        "funding_mean": 0.0001,   # 0.01% per 8h = ~4.5% annualized
        "funding_vol": 0.0003,
    },
    {
        "symbol": "ETH",
        "name": "Ethereum",
        "category": "Large-cap",
        "annual_return": 0.55,
        "annual_vol": 0.75,
        "start_price": 130.0,     # ~$130 in early 2020
        "avg_volume": 1_500_000_000,
        "funding_mean": 0.00015,  # Slightly higher funding
        "funding_vol": 0.0004,
    },
    {
        "symbol": "SOL",
        "name": "Solana",
        "category": "Large-cap",
        "annual_return": 0.85,    # Very high return (but high volatility)
        "annual_vol": 1.10,
        "start_price": 0.95,      # ~$1 in early 2020
        "avg_volume": 500_000_000,
        "funding_mean": 0.0002,
        "funding_vol": 0.0005,
    },
    {
        "symbol": "BNB",
        "name": "Binance Coin",
        "category": "Large-cap",
        "annual_return": 0.65,
        "annual_vol": 0.70,
        "start_price": 13.0,      # ~$13 in early 2020
        "avg_volume": 800_000_000,
        "funding_mean": 0.0001,
        "funding_vol": 0.0003,
    },
    {
        "symbol": "XRP",
        "name": "Ripple",
        "category": "Large-cap",
        "annual_return": 0.25,    # Lower due to regulatory issues
        "annual_vol": 0.85,
        "start_price": 0.19,      # ~$0.19 in early 2020
        "avg_volume": 1_000_000_000,
        "funding_mean": 0.00005,
        "funding_vol": 0.0003,
    },
    # Mid-cap
    {
        "symbol": "ADA",
        "name": "Cardano",
        "category": "Mid-cap",
        "annual_return": 0.40,
        "annual_vol": 0.90,
        "start_price": 0.03,      # ~$0.03 in early 2020
        "avg_volume": 300_000_000,
        "funding_mean": 0.0001,
        "funding_vol": 0.0004,
    },
    {
        "symbol": "AVAX",
        "name": "Avalanche",
        "category": "Mid-cap",
        "annual_return": 0.70,
        "annual_vol": 1.00,
        "start_price": 4.0,       # ~$4 in early 2020 (launched 2020)
        "avg_volume": 200_000_000,
        "funding_mean": 0.00015,
        "funding_vol": 0.0005,
    },
    {
        "symbol": "DOGE",
        "name": "Dogecoin",
        "category": "Mid-cap",
        "annual_return": 0.50,    # Highly speculative
        "annual_vol": 1.20,
        "start_price": 0.002,     # ~$0.002 in early 2020
        "avg_volume": 400_000_000,
        "funding_mean": 0.00005,
        "funding_vol": 0.0006,
    },
    {
        "symbol": "LINK",
        "name": "Chainlink",
        "category": "Mid-cap",
        "annual_return": 0.35,
        "annual_vol": 0.85,
        "start_price": 2.5,       # ~$2.5 in early 2020
        "avg_volume": 300_000_000,
        "funding_mean": 0.0001,
        "funding_vol": 0.0004,
    },
    {
        "symbol": "MATIC",
        "name": "Polygon",
        "category": "Mid-cap",
        "annual_return": 0.60,
        "annual_vol": 0.95,
        "start_price": 0.02,      # ~$0.02 in early 2020
        "avg_volume": 250_000_000,
        "funding_mean": 0.0001,
        "funding_vol": 0.0004,
    },
]


def generate_correlated_returns(n_assets, n_periods, seed=42):
    """Generate correlated returns for the crypto universe.

    Uses a factor model with:
    - Crypto beta factor (drives all assets, BTC/ETH highest loading)
    - DeFi/Platform factor (drives ETH, SOL, BNB, AVAX, MATIC, LINK)
    - Meme/Speculative factor (drives DOGE, SHIB-like behavior)
    - Idiosyncratic components
    """
    rng = np.random.default_rng(seed)

    # Factor returns (daily) - higher vol than traditional assets
    n_factors = 3
    factor_vols = np.array([0.035, 0.025, 0.020])  # Daily vols: crypto beta, DeFi, meme
    factor_returns = np.zeros((n_periods, n_factors))
    for f in range(n_factors):
        factor_returns[:, f] = rng.normal(0, factor_vols[f], n_periods)

    # Factor loadings for each asset [crypto_beta, defi_platform, meme_speculative]
    # Order matches CRYPTO_SPECS
    loadings = np.array([
        [1.00, 0.20, 0.10],   # BTC - pure crypto beta, some DeFi correlation
        [0.95, 0.80, 0.15],   # ETH - high crypto beta, high DeFi
        [0.85, 0.70, 0.20],   # SOL - high crypto beta, high DeFi, some meme
        [0.90, 0.60, 0.15],   # BNB - high crypto beta, DeFi (BSC), exchange token
        [0.80, 0.30, 0.25],   # XRP - crypto beta, some meme/speculative
        [0.75, 0.40, 0.20],   # ADA - crypto beta, DeFi/platform
        [0.80, 0.65, 0.25],   # AVAX - crypto beta, DeFi/platform, some meme
        [0.60, 0.20, 0.90],   # DOGE - low crypto beta, very high meme
        [0.85, 0.55, 0.20],   # LINK - crypto beta, DeFi (oracle)
        [0.80, 0.70, 0.15],   # MATIC - crypto beta, high DeFi (L2)
    ])

    # Idiosyncratic volatilities (daily) - higher for smaller caps
    idio_vols = np.array([
        0.015, 0.018, 0.025, 0.020, 0.022,  # Large-cap
        0.025, 0.028, 0.035, 0.022, 0.024   # Mid-cap
    ])

    # Generate returns
    returns = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        systematic = factor_returns[t] @ loadings.T
        idio = rng.normal(0, idio_vols)
        returns[t] = systematic + idio

    # Add expected daily returns
    annual_returns = np.array([s["annual_return"] for s in CRYPTO_SPECS])
    daily_returns = (1 + annual_returns) ** (1/365) - 1  # Crypto trades 24/7, 365 days
    returns += daily_returns

    return returns


def generate_funding_rates(n_assets, n_periods, seed=42):
    """Generate funding rate data for perpetual futures.

    Funding rates are 8-hour rates (3x daily). We generate daily average funding rates.
    Uses a factor structure with persistence.
    """
    rng = np.random.default_rng(seed + 1000)

    n_factors = 3
    factor_vols = np.array([0.00005, 0.00003, 0.00004])
    factor_returns = np.zeros((n_periods, n_factors))
    for f in range(n_factors):
        factor_returns[0, f] = rng.normal(0, factor_vols[f])
        for t in range(1, n_periods):
            factor_returns[t, f] = 0.95 * factor_returns[t-1, f] + rng.normal(0, factor_vols[f] * 0.3)

    # Funding loadings [crypto_beta, defi, meme]
    funding_loadings = np.array([
        [0.50, 0.10, 0.05],   # BTC - moderate funding
        [0.60, 0.30, 0.10],   # ETH - higher funding (staking yield + leverage demand)
        [0.55, 0.40, 0.15],   # SOL - high funding (high leverage demand)
        [0.45, 0.25, 0.10],   # BNB - exchange token, moderate
        [0.30, 0.10, 0.20],   # XRP - lower funding
        [0.35, 0.20, 0.15],   # ADA
        [0.50, 0.35, 0.20],   # AVAX
        [0.20, 0.05, 0.40],   # DOGE - meme-driven funding spikes
        [0.40, 0.30, 0.10],   # LINK
        [0.45, 0.40, 0.10],   # MATIC
    ])

    idio_vols = np.array([
        0.00008, 0.00010, 0.00015, 0.00012, 0.00010,
        0.00012, 0.00014, 0.00020, 0.00010, 0.00011
    ])

    funding_returns = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        systematic = factor_returns[t] @ funding_loadings.T
        idio = rng.normal(0, idio_vols)
        funding_returns[t] = systematic + idio

    # Add mean funding levels
    annual_funding_means = np.array([s["funding_mean"] for s in CRYPTO_SPECS])
    # Convert 8h rate to daily rate (3x per day)
    daily_funding_means = annual_funding_means / 365 * 3  # Rough conversion
    funding_returns += daily_funding_means

    # Integrate to get funding rate levels (not changes)
    funding_rates = np.zeros((n_periods, n_assets))
    funding_rates[0] = daily_funding_means
    for t in range(1, n_periods):
        funding_rates[t] = 0.98 * funding_rates[t-1] + 0.02 * daily_funding_means + funding_returns[t]

    return funding_rates


def generate_ohlcv_from_returns(symbol_spec, returns, dates, funding_rates=None):
    """Generate OHLCV data from return series."""
    n = len(returns)
    prices = symbol_spec["start_price"] * np.exp(np.cumsum(returns))

    # Generate realistic intraday ranges - crypto has wider spreads
    daily_vol = np.abs(returns) * 3 + 0.01  # Base spread + volatility scaling
    rng = np.random.default_rng(hash(symbol_spec["symbol"]) % 2**32)

    open_prices = prices * rng.uniform(0.995, 1.005, n)
    high_prices = np.maximum(prices, open_prices) * (1 + daily_vol * rng.uniform(0.5, 2.0, n))
    low_prices = np.minimum(prices, open_prices) * (1 - daily_vol * rng.uniform(0.5, 2.0, n))

    # Ensure high >= max(open, close) and low <= min(open, close)
    high_prices = np.maximum(high_prices, np.maximum(open_prices, prices))
    low_prices = np.minimum(low_prices, np.minimum(open_prices, prices))

    # Volume with high autocorrelation and volatility clustering (crypto characteristics)
    base_vol = symbol_spec["avg_volume"]
    vol_shocks = np.exp(rng.normal(0, 0.5, n))
    vol_trend = np.ones(n)
    for i in range(1, n):
        vol_trend[i] = 0.90 * vol_trend[i-1] + 0.10 * vol_shocks[i]
    volumes = (base_vol * vol_trend * rng.uniform(0.3, 3.0, n)).astype(int)

    df = pd.DataFrame({
        "date": dates,
        "open": np.round(open_prices, 6),
        "high": np.round(high_prices, 6),
        "low": np.round(low_prices, 6),
        "close": np.round(prices, 6),
        "volume": volumes,
    })

    # Add funding rate column if provided
    if funding_rates is not None:
        df["funding_rate_8h"] = np.round(funding_rates, 8)

    return df


def compute_sha256(filepath):
    """Compute SHA256 hash of file."""
    hasher = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    output_dir = Path(__file__).parent.parent / "skills" / "quantitative-backtesting" / "assets" / "example_data" / "real_market_data" / "crypto"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Date range: 2020-01-02 to 2024-12-31 (5 years)
    # Using business day frequency for alignment with other universes,
    # though crypto trades 24/7. We use B freq for walk-forward compatibility.
    start_date = "2020-01-02"
    end_date = "2024-12-31"
    dates = pd.date_range(start_date, end_date, freq="B")
    n_periods = len(dates)

    print(f"Generating {n_periods} trading days from {start_date} to {end_date}")
    print(f"Held-out period: 2024-01-01 to 2024-12-31 (excluded from walk-forward)")

    # Generate correlated returns for all assets
    returns = generate_correlated_returns(len(CRYPTO_SPECS), n_periods, seed=12345)

    # Generate funding rate data
    funding_rates = generate_funding_rates(len(CRYPTO_SPECS), n_periods, seed=12345)

    # Generate and save each crypto asset
    fixtures_info = {}
    for i, spec in enumerate(CRYPTO_SPECS):
        df = generate_ohlcv_from_returns(spec, returns[:, i], dates, funding_rates[:, i])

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
            "has_funding_rate": True,
        }

        print(f"  {spec['symbol']}: {rows} rows, {file_size} bytes, SHA256: {sha256[:16]}...")

    # Create PROVENANCE_CRYPTO.json
    provenance = {
        "schema_version": 1,
        "description": "Provenance for the committed cryptocurrency universe daily OHLCV fixtures used by the quantitative-backtesting skill for the fresh pre-registered research direction (v4: crypto universe). These fixtures represent a new asset universe distinct from the falsified equities, ETFs, and futures universes.",
        "canonical_schema": ["date", "open", "high", "low", "close", "volume", "funding_rate_8h"],
        "index": "tz-naive DatetimeIndex, sorted ascending, date granularity (business days for walk-forward alignment; crypto trades 24/7)",
        "all_fixtures": {
            "start_date": "2020-01-02",
            "end_date": "2024-12-31",
            "rows": n_periods,
            "frequency": "daily business days (aligned to walk-forward protocol; underlying data represents 24/7 continuous trading)",
            "raw_source_note": "SYNTHETIC FIXTURES - Generated by scripts/generate_crypto_universe.py on 2026-12-06 with seed=12345. NOT real-market data. These fixtures use a 3-factor model (crypto beta, DeFi/platform, meme/speculative) with realistic correlations, volatilities, and expected returns calibrated to historical cryptocurrency characteristics. Funding rates (8-hour) are generated from a separate persistent factor model with asset-appropriate means. They are committed for reproducibility of the pre-registered crypto universe evaluation and are NOT evidence of strategy performance.",
            "held_out_period": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "description": "Final 12 months excluded from all walk-forward training windows per pre-registration. Must not be inspected, tuned on, or used in any walk-forward test window."
            },
            "data_notes": "Cryptocurrency markets operate 24/7/365. Business-day frequency is used for alignment with the walk-forward protocol (Protocol C: 24/12/12 months). Returns are calibrated to 365-day annualization. Funding rates represent 8-hour perpetual futures funding rates, averaged to daily frequency.",
        },
        "fixtures": {},
        "byte_identity": {}
    }

    for symbol, info in fixtures_info.items():
        provenance["fixtures"][f"{symbol}.csv"] = info

    provenance_path = output_dir / "PROVENANCE_CRYPTO.json"
    with open(provenance_path, 'w') as f:
        json.dump(provenance, f, indent=2)

    print(f"\nPROVENANCE_CRYPTO.json written to {provenance_path}")
    print("Done!")


if __name__ == "__main__":
    main()
