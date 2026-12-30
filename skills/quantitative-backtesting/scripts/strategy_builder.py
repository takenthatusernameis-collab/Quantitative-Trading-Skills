#!/usr/bin/env python3
"""
Factory for creating common strategy templates.

Provides pre-built strategy patterns for trend following, mean reversion,
momentum, and other common quantitative trading approaches.
"""

import json
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import warnings
import pandas as pd
import numpy as np

# Import regime detection for regime-conditioned strategies
try:
    from regime_detection import detect_combined_regime, RegimeConfig
except ImportError:
    detect_combined_regime = None
    RegimeConfig = None


@dataclass
class StrategyConfig:
    """Configuration for a trading strategy."""
    name: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    description: str = ""


class StrategyBase(ABC):
    """Base class for all strategies."""

    def __init__(self, config: StrategyConfig):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    @abstractmethod
    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        """Generate trading signals from market data.

        Returns:
            Series with values: 1 (long), 0 (flat), -1 (short)
        """
        pass

    def get_position_sizing(self, data: pd.DataFrame, signals: pd.Series) -> pd.Series:
        """Default position sizing: full position when signal != 0."""
        return signals.abs()

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Optional per-asset target book for a multi-asset panel.

        The backtest engine prices a panel as ``net_exposure x mean(asset
        returns)``: one scalar per period. A strategy that holds an explicit
        long/short book cannot be expressed that way, so this accessor lets a
        strategy *describe* the book it holds without changing how the
        engine prices it.

        Contract:

        - returns a ``pd.DataFrame`` of portfolio weights whose rows are the
          dates of ``data`` and whose columns are the panel's symbols;
        - ``sum(|w|) <= 1`` per row;
        - the net exposure ``sum(w)`` should match the scalar signal
          returned by :meth:`generate_signals`, so the book and the signal
          describe the same portfolio;
        - returns ``None`` when the strategy does not model a book. That is
          the default, so every strategy that does not implement this
          accessor keeps its current behaviour, and single-asset runs never
          produce a book.

        The book is used for *measurement* only (see
        ``utils.compute_book_diagnostic``): the reported returns, costs and
        impact are unchanged.
        """
        return None

    def _equal_weighted_portfolio_book(
        self, positions: Optional[pd.DataFrame]
    ) -> Optional[pd.DataFrame]:
        """Scale per-asset position units to equal-weighted portfolio weights.

        Strategies whose scalar signal is the cross-sectional mean of
        per-asset positions (each asset long/short/flat in its own units)
        must expose ``position_i / n_assets`` in their target book so the
        book describes the same portfolio as the signal: the net exposure
        ``sum(w)`` then equals the signal and the gross exposure stays
        within the per-asset position cap. Returning the raw per-asset
        units would silently leverage a book-priced panel backtest by up
        to ``n_assets``x.
        """
        if positions is None or positions.empty or positions.shape[1] == 0:
            return positions
        return positions / positions.shape[1]


class SMACrossoverStrategy(StrategyBase):
    """Simple Moving Average Crossover Strategy.

    Long when fast SMA > slow SMA, flat/short otherwise.

    Supports multi-asset panel data (dict of symbol -> DataFrame, or a
    DataFrame with MultiIndex columns (field, symbol)): each asset is
    traded independently and the per-asset positions are exposed as a
    target book via ``generate_target_weights`` so the panel can be priced
    with ``panel_pricing="book"`` (true per-asset book return). For
    single-asset data the behaviour is unchanged.
    """

    def _sma_position_series(self, close: pd.Series) -> pd.Series:
        """Position path for one close series (+1 long when fast > slow, 0 flat)."""
        fast_period = self.parameters.get("fast_period", 20)
        slow_period = self.parameters.get("slow_period", 50)

        fast_sma = close.rolling(fast_period).mean()
        slow_sma = close.rolling(slow_period).mean()

        positions = pd.Series(0.0, index=close.index, dtype=float)
        positions[fast_sma > slow_sma] = 1.0
        return positions

    def _panel_positions(self, close_df: pd.DataFrame) -> pd.DataFrame:
        """Per-asset SMA positions for a close DataFrame whose columns are
        the panel symbols (rows are dates)."""
        positions = pd.DataFrame(
            0.0, index=close_df.index, columns=close_df.columns, dtype=float
        )
        for symbol in close_df.columns:
            positions[symbol] = self._sma_position_series(close_df[symbol])
        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._sma_position_series(
                    df.loc[common_index, "close"]
                )
            return per_asset.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = self._panel_positions(close_df)
            return per_asset.mean(axis=1)

        # Single-asset fallback (backward compatible).
        fast_period = self.parameters.get("fast_period", 20)
        slow_period = self.parameters.get("slow_period", 50)

        fast_sma = data["close"].rolling(fast_period).mean()
        slow_sma = data["close"].rolling(slow_period).mean()

        signals = pd.Series(0, index=data.index)
        signals[fast_sma > slow_sma] = 1
        signals[fast_sma <= slow_sma] = 0  # or -1 for long/short

        return signals

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the SMA crossover position.

        Each asset carries its own position (+1 long, 0 flat), so the book's
        net exposure varies across assets and periods. The book is priced
        under ``panel_pricing="book"`` (true per-asset book return
        ``sum_i w_i r_i`` with costs charged on the book's rotation).

        Returns ``None`` for single-asset data.
        """
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._sma_position_series(df.loc[common_index, "close"])
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            return self._equal_weighted_portfolio_book(self._panel_positions(data["close"]))

        return None


class EMACrossoverStrategy(StrategyBase):
    """Exponential Moving Average Crossover Strategy.

    Long when fast EMA > slow EMA, flat otherwise.

    Supports multi-asset panel data (dict of symbol -> DataFrame, or a
    DataFrame with MultiIndex columns (field, symbol)): each asset is
    traded independently and the per-asset positions are exposed as a
    target book via ``generate_target_weights`` so the panel can be priced
    with ``panel_pricing="book"`` (true per-asset book return). For
    single-asset data the behaviour is unchanged.
    """

    def _ema_position_series(self, close: pd.Series) -> pd.Series:
        """Position path for one close series (+1 long when fast > slow, 0 flat)."""
        fast_period = self.parameters.get("fast_period", 12)
        slow_period = self.parameters.get("slow_period", 26)

        fast_ema = close.ewm(span=fast_period, adjust=False).mean()
        slow_ema = close.ewm(span=slow_period, adjust=False).mean()

        positions = pd.Series(0.0, index=close.index, dtype=float)
        positions[fast_ema > slow_ema] = 1.0
        return positions

    def _panel_positions(self, close_df: pd.DataFrame) -> pd.DataFrame:
        """Per-asset EMA positions for a close DataFrame whose columns are
        the panel symbols (rows are dates)."""
        positions = pd.DataFrame(
            0.0, index=close_df.index, columns=close_df.columns, dtype=float
        )
        for symbol in close_df.columns:
            positions[symbol] = self._ema_position_series(close_df[symbol])
        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._ema_position_series(
                    df.loc[common_index, "close"]
                )
            return per_asset.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = self._panel_positions(close_df)
            return per_asset.mean(axis=1)

        # Single-asset fallback (backward compatible).
        fast_period = self.parameters.get("fast_period", 12)
        slow_period = self.parameters.get("slow_period", 26)

        fast_ema = data["close"].ewm(span=fast_period, adjust=False).mean()
        slow_ema = data["close"].ewm(span=slow_period, adjust=False).mean()

        signals = pd.Series(0, index=data.index)
        signals[fast_ema > slow_ema] = 1
        signals[fast_ema <= slow_ema] = 0

        return signals

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the EMA crossover position.

        Each asset carries its own position (+1 long, 0 flat), so the book's
        net exposure varies across assets and periods. The book is priced
        under ``panel_pricing="book"`` (true per-asset book return
        ``sum_i w_i r_i`` with costs charged on the book's rotation).

        Returns ``None`` for single-asset data.
        """
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._ema_position_series(df.loc[common_index, "close"])
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            return self._equal_weighted_portfolio_book(self._panel_positions(data["close"]))

        return None


class MACDStrategy(StrategyBase):
    """MACD (Moving Average Convergence Divergence) Strategy.

    Long when MACD line crosses above signal line, short when MACD line crosses below signal line.

    Supports multi-asset panel data (dict of symbol -> DataFrame, or a
    DataFrame with MultiIndex columns (field, symbol)): each asset is
    traded independently and the per-asset positions are exposed as a
    target book via ``generate_target_weights`` so the panel can be priced
    with ``panel_pricing="book"`` (true per-asset book return). For
    single-asset data the behaviour is unchanged.
    """

    def _macd_position_series(self, close: pd.Series) -> pd.Series:
        """Position path for one close series (+1 long, -1 short, 0 flat)."""
        fast_period = self.parameters.get("fast_period", 12)
        slow_period = self.parameters.get("slow_period", 26)
        signal_period = self.parameters.get("signal_period", 9)

        fast_ema = close.ewm(span=fast_period, adjust=False).mean()
        slow_ema = close.ewm(span=slow_period, adjust=False).mean()
        macd = fast_ema - slow_ema
        signal = macd.ewm(span=signal_period, adjust=False).mean()

        signals = pd.Series(0, index=close.index)
        position = 0

        for i in range(len(close)):
            macd_val = macd.iloc[i]
            signal_val = signal.iloc[i]

            if position == 0:
                if macd_val > signal_val:
                    position = 1
                elif macd_val < signal_val:
                    position = -1
            elif position == 1 and macd_val < signal_val:
                position = 0
            elif position == -1 and macd_val > signal_val:
                position = 0

            signals.iloc[i] = position

        return signals

    def _panel_positions(self, close_df: pd.DataFrame) -> pd.DataFrame:
        """Per-asset MACD positions for a close DataFrame whose columns are
        the panel symbols (rows are dates)."""
        positions = pd.DataFrame(
            0.0, index=close_df.index, columns=close_df.columns, dtype=float
        )
        for symbol in close_df.columns:
            positions[symbol] = self._macd_position_series(close_df[symbol])
        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._macd_position_series(
                    df.loc[common_index, "close"]
                )
            return per_asset.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = self._panel_positions(close_df)
            return per_asset.mean(axis=1)

        # Single-asset fallback (backward compatible).
        return self._macd_position_series(data["close"])

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the MACD position.

        Each asset carries its own position (+1 long, -1 short, 0 flat), so
        the book's net exposure varies across assets and periods. The book is
        priced under ``panel_pricing="book"`` (true per-asset book return
        ``sum_i w_i r_i`` with costs charged on the book's rotation).

        Returns ``None`` for single-asset data.
        """
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._macd_position_series(df.loc[common_index, "close"])
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            return self._equal_weighted_portfolio_book(self._panel_positions(data["close"]))

        return None


class BollingerBandsMeanReversion(StrategyBase):
    """Bollinger Bands Mean Reversion Strategy.

    Long when price touches lower band, exit at middle band.
    Short when price touches upper band, exit at middle band.

    Supports multi-asset panel data (dict of symbol -> DataFrame, or a
    DataFrame with MultiIndex columns (field, symbol)): each asset is
    traded independently and the per-asset positions are exposed as a
    target book via ``generate_target_weights`` so the panel can be priced
    with ``panel_pricing="book"`` (true per-asset book return). For
    single-asset data the behaviour is unchanged.
    """

    def _bollinger_position_series(self, close: pd.Series) -> pd.Series:
        """Position path for one close series (+1 long, -1 short, 0 flat)."""
        period = self.parameters.get("period", 20)
        std_dev = self.parameters.get("std_dev", 2.0)

        middle = close.rolling(period).mean()
        std = close.rolling(period).std()
        upper = middle + std_dev * std
        lower = middle - std_dev * std

        signals = pd.Series(0, index=close.index)
        position = 0

        for i in range(len(close)):
            close_val = close.iloc[i]
            up = upper.iloc[i]
            low = lower.iloc[i]
            mid = middle.iloc[i]

            if position == 0:
                if close_val <= low:
                    position = 1
                elif close_val >= up:
                    position = -1
            elif position == 1 and close_val >= mid:
                position = 0
            elif position == -1 and close_val <= mid:
                position = 0

            signals.iloc[i] = position

        return signals

    def _panel_positions(self, close_df: pd.DataFrame) -> pd.DataFrame:
        """Per-asset Bollinger positions for a close DataFrame whose columns
        are the panel symbols (rows are dates)."""
        positions = pd.DataFrame(
            0.0, index=close_df.index, columns=close_df.columns, dtype=float
        )
        for symbol in close_df.columns:
            positions[symbol] = self._bollinger_position_series(close_df[symbol])
        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._bollinger_position_series(
                    df.loc[common_index, "close"]
                )
            return per_asset.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = self._panel_positions(close_df)
            return per_asset.mean(axis=1)

        # Single-asset fallback (backward compatible).
        return self._bollinger_position_series(data["close"])

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the Bollinger position.

        Each asset carries its own position (+1 long, -1 short, 0 flat), so
        the book's net exposure varies across assets and periods. The book is
        priced under ``panel_pricing="book"`` (true per-asset book return
        ``sum_i w_i r_i`` with costs charged on the book's rotation).

        Returns ``None`` for single-asset data.
        """
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._bollinger_position_series(
                    df.loc[common_index, "close"]
                )
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            return self._equal_weighted_portfolio_book(self._panel_positions(data["close"]))

        return None


class RSIMeanReversion(StrategyBase):
    """RSI Mean Reversion Strategy.

    Long when RSI < oversold, exit when RSI > neutral.
    Short when RSI > overbought, exit when RSI < neutral.

    Supports multi-asset panel data (dict of symbol -> DataFrame, or a
    DataFrame with MultiIndex columns (field, symbol)): each asset is
    traded independently and the per-asset positions are exposed as a
    target book via ``generate_target_weights`` so the panel can be priced
    with ``--panel-pricing book`` (true per-asset book return). For
    single-asset data the behaviour is unchanged.
    """

    def _rsi_position_series(self, close: pd.Series) -> pd.Series:
        """Position path for one close series (+1 long below oversold, -1
        short above overbought, flat once RSI retreats into neutral)."""
        period = self.parameters.get("period", 14)
        oversold = self.parameters.get("oversold", 30)
        overbought = self.parameters.get("overbought", 70)
        neutral = self.parameters.get("neutral", 50)

        delta = close.diff()
        gain = delta.where(delta > 0, 0).rolling(period).mean()
        loss = -delta.where(delta < 0, 0).rolling(period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))

        positions = pd.Series(0.0, index=close.index, dtype=float)
        position = 0
        for i in range(len(rsi)):
            rsi_val = rsi.iloc[i]
            if position == 0:
                if rsi_val <= oversold:
                    position = 1
                elif rsi_val >= overbought:
                    position = -1
            elif position == 1 and rsi_val >= neutral:
                position = 0
            elif position == -1 and rsi_val <= neutral:
                position = 0
            positions.iloc[i] = position
        return positions

    def _panel_positions(self, close_df: pd.DataFrame) -> pd.DataFrame:
        """Per-asset RSI positions for a close DataFrame whose columns are
        the panel symbols (rows are dates)."""
        positions = pd.DataFrame(
            0.0, index=close_df.index, columns=close_df.columns, dtype=float
        )
        for symbol in close_df.columns:
            positions[symbol] = self._rsi_position_series(close_df[symbol])
        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._rsi_position_series(
                    df.loc[common_index, "close"]
                )
            return per_asset.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = self._panel_positions(close_df)
            return per_asset.mean(axis=1)

        # Single-asset fallback (backward compatible).
        return self._rsi_position_series(data["close"])

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the RSI mean-reversion position.

        Each asset carries its own position (+1 long, -1 short, 0 flat), so
        the book's net exposure varies across assets and periods. The book is
        priced under ``--panel-pricing book`` (true per-asset book return
        ``sum_i w_i r_i`` with costs charged on the book's rotation).

        Returns ``None`` for single-asset data.
        """
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._rsi_position_series(df.loc[common_index, "close"])
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            return self._equal_weighted_portfolio_book(self._panel_positions(data["close"]))

        return None


class DonchianChannelBreakout(StrategyBase):
    """Donchian Channel Breakout (Trend Following).

    Long when price breaks above N-period high.
    Short when price breaks below N-period low.
    Exit at opposite channel or trailing stop.
    """

    def _donchian_position_series(self, df: pd.DataFrame) -> pd.Series:
        period = self.parameters.get("period", 20)
        exit_period = self.parameters.get("exit_period", 10)

        upper = df["high"].rolling(period).max().shift(1)
        lower = df["low"].rolling(period).min().shift(1)
        exit_upper = df["high"].rolling(exit_period).max().shift(1)
        exit_lower = df["low"].rolling(exit_period).min().shift(1)

        signals = pd.Series(0, index=df.index, dtype=float)
        position = 0

        for i in range(len(df)):
            high = df["high"].iloc[i]
            low = df["low"].iloc[i]
            up = upper.iloc[i]
            low_ch = lower.iloc[i]
            exit_up = exit_upper.iloc[i]
            exit_low = exit_lower.iloc[i]

            if position == 0:
                if high >= up:
                    position = 1
                elif low <= low_ch:
                    position = -1
            elif position == 1 and low <= exit_low:
                position = 0
            elif position == -1 and high >= exit_up:
                position = 0

            signals.iloc[i] = position

        return signals

    def _panel_positions(self, data: dict) -> pd.DataFrame:
        common_index = None
        for df in data.values():
            common_index = (
                df.index if common_index is None else common_index.intersection(df.index)
            )
        if common_index is None or len(common_index) == 0:
            return pd.DataFrame()
        common_index = common_index.sort_values()
        weights = pd.DataFrame(
            0.0, index=common_index, columns=list(data.keys()), dtype=float
        )
        for symbol, df in data.items():
            weights[symbol] = self._donchian_position_series(df.loc[common_index])
        return weights

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            panel = self._panel_positions(data)
            if panel.empty:
                return pd.Series(dtype=float)
            return panel.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "high" not in data.columns.get_level_values(0) or "low" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'high' and 'low' as first level columns")
            common_index = data.index
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=data["high"].columns, dtype=float
            )
            for symbol in data["high"].columns:
                sub = pd.DataFrame({"high": data["high"][symbol], "low": data["low"][symbol]}, index=common_index)
                per_asset[symbol] = self._donchian_position_series(sub)
            return per_asset.mean(axis=1)

        return self._donchian_position_series(data)

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        if isinstance(data, dict):
            if not data:
                return None
            panel = self._panel_positions(data)
            if panel.empty:
                return None
            return self._equal_weighted_portfolio_book(panel)

        if isinstance(data.columns, pd.MultiIndex):
            if "high" not in data.columns.get_level_values(0) or "low" not in data.columns.get_level_values(0):
                return None
            common_index = data.index
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=data["high"].columns, dtype=float
            )
            for symbol in data["high"].columns:
                sub = pd.DataFrame({"high": data["high"][symbol], "low": data["low"][symbol]}, index=common_index)
                per_asset[symbol] = self._donchian_position_series(sub)
            return self._equal_weighted_portfolio_book(per_asset)

        return None


class CrossSectionalMomentum(StrategyBase):
    """Cross-Sectional Momentum Strategy.

    Ranks assets by past return each period; goes long top quantile,
    short bottom quantile. Supports both multi-asset panel data and
    single-asset fallback.

    Multi-asset data formats:
    - DataFrame with MultiIndex columns: (field, symbol) e.g. ('close', 'AAPL')
    - Dict mapping symbol -> DataFrame with OHLCV columns

    Single-asset DataFrame (backward compatible): uses rolling quantile
    thresholds on historical returns as a momentum filter.
    """

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        lookback = self.parameters.get("lookback", 252)
        top_quantile = self.parameters.get("top_quantile", 0.2)
        bottom_quantile = self.parameters.get("bottom_quantile", 0.2)

        # Detect multi-asset panel data
        if isinstance(data, dict):
            self._validate_quantiles(top_quantile, bottom_quantile)
            return self._generate_multi_asset_signals_dict(data, lookback, top_quantile, bottom_quantile)
        elif isinstance(data.columns, pd.MultiIndex):
            self._validate_quantiles(top_quantile, bottom_quantile)
            return self._generate_multi_asset_signals_multiindex(data, lookback, top_quantile, bottom_quantile)
        else:
            # Single-asset fallback (backward compatible)
            import warnings
            warnings.warn(
                "CrossSectionalMomentum used with single-asset data; "
                "falling back to rolling quantile momentum filter. "
                "For true cross-sectional momentum, provide panel data "
                "(MultiIndex columns or dict of DataFrames).",
                UserWarning,
                stacklevel=2,
            )
            return self._generate_single_asset_signals(data, lookback, top_quantile, bottom_quantile)

    def _validate_quantiles(self, top_quantile: float, bottom_quantile: float) -> None:
        """Warn about quantile choices that make the portfolio signal flat or ill-defined.

        The portfolio signal is the net exposure (n_long - n_short) / n_assets.
        Two parameter choices make that signal uninformative:

        - ``top_quantile == bottom_quantile``: the long and short books are the
          same size every period, so the net signal is exactly 0 (flat) by
          construction and the strategy never takes a position. This is the
          case for the default parameters (0.2 / 0.2).
        - ``top_quantile + bottom_quantile > 1.0``: the top and bottom
          selections overlap, so at least one asset is simultaneously long and
          short.

        These warnings apply to the multi-asset panel paths only; the
        single-asset fallback uses the quantiles as rolling-threshold
        boundaries, where symmetric values are valid.
        """
        import warnings

        if top_quantile == bottom_quantile:
            warnings.warn(
                "CrossSectionalMomentum: top_quantile == bottom_quantile "
                f"({top_quantile}). With the net-exposure convention "
                "((n_long - n_short) / n_assets), symmetric quantiles produce a "
                "flat (zero) portfolio signal by construction, so the strategy "
                "never takes a position. Use asymmetric quantiles (e.g. "
                "top_quantile=0.4, bottom_quantile=0.2) to take a directional "
                "net position, or price the long and short books separately "
                "with --panel-pricing book, where the flat-signal book is "
                "still a non-flat long/short book.",
                UserWarning,
                stacklevel=3,
            )

        if top_quantile + bottom_quantile > 1.0:
            warnings.warn(
                "CrossSectionalMomentum: top_quantile + bottom_quantile > 1.0 "
                f"({top_quantile} + {bottom_quantile} = "
                f"{top_quantile + bottom_quantile}). The top and bottom "
                "selections overlap, so at least one asset is simultaneously "
                "long and short. Reduce the quantiles so that "
                "top_quantile + bottom_quantile <= 1.0.",
                UserWarning,
                stacklevel=3,
            )

    def _generate_multi_asset_signals_dict(
        self,
        data_dict: dict,
        lookback: int,
        top_quantile: float,
        bottom_quantile: float,
    ) -> pd.Series:
        """Generate signals from dict of symbol -> DataFrame."""
        if not data_dict:
            return pd.Series(dtype=float)

        common_index, returns_df = self._cross_sectional_returns(
            data_dict, lookback
        )
        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)

        # For the portfolio-level signal, we return the net position
        # (number of longs - number of shorts) / n_assets.
        # This gives a single scalar signal per period for the portfolio.
        signals = pd.Series(0.0, index=common_index, dtype=float)
        for date, n_assets, long_symbols, short_symbols in (
            self._cross_sectional_selection(
                returns_df, lookback, top_quantile, bottom_quantile
            )
        ):
            signals.loc[date] = (len(long_symbols) - len(short_symbols)) / n_assets

        return signals

    def _generate_multi_asset_signals_multiindex(
        self,
        data: pd.DataFrame,
        lookback: int,
        top_quantile: float,
        bottom_quantile: float,
    ) -> pd.Series:
        """Generate signals from DataFrame with MultiIndex columns (field, symbol)."""
        # Expect columns like ('close', 'AAPL'), ('close', 'MSFT'), etc.
        if "close" not in data.columns.get_level_values(0):
            raise ValueError("MultiIndex data must have 'close' as first level column")

        close_data = data["close"]  # DataFrame with symbols as columns
        returns_df = close_data.pct_change(lookback)

        signals = pd.Series(0.0, index=data.index, dtype=float)
        for date, n_assets, long_symbols, short_symbols in (
            self._cross_sectional_selection(
                returns_df, lookback, top_quantile, bottom_quantile
            )
        ):
            signals.loc[date] = (len(long_symbols) - len(short_symbols)) / n_assets

        return signals

    def _cross_sectional_returns(
        self, data_dict: dict, lookback: int
    ):
        """Align a dict panel and compute the per-asset lookback returns.

        Returns ``(common_index, returns_df)`` where ``returns_df`` holds
        the ``lookback``-period return of every symbol on the common date
        index.
        """
        # Align all symbols to common date index
        common_index = None
        for df in data_dict.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return None, None

        common_index = common_index.sort_values()

        # Compute lookback returns for each symbol
        returns_dict = {}
        for symbol, df in data_dict.items():
            df_aligned = df.reindex(common_index)
            close = df_aligned["close"]
            returns_dict[symbol] = close.pct_change(lookback)

        returns_df = pd.DataFrame(returns_dict, index=common_index)
        return common_index, returns_df

    def _cross_sectional_selection(
        self,
        returns_df: pd.DataFrame,
        lookback: int,
        top_quantile: float,
        bottom_quantile: float,
    ):
        """Long/short selection per date, shared by the signal and the book.

        Returns a list of ``(date, n_assets, long_symbols, short_symbols)``
        tuples in date order. ``n_assets`` is the number of assets with a
        defined lookback return on that date (assets that are still warming
        up are excluded), and the long/short sets are the top and bottom
        quantiles of the cross-sectional ranking.

        Sharing this selection is what keeps the scalar signal and the
        per-asset book from ever disagreeing.
        """
        selections = []
        for date in returns_df.index[lookback:]:
            row = returns_df.loc[date].dropna()
            if len(row) == 0:
                continue

            n_assets = len(row)
            n_long = max(1, int(np.ceil(n_assets * top_quantile)))
            n_short = max(1, int(np.ceil(n_assets * bottom_quantile)))

            # Rank: highest returns = long, lowest returns = short
            ranked = row.rank(ascending=False, method="first")
            long_symbols = ranked[ranked <= n_long].index
            short_symbols = ranked[ranked > n_assets - n_short].index

            selections.append((date, n_assets, long_symbols, short_symbols))
        return selections

    def _cross_sectional_weight_frame(
        self,
        returns_df: pd.DataFrame,
        lookback: int,
        top_quantile: float,
        bottom_quantile: float,
        symbols,
        index,
    ) -> pd.DataFrame:
        """Per-asset book implied by the cross-sectional selection.

        The long book holds ``+1 / n_assets`` per long name and the short
        book ``-1 / n_assets`` per short name, so the book's net exposure is
        exactly the scalar signal ``(n_long - n_short) / n_assets`` and the
        gross book is ``(n_long + n_short) / n_assets``. A name selected on
        both sides (which the quantile validation already warns about) nets
        to zero, so the net exposure still matches the signal.
        """
        weights = pd.DataFrame(0.0, index=index, columns=list(symbols))

        for date, n_assets, long_symbols, short_symbols in (
            self._cross_sectional_selection(
                returns_df, lookback, top_quantile, bottom_quantile
            )
        ):
            weight = 1.0 / n_assets
            long_set = set(long_symbols)
            short_set = set(short_symbols)
            long_only = [s for s in long_symbols if s not in short_set]
            short_only = [s for s in short_symbols if s not in long_set]
            if long_only:
                weights.loc[date, long_only] = weight
            if short_only:
                weights.loc[date, short_only] = -weight

        return weights

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset long/short book implied by the cross-sectional ranking.

        Long book: ``+1 / n_assets`` per long name. Short book:
        ``-1 / n_assets`` per short name. The net exposure of the book is
        therefore the scalar signal of :meth:`generate_signals`, while the
        gross book is non-zero even when that signal is flat (symmetric
        quantiles), which is exactly the gap the net-exposure pricing
        convention hides.

        Returns ``None`` for single-asset data (the single-asset fallback is
        a momentum filter, not a cross-sectional book).

        The quantile validation of :meth:`generate_signals` is deliberately
        not repeated here: the accessor is a measurement helper, and warning
        again would report the same problem twice per run.
        """
        lookback = self.parameters.get("lookback", 252)
        top_quantile = self.parameters.get("top_quantile", 0.2)
        bottom_quantile = self.parameters.get("bottom_quantile", 0.2)

        if isinstance(data, dict):
            if not data:
                return None
            common_index, returns_df = self._cross_sectional_returns(
                data, lookback
            )
            if common_index is None or len(common_index) == 0:
                return None
            return self._cross_sectional_weight_frame(
                returns_df, lookback, top_quantile, bottom_quantile,
                list(data.keys()), common_index,
            )
        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError(
                    "MultiIndex data must have 'close' as first level column"
                )
            close_data = data["close"]
            returns_df = close_data.pct_change(lookback)
            return self._cross_sectional_weight_frame(
                returns_df, lookback, top_quantile, bottom_quantile,
                list(close_data.columns), data.index,
            )
        return None

    def _generate_single_asset_signals(
        self,
        data: pd.DataFrame,
        lookback: int,
        top_quantile: float,
        bottom_quantile: float,
    ) -> pd.Series:
        """Backward-compatible single-asset momentum filter using rolling quantiles."""
        returns = data["close"].pct_change(lookback)
        signals = pd.Series(0, index=data.index)

        rolling_window = min(lookback * 2, len(returns)) if len(returns) > lookback else lookback
        upper = returns.rolling(rolling_window).quantile(1 - top_quantile)
        lower = returns.rolling(rolling_window).quantile(bottom_quantile)

        signals[(returns > upper) & upper.notna()] = 1
        signals[(returns < lower) & lower.notna()] = -1

        return signals


class CrossSectionalMeanReversion(CrossSectionalMomentum):
    """Cross-Sectional Mean Reversion (relative-strength reversal).

    Each period, rank assets by trailing ``lookback``-day return; go long the
    bottom ``long_quantile`` (recent losers, expected to mean-revert upward)
    and short the top ``short_quantile`` (recent winners, expected to fade),
    equal notional (``1 / n_assets``) within each book. This is the logical
    inverse of :class:`CrossSectionalMomentum`, which longs winners and shorts
    losers.

    Multi-asset data formats (identical to the parent):
    - Dict mapping symbol -> DataFrame with OHLCV columns
    - DataFrame with MultiIndex columns: (field, symbol)

    Single-asset DataFrame (backward compatible): inverts the parent's rolling
    quantile momentum filter (long recent losers, short recent winners).
    """

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        lookback = self.parameters.get("lookback", 252)
        long_quantile = self.parameters.get("long_quantile", 0.2)
        short_quantile = self.parameters.get("short_quantile", 0.3)

        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            return self._generate_mr_signals_dict(
                data, lookback, long_quantile, short_quantile
            )
        elif isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError(
                    "MultiIndex data must have 'close' as first level column"
                )
            close_data = data["close"]
            returns_df = close_data.pct_change(lookback)
            return self._generate_mr_signals_from_returns(
                returns_df, lookback, long_quantile, short_quantile, data.index
            )
        else:
            import warnings

            warnings.warn(
                "CrossSectionalMeanReversion used with single-asset data; "
                "falling back to a rolling quantile reversal filter. "
                "For true cross-sectional mean reversion, provide panel data "
                "(MultiIndex columns or dict of DataFrames).",
                UserWarning,
                stacklevel=2,
            )
            return self._generate_single_asset_mr_signals(
                data, lookback, long_quantile, short_quantile
            )

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        lookback = self.parameters.get("lookback", 252)
        long_quantile = self.parameters.get("long_quantile", 0.2)
        short_quantile = self.parameters.get("short_quantile", 0.3)

        if isinstance(data, dict):
            if not data:
                return None
            common_index, returns_df = self._cross_sectional_returns(data, lookback)
            if common_index is None or len(common_index) == 0:
                return None
            return self._mean_reversion_weight_frame(
                returns_df, lookback, long_quantile, short_quantile,
                list(data.keys()), common_index,
            )
        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError(
                    "MultiIndex data must have 'close' as first level column"
                )
            close_data = data["close"]
            returns_df = close_data.pct_change(lookback)
            return self._mean_reversion_weight_frame(
                returns_df, lookback, long_quantile, short_quantile,
                list(close_data.columns), data.index,
            )
        return None

    def _mean_reversion_selection(
        self,
        returns_df: pd.DataFrame,
        lookback: int,
        long_quantile: float,
        short_quantile: float,
    ):
        """Long the bottom ``long_quantile`` / short the top ``short_quantile``.

        Returns a list of ``(date, n_assets, long_symbols, short_symbols)``
        tuples in date order. The long book holds the recent losers (lowest
        trailing return) and the short book the recent winners (highest
        trailing return), the inverse of the parent's momentum selection.
        """
        selections = []
        for date in returns_df.index[lookback:]:
            row = returns_df.loc[date].dropna()
            if len(row) == 0:
                continue

            n_assets = len(row)
            n_long = max(1, int(np.ceil(n_assets * long_quantile)))
            n_short = max(1, int(np.ceil(n_assets * short_quantile)))

            # Rank: highest returns get rank 1.
            ranked = row.rank(ascending=False, method="first")
            # Long the bottom n_long (recent losers); short the top n_short.
            long_symbols = ranked[ranked > n_assets - n_long].index
            short_symbols = ranked[ranked <= n_short].index

            selections.append((date, n_assets, long_symbols, short_symbols))
        return selections

    def _generate_mr_signals_from_returns(
        self, returns_df, lookback, long_quantile, short_quantile, index
    ) -> pd.Series:
        signals = pd.Series(0.0, index=index, dtype=float)
        for date, n_assets, long_symbols, short_symbols in (
            self._mean_reversion_selection(
                returns_df, lookback, long_quantile, short_quantile
            )
        ):
            signals.loc[date] = (len(long_symbols) - len(short_symbols)) / n_assets
        return signals

    def _generate_mr_signals_dict(
        self, data_dict, lookback, long_quantile, short_quantile
    ) -> pd.Series:
        if not data_dict:
            return pd.Series(dtype=float)
        common_index, returns_df = self._cross_sectional_returns(data_dict, lookback)
        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)
        return self._generate_mr_signals_from_returns(
            returns_df, lookback, long_quantile, short_quantile, common_index
        )

    def _mean_reversion_weight_frame(
        self,
        returns_df,
        lookback,
        long_quantile,
        short_quantile,
        symbols,
        index,
    ) -> pd.DataFrame:
        """Per-asset book: +1/n per long (loser), -1/n per short (winner)."""
        weights = pd.DataFrame(0.0, index=index, columns=list(symbols))

        for date, n_assets, long_symbols, short_symbols in (
            self._mean_reversion_selection(
                returns_df, lookback, long_quantile, short_quantile
            )
        ):
            weight = 1.0 / n_assets
            long_set = set(long_symbols)
            short_set = set(short_symbols)
            long_only = [s for s in long_symbols if s not in short_set]
            short_only = [s for s in short_symbols if s not in long_set]
            if long_only:
                weights.loc[date, long_only] = weight
            if short_only:
                weights.loc[date, short_only] = -weight

        return weights

    def _generate_single_asset_mr_signals(
        self, data, lookback, long_quantile, short_quantile
    ) -> pd.Series:
        """Backward-compatible single-asset reversal filter (inverse of parent)."""
        returns = data["close"].pct_change(lookback)
        signals = pd.Series(0, index=data.index)

        rolling_window = (
            min(lookback * 2, len(returns)) if len(returns) > lookback else lookback
        )
        upper = returns.rolling(rolling_window).quantile(1 - short_quantile)
        lower = returns.rolling(rolling_window).quantile(long_quantile)

        # Long recent losers (below lower), short recent winners (above upper).
        signals[(returns < lower) & lower.notna()] = 1
        signals[(returns > upper) & upper.notna()] = -1

        return signals


class CrossSectionalLowVolatility(StrategyBase):
    """Cross-Sectional Low-Volatility (Defensive) Strategy.

    Each period, rank assets by trailing ``lookback``-day realized volatility;
    go **long the bottom ``long_quantile`` (lowest-volatility / defensive)**
    and **short the top ``short_quantile`` (highest-volatility / aggressive)**
    with equal notional (``1 / n_assets``) within each book. Monthly rebalance.

    This tests the **volatility anomaly** (defensive / low-volatility return
    source) against the equal-weight buy-and-hold benchmark. It is distinct
    from:
    - Cross-sectional momentum (long winners / short losers; ranks by return)
    - Cross-sectional mean reversion (long losers / short winners; ranks by return inverse)
    - Volatility-managed momentum (ranks by momentum, scales by vol; still momentum-based)

    Multi-asset data formats:
    - Dict mapping symbol -> DataFrame with OHLCV columns
    - DataFrame with MultiIndex columns: (field, symbol)

    Single-asset DataFrame (backward compatible): falls back to a rolling
    quantile volatility filter with a warning.
    """

    def _realized_vol(self, close: pd.Series, lookback: int) -> pd.Series:
        """Trailing realized volatility (annualized) for one close series."""
        returns = close.pct_change()
        vol = returns.rolling(lookback).std() * np.sqrt(252)
        return vol

    def _low_vol_selection(
        self,
        vol_df: pd.DataFrame,
        lookback: int,
        long_quantile: float,
        short_quantile: float,
    ):
        """Long the bottom ``long_quantile`` / short the top ``short_quantile`` by realized vol.

        Returns a list of ``(date, n_assets, long_symbols, short_symbols)``
        tuples in date order. The long book holds the lowest-volatility assets
        (defensive) and the short book the highest-volatility assets (aggressive).
        """
        selections = []
        for date in vol_df.index[lookback:]:
            row = vol_df.loc[date].dropna()
            if len(row) == 0:
                continue

            n_assets = len(row)
            n_long = max(1, int(np.ceil(n_assets * long_quantile)))
            n_short = max(1, int(np.ceil(n_assets * short_quantile)))

            # Rank: lowest volatility gets rank 1 (ascending=True)
            ranked = row.rank(ascending=True, method="first")
            long_symbols = ranked[ranked <= n_long].index
            short_symbols = ranked[ranked > n_assets - n_short].index

            selections.append((date, n_assets, long_symbols, short_symbols))
        return selections

    def _low_vol_weight_frame(
        self,
        vol_df: pd.DataFrame,
        lookback: int,
        long_quantile: float,
        short_quantile: float,
        symbols,
        index,
    ) -> pd.DataFrame:
        """Per-asset book: +1/n per long (low-vol), -1/n per short (high-vol)."""
        weights = pd.DataFrame(0.0, index=index, columns=list(symbols))

        for date, n_assets, long_symbols, short_symbols in (
            self._low_vol_selection(
                vol_df, lookback, long_quantile, short_quantile
            )
        ):
            weight = 1.0 / n_assets
            long_set = set(long_symbols)
            short_set = set(short_symbols)
            long_only = [s for s in long_symbols if s not in short_set]
            short_only = [s for s in short_symbols if s not in long_set]
            if long_only:
                weights.loc[date, long_only] = weight
            if short_only:
                weights.loc[date, short_only] = -weight

        return weights

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        lookback = self.parameters.get("lookback", 252)
        long_quantile = self.parameters.get("long_quantile", 0.2)
        short_quantile = self.parameters.get("short_quantile", 0.35)

        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            return self._generate_lv_signals_dict(
                data, lookback, long_quantile, short_quantile
            )
        elif isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError(
                    "MultiIndex data must have 'close' as first level column"
                )
            close_data = data["close"]
            vol_df = self._panel_vol_multiindex(close_data, lookback)
            return self._generate_lv_signals_from_vol(
                vol_df, lookback, long_quantile, short_quantile, data.index
            )
        else:
            import warnings

            warnings.warn(
                "CrossSectionalLowVolatility used with single-asset data; "
                "falling back to a rolling quantile volatility filter. "
                "For true cross-sectional low-volatility, provide panel data "
                "(MultiIndex columns or dict of DataFrames).",
                UserWarning,
                stacklevel=2,
            )
            return self._generate_single_asset_lv_signals(
                data, lookback, long_quantile, short_quantile
            )

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        lookback = self.parameters.get("lookback", 252)
        long_quantile = self.parameters.get("long_quantile", 0.2)
        short_quantile = self.parameters.get("short_quantile", 0.35)

        if isinstance(data, dict):
            if not data:
                return None
            common_index, vol_df = self._panel_vol(data, lookback)
            if common_index is None or len(common_index) == 0:
                return None
            return self._low_vol_weight_frame(
                vol_df, lookback, long_quantile, short_quantile,
                list(data.keys()), common_index,
            )
        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError(
                    "MultiIndex data must have 'close' as first level column"
                )
            close_data = data["close"]
            vol_df = self._panel_vol_multiindex(close_data, lookback)
            return self._low_vol_weight_frame(
                vol_df, lookback, long_quantile, short_quantile,
                list(close_data.columns), data.index,
            )
        return None

    def _panel_vol(self, data_dict: dict, lookback: int):
        """Align a dict panel and compute per-asset realized volatility."""
        common_index = None
        for df in data_dict.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return None, None

        common_index = common_index.sort_values()

        vol_dict = {}
        for symbol, df in data_dict.items():
            df_aligned = df.reindex(common_index)
            close = df_aligned["close"]
            vol_dict[symbol] = self._realized_vol(close, lookback)

        vol_df = pd.DataFrame(vol_dict, index=common_index)
        return common_index, vol_df

    def _panel_vol_multiindex(self, close_data: pd.DataFrame, lookback: int):
        """Compute per-asset realized volatility from a close DataFrame (symbols as columns)."""
        # close_data is already aligned (from MultiIndex data["close"])
        vol_dict = {}
        for symbol in close_data.columns:
            vol_dict[symbol] = self._realized_vol(close_data[symbol], lookback)
        vol_df = pd.DataFrame(vol_dict, index=close_data.index)
        return vol_df

    def _generate_lv_signals_from_vol(
        self, vol_df, lookback, long_quantile, short_quantile, index
    ) -> pd.Series:
        signals = pd.Series(0.0, index=index, dtype=float)
        for date, n_assets, long_symbols, short_symbols in (
            self._low_vol_selection(
                vol_df, lookback, long_quantile, short_quantile
            )
        ):
            signals.loc[date] = (len(long_symbols) - len(short_symbols)) / n_assets
        return signals

    def _generate_lv_signals_dict(
        self, data_dict, lookback, long_quantile, short_quantile
    ) -> pd.Series:
        if not data_dict:
            return pd.Series(dtype=float)
        common_index, vol_df = self._panel_vol(data_dict, lookback)
        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)
        return self._generate_lv_signals_from_vol(
            vol_df, lookback, long_quantile, short_quantile, common_index
        )

    def _generate_single_asset_lv_signals(
        self, data, lookback, long_quantile, short_quantile
    ) -> pd.Series:
        """Backward-compatible single-asset volatility filter."""
        vol = self._realized_vol(data["close"], lookback)
        signals = pd.Series(0, index=data.index)

        rolling_window = (
            min(lookback * 2, len(vol)) if len(vol) > lookback else lookback
        )
        upper = vol.rolling(rolling_window).quantile(1 - short_quantile)
        lower = vol.rolling(rolling_window).quantile(long_quantile)

        # Long low vol (below lower), short high vol (above upper).
        signals[(vol < lower) & lower.notna()] = 1
        signals[(vol > upper) & upper.notna()] = -1

        return signals


class DualMomentumStrategy(StrategyBase):
    """Dual Momentum (Gary Antonacci).

    Combines absolute momentum (asset vs cash) and relative momentum (asset vs assets).

    Multi-asset data formats:
    - DataFrame with MultiIndex columns: (field, symbol) e.g. ('close', 'AAPL')
    - Dict mapping symbol -> DataFrame with OHLCV columns

    Single-asset DataFrame (backward compatible): uses absolute momentum only
    (asset return vs risk-free rate) with a warning.

    For multi-asset panel data:
    1. Compute lookback returns for each asset
    2. Absolute momentum filter: keep assets with return > risk_free_rate
    3. Relative momentum: rank remaining assets by return, select top quantile
    4. Portfolio signal: equal-weight selected assets (long-only), signal = n_selected / n_assets
    """

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        lookback = self.parameters.get("lookback", 12 * 21)  # ~12 months
        top_quantile = self.parameters.get("top_quantile", 0.2)
        risk_free_rate = self.parameters.get("risk_free_rate", 0.0)  # Annualized

        # Convert annualized risk-free rate to period rate
        rf_period = (1 + risk_free_rate) ** (lookback / 252) - 1

        # Detect multi-asset panel data
        if isinstance(data, dict):
            return self._generate_multi_asset_signals_dict(data, lookback, top_quantile, rf_period)
        elif isinstance(data.columns, pd.MultiIndex):
            return self._generate_multi_asset_signals_multiindex(data, lookback, top_quantile, rf_period)
        else:
            # Single-asset fallback (backward compatible)
            import warnings
            warnings.warn(
                "DualMomentumStrategy used with single-asset data; "
                "falling back to absolute momentum only (asset vs cash). "
                "For true dual momentum with relative momentum, provide panel data "
                "(MultiIndex columns or dict of DataFrames).",
                UserWarning,
                stacklevel=2,
            )
            return self._generate_single_asset_signals(data, lookback, rf_period)

    def _generate_multi_asset_signals_dict(
        self,
        data_dict: dict,
        lookback: int,
        top_quantile: float,
        rf_period: float,
    ) -> pd.Series:
        """Generate signals from dict of symbol -> DataFrame."""
        if not data_dict:
            return pd.Series(dtype=float)

        # Align all symbols to common date index
        common_index = None
        for df in data_dict.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)

        common_index = common_index.sort_values()

        # Compute lookback returns for each symbol
        returns_dict = {}
        for symbol, df in data_dict.items():
            df_aligned = df.reindex(common_index)
            close = df_aligned["close"]
            returns_dict[symbol] = close.pct_change(lookback)

        returns_df = pd.DataFrame(returns_dict, index=common_index)

        # Dual momentum logic per period
        signals = pd.Series(0.0, index=common_index, dtype=float)

        for date, n_assets, selected_symbols in self._dual_momentum_selection(
            returns_df, lookback, top_quantile, rf_period
        ):
            # Portfolio signal: fraction of capital allocated (long-only)
            # Equal weight among selected assets
            signals.loc[date] = len(selected_symbols) / n_assets

        return signals

    def _generate_multi_asset_signals_multiindex(
        self,
        data: pd.DataFrame,
        lookback: int,
        top_quantile: float,
        rf_period: float,
    ) -> pd.Series:
        """Generate signals from DataFrame with MultiIndex columns (field, symbol)."""
        # Expect columns like ('close', 'AAPL'), ('close', 'MSFT'), etc.
        if "close" not in data.columns.get_level_values(0):
            raise ValueError("MultiIndex data must have 'close' as first level column")

        close_data = data["close"]  # DataFrame with symbols as columns
        returns_df = close_data.pct_change(lookback)

        signals = pd.Series(0.0, index=data.index, dtype=float)

        for date, n_assets, selected_symbols in self._dual_momentum_selection(
            returns_df, lookback, top_quantile, rf_period
        ):
            # Portfolio signal: fraction of capital allocated (long-only)
            # Equal weight among selected assets
            signals.loc[date] = len(selected_symbols) / n_assets

        return signals

    def _dual_momentum_selection(
        self,
        returns_df: pd.DataFrame,
        lookback: int,
        top_quantile: float,
        rf_period: float,
    ):
        """Selected symbols per date, shared by the signal and the book.

        Returns a list of ``(date, n_assets, selected_symbols)`` tuples in
        date order. ``n_assets`` is the number of assets with a defined
        lookback return on that date; ``selected_symbols`` is empty when no
        asset clears the absolute-momentum filter (the portfolio is cash).
        """
        selections = []
        for date in returns_df.index[lookback:]:
            row = returns_df.loc[date].dropna()
            if len(row) == 0:
                continue

            n_assets = len(row)

            # Absolute momentum: filter assets with return > risk-free rate
            abs_momentum = row[row > rf_period]

            if len(abs_momentum) == 0:
                # No assets with positive absolute momentum -> cash (signal = 0)
                selections.append((date, n_assets, []))
                continue

            # Relative momentum: rank assets with positive absolute momentum
            ranked = abs_momentum.rank(ascending=False, method="first")

            # Select top quantile
            n_select = max(1, int(np.ceil(len(abs_momentum) * top_quantile)))
            selected_symbols = ranked[ranked <= n_select].index

            selections.append((date, n_assets, selected_symbols))
        return selections

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset long-only book implied by the dual-momentum selection.

        The selected names are held equally: ``1 / n_selected`` each, so the
        book is fully invested in the selected names (gross exposure 1.0)
        whenever the absolute-momentum filter leaves at least one asset.

        Note that this book is *more* invested than the scalar signal of
        :meth:`generate_signals` (which is ``n_selected / n_assets``, the
        fraction of the equal-weighted basket). The book diagnostic reports
        both net exposures so the difference is visible instead of hidden.

        Returns ``None`` for single-asset data (the single-asset fallback is
        an absolute-momentum filter, not a cross-sectional book).
        """
        lookback = self.parameters.get("lookback", 12 * 21)  # ~12 months
        top_quantile = self.parameters.get("top_quantile", 0.2)
        risk_free_rate = self.parameters.get("risk_free_rate", 0.0)  # Annualized

        # Convert annualized risk-free rate to period rate
        rf_period = (1 + risk_free_rate) ** (lookback / 252) - 1

        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                if common_index is None:
                    common_index = df.index
                else:
                    common_index = common_index.intersection(df.index)
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            returns_dict = {}
            for symbol, df in data.items():
                df_aligned = df.reindex(common_index)
                returns_dict[symbol] = df_aligned["close"].pct_change(lookback)
            returns_df = pd.DataFrame(returns_dict, index=common_index)
            symbols = list(data.keys())
        elif isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError(
                    "MultiIndex data must have 'close' as first level column"
                )
            close_data = data["close"]
            returns_df = close_data.pct_change(lookback)
            symbols = list(close_data.columns)
            common_index = data.index
        else:
            return None

        weights = pd.DataFrame(0.0, index=common_index, columns=symbols)
        for date, _n_assets, selected_symbols in self._dual_momentum_selection(
            returns_df, lookback, top_quantile, rf_period
        ):
            if len(selected_symbols) == 0:
                continue
            weights.loc[date, list(selected_symbols)] = 1.0 / len(selected_symbols)

        return weights

    def _generate_single_asset_signals(
        self,
        data: pd.DataFrame,
        lookback: int,
        rf_period: float,
    ) -> pd.Series:
        """Backward-compatible single-asset absolute momentum only."""
        returns = data["close"].pct_change(lookback)
        signals = pd.Series(0, index=data.index)
        signals[returns > rf_period] = 1
        signals[returns <= rf_period] = 0  # Cash

        return signals


class TimeSeriesMomentumStrategy(StrategyBase):
    """Time-Series Momentum (TSMOM) Strategy.

    Long when the trailing return over the lookback period is positive,
    flat when negative (or short if ``allow_short=True``).

    This is a single-asset trend-following signal: it measures the momentum
    of an asset's own past returns (absolute momentum), without any
    cross-sectional comparison. It is the building block used internally by
    ``VolatilityTargeting`` and ``KellyCriterion`` as their standalone base
    signal.

    Parameters:
        lookback: Trailing window for return calculation (default: 252, ~12 months)
        allow_short: If True, go short when trailing return < 0; if False,
            go flat (0) when trailing return < 0 (default: False)

    For multi-asset panel data (dict or MultiIndex columns), the strategy
    computes the TSMOM signal per asset and returns the equal-weighted mean
    signal as the portfolio-level scalar. The per-asset positions are exposed
    via ``generate_target_weights`` for book pricing.

    For single-asset DataFrame (backward compatible): returns the scalar
    long/flat (or long/short) signal directly.
    """

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        lookback = self.parameters.get("lookback", 252)
        allow_short = self.parameters.get("allow_short", False)

        if isinstance(data, dict):
            return self._generate_multi_asset_signals_dict(data, lookback, allow_short)
        elif isinstance(data.columns, pd.MultiIndex):
            return self._generate_multi_asset_signals_multiindex(data, lookback, allow_short)
        else:
            # Single-asset path
            return self._generate_single_asset_signals(data, lookback, allow_short)

    def _generate_multi_asset_signals_dict(
        self,
        data_dict: dict,
        lookback: int,
        allow_short: bool,
    ) -> pd.Series:
        """Generate signals from dict of symbol -> DataFrame."""
        if not data_dict:
            return pd.Series(dtype=float)

        # Align all symbols to common date index
        common_index = None
        for df in data_dict.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)

        common_index = common_index.sort_values()

        # Compute trailing returns for each symbol
        signals_per_asset = pd.DataFrame(0.0, index=common_index, columns=list(data_dict.keys()))
        for symbol, df in data_dict.items():
            df_aligned = df.reindex(common_index)
            close = df_aligned["close"]
            returns = close.pct_change(lookback)
            if allow_short:
                signals_per_asset[symbol] = np.sign(returns)
            else:
                signals_per_asset[symbol] = (returns > 0).astype(float)

        # Portfolio signal: equal-weighted mean of per-asset signals
        return signals_per_asset.mean(axis=1)

    def _generate_multi_asset_signals_multiindex(
        self,
        data: pd.DataFrame,
        lookback: int,
        allow_short: bool,
    ) -> pd.Series:
        """Generate signals from DataFrame with MultiIndex columns (field, symbol)."""
        if "close" not in data.columns.get_level_values(0):
            raise ValueError("MultiIndex data must have 'close' as first level column")

        close_data = data["close"]  # DataFrame with symbols as columns
        returns = close_data.pct_change(lookback)

        if allow_short:
            signals_per_asset = np.sign(returns)
        else:
            signals_per_asset = (returns > 0).astype(float)

        # Portfolio signal: equal-weighted mean of per-asset signals
        return signals_per_asset.mean(axis=1)

    def _generate_single_asset_signals(
        self,
        data: pd.DataFrame,
        lookback: int,
        allow_short: bool,
    ) -> pd.Series:
        """Single-asset TSMOM signal."""
        returns = data["close"].pct_change(lookback)
        if allow_short:
            return np.sign(returns).fillna(0)
        else:
            return (returns > 0).astype(float)

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the TSMOM signal.

        Each asset carries its own position (+1 long, -1 short if
        ``allow_short=True``, or 0 flat), so the book's net exposure is the
        equal-weighted mean of the per-asset signals (matching the scalar
        signal from ``generate_signals``).

        Returns ``None`` for single-asset data.
        """
        lookback = self.parameters.get("lookback", 252)
        allow_short = self.parameters.get("allow_short", False)

        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(0.0, index=common_index, columns=list(data.keys()), dtype=float)
            for symbol, df in data.items():
                df_aligned = df.reindex(common_index)
                close = df_aligned["close"]
                returns = close.pct_change(lookback)
                if allow_short:
                    weights[symbol] = np.sign(returns)
                else:
                    weights[symbol] = (returns > 0).astype(float)
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            close_data = data["close"]
            returns = close_data.pct_change(lookback)
            if allow_short:
                return self._equal_weighted_portfolio_book(np.sign(returns))
            else:
                return self._equal_weighted_portfolio_book((returns > 0).astype(float))

        return None


class RegimeConditionedTSMOMStrategy(StrategyBase):
    """Regime-Conditioned Time-Series Momentum (TSMOM) Strategy.

    Applies different TSMOM parameters (lookback, allow_short) based on the
    detected market regime. Uses the combined trend+volatility regime detection
    (bull/bear/sideways × high/low vol) to condition the signal.

    Parameters:
        regime_params: Dict mapping regime labels to parameter dicts.
            Regime labels: 'bull_high_vol', 'bull_low_vol', 'bear_high_vol',
            'bear_low_vol', 'sideways_high_vol', 'sideways_low_vol', 'unknown'.
            Each parameter dict can contain 'lookback' and 'allow_short'.
            If a regime is not specified, falls back to 'default' params.
        default_params: Default parameters for regimes not in regime_params.
            Contains 'lookback' and 'allow_short'.
        regime_config: Optional RegimeConfig for the combined regime detector.
            If None, uses RegimeConfig() defaults (ma_short=50, ma_long=200,
            threshold=0.02, vol_window=63, vol_quantile_high=0.75, vol_quantile_low=0.25).

    For multi-asset panel data, regime detection uses the equal-weighted mean
    of all asset closes (portfolio-level regime). The same regime label is
    applied to all assets in a given period.
    """

    def __init__(self, config: StrategyConfig):
        super().__init__(config)
        self.regime_params = self.parameters.get("regime_params", {})
        self.default_params = self.parameters.get("default_params", {"lookback": 252, "allow_short": False})
        self.regime_config = self.parameters.get("regime_config", None)

    def _get_regime_params(self, regime: str) -> Dict[str, Any]:
        """Get parameters for a specific regime, falling back to default."""
        return self.regime_params.get(regime, self.default_params)

    def _compute_portfolio_close(self, data: pd.DataFrame | dict) -> pd.Series:
        """Compute equal-weighted portfolio close for regime detection."""
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            closes = pd.DataFrame(0.0, index=common_index, columns=list(data.keys()), dtype=float)
            for symbol, df in data.items():
                df_aligned = df.reindex(common_index)
                closes[symbol] = df_aligned["close"]
            return closes.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_data = data["close"]
            return close_data.mean(axis=1)

        # Single asset
        return data["close"]

    def _get_regimes(self, data: pd.DataFrame | dict) -> pd.Series:
        """Detect combined regimes for the data."""
        if detect_combined_regime is None or RegimeConfig is None:
            # Fallback: all unknown
            portfolio_close = self._compute_portfolio_close(data)
            return pd.Series("unknown", index=portfolio_close.index)

        portfolio_close = self._compute_portfolio_close(data)
        config = None
        if self.regime_config:
            config = RegimeConfig(**self.regime_config)
        return detect_combined_regime(portfolio_close, config)

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        """Generate regime-conditioned TSMOM signals."""
        regimes = self._get_regimes(data)

        if isinstance(data, dict):
            return self._generate_multi_asset_signals_dict(data, regimes)
        elif isinstance(data.columns, pd.MultiIndex):
            return self._generate_multi_asset_signals_multiindex(data, regimes)
        else:
            return self._generate_single_asset_signals(data, regimes)

    def _generate_single_asset_signals(
        self,
        data: pd.DataFrame,
        regimes: pd.Series,
    ) -> pd.Series:
        """Single-asset regime-conditioned TSMOM signal."""
        # Align regimes to data index
        regimes_aligned = regimes.reindex(data.index).ffill().fillna("unknown")
        signals = pd.Series(0.0, index=data.index, dtype=float)

        for regime in regimes_aligned.unique():
            if regime == "unknown":
                continue
            params = self._get_regime_params(regime)
            lookback = params.get("lookback", 252)
            allow_short = params.get("allow_short", False)

            mask = regimes_aligned == regime
            returns = data.loc[mask, "close"].pct_change(lookback)
            if allow_short:
                sig = np.sign(returns)
            else:
                sig = (returns > 0).astype(float)
            signals.loc[mask] = sig.reindex(data.index[mask]).fillna(0)

        return signals.fillna(0)

    def _generate_multi_asset_signals_dict(
        self,
        data_dict: dict,
        regimes: pd.Series,
    ) -> pd.Series:
        """Generate signals from dict of symbol -> DataFrame."""
        if not data_dict:
            return pd.Series(dtype=float)

        # Align all symbols to common date index
        common_index = None
        for df in data_dict.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)

        common_index = common_index.sort_values()

        # Align regimes to common index
        regimes_aligned = regimes.reindex(common_index).ffill().fillna("unknown")

        # Compute trailing returns for each symbol
        signals_per_asset = pd.DataFrame(0.0, index=common_index, columns=list(data_dict.keys()))
        for symbol, df in data_dict.items():
            df_aligned = df.reindex(common_index)
            close = df_aligned["close"]

            # Compute signals per regime
            asset_signals = pd.Series(0.0, index=common_index, dtype=float)
            for regime in regimes_aligned.unique():
                if regime == "unknown":
                    continue
                params = self._get_regime_params(regime)
                lookback = params.get("lookback", 252)
                allow_short = params.get("allow_short", False)

                mask = regimes_aligned == regime
                returns = close.loc[mask].pct_change(lookback)
                if allow_short:
                    sig = np.sign(returns)
                else:
                    sig = (returns > 0).astype(float)
                asset_signals.loc[mask] = sig.reindex(common_index[mask]).fillna(0)

            signals_per_asset[symbol] = asset_signals.fillna(0)

        # Portfolio signal: equal-weighted mean of per-asset signals
        return signals_per_asset.mean(axis=1)

    def _generate_multi_asset_signals_multiindex(
        self,
        data: pd.DataFrame,
        regimes: pd.Series,
    ) -> pd.Series:
        """Generate signals from DataFrame with MultiIndex columns (field, symbol)."""
        if "close" not in data.columns.get_level_values(0):
            raise ValueError("MultiIndex data must have 'close' as first level column")

        close_data = data["close"]
        common_index = close_data.index

        # Align regimes to common index
        regimes_aligned = regimes.reindex(common_index).ffill().fillna("unknown")

        returns = close_data.pct_change(1)  # Daily returns for per-regime calc
        signals_per_asset = pd.DataFrame(0.0, index=common_index, columns=close_data.columns, dtype=float)

        for symbol in close_data.columns:
            asset_signals = pd.Series(0.0, index=common_index, dtype=float)
            for regime in regimes_aligned.unique():
                if regime == "unknown":
                    continue
                params = self._get_regime_params(regime)
                lookback = params.get("lookback", 252)
                allow_short = params.get("allow_short", False)

                mask = regimes_aligned == regime
                asset_returns = close_data.loc[mask, symbol].pct_change(lookback)
                if allow_short:
                    sig = np.sign(asset_returns)
                else:
                    sig = (asset_returns > 0).astype(float)
                asset_signals.loc[mask] = sig.reindex(common_index[mask]).fillna(0)

            signals_per_asset[symbol] = asset_signals.fillna(0)

        return signals_per_asset.mean(axis=1)

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the regime-conditioned TSMOM signal."""
        regimes = self._get_regimes(data)

        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()

            regimes_aligned = regimes.reindex(common_index).ffill().fillna("unknown")

            weights = pd.DataFrame(0.0, index=common_index, columns=list(data.keys()), dtype=float)
            for symbol, df in data.items():
                df_aligned = df.reindex(common_index)
                close = df_aligned["close"]
                asset_weights = pd.Series(0.0, index=common_index, dtype=float)
                for regime in regimes_aligned.unique():
                    if regime == "unknown":
                        continue
                    params = self._get_regime_params(regime)
                    lookback = params.get("lookback", 252)
                    allow_short = params.get("allow_short", False)

                    mask = regimes_aligned == regime
                    returns = close.loc[mask].pct_change(lookback)
                    if allow_short:
                        sig = np.sign(returns)
                    else:
                        sig = (returns > 0).astype(float)
                    asset_weights.loc[mask] = sig.reindex(common_index[mask]).fillna(0)
                weights[symbol] = asset_weights.fillna(0)
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            close_data = data["close"]
            common_index = close_data.index
            regimes_aligned = regimes.reindex(common_index).ffill().fillna("unknown")

            weights = pd.DataFrame(0.0, index=common_index, columns=close_data.columns, dtype=float)
            for symbol in close_data.columns:
                asset_weights = pd.Series(0.0, index=common_index, dtype=float)
                for regime in regimes_aligned.unique():
                    if regime == "unknown":
                        continue
                    params = self._get_regime_params(regime)
                    lookback = params.get("lookback", 252)
                    allow_short = params.get("allow_short", False)

                    mask = regimes_aligned == regime
                    asset_returns = close_data.loc[mask, symbol].pct_change(lookback)
                    if allow_short:
                        sig = np.sign(asset_returns)
                    else:
                        sig = (asset_returns > 0).astype(float)
                    asset_weights.loc[mask] = sig.reindex(common_index[mask]).fillna(0)
                weights[symbol] = asset_weights.fillna(0)
            return self._equal_weighted_portfolio_book(weights)

        return None


class VolatilityManagedMomentumStrategy(StrategyBase):
    """Volatility-Managed Time-Series Momentum (Absolute Momentum with Vol Targeting).

    Long a name when its trailing N-day return is positive, flat when negative
    (long/flat only, ``allow_short=False``). Each name's position is scaled by
    the inverse of its trailing realized volatility (vol targeting), so
    low-volatility names are sized up and high-volatility names sized down,
    capped at 2x leverage. The portfolio signal is the equal-weighted mean of
    per-name vol-scaled positions; the per-asset target book exposes the same
    vol-scaled weights for ``panel_pricing="book"``.

    Parameters:
        lookback: Trailing window for the momentum return (default: 252)
        vol_lookback: Trailing window for realized volatility (default: 20)
        target_vol: Annualized volatility target for sizing (default: 0.15)
        allow_short: If True, go short when trailing return < 0 (default: False)
    """

    def __init__(self, config: StrategyConfig):
        super().__init__(config)
        self.lookback = self.parameters.get("lookback", 252)
        self.vol_lookback = self.parameters.get("vol_lookback", 20)
        self.target_vol = self.parameters.get("target_vol", 0.15)
        self.allow_short = self.parameters.get("allow_short", False)

    def _sized_signal_for_close(self, close: pd.Series) -> pd.Series:
        """Vol-scaled time-series momentum signal for one close series."""
        trailing = close.pct_change(self.lookback)
        if self.allow_short:
            base = np.sign(trailing)
        else:
            base = (trailing > 0).astype(float)
        daily = close.pct_change()
        realized_vol = daily.rolling(self.vol_lookback).std() * np.sqrt(252)
        vol_multiplier = (self.target_vol / realized_vol).clip(0.0, 2.0)
        return base * vol_multiplier

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            return self._multi_asset_signals_dict(data)
        elif isinstance(data.columns, pd.MultiIndex):
            return self._multi_asset_signals_multiindex(data)
        else:
            return self._sized_signal_for_close(data["close"])

    def _multi_asset_signals_dict(self, data_dict: dict) -> pd.Series:
        if not data_dict:
            return pd.Series(dtype=float)
        common_index = None
        for df in data_dict.values():
            common_index = df.index if common_index is None else common_index.intersection(df.index)
        if common_index is None or len(common_index) == 0:
            return pd.Series(dtype=float)
        common_index = common_index.sort_values()
        per_asset = pd.DataFrame(
            0.0, index=common_index, columns=list(data_dict.keys()), dtype=float
        )
        for symbol, df in data_dict.items():
            per_asset[symbol] = self._sized_signal_for_close(df.loc[common_index, "close"])
        return per_asset.mean(axis=1)

    def _multi_asset_signals_multiindex(self, data: pd.DataFrame) -> pd.Series:
        if "close" not in data.columns.get_level_values(0):
            raise ValueError("MultiIndex data must have 'close' as first level column")
        close_df = data["close"]
        per_asset = pd.DataFrame(
            0.0, index=close_df.index, columns=close_df.columns, dtype=float
        )
        for symbol in close_df.columns:
            per_asset[symbol] = self._sized_signal_for_close(close_df[symbol])
        return per_asset.mean(axis=1)

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book of vol-scaled time-series momentum positions."""
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = df.index if common_index is None else common_index.intersection(df.index)
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._sized_signal_for_close(df.loc[common_index, "close"])
            return self._equal_weighted_portfolio_book(weights)
        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            weights = pd.DataFrame(
                0.0, index=close_df.index, columns=close_df.columns, dtype=float
            )
            for symbol in close_df.columns:
                weights[symbol] = self._sized_signal_for_close(close_df[symbol])
            return self._equal_weighted_portfolio_book(weights)
        return None


class MeanReversionZScore(StrategyBase):
    """Z-Score Mean Reversion (Pairs Trading style).

    Uses rolling z-score for mean reversion. For two-asset spreads, it
    constructs a spread (log price ratio by default) from panel data and
    z-scores the spread. For single-asset data, it falls back to z-scoring
    the close price with a warning for backward compatibility.
    """

    def generate_signals(self, data) -> pd.Series:
        period = self.parameters.get("period", 20)
        entry_z = self.parameters.get("entry_z", 2.0)
        exit_z = self.parameters.get("exit_z", 0.5)
        spread_method = self.parameters.get("spread_method", "log_ratio")
        hedge_ratio = self.parameters.get("hedge_ratio", 1.0)
        hedge_lookback = self.parameters.get("hedge_lookback", 30)

        # Detect multi-asset panel data for pairs trading
        if isinstance(data, dict):
            return self._generate_pairs_signals_dict(
                data, period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback
            )
        elif hasattr(data.columns, "levels") and len(getattr(data.columns, "levels", [])) > 1:
            # MultiIndex columns
            return self._generate_pairs_signals_multiindex(
                data, period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback
            )
        else:
            # Single-asset fallback (backward compatible)
            import warnings

            warnings.warn(
                "MeanReversionZScore used with single-asset data; "
                "z-scoring the close price. For true pairs trading, provide "
                "panel data with exactly two assets (dict of DataFrames or "
                "MultiIndex columns).",
                UserWarning,
                stacklevel=2,
            )
            return self._generate_single_asset_signals(data, period, entry_z, exit_z)

    def _generate_single_asset_signals(
        self, data: pd.DataFrame, period: int, entry_z: float, exit_z: float
    ) -> pd.Series:
        """Backward-compatible single-asset z-score on close price."""
        rolling_mean = data["close"].rolling(period).mean()
        rolling_std = data["close"].rolling(period).std()
        zscore = (data["close"] - rolling_mean) / rolling_std

        signals = pd.Series(0, index=data.index)
        position = 0

        for i in range(len(data)):
            z = zscore.iloc[i]
            if pd.isna(z):
                signals.iloc[i] = position
                continue

            if position == 0:
                if z <= -entry_z:
                    position = 1
                elif z >= entry_z:
                    position = -1
            elif position == 1 and z >= -exit_z:
                position = 0
            elif position == -1 and z <= exit_z:
                position = 0

            signals.iloc[i] = position

        return signals

    def _construct_spread(
        self,
        series1: pd.Series,
        series2: pd.Series,
        spread_method: str,
        hedge_ratio: float,
        hedge_lookback: Optional[int] = None,
    ) -> pd.Series:
        """Construct spread between two price series.

        Args:
            series1: First price series (numerator / dependent variable).
            series2: Second price series (denominator / regressor).
            spread_method: ``log_ratio``, ``price_difference``, or ``ols_hedge``.
            hedge_ratio: Fixed ratio used by ``log_ratio`` / ``price_difference``.
                Ignored when ``spread_method == "ols_hedge"`` (the ratio is
                estimated from data).
            hedge_lookback: Rolling-window length for OLS estimation. Required
                when ``spread_method == "ols_hedge"``.
        """
        if spread_method == "log_ratio":
            # Log price ratio: spread = log(p1) - hedge_ratio * log(p2)
            spread = np.log(series1) - hedge_ratio * np.log(series2)
        elif spread_method == "ols_hedge":
            spread = self._ols_hedge_residual(series1, series2, hedge_lookback)
        else:
            # Price difference: spread = p1 - hedge_ratio * p2
            spread = series1 - hedge_ratio * series2
        return spread

    def _ols_hedge_residual(
        self, series1: pd.Series, series2: pd.Series, hedge_lookback: int
    ) -> pd.Series:
        """Estimate a rolling OLS hedge ratio from log prices and return the
        residual spread.

        For each bar the slope ``beta`` of the regression
        ``log(p1) ~ log(p2)`` (with intercept) is estimated over a rolling
        ``hedge_lookback`` window.  The spread is the OLS residual
        ``log(p1) - beta * log(p2) - alpha``.  ``beta`` is the hedge ratio;
        ``alpha`` is the intercept.  Bars before the window is filled are NaN.

        Degenerate windows (zero or near-zero variance in ``log(p2)``) yield
        ``beta = NaN`` via the division, which propagates to NaN spreads — the
        caller's z-score and signal loop already treat NaN as "no signal".
        """
        log1 = np.log(series1)
        log2 = np.log(series2)
        window = hedge_lookback

        # Rolling OLS slope for y ~ x  (with intercept):
        #   beta = cov(x, y) / var(x)
        #   alpha = mean(y) - beta * mean(x)
        mean_x = log2.rolling(window).mean()
        mean_y = log1.rolling(window).mean()
        cov_xy = (log1 * log2).rolling(window).mean() - mean_x * mean_y
        var_x = (log2 * log2).rolling(window).mean() - mean_x * mean_x

        beta = cov_xy / var_x
        beta = beta.replace([np.inf, -np.inf], np.nan)
        alpha = mean_y - beta * mean_x

        # OLS residual (the spread)
        spread = log1 - beta * log2 - alpha
        return spread

    def _pairs_positions_from_two_series(
        self, series1: pd.Series, series2: pd.Series, period: int, entry_z: float, exit_z: float,
        spread_method: str, hedge_ratio: float, hedge_lookback: Optional[int] = None
    ) -> pd.Series:
        """Position (1 long spread, -1 short spread, 0 flat) per bar for a pair.

        The spread is built from ``series1`` (numerator) and ``series2``
        (denominator); when the z-score of the spread is below ``-entry_z`` the
        spread is bought (long series1 / short series2), when above
        ``+entry_z`` it is sold (short series1 / long series2), and positions
        are exited once the z-score retraces into ``[-exit_z, +exit_z]``.
        """
        spread = self._construct_spread(series1, series2, spread_method, hedge_ratio, hedge_lookback)
        rolling_mean = spread.rolling(period).mean()
        rolling_std = spread.rolling(period).std()
        zscore = (spread - rolling_mean) / rolling_std

        positions = pd.Series(0.0, index=spread.index)
        position = 0

        for i in range(len(spread)):
            z = zscore.iloc[i]
            if pd.isna(z):
                positions.iloc[i] = position
                continue

            if position == 0:
                if z <= -entry_z:
                    position = 1
                elif z >= entry_z:
                    position = -1
            elif position == 1 and z >= -exit_z:
                position = 0
            elif position == -1 and z <= exit_z:
                position = 0

            positions.iloc[i] = position

        return positions

    def _generate_pairs_signals_from_two_series(
        self, series1: pd.Series, series2: pd.Series, period: int, entry_z: float, exit_z: float,
        spread_method: str, hedge_ratio: float, hedge_lookback: Optional[int] = None
    ) -> pd.Series:
        """Generate scalar signals from two aligned price series.

        Returns the position series (1 long spread, -1 short spread, 0 flat).
        For a market-neutral pair the net exposure of the corresponding book
        is flat by construction; the directional bet lives in the book (which
        leg is long), not in the scalar net exposure.
        """
        return self._pairs_positions_from_two_series(
            series1, series2, period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback
        )

    def _pairs_weights_from_two_series(
        self, series1: pd.Series, series2: pd.Series, symbol1: str, symbol2: str,
        period: int, entry_z: float, exit_z: float,
        spread_method: str, hedge_ratio: float, hedge_lookback: Optional[int] = None
    ) -> pd.DataFrame:
        """Per-asset target book implied by the Z-Score pair position.

        Long the spread (position 1): ``+0.5`` in series1, ``-0.5`` in
        series2. Short the spread (position -1): ``-0.5`` in series1,
        ``+0.5`` in series2. Flat (position 0): zero in both. The book's net
        exposure is therefore flat (market-neutral) and its gross book is
        ``1.0`` whenever a position is held.
        """
        positions = self._pairs_positions_from_two_series(
            series1, series2, period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback
        )
        weights = pd.DataFrame(0.0, index=positions.index, columns=[symbol1, symbol2])
        long_spread = positions == 1
        short_spread = positions == -1
        if long_spread.any():
            weights.loc[long_spread, symbol1] = 0.5
            weights.loc[long_spread, symbol2] = -0.5
        if short_spread.any():
            weights.loc[short_spread, symbol1] = -0.5
            weights.loc[short_spread, symbol2] = 0.5
        return weights

    def _generate_pairs_signals_dict(
        self, data_dict: dict, period: int, entry_z: float, exit_z: float,
        spread_method: str, hedge_ratio: float, hedge_lookback: Optional[int] = None
    ) -> pd.Series:
        """Generate signals from dict of symbol -> DataFrame for pairs trading."""
        symbols = list(data_dict.keys())
        if len(symbols) != 2:
            raise ValueError(
                f"MeanReversionZScore with panel data requires exactly 2 assets; got {len(symbols)}"
            )

        sym1, sym2 = symbols[0], symbols[1]
        df1 = data_dict[sym1]
        df2 = data_dict[sym2]

        # Align to common index
        common_index = df1.index.intersection(df2.index).sort_values()
        if len(common_index) == 0:
            return pd.Series(dtype=float)

        series1 = df1.loc[common_index, "close"]
        series2 = df2.loc[common_index, "close"]

        return self._generate_pairs_signals_from_two_series(
            series1, series2, period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback
        )

    def _generate_pairs_signals_multiindex(
        self, data: pd.DataFrame, period: int, entry_z: float, exit_z: float,
        spread_method: str, hedge_ratio: float, hedge_lookback: Optional[int] = None
    ) -> pd.Series:
        """Generate signals from MultiIndex DataFrame for pairs trading."""
        # Get symbols from second level
        try:
            symbols = sorted(set(data.columns.get_level_values(1)))
        except Exception:
            symbols = sorted(set(data.columns.get_level_values(1)))

        if len(symbols) != 2:
            raise ValueError(
                f"MeanReversionZScore with panel data requires exactly 2 assets; got {len(symbols)}"
            )

        sym1, sym2 = symbols[0], symbols[1]
        if "close" not in data.columns.get_level_values(0):
            raise ValueError("MultiIndex data must have 'close' as first level column")

        series1 = data[("close", sym1)]
        series2 = data[("close", sym2)]

        return self._generate_pairs_signals_from_two_series(
            series1, series2, period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback
        )

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the Z-Score pair position.

        Long the spread (position 1): ``+0.5`` in the numerator asset,
        ``-0.5`` in the denominator asset. Short the spread (position -1):
        the reverse. Flat (position 0): zero in both. The book is
        market-neutral (net exposure 0, gross book 1.0 while a position is
        held), so it is only backtestable under ``--panel-pricing book``,
        which prices the true per-asset book return ``sum_i w_i r_i`` and
        charges costs on the book's rotation. Under net-exposure pricing a
        market-neutral book has flat net exposure and is correctly reported
        as taking no priced position.

        Returns ``None`` for single-asset data (the single-asset fallback
        z-scores the close price and does not model a book) and for panel
        data that does not contain exactly two assets.
        """
        period = self.parameters.get("period", 20)
        entry_z = self.parameters.get("entry_z", 2.0)
        exit_z = self.parameters.get("exit_z", 0.5)
        spread_method = self.parameters.get("spread_method", "log_ratio")
        hedge_ratio = self.parameters.get("hedge_ratio", 1.0)
        hedge_lookback = self.parameters.get("hedge_lookback", 30)

        if isinstance(data, dict):
            symbols = list(data.keys())
            if len(symbols) != 2:
                return None
            sym1, sym2 = symbols[0], symbols[1]
            df1 = data[sym1]
            df2 = data[sym2]
            common_index = df1.index.intersection(df2.index).sort_values()
            if len(common_index) == 0:
                return None
            series1 = df1.loc[common_index, "close"]
            series2 = df2.loc[common_index, "close"]
            return self._pairs_weights_from_two_series(
                series1, series2, sym1, sym2,
                period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback,
            )

        if isinstance(data.columns, pd.MultiIndex):
            try:
                symbols = sorted(set(data.columns.get_level_values(1)))
            except Exception:
                return None
            if len(symbols) != 2:
                return None
            sym1, sym2 = symbols[0], symbols[1]
            if "close" not in data.columns.get_level_values(0):
                return None
            series1 = data[("close", sym1)]
            series2 = data[("close", sym2)]
            return self._pairs_weights_from_two_series(
                series1, series2, sym1, sym2,
                period, entry_z, exit_z, spread_method, hedge_ratio, hedge_lookback,
            )

        return None


class MultiPairZScoreMeanReversion(MeanReversionZScore):
    """Z-Score Mean Reversion over every pair in an N-asset panel.

    Trades each of the N choose 2 pairs as an independent z-score spread
    (long the cheap leg / short the expensive leg when |z| > entry_z, flat
    once |z| retreats into [-exit_z, +exit_z]) and aggregates the per-pair
    books into a single per-asset target book. A pair long the spread
    contributes +0.5 to the numerator asset and -0.5 to the denominator;
    short the spread reverses. Each pair is an equal-weight sleeve of the
    portfolio: the aggregate book is divided by the number of pairs, so
    gross exposure ``sum(|w|) <= 1`` per row (the ``StrategyBase`` contract)
    and the book is dollar-neutral (net exposure 0). Returning the raw sum
    of per-pair books would lever a book-priced panel by up to the pair
    count (gross 24 observed on a 10-asset panel; beta 58 in the V38
    futures pin), distorting every benchmark-relative metric. For N=2 the
    divisor is 1, so the book is identical to the single-pair book. The
    aggregate book is priced under ``--panel-pricing book`` (true per-asset
    book return ``sum_i w_i r_i``, costs charged on the book's rotation);
    under net-exposure pricing the framework sees only the book's net
    exposure.

    This is a separate strategy from ``MeanReversionZScore``. The single-pair
    guard on that class (exactly 2 assets) is intentionally left untouched;
    this class generalises pairs trading to a universe without weakening it.
    """

    def _panel_closes(self, data):
        """Return (symbols, closes) for a panel, or None when not usable.

        ``closes`` maps each symbol to its close Series, all aligned to the
        panel's common index. Supports a dict of symbol -> DataFrame and a
        MultiIndex DataFrame; returns None for anything else or for fewer
        than two assets.
        """
        symbols = None
        frames = {}
        if isinstance(data, dict):
            symbols = list(data.keys())
            frames = data
        elif isinstance(getattr(data, "columns", None), pd.MultiIndex):
            try:
                symbols = sorted(set(data.columns.get_level_values(1)))
            except Exception:
                return None
            if "close" not in data.columns.get_level_values(0):
                return None
            for sym in symbols:
                frames[sym] = data[("close", sym)]
        else:
            return None

        if symbols is None or len(symbols) < 2:
            return None

        common = None
        closes = {}
        for sym in symbols:
            try:
                close = frames[sym]["close"] if isinstance(frames[sym], pd.DataFrame) else frames[sym]
            except Exception:
                return None
            close = close.dropna()
            common = close.index if common is None else common.intersection(close.index)
            closes[sym] = close
        if common is None or len(common) == 0:
            return None
        common = common.sort_values()
        for sym in symbols:
            closes[sym] = closes[sym].loc[common]
        return symbols, closes

    def generate_signals(self, data) -> pd.Series:
        """Flat signal for panel data; P&L is produced by the book path.

        For dict panels the point-in-time check ignores the signal value, so
        a flat series keeps the check well-defined without encoding any
        look-ahead. Single-asset input falls back to the parent.
        """
        if isinstance(data, dict):
            if len(data) < 2:
                return pd.Series(0.0, index=next(iter(data.values())).index)
            resolved = self._panel_closes(data)
            if resolved is None:
                return pd.Series(0.0, index=next(iter(data.values())).index)
            _, closes = resolved
            return pd.Series(0.0, index=next(iter(closes.values())).index)
        if isinstance(getattr(data, "columns", None), pd.MultiIndex):
            resolved = self._panel_closes(data)
            if resolved is None:
                return pd.Series(0.0, index=data.index)
            _, closes = resolved
            return pd.Series(0.0, index=next(iter(closes.values())).index)
        return super().generate_signals(data)

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book aggregated over every pair in the panel."""
        period = self.parameters.get("period", 20)
        entry_z = self.parameters.get("entry_z", 2.0)
        exit_z = self.parameters.get("exit_z", 0.5)
        spread_method = self.parameters.get("spread_method", "log_ratio")
        hedge_ratio = self.parameters.get("hedge_ratio", 1.0)
        hedge_lookback = self.parameters.get("hedge_lookback", 30)

        resolved = self._panel_closes(data)
        if resolved is None:
            return None
        symbols, closes = resolved
        common_index = next(iter(closes.values())).index

        weights = pd.DataFrame(0.0, index=common_index, columns=symbols)
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                sym_i, sym_j = symbols[i], symbols[j]
                pos = self._pairs_positions_from_two_series(
                    closes[sym_i], closes[sym_j], period, entry_z, exit_z,
                    spread_method, hedge_ratio, hedge_lookback,
                )
                pair_w = pd.DataFrame(0.0, index=pos.index, columns=[sym_i, sym_j])
                long_spread = pos == 1
                short_spread = pos == -1
                if long_spread.any():
                    pair_w.loc[long_spread, sym_i] = 0.5
                    pair_w.loc[long_spread, sym_j] = -0.5
                if short_spread.any():
                    pair_w.loc[short_spread, sym_i] = -0.5
                    pair_w.loc[short_spread, sym_j] = 0.5
                weights[[sym_i, sym_j]] = weights[[sym_i, sym_j]].add(pair_w, fill_value=0.0)
        n_pairs = len(symbols) * (len(symbols) - 1) // 2
        return weights / n_pairs


class VolatilityTargeting(StrategyBase):
    """Volatility Targeting Position Sizing.

    Adjusts position size to target a specific portfolio volatility.
    This is a position sizing overlay, not a signal generator.

    Supports multi-asset panel data (dict of symbol -> DataFrame): each asset
    is traded independently with its own volatility-targeted position, and the
    per-asset positions are exposed as a target book via ``generate_target_weights``
    so the panel can be priced with ``panel_pricing="book"``. For single-asset
    data the behaviour is unchanged.
    """

    def __init__(self, config: StrategyConfig, base_strategy: Optional[StrategyBase] = None):
        super().__init__(config)
        self.base_strategy = base_strategy
        self.target_vol = self.parameters.get("target_vol", 0.15)  # 15% annual
        self.lookback = self.parameters.get("lookback", 63)  # ~3 months

    def _sized_signal_for_close(self, close: pd.Series) -> pd.Series:
        """Volatility-targeted sized signal for one close series (+1/-1 scaled by vol multiplier)."""
        base_signals = (
            self.base_strategy.generate_signals(pd.DataFrame({"close": close}))
            if self.base_strategy is not None
            else self._standalone_base(close)
        )

        # Calculate realized volatility
        returns = close.pct_change()
        realized_vol = returns.rolling(self.lookback).std() * np.sqrt(252)

        # Position multiplier to target volatility
        vol_multiplier = (self.target_vol / realized_vol).clip(0, 2)  # Cap at 2x leverage

        # Apply to base signals
        return base_signals * vol_multiplier

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._sized_signal_for_close(
                    df.loc[common_index, "close"]
                )
            return per_asset.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = pd.DataFrame(
                0.0, index=close_df.index, columns=close_df.columns, dtype=float
            )
            for symbol in close_df.columns:
                per_asset[symbol] = self._sized_signal_for_close(close_df[symbol])
            return per_asset.mean(axis=1)

        # Single-asset fallback (backward compatible).
        return self._sized_signal_for_close(data["close"])

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the volatility-targeted position.

        Each asset carries its own sized position, so the book's net exposure
        varies across assets and periods. Priced under ``panel_pricing="book"``
        (true per-asset book return ``sum_i w_i r_i`` with costs charged on
        the book's rotation).

        Returns ``None`` for single-asset data.
        """
        if isinstance(data, dict):
            if not data:
                return None
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return None
            common_index = common_index.sort_values()
            weights = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                weights[symbol] = self._sized_signal_for_close(df.loc[common_index, "close"])
            return self._equal_weighted_portfolio_book(weights)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            close_df = data["close"]
            weights = pd.DataFrame(
                0.0, index=close_df.index, columns=close_df.columns, dtype=float
            )
            for symbol in close_df.columns:
                weights[symbol] = self._sized_signal_for_close(close_df[symbol])
            return self._equal_weighted_portfolio_book(weights)

        return None

    def _standalone_base(self, close: pd.Series) -> pd.Series:
        """Direction base for standalone (no registered base strategy).

        The overlay is undefined without a base signal, so fall back to a
        plain time-series momentum base (close vs its rolling mean) that
        yields a tradable direction. The volatility-targeting sizing math is
        still applied below, so ``target_vol`` and ``lookback`` remain
        meaningful in standalone mode (previously ``target_vol`` was silently
        ignored here: the multiplier was computed but discarded).
        """
        return (close > close.rolling(self.lookback).mean()).astype(float) * 2.0 - 1.0


class KellyCriterion(StrategyBase):
    """Kelly Criterion Position Sizing.

    Adjusts position size according to the Kelly criterion to maximize
    long-term growth rate. This is a position sizing overlay, not a
    signal generator.
    """

    def __init__(self, config: StrategyConfig, base_strategy: Optional[StrategyBase] = None):
        super().__init__(config)
        self.base_strategy = base_strategy
        self.lookback = self.parameters.get("lookback", 252)  # ~1 year
        self.fraction = self.parameters.get("fraction", 0.5)  # Fractional Kelly (half-Kelly)
        self.max_leverage = self.parameters.get("max_leverage", 2.0)
        self.min_leverage = self.parameters.get("min_leverage", 0.0)

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        close = data["close"]
        base_signals = (
            self.base_strategy.generate_signals(data)
            if self.base_strategy is not None
            else self._standalone_base(close)
        )

        # Calculate returns
        returns = close.pct_change()

        # Calculate Kelly fraction: f* = (mu - r)/sigma^2 for continuous approx
        # or f* = (p*b - q)/b for binary outcomes; use continuous approximation
        # Assume risk-free rate of 0 for simplicity
        mu = returns.rolling(self.lookback).mean() * 252  # annualized mean
        sigma = returns.rolling(self.lookback).std() * np.sqrt(252)  # annualized vol

        # Kelly fraction = mu / sigma^2 (for r=0)
        kelly_fraction = mu / (sigma ** 2)
        # Apply fractional Kelly for more conservative sizing
        kelly_fraction = kelly_fraction * self.fraction
        # Clip to reasonable bounds
        kelly_fraction = kelly_fraction.clip(self.min_leverage, self.max_leverage)

        # Apply to base signals (preserve direction)
        sized_signals = base_signals * kelly_fraction

        return sized_signals

    def _standalone_base(self, close: pd.Series) -> pd.Series:
        """Direction base for standalone (no registered base strategy).

        The overlay is undefined without a base signal, so fall back to a
        plain time-series momentum base (close vs its rolling mean) that
        yields a tradable direction. The Kelly sizing math is still applied
        below, so ``lookback``/``fraction``/leverage bounds remain meaningful
        in standalone mode (previously the sizing math was computed and then
        discarded here, so ``fraction`` was silently ignored).
        """
        return (close > close.rolling(self.lookback).mean()).astype(float) * 2.0 - 1.0


class CarryStrategy(StrategyBase):
    """Term Structure Carry Strategy.

    Uses the annualized carry (roll yield / term structure slope) as signal.
    Goes long assets with positive carry above threshold, short assets with
    negative carry below threshold (or flat if allow_short=False).

    This strategy requires panel data with an 'annualized_carry' column
    in each asset's DataFrame (or MultiIndex panel with 'carry' field).

    Parameters:
        carry_lookback: Lookback window for smoothing carry signal (default: 63)
        carry_threshold: Annualized carry threshold for position entry (default: 0.0)
        allow_short: If True, go short when carry < -threshold; if False,
            go flat when carry < threshold (default: False)
        position_sizing: "carry_weighted" (proportional to carry magnitude),
            "equal_weight" (equal notional per leg), "vol_targeted" (vol-scaled
            to 15% target) (default: "carry_weighted")
        vol_lookback: Lookback for vol targeting when position_sizing="vol_targeted"
        target_vol: Target volatility for vol_targeted sizing (default: 0.15)
        allow_momentum_proxy: If True, use the documented 12-month price-return
            proxy when 'annualized_carry' is missing (default: False). The proxy
            conflates carry with momentum; it is an explicit opt-in, not a default.

    For multi-asset panel data (dict or MultiIndex columns), the strategy
    computes the carry signal per asset and returns the weighted mean
    signal as the portfolio-level scalar. The per-asset positions are exposed
    via ``generate_target_weights`` for book pricing.

    For single-asset DataFrame: returns the scalar long/flat/short signal using the
        'annualized_carry' column; if it is missing the call raises unless
        allow_momentum_proxy=true is passed explicitly. The 12-month price-return
        proxy is never the default and never an implicit fallback.
    """

    def _carry_position_series(self, carry: pd.Series, close: pd.Series) -> pd.Series:
        """Position path for one asset's carry series."""
        carry_lookback = self.parameters.get("carry_lookback", 63)
        carry_threshold = self.parameters.get("carry_threshold", 0.0)
        allow_short = self.parameters.get("allow_short", False)
        position_sizing = self.parameters.get("position_sizing", "carry_weighted")
        vol_lookback = self.parameters.get("vol_lookback", 63)
        target_vol = self.parameters.get("target_vol", 0.15)

        # Smooth the carry signal
        carry_smooth = carry.rolling(carry_lookback).mean()

        # Base signal: long when carry > threshold, short when carry < -threshold
        if allow_short:
            base_signal = pd.Series(0.0, index=carry.index, dtype=float)
            base_signal[carry_smooth > carry_threshold] = 1.0
            base_signal[carry_smooth < -carry_threshold] = -1.0
        else:
            base_signal = (carry_smooth > carry_threshold).astype(float)

        # Apply position sizing
        if position_sizing == "carry_weighted":
            # Position proportional to carry magnitude (capped)
            carry_magnitude = carry_smooth.abs().clip(upper=carry_threshold * 5 if carry_threshold > 0 else 0.05)
            if carry_threshold > 0:
                carry_magnitude = carry_magnitude / carry_threshold
            else:
                carry_magnitude = carry_magnitude / 0.01  # normalize
            carry_magnitude = carry_magnitude.clip(0, 2)  # cap at 2x
            return base_signal * carry_magnitude

        elif position_sizing == "vol_targeted":
            # Volatility targeting
            returns = close.pct_change()
            realized_vol = returns.rolling(vol_lookback).std() * np.sqrt(252)
            vol_multiplier = (target_vol / realized_vol).clip(0, 2)
            return base_signal * vol_multiplier

        else:  # equal_weight
            return base_signal

    def _carry_series(self, df: pd.DataFrame, symbol: Optional[str] = None) -> pd.Series:
        if "annualized_carry" in df.columns:
            return df["annualized_carry"]
        where = f" for {symbol}" if symbol is not None else ""
        if self.parameters.get("allow_momentum_proxy", False):
            warnings.warn(
                f"CarryStrategy{where} missing 'annualized_carry'; using the explicit "
                "12-month price-return proxy. This conflates carry with momentum.",
                UserWarning,
                stacklevel=3,
            )
            return df["close"].pct_change(252)
        raise ValueError(
            f"CarryStrategy requires an 'annualized_carry' column{where}; pass "
            "allow_momentum_proxy=true explicitly to use the documented 12-month "
            "price-return proxy, which conflates carry with momentum."
        )

    def _resolve_multiindex_carry(self, data: pd.DataFrame) -> pd.DataFrame:
        """Resolve the per-asset carry DataFrame from a MultiIndex panel.

        ``annualized_carry`` is the canonical carry field; ``carry`` is the
        documented MultiIndex alias for it (true carry, never the momentum
        proxy). Exactly one must be present; neither triggers the proxy and
        neither is silently substituted.
        """
        level0 = data.columns.get_level_values(0)
        has_canonical = "annualized_carry" in level0
        has_alias = "carry" in level0
        if has_canonical and has_alias:
            raise ValueError(
                "MultiIndex data contains both 'annualized_carry' and 'carry' "
                "first-level columns; CarryStrategy requires exactly one. "
                "Drop or rename one before calling."
            )
        if has_canonical:
            return data["annualized_carry"]
        if has_alias:
            return data["carry"]
        raise ValueError(
            "MultiIndex data must have 'annualized_carry' or 'carry' as a first "
            "level column for CarryStrategy"
        )

    def _panel_positions(self, data: dict) -> pd.DataFrame:
        """Per-asset carry positions for a panel dict."""
        common_index = None
        for df in data.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return pd.DataFrame()

        common_index = common_index.sort_values()
        positions = pd.DataFrame(
            0.0, index=common_index, columns=list(data.keys()), dtype=float
        )

        for symbol, df in data.items():
            df_aligned = df.reindex(common_index)
            carry = self._carry_series(df_aligned, symbol)
            close = df_aligned["close"]
            positions[symbol] = self._carry_position_series(carry, close)

        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            panel = self._panel_positions(data)
            if panel.empty:
                return pd.Series(dtype=float)
            return panel.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            carry_data = self._resolve_multiindex_carry(data)

            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_data = data["close"]

            positions = pd.DataFrame(
                0.0, index=carry_data.index, columns=carry_data.columns, dtype=float
            )
            for symbol in carry_data.columns:
                positions[symbol] = self._carry_position_series(carry_data[symbol], close_data[symbol])
            return positions.mean(axis=1)

        # Single-asset path
        carry = self._carry_series(data)
        return self._carry_position_series(carry, data["close"])

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the carry signal."""
        if isinstance(data, dict):
            return self._equal_weighted_portfolio_book(self._panel_positions(data))

        if isinstance(data.columns, pd.MultiIndex):
            carry_data = self._resolve_multiindex_carry(data)

            if "close" not in data.columns.get_level_values(0):
                return None
            close_data = data["close"]

            positions = pd.DataFrame(
                0.0, index=carry_data.index, columns=carry_data.columns, dtype=float
            )
            for symbol in carry_data.columns:
                positions[symbol] = self._carry_position_series(carry_data[symbol], close_data[symbol])
            return self._equal_weighted_portfolio_book(positions)

        return None


class FXCarryMeanReversionStrategy(StrategyBase):
    """FX Carry with Mean-Reversion Filter Strategy.

    Combines carry (interest-rate differential / forward-implied carry) with a
    mean-reversion filter. The strategy goes long high-carry / short low-carry
    currency pairs, but scales/inverts exposure based on the deviation of spot
    from a rolling mean (z-score).

    Since real FX fixtures from Yahoo Finance do not include interest-rate
    differentials, the carry signal is proxied by the 12-month price return
    (momentum proxy). This is a known limitation documented in the provenance.

    For multi-asset panel data (dict of symbol -> DataFrame), the strategy:
    1. Computes a carry proxy per asset (12m return)
    2. Computes a z-score mean-reversion filter per asset (spot vs rolling mean)
    3. Combines: position = carry_signal * (1 - zscore_factor) where zscore_factor
       scales exposure based on mean-reversion deviation
    4. Returns weighted mean signal as portfolio-level scalar
    5. Exposes per-asset positions via generate_target_weights for book pricing

    Parameters:
        carry_lookback: Lookback window for carry proxy (default: 252, ~12 months)
        zscore_lookback: Lookback window for z-score calculation (default: 60)
        zscore_entry: Z-score threshold for entry (default: 1.0)
        zscore_exit: Z-score threshold for exit (default: 0.5)
        risk_free_rate: Annualized risk-free rate for carry threshold (default: 0.0)
        allow_short: If True, allow short positions on negative carry (default: True)
        position_sizing: "carry_weighted" or "equal_weight" (default: "carry_weighted")
    """

    def _fx_carry_mr_position_series(
        self, close: pd.Series
    ) -> pd.Series:
        """Position path for one FX pair combining carry proxy and mean-reversion."""
        carry_lookback = self.parameters.get("carry_lookback", 252)
        zscore_lookback = self.parameters.get("zscore_lookback", 60)
        zscore_entry = self.parameters.get("zscore_entry", 1.0)
        zscore_exit = self.parameters.get("zscore_exit", 0.5)
        risk_free_rate = self.parameters.get("risk_free_rate", 0.0)
        allow_short = self.parameters.get("allow_short", True)
        position_sizing = self.parameters.get("position_sizing", "carry_weighted")

        # Carry proxy: annualized return over carry_lookback period
        # Convert to period rate
        rf_period = (1 + risk_free_rate) ** (carry_lookback / 252) - 1
        carry_proxy = close.pct_change(carry_lookback) - rf_period

        # Mean-reversion filter: z-score of close vs rolling mean
        rolling_mean = close.rolling(zscore_lookback).mean()
        rolling_std = close.rolling(zscore_lookback).std()
        zscore = (close - rolling_mean) / rolling_std

        # Base carry signal
        if allow_short:
            base_signal = pd.Series(0.0, index=close.index, dtype=float)
            base_signal[carry_proxy > 0] = 1.0
            base_signal[carry_proxy < 0] = -1.0
        else:
            base_signal = (carry_proxy > 0).astype(float)

        # Mean-reversion scaling factor
        # When |zscore| > zscore_entry: reduce/invert exposure (mean reversion expected)
        # When |zscore| < zscore_exit: full exposure
        # Linear interpolation between entry and exit
        mr_scale = pd.Series(1.0, index=close.index, dtype=float)
        abs_z = zscore.abs()

        # Above entry: scale down to 0 at entry, negative beyond (inversion)
        above_entry = abs_z > zscore_entry
        mr_scale[above_entry] = 0.0  # Could go negative for inversion, but keep at 0 for safety

        # Between exit and entry: linear scale from 1 to 0
        in_between = (abs_z > zscore_exit) & (abs_z <= zscore_entry)
        if zscore_entry > zscore_exit:
            mr_scale[in_between] = 1.0 - (abs_z[in_between] - zscore_exit) / (zscore_entry - zscore_exit)

        # Below exit: full exposure (mr_scale = 1.0)

        # Combined signal
        combined_signal = base_signal * mr_scale

        # Apply position sizing
        if position_sizing == "carry_weighted":
            # Weight by carry magnitude
            carry_mag = carry_proxy.abs().clip(upper=0.1).fillna(0.0)  # cap at 10%
            if carry_mag.max() > 0:
                carry_mag = carry_mag / carry_mag.max()
            combined_signal = combined_signal * (0.5 + 0.5 * carry_mag)

        return combined_signal

    def _panel_positions(self, data: dict) -> pd.DataFrame:
        """Per-asset FX carry+MR positions for a panel dict."""
        if not data:
            return pd.DataFrame()

        common_index = None
        for df in data.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)

        if common_index is None or len(common_index) == 0:
            return pd.DataFrame()

        common_index = common_index.sort_values()
        positions = pd.DataFrame(
            0.0, index=common_index, columns=list(data.keys()), dtype=float
        )

        for symbol, df in data.items():
            df_aligned = df.reindex(common_index)
            close = df_aligned["close"]
            positions[symbol] = self._fx_carry_mr_position_series(close)

        return positions

    def generate_signals(self, data: pd.DataFrame | dict) -> pd.Series:
        if isinstance(data, dict):
            panel = self._panel_positions(data)
            if panel.empty:
                return pd.Series(dtype=float)
            return panel.mean(axis=1)

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_data = data["close"]

            positions = pd.DataFrame(
                0.0, index=close_data.index, columns=close_data.columns, dtype=float
            )
            for symbol in close_data.columns:
                positions[symbol] = self._fx_carry_mr_position_series(close_data[symbol])
            return positions.mean(axis=1)

        # Single-asset fallback
        return self._fx_carry_mr_position_series(data["close"])

    def generate_target_weights(self, data) -> Optional[pd.DataFrame]:
        """Per-asset target book implied by the FX carry+MR signal."""
        if isinstance(data, dict):
            return self._equal_weighted_portfolio_book(self._panel_positions(data))

        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                return None
            close_data = data["close"]

            positions = pd.DataFrame(
                0.0, index=close_data.index, columns=close_data.columns, dtype=float
            )
            for symbol in close_data.columns:
                positions[symbol] = self._fx_carry_mr_position_series(close_data[symbol])
            return self._equal_weighted_portfolio_book(positions)

        return None


# Strategy registry
STRATEGY_REGISTRY = {
    "sma_crossover": SMACrossoverStrategy,
    "ema_crossover": EMACrossoverStrategy,
    "macd": MACDStrategy,
    "bollinger_bands": BollingerBandsMeanReversion,
    "rsi_mean_reversion": RSIMeanReversion,
    "donchian_breakout": DonchianChannelBreakout,
    "cross_sectional_momentum": CrossSectionalMomentum,
    "cross_sectional_mean_reversion": CrossSectionalMeanReversion,
    "cross_sectional_low_volatility": CrossSectionalLowVolatility,
    "dual_momentum": DualMomentumStrategy,
    "time_series_momentum": TimeSeriesMomentumStrategy,
    "regime_conditioned_tsmom": RegimeConditionedTSMOMStrategy,
    "volatility_managed_momentum": VolatilityManagedMomentumStrategy,
    "zscore_mean_reversion": MeanReversionZScore,
    "multi_pair_zscore_mean_reversion": MultiPairZScoreMeanReversion,
    "volatility_targeting": VolatilityTargeting,
    "carry": CarryStrategy,
    "fx_carry_mean_reversion": FXCarryMeanReversionStrategy,
    "kelly_criterion": KellyCriterion,
}


def build_strategy(strategy_type: str, params_json: Optional[str] = None) -> StrategyBase:
    """Build a strategy instance from type and parameters.

    Args:
        strategy_type: Strategy identifier from registry
        params_json: JSON string of parameters

    Returns:
        Configured strategy instance
    """
    if strategy_type not in STRATEGY_REGISTRY:
        available = ", ".join(STRATEGY_REGISTRY.keys())
        raise ValueError(f"Unknown strategy: {strategy_type}. Available: {available}")

    params = {}
    if params_json:
        params = json.loads(params_json)

    config = StrategyConfig(
        name=strategy_type,
        parameters=params,
        description=f"{strategy_type} strategy"
    )

    strategy_class = STRATEGY_REGISTRY[strategy_type]
    return strategy_class(config)


def list_strategies() -> Dict[str, str]:
    """List available strategies with descriptions."""
    return {
        "sma_crossover": "Simple Moving Average Crossover (Trend Following)",
        "ema_crossover": "Exponential Moving Average Crossover (Trend Following)",
        "macd": "MACD (Moving Average Convergence Divergence)",
        "bollinger_bands": "Bollinger Bands Mean Reversion",
        "rsi_mean_reversion": "RSI Mean Reversion",
        "donchian_breakout": "Donchian Channel Breakout (Trend Following)",
        "cross_sectional_momentum": "Cross-Sectional Momentum (Multi-Asset Panel Data)",
        "cross_sectional_mean_reversion": "Cross-Sectional Mean Reversion (Relative-Strength Reversal, Multi-Asset Panel Data)",
        "cross_sectional_low_volatility": "Cross-Sectional Low-Volatility / Defensive (Multi-Asset Panel Data)",
        "dual_momentum": "Dual Momentum (Absolute + Relative, Multi-Asset Panel Data)",
        "time_series_momentum": "Time-Series Momentum (TSMOM, Absolute Momentum)",
        "regime_conditioned_tsmom": "Regime-Conditioned TSMOM (Multi-Asset Panel Data)",
        "zscore_mean_reversion": "Z-Score Mean Reversion (Pairs Style)",
        "multi_pair_zscore_mean_reversion": "Multi-Pair Z-Score Mean Reversion (N-Asset Panel)",
        "fx_carry_mean_reversion": "FX Carry with Mean-Reversion Filter (Multi-Asset Panel Data)",
    }


def get_strategy_defaults(strategy_type: str) -> Dict[str, Any]:
    """Get default parameters for a strategy."""
    defaults = {
        "sma_crossover": {"fast_period": 20, "slow_period": 50},
        "ema_crossover": {"fast_period": 12, "slow_period": 26},
        "macd": {"fast_period": 12, "slow_period": 26, "signal_period": 9},
        "bollinger_bands": {"period": 20, "std_dev": 2.0},
        "rsi_mean_reversion": {"period": 14, "oversold": 30, "overbought": 70, "neutral": 50},
        "donchian_breakout": {"period": 20, "exit_period": 10},
        "cross_sectional_momentum": {"lookback": 252, "top_quantile": 0.4, "bottom_quantile": 0.2},
        "cross_sectional_mean_reversion": {"lookback": 252, "long_quantile": 0.2, "short_quantile": 0.3},
        "cross_sectional_low_volatility": {"lookback": 252, "long_quantile": 0.2, "short_quantile": 0.35, "rebalance_freq": "M"},
        "dual_momentum": {"lookback": 252, "top_quantile": 0.2, "risk_free_rate": 0.0},
        "time_series_momentum": {"lookback": 252, "allow_short": False},
        "regime_conditioned_tsmom": {
            "default_params": {"lookback": 60, "allow_short": False},
            "regime_params": {
                "bull_high": {"lookback": 60, "allow_short": False},
                "bull_low": {"lookback": 60, "allow_short": False},
                "bear_high": {"lookback": 60, "allow_short": True},
                "bear_low": {"lookback": 60, "allow_short": True},
                "sideways_high": {"lookback": 1000, "allow_short": False},
                "sideways_low": {"lookback": 1000, "allow_short": False},
            },
            "regime_config": {
                "trend_ma_short": 50,
                "trend_ma_long": 200,
                "trend_threshold": 0.02,
                "vol_window": 63,
                "vol_quantile_high": 0.75,
                "vol_quantile_low": 0.25,
            }
        },
        "volatility_managed_momentum": {"lookback": 252, "vol_lookback": 20, "target_vol": 0.15, "allow_short": False},
        "zscore_mean_reversion": {"period": 20, "entry_z": 2.0, "exit_z": 0.5, "spread_method": "log_ratio", "hedge_ratio": 1.0, "hedge_lookback": 30},
        "multi_pair_zscore_mean_reversion": {"period": 20, "entry_z": 2.0, "exit_z": 0.5, "spread_method": "log_ratio", "hedge_ratio": 1.0, "hedge_lookback": 30},
        "fx_carry_mean_reversion": {
            "carry_lookback": 252,
            "zscore_lookback": 60,
            "zscore_entry": 1.0,
            "zscore_exit": 0.5,
            "risk_free_rate": 0.0,
            "allow_short": True,
            "position_sizing": "carry_weighted",
        },
    }
    return defaults.get(strategy_type, {})


if __name__ == "__main__":
    # Demo
    import tempfile

    dates = pd.date_range("2020-01-01", periods=200, freq="B")
    np.random.seed(42)
    returns = np.random.normal(0.0005, 0.015, 200)
    prices = 100 * np.exp(np.cumsum(returns))

    df = pd.DataFrame({
        "open": prices * np.random.uniform(0.995, 1.005, 200),
        "high": prices * np.random.uniform(1.005, 1.02, 200),
        "low": prices * np.random.uniform(0.98, 0.995, 200),
        "close": prices,
        "volume": np.random.randint(1000000, 10000000, 200)
    }, index=dates)

    print("Available strategies:")
    for k, v in list_strategies().items():
        print(f"  {k}: {v}")

    print("\nTesting SMA Crossover:")
    strategy = build_strategy("sma_crossover", '{"fast_period": 10, "slow_period": 30}')
    signals = strategy.generate_signals(df)
    print(f"Signal changes: {(signals.diff() != 0).sum()}")
    print(f"Long periods: {(signals == 1).sum()}")
    print(f"Flat periods: {(signals == 0).sum()}")