#!/usr/bin/env python3
"""Guard for the pre-registered CSLV borrow/funding cost sensitivity.

Mirrors the cross-sectional momentum borrow/funding sweep guard, with the CSLV
fold x lookback aggregation and the pre-registered K1-K4 decision rules:

  K1 non-vacuity: every rung has finite Sharpe/total return and >0 positioned
  and observed periods.
  K2 discriminating power: at least one non-base rung has nonzero measured
  borrow/funding drag (otherwise NOT DISCRIMINATING, not SUPPORTED).
  K3 directional non-improvement: Sharpe and total return are non-increasing
  as borrow/funding rise (tolerance 1e-12).
  K4 advertised-level sign: at the base rung, Sharpe > 0 and total return > 0.

The current committed-fixture outcome is NOT SUPPORTED because K4 fails: the
base CSLV book is net negative on the three-asset sample, while the sweep is
discriminating and monotone. That is a recorded falsification outcome, not an
error and not a profitability claim.

Offline, committed fixtures only; no live network. The test does not modify any
fixture, threshold, grid, pin, or CLI default.
"""

import json
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "examples"))

import cslv_borrow_funding_cost_sweep as sweep  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
TOL = 1e-12


@lru_cache(maxsize=1)
def _sweep():
    panel = sweep.build_panel(SRC)
    return sweep.run_cslv_borrow_funding_cost_sweep(panel, output_dir=None)


def test_cslv_sweep_structure_ladder_and_k1_no_vacuity():
    result = _sweep()

    assert result["signal"] == "cross_sectional_low_volatility"
    assert result["panel"] == "AAPL+MSFT+GOOGL"
    assert result["book_pricing"] == "book"
    assert list(result["lookbacks"]) == [20, 60, 126]
    assert result["long_quantile"] == 0.2
    assert result["short_quantile"] == 0.35
    assert result["rebalance_freq"] == "M"
    assert result["walk_forward"]["n_folds"] == 4
    assert [tuple(level) for level in result["ladder"]] == [
        (0.0, 0.0),
        (0.01, 0.01),
        (0.03, 0.03),
        (0.05, 0.05),
    ]
    assert result["rungs"][0]["borrow_cost"] == 0.0
    assert result["rungs"][0]["funding_cost"] == 0.0
    for previous, current in zip(result["rungs"], result["rungs"][1:]):
        assert current["borrow_cost"] >= previous["borrow_cost"]
        assert current["funding_cost"] >= previous["funding_cost"]

    # No-vacuity guard: every rung must report finite metrics and real positions.
    # A NaN or zero-position rung would otherwise make the directional checks
    # pass vacuously.
    for index, rung in enumerate(result["rungs"]):
        assert rung["sharpe_ratio"] is not None, (
            f"vacuous NaN Sharpe at rung {index}: no tradable positions"
        )
        assert rung["total_return"] is not None, (
            f"vacuous NaN total_return at rung {index}"
        )
        assert rung["positioned_periods"] > 0, (
            f"zero positioned periods at rung {index}"
        )
        assert rung["n_periods"] > 0, f"zero observed periods at rung {index}"
        assert len(rung["per_lookback"]) == 4 * len(result["lookbacks"])
        for cell in rung["per_lookback"]:
            assert cell["sharpe_ratio"] is not None
            assert cell["total_return"] is not None
            assert cell["positioned_periods"] > 0

    # The three-asset book is long the lowest-vol name and short the two
    # highest-vol names at equal 1/3 notional, so gross exposure is 1x and the
    # short leg is live. Borrow is therefore the binding cost; funding is inert.
    assert result["exposure"]["max_short_exposure"] > 0.0
    assert result["exposure"]["max_gross_exposure"] > 0.0

    assert result["verdict"] in ("SUPPORTED", "NOT SUPPORTED", "NOT DISCRIMINATING")


def test_cslv_sweep_k2_k3_k4_and_decision_rule():
    result = _sweep()
    rungs = result["rungs"]

    # K2: the ladder must actually bite. With the frozen 3-asset book, the
    # short leg is live, so a non-base rung must show nonzero drag.
    assert result["k2_discriminating_power"] is True, (
        "sweep is flat across borrow/funding; it cannot test the cost-realism claim"
    )
    discriminating = [
        index
        for index, rung in enumerate(rungs)
        if index > 0
        and rung["drag_vs_base_total_return"] is not None
        and abs(rung["drag_vs_base_total_return"]) > TOL
    ]
    assert discriminating, "no non-base rung has nonzero borrow/funding drag"

    # K3: higher cost must never improve net OOS Sharpe or total return.
    assert result["k3_directional_non_improvement"] is True
    assert all(rung["k3_pass"] for rung in rungs)

    # K4 is a sign check, not a profitability claim. It may legitimately fail;
    # the decision rule must then record NOT SUPPORTED and the first failure.
    k4 = result["k4_advertised_level_sign"]
    if not k4:
        assert result["first_failure"] == {
            "rung": 0,
            "criterion": "K4_advertised_level_sign",
        }, result["first_failure"]

    # Decision rule from the frozen pre-registration.
    if not result["k2_discriminating_power"]:
        expected = "NOT DISCRIMINATING"
    elif result["k1_non_vacuity"] and result["k3_directional_non_improvement"] and k4:
        expected = "SUPPORTED"
    else:
        expected = "NOT SUPPORTED"
    assert result["verdict"] == expected, (result["verdict"], expected)

    # The base rung is the advertised 2 bps / 1 bps frictionless-borrow rung,
    # and its drag is zero by definition.
    base = rungs[0]
    assert base["borrow_cost"] == 0.0 and base["funding_cost"] == 0.0
    assert base["drag_vs_base_total_return"] == 0.0
    assert base["drag_vs_base_sharpe"] == 0.0
    assert result["rungs"][-1]["borrow_cost"] == 0.05
    assert result["rungs"][-1]["funding_cost"] == 0.05


def test_cslv_sweep_deterministic_and_output_contract():
    first = _sweep()

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        written = sweep.run_cslv_borrow_funding_cost_sweep(
            sweep.build_panel(SRC), output_dir=out
        )
        # Deterministic rerun: the pre-registration forbids bootstrap and requires a
        # byte-identical metrics JSON (numeric differences above 1e-12 are failures).
        assert json.loads(json.dumps(written, sort_keys=True)) == json.loads(
            json.dumps(first, sort_keys=True)
        )
        assert sorted(path.name for path in out.iterdir()) == [
            "record.json",
            "summary.md",
        ]
        record = json.loads((out / "record.json").read_text(encoding="utf-8"))
        assert record == json.loads(json.dumps(written, sort_keys=True))
        assert record["verdict"] == first["verdict"]

        summary = (out / "summary.md").read_text(encoding="utf-8")
        assert first["verdict"] in summary
        assert "K1 non-vacuity" in summary
        assert "K2 discriminating power" in summary
        assert "K3 directional non-improvement" in summary
        assert "K4 advertised-level sign" in summary
        assert "## Reproduce" in summary


TESTS = [
    test_cslv_sweep_structure_ladder_and_k1_no_vacuity,
    test_cslv_sweep_k2_k3_k4_and_decision_rule,
    test_cslv_sweep_deterministic_and_output_contract,
]


def main() -> int:
    failed = 0
    for test in TESTS:
        try:
            test()
            print(f"PASS {test.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {test.__name__}")
            import traceback

            traceback.print_exc()
    print(f"\n{len(TESTS) - failed}/{len(TESTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())