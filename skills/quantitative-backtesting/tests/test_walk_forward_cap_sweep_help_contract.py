#!/usr/bin/env python3
"""Contract guard: walk-forward cap-sweep flags are advertised as not implemented.

The plural ``--max-borrow-costs`` / ``--max-funding-costs`` flags are declared on
every walk-forward subcommand but no handler consumes them. They must fail fast
with a non-zero exit and an actionable message, never run an uncapped backtest
while the researcher believes a cap sweep executed. Their ``--help`` text must
state the same contract and must not advertise an "override" sweep.
"""

from __future__ import annotations

import sys
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

import walk_forward  # noqa: E402

SUBCOMMANDS = ["walk-forward", "optimize", "monte-carlo", "cpcv", "out-of-sample"]


def _write_ohlcv(path: Path, periods: int = 400) -> str:
    index = pd.date_range("2020-01-02", periods=periods, freq="B")
    close = pd.Series([100.0 + i for i in range(periods)], index=index)
    frame = pd.DataFrame(
        {
            "open": close - 0.5,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": [1_000_000 + i for i in range(periods)],
        },
        index=index,
    )
    frame.index.name = "date"
    frame.to_csv(path)
    return str(path)


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = StringIO(), StringIO()
    with patch.object(sys, "argv", ["walk_forward.py", *argv]), \
            redirect_stdout(out), redirect_stderr(err):
        try:
            rc = walk_forward.main()
        except SystemExit as exc:
            rc = exc.code
    return rc, out.getvalue(), err.getvalue()


@pytest.mark.parametrize("subcommand", SUBCOMMANDS)
def test_cap_sweep_help_states_not_implemented(subcommand: str) -> None:
    rc, out, err = _run([subcommand, "--help"])
    assert rc == 0
    text = " ".join((out + err).split())
    assert text.count("not implemented") >= 2
    assert "overrides --max-borrow-cost when given" not in text
    assert "overrides --max-funding-cost when given" not in text


@pytest.mark.parametrize("subcommand", SUBCOMMANDS)
def test_cap_sweep_flags_fail_fast_on_every_subcommand(subcommand: str, tmp_path: Path) -> None:
    data = _write_ohlcv(tmp_path / "data.csv")
    rc, out, err = _run(
        [
            subcommand,
            "--data", data,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--max-borrow-costs", "0.01", "0.02",
            "--max-funding-costs", "0.03", "0.05",
            "--output", str(tmp_path / "out"),
        ]
    )
    assert rc == 1
    assert "not implemented" in err
    assert "--max-borrow-costs" in err
    assert "--max-funding-costs" in err
    assert "--max-borrow-cost" in err
    assert "--max-funding-cost" in err