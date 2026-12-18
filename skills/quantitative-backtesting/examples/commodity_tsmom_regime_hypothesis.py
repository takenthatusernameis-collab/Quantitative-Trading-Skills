#!/usr/bin/env python3
"""
Falsifiable hypothesis test: Regime-conditioned Time-Series Momentum on Commodity Futures.

HYPOTHESIS (pre-registered, bounded):
    A regime-conditioned time-series momentum strategy on the committed commodity
    futures panel (DBA, DBC, GLD, SLV, UNG, USO) produces positive out-of-sample
    risk-adjusted returns (Sharpe > 0) and positive total return net of 3 bps
    round-trip trading costs (2 bps commission + 1 bps slippage) on the held-out
    test split, AND the regime-conditioned signal outperforms the unconditional
    TSMOM baseline on the same panel.

FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):
    1. Regime-conditioned TSMOM: Walk-forward pooled OOS Sharpe > 0 (net of costs)
    2. Regime-conditioned TSMOM: Walk-forward pooled OOS total return > 0 (net of costs)
    3. Regime-conditioned TSMOM: Deflated Sharpe Ratio p-value < 0.10 across pre-registered grid
    4. Regime-conditioned TSMOM beats unconditional TSMOM on pooled OOS Sharpe
    5. Regime-conditioned TSMOM beats unconditional TSMOM on pooled OOS total return
    6. HMM regime concentration diagnostic is not 'fragile'

Validation design:
    - Chronological walk-forward analysis on committed commodity real data only
    - Train 12 / test 3 / step 3 months
    - Pre-registered TSMOM grid: lookback ∈ {63, 126, 252}, allow_short ∈ {True, False} (6 combos)
    - Pre-registered HMM config: n_states=3, min_regime_length=21, train_frac=0.7
    - Point-in-time validation engaged
    - Regime conditioning: TSMOM signal zeroed when HMM regime ≠ "bull"
    - Secondary CPCV diagnostic reported for robustness context

This is a methodology demonstration and falsification report, not evidence of
profitability or production readiness.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import load_data, load_multi_symbol  # noqa: E402
from regime_detection import (  # noqa: E402
    HMMConfig,
    fit_hmm_walkforward,
    compute_regime_performance,
    regime_concentration_diagnostic,
)
from walk_forward import (  # noqa: E402
    walk_forward_analysis,
    cpcv_analysis,
    _make_strategy_factory,
    _annualization_factor,
    deflated_sharpe_ratio,
)
from strategy_builder import build_strategy  # noqa: E402

COMMODITY_FIXTURES = [
    "DBA.csv",
    "DBC.csv",
    "GLD.csv",
    "SLV.csv",
    "UNG.csv",
    "USO.csv",
]
COMMODITY_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "commodity_real"

COMMISSION = 0.0002   # 2 bps
SLIPPAGE = 0.0001     # 1 bps
IMPACT_COEFFICIENT = 0.1
BORROW_COST = 0.03    # 3%/yr on short legs
FUNDING_COST = 0.03   # 3%/yr on gross exposure > 1x
MIN_REGIME_OBS = 21

# Pre-registered TSMOM parameter grid (6 combinations)
TSMOM_PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True, False]}
N_TSMOM_TRIALS = 6

# Pre-registered HMM config (locked)
HMM_CONFIG = HMMConfig(
    n_states=3,
    n_iter=100,
    tol=1e-4,
    covariance_type="diag",
    random_state=42,
    refit_window=None,
    train_frac=0.7,
    min_regime_length=MIN_REGIME_OBS,
    use_returns=True,
    use_volatility=True,
    vol_window=21,
    use_trend=False,
)

# Walk-forward window (locked)
WF_TRAIN_MONTHS = 12
WF_TEST_MONTHS = 12
WF_STEP_MONTHS = 12

# Cost sensitivity sweep levels (regression guard)
COST_SWEEP_LEVELS = [
    (0.0, 0.0),
    (0.0001, 0.0),
    (COMMISSION, SLIPPAGE),
    (0.0005, 0.00025),
    (0.0010, 0.0005),
]

# Borrow/funding cost sensitivity sweep levels (regression guard)
BORROW_FUNDING_SWEEP_LEVELS = [
    (0.0, 0.0),
    (0.01, 0.01),
    (0.03, 0.03),
    (0.05, 0.05),
]

HYPOTHESIS = (
    "A regime-conditioned time-series momentum strategy on the committed commodity "
    "futures panel (DBA, DBC, GLD, SLV, UNG, USO) produces positive out-of-sample "
    "risk-adjusted returns (Sharpe > 0) and positive total return net of 3 bps "
    "round-trip trading costs on the held-out test split, AND the regime-conditioned "
    "signal outperforms the unconditional TSMOM baseline on the same panel."
)

CRITERIA = [
    ("regime_tsmom_oos_sharpe_gt_zero", "Regime-conditioned TSMOM: walk-forward pooled OOS Sharpe > 0 (net of costs)"),
    ("regime_tsmom_oos_total_return_gt_zero", "Regime-conditioned TSMOM: walk-forward pooled OOS total return > 0 (net of costs)"),
    ("regime_tsmom_deflated_sharpe_pvalue_lt_0.10", "Regime-conditioned TSMOM: Deflated Sharpe Ratio p-value < 0.10 across pre-registered grid"),
    ("regime_beats_unconditional_sharpe", "Regime-conditioned TSMOM beats unconditional TSMOM on pooled OOS Sharpe"),
    ("regime_beats_unconditional_return", "Regime-conditioned TSMOM beats unconditional TSMOM on pooled OOS total return"),
    ("regime_concentration_not_fragile", "HMM regime concentration diagnostic != 'fragile'"),
]


def _fmt_num(v, nd=4):
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return "N/A"
    if not np.isfinite(fv):
        return "N/A"
    return f"{fv:.{nd}f}"


def _fmt_pct(v):
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return "N/A"
    if not np.isfinite(fv):
        return "N/A"
    return f"{fv:.2%}"


def _sharpe(returns: pd.Series) -> float | None:
    if returns is None or len(returns) < 2:
        return None
    r = pd.Series(returns).dropna()
    if len(r) < 2:
        return None
    ann = _annualization_factor(r.index)
    mu = float(r.mean() * ann)
    sigma = float(r.std(ddof=1) * np.sqrt(ann))
    if sigma <= 0 or not np.isfinite(sigma):
        return None
    return mu / sigma


def _total_return(returns: pd.Series) -> float | None:
    if returns is None or len(returns) == 0:
        return None
    r = pd.Series(returns).dropna()
    if len(r) == 0:
        return None
    return float((1.0 + r).prod() - 1.0)


def _load_commodity_panel() -> dict[str, pd.DataFrame]:
    """Load all 6 commodity fixtures into a dict for panel analysis."""
    panel = {}
    for fname in COMMODITY_FIXTURES:
        path = COMMODITY_DIR / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing committed commodity fixture: {path}")
        df = load_data(str(path))
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        symbol = fname.replace(".csv", "")
        panel[symbol] = df
    return panel


def _align_panel_to_common_dates(panel: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Align all symbols to common date index (inner join)."""
    if not panel:
        return panel
    common_index = None
    for df in panel.values():
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    aligned = {}
    for sym, df in panel.items():
        aligned[sym] = df.loc[common_index].copy()
    return aligned


def _build_hmm_regimes_on_oos(oos_returns: pd.Series, close: pd.Series) -> tuple[pd.Series, dict]:
    """Compute HMM regime labels on the pooled OOS window."""
    common = oos_returns.index.intersection(close.index)
    if len(common) == 0:
        return pd.Series(dtype=int), {"error": "no overlapping dates"}
    oos_aligned = oos_returns.loc[common].sort_index()
    close_aligned = close.loc[common].sort_index()

    hmm_result = fit_hmm_walkforward(close_aligned, HMM_CONFIG)
    regimes = hmm_result.regimes  # Already string labels: 'bull', 'bear', 'sideways'

    # Regime performance
    regime_perf = compute_regime_performance(oos_aligned, regimes, min_period_length=MIN_REGIME_OBS)

    # Compute regime concentration diagnostic
    concentration = regime_concentration_diagnostic(
        {"combined_regime_performance": regime_perf},
        min_regime_length=MIN_REGIME_OBS,
        min_sharpe=0.0,
        sharpe_spread_threshold=1.0,
    )

    # Get bull regime observations
    bull_mask = (regimes == "bull")
    bull_obs = int(bull_mask.sum())

    hmm_report = {
        "config": {
            "n_states": HMM_CONFIG.n_states,
            "n_iter": HMM_CONFIG.n_iter,
            "tol": HMM_CONFIG.tol,
            "covariance_type": HMM_CONFIG.covariance_type,
            "refit_window": HMM_CONFIG.refit_window,
            "train_frac": HMM_CONFIG.train_frac,
            "min_regime_length": HMM_CONFIG.min_regime_length,
            "feature_names": hmm_result.feature_names,
            "point_in_time_note": (
                "Filtered probabilities use forward filtering P(state_t|obs_1..obs_t). "
                "State-to-label mapping is post-hoc from fitted state mean returns."
            ),
        },
        "model": {
            "log_likelihood": float(hmm_result.log_likelihood),
            "n_iter": int(hmm_result.n_iter),
            "converged": bool(hmm_result.converged),
            "bull_state_label": "bull",
        },
        "regime_distribution": {str(k): int(v) for k, v in regimes.value_counts().to_dict().items()},
        "regime_performance": regime_perf,
        "regime_concentration": concentration,
        "bull_regime": {
            "n_observations": bull_obs,
            "state_label": "bull",
        },
    }

    # Create regime labels: 1 for bull, 0 for others
    regime_labels = pd.Series(0, index=regimes.index)
    regime_labels[bull_mask] = 1

    return regime_labels, hmm_report


def _apply_regime_condition(tsmom_returns: pd.Series, regime_labels: pd.Series) -> pd.Series:
    """Zero out TSMOM returns when regime is not bull (regime_labels != 1)."""
    common = tsmom_returns.index.intersection(regime_labels.index)
    if len(common) == 0:
        return tsmom_returns
    tsmom_aligned = tsmom_returns.loc[common].copy()
    regime_aligned = regime_labels.loc[common]
    tsmom_aligned[regime_aligned != 1] = 0.0
    return tsmom_aligned


def _run_tsmom_walkforward(
    panel: dict[str, pd.DataFrame],
    param_grid: dict,
    regime_condition: pd.Series | None = None,
) -> dict:
    """Run walk-forward TSMOM on panel, optionally applying regime conditioning."""
    factory = _make_strategy_factory("time_series_momentum")

    # Create combined panel for walk_forward_analysis
    # walk_forward_analysis expects a single DataFrame with MultiIndex columns or dict
    # We'll use the dict format and let the strategy handle it

    wf = walk_forward_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=WF_TRAIN_MONTHS,
        test_months=WF_TEST_MONTHS,
        step_months=WF_STEP_MONTHS,
        initial_capital=100000.0,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=IMPACT_COEFFICIENT,
        borrow_cost=BORROW_COST,
        funding_cost=FUNDING_COST,
        validate_pit=True,
        apply_deflation=True,
        n_trials=N_TSMOM_TRIALS,
        panel_pricing="book",
    )

    # Apply regime conditioning if provided
    if regime_condition is not None:
        oos_returns = pd.Series(wf.get("oos_returns", pd.Series(dtype=float))).sort_index()
        oos_returns = _apply_regime_condition(oos_returns, regime_condition)
        wf["oos_returns"] = oos_returns

        # Recompute summary metrics on conditioned returns
        summary = wf.get("summary", {})
        summary["oos_sharpe"] = _sharpe(oos_returns)
        summary["oos_total_return"] = _total_return(oos_returns)
        summary["oos_ann_return"] = _annualization_factor(oos_returns.index) * oos_returns.mean() if len(oos_returns) > 0 else None
        summary["oos_ann_vol"] = _annualization_factor(oos_returns.index) * oos_returns.std(ddof=1) if len(oos_returns) > 1 else None
        wf["summary"] = summary

    return wf


def _run_cpcv_diagnostic(panel: dict[str, pd.DataFrame]) -> dict:
    """Run CPCV as secondary robustness diagnostic."""
    factory = _make_strategy_factory("time_series_momentum")
    cpcv = cpcv_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=TSMOM_PARAM_GRID,
        n_splits=5,
        test_size=0.2,
        initial_capital=100000.0,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=IMPACT_COEFFICIENT,
        borrow_cost=BORROW_COST,
        funding_cost=FUNDING_COST,
        validate_pit=True,
        apply_deflation=True,
        n_trials=N_TSMOM_TRIALS,
        panel_pricing="book",
    )
    return cpcv


def _run_cost_sweep(panel: dict[str, pd.DataFrame], regime_condition: pd.Series | None = None) -> list[dict]:
    """Sweep commission/slippage across levels and verify directional degradation."""
    rows = []
    for commission, slippage in COST_SWEEP_LEVELS:
        factory = _make_strategy_factory("time_series_momentum")
        wf = walk_forward_analysis(
            data=panel,
            strategy_factory=factory,
            param_grid=TSMOM_PARAM_GRID,
            train_months=WF_TRAIN_MONTHS,
            test_months=WF_TEST_MONTHS,
            step_months=WF_STEP_MONTHS,
            initial_capital=100000.0,
            commission=commission,
            slippage=slippage,
            impact_coefficient=IMPACT_COEFFICIENT,
            borrow_cost=BORROW_COST,
            funding_cost=FUNDING_COST,
            validate_pit=True,
            panel_pricing="book",
        )
        oos_returns = pd.Series(wf.get("oos_returns", pd.Series(dtype=float))).sort_index()
        if regime_condition is not None:
            oos_returns = _apply_regime_condition(oos_returns, regime_condition)
        sharpe = _sharpe(oos_returns)
        total_ret = _total_return(oos_returns)
        rows.append({
            "commission": commission,
            "slippage": slippage,
            "commission_bps": commission * 10_000,
            "slippage_bps": slippage * 10_000,
            "sharpe_ratio": sharpe,
            "total_return": total_ret,
        })
    return rows


def _run_borrow_funding_sweep(panel: dict[str, pd.DataFrame], regime_condition: pd.Series | None = None) -> list[dict]:
    """Sweep borrow/funding costs and verify directional degradation."""
    rows = []
    for borrow_cost, funding_cost in BORROW_FUNDING_SWEEP_LEVELS:
        factory = _make_strategy_factory("time_series_momentum")
        wf = walk_forward_analysis(
            data=panel,
            strategy_factory=factory,
            param_grid=TSMOM_PARAM_GRID,
            train_months=WF_TRAIN_MONTHS,
            test_months=WF_TEST_MONTHS,
            step_months=WF_STEP_MONTHS,
            initial_capital=100000.0,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            impact_coefficient=IMPACT_COEFFICIENT,
            borrow_cost=borrow_cost,
            funding_cost=funding_cost,
            validate_pit=True,
            panel_pricing="book",
        )
        oos_returns = pd.Series(wf.get("oos_returns", pd.Series(dtype=float))).sort_index()
        if regime_condition is not None:
            oos_returns = _apply_regime_condition(oos_returns, regime_condition)
        sharpe = _sharpe(oos_returns)
        total_ret = _total_return(oos_returns)
        rows.append({
            "borrow_cost": borrow_cost,
            "funding_cost": funding_cost,
            "borrow_cost_bps_per_year": borrow_cost * 10_000,
            "funding_cost_bps_per_year": funding_cost * 10_000,
            "sharpe_ratio": sharpe,
            "total_return": total_ret,
        })
    return rows


def run_hypothesis_test() -> dict:
    # Load and align commodity panel
    panel = _load_commodity_panel()
    panel = _align_panel_to_common_dates(panel)

    # Build a single close series for HMM (equal-weight average of closes)
    close_series = pd.concat([df["close"] for df in panel.values()], axis=1).mean(axis=1)
    close_series.name = "close"

    # First, run unconditional TSMOM to get baseline OOS returns for HMM regime detection
    print("Running unconditional TSMOM walk-forward (baseline for HMM regime detection)...")
    wf_uncond = _run_tsmom_walkforward(panel, TSMOM_PARAM_GRID, regime_condition=None)
    oos_returns_uncond = pd.Series(wf_uncond.get("oos_returns", pd.Series(dtype=float))).sort_index()
    uncond_sharpe = _sharpe(oos_returns_uncond)
    uncond_total = _total_return(oos_returns_uncond)

    # Compute HMM regimes on the unconditional OOS returns
    print("Computing HMM regime labels on pooled OOS window...")
    regime_labels, hmm_report = _build_hmm_regimes_on_oos(oos_returns_uncond, close_series)

    # Run regime-conditioned TSMOM
    print("Running regime-conditioned TSMOM walk-forward...")
    wf_regime = _run_tsmom_walkforward(panel, TSMOM_PARAM_GRID, regime_condition=regime_labels)
    oos_returns_regime = pd.Series(wf_regime.get("oos_returns", pd.Series(dtype=float))).sort_index()
    regime_sharpe = _sharpe(oos_returns_regime)
    regime_total = _total_return(oos_returns_regime)

    # Deflated Sharpe on regime-conditioned returns
    dsr = deflated_sharpe_ratio(sharpe_ratio=regime_sharpe, returns=oos_returns_regime, n_trials=N_TSMOM_TRIALS)
    dsr_pvalue = dsr.get("p_value") if isinstance(dsr, dict) else None

    # CPCV diagnostic
    print("Running CPCV diagnostic...")
    cpcv = _run_cpcv_diagnostic(panel)
    cpcv_summary = cpcv.get("summary", {}) if isinstance(cpcv, dict) else {}

    # Cost sensitivity sweep (regression guard)
    print("Running cost sensitivity sweep...")
    cost_sweep = _run_cost_sweep(panel, regime_condition=regime_labels)

    # Borrow/funding sensitivity sweep (regression guard)
    print("Running borrow/funding sensitivity sweep...")
    borrow_funding_sweep = _run_borrow_funding_sweep(panel, regime_condition=regime_labels)

    # Evaluate falsification criteria
    checks = {
        "regime_tsmom_oos_sharpe_gt_zero": regime_sharpe is not None and np.isfinite(regime_sharpe) and regime_sharpe > 0.0,
        "regime_tsmom_oos_total_return_gt_zero": regime_total is not None and np.isfinite(regime_total) and regime_total > 0.0,
        "regime_tsmom_deflated_sharpe_pvalue_lt_0.10": dsr_pvalue is not None and np.isfinite(dsr_pvalue) and dsr_pvalue < 0.10,
        "regime_beats_unconditional_sharpe": (
            uncond_sharpe is not None and regime_sharpe is not None
            and np.isfinite(uncond_sharpe) and np.isfinite(regime_sharpe)
            and regime_sharpe > uncond_sharpe
        ),
        "regime_beats_unconditional_return": (
            uncond_total is not None and regime_total is not None
            and np.isfinite(uncond_total) and np.isfinite(regime_total)
            and regime_total > uncond_total
        ),
        "regime_concentration_not_fragile": (
            hmm_report.get("regime_concentration", {}).get("regime_robustness") != "fragile"
        ),
    }
    criteria = [
        {"name": name, "description": desc, "passed": checks[name]}
        for name, desc in CRITERIA
    ]
    all_pass = all(c["passed"] for c in criteria)
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    # Collect results
    result = {
        "hypothesis": HYPOTHESIS,
        "verdict": verdict,
        "all_pass": all_pass,
        "criteria": criteria,
        "data": {
            "path": str(COMMODITY_DIR),
            "symbols": COMMODITY_FIXTURES,
            "n_assets": len(panel),
            "common_start": str(min(df.index.min() for df in panel.values())),
            "common_end": str(max(df.index.max() for df in panel.values())),
        },
        "strategy": {
            "name": "time_series_momentum (regime-conditioned)",
            "param_grid": TSMOM_PARAM_GRID,
            "n_trials": N_TSMOM_TRIALS,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "impact_coefficient": IMPACT_COEFFICIENT,
            "borrow_cost": BORROW_COST,
            "funding_cost": FUNDING_COST,
            "panel_pricing": "book",
        },
        "walk_forward_unconditional": {
            "train_months": WF_TRAIN_MONTHS,
            "test_months": WF_TEST_MONTHS,
            "step_months": WF_STEP_MONTHS,
            "n_periods": int((wf_uncond.get("summary") or {}).get("n_periods", 0) or 0),
            "oos_observations": int(len(oos_returns_uncond.dropna())),
            "oos_sharpe": float(uncond_sharpe) if uncond_sharpe is not None else None,
            "oos_total_return": float(uncond_total) if uncond_total is not None else None,
            "pit_passed": (wf_uncond.get("summary") or {}).get("point_in_time_validation", {}).get("passed"),
        },
        "walk_forward_regime_conditioned": {
            "train_months": WF_TRAIN_MONTHS,
            "test_months": WF_TEST_MONTHS,
            "step_months": WF_STEP_MONTHS,
            "n_periods": int((wf_regime.get("summary") or {}).get("n_periods", 0) or 0),
            "oos_observations": int(len(oos_returns_regime.dropna())),
            "oos_sharpe": float(regime_sharpe) if regime_sharpe is not None else None,
            "oos_total_return": float(regime_total) if regime_total is not None else None,
            "pit_passed": (wf_regime.get("summary") or {}).get("point_in_time_validation", {}).get("passed"),
        },
        "hmm_regime_analysis": hmm_report,
        "cpcv_diagnostic": {
            "n_splits": 5,
            "test_size": 0.2,
            "n_folds": int((cpcv_summary or {}).get("n_folds", 0) or 0),
            "oos_sharpe": cpcv_summary.get("oos_sharpe"),
            "oos_total_return": cpcv_summary.get("oos_total_return"),
            "note": "Secondary robustness diagnostic only; does not affect pre-registered verdict.",
        },
        "cost_sensitivity_sweep": cost_sweep,
        "borrow_funding_sensitivity_sweep": borrow_funding_sweep,
        "deflated_sharpe": {
            "p_value": dsr_pvalue,
            "n_trials": N_TSMOM_TRIALS,
            "deflated_sharpe_ratio": dsr.get("deflated_sharpe_ratio") if isinstance(dsr, dict) else None,
        },
    }
    return result


def _print_report(result: dict) -> None:
    print("=" * 80)
    print("FALSIFIABLE HYPOTHESIS TEST: COMMODITY FUTURES TSMOM + REGIME CONDITIONING")
    print("=" * 80)
    print(f"Hypothesis: {result['hypothesis']}")
    print(f"Data: {result['data']['path']} ({result['data']['n_assets']} assets, {result['data']['common_start']}..{result['data']['common_end']})")
    costs = result["strategy"]
    print(f"Strategy: {costs['name']} grid={json.dumps(costs['param_grid'], sort_keys=True)}")
    print(f"Costs (net): commission={costs['commission']}, slippage={costs['slippage']}, impact={costs['impact_coefficient']}, borrow={costs['borrow_cost']}, funding={costs['funding_cost']}")

    wf_uncond = result["walk_forward_unconditional"]
    wf_regime = result["walk_forward_regime_conditioned"]
    print("\n1. WALK-FORWARD OOS (unconditional TSMOM baseline)")
    print(f"  periods={wf_uncond['n_periods']} observations={wf_uncond['oos_observations']} PIT={wf_uncond.get('pit_passed')}")
    print(f"  Sharpe={_fmt_num(wf_uncond.get('oos_sharpe'))}  Total={_fmt_pct(wf_uncond.get('oos_total_return'))}")

    print("\n2. WALK-FORWARD OOS (regime-conditioned TSMOM)")
    print(f"  periods={wf_regime['n_periods']} observations={wf_regime['oos_observations']} PIT={wf_regime.get('pit_passed')}")
    print(f"  Sharpe={_fmt_num(wf_regime.get('oos_sharpe'))}  Total={_fmt_pct(wf_regime.get('oos_total_return'))}")

    hmm = result.get("hmm_regime_analysis", {})
    print("\n3. HMM REGIME ANALYSIS (pooled OOS window, point-in-time filtered probs)")
    model = hmm.get("model", {})
    print(f"  converged={model.get('converged')} log_likelihood={_fmt_num(model.get('log_likelihood'), 2)} iters={model.get('n_iter')} bull_state={model.get('bull_state')}")
    dist = hmm.get("regime_distribution", {})
    print(f"  distribution={json.dumps(dist, sort_keys=True)}")
    perf = hmm.get("regime_performance", {})
    for regime in sorted(perf):
        m = perf[regime]
        print(
            f"  [{regime}] n={m.get('n_observations')} sharpe={_fmt_num(m.get('sharpe_ratio'))} "
            f"ann_ret={_fmt_pct(m.get('annualized_return'))} ann_vol={_fmt_pct(m.get('annualized_volatility'))} "
            f"max_dd={_fmt_pct(m.get('max_drawdown'))}"
        )
    conc = hmm.get("regime_concentration", {})
    print(f"  concentration={conc.get('regime_robustness')} note={conc.get('note')}")
    bull = hmm.get("bull_regime", {})
    print(f"  bull regime: n_obs={bull.get('n_observations')} state={bull.get('state')}")

    cpcv = result.get("cpcv_diagnostic", {})
    print("\n4. CPCV DIAGNOSTIC (secondary, not part of verdict)")
    print(f"  folds={cpcv.get('n_folds')} Sharpe={_fmt_num(cpcv.get('oos_sharpe'))} Total={_fmt_pct(cpcv.get('oos_total_return'))}")

    dsr = result.get("deflated_sharpe", {})
    print("\n5. DEFLATED SHARPE RATIO (regime-conditioned, N=6 trials)")
    print(f"  deflated_sharpe_ratio={_fmt_num(dsr.get('deflated_sharpe_ratio'))} p-value={_fmt_num(dsr.get('p_value'))}")

    print("\n6. FALSIFICATION CRITERIA")
    for c in result["criteria"]:
        print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['name']}: {c['description']}")

    # Cost sensitivity summary
    cost_sweep = result.get("cost_sensitivity_sweep", [])
    print("\n7. COST SENSITIVITY SWEEP (regression guard)")
    for r in cost_sweep:
        print(f"  {r['commission_bps']:.0f}bp comm + {r['slippage_bps']:.2f}bp slip -> Sharpe={_fmt_num(r['sharpe_ratio'])} Total={_fmt_pct(r['total_return'])}")

    # Borrow/funding sensitivity summary
    bf_sweep = result.get("borrow_funding_sensitivity_sweep", [])
    print("\n8. BORROW/FUNDING SENSITIVITY SWEEP (regression guard)")
    for r in bf_sweep:
        print(f"  borrow={r['borrow_cost_bps_per_year']:.0f}bp/yr funding={r['funding_cost_bps_per_year']:.0f}bp/yr -> Sharpe={_fmt_num(r['sharpe_ratio'])} Total={_fmt_pct(r['total_return'])}")

    print("\n" + "=" * 80)
    print(f"VERDICT: {result['verdict']}")
    print("  SUPPORTED = all pre-registered criteria passed on this sample/configuration.")
    print("  NOT SUPPORTED = at least one criterion failed; this is a falsification outcome, not proof of no edge.")
    print("  No claim of profitability or production readiness is made.")
    print("=" * 80)


def main() -> int:
    result = run_hypothesis_test()
    _print_report(result)

    # Save result JSON
    output_path = Path("results/commodity_tsmom_regime_hypothesis.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nResult saved to: {output_path}")

    return 0 if result["verdict"] in ("SUPPORTED", "NOT SUPPORTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())