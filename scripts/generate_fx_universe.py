#!/usr/bin/env python3
"""Generate realistic foreign-exchange (FX) universe fixtures for quantitative backtesting.

Creates 10 FX pair CSV files with appropriate return characteristics:
Majors:
- EURUSD  Euro / US Dollar
- USDJPY  US Dollar / Japanese Yen
- GBPUSD  British Pound / US Dollar
- USDCHF  US Dollar / Swiss Franc
- AUDUSD  Australian Dollar / US Dollar
- USDCAD  US Dollar / Canadian Dollar
- USDCNY  US Dollar / Chinese Yuan (emerging / managed)
Crosses:
- EURGBP  Euro / British Pound
- EURJPY  Euro / Japanese Yen
- AUDJPY  Australian Dollar / Japanese Yen

Date range: 2015-01-02 to 2024-12-31 (10 years, ~2608 business days)
Held-out period: 2024-01-01 to 2024-12-31 (final 12 months)
Canonical schema: date, open, high, low, close, volume, annualized_carry

SYNTHETIC FIXTURES - NOT real-market data. Generated with a factor model
(USD, EUR, JPY global risk factors + idiosyncratic) calibrated to historical
FX characteristics. FX spot has no centralized exchange volume, so the volume
column is synthetic notional and is documented as such. The ``annualized_carry``
column is a SYNTHETIC interest-rate differential (base-currency short rate minus
quote-currency short rate, in decimal annualized units) generated from smooth
mean-reverting synthetic currency-rate paths; it is the pre-registered carry
signal (NEXT_DIRECTION_PREREGISTRATION_V5.md Appendix C) and is documented as
synthetic, not evidence of strategy performance. Committed for reproducibility
of the pre-registered FX universe evaluation.
"""

import numpy as np
import pandas as pd
from pathlib import Path
import hashlib
import json


FX_SPECS = [
    # Majors
    {"symbol": "EURUSD", "name": "Euro / US Dollar", "category": "Major",
     "base": "EUR", "quote": "USD",
     "annual_return": 0.02, "annual_vol": 0.11, "start_price": 1.06,
     "avg_volume": 5_000_000_000},
    {"symbol": "USDJPY", "name": "US Dollar / Japanese Yen", "category": "Major",
     "base": "USD", "quote": "JPY",
     "annual_return": -0.01, "annual_vol": 0.10, "start_price": 101.5,
     "avg_volume": 5_000_000_000},
    {"symbol": "GBPUSD", "name": "British Pound / US Dollar", "category": "Major",
     "base": "GBP", "quote": "USD",
     "annual_return": 0.00, "annual_vol": 0.10, "start_price": 1.55,
     "avg_volume": 4_000_000_000},
    {"symbol": "USDCHF", "name": "US Dollar / Swiss Franc", "category": "Major",
     "base": "USD", "quote": "CHF",
     "annual_return": 0.01, "annual_vol": 0.09, "start_price": 0.95,
     "avg_volume": 3_000_000_000},
    {"symbol": "AUDUSD", "name": "Australian Dollar / US Dollar", "category": "Major",
     "base": "AUD", "quote": "USD",
     "annual_return": 0.03, "annual_vol": 0.11, "start_price": 0.80,
     "avg_volume": 3_500_000_000},
    {"symbol": "USDCAD", "name": "US Dollar / Canadian Dollar", "category": "Major",
     "base": "USD", "quote": "CAD",
     "annual_return": 0.01, "annual_vol": 0.09, "start_price": 1.25,
     "avg_volume": 3_000_000_000},
    # Emerging / managed
    {"symbol": "USDCNY", "name": "US Dollar / Chinese Yuan", "category": "Emerging",
     "base": "USD", "quote": "CNY",
     "annual_return": 0.00, "annual_vol": 0.05, "start_price": 6.15,
     "avg_volume": 2_000_000_000},
    # Crosses
    {"symbol": "EURGBP", "name": "Euro / British Pound", "category": "Cross",
     "base": "EUR", "quote": "GBP",
     "annual_return": 0.00, "annual_vol": 0.08, "start_price": 0.73,
     "avg_volume": 2_000_000_000},
    {"symbol": "EURJPY", "name": "Euro / Japanese Yen", "category": "Cross",
     "base": "EUR", "quote": "JPY",
     "annual_return": -0.01, "annual_vol": 0.10, "start_price": 133.0,
     "avg_volume": 3_000_000_000},
    {"symbol": "AUDJPY", "name": "Australian Dollar / Japanese Yen", "category": "Cross",
     "base": "AUD", "quote": "JPY",
     "annual_return": 0.02, "annual_vol": 0.11, "start_price": 88.0,
     "avg_volume": 2_500_000_000},
]

# Synthetic annualized short-rate levels (decimal) per currency. These are
# NOT real central-bank rates; they are fixed synthetic anchors for a
# mean-reverting rate path used only to construct the pre-registered carry
# signal. Documented as synthetic in PROVENANCE_FX.json.
CURRENCY_RATE_ANCHORS = {
    "USD": 0.025,
    "EUR": 0.015,
    "JPY": 0.005,
    "GBP": 0.020,
    "CHF": 0.010,
    "AUD": 0.030,
    "CAD": 0.020,
    "CNY": 0.025,
}


def generate_currency_rates(n_periods, seed=54321):
    """Generate smooth mean-reverting synthetic annualized short-rate paths.

    Each currency rate follows an AR(1) process around its synthetic anchor
    with small daily shocks, clipped to a plausible [-0.01, 0.08] range. The
    resulting per-pair differential (base minus quote) is the synthetic
    ``annualized_carry`` signal. Purely synthetic; no real rate data.
    """
    rng = np.random.default_rng(seed)
    currencies = list(CURRENCY_RATE_ANCHORS.keys())
    anchors = np.array([CURRENCY_RATE_ANCHORS[c] for c in currencies])
    phi = 0.97          # mean-reversion speed (daily)
    shock_vol = 0.0008  # daily rate shock (annualized units)
    rates = np.zeros((n_periods, len(currencies)))
    rates[0] = anchors
    for t in range(1, n_periods):
        reversion = phi * (rates[t - 1] - anchors)
        shock = rng.normal(0, shock_vol, len(currencies))
        rates[t] = np.clip(anchors + reversion + shock, -0.01, 0.08)
    return currencies, rates


def generate_correlated_returns(n_assets, n_periods, seed=42):
    """Generate correlated FX returns using a factor model.

    Factors: USD global risk, EUR bloc, JPY bloc. Loadings reflect which
    currencies each pair is exposed to. Idiosyncratic component is pair-specific.
    """
    rng = np.random.default_rng(seed)

    n_factors = 3
    # Daily vols: USD ~0.7%, EUR ~0.5%, JPY ~0.6%
    factor_vols = np.array([0.007, 0.005, 0.006])
    factor_returns = np.zeros((n_periods, n_factors))
    for f in range(n_factors):
        factor_returns[:, f] = rng.normal(0, factor_vols[f], n_periods)

    # Factor loadings per pair on [USD, EUR, JPY] factors.
    # Order matches FX_SPECS.
    loadings = np.array([
        [-1.00, 0.70, 0.00],   # EURUSD: short USD, long EUR
        [1.00, 0.00, -0.80],   # USDJPY: long USD, short JPY
        [-1.00, 0.00, 0.00],   # GBPUSD: short USD (GBP loads on USD factor proxy)
        [1.00, 0.00, 0.00],    # USDCHF: long USD
        [-1.00, 0.00, 0.00],   # AUDUSD: short USD (AUD proxy)
        [1.00, 0.00, 0.00],    # USDCAD: long USD
        [1.00, 0.00, 0.00],    # USDCNY: long USD (managed, lower sensitivity)
        [-1.00, 0.60, 0.00],   # EURGBP: short USD-ish, long EUR
        [-1.00, 0.50, -0.60],  # EURJPY: short USD, long EUR, short JPY
        [-1.00, 0.00, -0.70],  # AUDJPY: short USD, short JPY (AUD proxy)
    ])

    idio_vols = np.array([
        0.0055, 0.0050, 0.0050, 0.0045, 0.0055, 0.0045,
        0.0025, 0.0040, 0.0050, 0.0055,
    ])

    returns = np.zeros((n_periods, n_assets))
    for t in range(n_periods):
        systematic = factor_returns[t] @ loadings.T
        idio = rng.normal(0, idio_vols)
        returns[t] = systematic + idio

    # Small expected daily drift (FX near random walk; slight carry tilt)
    annual_returns = np.array([s["annual_return"] for s in FX_SPECS])
    daily_returns = (1 + annual_returns) ** (1 / 252) - 1  # FX uses 252 business days
    returns += daily_returns

    return returns


def generate_ohlcv_from_returns(symbol_spec, returns, dates, carry=None):
    """Generate OHLCV data from a return series.

    If ``carry`` is provided (annualized interest-rate differential, decimal),
    it is added as the ``annualized_carry`` column (the pre-registered carry
    signal). Otherwise the column is omitted.
    """
    n = len(returns)
    prices = symbol_spec["start_price"] * np.exp(np.cumsum(returns))

    rng = np.random.default_rng(int(hashlib.sha256(symbol_spec["symbol"].encode()).hexdigest()[:8], 16))

    # FX intraday ranges are modest relative to daily moves
    daily_vol = np.abs(returns) * 2.0 + 0.0015
    open_prices = prices * rng.uniform(0.997, 1.003, n)
    high_prices = np.maximum(prices, open_prices) * (1 + daily_vol * rng.uniform(0.3, 1.5, n))
    low_prices = np.minimum(prices, open_prices) * (1 - daily_vol * rng.uniform(0.3, 1.5, n))

    high_prices = np.maximum(high_prices, np.maximum(open_prices, prices))
    low_prices = np.minimum(low_prices, np.minimum(open_prices, prices))

    base_vol = symbol_spec["avg_volume"]
    vol_shocks = np.exp(rng.normal(0, 0.4, n))
    vol_trend = np.ones(n)
    for i in range(1, n):
        vol_trend[i] = 0.90 * vol_trend[i - 1] + 0.10 * vol_shocks[i]
    volumes = (base_vol * vol_trend * rng.uniform(0.3, 3.0, n)).astype(int)

    df = pd.DataFrame({
        "date": dates,
        "open": np.round(open_prices, 6),
        "high": np.round(high_prices, 6),
        "low": np.round(low_prices, 6),
        "close": np.round(prices, 6),
        "volume": volumes,
    })
    if carry is not None:
        df["annualized_carry"] = np.round(carry, 6)
    return df


def compute_sha256(filepath):
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    output_dir = (Path(__file__).parent.parent
                  / "skills" / "quantitative-backtesting"
                  / "assets" / "example_data" / "real_market_data" / "fx")
    output_dir.mkdir(parents=True, exist_ok=True)

    start_date = "2015-01-02"
    end_date = "2024-12-31"
    dates = pd.date_range(start_date, end_date, freq="B")
    n_periods = len(dates)

    print(f"Generating {n_periods} trading days from {start_date} to {end_date}")
    print(f"Held-out period: 2024-01-01 to 2024-12-31 (excluded from walk-forward)")

    returns = generate_correlated_returns(len(FX_SPECS), n_periods, seed=12345)

    # Synthetic annualized short-rate paths per currency; per-pair carry is the
    # base-minus-quote differential (pre-registered carry signal, synthetic).
    currencies, rate_paths = generate_currency_rates(n_periods, seed=54321)
    rate_index = {c: i for i, c in enumerate(currencies)}

    fixtures_info = {}
    for i, spec in enumerate(FX_SPECS):
        base_i = rate_index[spec["base"]]
        quote_i = rate_index[spec["quote"]]
        carry = rate_paths[:, base_i] - rate_paths[:, quote_i]
        df = generate_ohlcv_from_returns(spec, returns[:, i], dates, carry=carry)

        csv_path = output_dir / f"{spec['symbol']}.csv"
        df.to_csv(csv_path, index=False)

        file_size = csv_path.stat().st_size
        sha256 = compute_sha256(csv_path)
        rows = len(df)

        fixtures_info[spec["symbol"]] = {
            "symbol": spec["symbol"],
            "name": spec["name"],
            "category": spec["category"],
            "size_bytes": file_size,
            "rows": rows,
            "start_date": str(dates[0].date()),
            "end_date": str(dates[-1].date()),
            "sha256": sha256,
        }

        print(f"  {spec['symbol']}: {rows} rows, {file_size} bytes, SHA256: {sha256[:16]}...")

    provenance = {
        "schema_version": 1,
        "description": "Provenance for the committed foreign-exchange universe daily OHLCV fixtures used by the quantitative-backtesting skill for the fresh pre-registered research direction (v5: FX universe). These fixtures represent a new asset universe distinct from the falsified equities, ETFs, futures, and crypto universes.",
        "canonical_schema": ["date", "open", "high", "low", "close", "volume", "annualized_carry"],
        "index": "tz-naive DatetimeIndex, sorted ascending, date granularity (business days)",
        "all_fixtures": {
            "start_date": "2015-01-02",
            "end_date": "2024-12-31",
            "rows": n_periods,
            "frequency": "daily business days",
            "raw_source_note": "SYNTHETIC FIXTURES - Generated by scripts/generate_fx_universe.py with seed=12345 (returns) and seed=54321 (currency rates). NOT real-market data. These fixtures use a factor model (USD, EUR, JPY global risk factors plus idiosyncratic components) with realistic correlations, volatilities, and expected returns calibrated to historical FX characteristics. FX spot has no centralized exchange volume, so the volume column is synthetic notional. The annualized_carry column is a SYNTHETIC interest-rate differential (base-currency minus quote-currency synthetic short rate, decimal annualized) from smooth mean-reverting rate paths; it is the pre-registered carry signal and is NOT real rate data. They are committed for reproducibility of the pre-registered FX universe evaluation and are NOT evidence of strategy performance.",
            "held_out_period": {
                "start_date": "2024-01-01",
                "end_date": "2024-12-31",
                "description": "Final 12 months excluded from all walk-forward training windows per pre-registration. Must not be inspected, tuned on, or used in any walk-forward test window."
            },
            "data_notes": "FX is quoted as price of the base currency in terms of the quote currency (e.g. EURUSD = USD per EUR). Returns are calibrated to 252-business-day annualization. Volume is synthetic notional because spot FX has no centralized exchange volume. annualized_carry = synthetic base-currency short rate minus quote-currency short rate (decimal, annualized); positive carry means the base currency yields more than the quote currency. Markets trade 24/5; business-day frequency aligns with Protocol C (24/12/12 months).",
        },
        "fixtures": {},
        "byte_identity": {}
    }

    for symbol, info in fixtures_info.items():
        provenance["fixtures"][f"{symbol}.csv"] = info

    provenance_path = output_dir / "PROVENANCE_FX.json"
    with open(provenance_path, "w") as f:
        json.dump(provenance, f, indent=2)

    print(f"\nPROVENANCE_FX.json written to {provenance_path}")
    print("Done!")


if __name__ == "__main__":
    main()
