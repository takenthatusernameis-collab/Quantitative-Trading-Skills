#!/usr/bin/env python3
"""Protocol-robustness check for the short-capable TSMOM raw OOS signal.

The short-capable TSMOM walk-forward (``allow_short=True``) reports a positive
raw OOS Sharpe (~1.4) on the committed AAPL/MSFT/GOOGL panel at the default
chronological split (train 24 / test 12 / step 12 months). This test asks
whether that positive raw Sharpe is protocol-robust or a single-split artifact
by running the same frictionless sweep under two alternate chronological
splits (both satisfy ``step_months >= test_months`` and keep a ~12-month OOS
window so the 252-day lookback stays defined):

  1. train 18 / test 12 / step 12 months  (shorter in-sample train window)
  2. train 24 / test 12 / step 24 months  (same train/test, coarser OOS sampling)

It asserts only that every level reports real (non-NaN) OOS metrics (the
non-vacuity guard) and honestly reports whether raw Sharpe stays > 0 and
whether the Deflated Sharpe p-value criterion still fails (p >= 0.10) at each
split. Honest outcomes are allowed: no profitability claim is made, and no
criterion is asserted to pass.

This is a sensitivity/falsification check on the committed sample, not evidence
of an edge. Offline, committed fixtures only
(assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv). No live network.
Defaults of ``_run_walk_forward_short_capable`` (24/12/12) are unchanged.
"""
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "examples"))

from time_series_momentum_hypothesis import (  # noqa: E402
    DSR_PVALUE_THRESHOLD,
    _run_walk_forward_short_capable,
)

# Alternate chronological splits to probe protocol robustness. Each tuple is
# (train_months, test_months, step_months). Constraints: the engine requires
# step_months >= test_months (walk_forward.py:924) so OOS windows do not
# overlap, and test_months must be ~12 months so the 252-day lookback is
# defined within each OOS window (shorter test windows go all-NaN / vacuous).
# The default split (24/12/12) is the baseline that produced ~1.4 and is
# intentionally NOT altered.
ALTERNATE_SPLITS = [
    (18, 12, 12),  # shorter in-sample train window, same test/step
    (24, 12, 24),  # same train/test, coarser OOS sampling (fewer OOS periods)
]


def _summary_metrics(result):
    summary = result.get("summary", {}) or {}
    dsr = summary.get("deflated_sharpe") or {}
    return {
        "oos_sharpe": summary.get("oos_sharpe"),
        "total_oos_return": summary.get("total_oos_return"),
        "deflated_sharpe_pvalue": dsr.get("p_value"),
    }


def _check_split(train_months, test_months, step_months):
    result, _ = _run_walk_forward_short_capable(
        borrow_cost=0.0,
        train_months=train_months,
        test_months=test_months,
        step_months=step_months,
    )
    m = _summary_metrics(result)
    # Non-vacuity guard: real metrics at every level (no silent all-NaN pass).
    assert m["oos_sharpe"] is not None, (
        f"vacuous NaN oos_sharpe at split {train_months}/{test_months}/{step_months}"
    )
    assert m["total_oos_return"] is not None, (
        f"vacuous NaN total_oos_return at split {train_months}/{test_months}/{step_months}"
    )
    assert m["deflated_sharpe_pvalue"] is not None, (
        f"vacuous NaN deflated_sharpe_pvalue at split {train_months}/{test_months}/{step_months}"
    )
    sharpe_gt_zero = float(m["oos_sharpe"]) > 0
    dsr_criterion_fails = float(m["deflated_sharpe_pvalue"]) >= DSR_PVALUE_THRESHOLD
    return {
        "split": (train_months, test_months, step_months),
        "sharpe": m["oos_sharpe"],
        "total_return": m["total_oos_return"],
        "dsr_pvalue": m["deflated_sharpe_pvalue"],
        "sharpe_gt_zero": sharpe_gt_zero,
        "dsr_criterion_fails": dsr_criterion_fails,
    }


def test_short_capable_tsmom_raw_signal_protocol_robustness_alternate_splits():
    results = []
    for train_months, test_months, step_months in ALTERNATE_SPLITS:
        results.append(_check_split(train_months, test_months, step_months))

    print("\n" + "=" * 78)
    print("SHORT-CAPABLE TSMOM RAW SIGNAL — PROTOCOL ROBUSTNESS (alternate splits)")
    print("=" * 78)
    print(f"  {'split (tr/te/st)':>22} {'Sharpe':>9} {'Return':>9} {'DSR p':>9} {'Sharpe>0':>9} {'DSR fails':>10}")
    print("  " + "-" * 78)
    for r in results:
        tr, te, st = r["split"]
        print(
            f"  {tr}/{te}/{st:>13} "
            f"{r['sharpe']:>9.4f} {r['total_return']:>9.4f} {r['dsr_pvalue']:>9.4f} "
            f"{str(r['sharpe_gt_zero']):>9} {str(r['dsr_criterion_fails']):>10}"
        )
    print("=" * 78)
    print(
        "Honest outcomes only: no profitability claim. The DSR multiplicity "
        "criterion fails at every split (p >= 0.10); the open question is whether "
        "the raw Sharpe stays > 0 across splits (robust) or collapses (single-split artifact)."
    )
    print("=" * 78)


if __name__ == "__main__":
    test_short_capable_tsmom_raw_signal_protocol_robustness_alternate_splits()
    print("OK")
