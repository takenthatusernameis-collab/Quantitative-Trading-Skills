#!/usr/bin/env python3
"""Point-in-time / look-ahead bias regression guard on the committed AAPL fixture.

Validates that ``validate_point_in_time`` detects a controlled forward-looking
signal (signal derived from next-period returns) as a look-ahead violation,
while a legitimate lagged signal (derived only from data available at time t)
and a signal-free frame both pass. Offline, committed fixtures only; no live
network.

This guards the look-ahead bias screen documented in
references/validation_methods.md ("The definitive look-ahead test is the
next-period correlation between signal changes and close[t+1] - close[t]").
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import validate_point_in_time  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "AAPL.csv"


def _load_aapl() -> pd.DataFrame:
    return pd.read_csv(SRC, parse_dates=["date"]).set_index("date")


def test_clean_frame_passes_without_violations():
    df = _load_aapl()
    result = validate_point_in_time(df.copy())
    assert result["passed"] is True
    assert result["violations"] == []
    assert result["warnings"] == []


def test_lagged_signal_passes_without_violations():
    df = _load_aapl()
    # Legitimate: signal at t uses only data available at t (sign of the
    # current-period return, close[t] vs close[t-1]). No future information.
    df["sig_lag"] = np.sign(df["close"].pct_change())
    result = validate_point_in_time(df.copy(), signal_column="sig_lag")
    assert result["passed"] is True
    assert result["violations"] == []


def test_forward_looking_signal_is_flagged_as_violation():
    df = _load_aapl()
    # Controlled look-ahead: signal at t derived from next period's return
    # (close[t+1] vs close[t]), information unavailable at decision time t.
    df["sig_fwd"] = np.sign(df["close"].pct_change().shift(-1))
    result = validate_point_in_time(df.copy(), signal_column="sig_fwd")
    assert result["passed"] is False
    assert any("look-ahead" in v.lower() and "next-period" in v.lower()
               for v in result["violations"]), result["violations"]


if __name__ == "__main__":
    test_clean_frame_passes_without_violations()
    test_lagged_signal_passes_without_violations()
    test_forward_looking_signal_is_flagged_as_violation()
    print("OK")
