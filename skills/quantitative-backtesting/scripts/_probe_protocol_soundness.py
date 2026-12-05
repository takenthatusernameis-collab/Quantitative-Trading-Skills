#!/usr/bin/env python3
"""Protocol-soundness probe for the extended-OOS cross-family comparison.

Purpose (Session 203): produce EVIDENCE for evaluating whether the committed
24/6/6 protocol with shortened momentum lookbacks (63/84/105 for TSMOM,
63/105 for dual momentum) is methodologically sound, or whether a standard
24/12/12 protocol with the literature 252-day (~12-month) lookback should be
used instead.

Runs each of the four families under three protocols and records
n_periods / periods_with_position / oos_sharpe / oos_total_return:

  A. 24/6/6, shortened lookbacks, panel_warmup=False  (committed baseline)
  B. 24/12/12, standard lookback=252, panel_warmup=False  (cold-start test)
  C. 24/12/12, standard lookback=252, panel_warmup=True   (warmup-correct)

The point is to show the structural mechanism, not to claim profitability:
  - B is expected to be VACUOUS for the 252-day-lookback families because the
    OOS signal is generated on the 12-month test window ALONE and pct_change(252)
    is undefined across ~252 bars (cold-start dilution -> zero positions).
  - C is the methodologically-correct mode (train window prepended before signal
    generation) and is expected to be non-vacuous at the standard horizon.
  - A is non-vacuous but at a DIFFERENT (shorter) momentum horizon than the
    literature standard.

Offline, committed fixtures only. No data downloaded. No profitability claim.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
ARTIFACT = SKILLS_DIR / "results" / "protocol_soundness_probe.json"

SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
COMMISSION = 0.0002
SLIPPAGE = 0.0001

SHORT_GRID = {
    "sma_crossover": {"fast_period": [20], "slow_period": [50]},
    "time_series_momentum": {"lookback": [63, 84, 105]},
    "dual_momentum": {"lookback": [63, 105], "top_quantile": [0.5], "risk_free_rate": [0.0]},
    "multi_pair_zscore_mean_reversion": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
}

STD_GRID = {
    "sma_crossover": {"fast_period": [20], "slow_period": [50]},
    "time_series_momentum": {"lookback": [252]},
    "dual_momentum": {"lookback": [252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
    "multi_pair_zscore_mean_reversion": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
}

PROTOCOLS = {
    "A_24_6_6_short_warmupFalse": {"grid": SHORT_GRID, "protocol": (24, 6, 6), "warmup": False},
    "B_24_12_12_std_warmupFalse": {"grid": STD_GRID, "protocol": (24, 12, 12), "warmup": False},
    "C_24_12_12_std_warmupTrue": {"grid": STD_GRID, "protocol": (24, 12, 12), "warmup": True},
}


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _run_one(family, grid, protocol, warmup):
    train, test, step = protocol

    def _factory(params):
        return build_strategy(family, json.dumps(params))

    buffer = io.StringIO()
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory,
                param_grid=grid,
                train_months=train,
                test_months=test,
                step_months=step,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=warmup,
                apply_deflation=True,
                validate_pit=True,
            )
    summary = result["summary"]
    pwp = int(summary["periods_with_position"])
    n = int(summary["n_periods"])
    sharpe = summary.get("oos_sharpe")
    ret = summary.get("total_oos_return")
    return {
        "family": family,
        "protocol": [train, test, step],
        "panel_warmup": warmup,
        "lookback_grid": {k: v for k, v in grid.items() if k == "lookback"},
        "n_periods": n,
        "periods_with_position": pwp,
        "oos_sharpe": float(sharpe) if sharpe is not None else None,
        "oos_total_return": float(ret) if ret is not None else None,
        "vacuous": pwp == 0,
    }


def main():
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    payload = {"note": "Protocol-soundness evidence only. No profitability claim.", "protocols": {}}
    for pname, pspec in PROTOCOLS.items():
        records = []
        for family in SHORT_GRID:
            rec = _run_one(family, pspec["grid"][family], pspec["protocol"], pspec["warmup"])
            records.append(rec)
            print(
                f"{pname} | {family:36s} n={rec['n_periods']} pwp={rec['periods_with_position']} "
                f"sharpe={rec['oos_sharpe']} ret={rec['oos_total_return']} vacuous={rec['vacuous']}"
            )
        payload["protocols"][pname] = {
            "protocol": list(pspec["protocol"]),
            "panel_warmup": pspec["warmup"],
            "records": records,
        }

    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACT, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\nWrote {ARTIFACT}")


if __name__ == "__main__":
    main()