#!/usr/bin/env python3
"""run_backtest.py forwards --regime-impact-coefficients into estimate_capacity.

Offline, committed single-asset fixture only (AAPL.csv). No live network.

Defect this guards
------------------
``run_backtest`` parses ``--regime-impact-coefficients`` and applies the
per-regime market-impact coefficients to the *return* path (the realized
simulation charges more impact in stressed/illiquid regimes). Historically the
reported capacity estimate (``results["capacity"]`` / ``capacity_trend``) was
computed by ``estimate_capacity`` WITHOUT forwarding those coefficients, so the
capacity number stayed blind to the regime mix the backtest actually traded
through -- inconsistent with the walk-forward / CPCV / out-of-sample paths,
which already forward them.

Semantics verified here
-----------------------
  (a) Default path unchanged: a run with no flag and a run with an empty JSON
      dict ``{}`` both report the same flat capacity (``estimate_capacity``
      treats an empty dict as a no-op, byte-identical to ``None``).
  (b) Binding regime dict: mapping every regime label to a coefficient above
      the flat ``--impact-coefficient`` raises the ADV-weighted effective
      coefficient, so the reported capacity is strictly (and materially) below
      the flat capacity. Pre-fix this failed because the flag was dropped on
      the capacity path (regime capacity == flat capacity).

No profitability claim is made: capacity is an execution-side control, and the
committed fixture is a regression guard on committed data, NOT evidence about
real securities (see PROVENANCE.json).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILLS_DIR / "scripts" / "run_backtest.py"
DATA = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "AAPL.csv"

# All regime labels produced by detect_combined_regime on the committed data
# (verified empirically). Mapping every label to a coefficient above the flat
# --impact-coefficient guarantees the effective coefficient is uniformly higher,
# so the capacity drop is robust to the exact regime mix.
STRESSED_IMPACT = 0.5
REGIME_LABELS = (
    "bear_high",
    "bear_low",
    "bull_high",
    "bull_low",
    "sideways_high",
    "sideways_low",
    "unknown",
)
REGIME_DICT = {label: STRESSED_IMPACT for label in REGIME_LABELS}

IMPACT_COEFFICIENT = 0.1


def _run(out: Path, extra=None):
    cmd = [
        sys.executable, str(SCRIPT),
        "--data", str(DATA),
        "--strategy", "sma_crossover",
        "--symbol", "AAPL",
        "--impact-coefficient", str(IMPACT_COEFFICIENT),
        "--commission", "0.0002",
        "--slippage", "0.0001",
        "--output", str(out),
    ]
    if extra:
        cmd += extra
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads((Path(out) / "tear_sheet_summary.json").read_text())


def test_regime_impact_coefficients_forwarded_to_capacity():
    assert DATA.exists(), f"Committed fixture not found: {DATA}"

    with tempfile.TemporaryDirectory() as d_flat, \
         tempfile.TemporaryDirectory() as d_empty, \
         tempfile.TemporaryDirectory() as d_regime:

        flat = _run(Path(d_flat))
        empty = _run(Path(d_empty), ["--regime-impact-coefficients", "{}"])
        regime = _run(
            Path(d_regime),
            ["--regime-impact-coefficients", json.dumps(REGIME_DICT)],
        )

        flat_cap = flat["metrics"]["capacity"]
        empty_cap = empty["metrics"]["capacity"]
        regime_cap = regime["metrics"]["capacity"]

        # (a) Default path unchanged: empty dict is a no-op, byte-identical.
        assert flat_cap is not None, "flat capacity must be reported"
        assert empty_cap == flat_cap, (
            "empty regime dict must leave capacity byte-identical to no flag: "
            f"empty={empty_cap} flat={flat_cap}"
        )

        # (b) Binding regime dict lowers reported capacity (cap binds).
        assert regime_cap is not None, "regime capacity must be reported"
        assert regime_cap < flat_cap, (
            "regime-aware capacity must be below flat capacity when the regime "
            f"coefficient exceeds the flat coefficient: regime={regime_cap} "
            f"flat={flat_cap}"
        )
        # Material drop, not a rounding artifact: with every label mapped to 0.5
        # vs flat 0.1 the linear model predicts capacity * (0.1/0.5) = 0.2x.
        assert regime_cap <= 0.5 * flat_cap, (
            "regime capacity drop is implausibly small for a 5x coefficient "
            f"increase: regime={regime_cap} flat={flat_cap}"
        )

        print(
            "REGIME FORWARDING GUARD PASSED: "
            f"flat=${flat_cap:,.0f} regime=${regime_cap:,.0f} "
            f"(ratio={regime_cap / flat_cap:.4f}); empty==flat"
        )


if __name__ == "__main__":
    test_regime_impact_coefficients_forwarded_to_capacity()
    print("OK")