#!/usr/bin/env python3
"""Generate realistic futures universe fixtures for quantitative backtesting.

Creates 17 liquid futures contract CSV files with appropriate return characteristics:
- Equity Index: ES, NQ, RTY
- Rates: ZB, ZN, ZF
- Energy: CL, NG
- Metals: GC, SI, HG
- Agriculture: ZC, ZW, ZS
- FX: 6E, 6J, 6B

Date range: 2015-01-02 to 2024-12-31 (10 years, ~2517 trading days)
Held-out period: 2024-01-01 to 2024-12-31 (final 12 months)
Roll methodology: Monthly roll to front month, synthetic continuous contract
"""

import numpy as np
import pandas as pd
from pathlib import Path
import hashlib
import json
from datetime import datetime, UTC


FUTURES_SPECS = [
    # Equity Index
    {
        "symbol": "ES",
        "name": "E-mini S&P 500",
        "category": "Equity Index",
        "sector": "Equity",
        "annual_return": 0.085,   # Equity risk premium
        "annual_vol": 0.155,
        "start_price": 2000.0,
        "contract_multiplier": 50,
        "avg_volume": 1_500_000,
        "carry_mean": 0.015,   # Dividend yield ~1.5%, financing cost ~0%
        "carry_vol": 0.005,
    },
    {
        "symbol": "NQ",
        "name": "E-mini Nasdaq 100",
        "category": "Equity Index",
        "sector": "Equity",
        "annual_return": 0.120,   # Higher growth
        "annual_vol": 0.195,
        "start_price": 5000.0,
        "contract_multiplier": 20,
        "avg_volume": 400_000,
        "carry_mean": 0.005,   # Low div yield, higher growth
        "carry_vol": 0.003,
    },
    {
        "symbol": "RTY",
        "name": "E-mini Russell 2000",
        "category": "Equity Index",
        "sector": "Equity",
        "annual_return": 0.075,
        "annual_vol": 0.215,
        "start_price": 1200.0,
        "contract_multiplier": 50,
        "avg_volume": 200_000,
        "carry_mean": 0.010,   # Small cap dividend yield
        "carry_vol": 0.005,
    },
    # Rates
    {
        "symbol": "ZB",
        "name": "30-Year US Treasury Bond",
        "category": "Rates",
        "sector": "Fixed Income",
        "annual_return": 0.025,
        "annual_vol": 0.105,
        "start_price": 150.0,
        "contract_multiplier": 1000,
        "avg_volume": 300_000,
        "carry_mean": 0.025,   # Term premium, upward sloping curve
        "carry_vol": 0.010,
    },
    {
        "symbol": "ZN",
        "name": "10-Year US Treasury Note",
        "category": "Rates",
        "sector": "Fixed Income",
        "annual_return": 0.020,
        "annual_vol": 0.065,
        "start_price": 125.0,
        "contract_multiplier": 1000,
        "avg_volume": 800_000,
        "carry_mean": 0.018,   # Term premium
        "carry_vol": 0.008,
    },
    {
        "symbol": "ZF",
        "name": "5-Year US Treasury Note",
        "category": "Rates",
        "sector": "Fixed Income",
        "annual_return": 0.018,
        "annual_vol": 0.045,
        "start_price": 115.0,
        "contract_multiplier": 1000,
        "avg_volume": 600_000,
        "carry_mean": 0.012,   # Smaller term premium
        "carry_vol": 0.005,
    },
    # Energy
    {
        "symbol": "CL",
        "name": "WTI Crude Oil",
        "category": "Energy",
        "sector": "Commodity",
        "annual_return": 0.020,   # Roll yield drag
        "annual_vol": 0.305,
        "start_price": 60.0,
        "contract_multiplier": 1000,
        "avg_volume": 1_000_000,
        "carry_mean": -0.050,  # Contango, roll yield drag
        "carry_vol": 0.030,
    },
    {
        "symbol": "NG",
        "name": "Henry Hub Natural Gas",
        "category": "Energy",
        "sector": "Commodity",
        "annual_return": -0.050,  # Strong roll yield drag
        "annual_vol": 0.455,
        "start_price": 3.5,
        "contract_multiplier": 10000,
        "avg_volume": 400_000,
        "carry_mean": -0.100,  # Strong contango
        "carry_vol": 0.050,
    },
    # Metals
    {
        "symbol": "GC",
        "name": "Gold",
        "category": "Metals",
        "sector": "Commodity",
        "annual_return": 0.055,
        "annual_vol": 0.155,
        "start_price": 1200.0,
        "contract_multiplier": 100,
        "avg_volume": 300_000,
        "carry_mean": -0.015,  # Storage/insurance costs
        "carry_vol": 0.005,
    },
    {
        "symbol": "SI",
        "name": "Silver",
        "category": "Metals",
        "sector": "Commodity",
        "annual_return": 0.045,
        "annual_vol": 0.225,
        "start_price": 18.0,
        "contract_multiplier": 5000,
        "avg_volume": 150_000,
        "carry_mean": -0.020,  # Storage costs
        "carry_vol": 0.008,
    },
    {
        "symbol": "HG",
        "name": "Copper",
        "category": "Metals",
        "sector": "Commodity",
        "annual_return": 0.035,
        "annual_vol": 0.205,
        "start_price": 3.0,
        "contract_multiplier": 25000,
        "avg_volume": 100_000,
        "carry_mean": -0.010,  # Small storage cost
        "carry_vol": 0.008,
    },
    # Agriculture
    {
        "symbol": "ZC",
        "name": "Corn",
        "category": "Agriculture",
        "sector": "Commodity",
        "annual_return": -0.010,  # Roll yield drag
        "annual_vol": 0.225,
        "start_price": 400.0,
        "contract_multiplier": 5000,
        "avg_volume": 400_000,
        "carry_mean": -0.030,  # Storage costs, contango
        "carry_vol": 0.015,
    },
    {
        "symbol": "ZW",
        "name": "Wheat",
        "category": "Agriculture",
        "sector": "Commodity",
        "annual_return": -0.015,
        "annual_vol": 0.255,
        "start_price": 550.0,
        "contract_multiplier": 5000,
        "avg_volume": 200_000,
        "carry_mean": -0.035,  # Storage costs
        "carry_vol": 0.015,
    },
    {
        "symbol": "ZS",
        "name": "Soybeans",
        "category": "Agriculture",
        "sector": "Commodity",
        "annual_return": 0.005,
        "annual_vol": 0.205,
        "start_price": 1000.0,
        "contract_multiplier": 5000,
        "avg_volume": 250_000,
        "carry_mean": -0.025,  # Storage costs
        "carry_vol": 0.012,
    },
    # FX
    {
        "symbol": "6E",
        "name": "Euro FX",
        "category": "Currency",
        "sector": "FX",
        "annual_return": 0.005,
        "annual_vol": 0.095,
        "start_price": 1.15,
        "contract_multiplier": 125000,
        "avg_volume": 400_000,
        "carry_mean": 0.010,   # EUR/USD rate differential
        "carry_vol": 0.008,
    },
    {
        "symbol": "6J",
        "name": "Japanese Yen FX",
        "category": "Currency",
        "sector": "FX",
        "annual_return": -0.005,
        "annual_vol": 0.105,
        "start_price": 0.009,
        "contract_multiplier": 12500000,
        "avg_volume": 200_000,
        "carry_mean": -0.025,  # JPY low rates, negative carry vs USD
        "carry_vol": 0.010,
    },
    {
        "symbol": "6B",
        "name": "British Pound FX",
        "category": "Currency",
        "sector": "FX",
        "annual_return": 0.000,
        "annual_vol": 0.105,
        "start_price": 1.35,
        "contract_multiplier": 62500,
        "avg_volume": 150_000,
        "carry_mean": 0.015,   # GBP rate differential
        "carry_vol": 0.010,
    },
]


def generate_correlated_returns(n_assets, n_periods, seed=42):
    """Generate correlated returns for the futures universe.

    Uses a 4-factor model:
    - Global equity factor (drives ES, NQ, RTY)
    - Rates factor (drives ZB, ZN, ZF, negatively correlated with equity)
    - Commodity factor (drives CL, NG, GC, SI, HG, ZC, ZW, ZS)
    - FX factor (drives 6E, 6J, 6B)
    - Idiosyncratic components
    """
    rng = np.random.default_rng(seed)

    # Factor returns (daily)
    n_factors = 4
    # Daily factor vols: equity ~1%, rates ~0.4%, commodity ~1.2%, FX ~0.6%
    factor_vols = np.array([0.010, 0.004, 0.012, 0.006])
    factor_returns = np.zeros((n_periods, n_factors))
    for f in range(n_factors):
        factor_returns[:, f] = rng.normal(0, factor_vols[f], n_periods)

    # Factor loadings for each asset [equity, rates, commodity, FX]
    # Order matches FUTURES_SPECS
    loadings = np.array([
        [1.00, -0.10, 0.10, 0.05],   # ES - equity, slight negative rates, slight commodity, slight FX
        [1.15, -0.15, 0.10, 0.05],   # NQ - higher equity beta
        [1.10, -0.05, 0.15, 0.05],   # RTY - equity, commodity sensitivity
        [-0.25, 1.00, -0.10, 0.05],  # ZB - negative equity, high rates
        [-0.15, 0.95, -0.05, 0.05],  # ZN - negative equity, high rates
        [-0.10, 0.90, -0.05, 0.05],  # ZF - negative equity, high rates
        [0.15, -0.20, 1.00, 0.10],   # CL - commodity, negative rates, some equity
        [0.10, -0.10, 1.10, 0.05],   # NG - high commodity
        [0.10, -0.15, 0.80, 0.10],   # GC - commodity, some FX
        [0.15, -0.10, 0.85, 0.05],   # SI - commodity
        [0.25, -0.05, 0.90, 0.10],   # HG - commodity, equity sensitivity
        [0.05, -0.10, 0.85, 0.05],   # ZC - commodity
        [0.05, -0.05, 0.90, 0.10],   # ZW - commodity, FX sensitivity
        [0.10, -0.05, 0.80, 0.05],   # ZS - commodity
        [0.05, 0.00, 0.10, 1.00],    # 6E - FX dominant
        [0.05, 0.05, 0.05, 0.95],    # 6J - FX dominant
        [0.10, -0.05, 0.05, 0.90],   # 6B - FX dominant, some equity
    ])

    # Idiosyncratic volatilities (daily)
    idio_vols = np.array([
        0.005, 0.007, 0.008,  # Equity indices
        0.003, 0.002, 0.002,  # Rates
        0.015, 0.020,         # Energy
        0.007, 0.010, 0.009,  # Metals
        0.010, 0.012, 0.009,  # Agriculture
        0.004, 0.004, 0.005,  # FX
    ])

    # Generate returns
    returns = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        systematic = factor_returns[t] @ loadings.T
        idio = rng.normal(0, idio_vols)
        returns[t] = systematic + idio

    # Add expected daily returns
    annual_returns = np.array([s["annual_return"] for s in FUTURES_SPECS])
    daily_returns = (1 + annual_returns) ** (1/252) - 1
    returns += daily_returns

    return returns


def generate_carry_returns(n_assets, n_periods, seed=42):
    """Generate correlated carry returns for the futures universe.

    Carry is modeled as a persistent process with sector-specific characteristics.
    Uses a factor structure similar to returns but with different loadings.
    """
    rng = np.random.default_rng(seed + 1000)  # Different seed from returns

    # Factor returns for carry (daily, much lower vol)
    n_factors = 4
    factor_vols = np.array([0.0002, 0.0001, 0.0003, 0.00015])  # equity, rates, commodity, FX
    factor_returns = np.zeros((n_periods, n_factors))
    for f in range(n_factors):
        # Persistent factor process
        factor_returns[0, f] = rng.normal(0, factor_vols[f])
        for t in range(1, n_periods):
            factor_returns[t, f] = 0.98 * factor_returns[t-1, f] + rng.normal(0, factor_vols[f] * 0.2)

    # Factor loadings for carry - different from return loadings
    # Order matches FUTURES_SPECS
    carry_loadings = np.array([
        [0.10, 0.05, 0.02, 0.01],   # ES - equity carry (div yield)
        [0.05, 0.02, 0.02, 0.01],   # NQ - low div yield
        [0.08, 0.03, 0.03, 0.01],   # RTY - small cap div
        [0.05, 0.80, 0.02, 0.01],   # ZB - rates term premium dominant
        [0.03, 0.70, 0.02, 0.01],   # ZN - rates term premium
        [0.02, 0.60, 0.02, 0.01],   # ZF - smaller term premium
        [0.10, 0.05, 0.60, 0.02],   # CL - commodity carry (storage/contango)
        [0.05, 0.03, 0.80, 0.02],   # NG - strong commodity carry
        [0.05, 0.05, 0.40, 0.03],   # GC - metals storage
        [0.05, 0.03, 0.50, 0.02],   # SI - metals storage
        [0.05, 0.03, 0.45, 0.02],   # HG - metals storage
        [0.03, 0.03, 0.60, 0.02],   # ZC - ag storage
        [0.03, 0.02, 0.65, 0.03],   # ZW - ag storage
        [0.03, 0.03, 0.55, 0.02],   # ZS - ag storage
        [0.05, 0.02, 0.05, 0.70],   # 6E - FX carry dominant
        [0.03, 0.02, 0.03, 0.80],   # 6J - FX carry dominant
        [0.05, 0.02, 0.05, 0.65],   # 6B - FX carry dominant
    ])

    # Idiosyncratic carry vols (much smaller than return idio)
    idio_vols = np.array([
        0.0001, 0.0001, 0.0001,  # Equity indices
        0.0002, 0.00015, 0.0001,  # Rates
        0.001, 0.0015,            # Energy
        0.0005, 0.0005, 0.0005,   # Metals
        0.0005, 0.0005, 0.0005,   # Agriculture
        0.0003, 0.0003, 0.0003,   # FX
    ])

    # Generate carry returns (daily changes in annualized carry)
    carry_returns = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        systematic = factor_returns[t] @ carry_loadings.T
        idio = rng.normal(0, idio_vols)
        carry_returns[t] = systematic + idio

    # Add expected daily carry (mean level)
    annual_carry_means = np.array([s["carry_mean"] for s in FUTURES_SPECS])
    # Convert annualized carry to daily increments (very small)
    daily_carry_drift = annual_carry_means / 252 * 0.01  # Small drift toward mean
    carry_returns += daily_carry_drift

    # Integrate to get annualized carry levels (not returns)
    # Start at the mean and add daily changes
    annualized_carry = np.zeros((n_periods, n_assets))
    annualized_carry[0] = annual_carry_means
    for t in range(1, n_periods):
        annualized_carry[t] = annualized_carry[t-1] + carry_returns[t]
        # Mean reversion toward long-term mean
        annualized_carry[t] = 0.995 * annualized_carry[t] + 0.005 * annual_carry_means

    return annualized_carry


def generate_ohlcv_from_returns(symbol_spec, returns, dates, carry_returns=None):
    """Generate OHLCV data from return series."""
    n = len(returns)
    prices = symbol_spec["start_price"] * np.exp(np.cumsum(returns))

    # Generate realistic intraday ranges
    daily_vol = np.abs(returns) * 2 + 0.003  # Base spread + volatility scaling
    rng = np.random.default_rng(hash(symbol_spec["symbol"]) % 2**32)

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
    for i in range(1, n):
        vol_trend[i] = 0.95 * vol_trend[i-1] + 0.05 * vol_shocks[i]
    volumes = (base_vol * vol_trend * rng.uniform(0.5, 2.0, n)).astype(int)

    # Generate annualized carry series
    if carry_returns is not None:
        annualized_carry = carry_returns
    else:
        # Persistent carry with mean reversion
        carry_mean = symbol_spec.get("carry_mean", 0.0)
        carry_vol = symbol_spec.get("carry_vol", 0.01)
        carry = np.zeros(n)
        carry[0] = carry_mean
        for i in range(1, n):
            # Mean-reverting process with 0.95 persistence
            carry[i] = 0.95 * carry[i-1] + 0.05 * carry_mean + rng.normal(0, carry_vol * 0.1)
        annualized_carry = carry

    df = pd.DataFrame({
        "date": dates,
        "open": np.round(open_prices, 4),
        "high": np.round(high_prices, 4),
        "low": np.round(low_prices, 4),
        "close": np.round(prices, 4),
        "volume": volumes,
        "annualized_carry": np.round(annualized_carry, 6),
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
    output_dir = Path(__file__).parent.parent / "skills" / "quantitative-backtesting" / "assets" / "example_data" / "real_market_data" / "futures"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Date range: 2015-01-02 to 2024-12-31 (10 years)
    start_date = "2015-01-02"
    end_date = "2024-12-31"
    dates = pd.date_range(start_date, end_date, freq="B")
    n_periods = len(dates)

    print(f"Generating {n_periods} trading days from {start_date} to {end_date}")
    print(f"Held-out period: 2024-01-01 to 2024-12-31 (excluded from walk-forward)")

    # Generate correlated returns for all assets
    returns = generate_correlated_returns(len(FUTURES_SPECS), n_periods, seed=12345)

    # Generate carry data
    annualized_carry = generate_carry_returns(len(FUTURES_SPECS), n_periods, seed=12345)

    # Generate and save each future
    fixtures_info = {}
    for i, spec in enumerate(FUTURES_SPECS):
        df = generate_ohlcv_from_returns(spec, returns[:, i], dates, annualized_carry[:, i])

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
            "sector": spec['sector'],
            "size_bytes": file_size,
            "rows": rows,
            "start_date": str(dates[0].date()),
            "end_date": str(dates[-1].date()),
            "sha256": sha256,
            "contract_multiplier": spec['contract_multiplier'],
            "roll_method": "monthly_front_month",
        }

        print(f"  {spec['symbol']}: {rows} rows, {file_size} bytes, SHA256: {sha256[:16]}...")

    # Create PROVENANCE_FUTURES.json
    provenance = {
        "schema_version": 1,
        "description": "Provenance for the committed futures universe daily OHLCV fixtures used by the quantitative-backtesting skill for the fresh pre-registered research direction (v3: futures universe). These fixtures represent a new asset universe distinct from the falsified AAPL/MSFT/GOOGL and ETF universes.",
        "canonical_schema": ["date", "open", "high", "low", "close", "volume", "annualized_carry"],
        "index": "tz-naive DatetimeIndex, sorted ascending, date granularity (business days)",
        "all_fixtures": {
            "start_date": "2015-01-02",
            "end_date": "2024-12-31",
            "rows": n_periods,
            "frequency": "daily business days",
            "raw_source_note": "SYNTHETIC FIXTURES - Generated by scripts/generate_futures_universe.py on 2026-12-06 with seed=12345. NOT real-market data. These fixtures use a 4-factor model (equity, rates, commodity, FX) with realistic correlations, volatilities, and expected returns calibrated to historical futures characteristics. Annualized carry is generated from a separate 4-factor carry model with sector-appropriate means (positive for rates/FX carry, negative for commodity storage costs). They are committed for reproducibility of the pre-registered futures universe evaluation and are NOT evidence of strategy performance.",
            "held_out_period": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "description": "Final 12 months excluded from all walk-forward training windows per pre-registration. Must not be inspected, tuned on, or used in any walk-forward test window."
            },
            "roll_methodology": "Monthly roll to front-month continuous contract. Synthetic prices reflect roll-adjusted continuous series with no explicit roll events (returns incorporate roll yield implicitly via factor model). Annualized carry is a separate synthetic series representing term structure carry/roll yield."
        },
        "fixtures": {},
        "byte_identity": {}
    }

    for symbol, info in fixtures_info.items():
        provenance["fixtures"][f"{symbol}.csv"] = info

    provenance_path = output_dir / "PROVENANCE_FUTURES.json"
    with open(provenance_path, 'w') as f:
        json.dump(provenance, f, indent=2)

    print(f"\nPROVENANCE_FUTURES.json written to {provenance_path}")
    print("Done!")


if __name__ == "__main__":
    main()
