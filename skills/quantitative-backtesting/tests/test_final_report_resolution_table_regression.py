#!/usr/bin/env python3
"""Guard: final-report resolution table (§5.1) vs the committed ladder.

§5.1's "First Size" columns are all-draws statistics (smallest rung where
every draw is within bound) and its "Floor at 50k" columns are the maximum
``expected_max_*`` across draws at 50,000 bars. The resolution-floor
extrapolation instead fits the *median* minimum-detectable series, so a
median can sit below a bound at every rung while the all-draws first size
is still the largest rung (walk-forward alpha: median ~0.05 at all rungs,
maximum 0.1002 at 25,000 bars, first all-within size 50,000). Substituting
the median statement into the all-draws table understates the sample
needed for every-draw resolution; this guard recomputes every §5.1 cell
from the committed ladder fixture and fails if the report drifts.
"""
import json
import statistics
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURE = REPO_ROOT / (
    "skills/quantitative-backtesting/tests/fixtures/"
    "resolution_ladder_2500_to_50000_recapture.json"
)
REPORT = REPO_ROOT / "FALSIFICATION_CHAIN_FINAL_REPORT.md"

SHARPE_BOUND = 2.0
ALPHA_BOUND = 0.10
RUNGS = [2500, 5000, 10000, 25000, 50000]
PATHS = ["out_of_sample", "walk_forward", "cpcv"]
LABELS = {
    "out_of_sample": "Out-of-Sample",
    "walk_forward": "Walk-Forward",
    "cpcv": "CPCV",
}


def _blocks_by_rung():
    fixture = json.loads(FIXTURE.read_text())
    by_rung = defaultdict(list)
    for row in fixture["rows"]:
        for path in PATHS:
            by_rung[(row["bars"], path)].append(row["paths"][path])
    return by_rung


def _first_size(by_rung, path, key, bound):
    for bars in RUNGS:
        if all(b[key] < bound for b in by_rung[(bars, path)]):
            return bars
    return None


def _expected_row(by_rung, path):
    first_sharpe = _first_size(by_rung, path, "min_detectable_sharpe", SHARPE_BOUND)
    first_alpha = _first_size(by_rung, path, "min_detectable_alpha", ALPHA_BOUND)
    at_50k = by_rung[(50000, path)]
    sharpe_floor = max(b["expected_max_sharpe"] for b in at_50k)
    alpha_floor = max(b["expected_max_alpha"] for b in at_50k)
    return (
        f"| **{LABELS[path]}** | {first_sharpe:,} bars | {first_alpha:,} bars "
        f"| {sharpe_floor:.2f} | {alpha_floor:.3f} |"
    )


def test_final_report_resolution_table_matches_ladder_recomputation():
    by_rung = _blocks_by_rung()
    report = REPORT.read_text()
    for path in PATHS:
        expected = _expected_row(by_rung, path)
        assert expected in report, (
            f"§5.1 row for {LABELS[path]} must be (recomputed from ladder): "
            f"{expected}"
        )


def test_walk_forward_alpha_median_and_all_draws_are_distinct_facts():
    """Median below bound at all rungs does not imply all-draws below bound."""
    by_rung = _blocks_by_rung()
    medians = [
        statistics.median(b["min_detectable_alpha"] for b in by_rung[(bars, "walk_forward")])
        for bars in RUNGS
    ]
    assert all(m < ALPHA_BOUND for m in medians), medians
    maxima = {
        bars: max(b["min_detectable_alpha"] for b in by_rung[(bars, "walk_forward")])
        for bars in RUNGS
    }
    assert maxima[25000] > ALPHA_BOUND, maxima
    assert maxima[50000] < ALPHA_BOUND, maxima
    assert _first_size(by_rung, "walk_forward", "min_detectable_alpha", ALPHA_BOUND) == 50000

    report = REPORT.read_text()
    assert "| **Walk-Forward** | 5,000 bars | Below bound" not in report, (
        "the median statement must not replace the all-draws first size in §5.1"
    )
    assert "| **Walk-Forward** | 5,000 bars | 50,000 bars | 0.87 | 0.084 |" in report
