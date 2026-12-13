#!/usr/bin/env python3
"""
Shared utility functions for the quantitative backtesting toolkit.
"""

import math
import numpy as np
import pandas as pd
from typing import Any, Dict, List, Optional, Tuple

try:
    from scipy.cluster.hierarchy import dendrogram, linkage
    from scipy.spatial.distance import squareform
except ImportError:  # pragma: no cover - optional dependency
    dendrogram = linkage = squareform = None


# Panel pricing modes.
#
# ``net-exposure`` (the default) prices a panel as
# ``net_exposure x mean(asset returns)`` -- one scalar per period, the
# convention every published number in this skill was produced under.
# ``book`` prices the panel as the true book return ``sum_i w_i r_i`` of the
# per-asset weights the strategy exposes through
# ``StrategyBase.generate_target_weights``.
PANEL_PRICING_MODES = ("net-exposure", "book")
DEFAULT_PANEL_PRICING = "net-exposure"


# Market-impact aggregation conventions.
#
# "panel" (the default) charges the equal-weighted mean of the per-asset
# impact rates -- the convention every published number in this skill was
# produced under. "notional-weighted" charges the dollar-consistent
# aggregation of a linear impact model: the impact rate of each name applied
# to the notional traded in that name (``sum_i rate_i * notional_i /
# equity``). For books that trade ``1 / n`` of the equity in every name they
# touch the two agree (``panel == notional-weighted``); for a concentrated
# book the panel convention undercharges by up to a factor ``n`` while the
# notional-weighted reading stays correct. The default is unchanged so no
# published number moves.
IMPACT_AGGREGATION_MODES = ("panel", "notional-weighted")
DEFAULT_IMPACT_AGGREGATION = "panel"


# Market-impact model types.
#
# "linear" (the default): impact = (position_notional / ADV_notional) * coefficient
# "sqrt": impact = coefficient * sqrt(position_notional / ADV_notional)
# The square-root model is more empirically supported for large orders
# (Almgren-Chriss, Kyle, etc.) but the linear model is simpler and was the
# original implementation. The default is "linear" so no published number moves.
IMPACT_MODEL_TYPES = ("linear", "sqrt")
DEFAULT_IMPACT_MODEL = "linear"


# Execution warmup conventions.
#
# The two entry points warm up differently, on purpose:
#
#   * walk_forward / CPCV / out-of-sample / Monte Carlo
#     (WARMUP_CONVENTION_WALK_FORWARD): the lagged position series is
#     undefined on its first ``1 + latency`` bars and its first difference
#     is undefined on the bar after that. Those bars are not tradable, so
#     they are dropped from the reported return series.
#   * run_backtest (WARMUP_CONVENTION_RUN_BACKTEST): the lagged position is
#     zero-filled instead of being dropped, so the strategy opens its
#     position on the first executable bar and only the single bar whose
#     turnover is undefined is dropped.
#
# The two conventions therefore disagree by exactly one bar, which is
# intentional and pinned by the cross-path parity tests (see
# references/validation_methods.md, "The Warmup Bars of a Window").
#
# The convention and the number of bars it removes are recorded in every
# result artifact, so a consumer never has to infer them from the shape of
# the return series.
EXECUTION_WARMUP_BARS = 2
RUN_BACKTEST_WARMUP_BARS = 1
WARMUP_CONVENTION_WALK_FORWARD = "walk_forward_drop_undefined"
WARMUP_CONVENTION_RUN_BACKTEST = "run_backtest_open_first_executable"


def execution_warmup_metadata(convention: str, latency: int = 0) -> Dict[str, Any]:
    """Describe the execution warmup a run applied.

    Args:
        convention: One of :data:`WARMUP_CONVENTION_WALK_FORWARD` or
            :data:`WARMUP_CONVENTION_RUN_BACKTEST`.
        latency: The execution latency in bars (the position is delayed by
            ``1 + latency`` periods).

    Returns:
        A dict with two stable keys:

        ``warmup_convention``
            Which of the two entry-point conventions was applied.
        ``execution_warmup_bars``
            How many leading bars of the analysis window the convention
            makes non-tradable, counted *before* any strategy-indicator
            warmup (a moving average, for instance, removes bars of its
            own). The walk-forward convention removes ``latency + 2`` bars
            (the lagged position is undefined for ``1 + latency`` bars and
            the turnover on the next bar is undefined too);
            run_backtest removes 1 bar (the turnover on the first bar is
            undefined) and reports the pre-execution bars as flat.
    """
    latency = int(latency or 0)
    if convention == WARMUP_CONVENTION_WALK_FORWARD:
        warmup_bars = latency + EXECUTION_WARMUP_BARS
    elif convention == WARMUP_CONVENTION_RUN_BACKTEST:
        warmup_bars = RUN_BACKTEST_WARMUP_BARS
    else:
        raise ValueError(
            f"Unknown warmup convention {convention!r}; expected "
            f"{WARMUP_CONVENTION_WALK_FORWARD!r} or "
            f"{WARMUP_CONVENTION_RUN_BACKTEST!r}."
        )
    return {
        "warmup_convention": convention,
        "execution_warmup_bars": int(warmup_bars),
    }


def resolve_impact_aggregation(mode) -> str:
    """Normalize and validate a market-impact aggregation convention.

    Args:
        mode: ``"panel"``, ``"notional-weighted"``, or ``None`` (which means
            the default, ``"panel"``).

    Returns:
        The canonical convention string.

    Raises:
        ValueError: when the mode is not one of :data:`IMPACT_AGGREGATION_MODES`.
    """
    if mode is None:
        return DEFAULT_IMPACT_AGGREGATION
    normalized = str(mode).strip().lower()
    if normalized not in IMPACT_AGGREGATION_MODES:
        raise ValueError(
            f"Unknown impact aggregation convention: {mode!r}. "
            f"Use one of: {', '.join(IMPACT_AGGREGATION_MODES)}."
        )
    return normalized


def resolve_panel_pricing(mode) -> str:
    """Normalize and validate a panel pricing mode.

    Args:
        mode: ``"net-exposure"``, ``"book"``, or ``None`` (which means the
            default, ``"net-exposure"``).

    Returns:
        The canonical mode string.

    Raises:
        ValueError: when the mode is not one of :data:`PANEL_PRICING_MODES`.
    """
    if mode is None:
        return DEFAULT_PANEL_PRICING
    normalized = str(mode).strip().lower()
    if normalized not in PANEL_PRICING_MODES:
        raise ValueError(
            f"Unknown panel pricing mode: {mode!r}. "
            f"Use one of: {', '.join(PANEL_PRICING_MODES)}."
        )
    return normalized


def build_market_model(data):
    """Normalize market data into the single representation used by every
    backtest path (``run_backtest.py`` and ``walk_forward.py``).

    The two backtest entry points must price a panel identically, otherwise
    results from the single-backtest CLI and the walk-forward / CPCV /
    out-of-sample CLIs are not comparable. This function is the one place
    where that convention is defined.

    Panel convention (equal-weighted, rebalanced basket)
    ----------------------------------------------------
    A panel is modelled as an equal-weighted basket of its constituents:
    each asset carries ``1 / n_assets`` of the portfolio notional and the
    portfolio return is the **mean of the per-asset returns**
    (``close.pct_change().mean(axis=1)``).

    The alternative -- the return of the mean price series
    (``close.mean(axis=1).pct_change()``) -- is *not* used: it prices a
    price-weighted basket whose weights drift with the relative price moves
    of the constituents, which is a rebalancing rule the position model
    does not represent. The mean-of-returns convention is also the one the
    market-impact model assumes (see :func:`market_impact_cost`).

    Args:
        data: OHLCV data in one of three shapes.
            * ``pd.DataFrame`` with flat columns -- a single asset.
            * ``pd.DataFrame`` with MultiIndex columns -- a panel whose
              level 0 carries the field names and level 1 the symbols.
            * ``dict`` of ``{symbol: OHLCV DataFrame}`` -- a panel; the
              frames are aligned on the intersection of their date indexes.

    Returns:
        dict with the keys:
            ``raw_returns``: ``pd.Series`` of market returns per period.
            ``close``: ``pd.Series`` (single asset) or ``pd.DataFrame``
                with one column per asset (panel).
            ``volume``: same shape as ``close``, or ``None`` when volume is
                unavailable. For a dict panel the volume frame is only
                built when *every* constituent carries a volume column, so
                the impact model never mixes a per-asset ADV with a
                portfolio-level notional.
            ``price``: ``pd.Series`` -- a representative price series for
                trade ledgers (the close for a single asset, the
                equal-weighted mean of the per-asset closes for a panel).
            ``is_panel``: ``bool``.
    """
    if isinstance(data, dict):
        common_index = None
        for df in data.values():
            if common_index is None:
                common_index = df.index
            else:
                common_index = common_index.intersection(df.index)
        common_index = common_index.sort_values()
        close_list = []
        volume_list = []
        for df in data.values():
            aligned = df.reindex(common_index)
            close_list.append(aligned["close"])
            if "volume" in aligned.columns:
                volume_list.append(aligned["volume"])
        asset_keys = list(data.keys())
        close = pd.concat(close_list, axis=1)
        # The concatenated frames carry duplicate "close" labels; rename
        # them to the asset keys so per-asset arithmetic (and the
        # MultiIndex capacity frame built from them) stays well defined.
        close.columns = asset_keys
        raw_returns = close.pct_change().mean(axis=1)
        volume = None
        if len(volume_list) == len(asset_keys):
            volume = pd.concat(volume_list, axis=1)
            volume.columns = asset_keys
        is_panel = True
    elif isinstance(data.columns, pd.MultiIndex):
        close = data["close"]
        raw_returns = close.pct_change().mean(axis=1)
        volume = (
            data["volume"]
            if "volume" in data.columns.get_level_values(0)
            else None
        )
        is_panel = True
    else:
        close = data["close"]
        raw_returns = close.pct_change()
        volume = data["volume"] if "volume" in data.columns else None
        is_panel = False

    price = close.mean(axis=1) if is_panel else close

    return {
        "raw_returns": raw_returns,
        "close": close,
        "volume": volume,
        "price": price,
        "is_panel": is_panel,
    }


def market_impact_cost(
    position_changes,
    raw_returns,
    close,
    volume,
    is_panel,
    impact_coefficient,
    adv_window=20,
    initial_capital=100000.0,
    impact_aggregation=DEFAULT_IMPACT_AGGREGATION,
    impact_model=DEFAULT_IMPACT_MODEL,
    regimes=None,
    regime_impact_coefficients=None,
):
    """Per-period market-impact cost, expressed as a fraction of the
    portfolio notional traded.

    The model can be linear or square-root::

        Linear (default): impact = (position_notional / ADV_notional) * impact_coefficient
        Square-root:     impact = impact_coefficient * sqrt(position_notional / ADV_notional)

    with ``ADV_notional = rolling_mean(volume) * close`` and
    ``position_notional = |position_change| * equity``, the equity being
    approximated by ``initial_capital * cumprod(1 + raw_returns)``.

    The square-root model is more empirically supported for large orders
    (Almgren-Chriss, Kyle, etc.) but the linear model is simpler and was the
    original implementation. The default is "linear" so no published number moves.

    Regime-aware impact
    -------------------
    When ``regimes`` (a pd.Series of regime labels aligned with
    ``position_changes``) and ``regime_impact_coefficients`` (a dict mapping
    regime name to impact coefficient) are provided, the model uses the
    regime-specific coefficient for each period. Regimes not in the dict
    fall back to the base ``impact_coefficient``. This captures the
    empirical fact that market impact varies across market regimes (e.g.,
    higher impact in high-volatility/bear regimes due to lower liquidity).

    Panel convention
    ----------------
    A panel is an equal-weighted basket: a position change of ``|d|``
    trades ``|d| * equity / n_assets`` in each constituent, every
    constituent is measured against **its own** ADV, and the portfolio
    impact cost is the equal-weighted mean of the per-asset impacts.

    This matters: charging the whole portfolio notional against a single
    (or aggregated pseudo-asset) ADV overstates the impact by roughly
    ``n_assets``, and -- because the resulting cost is a DataFrame rather
    than a Series -- silently empties the return series of a MultiIndex
    panel (every panel run with impact enabled then reports "no signal").

    Args:
        position_changes: ``pd.Series`` of ``|position_change|`` per period.
        raw_returns: ``pd.Series`` of market returns per period (the market
            model the portfolio is marked against).
        close: close prices -- ``pd.Series`` (single asset) or ``pd.DataFrame``
            with one column per asset (panel).
        volume: volumes, same shape as ``close``, or ``None``.
    is_panel: whether ``close``/``volume`` are per-asset frames.
    impact_coefficient: impact coefficient; ``0`` disables impact.
        Used as the default/fallback when regime-specific coefficients
        are not provided or for regimes not in ``regime_impact_coefficients``.
    adv_window: rolling window (in periods) for the ADV.
    initial_capital: starting portfolio value used to scale notional.
    impact_aggregation: ``"panel"`` (the default) charges the equal-weighted
        mean of the per-asset impact rates; ``"notional-weighted"`` charges
        the dollar-consistent aggregation ``sum_i rate_i * notional_i /
        equity`` (the impact rate of each name applied to the notional
        traded in that name). Default ``"panel"`` keeps every published
        number unchanged.
    impact_model: ``"linear"`` (default) or ``"sqrt"``. The square-root model
        computes impact as ``coefficient * sqrt(participation_rate)`` instead
        of ``coefficient * participation_rate``.
    regimes: Optional ``pd.Series`` of regime labels (e.g., 'bull_high_vol',
        'bear_low_vol') aligned with ``position_changes`` index. When
        provided along with ``regime_impact_coefficients``, enables
        regime-aware impact modeling.
    regime_impact_coefficients: Optional dict mapping regime name to impact
        coefficient. Used with ``regimes`` to apply regime-specific impact.

 Returns:
    ``pd.Series`` of impact cost per period, or ``None`` when impact is
    disabled (no volume, or a zero coefficient).
    """
    if impact_coefficient <= 0 or volume is None:
        return None

    if impact_model not in IMPACT_MODEL_TYPES:
        raise ValueError(f"impact_model must be one of {IMPACT_MODEL_TYPES}, got {impact_model}")

    # Average Daily Volume in shares (rolling)
    adv_shares = volume.rolling(window=adv_window, min_periods=1).mean()
    # Average Daily Volume in notional (shares * price)
    adv_notional = adv_shares * close
    # Equity value of the position at risk, scaled by initial_capital so
    # that a 100% position change on a $100k account is ~$100k notional.
    equity = initial_capital * (1 + raw_returns).cumprod()
    position_notional = position_changes * equity

    # Resolve per-period impact coefficients
    use_regime_aware = (
        regimes is not None
        and regime_impact_coefficients is not None
        and len(regime_impact_coefficients) > 0
    )
    if use_regime_aware:
        # Align regimes to position_changes index
        regimes_aligned = regimes.reindex(position_changes.index)
        # Create per-period impact coefficient series
        period_impact_coeff = regimes_aligned.map(regime_impact_coefficients)
        # Fall back to base impact_coefficient for unknown regimes
        period_impact_coeff = period_impact_coeff.fillna(impact_coefficient)
    else:
        period_impact_coeff = None

    if is_panel:
        n_assets = max(close.shape[1], 1)
        per_asset_notional = position_notional / n_assets
        # `adv_denominator.rdiv(traded, axis=0)` computes traded_notional /
        # ADV for every (row, asset) pair (a plain Series/DataFrame
        # division would align the Series to the columns instead). A zero
        # traded notional means "no trade", so the impact is zero rather
        # than infinite; a zero ADV is treated as missing.
        traded = per_asset_notional.replace(0, np.nan)
        adv_denominator = adv_notional.replace(0, np.nan)
        if use_regime_aware:
            # Apply per-period regime-specific coefficient
            # rate = (traded / adv_denominator) * period_impact_coeff (broadcasted across columns)
            participation = adv_denominator.rdiv(traded, axis=0)
        else:
            participation = adv_denominator.rdiv(traded, axis=0)
        participation = participation.fillna(0)
        if impact_model == "sqrt":
            rate = np.sqrt(participation)
            if use_regime_aware:
                rate = rate.mul(period_impact_coeff, axis=0)
            else:
                rate = rate * impact_coefficient
        else:
            if use_regime_aware:
                rate = participation.mul(period_impact_coeff, axis=0)
            else:
                rate = participation * impact_coefficient
        if impact_aggregation == "notional-weighted":
            # Dollar-consistent: the impact rate of each name applied to the
            # notional traded in that name, summed and divided by equity.
            # Every constituent carries the same notional here
            # (position_notional / n_assets), so this reduces to
            # position_notional / equity * mean(rate) = |d| * mean(rate).
            # `per_asset_notional` is a date-indexed Series, so it must be
            # broadcast across the columns with axis=0; a plain `rate *
            # per_asset_notional` would align the Series to the *columns* and
            # silently produce all-NaN (zero impact).
            market_impact = rate.mul(per_asset_notional, axis=0).sum(axis=1) / equity
        else:
            # Panel convention: the equal-weighted mean of the per-asset
            # impact rates (the convention every published number was
            # produced under).
            market_impact = rate.mean(axis=1)
    else:
        # Market impact as fraction of notional traded
        participation = position_notional / adv_notional.replace(0, np.nan)
        participation = participation.fillna(0)
        if impact_model == "sqrt":
            rate = np.sqrt(participation)
            if use_regime_aware:
                rate = rate * period_impact_coeff
            else:
                rate = rate * impact_coefficient
        else:
            if use_regime_aware:
                rate = participation * period_impact_coeff
            else:
                rate = participation * impact_coefficient
        if impact_aggregation == "notional-weighted":
            # Cost as a fraction of equity: the price concession rate times
            # the fraction of equity traded (|d|).
            market_impact = rate * position_changes
        else:
            # Panel convention: the price concession rate itself.
            market_impact = rate
    return market_impact


def strategy_target_weights(strategy, data):
    """Per-asset target book of a strategy, or ``None`` when it has none.

    The accessor is optional by design: ``StrategyBase.generate_target_weights``
    returns ``None`` by default, so every strategy that does not model an
    explicit book keeps its current behaviour (and single-asset runs never
    produce a book).

    Args:
        strategy: a strategy instance.
        data: the same market data the strategy's signals were generated from.

    Returns:
        A ``pd.DataFrame`` of portfolio weights (rows = dates, columns =
        symbols) or ``None``.
    """
    getter = getattr(strategy, "generate_target_weights", None)
    if getter is None:
        return None
    weights = getter(data)
    if weights is None or not isinstance(weights, pd.DataFrame) or weights.empty:
        return None
    return weights


def held_book_weights(
    weights,
    market,
    lag: int = 1,
    fill_rate: float = 1.0,
    warmup: str = "zero",
):
    """The per-asset book actually held on each bar of the market model.

    The target book is lagged by the execution convention (``lag = 1 +
    latency`` periods) and scaled by the fill rate -- exactly the convention
    the framework's position series uses -- so the book and the positions are
    measured on the same bars.

    Args:
        weights: per-asset target weights (rows = dates, columns = symbols)
            as returned by :func:`strategy_target_weights`, or ``None``.
        market: the market model returned by :func:`build_market_model`.
        lag: execution lag in periods (1 + latency).
        fill_rate: fraction of each targeted change that is filled.
        warmup: how the bars before the first executable one are represented.

            * ``"zero"`` (default): a flat book (weight 0). The book is
              *defined* but empty, so its return contribution is 0 and its
              turnover is 0.
            * ``"nan"``: the book is *undefined* before the first executable
              bar, mirroring a position series that is NaN there. The
              difference is observable in the cost model: with a NaN warmup
              the first book change is not charged and the bar it happens on
              is dropped from the return series, which is exactly what the
              framework's net-exposure path does with a NaN position series.

    Returns:
        A ``pd.DataFrame`` of held weights on the market model's index and
        columns, or ``None`` when there is no usable book (no weights, a
        single-asset path, or a book over a different universe).
    """
    if weights is None or not isinstance(weights, pd.DataFrame) or weights.empty:
        return None
    close = market.get("close")
    if not isinstance(close, pd.DataFrame) or close.shape[1] == 0:
        return None
    # The strategy's book and the market model must describe the same
    # universe; otherwise the book would silently measure as flat.
    if not set(weights.columns).intersection(set(close.columns)):
        return None
    target = weights.reindex(columns=close.columns).reindex(close.index).fillna(0.0)
    held = target.shift(lag) * fill_rate
    if warmup == "nan":
        return held
    if warmup != "zero":
        raise ValueError(
            f"Unknown book warmup convention: {warmup!r}. "
            "Use one of: 'zero', 'nan'."
        )
    return held.fillna(0.0)


def book_gross_turnover(held_book):
    """Per-period gross turnover of a book: ``sum_i |dw_i|``.

    The book's turnover is the total notional weight that changes hands in a
    period, summed over the assets. It is the quantity a transaction-cost
    model must charge: the net-exposure convention can only see
    ``|d sum_i w_i|``, which is zero for a book that rotates in place (a
    market-neutral book in particular).

    ``min_count=1`` keeps a row whose per-asset changes are all undefined
    (the warmup bars of a NaN-warmup book) as ``NaN`` instead of collapsing
    it to 0, so the book cost basis can drop exactly the same bars the
    net-exposure path drops.

    Args:
        held: held per-asset weights (rows = dates, columns = symbols).

    Returns:
        A ``pd.Series`` of gross turnover per period.
    """
    return held_book.diff().abs().sum(axis=1, min_count=1)


def regime_cost_multiplier_series(
    regimes: Optional[pd.Series],
    regime_cost_multipliers: Optional[Dict[str, float]] = None,
    index: Optional[pd.Index] = None,
    default: float = 1.0,
) -> Optional[pd.Series]:
    """Per-period commission/slippage multiplier from regime labels.

    Transaction costs (commission + slippage) are empirically larger in
    stressed/illiquid regimes: spreads widen and fills take longer when
    volatility is high or the market is falling. This helper turns a mapping
    of regime label -> multiplier into a per-period Series aligned to the
    cost series, so the same regime labels already used for regime-aware
    *market impact* can also scale commission and slippage.

    The multiplier is applied to ``position_changes * (commission +
    slippage)`` (net-exposure path) and to the book's gross-turnover
    transaction cost (book path) -- i.e. to the per-trade cost, not to the
    rate itself. A multiplier of 1.0 is a no-op, so the default leaves every
    published number unchanged.

    Point-in-time: the caller supplies ``regimes`` (a series of labels
    already aligned to the cost index, e.g. from
    ``detect_combined_regime``'s causal detector). This function does not
    detect regimes itself and never looks at future bars; mutating future
    prices leaves every already-computed multiplier unchanged.

    Args:
        regimes: ``pd.Series`` of regime labels aligned to the cost index,
            or ``None``.
        regime_cost_multipliers: Optional dict mapping regime label (e.g.
            ``'bull_high_vol'``) to a positive float multiplier. Regimes not
            in the dict receive ``default``. ``None`` or empty -> every
            period is ``default``.
        index: the index the returned Series is aligned to. Defaults to
            ``regimes.index`` when ``regimes`` is provided.
        default: multiplier applied to unmapped regimes and to every period
            when ``regime_cost_multipliers`` is empty/None. Must be finite
            and non-negative.

    Returns:
        ``pd.Series`` of per-period multipliers, or ``None`` when there is
        nothing to apply (no regimes and no index to align to). The default
        case (``None`` multipliers) returns ``None`` so callers can skip the
        multiplication entirely and keep the common path bit-identical.

    Raises:
        ValueError: on a non-finite or negative multiplier, or on a regime
            label that is missing from the mapping when ``default`` would
            leave it at ``None``.
    """
    if regime_cost_multipliers is None or len(regime_cost_multipliers) == 0:
        return None
    for label, mult in regime_cost_multipliers.items():
        if not np.isfinite(mult) or mult < 0:
            raise ValueError(
                f"regime cost multiplier for {label!r} must be finite and "
                f"non-negative, got {mult}"
            )
    if not np.isfinite(default) or default < 0:
        raise ValueError(
            f"default regime cost multiplier must be finite and "
            f"non-negative, got {default}"
        )

    if regimes is None or not isinstance(regimes, pd.Series) or regimes.empty:
        # Nothing to map: every period is the default. Returning None keeps
        # the common path bit-identical; callers that want an explicit
        # all-default series can pass a real regime series.
        return None

    target_index = index if index is not None else regimes.index
    aligned = regimes.reindex(target_index)
    multiplier = aligned.map(regime_cost_multipliers)
    unmapped = multiplier.isna()
    if unmapped.any():
        # Fall back to the default for labels absent from the mapping, and
        # raise if the default itself would be a no-op that silently drops
        # the regime (default == 1.0 is a legitimate "leave this regime
        # alone" choice, so it is allowed).
        multiplier = multiplier.fillna(default)
    multiplier = multiplier.astype(float)
    multiplier.name = "regime_cost_multiplier"
    return multiplier


def regime_participation_rate_series(
    regimes: Optional[pd.Series],
    regime_participation_rates: Optional[Dict[str, float]] = None,
    index: Optional[pd.Index] = None,
    default: Optional[float] = None,
) -> Optional[pd.Series]:
    """Per-period participation-cap rate from regime labels.

    A participation cap bounds the notional traded in one period as a
    fraction of ADV (the flat ``max_participation_rate`` convention in
    ``walk_forward.estimate_capacity``). This helper turns a mapping of
    regime label -> cap rate into a per-period Series so the cap can vary
    by regime: a desk may accept 10% of ADV in a calm regime but only 2%
    in a stressed one. Unlike ``regime_cost_multiplier_series`` (which
    scales a cost price) and ``regime_impact_coefficients`` (which scale
    the impact coefficient), this scales a tradable *quantity*.

    Point-in-time: the caller supplies ``regimes`` (already aligned to the
    target index, e.g. from the causal ``detect_combined_regime``). This
    function does not detect regimes itself and never looks ahead.

    Args:
        regimes: ``pd.Series`` of regime labels aligned to ``index``, or
            ``None``.
        regime_participation_rates: Optional dict mapping regime label
            (e.g. ``'bear_high'``) to a positive participation-cap rate
            as a fraction of ADV. ``None`` or empty -> ``None`` returned,
            so callers keep the flat/no-cap path bit-identical.
        index: Index the returned Series is aligned to. Defaults to
            ``regimes.index``.
        default: Cap rate for unmapped regime labels (typically the flat
            ``max_participation_rate``). ``None`` leaves unmapped periods
            as NaN, meaning "no cap that period". When given, must be
            finite and positive.

    Returns:
        ``pd.Series`` of per-period cap rates named
        ``regime_participation_rate``, or ``None`` when there is nothing
        to apply (no mapping, or no regime series to map from).

    Raises:
        ValueError: on a non-finite or non-positive mapped rate, or on a
            non-finite or non-positive ``default``.
    """
    if regime_participation_rates is None or len(regime_participation_rates) == 0:
        return None
    for label, rate in regime_participation_rates.items():
        if not np.isfinite(rate) or rate <= 0:
            raise ValueError(
                f"regime participation rate for {label!r} must be positive "
                f"and finite, got {rate}"
            )
    if default is not None and (not np.isfinite(default) or default <= 0):
        raise ValueError(
            f"default regime participation rate must be positive and "
            f"finite, got {default}"
        )

    if regimes is None or not isinstance(regimes, pd.Series) or regimes.empty:
        return None

    target_index = index if index is not None else regimes.index
    aligned = regimes.reindex(target_index)
    rate_series = aligned.map(regime_participation_rates)
    if default is not None:
        rate_series = rate_series.fillna(float(default))
    rate_series = rate_series.astype(float)
    rate_series.name = "regime_participation_rate"
    return rate_series


def book_cost_components(
    held_book,
    commission: float = 0.0,
    slippage: float = 0.0,
    borrow_cost: float = 0.0,
    funding_cost: float = 0.0,
    ann_factor: int = 252,
    regime_cost_multipliers: Optional[Dict[str, float]] = None,
    regimes: Optional[pd.Series] = None,
):
    """The transaction, borrow and funding costs of a per-asset book.

    This is the book-mode counterpart of the net-exposure cost model: every
    term is charged on the *book* rather than on the scalar net exposure.

    ==================  ==================================================
    term                basis
    ==================  ==================================================
    transaction         gross turnover ``sum_i |dw_i|``
    borrow              short legs ``sum_i max(-w_i, 0)``
    funding             gross exposure ``sum_i |w_i|`` above 1x
    ==================  ==================================================

    The fill rate is already inside ``held`` (the book is scaled by it), so
    every term scales with the fill rate exactly like the net-exposure cost
    model does.

    Args:
        held: held per-asset weights (rows = dates, columns = symbols).
        commission: commission rate per trade (as a decimal).
        slippage: slippage rate per trade (as a decimal).
        borrow_cost: annual borrow cost rate for short legs (as a decimal).
        funding_cost: annual funding cost rate for leverage (as a decimal).
        ann_factor: periods per year, used to convert the annual rates to
            per-period rates.
        regime_cost_multipliers: Optional dict mapping regime label (e.g.
            ``'bull_high_vol'``) to a positive float multiplier applied to the
            per-trade commission + slippage cost in that regime. Regimes not
            in the dict receive the default (1.0). ``None`` (the default) is a
            no-op: every published number is unchanged.
        regimes: Optional ``pd.Series`` of regime labels aligned to
            ``held_book``'s index. Required for ``regime_cost_multipliers``
            to have an effect; ignored when ``regime_cost_multipliers`` is
            empty/None.

    Returns:
        A dict of ``pd.Series`` with the keys ``turnover``, ``transaction``,
        ``short_exposure``, ``gross_exposure``, ``borrow``, ``funding`` and
        ``total``, or ``None`` when there is no usable book.
    """
    if held_book is None or not isinstance(held_book, pd.DataFrame) or held_book.empty:
        return None
    # If the book has no usable (non-NaN) positions at all, treat as no usable book
    try:
        if held_book.notna().sum().sum() == 0:
            return None
    except Exception:
        pass

    turnover = book_gross_turnover(held_book)
    # Regime-conditional commission/slippage multiplier. The multiplier is
    # applied to the per-trade cost (turnover * (commission + slippage)), so
    # it scales the cost the book actually pays in each regime rather than
    # the rate. Point-in-time: `regimes` is supplied by the caller from a
    # causal detector; this function never looks at future bars.
    cost_mult = regime_cost_multiplier_series(
        regimes, regime_cost_multipliers, index=turnover.index,
    )
    rate = commission + slippage
    if cost_mult is not None:
        rate = rate * cost_mult
    transaction = turnover * rate
    # Short legs: the absolute short exposure of the book, summed over the
    # assets. A market-neutral book has a flat *net* exposure but a real
    # short leg, which the net-exposure cost model cannot see.
    short_exposure = held_book.clip(upper=0).abs().sum(axis=1, min_count=1)
    gross_exposure = held_book.abs().sum(axis=1, min_count=1)

    borrow = short_exposure * (borrow_cost / ann_factor)
    # Funding is charged on the leverage used beyond 100% of equity, where
    # the leverage of a book is its gross exposure.
    leverage_excess = (gross_exposure - 1.0).clip(lower=0)
    funding = leverage_excess * (funding_cost / ann_factor)

    return {
        "turnover": turnover,
        "transaction": transaction,
        "short_exposure": short_exposure,
        "gross_exposure": gross_exposure,
        "borrow": borrow,
        "funding": funding,
        "total": transaction + borrow + funding,
    }


def book_market_impact_cost(
    held_book,
    raw_returns,
    close,
    volume,
    impact_coefficient,
    adv_window=20,
    initial_capital=100000.0,
    impact_aggregation=DEFAULT_IMPACT_AGGREGATION,
    impact_model=DEFAULT_IMPACT_MODEL,
    regimes=None,
    regime_impact_coefficients=None,
):
    """Per-period market-impact cost of trading a per-asset book.

    The model can be linear or square-root and per asset::

        Linear (default): impact_i = (traded_notional_i / ADV_notional_i) * impact_coefficient
        Square-root:     impact_i = impact_coefficient * sqrt(traded_notional_i / ADV_notional_i)

    with ``traded_notional_i = |dw_i| * equity`` (the weight change of that
    asset times the portfolio equity) and ``ADV_notional_i = rolling_mean(
    volume_i) * close_i``. The portfolio cost is the **equal-weighted mean
    of the per-asset impacts**, the same panel convention the net-exposure
    impact model uses, so the two pricing modes stay on the same scale.

    The square-root model is more empirically supported for large orders
    (Almgren-Chriss, Kyle, etc.) but the linear model is simpler and was the
    original implementation. The default is "linear" so no published number moves.

    Regime-aware impact
    -------------------
    When ``regimes`` (a pd.Series of regime labels aligned with
    ``held_book`` index) and ``regime_impact_coefficients`` (a dict mapping
    regime name to impact coefficient) are provided, the model uses the
    regime-specific coefficient for each period. Regimes not in the dict
    fall back to the base ``impact_coefficient``. This captures the
    empirical fact that market impact varies across market regimes (e.g.,
    higher impact in high-volatility/bear regimes due to lower liquidity).

    Two properties follow from the model and are asserted by the test suite:

    * the cost scales with the fill rate (the fill rate is inside ``held``);
    * every asset is measured against **its own** ADV, so a book that
      concentrates in an illiquid name pays for it.

    The mean-over-assets convention is a simplification: a period in which
    only ``k`` of ``n`` names trade is charged the mean over ``n`` names, so
    the drag is diluted relative to the participation actually consumed. The
    convention is kept identical to the net-exposure path (where every
    constituent always trades ``1 / n`` of the notional) so that the two
    modes remain comparable.

    Args:
        held: held per-asset weights (rows = dates, columns = symbols).
        raw_returns: ``pd.Series`` of market returns per period.
        close: close prices -- ``pd.DataFrame`` with one column per asset.
        volume: volumes, same shape as ``close``, or ``None``.
        impact_coefficient: impact coefficient; ``0`` disables impact.
            Used as the default/fallback when regime-specific coefficients
            are not provided or for regimes not in ``regime_impact_coefficients``.
        adv_window: rolling window (in periods) for the ADV.
        initial_capital: starting portfolio value used to scale notional.
        impact_aggregation: ``"panel"`` (the default) charges the equal-weighted
            mean of the per-asset impact rates; ``"notional-weighted"``
            charges the dollar-consistent aggregation ``sum_i rate_i *
            |dw_i|`` (the impact rate of each name applied to the weight
            change of that name). Default ``"panel"`` keeps every published
            number unchanged.
        impact_model: ``"linear"`` (default) or ``"sqrt"``. The square-root model
            computes impact as ``coefficient * sqrt(participation_rate)`` instead
            of ``coefficient * participation_rate``.
        regimes: Optional ``pd.Series`` of regime labels (e.g., 'bull_high_vol',
            'bear_low_vol') aligned with ``held_book`` index. When
            provided along with ``regime_impact_coefficients``, enables
            regime-aware impact modeling.
        regime_impact_coefficients: Optional dict mapping regime name to impact
            coefficient. Used with ``regimes`` to apply regime-specific impact.

    Returns:
        A ``pd.Series`` of impact cost per period, or ``None`` when impact is
        disabled (no volume, or a zero coefficient).
    """
    if impact_coefficient <= 0 or volume is None:
        return None
    if held_book is None or not isinstance(held_book, pd.DataFrame) or held_book.empty:
        return None

    if impact_model not in IMPACT_MODEL_TYPES:
        raise ValueError(f"impact_model must be one of {IMPACT_MODEL_TYPES}, got {impact_model}")

    # Average Daily Volume in shares (rolling), then in notional.
    adv_shares = volume.rolling(window=adv_window, min_periods=1).mean()
    adv_notional = adv_shares * close
    # Equity value of the portfolio, scaled by initial_capital so that a
    # 100% weight change on a $100k account is ~$100k notional. Same
    # approximation as the net-exposure impact model.
    equity = initial_capital * (1 + raw_returns).cumprod()

    # The notional traded per asset: the absolute weight change times equity.
    traded_weight = held_book.diff().abs()
    traded_notional = traded_weight.mul(equity, axis=0)

    # A zero traded notional means "no trade", so the impact is zero rather
    # than infinite; a zero ADV is treated as missing.
    traded = traded_notional.replace(0, np.nan)
    adv_denominator = adv_notional.replace(0, np.nan)

    # Resolve per-period impact coefficients
    use_regime_aware = (
        regimes is not None
        and regime_impact_coefficients is not None
        and len(regime_impact_coefficients) > 0
    )
    if use_regime_aware:
        # Align regimes to held_book index
        regimes_aligned = regimes.reindex(held_book.index)
        # Create per-period impact coefficient series
        period_impact_coeff = regimes_aligned.map(regime_impact_coefficients)
        # Fall back to base impact_coefficient for unknown regimes
        period_impact_coeff = period_impact_coeff.fillna(impact_coefficient)
        participation = adv_denominator.rdiv(traded, axis=0)
    else:
        participation = adv_denominator.rdiv(traded, axis=0)
    participation = participation.fillna(0)
    if impact_model == "sqrt":
        rate = np.sqrt(participation)
        if use_regime_aware:
            rate = rate.mul(period_impact_coeff, axis=0)
        else:
            rate = rate * impact_coefficient
    else:
        if use_regime_aware:
            rate = participation.mul(period_impact_coeff, axis=0)
        else:
            rate = participation * impact_coefficient
    if impact_aggregation == "notional-weighted":
        # Dollar-consistent: the impact rate of each name applied to the
        # weight change of that name, summed over the panel
        # (sum_i rate_i * |dw_i| = cost as a fraction of equity).
        market_impact = (rate * traded_weight).sum(axis=1)
    else:
        # Panel convention: the equal-weighted mean of the per-asset
        # impact rates (the convention every published number was
        # produced under).
        market_impact = rate.mean(axis=1)
    return market_impact


def impact_participation_dilution(
    held_book,
    raw_returns,
    close,
    volume,
    impact_coefficient,
    adv_window=20,
    initial_capital=100000.0,
    index=None,
    impact_model=DEFAULT_IMPACT_MODEL,
):
    """Measure the participation dilution of the panel impact model.

    The panel impact model charges the **equal-weighted mean over all `n`
    panel names** of the per-asset impacts. A name that did not trade has an
    impact of zero, so a period in which only `k` of `n` names trade is
    charged `1 / n` of the participation its traded names consumed. This
    function measures that dilution instead of leaving it implicit.

    For the linear model (default), three aggregations of the same per-asset
    impact model are reported, all as a fraction of the portfolio equity per
    period:

    ``panel``
        the equal-weighted mean over all `n` names -- the convention the
        engine charges in ``book`` mode. A name that did not trade
        contributes zero. Identical to :func:`book_market_impact_cost`.
    ``traded_only``
        the equal-weighted mean over the `k` names that actually traded
        (names whose ADV cannot be estimated are skipped). This is the
        participation the traded names consumed, and the conservative
        reading of the same per-asset model.
    ``notional_weighted``
        the dollar-consistent aggregation of a linear impact model: the
        impact *rate* of each name applied to the notional traded in that
        name, summed and divided by the equity
        (``sum_i rate_i * notional_i / equity``). It charges the price
        concession on the notional that was actually traded instead of on
        the whole equity.

    For the square-root model, the rate computation uses sqrt(participation)
    instead of participation, and the "notional_weighted" aggregation is
    computed as the sum of rate_i * notional_i / equity (which is the natural
    extension for the square-root rate).

    Two exact relationships (asserted by the test suite) make the
    measurement auditable for the linear model:

    * ``panel == (k / n) * traded_only`` -- the dilution factor is exactly
      the fraction of names that traded (when every traded name has an
      estimable ADV);
    * ``notional_weighted == f * traded_only`` when the traded names trade
      equal notionals, where ``f`` is the traded notional as a fraction of
      the equity. In general it is ``f`` times the *notional-weighted* mean
      rate, which is the quantity a linear impact model actually implies.

    This is a **measurement only**: it changes no charged cost, return,
    capacity or Sharpe number.

    Args:
        held_book: the per-asset book actually held (rows = dates, columns =
            symbols), as returned by :func:`held_book_weights`.
        raw_returns: ``pd.Series`` of market returns per period.
        close: close prices -- ``pd.DataFrame`` with one column per asset.
        volume: volumes, same shape as ``close``, or ``None``.
        impact_coefficient: impact coefficient; ``0`` disables impact.
        adv_window: rolling window (in periods) for the ADV.
        initial_capital: starting portfolio value used to scale notional.
        index: when given, the measurement is restricted to this index (the
            window the caller reports on).
        impact_model: ``"linear"`` (default) or ``"sqrt"``. The square-root model
            computes impact as ``coefficient * sqrt(participation_rate)`` instead
            of ``coefficient * participation_rate``.

    Returns:
        A dict of per-period ``pd.Series`` with the keys ``panel``,
        ``traded_only``, ``notional_weighted``, ``n_traded``,
        ``participation_ratio``, ``traded_fraction`` and ``dilution``
        (``panel - traded_only``), or ``None`` when impact is disabled or
        there is no usable book.
    """
    if impact_coefficient is None or impact_coefficient <= 0 or volume is None:
        return None
    if held_book is None or not isinstance(held_book, pd.DataFrame) or held_book.empty:
        return None
    if not isinstance(close, pd.DataFrame) or close.shape[1] == 0:
        return None

    if impact_model not in IMPACT_MODEL_TYPES:
        raise ValueError(f"impact_model must be one of {IMPACT_MODEL_TYPES}, got {impact_model}")

    n_assets = close.shape[1]
    # The book is measured in the market's universe: a weight on an asset
    # outside the panel has no ADV and therefore no impact.
    book = held_book.reindex(index=close.index, columns=close.columns)
    close = close.reindex(columns=close.columns)
    volume = volume.reindex(columns=close.columns)

    # Average Daily Volume in notional (rolling), the same ADV the charged
    # impact model uses.
    adv_notional = volume.rolling(window=adv_window, min_periods=1).mean() * close
    # Equity of the portfolio, the same approximation the charged model uses.
    equity = initial_capital * (1 + raw_returns).cumprod()

    # The notional traded per asset and the per-asset impact rate
    # (participation in that asset's own ADV).
    traded_notional = book.diff().abs().mul(equity, axis=0)
    traded = traded_notional.replace(0, np.nan)
    adv_denominator = adv_notional.replace(0, np.nan)
    participation = adv_denominator.rdiv(traded, axis=0)
    participation = participation.fillna(0)
    if impact_model == "sqrt":
        rate = np.sqrt(participation) * impact_coefficient
    else:
        rate = participation * impact_coefficient

    # The charged convention: the equal-weighted mean over the whole panel.
    panel = rate.fillna(0).mean(axis=1)

    # The names that actually traded in the period.
    traded_mask = traded_notional.notna() & (traded_notional != 0)
    traded_only = rate.where(traded_mask).mean(axis=1, skipna=True).fillna(0.0)

    # The dollar-consistent aggregation: the impact rate of each name
    # applied to the notional traded in that name.
    notional = traded_notional.fillna(0.0)
    equity_safe = equity.replace(0, np.nan)
    notional_weighted = (rate.fillna(0.0) * notional).sum(axis=1) / equity_safe

    n_traded = traded_mask.sum(axis=1)
    measurement = {
        "panel": panel,
        "traded_only": traded_only,
        "notional_weighted": notional_weighted,
        "n_traded": n_traded,
        "participation_ratio": n_traded / float(n_assets),
        "traded_fraction": notional.sum(axis=1) / equity_safe,
        "dilution": panel - traded_only,
    }
    if index is not None:
        measurement = {k: v.reindex(index) for k, v in measurement.items()}
    return measurement


def _impact_dilution_keys(
    held_book,
    market,
    positions,
    index,
    pricing_mode,
    gross_book_return,
    impact_coefficient=0.0,
    adv_window=20,
    initial_capital=100000.0,
    impact_aggregation=DEFAULT_IMPACT_AGGREGATION,
):
    """The impact-dilution scalars of the panel book diagnostic.

    Reports, next to the impact the run actually charged, the impact the
    names that traded would have paid under the same per-asset model, and
    the difference between them.

    The charged impact depends on the pricing convention:

    * ``book``: the panel mean of the book's own per-asset impacts (the
      convention :func:`book_market_impact_cost` charges) under the
      ``"panel"`` aggregation, or the notional-weighted aggregation under
      ``"notional-weighted"``;
    * ``net-exposure``: the model the default path charges, i.e. the
      ``|d net exposure|`` of the scalar position series split equally over
      the panel (aggregated the same way).

    Args:
        held_book: the book actually held, on the market model's index.
        market: the market model returned by :func:`build_market_model`.
        positions: the framework's position series.
        index: the window the diagnostic is measured on.
        pricing_mode: ``"net-exposure"`` or ``"book"``.
        gross_book_return: the per-period pre-cost book return (for the
            "as a fraction of the gross book return" reading).
        impact_coefficient: linear impact coefficient; ``0`` disables the
            measurement.
        adv_window: rolling window (in periods) for the ADV.
        initial_capital: starting portfolio value used to scale notional.
        impact_aggregation: ``"panel"`` (the default) or ``"notional-weighted"``;
            selects which per-asset aggregation is treated as the charged
            impact in ``book`` mode (and in ``net-exposure`` mode).

    Returns:
        A dict of scalars, or an empty dict when the measurement does not
        apply (impact disabled, no volume, or no usable book).
    """
    keys = {
        "impact_charged_bps": None,
        "impact_traded_only_bps": None,
        "impact_notional_weighted_bps": None,
        "impact_dilution_bps": None,
        "impact_panel_dilution_bps": None,
        "impact_gross_book_return_bps": None,
        "impact_dilution_fraction_of_gross_return": None,
        "impact_participation_ratio": None,
    }

    close = market.get("close")
    volume = market.get("volume")
    raw_returns = market.get("raw_returns")
    if not isinstance(close, pd.DataFrame) or raw_returns is None:
        return keys
    if pricing_mode != "book" and positions is None:
        return keys

    measurement = impact_participation_dilution(
        held_book,
        raw_returns,
        close,
        volume,
        impact_coefficient,
        adv_window=adv_window,
        initial_capital=initial_capital,
        index=index,
    )
    if measurement is None:
        return keys

    if pricing_mode == "book":
        # The book convention: the panel mean of the book's own per-asset
        # impacts under the "panel" aggregation, or the notional-weighted
        # aggregation under "notional-weighted" -- the impact the run
        # actually charged.
        if impact_aggregation == "notional-weighted":
            charged = measurement["notional_weighted"]
        else:
            charged = measurement["panel"]
    else:
        # The net-exposure convention: the scalar position series split
        # equally over the panel, exactly as `market_impact_cost` charges it.
        position_changes = positions.diff().abs()
        charged = market_impact_cost(
            position_changes=position_changes,
            raw_returns=raw_returns,
            close=close,
            volume=volume,
            is_panel=market.get("is_panel", True),
            impact_coefficient=impact_coefficient,
            adv_window=adv_window,
            initial_capital=initial_capital,
            impact_aggregation=impact_aggregation,
        )
        if charged is None:
            return keys
        charged = charged.reindex(index)

    traded_only = measurement["traded_only"]
    gross_bps = (
        float(gross_book_return.mean() * 1e4)
        if gross_book_return is not None and len(gross_book_return)
        else None
    )
    dilution_bps = float((charged - traded_only).mean() * 1e4)

    keys["impact_charged_bps"] = float(charged.mean() * 1e4)
    keys["impact_traded_only_bps"] = float(traded_only.mean() * 1e4)
    keys["impact_notional_weighted_bps"] = float(
        measurement["notional_weighted"].mean() * 1e4
    )
    keys["impact_dilution_bps"] = dilution_bps
    keys["impact_panel_dilution_bps"] = float(
        measurement["dilution"].mean() * 1e4
    )
    keys["impact_gross_book_return_bps"] = gross_bps
    # The understatement as a fraction of the gross book return. Only
    # meaningful when the book earned a positive gross return; a negative or
    # zero denominator would turn the ratio into a sign-flipping artifact.
    keys["impact_dilution_fraction_of_gross_return"] = (
        dilution_bps / gross_bps if gross_bps is not None and gross_bps > 0 else None
    )
    # The participation ratio is measured over the periods in which the book
    # actually traded: a flat period contributes no participation at all and
    # would otherwise drag the average towards zero.
    traded_periods = measurement["n_traded"] > 0
    if bool(traded_periods.any()):
        keys["impact_participation_ratio"] = float(
            measurement["participation_ratio"][traded_periods].mean()
        )
    return keys


def book_trade_ledger(held_book, close):
    """Per-asset round trips of a book, priced at each asset's own close.

    The net-exposure ledger is a single position series marked on the mean
    price of the panel, so it cannot describe a book: a market-neutral book
    has a flat net exposure and would produce no trade record at all. This
    builds the ledger from the book instead -- one round trip per asset per
    direction.

    A trade for an asset opens on the bar where its weight becomes non-zero
    (or flips sign) and closes on the bar where the weight returns to zero
    (or flips sign again). A *size* change inside a trade does not close it:
    the cross-sectional book resizes its weights whenever the number of
    valid constituents changes, and treating every resize as a new trade
    would bury the ledger in one-bar, zero-P&L records.

    The P&L of a leg is the average weight over the trade times the price
    move, ``w_avg * (exit_price - entry_price)``, which is the leg's
    contribution to the portfolio P&L. The sign is carried by the weight
    itself (a short leg has a negative average weight), so a short leg that
    loses money records a negative P&L. The ``return`` field is that P&L
    divided by the entry price, i.e. the leg's contribution to the portfolio
    *return*; summed over the ledger it approximates the pre-cost book
    return (it does not include compounding or transaction costs, and the
    ``pnl`` field is in price units, not currency).

    Args:
        held: held per-asset weights (rows = dates, columns = symbols).
        close: close prices -- ``pd.DataFrame`` with one column per asset.

    Returns:
        A list of trade dicts with the keys ``pnl``, ``return``,
        ``entry_date``, ``exit_date``, ``symbol``, ``weight`` and (for a
        leg still open at the end of the sample) ``closed_at_end``.
    """
    trades: list = []
    if held_book is None or not isinstance(held_book, pd.DataFrame) or held_book.empty:
        return trades
    if not isinstance(close, pd.DataFrame):
        return trades

    index = held_book.index
    for symbol in held_book.columns:
        if symbol not in close.columns:
            continue
        weights = held_book[symbol].reindex(index).fillna(0.0)
        prices = close[symbol].reindex(index)
        if prices.isna().all():
            continue

        entry_idx = None
        entry_price = None
        entry_date = None
        entry_direction = 0
        weight_sum = 0.0
        n_bars = 0

        for i in range(len(index)):
            weight = float(weights.iloc[i])
            direction = 0 if weight == 0 else (1 if weight > 0 else -1)
            price = prices.iloc[i]
            if pd.isna(price):
                # No price for this bar: the leg cannot be marked. Leave the
                # trade open and continue (it is closed at the next priced
                # bar or at the end of the sample).
                continue

            if direction == 0:
                if entry_idx is not None:
                    w_avg = weight_sum / n_bars if n_bars else 0.0
                    pnl = w_avg * (float(price) - entry_price)
                    trades.append({
                        "pnl": float(pnl),
                        "return": float(pnl / entry_price) if entry_price else 0.0,
                        "entry_date": str(pd.Timestamp(entry_date).date()),
                        "exit_date": str(pd.Timestamp(index[i]).date()),
                        "symbol": str(symbol),
                        "weight": float(w_avg),
                    })
                    entry_idx = None
                    entry_price = None
                    entry_date = None
                    entry_direction = 0
                    weight_sum = 0.0
                    n_bars = 0
                continue

            if entry_idx is None:
                entry_idx = i
                entry_price = float(price)
                entry_date = index[i]
                entry_direction = direction
                weight_sum = weight
                n_bars = 1
            elif direction != entry_direction:
                # A flip: close the old leg and open the new one at the
                # same price.
                w_avg = weight_sum / n_bars if n_bars else 0.0
                pnl = w_avg * (float(price) - entry_price)
                trades.append({
                    "pnl": float(pnl),
                    "return": float(pnl / entry_price) if entry_price else 0.0,
                    "entry_date": str(pd.Timestamp(entry_date).date()),
                    "exit_date": str(pd.Timestamp(index[i]).date()),
                    "symbol": str(symbol),
                    "weight": float(w_avg),
                })
                entry_idx = i
                entry_price = float(price)
                entry_date = index[i]
                entry_direction = direction
                weight_sum = weight
                n_bars = 1
            else:
                weight_sum += weight
                n_bars += 1

        # Mark a leg that is still open at the end of the sample to market.
        # Its P&L is in the equity curve but would otherwise be missing from
        # the ledger, so the trade-level statistics would understate the
        # activity. The exit is forced by the end of the sample, not by a
        # signal, and is flagged via `closed_at_end`.
        if entry_idx is not None and entry_idx < len(index) - 1:
            last_price = prices.iloc[-1]
            if not pd.isna(last_price):
                w_avg = weight_sum / n_bars if n_bars else 0.0
                pnl = w_avg * (float(last_price) - entry_price)
                trades.append({
                    "pnl": float(pnl),
                    "return": float(pnl / entry_price) if entry_price else 0.0,
                    "entry_date": str(pd.Timestamp(entry_date).date()),
                    "exit_date": str(pd.Timestamp(index[-1]).date()),
                    "symbol": str(symbol),
                    "weight": float(w_avg),
                    "closed_at_end": True,
                })

    return trades


def book_return_from_held(held_book, close):
    """The book return per period of an already-held book: ``sum_i w_i r_i``.

    The first bar has no per-asset return and is therefore ``NaN`` (not 0),
    so the book-priced return series has the same index as the net-exposure
    one.

    Args:
        held: held per-asset weights (rows = dates, columns = symbols).
        close: close prices -- ``pd.DataFrame`` with one column per asset.

    Returns:
        A ``pd.Series`` of book returns.
    """
    asset_returns = close.pct_change()
    # `min_count=1` keeps an all-NaN row (the first bar, which has no
    # return) as NaN instead of collapsing it to 0, so the book-priced
    # series has exactly the same index as the net-exposure series.
    return (held_book * asset_returns).sum(axis=1, min_count=1)


def book_return_series(weights, market, lag: int = 1, fill_rate: float = 1.0):
    """The true book return per period: ``sum_i w_i r_i``.

    This is the P&L of the per-asset book the strategy holds, as opposed to
    the net-exposure pricing (``net_exposure x mean(asset returns)``) the
    framework uses by default. The first bar has no per-asset return and is
    therefore ``NaN`` (not 0), so the book-priced return series has the same
    index as the net-exposure one.

    Args:
        weights: per-asset target weights, or ``None``.
        market: the market model returned by :func:`build_market_model`.
        lag: execution lag in periods (1 + latency).
        fill_rate: fraction of each targeted change that is filled.

    Returns:
        A ``pd.Series`` of book returns, or ``None`` when there is no usable
        book.
    """
    held = held_book_weights(weights, market, lag=lag, fill_rate=fill_rate)
    if held is None:
        return None
    return book_return_from_held(held, market["close"])


def book_is_active(weights, market, lag: int = 1, fill_rate: float = 1.0) -> bool:
    """True when the book holds a non-zero position on at least one bar.

    A market-neutral book (equal long and short legs) is *not* flat: its
    gross exposure is positive even though its net exposure is zero. The
    net-exposure pricing convention cannot tell the two apart, so the
    book-aware "does this strategy take a position?" test must look at the
    gross book.

    Args:
        weights: per-asset target weights, or ``None``.
        market: the market model returned by :func:`build_market_model`.
        lag: execution lag in periods (1 + latency).
        fill_rate: fraction of each targeted change that is filled.

    Returns:
        ``True`` when the held book is non-empty on any bar.
    """
    held = held_book_weights(weights, market, lag=lag, fill_rate=fill_rate)
    if held is None:
        return False
    return bool((held.abs().sum(axis=1) > 0).any())


def compute_book_diagnostic(
    weights,
    market,
    positions,
    framework_returns,
    lag: int = 1,
    fill_rate: float = 1.0,
    pricing_mode: str = "net-exposure",
    impact_coefficient: float = 0.0,
    adv_window: int = 20,
    initial_capital: float = 100000.0,
    impact_aggregation=DEFAULT_IMPACT_AGGREGATION,
):
    """Measure the per-asset book against the framework's net-exposure pricing.

    The panel path prices a multi-asset portfolio as
    ``net_exposure x mean(asset returns)``: one scalar per period. A strategy
    that holds a long/short book cannot be represented that way:

    - a market-neutral book has net exposure 0 and is priced as if it were
      flat, so its P&L is reported as 0;
    - a book that rotates while its net exposure stays constant is charged
      no market impact, because the impact model only sees ``|d net
      exposure|``.

    This function *measures* that gap. It changes nothing: no return, cost,
    impact or capacity number is touched. The reported P&L convention stays
    the net-exposure one.

    The book held in a period is the target book lagged by the execution
    convention (``lag = 1 + latency`` periods) and scaled by the fill rate,
    exactly like the framework's position series, so the two are measured on
    the same bars.

    Args:
        weights: per-asset target weights (rows = dates, columns = symbols)
            as returned by :func:`strategy_target_weights`, or ``None``.
        market: the market model returned by :func:`build_market_model`.
        positions: the framework's position series *before* the return
            series is truncated, as computed by the calling path.
        framework_returns: the framework's reported per-period returns; its
            index defines the window the diagnostic is measured on. When
            ``None`` the whole sample is used and the return-gap keys are
            ``None`` (the exposure statistics are still measured).
        lag: execution lag in periods (1 + latency).
        fill_rate: fraction of each targeted change that is filled.
        pricing_mode: the panel pricing convention the run used
            (``"net-exposure"`` or ``"book"``). It selects which turnover the
            cost model actually charges, which the diagnostic reports as
            ``charged_turnover``.
        impact_coefficient: linear impact coefficient of the run; ``0``
            disables the market-impact measurement.
        adv_window: rolling window (in periods) for the ADV.
        initial_capital: starting portfolio value used to scale notional.
        impact_aggregation: ``"panel"`` (the default) or ``"notional-weighted"``;
            selects the impact aggregation the diagnostic reports as the
            charged impact (``impact_charged_bps``) next to the measured
            notional-weighted reading (``impact_notional_weighted_bps``).

    Returns:
        A dict of diagnostics, or ``None`` when there is no book to measure
        (single-asset path, a strategy that does not expose weights, or a
        window with no returns).
    """
    if weights is None or not isinstance(weights, pd.DataFrame) or weights.empty:
        return None
    if not market.get("is_panel"):
        return None

    close = market["close"]
    raw_returns = market["raw_returns"]
    if not isinstance(close, pd.DataFrame) or close.shape[1] == 0:
        return None

    # The strategy's book and the market model must describe the same
    # universe; otherwise the diagnostic would silently measure a flat book.
    if not set(weights.columns).intersection(set(close.columns)):
        return None

    has_returns = framework_returns is not None and len(framework_returns) > 0
    index = framework_returns.index if has_returns else close.index

    # The book actually held: the target book lagged by the execution
    # convention and scaled by the fill rate, exactly like the framework's
    # position series. The bars before the first executable one hold a flat
    # book.
    held_full = held_book_weights(weights, market, lag=lag, fill_rate=fill_rate)
    if held_full is None:
        return None
    held = held_full.reindex(index).fillna(0.0)

    # Per-asset returns over the framework's window. The first bar of the
    # close frame has no return and never appears in the framework's return
    # series, so the fill is a safety net only.
    asset_returns = close.pct_change().reindex(index).fillna(0.0)

    # The true book return: the weighted sum of the per-asset returns.
    book_return = (held * asset_returns).sum(axis=1)

    # The framework's own pricing, before costs: net exposure x the mean
    # asset return. Comparing it with the book return isolates the
    # exposure-convention gap from the transaction-cost gap.
    pos = positions.reindex(index)
    framework_pre_cost = pos * raw_returns.reindex(index)

    gross = held.abs().sum(axis=1)
    net = held.sum(axis=1)

    # Book turnover: the change in the held book. The pre-sample book is
    # flat, so the establishment of the book counts as a trade; the bars
    # before the first executable one contribute nothing.
    turnover_full = held_full.diff().abs().sum(axis=1).fillna(0.0)
    turnover = turnover_full.reindex(index).fillna(0.0)

    # What the cost/impact model actually charges: the change in the net
    # exposure. A book that rotates without changing its net exposure is
    # charged nothing.
    framework_turnover = positions.diff().abs().reindex(index).fillna(0.0)

    n_periods = int(len(index))
    if has_returns:
        framework_total = float((1 + framework_pre_cost).prod() - 1)
        book_total = float((1 + book_return).prod() - 1)
        after_costs = float((1 + framework_returns).prod() - 1)
        return_gap_bps = float((framework_pre_cost - book_return).mean() * 1e4)
        return_gap_total = float(framework_total - book_total)
    else:
        framework_total = None
        book_total = None
        after_costs = None
        return_gap_bps = None
        return_gap_total = None

    # The participation dilution of the panel impact model (measurement
    # only). The impact model charges the equal-weighted mean of the
    # per-asset impacts over the *whole* panel, so a period in which only
    # `k` of `n` names trade is charged `1 / n` of the participation its
    # traded names consumed. The measurement reports the impact the traded
    # names would have paid next to the impact the run charged, so the size
    # of that approximation is visible instead of implied.
    impact_keys = _impact_dilution_keys(
        held_full,
        market,
        positions,
        index,
        pricing_mode,
        gross_book_return=book_return,
        impact_coefficient=impact_coefficient,
        adv_window=adv_window,
        initial_capital=initial_capital,
        impact_aggregation=impact_aggregation,
    )

    return {
        "n_periods": n_periods,
        "n_periods_with_book": int((gross > 0).sum()),
        "n_assets": int(close.shape[1]),
        # Mean gross exposure: sum |w_i| per period. Zero means the
        # strategy holds nothing, even when the framework reports a
        # position.
        "gross_book": float(gross.mean()),
        # Mean net exposure of the book, and the net exposure the framework
        # priced. They are equal by construction for a book built to match
        # the scalar signal (e.g. cross-sectional momentum); they differ
        # when the strategy's own book is more invested than the scalar
        # signal (e.g. dual momentum).
        "net_exposure": float(net.mean()),
        "framework_net_exposure": float(pos.mean()),
        # Mean turnover of the book against the turnover the cost model
        # charges.
        "gross_turnover": float(turnover.mean()),
        "framework_turnover": float(framework_turnover.mean()),
        # The turnover the cost model actually charges: the net exposure's
        # under the "net-exposure" convention, the book's own gross turnover
        # under the "book" convention (where the costs are charged on the
        # book). The two differ whenever the book rotates in place, which is
        # exactly the gap the "book" mode closes.
        "charged_turnover": (
            float(turnover.mean())
            if pricing_mode == "book"
            else float(framework_turnover.mean())
        ),
        # Which basis the costs were charged on, so a reader never has to
        # guess whether the reported numbers are net-exposure or book based.
        "cost_basis": pricing_mode,
        # Per-period gap between the framework's net-exposure pricing and
        # the true book return, in basis points, and the cumulative gap.
        "return_gap_bps": return_gap_bps,
        "return_gap_total": return_gap_total,
        "book_total_return": book_total,
        "framework_total_return": framework_total,
        "framework_total_return_after_costs": after_costs,
        # The cumulative return the run actually reported. Under the
        # "net-exposure" convention this is the framework's costed return;
        # under the "book" convention it is the book's costed return (the
        # costed number is the one a reader must use). The two keys above
        # are always *pre-cost*.
        "reported_total_return": after_costs,
        # The market-impact participation measurement (see
        # `_impact_dilution_keys`). All None when impact is disabled.
        **impact_keys,
    }


def aggregate_book_diagnostics(diagnostics):
    """Aggregate per-window book diagnostics into one summary record.

    The means are weighted by the number of periods in each window, so a
    long window counts more than a short one. The cumulative returns are
    compounded across the windows, which is the right aggregation for
    consecutive out-of-sample windows.

    Args:
        diagnostics: a list of per-window diagnostic dicts (as returned by
            :func:`compute_book_diagnostic`); ``None`` entries are ignored.

    Returns:
        A summary dict, or ``None`` when no window produced a diagnostic.
    """
    valid = [
        d for d in (diagnostics or [])
        if isinstance(d, dict) and d.get("n_periods")
    ]
    if not valid:
        return None

    n_periods = sum(int(d["n_periods"]) for d in valid)

    def _weighted_mean(key: str) -> float:
        total = 0.0
        for d in valid:
            value = d.get(key)
            if value is None:
                continue
            total += float(value) * int(d["n_periods"])
        return total / n_periods

    def _compound(key: str):
        product = 1.0
        for d in valid:
            value = d.get(key)
            if value is None:
                return None
            product *= 1.0 + float(value)
        return product - 1.0

    framework_total = _compound("framework_total_return")
    book_total = _compound("book_total_return")
    return_gap_total = (
        None
        if framework_total is None or book_total is None
        else float(framework_total - book_total)
    )
    # The cost basis is a property of the run, not of a window: report it
    # when every window agrees, and say "mixed" when they do not.
    _bases = {d.get("cost_basis") for d in valid if d.get("cost_basis")}
    cost_basis = _bases.pop() if len(_bases) == 1 else ("mixed" if _bases else None)

    # The impact participation measurement. The per-window bps readings are
    # averaged with the period weighting; the "as a fraction of the gross
    # book return" reading is recomputed from the aggregated bps values, so
    # the aggregate is the ratio of the aggregated quantities rather than an
    # average of ratios. The keys are always present (None when the
    # measurement does not apply), so a consumer never has to guess whether
    # a missing key means "not measured" or "not reported".
    _impact_bps = {
        "impact_charged_bps": None,
        "impact_traded_only_bps": None,
        "impact_notional_weighted_bps": None,
        "impact_dilution_bps": None,
        "impact_panel_dilution_bps": None,
        "impact_gross_book_return_bps": None,
        "impact_dilution_fraction_of_gross_return": None,
        "impact_participation_ratio": None,
    }
    for key in (
        "impact_charged_bps",
        "impact_traded_only_bps",
        "impact_notional_weighted_bps",
        "impact_dilution_bps",
        "impact_panel_dilution_bps",
        "impact_gross_book_return_bps",
    ):
        if any(d.get(key) is not None for d in valid):
            _impact_bps[key] = _weighted_mean(key)
    _gross_bps = _impact_bps.get("impact_gross_book_return_bps")
    _dilution_bps = _impact_bps.get("impact_dilution_bps")
    if _gross_bps is not None and _dilution_bps is not None and _gross_bps > 0:
        _impact_bps["impact_dilution_fraction_of_gross_return"] = (
            _dilution_bps / _gross_bps
        )
    if any(d.get("impact_participation_ratio") is not None for d in valid):
        _impact_bps["impact_participation_ratio"] = _weighted_mean(
            "impact_participation_ratio"
        )

    return {
        "n_periods": n_periods,
        "n_periods_with_book": sum(int(d.get("n_periods_with_book") or 0) for d in valid),
        "n_assets": max(int(d.get("n_assets") or 0) for d in valid),
        "gross_book": _weighted_mean("gross_book"),
        "net_exposure": _weighted_mean("net_exposure"),
        "framework_net_exposure": _weighted_mean("framework_net_exposure"),
        "gross_turnover": _weighted_mean("gross_turnover"),
        "framework_turnover": _weighted_mean("framework_turnover"),
        "charged_turnover": _weighted_mean("charged_turnover"),
        "cost_basis": cost_basis,
        "return_gap_bps": _weighted_mean("return_gap_bps"),
        "return_gap_total": return_gap_total,
        "book_total_return": book_total,
        "framework_total_return": framework_total,
        "framework_total_return_after_costs": _compound("framework_total_return_after_costs"),
        "reported_total_return": _compound("reported_total_return"),
        **_impact_bps,
    }


def format_impact_dilution_lines(diagnostic, indent: str = "  ") -> list:
    """The CLI lines of the market-impact participation measurement.

    The measurement is reported next to the impact the run charged, so the
    size of the panel-convention approximation is visible in the run output
    instead of only in the artifacts.

    Args:
        diagnostic: a book diagnostic dict (as returned by
            :func:`compute_book_diagnostic`).
        indent: the indentation of the printed lines.

    Returns:
        A list of lines, empty when the measurement is absent (impact
        disabled, or no book to measure).
    """
    if not isinstance(diagnostic, dict):
        return []
    charged = diagnostic.get("impact_charged_bps")
    traded_only = diagnostic.get("impact_traded_only_bps")
    if charged is None or traded_only is None:
        return []

    dilution = diagnostic.get("impact_dilution_bps")
    notional_weighted = diagnostic.get("impact_notional_weighted_bps")
    fraction = diagnostic.get("impact_dilution_fraction_of_gross_return")
    participation = diagnostic.get("impact_participation_ratio")
    n_assets = diagnostic.get("n_assets")

    lines = [
        f"{indent}Impact participation (market-impact model, measurement only):",
        f"{indent}  {'Charged by the model:':<33}{charged:.2f} bps/period",
        f"{indent}  {'Traded names would have paid:':<33}{traded_only:.2f} bps/period",
    ]
    if dilution is not None:
        _frac = (
            f" ({fraction:.2%} of the gross book return)"
            if fraction is not None
            else ""
        )
        lines.append(
            f"{indent}  {'Understatement (dilution):':<33}{dilution:.2f} bps/period{_frac}"
        )
    if notional_weighted is not None:
        lines.append(
            f"{indent}  {'Notional-weighted (dollar) cost:':<33}"
            f"{notional_weighted:.2f} bps/period"
        )
    if participation is not None and n_assets:
        lines.append(
            f"{indent}  {'Names trading per period:':<33}"
            f"{participation * n_assets:.2f} of {n_assets} "
            f"(participation {participation:.0%})"
        )
    return lines


def _capacity_trend_from_series(
    capacity_series: pd.Series,
    point_in_time_capacity: float,
):
    """Summarise the distribution of per-period capacity readings.

    The point-in-time ``estimated_capacity`` is a *single* reading: the ADV
    of the last bar of the window. A drying-up liquidity regime *inside* the
    window is invisible to it. This helper turns the per-period capacity
    series into the distribution that the single reading hides:

        min_capacity      worst liquidity point inside the window
        median_capacity   typical liquidity point inside the window
        max_capacity      best liquidity point inside the window
        last_capacity     the point-in-time reading (= estimated_capacity)

    The two ratios express how the extremes relate to the typical reading:

        min_to_median_ratio  worst / typical  (<= 1; a mid-window squeeze)
        last_to_median_ratio end-of-window / typical (<= 1 when liquidity
                              dried up towards the end of the window)

    Both ratios are relative to the median, so they are comparable across
    windows with different absolute capacity levels.
    """
    series = pd.Series(capacity_series, dtype=float)
    valid = series.replace([np.inf, -np.inf], np.nan).dropna()
    valid = valid[np.isfinite(valid)]

    last_capacity = float(point_in_time_capacity)

    if len(valid) == 0:
        return {
            "n_periods": 0,
            "min_capacity": None,
            "median_capacity": None,
            "max_capacity": None,
            "last_capacity": last_capacity,
            "min_to_median_ratio": None,
            "last_to_median_ratio": None,
        }

    min_capacity = float(valid.min())
    median_capacity = float(valid.median())
    max_capacity = float(valid.max())

    return {
        "n_periods": int(len(valid)),
        "min_capacity": min_capacity,
        "median_capacity": median_capacity,
        "max_capacity": max_capacity,
        "last_capacity": last_capacity,
        "min_to_median_ratio": (
            float(min_capacity / median_capacity) if median_capacity > 0 else None
        ),
        "last_to_median_ratio": (
            float(last_capacity / median_capacity) if median_capacity > 0 else None
        ),
    }

def book_capacity_estimate(
    held_book,
    close,
    volume,
    impact_coefficient: float,
    max_impact: float = 0.0005,
    adv_window: int = 20,
    impact_aggregation=DEFAULT_IMPACT_AGGREGATION,
    impact_model=DEFAULT_IMPACT_MODEL,
):
    """Capacity implied by the strategy's own rebalance pattern.

    The basket rule (:func:`walk_forward.estimate_capacity`) assumes an
    equal-weight basket: every constituent carries ``1 / n_assets`` of the
    notional and the *least liquid* constituent binds the portfolio
    capacity. A book whose weights differ trades a different amount in
    every constituent, so the basket rule mis-states the capacity of such a
    book: a book that trades *more* per period than ``1 / n_assets`` (a
    rotation through one name) supports less capital, and a book that
    trades *less* per period (a cross-sectional book that only rotates when
    its constituent set changes) supports more.

    This estimator uses the strategy's own trade sizes. For the linear model
    (default), the panel impact model charges asset ``i`` with::

        impact_i = (|dw_i| * equity / ADV_i) * impact_coefficient

    so the equity level at which that trade reaches the ``max_impact``
    threshold is::

        equity_i = max_impact * ADV_i / (|dw_i| * impact_coefficient)

    and the capacity of the book is the level at which *every* traded
    constituent stays inside the threshold::

        capacity = min_i ( max_impact * ADV_i / (|dw_i| * impact_coefficient) )

    For the square-root model, the panel impact model charges asset ``i`` with::

        impact_i = impact_coefficient * sqrt(|dw_i| * equity / ADV_i)

    so the equity level at which that trade reaches the ``max_impact``
    threshold is::

        equity_i = (max_impact / impact_coefficient)^2 * ADV_i / |dw_i|

    and the capacity of the book is::

        capacity = min_i ( (max_impact / impact_coefficient)^2 * ADV_i / |dw_i| )

    The two rules agree exactly for a book that rebalances ``1 / n_assets``
    per constituent every period (the basket rule is that special case);
    they differ for every other book.

    With the ``notional-weighted`` aggregation (linear model only), the drag
    of asset ``i`` is::

        coefficient * dw_i^2 * equity / ADV_i

    so the equity at which that trade hits ``max_impact`` is::

        equity_i = max_impact * ADV_i / (coefficient * dw_i^2)

    and the notional-weighted capacity is::

        capacity = min_i ( max_impact * ADV_i / (coefficient * dw_i^2) )

    This is a *different* capacity rule from the panel (``|dw_i|``) rule:
    for the same trade the notional-weighted threshold is lower whenever
    ``|dw_i| < 1`` (a fractional position change), because a linear impact
    model charges the notional traded, not the whole equity.

    The estimate is reported per period (each period's own trade sizes
    against that period's own ADV), so a liquidity squeeze inside the
    window is visible instead of being hidden behind a single reading:

        estimated_capacity              the point-in-time reading: the
                                        capacity of the most recent bar on
                                        which the book actually traded.
                                        Bars on which the book did not trade
                                        impose no constraint, so the reading
                                        is the last *defined* one.
        estimated_capacity_notional_weighted
                                        the point-in-time reading under the
                                        notional-weighted aggregation (linear
                                        model only).
        capacity_trend                  the distribution of the per-period
                                        panel-rule readings (see
                                        :func:`_capacity_trend_from_series`).
        capacity_notional_weighted_trend
                                        the distribution of the per-period
                                        notional-weighted readings (linear
                                        model only).
        capacity_series                 the per-period panel-rule readings,
                                        so a caller can merge the series of
                                        several windows without recomputing
                                        them.
        capacity_notional_weighted_series
                                        the per-period notional-weighted
                                        readings (linear model only).

    Args:
        held_book: held per-asset weights (rows = dates, columns = symbols).
        close: close prices -- ``pd.DataFrame`` with one column per asset.
        volume: volumes, same shape as ``close``, or ``None``.
        impact_coefficient: impact coefficient; ``0`` disables impact.
        max_impact: maximum acceptable market impact per trade (default
            0.0005 = 5 bps), the same threshold the basket rule uses.
        adv_window: rolling window (in periods) for the ADV.
        impact_aggregation: ``"panel"`` (the default) uses the
            ``max_impact * ADV_i / (|dw_i| * coefficient)`` rule (linear) or
            ``(max_impact / coefficient)^2 * ADV_i / |dw_i|`` (sqrt);
            ``"notional-weighted"`` uses
            ``max_impact * ADV_i / (coefficient * dw_i^2)`` (linear model
            only).
        impact_model: ``"linear"`` (default) or ``"sqrt"``. The square-root model
            computes impact as ``coefficient * sqrt(participation_rate)`` instead
            of ``coefficient * participation_rate``.

    Returns:
        A dict with the keys ``estimated_capacity``,
        ``estimated_capacity_notional_weighted``, ``capacity_trend``,
        ``capacity_notional_weighted_trend``, ``capacity_series``,
        ``capacity_notional_weighted_series``, ``n_assets``,
        ``binding_asset``, ``n_periods_measured``, ``point_in_time_bar``,
        ``unconstrained``, ``estimable``, ``impact_coefficient``,
        ``max_impact``, ``adv_window``, ``impact_aggregation``,
        ``impact_model``.
        ``estimated_capacity`` / ``estimated_capacity_notional_weighted``
        are ``None`` when impact is disabled, when the book never traded,
        or when ADV is not estimable. ``notional_weighted`` keys are ``None``
        for the square-root model.
    """
    result = {
        "estimated_capacity": None,
        "estimated_capacity_notional_weighted": None,
        "capacity_trend": None,
        "capacity_notional_weighted_trend": None,
        "capacity_series": None,
        "capacity_notional_weighted_series": None,
        "n_assets": None,
        "binding_asset": None,
        "n_periods_measured": 0,
        "point_in_time_bar": None,
        "unconstrained": False,
        "estimable": False,
        "impact_coefficient": float(impact_coefficient),
        "max_impact": float(max_impact),
        "adv_window": int(adv_window),
        "impact_aggregation": impact_aggregation,
        "impact_model": impact_model,
    }

    if impact_coefficient <= 0:
        result["unconstrained"] = True
        return result
    if held_book is None or not isinstance(held_book, pd.DataFrame) or held_book.empty:
        return result
    if not isinstance(close, pd.DataFrame) or not isinstance(volume, pd.DataFrame):
        return result
    if close.shape[1] == 0 or volume.shape[1] == 0:
        return result

    if impact_model not in IMPACT_MODEL_TYPES:
        raise ValueError(f"impact_model must be one of {IMPACT_MODEL_TYPES}, got {impact_model}")

    # Only the constituents the book, the prices and the volumes all share
    # can be priced.
    columns = [
        c for c in held_book.columns
        if c in close.columns and c in volume.columns
    ]
    if not columns:
        return result
    held = held_book.reindex(columns=columns)
    prices = close.reindex(columns=columns)
    volumes = volume.reindex(columns=columns)

    # Average Daily Volume in shares (rolling), then in notional -- the same
    # convention the impact model uses.
    adv_shares = volumes.rolling(window=adv_window, min_periods=1).mean()
    adv_notional = adv_shares * prices

    # The traded weight per asset per period. The first bar of the book has
    # no change (nothing was held before it), so it is not a trade.
    traded_weight = held.diff().abs()

    # The per-asset capacity at the impact threshold. A constituent that did
    # not trade (|dw_i| = 0) imposes no constraint, so it is excluded (NaN)
    # and skipped by the per-period minimum.
    traded = traded_weight.replace(0.0, np.nan)
    if impact_model == "sqrt":
        per_asset_capacity = (
            (max_impact / float(impact_coefficient)) ** 2 * adv_notional / traded
        )
    else:
        per_asset_capacity = (
            (max_impact * adv_notional) / (traded * float(impact_coefficient))
        )
    per_asset_capacity = per_asset_capacity.where(
        np.isfinite(per_asset_capacity) & (per_asset_capacity > 0)
    )

    # Notional-weighted rule (linear model only): capacity_i = max_impact * ADV_i /
    # (coefficient * dw_i^2). Reported for the linear model regardless of the
    # impact_aggregation flag (which selects the cost charged, not the capacity
    # rules reported); it is None only for the square-root model.
    per_asset_capacity_nw = None
    capacity_series_nw = None
    if impact_model == "linear":
        per_asset_capacity_nw = (
            (max_impact * adv_notional) / (traded * traded * float(impact_coefficient))
        )
        per_asset_capacity_nw = per_asset_capacity_nw.where(
            np.isfinite(per_asset_capacity_nw) & (per_asset_capacity_nw > 0)
        )
        capacity_series_nw = per_asset_capacity_nw.min(axis=1, skipna=True)

    capacity_series = per_asset_capacity.min(axis=1, skipna=True)
    valid = capacity_series.replace([np.inf, -np.inf], np.nan).dropna()
    valid = valid[np.isfinite(valid)]
    if len(valid) == 0:
        # The book never traded inside the window: it imposes no capacity
        # constraint of its own.
        return result

    result["estimable"] = True
    result["n_assets"] = int(len(columns))
    result["n_periods_measured"] = int(len(valid))
    result["capacity_series"] = capacity_series

    # The point-in-time reading: the capacity of the most recent bar on
    # which the book actually traded.
    point_in_time = float(valid.iloc[-1])
    result["estimated_capacity"] = point_in_time
    point_in_time_bar = valid.index[-1]
    result["point_in_time_bar"] = str(pd.Timestamp(point_in_time_bar).date())

    binding_row = per_asset_capacity.loc[point_in_time_bar]
    if isinstance(binding_row, pd.DataFrame):
        # A duplicated timestamp would make .loc return a frame.
        binding_row = binding_row.iloc[-1]
    binding_row = binding_row.dropna()
    if len(binding_row):
        result["binding_asset"] = str(binding_row.idxmin())
    result["capacity_trend"] = _capacity_trend_from_series(
        capacity_series, point_in_time
    )

    # Notional-weighted point-in-time reading: the capacity of the most
    # recent bar on which the book actually traded under the dw^2 rule.
    # Only available for linear model with notional-weighted aggregation.
    if capacity_series_nw is not None:
        valid_nw = capacity_series_nw.replace([np.inf, -np.inf], np.nan).dropna()
        valid_nw = valid_nw[np.isfinite(valid_nw)]
        if len(valid_nw) > 0:
            point_in_time_nw = float(valid_nw.iloc[-1])
            result["estimated_capacity_notional_weighted"] = point_in_time_nw
            result["capacity_notional_weighted_trend"] = _capacity_trend_from_series(
                capacity_series_nw, point_in_time_nw
            )
            result["capacity_notional_weighted_series"] = capacity_series_nw
    return result


def _annualization_factor(index: pd.Index) -> float:
    """Estimate the number of periods per year from a DatetimeIndex."""
    if not isinstance(index, pd.DatetimeIndex):
        return 252  # Default trading days
    try:
        with pd.option_context('future.infer_freq_returns_offset', False):
            _inferred = pd.infer_freq(index)
        freq = getattr(_inferred, 'freqstr', _inferred)
        if freq is None:
            return 252
        # Normalize to the lowercase base alias (pandas 3.x returns e.g.
        # "h", "min", "ms", "ME", "QE-DEC"). Match on the full base alias
        # rather than freq[0]: "min" (minute), "M"/"ME" (month), and "ms"
        # (millisecond) all start with "m", so first-char matching collides.
        base = freq.lower().split("-")[0]
        freq_map = {
            "b": 252,
            "d": 365,
            "w": 52,
            "me": 12,
            "ms": 12,
            "qe": 4,
            "ye": 1,
            "h": int(252 * 6.5),
            "min": int(252 * 6.5 * 60),
        }
        return freq_map.get(base, 252)
    except Exception:
        return 252


def _sweep_sharpe_below_resolution(
    sharpe_ratio: Any,
    resolution: Any,
) -> Optional[bool]:
    """Whether a sweep point's Sharpe is below the sample's resolution.

    The minimum detectable effect is the smallest *magnitude* the point's own
    significance test could have confirmed, so the comparison is on
    magnitudes: a Sharpe of -3.0 against a resolution of 2.5 is
    distinguishable from zero, a Sharpe of +0.3 against the same resolution is
    not. A signed comparison would flag the first and pass the second, which
    is backwards.

    ``sharpe_ratio`` is the Sharpe the sweep point reports -- the number the
    reader compares against the threshold. When it is missing, the observed
    effect the block carries is used instead.

    Returns True/False when the resolution is known, and None when it is not
    (no significance test was run, or the resolution could not be computed):
    "unknown", never a silent "no".
    """
    if not isinstance(resolution, dict):
        return None
    if resolution.get("sharpe_status") != "resolvable":
        return None
    threshold = resolution.get("min_detectable_sharpe")
    if sharpe_ratio is None:
        sharpe_ratio = resolution.get("observed_annualized_sharpe")
    if threshold is None or sharpe_ratio is None:
        return None
    try:
        threshold = float(threshold)
        observed = float(sharpe_ratio)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(threshold) and math.isfinite(observed)):
        return None
    return abs(observed) < threshold


def _sweep_resolution_fields(result: Dict[str, Any]) -> Tuple[str, str]:
    """The console fields for one sweep point's test resolution.

    Returns ``(min_detectable_sharpe_text, note_text)``:

    * the smallest annualized Sharpe this sweep point's own significance test
      could confirm, or ``"n/a"`` when the run carried no significance test;
    * ``"below resolution"`` when the point's Sharpe cannot be distinguished
      from zero at that resolution, ``"resolvable"`` when it can, and
      ``"n/a"`` when there is no resolution to judge it against.

    Both fields are reporting only: no swept number, cost or verdict is
    changed by them.
    """
    resolution = result.get("test_resolution")
    below = _sweep_sharpe_below_resolution(result.get("sharpe_ratio"), resolution)
    if below is None:
        return "n/a", "n/a"
    try:
        threshold_text = f"{float(resolution.get('min_detectable_sharpe')):.4f}"
    except (TypeError, ValueError):
        return "n/a", "n/a"
    return threshold_text, ("below resolution" if below else "resolvable")



def benjamini_hochberg(p_values, alpha: float = 0.05):
    """Benjamini-Hochberg FDR-adjusted q-values for a family of p-values.

    Controls the expected false discovery rate under independent or
    positively dependent tests (Benjamini & Hochberg, 1995). This is a
    multiple-testing control distinct from family-wise error rate controls
    such as Bonferroni: it bounds the expected proportion of false
    discoveries among rejected hypotheses rather than the probability of any
    false positive.

    Args:
        p_values: Sequence of p-values in [0, 1]. NaN/None entries are
            treated as non-informative (q-value 1.0, not rejected).
        alpha: Significance threshold used for the rejection decision
            (default 0.05).

    Returns:
        Dict with:
            - ``q_values``: list of BH-adjusted q-values aligned to the
              input order (float in [0, 1]).
            - ``rejected``: list of booleans, True where q_value <= alpha.
            - ``alpha``: the threshold used.
            - ``n_tests``: number of valid (finite) p-values in the family.
            - ``n_rejected``: number of hypotheses rejected at ``alpha``.

    Notes:
        - q-values are monotone-cummin of the step-up adjusted values in
          descending p-value rank, so they are non-decreasing with p.
        - With 0 or 1 valid test, q-values equal the p-values and the
          procedure is equivalent to a single test (no multiplicity penalty
          beyond the test itself).
    """
    vals = list(p_values)
    n_total = len(vals)
    # Identify valid finite p-values
    valid = []
    for i, p in enumerate(vals):
        try:
            pv = float(p)
        except Exception:
            pv = float("nan")
        if pv == pv and pv >= 0.0 and pv <= 1.0:  # finite and in [0,1]
            valid.append((i, pv))
        elif pv == pv and pv > 1.0:
            valid.append((i, 1.0))
        elif pv == pv and pv < 0.0:
            valid.append((i, 0.0))
        # NaN/inf/None treated as invalid -> q=1.0
    m = len(valid)
    q_values = [1.0] * n_total
    rejected = [False] * n_total
    if m == 0:
        return {
            "q_values": q_values,
            "rejected": rejected,
            "alpha": float(alpha),
            "n_tests": 0,
            "n_rejected": 0,
        }
    # Sort valid p-values descending for step-up cummin
    valid_sorted = sorted(valid, key=lambda x: x[1], reverse=True)
    prev_q = 1.0
    # ranks in ascending p-value order: smallest p gets rank 1
    # For descending list, rank = m - j
    for j, (idx, pv) in enumerate(valid_sorted):
        rank = m - j  # 1-based rank in ascending order of p
        q = pv * m / rank
        if q > 1.0:
            q = 1.0
        if q > prev_q:
            q = prev_q  # enforce monotonicity
        prev_q = q
        q_values[idx] = float(q)
    for i in range(n_total):
        rejected[i] = bool(q_values[i] <= float(alpha))
    n_rejected = sum(1 for r in rejected if r)
    return {
        "q_values": q_values,
        "rejected": rejected,
        "alpha": float(alpha),
        "n_tests": m,
        "n_rejected": int(n_rejected),
    }


def bonferroni_correction(p_values, alpha: float = 0.05):
    """Bonferroni FWER-adjusted p-values for a family of p-values.

    Controls the family-wise error rate (probability of any false rejection)
    under arbitrary dependence. This is the classic single-step Bonferroni
    correction: each p-value is multiplied by the number of tests, capped at
    1.0. Reject a hypothesis iff its adjusted p-value <= alpha.

    Args:
        p_values: Sequence of p-values in [0, 1]. NaN/None entries are
            treated as non-informative (adjusted p-value 1.0, not rejected).
        alpha: Significance threshold used for the rejection decision
            (default 0.05).

    Returns:
        Dict with:
            - ``adjusted_p_values``: list of Bonferroni-adjusted p-values
              aligned to the input order (float in [0, 1]).
            - ``rejected``: list of booleans, True where adjusted_p <= alpha.
            - ``alpha``: the threshold used.
            - ``n_tests``: number of valid (finite) p-values in the family.
            - ``n_rejected``: number of hypotheses rejected at ``alpha``.

    Notes:
        - With 0 or 1 valid test, adjusted p-values equal the p-values and
          the procedure is equivalent to a single test.
        - The adjustment is monotone: if p_a <= p_b then adjusted_a <= adjusted_b.
        - Unlike Benjamini-Hochberg (FDR), this controls the probability of
          *any* false positive, which is appropriate for "did ANY protocol
          produce a real effect" questions.
    """
    vals = list(p_values)
    n_total = len(vals)
    valid = []
    for i, p in enumerate(vals):
        try:
            pv = float(p)
        except Exception:
            pv = float("nan")
        if pv == pv and 0.0 <= pv <= 1.0:
            valid.append((i, pv))
        elif pv == pv and pv > 1.0:
            valid.append((i, 1.0))
        elif pv == pv and pv < 0.0:
            valid.append((i, 0.0))
    m = len(valid)
    adjusted = [1.0] * n_total
    rejected = [False] * n_total
    if m == 0:
        return {
            "adjusted_p_values": adjusted,
            "rejected": rejected,
            "alpha": float(alpha),
            "n_tests": 0,
            "n_rejected": 0,
        }
    for idx, pv in valid:
        adj = pv * m
        if adj > 1.0:
            adj = 1.0
        adjusted[idx] = float(adj)
    for i in range(n_total):
        rejected[i] = bool(adjusted[i] <= float(alpha))
    n_rejected = sum(1 for r in rejected if r)
    return {
        "adjusted_p_values": adjusted,
        "rejected": rejected,
        "alpha": float(alpha),
        "n_tests": m,
        "n_rejected": int(n_rejected),
    }


def holm_stepdown(p_values, alpha: float = 0.05):
    """Holm (1979) step-down FWER-adjusted p-values for a family of p-values.

    Controls the family-wise error rate (probability of any false rejection)
    under arbitrary dependence, like the single-step Bonferroni correction, but
    is uniformly more powerful: it orders the p-values ascending and compares
    the k-th smallest to ``alpha / (m - k + 1)``, stopping at the first
    non-rejection. The reported adjusted p-values are the monotone (cumulative
    maximum) version of ``(m - k + 1) * p_(k)`` capped at 1.0, so rejecting
    ``adjusted_p <= alpha`` reproduces the step-down decision exactly.

    Args:
        p_values: Sequence of p-values in [0, 1]. NaN/None entries are
            treated as non-informative (adjusted p-value 1.0, not rejected).
        alpha: Significance threshold used for the rejection decision
            (default 0.05).

    Returns:
        Dict with:
            - ``adjusted_p_values``: list of Holm-adjusted p-values aligned to
              the input order (float in [0, 1]).
            - ``rejected``: list of booleans, True where adjusted_p <= alpha.
            - ``alpha``: the threshold used.
            - ``n_tests``: number of valid (finite) p-values in the family.
            - ``n_rejected``: number of hypotheses rejected at ``alpha``.

    Notes:
        - With 0 or 1 valid test, adjusted p-values equal the p-values and the
          procedure is equivalent to a single test.
        - The adjustment is monotone: if p_a <= p_b then adjusted_a <= adjusted_b.
        - ``holm_stepdown`` dominates ``bonferroni_correction``: for every input
          its adjusted p-values are <= the Bonferroni ones, so it rejects at
          least as many hypotheses at the same ``alpha``.
    """
    vals = list(p_values)
    n_total = len(vals)
    valid = []
    for i, p in enumerate(vals):
        try:
            pv = float(p)
        except Exception:
            pv = float("nan")
        if pv == pv and 0.0 <= pv <= 1.0:
            valid.append((i, pv))
        elif pv == pv and pv > 1.0:
            valid.append((i, 1.0))
        elif pv == pv and pv < 0.0:
            valid.append((i, 0.0))
    m = len(valid)
    adjusted = [1.0] * n_total
    rejected = [False] * n_total
    if m == 0:
        return {
            "adjusted_p_values": adjusted,
            "rejected": rejected,
            "alpha": float(alpha),
            "n_tests": 0,
            "n_rejected": 0,
        }
    # Ascending p-value order; rank k (1-based) gets factor (m - k + 1).
    valid_sorted = sorted(valid, key=lambda x: x[1])
    running_max = 0.0
    for k, (idx, pv) in enumerate(valid_sorted):
        factor = m - k  # (m - (k+1) + 1) with 0-based k
        adj = pv * factor
        if adj > 1.0:
            adj = 1.0
        if adj < running_max:
            adj = running_max  # enforce monotone non-decreasing adjusted p
        running_max = adj
        adjusted[idx] = float(adj)
    for i in range(n_total):
        rejected[i] = bool(adjusted[i] <= float(alpha))
    n_rejected = sum(1 for r in rejected if r)
    return {
        "adjusted_p_values": adjusted,
        "rejected": rejected,
        "alpha": float(alpha),
        "n_tests": m,
        "n_rejected": int(n_rejected),
    }


def protocol_family_correction(p_value_matrix, alpha: float = 0.05, method: str = "bonferroni"):
    """Two-level protocol-family FWER correction for an (assets x protocols) matrix.

    This implements the nested multiplicity correction used in the cross-asset
    protocol-sensitivity summaries:

    1. Per-asset level: For each asset (row), apply the chosen correction across
       the protocols (columns). This controls FWER within each asset.

    2. Cross-asset level: Take the best *nominal* p-value from each asset
       (before per-asset correction) and apply the chosen correction across
       the assets. This controls FWER for the "best of N assets" claim.

    The correction applied at both levels is selected by ``method``:

    - ``"bonferroni"`` (default): single-step Bonferroni (``p * m``, capped at
      1.0) at both levels.
    - ``"holm"``: Holm (1979) step-down FWER correction at both levels. Holm is
      uniformly at least as powerful as Bonferroni under arbitrary dependence,
      so ``method="holm"`` adjusted p-values are ``<=`` the Bonferroni ones at
      both levels and it rejects at least as many hypotheses.

    The function returns an auditable structure containing all intermediate
    results so the nested logic can be verified.

    Args:
        p_value_matrix: 2D sequence of p-values in [0, 1]. Rows = assets,
            columns = protocols. NaN/None entries are treated as non-informative
            (adjusted p-value 1.0, not rejected). The matrix can be ragged
            (rows of different lengths).
        alpha: Significance threshold used for the rejection decision
            (default 0.05).
        method: Correction procedure applied at both levels, ``"bonferroni"``
            (default) or ``"holm"``. Any value other than ``"holm"`` selects
            Bonferroni, preserving backward compatibility.

    Returns:
        Dict with:
            - ``per_asset``: list of dicts, one per asset (row), each containing:
                * ``nominal_p_values``: the input p-values for that asset
                * ``adjusted_p_values``: adjusted p-values for that asset (``method``)
                * ``rejected``: list of booleans per protocol
                * ``n_protocols``: number of valid protocols for that asset
                * ``n_rejected``: number of rejected protocols for that asset
                * ``best_nominal_p``: the minimum nominal p-value for that asset
                * ``best_protocol_idx``: column index of the best nominal p-value
                * ``best_adjusted_p``: the adjusted p-value at the best protocol
            - ``cross_asset``: dict containing:
                * ``nominal_p_values``: the per-asset best nominal p-values
                * ``adjusted_p_values``: adjusted p-values across assets (``method``)
                * ``rejected``: list of booleans per asset
                * ``n_assets``: number of assets with at least one valid protocol
                * ``n_rejected``: number of rejected assets
                * ``best_nominal_p``: the minimum cross-asset nominal p-value
                * ``best_asset_idx``: row index of the best asset
                * ``best_adjusted_p``: the cross-asset adjusted p-value at the best asset
            - ``total_n_rejected``: sum of per-asset n_rejected + cross_asset n_rejected
            - ``alpha``: the threshold used.

    Notes:
        - The per-asset correction uses the number of *valid* protocols in that row.
        - The cross-asset correction uses the number of assets that have at least
          one valid protocol.
        - Empty rows are skipped at the cross-asset level (they contribute no
          best nominal p-value).
        - The cross-asset correction is applied to the *nominal* (uncorrected)
          best p-value per asset, not the per-asset adjusted p-values. This
          mirrors the nested design: an asset must clear the within-asset
          correction before its evidence is eligible for the cross-asset test,
          but the cross-asset test's p-value is the raw best nominal p-value.
    """
    import math

    # Normalize input to list of lists
    matrix = []
    for row in p_value_matrix:
        matrix.append(list(row))

    n_assets = len(matrix)
    if n_assets == 0:
        return {
            "per_asset": [],
            "cross_asset": {
                "nominal_p_values": [],
                "adjusted_p_values": [],
                "rejected": [],
                "n_assets": 0,
                "n_rejected": 0,
                "best_nominal_p": None,
                "best_asset_idx": None,
                "best_adjusted_p": None,
            },
            "total_n_rejected": 0,
            "alpha": float(alpha),
        }

    # Process each asset (row)
    per_asset_results = []
    cross_asset_nominal = []  # best nominal p per asset
    asset_indices = []  # row index for each asset with valid data

    for asset_idx, row in enumerate(matrix):
        # Collect valid p-values for this asset
        valid = []
        for proto_idx, p in enumerate(row):
            try:
                pv = float(p)
            except Exception:
                pv = float("nan")
            if pv == pv and 0.0 <= pv <= 1.0:
                valid.append((proto_idx, pv))
            elif pv == pv and pv > 1.0:
                valid.append((proto_idx, 1.0))
            elif pv == pv and pv < 0.0:
                valid.append((proto_idx, 0.0))

        n_protocols = len(valid)
        adjusted = [1.0] * len(row)
        rejected = [False] * len(row)

        if n_protocols > 0:
            if method == "holm":
                _res = holm_stepdown(row, alpha=alpha)
                for i in range(len(row)):
                    adjusted[i] = float(_res["adjusted_p_values"][i])
                for i in range(len(row)):
                    rejected[i] = bool(_res["rejected"][i])
            else:
                # Bonferroni: p * n_protocols, capped at 1.0
                for proto_idx, pv in valid:
                    adj = pv * n_protocols
                    if adj > 1.0:
                        adj = 1.0
                    adjusted[proto_idx] = float(adj)

                # Rejections
                for i in range(len(row)):
                    rejected[i] = bool(adjusted[i] <= float(alpha))

            # Best nominal p-value and its index
            best_proto_idx, best_nominal_p = min(valid, key=lambda x: x[1])
            best_adjusted_p = adjusted[best_proto_idx]
            n_rejected = sum(1 for r in rejected if r)
        else:
            best_nominal_p = None
            best_proto_idx = None
            best_adjusted_p = None
            n_rejected = 0

        per_asset_results.append({
            "nominal_p_values": [float(p) if isinstance(p, (int, float)) and p == p else None for p in row],
            "adjusted_p_values": adjusted,
            "rejected": rejected,
            "n_protocols": n_protocols,
            "n_rejected": n_rejected,
            "best_nominal_p": best_nominal_p,
            "best_protocol_idx": best_proto_idx,
            "best_adjusted_p": best_adjusted_p,
        })

        if best_nominal_p is not None:
            cross_asset_nominal.append(best_nominal_p)
            asset_indices.append(asset_idx)

    # Cross-asset Bonferroni on per-asset best nominal p-values
    n_assets_valid = len(cross_asset_nominal)
    cross_asset_adjusted = [1.0] * n_assets_valid
    cross_asset_rejected = [False] * n_assets_valid

    if n_assets_valid > 0:
        if method == "holm":
            _res = holm_stepdown(cross_asset_nominal, alpha=alpha)
            cross_asset_adjusted = [float(v) for v in _res["adjusted_p_values"]]
            cross_asset_rejected = [bool(v) for v in _res["rejected"]]
        else:
            # Bonferroni: p * n_assets_valid, capped at 1.0
            for i, pv in enumerate(cross_asset_nominal):
                adj = pv * n_assets_valid
                if adj > 1.0:
                    adj = 1.0
                cross_asset_adjusted[i] = float(adj)
            for i in range(n_assets_valid):
                cross_asset_rejected[i] = bool(cross_asset_adjusted[i] <= float(alpha))

        best_cross_idx = cross_asset_nominal.index(min(cross_asset_nominal))
        best_asset_idx = asset_indices[best_cross_idx]
        best_nominal_p_cross = cross_asset_nominal[best_cross_idx]
        best_adjusted_p_cross = cross_asset_adjusted[best_cross_idx]
        cross_n_rejected = sum(1 for r in cross_asset_rejected if r)
    else:
        best_asset_idx = None
        best_nominal_p_cross = None
        best_adjusted_p_cross = None
        cross_n_rejected = 0

    total_n_rejected = sum(r["n_rejected"] for r in per_asset_results) + cross_n_rejected

    return {
        "per_asset": per_asset_results,
        "cross_asset": {
            "nominal_p_values": cross_asset_nominal,
            "adjusted_p_values": cross_asset_adjusted,
            "rejected": cross_asset_rejected,
            "n_assets": n_assets_valid,
            "n_rejected": cross_n_rejected,
            "best_nominal_p": best_nominal_p_cross,
            "best_asset_idx": best_asset_idx,
            "best_adjusted_p": best_adjusted_p_cross,
        },
        "total_n_rejected": total_n_rejected,
        "alpha": float(alpha),
    }


def _newey_west_long_run_variance(x: np.ndarray, bandwidth: Optional[int] = None) -> float:
    """Newey-West HAC long-run variance of a mean-zero series.

    Uses the Bartlett kernel with the common automatic bandwidth
    ``floor(4 * (T / 100) ** (2 / 9))``. Returns a non-negative variance; a
    degenerate (constant / too-short) input returns ``0.0``.
    """
    x = np.asarray(x, dtype=float).ravel()
    x = x - x.mean()
    T = x.shape[0]
    if T < 2:
        return 0.0
    if bandwidth is None:
        bandwidth = int(np.floor(4.0 * (T / 100.0) ** (2.0 / 9.0)))
    bandwidth = max(0, min(int(bandwidth), T - 1))
    gamma0 = float(np.dot(x, x)) / T
    var = gamma0
    for lag in range(1, bandwidth + 1):
        w = 1.0 - lag / (bandwidth + 1.0)
        gamma = float(np.dot(x[lag:], x[:-lag])) / T
        var += 2.0 * w * gamma
    return max(var, 0.0)


def _stationary_bootstrap_indices(n_obs: int, block_size: int, rng) -> np.ndarray:
    """Indices of a stationary (Politis-Romano) block-bootstrap resample.

    Blocks have geometrically distributed lengths with mean ``block_size`` and
    wrap around the sample (circular), preserving the serial dependence of the
    original series. The same index path is used for every strategy so the
    cross-sectional dependence of a strategy family is preserved.
    """
    p_new_block = 1.0 / float(block_size)
    idx = np.empty(n_obs, dtype=int)
    pos = int(rng.integers(0, n_obs))
    for i in range(n_obs):
        idx[i] = pos
        if rng.random() < p_new_block:
            pos = int(rng.integers(0, n_obs))
        else:
            pos = (pos + 1) % n_obs
    return idx


def reality_check_test(
    performance,
    benchmark=None,
    n_bootstrap: int = 1000,
    block_size: Optional[int] = None,
    seed: Optional[int] = None,
    studentize: bool = True,
    alpha: float = 0.05,
    ci_level: float = 0.95,
) -> Dict[str, Any]:
    """Family-wise Reality Check for the best of K strategies vs a benchmark.

    Implements White's (2000) Reality Check for a family of strategies and,
    optionally, its studentized variant (Hansen 2005, "A Test for Superiority
    of Predictive Ability"). The null hypothesis is that **no** strategy in
    the family has a positive expected per-period excess performance::

        H0: max_k E[f_{t,k}] <= 0        H1: max_k E[f_{t,k}] > 0

    where ``f_{t,k} = r_{t,k} - b_t`` is the per-period excess performance of
    strategy ``k`` over the benchmark. The test statistic is the largest
    (studentized) mean across the family, and its null distribution is
    obtained by a stationary block bootstrap that resamples the *same* time
    indices for every strategy (so the cross-sectional dependence of the
    family is preserved). This is a family-wise control that complements,
    and is distinct from, the per-strategy Deflated Sharpe Ratio (selection
    bias within one grid) and the Benjamini-Hochberg FDR control (the
    benchmark family). Rejecting H0 says the *best* strategy in the family
    beats the benchmark by more than luck; it does not by itself identify
    which strategy does so. Use :func:`romano_wolf_stepdown` when you need a
    family-wise-error-rate-controlled identification of the strategies driving
    a rejection.

    Args:
        performance: Array-like of per-period performance. Shape ``(T,)`` for a
            single strategy or ``(T, K)`` for ``K`` strategies (one column per
            strategy). Rows with any non-finite value (in ``performance`` or
            ``benchmark``) are dropped listwise so the strategies stay aligned.
        benchmark: Optional per-period benchmark return, shape ``(T,)``. When
            omitted, the raw ``performance`` is tested (H0: mean <= 0).
        n_bootstrap: Number of bootstrap resamples (default 1000).
        block_size: Mean block length for the stationary bootstrap. ``None``
            (default) selects ``max(2, round(T ** (1/3)))``.
        seed: RNG seed for reproducibility. ``None`` uses a fresh RNG.
        studentize: If ``True`` (default), studentize each strategy's mean by
            its Newey-West HAC standard error; if ``False``, use the raw
            (un-studentized) Reality Check statistic.
        alpha: Significance level used only to fill the ``significant`` field.
        ci_level: Confidence level for the per-strategy **marginal** percentile
            bootstrap confidence intervals of the mean excess performance
            (default 0.95), returned as ``ci_lower`` / ``ci_upper``. These
            intervals quantify each strategy's effect-size uncertainty
            pointwise -- they are *not* multiplicity-adjusted. For an
            FWER-adjusted effect-size interval use the ``simultaneous_ci_*``
            fields of :func:`romano_wolf_stepdown`.

    Returns:
        Dict with ``test_statistic``, ``p_value``, ``studentized``,
        ``n_strategies``, ``n_observations``, ``block_size``, ``n_bootstrap``,
        ``best_index`` (column index of the best strategy), ``best_mean``,
        ``means`` (per-strategy mean excess performance), ``ci_lower`` /
        ``ci_upper`` (per-strategy marginal percentile bootstrap confidence
        limits, aligned to the original column order), ``ci_level``,
        ``ci_method`` (``"marginal_percentile"``), ``alpha`` and
        ``significant``.

    References:
        - White, H. (2000). "A Reality Check for Data Snooping."
          Econometrica 68(5): 1097-1126.
        - Hansen, P. R. (2005). "A Test for Superiority of Predictive Ability."
          Journal of Business & Economic Statistics 23(4): 365-380.
        - Politis, D. N. & Romano, J. P. (1994). "The Stationary Bootstrap."
          JASA 89(428): 1303-1313.
    """
    F = np.asarray(performance, dtype=float)
    if F.ndim == 1:
        F = F.reshape(-1, 1)
    if F.ndim != 2:
        raise ValueError("performance must be 1-D or 2-D")
    T, K = F.shape
    if K < 1:
        raise ValueError("performance must contain at least one strategy")
    if int(n_bootstrap) < 1:
        raise ValueError("n_bootstrap must be >= 1")

    if benchmark is not None:
        b = np.asarray(benchmark, dtype=float).ravel()
        if b.shape[0] != T:
            raise ValueError(
                f"benchmark length {b.shape[0]} does not match performance rows {T}"
            )
        F = F - b.reshape(-1, 1)

    # Listwise deletion keeps every strategy aligned on the same rows.
    finite_rows = np.isfinite(F).all(axis=1)
    F = F[finite_rows]
    T = F.shape[0]
    if T < 2:
        raise ValueError("need at least 2 finite observations to run the test")

    if block_size is None:
        block_size = max(2, int(round(T ** (1.0 / 3.0))))
    block_size = max(2, min(int(block_size), T))

    means = F.mean(axis=0)
    best_index = int(np.argmax(means))
    best_mean = float(means[best_index])

    if studentize:
        omegas = np.array(
            [math.sqrt(_newey_west_long_run_variance(F[:, k])) for k in range(K)],
            dtype=float,
        )
        # Guard against a zero long-run variance (constant column) so the
        # studentized statistic stays finite.
        omegas = np.where(omegas > 0.0, omegas, 1.0)
        stat = math.sqrt(T) * means / omegas
    else:
        stat = math.sqrt(T) * means
    observed = float(np.max(stat))

    rng = np.random.default_rng(seed)
    exceed = 0
    # Retain every bootstrap mean so the same resamples can also produce
    # per-strategy marginal percentile confidence intervals for the mean
    # excess performance (returned as ci_lower / ci_upper). Reusing the
    # resamples that already drove the p-value keeps the intervals tied to
    # the test that was actually run rather than a second, independent draw.
    boot_means_all = np.empty((int(n_bootstrap), K), dtype=float)
    for b in range(int(n_bootstrap)):
        idx = _stationary_bootstrap_indices(T, block_size, rng)
        boot_means = F[idx].mean(axis=0)
        boot_means_all[b] = boot_means
        if studentize:
            boot_stat = math.sqrt(T) * (boot_means - means) / omegas
        else:
            boot_stat = math.sqrt(T) * (boot_means - means)
        if float(np.max(boot_stat)) >= observed:
            exceed += 1
    p_value = float(exceed) / float(n_bootstrap)

    lo_q = 100.0 * (1.0 - float(ci_level)) / 2.0
    hi_q = 100.0 * (1.0 + float(ci_level)) / 2.0
    ci_lo = np.percentile(boot_means_all, lo_q, axis=0)
    ci_hi = np.percentile(boot_means_all, hi_q, axis=0)

    return {
        "test_statistic": observed,
        "p_value": p_value,
        "studentized": bool(studentize),
        "n_strategies": int(K),
        "n_observations": int(T),
        "block_size": int(block_size),
        "n_bootstrap": int(n_bootstrap),
        "best_index": best_index,
        "best_mean": best_mean,
        "means": [float(m) for m in means],
        "ci_lower": [float(ci_lo[i]) for i in range(K)],
        "ci_upper": [float(ci_hi[i]) for i in range(K)],
        "ci_level": float(ci_level),
        "ci_method": "marginal_percentile",
        "alpha": float(alpha),
        "significant": bool(p_value <= float(alpha)),
    }


def romano_wolf_stepdown(
    performance,
    benchmark=None,
    n_bootstrap: int = 1000,
    block_size: Optional[int] = None,
    seed: Optional[int] = None,
    studentize: bool = True,
    alpha: float = 0.05,
    ci_level: float = 0.95,
) -> Dict[str, Any]:
    """Romano-Wolf (2005) stepdown procedure for a strategy family.

    Extends :func:`reality_check_test` so that, when the family-wise null is
    rejected, it also identifies *which* strategies drive the rejection while
    still controlling the family-wise error rate (FWER). The strategies are
    ordered by their (optionally studentized) test statistic and tested
    sequentially: at each step only the best *remaining* strategy is tested,
    using the largest bootstrap statistic over the surviving set. Once a step
    fails to reject, testing stops, so rejections form a prefix of the ordered
    strategies.

    The null and alternative match the Reality Check::

        H0: max_k E[f_{t,k}] <= 0        H1: max_k E[f_{t,k}] > 0

    with ``f_{t,k} = r_{t,k} - b_t`` the per-period excess performance of
    strategy ``k`` over the benchmark. The same stationary block-bootstrap
    resample indices are reused at every step (and across all strategies), so
    serial and cross-sectional dependence are preserved and the procedure is
    reproducible from ``seed``.

    Args:
        performance: Array-like of per-period performance. Shape ``(T,)`` for a
            single strategy or ``(T, K)`` for ``K`` strategies (one column per
            strategy). Rows with any non-finite value (in ``performance`` or
            ``benchmark``) are dropped listwise so the strategies stay aligned.
        benchmark: Optional per-period benchmark return, shape ``(T,)``.
        n_bootstrap: Number of bootstrap resamples (default 1000).
        block_size: Mean block length for the stationary bootstrap. ``None``
            (default) selects ``max(2, round(T ** (1/3)))``.
        seed: RNG seed for reproducibility. ``None`` uses a fresh RNG.
        studentize: If ``True`` (default), studentize each strategy's mean by
            its Newey-West HAC standard error; if ``False``, use the raw
            (un-studentized) Reality Check statistic.
        alpha: Family-wise significance level (default 0.05). Also sets the
            coverage of the simultaneous confidence bands: they are at
            ``1 - alpha``.
        ci_level: Confidence level for the per-strategy percentile bootstrap
            confidence intervals of the mean excess performance (default 0.95).
            These are *marginal* intervals that quantify each strategy's
            effect-size uncertainty; they are not multiplicity-adjusted. For an
            FWER-adjusted effect-size interval use the ``simultaneous_ci_*``
            fields, which are at ``1 - alpha`` (asymptotic max-t; when
            ``n_observations < 504`` the result carries
            ``simultaneous_ci_small_sample_warning`` because coverage may be
            approximate).

    Returns:
        Dict with ``ordered_indices`` (original column indices, best first),
        ``p_values`` (stepdown p-value at each step), ``adjusted_p_values``
        (running-max Romano-Wolf adjusted p-values, non-decreasing),
        ``rejected`` (per ordered strategy), ``n_rejected``, ``statistics``,
        ``means`` (both aligned to ``ordered_indices``), ``ci_lower`` /
        ``ci_upper`` (marginal percentile bootstrap confidence limits for each
        mean, aligned to ``ordered_indices``), ``ci_level``,
        ``simultaneous_ci_lower`` / ``simultaneous_ci_upper``
        (FWER-adjusted max-t simultaneous confidence limits, aligned to
        ``ordered_indices``), ``simultaneous_ci_level`` (``1 - alpha``),
        ``simultaneous_ci_critical_value``,
        ``simultaneous_ci_method`` (``"max-t"``), and
        ``simultaneous_ci_small_sample_warning`` (``str`` when
        ``n_observations < 504`` because the asymptotic band may undercover on
        short samples, else ``None``), ``n_strategies``, ``n_observations``,
        ``block_size``, ``n_bootstrap``, ``studentized`` and ``alpha``.

    References:
        - Romano, J. P. & Wolf, M. (2005). "Stepwise Multiple Testing as
          Formal Data Snooping." Journal of Econometrics 124(2): 317-338.
        - White, H. (2000). "A Reality Check for Data Snooping."
          Econometrica 68(5): 1097-1126.
        - Hansen, P. R. (2005). "A Test for Superior Predictive Ability."
          Journal of Business & Economic Statistics 23(4): 365-380.
    """
    F = np.asarray(performance, dtype=float)
    if F.ndim == 1:
        F = F.reshape(-1, 1)
    if F.ndim != 2:
        raise ValueError("performance must be 1-D or 2-D")
    T, K = F.shape
    if K < 1:
        raise ValueError("performance must contain at least one strategy")
    if int(n_bootstrap) < 1:
        raise ValueError("n_bootstrap must be >= 1")
    if not 0.0 < float(alpha) < 1.0:
        raise ValueError("alpha must be in (0, 1)")
    if not 0.0 < float(ci_level) < 1.0:
        raise ValueError("ci_level must be in (0, 1)")

    if benchmark is not None:
        b = np.asarray(benchmark, dtype=float).ravel()
        if b.shape[0] != T:
            raise ValueError(
                f"benchmark length {b.shape[0]} does not match performance rows {T}"
            )
        F = F - b.reshape(-1, 1)

    finite_rows = np.isfinite(F).all(axis=1)
    F = F[finite_rows]
    T = F.shape[0]
    if T < 2:
        raise ValueError("need at least 2 finite observations to run the test")

    if block_size is None:
        block_size = max(2, int(round(T ** (1.0 / 3.0))))
    block_size = max(2, min(int(block_size), T))

    means = F.mean(axis=0)
    if studentize:
        omegas = np.array(
            [math.sqrt(_newey_west_long_run_variance(F[:, k])) for k in range(K)],
            dtype=float,
        )
        omegas = np.where(omegas > 0.0, omegas, 1.0)
        stat = math.sqrt(T) * means / omegas
    else:
        omegas = np.ones(K, dtype=float)
        stat = math.sqrt(T) * means

    order = [int(i) for i in np.argsort(-stat, kind="stable")]

    # Precompute one bootstrap statistic per resample for every strategy, using
    # the same resample indices across all steps and strategies. The bootstrap
    # means are retained so the same resamples can also produce per-strategy
    # percentile confidence intervals for the mean excess performance.
    rng = np.random.default_rng(seed)
    boot_stats = np.empty((int(n_bootstrap), K), dtype=float)
    boot_means_all = np.empty((int(n_bootstrap), K), dtype=float)
    for b in range(int(n_bootstrap)):
        idx = _stationary_bootstrap_indices(T, block_size, rng)
        boot_means = F[idx].mean(axis=0)
        boot_means_all[b] = boot_means
        if studentize:
            boot_stats[b] = math.sqrt(T) * (boot_means - means) / omegas
        else:
            boot_stats[b] = math.sqrt(T) * (boot_means - means)

    lo_q = 100.0 * (1.0 - float(ci_level)) / 2.0
    hi_q = 100.0 * (1.0 + float(ci_level)) / 2.0
    ci_lo = np.percentile(boot_means_all, lo_q, axis=0)
    ci_hi = np.percentile(boot_means_all, hi_q, axis=0)

    # Simultaneous (FWER-adjusted) max-t confidence bands. The same bootstrap
    # resamples already used for the stepdown give the joint distribution of
    # the studentized strategy means. The (1 - alpha) quantile of the maximum
    # absolute bootstrap statistic is the critical value for a band that
    # covers every strategy's mean simultaneously with probability 1 - alpha.
    # Unlike the marginal percentile intervals above, these bands widen with
    # the family size and are the effect-size counterpart of the FWER control.
    # Asymptotic: measured joint coverage on zero-mean families (n_bootstrap=300,
    # alpha=0.05, 60 sims, seed 2026) was ~0.92 at T=252, ~0.93 at T=378, and
    # ~0.92 at T=504 for K=4-5, so short samples can undercover; interpret with
    # the small-sample warning below.
    max_abs_boot = np.max(np.abs(boot_stats), axis=1)
    sim_crit = float(np.percentile(max_abs_boot, 100.0 * (1.0 - float(alpha))))
    if studentize:
        sim_half_width = sim_crit * omegas / math.sqrt(T)
    else:
        sim_half_width = np.full(K, sim_crit / math.sqrt(T), dtype=float)
    sim_lo = means - sim_half_width
    sim_hi = means + sim_half_width
    sim_warning = None
    if T < 504:
        sim_warning = (
            "max-t simultaneous bands are asymptotic and may undercover on short samples "
            f"(n_observations={int(T)} < 504); interpret coverage as approximate"
        )

    raw_p: List[float] = []
    remaining = list(order)
    while remaining:
        observed = float(stat[remaining[0]])
        boot_max = boot_stats[:, remaining].max(axis=1)
        raw_p.append(float(np.mean(boot_max >= observed)))
        remaining = remaining[1:]

    adjusted: List[float] = []
    running = 0.0
    for p in raw_p:
        running = max(running, p)
        adjusted.append(float(running))

    rejected = [bool(p <= float(alpha)) for p in adjusted]
    return {
        "ordered_indices": order,
        "p_values": raw_p,
        "adjusted_p_values": adjusted,
        "rejected": rejected,
        "n_rejected": int(sum(1 for r in rejected if r)),
        "statistics": [float(stat[i]) for i in order],
        "means": [float(means[i]) for i in order],
        "ci_lower": [float(ci_lo[i]) for i in order],
        "ci_upper": [float(ci_hi[i]) for i in order],
        "ci_level": float(ci_level),
        "simultaneous_ci_lower": [float(sim_lo[i]) for i in order],
        "simultaneous_ci_upper": [float(sim_hi[i]) for i in order],
        "simultaneous_ci_level": float(1.0 - float(alpha)),
        "simultaneous_ci_critical_value": sim_crit,
        "simultaneous_ci_method": "max-t",
        "simultaneous_ci_small_sample_warning": sim_warning,
        "n_strategies": int(K),
        "n_observations": int(T),
        "block_size": int(block_size),
        "n_bootstrap": int(n_bootstrap),
        "studentized": bool(studentize),
        "alpha": float(alpha),
    }


def hierarchical_risk_parity(
    returns: pd.DataFrame,
    min_weight: float = 0.0,
    max_weight: float = 1.0,
    linkage_method: str = "single",
) -> pd.Series:
    """
    Hierarchical Risk Parity (HRP) portfolio allocation.

    Implements the algorithm from Lopez de Prado (2016): builds a hierarchical
    clustering of assets based on their correlation structure, then recursively
    allocates capital using inverse-variance weighting within each cluster.
    This produces diversified portfolios that are more robust to estimation
    error than mean-variance optimization.

    Steps:
    1. Compute correlation matrix from returns.
    2. Convert to distance matrix: d[i,j] = sqrt((1 - corr[i,j]) / 2).
    3. Hierarchical clustering (single linkage by default) on the distance matrix.
    4. Quasi-diagonalize the correlation matrix by reordering assets along the
       dendrogram leaves.
    5. Recursive bisection: at each split, allocate capital between the two
       sub-clusters in proportion to their inverse variance (using cluster
       variance with equal weights inside each cluster).

    Args:
        returns: DataFrame of asset returns (rows = dates, columns = symbols).
            Must have at least 2 assets and sufficient observations for a
            stable correlation estimate.
        min_weight: Minimum weight per asset (default 0.0, no shorting).
        max_weight: Maximum weight per asset (default 1.0).
        linkage_method: Hierarchical clustering linkage method. Options:
            'single', 'complete', 'average', 'ward'. Default 'single' matches
            the original HRP paper.

    Returns:
        Series of portfolio weights indexed by asset symbol, summing to 1.0
        (within numerical tolerance). Weights are clipped to [min_weight, max_weight]
        and renormalized.

    Raises:
        ValueError: If returns has fewer than 2 assets, insufficient observations,
            or if the correlation matrix is not positive definite.
    """
    if dendrogram is None or linkage is None or squareform is None:
        raise ImportError(
            "hierarchical_risk_parity requires scipy. "
            "Install with: pip install scipy"
        )
    if not isinstance(returns, pd.DataFrame):
        raise TypeError("returns must be a pandas DataFrame")
    if returns.shape[1] < 2:
        raise ValueError("HRP requires at least 2 assets")
    if returns.shape[0] < 2:
        raise ValueError("Insufficient observations for correlation estimation")

    # Check for any all-NaN columns in the original data
    all_nan_cols = returns.columns[returns.isna().all()].tolist()
    if all_nan_cols:
        raise ValueError(f"Assets with all-NaN returns not allowed: {all_nan_cols}")

    # Clean returns: fill NaN with column mean (handles leading/trailing NaN)
    clean_returns = returns.fillna(returns.mean())
    if clean_returns.isna().any().any():
        raise ValueError("Returns contain NaN values that could not be filled")

    # --- Step 1: Correlation matrix ---
    corr = clean_returns.corr()
    if not np.allclose(corr.values, corr.values.T):
        raise ValueError("Correlation matrix is not symmetric")
    if (np.diag(corr.values) <= 0).any():
        raise ValueError("Correlation matrix has non-positive diagonal")

    # Regularize correlation matrix to avoid zero distances (perfect correlation)
    # Add small diagonal ridge for numerical stability
    n = corr.shape[0]
    corr_reg = corr.values + np.eye(n) * 1e-10
    # Re-normalize to ensure diagonal is exactly 1
    d = np.sqrt(np.diag(corr_reg))
    corr_reg = corr_reg / np.outer(d, d)

    # Check positive definiteness (allow small numerical tolerance)
    eigvals = np.linalg.eigvalsh(corr_reg)
    if eigvals.min() < -1e-10:
        raise ValueError("Correlation matrix is not positive definite")

    # --- Step 2: Distance matrix ---
    # d[i,j] = sqrt((1 - corr[i,j]) / 2)  -- metric on correlation space
    dist = np.sqrt((1 - corr_reg) / 2)
    np.fill_diagonal(dist, 0.0)

    # --- Step 3: Hierarchical clustering ---
    # Convert to condensed distance vector for linkage
    dist_condensed = squareform(dist, checks=False)
    link = linkage(dist_condensed, method=linkage_method)

    # --- Step 4: Quasi-diagonalization (get leaf order) ---
    dendro = dendrogram(link, no_plot=True)
    leaf_order = dendro["leaves"]
    ordered_assets = [clean_returns.columns[i] for i in leaf_order]

    # --- Step 5: Recursive bisection with inverse-variance allocation ---
    # Build a tree from the linkage matrix for proper top-down traversal.
    # Linkage matrix rows: [cluster1, cluster2, distance, count]
    # Original observations: indices 0 to n-1
    # Merged clusters: indices n to 2n-2
    n_assets = len(ordered_assets)
    # Map from cluster index (in linkage) to list of asset indices (in ordered_assets)
    cluster_members = {i: [i] for i in range(n_assets)}
    for i, row in enumerate(link):
        c1, c2 = int(row[0]), int(row[1])
        new_idx = n_assets + i
        cluster_members[new_idx] = cluster_members[c1] + cluster_members[c2]
    root_cluster = 2 * n_assets - 2

    def _cluster_variance(asset_indices: List[int]) -> float:
        """Variance of an equal-weighted portfolio of the given asset indices."""
        if not asset_indices:
            return 0.0
        if len(asset_indices) == 1:
            return float(clean_returns.iloc[:, asset_indices[0]].var())
        sub_ret = clean_returns.iloc[:, asset_indices]
        w = np.ones(len(asset_indices)) / len(asset_indices)
        cov = sub_ret.cov().values
        return float(w @ cov @ w)

    def _recursive_bisection(cluster_idx: int, weight: float = 1.0) -> Dict[str, float]:
        """Recursively bisect the dendrogram tree from the top down."""
        if cluster_idx < n_assets:
            # Leaf node: single asset
            return {ordered_assets[cluster_idx]: weight}

        # Internal node: find its two children in the linkage matrix
        # The linkage matrix rows correspond to clusters n_assets to 2n_assets-2
        link_row_idx = cluster_idx - n_assets
        if link_row_idx < 0 or link_row_idx >= len(link):
            # Should not happen for valid cluster_idx
            return {}

        c1 = int(link[link_row_idx, 0])
        c2 = int(link[link_row_idx, 1])

        # Get asset indices for each child cluster
        left_indices = cluster_members[c1]
        right_indices = cluster_members[c2]

        # Compute cluster variances
        var_left = _cluster_variance(left_indices)
        var_right = _cluster_variance(right_indices)

        # Inverse-variance allocation
        total_var = var_left + var_right
        if total_var == 0:
            alpha = 0.5
        else:
            alpha = var_right / total_var  # weight to left cluster

        weights = {}
        weights.update(_recursive_bisection(c1, weight * alpha))
        weights.update(_recursive_bisection(c2, weight * (1 - alpha)))
        return weights

    raw_weights = _recursive_bisection(root_cluster)

    # Apply bounds and renormalize
    weights_series = pd.Series(raw_weights)
    weights_series = weights_series.clip(lower=min_weight, upper=max_weight)
    total = weights_series.sum()
    if total > 0:
        weights_series = weights_series / total
    else:
        # Fallback: equal weight
        weights_series = pd.Series(1.0 / len(weights_series), index=weights_series.index)

    return weights_series


def _print_sweep_resolution_note(results: List[Dict[str, Any]]) -> None:
    """Explain the resolution columns of a sweep table.

    The wording is the single-run path's: the block is a measurement, not a
    correction. Nothing printed here changes a swept number or a verdict.
    """
    resolutions = [
        r.get("test_resolution") for r in results
        if isinstance(r.get("test_resolution"), dict)
    ]
    if not resolutions:
        return

    # A significance test was run when the block carries its scope.
    tested = [
        res for res in resolutions
        if not (
            res.get("n_test_observations") is None
            and res.get("n_parameter_trials") is None
            and res.get("n_benchmarks") is None
        )
    ]
    if not tested:
        print(
            "\nTest resolution (measurement, not a correction): no significance "
            "test was run on these sweep points, so there is no resolution to "
            "report and the minSR column is n/a."
        )
        return

    scope_text = ""
    scopes = {
        (res.get("n_test_observations"), res.get("n_parameter_trials"))
        for res in tested
    }
    if len(scopes) == 1:
        n_obs, trials = next(iter(scopes))
        parts = []
        if n_obs is not None:
            parts.append(f"{n_obs} test observation(s)")
        if trials is not None:
            parts.append(f"{trials} parameter trial(s)")
        if parts:
            scope_text = "With " + ", ".join(parts) + ", "

    print(
        "\nTest resolution (measurement, not a correction): "
        f"{scope_text}minSR is the smallest annualized Sharpe each sweep "
        "point's own significance test could confirm at this sample size. A "
        "point marked 'below resolution' has a Sharpe the sample cannot "
        "distinguish from zero: its outcome measures the sample, not the "
        "strategy."
    )

    bounds = {res.get("plausible_max_annualized_sharpe") for res in tested}
    beyond = any(res.get("sharpe_beyond_plausible_bound") for res in tested)
    if beyond and len(bounds) == 1:
        bound = next(iter(bounds))
        try:
            bound_text = f"{float(bound):.2f}"
        except (TypeError, ValueError):
            bound_text = None
        if bound_text is not None:
            print(
                "The threshold exceeds the stated plausibility bound (annualized "
                f"Sharpe <= {bound_text}), so at this sample size it measures "
                "the sample, not the strategy."
            )
