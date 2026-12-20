#!/usr/bin/env python3
"""Pinned regression test for regime-conditioned TSMOM on the committed
commodity futures panel (DBA, DBC, GLD, SLV, UNG, USO).

Guards the just-completed NOT SUPPORTED verdict from
`examples/commodity_tsmom_regime_hypothesis.py` (see HANDOFF_SESSION_CURRENT.md).

Runs run_hypothesis_test(...) with no args; the script loads the committed
commodity_real fixtures internally (offline, QUANT_ALLOW_HELDOUT unset).

PRE-REGISTERED FALSIFICATION CRITERIA (committed verdict NOT SUPPORTED):
1. regime_tsmom_oos_sharpe_gt_zero          -> True   (Sharpe 0.0150 > 0)
2. regime_tsmom_oos_total_return_gt_zero    -> False  (total return -1.46%)
3. regime_tsmom_deflated_sharpe_pvalue_lt_0.10 -> False (p = 0.9684)
4. regime_beats_unconditional_sharpe        -> True   (0.0150 > -0.2938)
5. regime_beats_unconditional_return        -> True   (-1.46% > -23.10%)
6. regime_concentration_not_fragile         -> False  (HMM concentration = fragile)

METHODOLOGICAL FINDING (committed fixtures only, not evidence about any market):
the regime-conditioned pooled OOS Sharpe is slightly positive (0.0150) but the
total return is negative (-1.46%), the Deflated Sharpe p-value (0.9684, N=6)
is far above 0.10, and the HMM regime concentration is "fragile", so the
hypothesis is NOT SUPPORTED. The test does not tune parameters or criteria
to force SUPPORT.

This test pins the observed out-of-sample metrics (net of costs) as regression
guards with relative tolerance so any silent change to the backtest numbers is
caught. It also asserts the verdict stays NOT SUPPORTED.

Offline, committed fixtures only; no live network.
"""
import contextlib
import io
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "examples"))

from commodity_tsmom_regime_hypothesis import (  # noqa: E402
    _print_report,
    run_hypothesis_test,
)


def test_commodity_tsmom_regime_hypothesis_runs_on_commodity_panel():
    """The hypothesis test runs end-to-end on the committed commodity panel
    and returns a well-formed verdict structure."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = run_hypothesis_test()
        _print_report(result)

    assert isinstance(result, dict)
    assert result["verdict"] in ("SUPPORTED", "NOT SUPPORTED")
    assert result["all_pass"] in (True, False)
    assert result["all_pass"] == all(c["passed"] for c in result["criteria"])
    assert result["verdict"] == ("SUPPORTED" if result["all_pass"] else "NOT SUPPORTED")
    assert len(result["criteria"]) == 6
    assert {c["name"] for c in result["criteria"]} == {
        "regime_tsmom_oos_sharpe_gt_zero",
        "regime_tsmom_oos_total_return_gt_zero",
        "regime_tsmom_deflated_sharpe_pvalue_lt_0.10",
        "regime_beats_unconditional_sharpe",
        "regime_beats_unconditional_return",
        "regime_concentration_not_fragile",
    }
    out = buffer.getvalue()
    assert "VERDICT:" in out
    assert "NOT SUPPORTED" in out


def test_commodity_tsmom_regime_metrics_pinned_on_commodity_panel():
    """Regression guard: regime-conditioned TSMOM on committed commodity_real
    fixtures must reproduce the pinned out-of-sample metrics (net of costs).

    Honest outcome: NOT SUPPORTED (criteria 2, 3, 6 fail).
    """
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = run_hypothesis_test()
        _print_report(result)

    assert result["verdict"] == "NOT SUPPORTED"
    assert result["all_pass"] is False

    expected_criteria = {
        "regime_tsmom_oos_sharpe_gt_zero": True,
        "regime_tsmom_oos_total_return_gt_zero": False,
        "regime_tsmom_deflated_sharpe_pvalue_lt_0.10": False,
        "regime_beats_unconditional_sharpe": True,
        "regime_beats_unconditional_return": True,
        "regime_concentration_not_fragile": False,
    }
    for c in result["criteria"]:
        assert c["passed"] == expected_criteria[c["name"]], (
            f"criterion {c['name']} unexpected: got {c['passed']}, "
            f"expected {expected_criteria[c['name']]}"
        )

    wf_regime = result["walk_forward_regime_conditioned"]
    wf_uncond = result["walk_forward_unconditional"]
    dsr = result["deflated_sharpe"]

    EXPECTED = {
        # regime-conditioned walk-forward
        ("walk_forward_regime_conditioned", "oos_sharpe"): 0.015043585257570772,
        ("walk_forward_regime_conditioned", "oos_total_return"): -0.014632496543988016,
        ("walk_forward_regime_conditioned", "n_periods"): 9,
        ("walk_forward_regime_conditioned", "oos_observations"): 1310,
        ("walk_forward_regime_conditioned", "pit_passed"): True,
        # unconditional walk-forward baseline
        ("walk_forward_unconditional", "oos_sharpe"): -0.2937776089926213,
        ("walk_forward_unconditional", "oos_total_return"): -0.23096261747986335,
        ("walk_forward_unconditional", "n_periods"): 9,
        ("walk_forward_unconditional", "oos_observations"): 1310,
        ("walk_forward_unconditional", "pit_passed"): True,
        # deflated Sharpe (regime-conditioned, N=6)
        ("deflated_sharpe", "p_value"): 0.9683566841813469,
        ("deflated_sharpe", "deflated_sharpe_ratio"): 0.03164331581865315,
    }
    REL_TOL = 1e-6
    sections = {
        "walk_forward_regime_conditioned": wf_regime,
        "walk_forward_unconditional": wf_uncond,
        "deflated_sharpe": dsr,
    }
    for (section, key), exp in EXPECTED.items():
        got = sections[section].get(key)
        assert got is not None, f"metric {section}.{key} unexpectedly None"
        if isinstance(exp, int):
            assert int(got) == exp, (
                f"metric {section}.{key} drifted: got {got}, expected {exp}"
            )
        elif isinstance(exp, bool):
            assert got == exp, (
                f"metric {section}.{key} drifted: got {got}, expected {exp}"
            )
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
                f"metric {section}.{key} drifted: got {got}, expected {exp}"
            )

    out = buffer.getvalue()
    assert "VERDICT:" in out
    assert "NOT SUPPORTED" in out


if __name__ == "__main__":
    test_commodity_tsmom_regime_hypothesis_runs_on_commodity_panel()
    test_commodity_tsmom_regime_metrics_pinned_on_commodity_panel()
    print("OK")
